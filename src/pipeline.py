"""End-to-end highlight pipeline orchestration (FACEIT, Twitch, demos inbox, scoring, pruning)."""
from __future__ import annotations

import logging
import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .config import AppConfig, reload_scoring
from .db import Database, month_key_from_ts, now_ts
from .demo_parser import (
    compress_demo_to_zst,
    inspect_demo_identity,
    parse_demo_highlights,
)
from .faceit_client import (
    DemoExpiredError,
    DownloadsApiUnauthorizedError,
    FaceitClient,
)
from .i18n import normalize_lang, tr
from .scorer import score_highlight
from .twitch_client import TwitchClient

logger = logging.getLogger(__name__)

MATCH_ID_RE = re.compile(
    r"(1-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?:-(\d+)-\d+)?",
    re.IGNORECASE,
)
DEMO_EXTENSIONS = (".dem.zst", ".dem.gz", ".dem")


ProgressCallback = Callable[[str], None]


def _emit(cb: ProgressCallback | None, msg: str) -> None:
    logger.info(msg)
    if cb:
        cb(msg)


def compute_since_unix(
    faceit_cfg: dict[str, Any],
    lookback_days: int | None = None,
    now: datetime | None = None,
) -> int:
    """Compute sync start timestamp.

    If lookback_days is explicitly provided, uses rolling days.
    Otherwise uses lookback_months (default 2) aligned to the 1st of the starting calendar month
    so previous calendar months are never cut in half!
    """
    ref = now or datetime.now(timezone.utc)
    if lookback_days is not None:
        return int((ref - timedelta(days=int(lookback_days))).timestamp())

    months = int(faceit_cfg.get("lookback_months") or 0)
    if months >= 1:
        year = ref.year
        month = ref.month - (months - 1)
        while month <= 0:
            month += 12
            year -= 1
        start_dt = datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        return int(start_dt.timestamp())

    days = int(faceit_cfg.get("lookback_days", 62))
    return int((ref - timedelta(days=days)).timestamp())


def extract_match_id_from_filename(path: Path) -> str | None:
    """Extract DB match_id from FACEIT demo filename (handles BO3 map suffixes like -2-1.dem.zst)."""
    m = MATCH_ID_RE.search(path.name)
    if not m:
        return None
    base_id = m.group(1).lower()
    map_idx = int(m.group(2)) if m.group(2) else 1
    return f"{base_id}#m{map_idx}" if map_idx >= 2 else base_id


def is_demo_file(path: Path) -> bool:
    low = path.name.lower()
    return path.is_file() and any(low.endswith(ext) for ext in DEMO_EXTENSIONS)


def compute_wall_clock_window(
    match: dict[str, Any],
    first_kill_tick: int,
    last_kill_tick: int,
    demo_end_tick: int,
    tickrate: float,
) -> tuple[int | None, int | None]:
    """Estimate Unix timestamps (first_kill, last_kill) anchoring backwards from FACEIT finished_at."""
    tickrate = max(1.0, float(tickrate or 64.0))
    span_s = max(0.0, (last_kill_tick - first_kill_tick) / tickrate)

    finished_at = match.get("finished_at")
    started_at = match.get("started_at")

    if finished_at and demo_end_tick and demo_end_tick >= first_kill_tick:
        sec_before_end = (demo_end_tick - first_kill_tick) / tickrate
        est_first = int(round(finished_at - sec_before_end))
        # Sanity check against started_at if available
        if started_at and est_first < started_at - 300:
            est_first = int(round(started_at + first_kill_tick / tickrate))
        est_last = int(round(est_first + span_s))
        return est_first, est_last

    if started_at:
        # Rough fallback if finished_at missing (+120s average warmup offset)
        est_first = int(round(started_at + 120 + first_kill_tick / tickrate))
        est_last = int(round(est_first + span_s))
        return est_first, est_last

    return None, None


class HighlightPipeline:
    def __init__(self, cfg: AppConfig, db: Database | None = None):
        self.cfg = cfg
        self.db = db or Database(cfg.db_path)

    def _lang(self, lang: str | None) -> str:
        return normalize_lang(lang, default=str(self.cfg.dashboard.get("language", "ru")))

    # ---------- 1. Twitch Sync ----------

    def sync_twitch(self, progress: ProgressCallback | None = None, lang: str | None = None) -> dict[str, Any]:
        lcode = self._lang(lang)
        tw_cfg = self.cfg.twitch
        channel = tw_cfg["channel"]
        client = TwitchClient(
            channel=channel,
            video_format=tw_cfg.get("video_format"),
            detect_title_delay=bool(tw_cfg.get("detect_title_delay", True)),
        )

        existing_ids = self.db.get_existing_vod_ids()
        _emit(progress, tr("tw_indexing_vods", lcode, channel=channel, cached=len(existing_ids)))
        new_vods = client.fetch_vods(known_vod_ids=existing_ids)
        for v in new_vods:
            self.db.upsert_vod(v)
        _emit(progress, tr("tw_new_vods", lcode, count=len(new_vods)))

        clips_range = tw_cfg.get("clips_range", "30d")
        _emit(progress, tr("tw_fetching_clips", lcode, range=clips_range))
        clips = client.fetch_clips(clips_range=clips_range)
        for c in clips:
            self.db.upsert_clip(c)
        _emit(progress, tr("tw_clips_indexed", lcode, count=len(clips)))

        rematched = self.rematch_all_highlights_to_twitch(progress=progress, lang=lcode)
        return {
            "new_vods": len(new_vods),
            "clips_indexed": len(clips),
            "highlights_rematched": rematched,
        }

    # ---------- 2. FACEIT Sync & Demo Download ----------

    def sync_faceit(
        self,
        lookback_days: int | None = None,
        progress: ProgressCallback | None = None,
        lang: str | None = None,
    ) -> dict[str, Any]:
        lcode = self._lang(lang)
        f_cfg = self.cfg.faceit
        max_matches = int(f_cfg.get("max_matches_per_sync", 300))
        game = f_cfg.get("game", "cs2")
        nicknames = list(f_cfg.get("nicknames") or [])
        since_unix = compute_since_unix(f_cfg, lookback_days=lookback_days)
        since_str = datetime.fromtimestamp(since_unix, tz=timezone.utc).strftime("%Y-%m-%d")

        total_seen = 0
        multikill_matches = 0
        downloaded = 0
        manual_needed = 0
        downloads_api_available = f_cfg.get("downloads_api_mode", "auto") != "off"

        with FaceitClient(self.cfg.faceit_api_key, self.cfg.faceit_downloads_api_key) as client:
            for nick in nicknames:
                _emit(progress, tr("fc_lookup", lcode, nick=nick, since=since_str))
                player = client.get_player_by_nickname(nick, game=game)
                self.db.upsert_player(
                    player["player_id"], player["nickname"], player["steam_id_64"], player["elo"]
                )
                _emit(
                    progress,
                    tr(
                        "fc_found",
                        lcode,
                        nick=player["nickname"],
                        elo=player["elo"],
                        steam_id=player["steam_id_64"],
                    ),
                )

                # Fast batch stats endpoint (gives 3K/4K/5K counts per map in 1 call per 100 maps)
                stats_rows = client.get_recent_match_stats(
                    player["player_id"], game=game, max_matches=max_matches
                )
                history_rows = client.get_match_history(
                    player["player_id"], game=game, since_unix=since_unix, max_matches=max_matches
                )
                history_by_id = {h["match_id"]: h for h in history_rows}

                # Preserve ALL maps per match_id (fixes BO3 matches where multiple maps share one match_id!)
                stats_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
                for s in stats_rows:
                    stats_by_id[s["match_id"]].append(s)

                # Merge IDs from history (bounded by since_unix) + recent stats within lookback window
                merged_ids: list[str] = []
                seen_ids: set[str] = set()
                for h in history_rows:
                    mid = h["match_id"]
                    if mid not in seen_ids:
                        seen_ids.add(mid)
                        merged_ids.append(mid)
                for s in stats_rows:
                    mid = s["match_id"]
                    ref_ts = s.get("finished_at") or s.get("started_at") or 0
                    if ref_ts >= since_unix and mid not in seen_ids:
                        seen_ids.add(mid)
                        merged_ids.append(mid)

                _emit(progress, tr("fc_matches_found", lcode, since=since_str, count=len(merged_ids)))

                for mid in merged_ids:
                    hi = history_by_id.get(mid, {})
                    map_rows = list(stats_by_id.get(mid) or [])
                    if not map_rows:
                        map_rows = client.get_match_player_stats(mid, player["player_id"]) or [{}]
                    # Sort maps chronologically (Map 1, Map 2, Map 3)
                    map_rows.sort(key=lambda r: (int(r.get("map_round") or 1), int(r.get("finished_at") or 0)))

                    is_multimap = len(map_rows) > 1
                    any_mk = any(
                        (int(r.get("triple_kills", 0)) + int(r.get("quadro_kills", 0)) + int(r.get("penta_kills", 0))) > 0
                        for r in map_rows
                    )

                    # Query match details once per FACEIT match_id if any map has 3K+
                    det: dict[str, Any] | None = None
                    if any_mk:
                        need_det = False
                        for idx, r in enumerate(map_rows, start=1):
                            map_round = int(r.get("map_round") or idx)
                            rec_id = f"{mid}#m{map_round}" if map_round >= 2 else mid
                            ex = self.db.get_match(rec_id)
                            if not ex or not ex.get("demo_resource_url") or not ex.get("finished_at"):
                                need_det = True
                                break
                        if need_det:
                            try:
                                det = client.get_match_details(mid)
                            except Exception as exc:
                                logger.warning("Could not fetch details for match %s: %s", mid, exc)

                    demo_urls = (det or {}).get("demo_resource_urls") or []

                    for idx, st in enumerate(map_rows, start=1):
                        total_seen += 1
                        map_round = int(st.get("map_round") or idx)
                        rec_id = f"{mid}#m{map_round}" if map_round >= 2 else mid

                        t3 = int(st.get("triple_kills", 0))
                        t4 = int(st.get("quadro_kills", 0))
                        t5 = int(st.get("penta_kills", 0))
                        has_mk = (t3 + t4 + t5) > 0

                        # For multi-map BO3, prefer per-map timestamps from stats over overall match timestamps
                        started_at = st.get("started_at") if is_multimap else (hi.get("started_at") or st.get("started_at"))
                        finished_at = st.get("finished_at") if is_multimap else (hi.get("finished_at") or st.get("finished_at"))
                        if not started_at:
                            started_at = hi.get("started_at") or (det or {}).get("started_at")
                        if not finished_at:
                            finished_at = hi.get("finished_at") or (det or {}).get("finished_at")

                        existing = self.db.get_match(rec_id)
                        # Pick matching map's demo URL from demo_urls list (1-indexed)
                        map_demo_url = None
                        if demo_urls:
                            url_idx = map_round - 1
                            map_demo_url = demo_urls[url_idx] if 0 <= url_idx < len(demo_urls) else demo_urls[0]
                        elif det:
                            map_demo_url = det.get("demo_resource_url")

                        record: dict[str, Any] = {
                            "match_id": rec_id,
                            "player_id": player["player_id"],
                            "nickname": player["nickname"],
                            "steam_id_64": player["steam_id_64"],
                            "map_name": st.get("map_name") or (None if is_multimap else (det or {}).get("map_name")),
                            "started_at": started_at,
                            "finished_at": finished_at,
                            "score_text": st.get("score_text") or (None if is_multimap else (det or {}).get("score_text")),
                            "result": st.get("result"),
                            "lobby_elo": (det or {}).get("lobby_elo"),
                            "kills": st.get("kills", 0),
                            "deaths": st.get("deaths", 0),
                            "triple_kills": t3,
                            "quadro_kills": t4,
                            "penta_kills": t5,
                            "has_multikill": has_mk,
                            "match_url": (det or {}).get("match_url") or hi.get("match_url") or st.get("match_url"),
                            "demo_resource_url": map_demo_url,
                            "demo_status": existing["demo_status"] if existing else ("pending" if has_mk else "skipped"),
                        }

                        if has_mk:
                            multikill_matches += 1

                        self.db.upsert_match(record)

                        # Attempt Downloads API if map still needs demo
                        current = self.db.get_match(rec_id)
                        if not current or not current["has_multikill"]:
                            continue
                        if current["demo_status"] in ("downloaded", "parsed", "pruned"):
                            continue

                        res_url = current.get("demo_resource_url")
                        if not res_url:
                            self.db.update_match_demo_state(rec_id, "need_manual", error=tr("fc_no_demo_url", lcode))
                            manual_needed += 1
                            continue

                        if downloads_api_available:
                            ext = ".dem.zst" if ".zst" in res_url.lower() else (".dem.gz" if ".gz" in res_url.lower() else ".dem.zst")
                            safe_file_id = rec_id.replace("#", "_")
                            dest = self.cfg.demos_cache_dir / f"{safe_file_id}{ext}"
                            try:
                                _emit(progress, tr("fc_downloading_demo", lcode, rec_id=rec_id, map_name=current.get("map_name")))
                                client.download_demo_via_api(res_url, dest)
                                self.db.update_match_demo_state(rec_id, "downloaded", local_path=str(dest))
                                downloaded += 1
                            except DownloadsApiUnauthorizedError as exc:
                                _emit(progress, tr("fc_dl_fallback", lcode, err=exc))
                                downloads_api_available = False
                                self.db.update_match_demo_state(rec_id, "need_manual", error=str(exc))
                                manual_needed += 1
                            except DemoExpiredError as exc:
                                self.db.update_match_demo_state(rec_id, "expired", error=str(exc))
                            except Exception as exc:
                                self.db.update_match_demo_state(rec_id, "need_manual", error=str(exc))
                                manual_needed += 1
                        else:
                            self.db.update_match_demo_state(
                                rec_id,
                                "need_manual",
                                error=tr("fc_need_manual_msg", lcode),
                            )
                            manual_needed += 1

        _emit(
            progress,
            tr(
                "fc_done",
                lcode,
                since=since_str,
                seen=total_seen,
                mk=multikill_matches,
                dl=downloaded,
                manual=manual_needed,
            ),
        )
        return {
            "since_date": since_str,
            "matches_seen": total_seen,
            "multikill_matches": multikill_matches,
            "downloaded_via_api": downloaded,
            "manual_needed": manual_needed,
            "downloads_api_available": downloads_api_available,
        }

    # ---------- 3. Inbox Ingestion & Demo Parsing ----------

    def ingest_and_parse_demos(
        self,
        reparse: bool = False,
        parse_all_players_if_unknown: bool = False,
        progress: ProgressCallback | None = None,
        lang: str | None = None,
    ) -> dict[str, Any]:
        """Scan data/demos_inbox/ for manually dropped demos, cache them, and parse all downloaded demos."""
        lcode = self._lang(lang)
        ingested = self._ingest_inbox_files(progress=progress, lang=lcode)

        statuses = ["downloaded", "parsed"] if reparse else ["downloaded"]
        matches_to_parse = self.db.list_matches(statuses=statuses)

        parsed_matches = 0
        total_highlights = 0
        errors: list[str] = []

        known_steam_ids = set(self.db.get_known_steam_ids())
        cfg_nicks = set(self.cfg.faceit.get("nicknames") or [])

        for m in matches_to_parse:
            local_path_str = m.get("demo_local_path")
            if not local_path_str:
                continue
            demo_path = Path(local_path_str)
            if not demo_path.exists():
                self.db.update_match_demo_state(m["match_id"], "need_manual", error=tr("parse_missing_local", lcode))
                continue

            _emit(progress, tr("parse_demo", lcode, match_id=m["match_id"], name=m.get("map_name") or demo_path.name))
            try:
                t_sids = set(known_steam_ids)
                if m.get("steam_id_64"):
                    t_sids.add(str(m["steam_id_64"]))
                t_names = set(cfg_nicks)
                if m.get("nickname"):
                    t_names.add(str(m["nickname"]))
                # Allow short base handle like "biley" alongside "Biley-iwnl-"
                for n in list(t_names):
                    if "-" in n:
                        t_names.add(n.split("-")[0])

                if parse_all_players_if_unknown and not t_sids and not t_names:
                    t_sids_arg = None
                    t_names_arg = None
                else:
                    t_sids_arg = t_sids or None
                    t_names_arg = t_names or None

                p_cfg = self.cfg.parser
                mod_cfg = self.cfg.scoring.get("modifiers", {})
                parsed = parse_demo_highlights(
                    demo_path=demo_path,
                    match_id=m["match_id"],
                    month_key=m["month_key"] or month_key_from_ts(m.get("finished_at") or m.get("started_at")),
                    target_steam_ids=t_sids_arg,
                    target_names=t_names_arg,
                    include_rare_trickshots=bool(p_cfg.get("include_rare_trickshots", True)),
                    flick_window_ms=int(p_cfg.get("flick_window_ms", 250)),
                    flick_min_angle_deg=float(p_cfg.get("flick_min_angle_deg", 12.0)),
                    flick_min_speed_deg_s=float(p_cfg.get("flick_min_speed_deg_s", 140.0)),
                    long_range_threshold_m=float(mod_cfg.get("long_range_threshold_m", 32.0)),
                )

                # Update match map_name if missing
                if parsed["map_name"] and not m.get("map_name"):
                    self.db.upsert_match({"match_id": m["match_id"], "map_name": parsed["map_name"]})

                for h in parsed["highlights"]:
                    est_first, est_last = compute_wall_clock_window(
                        m,
                        h["first_kill_tick"],
                        h["last_kill_tick"],
                        h["demo_end_tick"],
                        h["tickrate"],
                    )
                    h["est_first_kill_unix"] = est_first
                    h["est_last_kill_unix"] = est_last
                    self._attach_twitch_match(h)
                    sc, brk = score_highlight(h, self.cfg.scoring)
                    h["score"] = sc
                    h["score_breakdown"] = brk
                    self.db.upsert_highlight(h)
                    total_highlights += 1

                self.db.update_match_demo_state(
                    m["match_id"], "parsed", local_path=str(demo_path), error=None, parsed_at=now_ts()
                )
                parsed_matches += 1
                _emit(progress, tr("parse_found", lcode, count=len(parsed["highlights"])))
            except Exception as exc:
                err_msg = tr("parse_error", lcode, match_id=m["match_id"], err=exc)
                logger.exception(err_msg)
                errors.append(err_msg)
                self.db.update_match_demo_state(m["match_id"], "error", error=str(exc))

        return {
            "inbox_ingested": ingested,
            "matches_parsed": parsed_matches,
            "highlights_extracted": total_highlights,
            "errors": errors,
        }

    def _ingest_inbox_files(self, progress: ProgressCallback | None = None, lang: str = "ru") -> int:
        inbox = self.cfg.demos_inbox_dir
        files = sorted(p for p in inbox.iterdir() if is_demo_file(p))
        if not files:
            return 0

        _emit(progress, tr("inbox_found", lang, count=len(files)))
        pending_matches = self.db.list_matches(statuses=["pending", "need_manual", "error"])
        ingested = 0

        for src in files:
            mid = extract_match_id_from_filename(src)
            matched_row = self.db.get_match(mid) if mid else None

            if not matched_row and pending_matches:
                # Fallback: match by map_name inside demo header against pending FACEIT matches
                try:
                    ident = inspect_demo_identity(src)
                    dem_map = (ident.get("map_name") or "").lower()
                    for pm in pending_matches:
                        pm_map = (pm.get("map_name") or "").lower()
                        if dem_map and pm_map and (dem_map == pm_map or dem_map.endswith(pm_map)):
                            matched_row = pm
                            mid = pm["match_id"]
                            break
                except Exception as exc:
                    logger.warning("Could not inspect inbox demo %s: %s", src.name, exc)

            if not mid:
                # Standalone local demo (works even without FACEIT API key!)
                stem = src.name
                for ext in DEMO_EXTENSIONS:
                    if stem.lower().endswith(ext):
                        stem = stem[: -len(ext)]
                        break
                mid = f"local-{re.sub(r'[^a-zA-Z0-9_-]+', '_', stem)[:48]}"

            mtime = int(src.stat().st_mtime)
            safe_file_id = mid.replace("#", "_")
            cache_dest = self.cfg.demos_cache_dir / f"{safe_file_id}.dem.zst"
            _emit(progress, tr("inbox_compressing", lang, src=src.name, dst=cache_dest.name))
            compress_demo_to_zst(src, cache_dest)
            src.unlink(missing_ok=True)

            if not matched_row:
                self.db.upsert_match(
                    {
                        "match_id": mid,
                        "finished_at": mtime,
                        "started_at": mtime - 2400,
                        "has_multikill": True,
                        "demo_status": "downloaded",
                        "demo_local_path": str(cache_dest),
                    }
                )
            else:
                self.db.update_match_demo_state(mid, "downloaded", local_path=str(cache_dest), error=None)
            ingested += 1

        return ingested

    # ---------- 4. Twitch Matching & Instant Rescoring ----------

    def _attach_twitch_match(self, h: dict[str, Any]) -> None:
        est_first = h.get("est_first_kill_unix")
        est_last = h.get("est_last_kill_unix") or est_first
        if not est_first:
            return

        tw_cfg = self.cfg.twitch
        buf_before = int(tw_cfg.get("buffer_before_s", 25))
        buf_after = int(tw_cfg.get("buffer_after_s", 25))
        clip_before = int(tw_cfg.get("clip_match_before_s", 30))
        clip_after = int(tw_cfg.get("clip_match_after_s", 180))

        vod = self.db.find_vod_for_timestamp(est_first)
        if vod:
            delay_s = int(vod.get("detected_delay_s", 0))
            rel_first = (est_first - int(vod["started_at"])) + delay_s
            rel_last = (est_last - int(vod["started_at"])) + delay_s
            start_s = max(0, int(rel_first - buf_before))
            end_s = min(int(vod["duration_s"]), max(start_s + 10, int(rel_last + buf_after)))
            h["twitch_vod_id"] = vod["vod_id"]
            h["twitch_vod_url"] = vod["url"]
            h["twitch_vod_title"] = vod.get("title")
            h["vod_delay_s"] = delay_s
            h["vod_start_s"] = start_s
            h["vod_end_s"] = end_s
        else:
            h["twitch_vod_id"] = None
            h["twitch_vod_url"] = None
            h["twitch_vod_title"] = None
            h["vod_delay_s"] = 0
            h["vod_start_s"] = None
            h["vod_end_s"] = None

        clip = self.db.find_clip_for_window(est_first - clip_before, est_last + clip_after)
        if clip:
            h["twitch_clip_id"] = clip["clip_id"]
            h["twitch_clip_url"] = clip["url"]
            h["twitch_clip_title"] = clip.get("title")
            h["twitch_clip_views"] = int(clip.get("view_count", 0))
        else:
            h["twitch_clip_id"] = None
            h["twitch_clip_url"] = None
            h["twitch_clip_title"] = None
            h["twitch_clip_views"] = 0

    def rematch_all_highlights_to_twitch(
        self, progress: ProgressCallback | None = None, lang: str | None = None
    ) -> int:
        lcode = self._lang(lang)
        highlights = self.db.list_highlights()
        matched_count = 0
        for h in highlights:
            self._attach_twitch_match(h)
            vod_obj = (
                {
                    "vod_id": h["twitch_vod_id"],
                    "url": h["twitch_vod_url"],
                    "title": h["twitch_vod_title"],
                    "detected_delay_s": h["vod_delay_s"],
                }
                if h.get("twitch_vod_id")
                else None
            )
            clip_obj = (
                {
                    "clip_id": h["twitch_clip_id"],
                    "url": h["twitch_clip_url"],
                    "title": h["twitch_clip_title"],
                    "view_count": h["twitch_clip_views"],
                }
                if h.get("twitch_clip_id")
                else None
            )
            self.db.update_highlight_twitch(
                h["highlight_id"], vod_obj, h.get("vod_start_s"), h.get("vod_end_s"), clip_obj
            )
            sc, brk = score_highlight(h, self.cfg.scoring)
            self.db.update_highlight_score(h["highlight_id"], sc, brk)
            if vod_obj:
                matched_count += 1
        _emit(progress, tr("tw_rematched", lcode, matched=matched_count, total=len(highlights)))
        return matched_count

    def rescore_all(self, progress: ProgressCallback | None = None, lang: str | None = None) -> int:
        """Reload scoring.yaml and instantly recalculate scores for all highlights in SQLite."""
        lcode = self._lang(lang)
        scoring = reload_scoring(self.cfg)
        highlights = self.db.list_highlights()
        for h in highlights:
            sc, brk = score_highlight(h, scoring)
            self.db.update_highlight_score(h["highlight_id"], sc, brk)
        _emit(progress, tr("rescored", lcode, count=len(highlights)))
        return len(highlights)

    # ---------- 5. Smart Demo Pruning ----------

    def prune_weak_demos(
        self,
        keep_top_per_month: int | None = None,
        progress: ProgressCallback | None = None,
        lang: str | None = None,
    ) -> dict[str, Any]:
        """Keep .dem.zst for Top-N candidates per month + all user-selected highlights; delete weak demos."""
        lcode = self._lang(lang)
        keep_n = (
            keep_top_per_month
            if keep_top_per_month is not None
            else int(self.cfg.storage.get("keep_top_demos_per_month", 30))
        )
        protected_match_ids: set[str] = set()

        for month in self.db.list_months():
            top_hls = self.db.list_highlights(month_key=month, limit=keep_n)
            sel_hls = self.db.list_highlights(month_key=month, only_selected=True)
            for h in top_hls + sel_hls:
                protected_match_ids.add(h["match_id"])

        parsed_matches = self.db.list_matches(statuses=["parsed"])
        deleted_files = 0
        freed_bytes = 0

        for m in parsed_matches:
            if m["match_id"] in protected_match_ids:
                continue
            p_str = m.get("demo_local_path")
            if p_str:
                p = Path(p_str)
                if p.exists():
                    freed_bytes += p.stat().st_size
                    p.unlink(missing_ok=True)
                    deleted_files += 1
            self.db.clear_match_demo_path(m["match_id"], status="pruned")

        freed_mb = round(freed_bytes / (1024 * 1024), 1)
        _emit(
            progress,
            tr("pruned", lcode, deleted=deleted_files, mb=freed_mb, protected=len(protected_match_ids)),
        )
        return {
            "deleted_files": deleted_files,
            "freed_mb": freed_mb,
            "protected_matches": len(protected_match_ids),
        }

    def get_manual_download_queue(self, month_key: str | None = None) -> list[dict[str, Any]]:
        return self.db.list_matches(
            month_key=month_key,
            only_multikill=True,
            statuses=["pending", "need_manual"],
        )
