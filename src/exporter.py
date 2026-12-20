"""Export selected Top-10 highlights: 1080p60 Twitch VOD slices, backup clips, .dem, HLAE configs, manifest.json."""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .config import AppConfig
from .db import Database
from .demo_parser import decompress_demo_file
from .i18n import normalize_lang, tr
from .twitch_client import TwitchClient, seconds_to_hms, seconds_to_twitch_t

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[str], None]


def _emit(cb: ProgressCallback | None, msg: str) -> None:
    logger.info(msg)
    if cb:
        cb(msg)


def _slug(val: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", (val or "").strip()).strip("_")
    return clean or "clip"


def _map_short(map_name: str | None) -> str:
    m = (map_name or "unknown").lower()
    if m.startswith("de_"):
        m = m[3:]
    return m.capitalize()


def build_hlae_cfg(h: dict[str, Any], demo_basename: str, lang: str = "ru") -> str:
    """Build a ready-to-paste CS2 / HLAE console guide & cfg for cinematic camera paths."""
    lcode = normalize_lang(lang)
    tickrate = float(h.get("tickrate") or 64.0)
    pre_ticks = int(round(5.0 * tickrate))
    post_ticks = int(round(4.0 * tickrate))

    first_tk = int(h.get("first_kill_tick") or 0)
    last_tk = int(h.get("last_kill_tick") or first_tk)
    round_start_tk = int(h.get("round_start_tick") or first_tk)
    preroll_tk = max(1, first_tk - pre_ticks)
    postroll_tk = last_tk + post_ticks
    player_name = h.get("player_name") or "Biley"
    steam_id = h.get("steam_id_64") or ""

    lines = [
        f"// =====================================================================",
        f"// HLAE / CS2 Demo Helper — #{h.get('selected_rank', '?')} | {h.get('category')} on {_map_short(h.get('map_name'))} (Round {h.get('round_num')})",
        f"// Highlight ID: {h.get('highlight_id')}",
        f"// Score: {h.get('score')} pts | Weapon: {h.get('primary_weapon')} | Flick: {h.get('flick_max_deg')}deg ({h.get('flick_max_deg_s')} deg/s)",
        f"// Player: {player_name} (SteamID64: {steam_id})",
        f"// =====================================================================",
        tr("hlae_step1", lcode, demo=demo_basename),
        tr("hlae_step2", lcode),
        f'playdemo "{demo_basename}"',
        f"demo_gototick {preroll_tk}",
        f'spec_player "{player_name}"',
        f"",
        tr("hlae_ticks_title", lcode, tickrate=tickrate),
        f"//   Round freeze_end : {round_start_tk}",
        f"//   Pre-roll (-5s)   : {preroll_tk}",
        f"//   First kill       : {first_tk}",
        f"//   Last kill        : {last_tk}",
        f"//   Post-roll (+4s)  : {postroll_tk}",
        f"",
        tr("hlae_kills_title", lcode),
    ]
    for idx, k in enumerate(h.get("kills_detail") or [], start=1):
        mods = []
        if k.get("headshot"):
            mods.append("HS")
        if k.get("through_smoke"):
            mods.append("SMOKE")
        if k.get("blind"):
            mods.append("BLIND")
        if k.get("in_air"):
            mods.append("AIR")
        if k.get("noscope"):
            mods.append("NOSCOPE")
        if k.get("wallbang"):
            mods.append("WALLBANG")
        if k.get("is_flick"):
            mods.append(f"FLICK {k.get('flick_deg')}deg/{k.get('flick_deg_s')}dps")
        mod_str = " + ".join(mods) if mods else "clean"
        lines.append(
            f"//   Kill {idx}: tick {k.get('tick')} | {k.get('weapon_norm', k.get('weapon'))} "
            f"-> {k.get('victim_name')} | {mod_str}"
        )
    return "\n".join(lines) + "\n"


def export_selected_highlights(
    cfg: AppConfig,
    db: Database,
    month_key: str,
    download_twitch: bool = True,
    overwrite: bool = False,
    progress: ProgressCallback | None = None,
    lang: str | None = None,
) -> dict[str, Any]:
    """Export all selected highlights for month_key in countdown order (#10 -> #1) into exports/YYYY-MM_top10/."""
    lcode = normalize_lang(lang, default=str(cfg.dashboard.get("language", "ru")))
    selected = db.list_highlights(month_key=month_key, only_selected=True)
    if not selected:
        raise ValueError(tr("exp_no_selection", lcode, month=month_key))

    # Ensure ranks 1..N exist and sort countdown order (#N -> #1, so #10 first, #1 last)
    for idx, h in enumerate(selected, start=1):
        if not h.get("selected_rank"):
            h["selected_rank"] = idx
    selected.sort(key=lambda x: int(x["selected_rank"]), reverse=True)

    out_dir = cfg.exports_dir / f"{month_key}_top10"
    demos_dir = out_dir / "demos"
    hlae_dir = out_dir / "hlae"
    out_dir.mkdir(parents=True, exist_ok=True)
    demos_dir.mkdir(parents=True, exist_ok=True)
    hlae_dir.mkdir(parents=True, exist_ok=True)

    tw_cfg = cfg.twitch
    twitch = TwitchClient(
        channel=tw_cfg["channel"],
        video_format=tw_cfg.get("video_format"),
        detect_title_delay=bool(tw_cfg.get("detect_title_delay", True)),
    )

    manifest_items: list[dict[str, Any]] = []
    guide_sections: list[str] = [
        f"BILEY TOP-{len(selected)} HIGHLIGHTS — {month_key}",
        tr(
            "exp_guide_header_sub",
            lcode,
            ts=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            count=len(selected),
        ),
        "=" * 78,
        "",
    ]

    errors: list[str] = []

    for h in selected:
        rank = int(h["selected_rank"])
        map_short = _map_short(h.get("map_name"))
        cat = _slug(h.get("category") or "HL")
        weap = _slug(h.get("primary_weapon") or "gun")
        prefix = f"{rank:02d}_{map_short}_{cat}_{weap}_R{h['round_num']}"
        _emit(progress, tr("exp_item", lcode, rank=rank, prefix=prefix, score=h["score"]))

        files_info: dict[str, str | None] = {
            "twitch_vod_mp4": None,
            "twitch_clip_backup_mp4": None,
            "demo_file": None,
            "hlae_cfg": None,
        }

        # 1. Twitch VOD 1080p60 slice
        vod_url = h.get("twitch_vod_url")
        start_s = h.get("effective_vod_start_s")
        end_s = h.get("effective_vod_end_s")
        if download_twitch and vod_url and start_s is not None and end_s is not None:
            mp4_path = out_dir / f"{prefix}_twitch.mp4"
            try:
                _emit(progress, tr("exp_dl_vod", lcode, start=seconds_to_hms(start_s), end=seconds_to_hms(end_s)))
                twitch.download_vod_section(vod_url, int(start_s), int(end_s), mp4_path, overwrite=overwrite)
                files_info["twitch_vod_mp4"] = str(mp4_path.relative_to(out_dir))
            except Exception as exc:
                msg = f"#{rank} Twitch VOD download error: {exc}"
                logger.warning(msg)
                errors.append(msg)
                _emit(progress, f"  !! {msg}")
        elif not vod_url:
            _emit(progress, tr("exp_offstream", lcode))

        # 2. Backup viewer Twitch Clip if matched (DMCA unmuted fallback)
        clip_url = h.get("twitch_clip_url")
        if download_twitch and clip_url:
            clip_path = out_dir / f"{prefix}_twitch_clip_backup.mp4"
            try:
                _emit(progress, tr("exp_dl_clip", lcode, views=h.get("twitch_clip_views", 0)))
                twitch.download_clip(clip_url, clip_path, overwrite=overwrite)
                files_info["twitch_clip_backup_mp4"] = str(clip_path.relative_to(out_dir))
            except Exception as exc:
                msg = f"#{rank} Twitch Clip backup error: {exc}"
                logger.warning(msg)
                errors.append(msg)

        # 3. Decompressed .dem for HLAE
        demo_basename = f"{prefix}.dem"
        local_demo_str = h.get("demo_local_path")
        if local_demo_str and Path(local_demo_str).exists():
            dem_out = demos_dir / demo_basename
            try:
                if not dem_out.exists() or overwrite:
                    _emit(progress, tr("exp_decompress", lcode, name=demo_basename))
                    decompress_demo_file(Path(local_demo_str), dem_out)
                files_info["demo_file"] = str(dem_out.relative_to(out_dir))
            except Exception as exc:
                msg = f"#{rank} Demo decompress error: {exc}"
                logger.warning(msg)
                errors.append(msg)
        else:
            _emit(progress, tr("exp_no_demo_cache", lcode))

        # 4. HLAE config & master guide section
        cfg_text = build_hlae_cfg(h, demo_basename, lang=lcode)
        cfg_path = hlae_dir / f"{prefix}_hlae.cfg"
        cfg_path.write_text(cfg_text, encoding="utf-8")
        files_info["hlae_cfg"] = str(cfg_path.relative_to(out_dir))
        guide_sections.append(cfg_text)

        # Build human-readable badges for DaVinci Resolve lower-thirds
        tags: list[str] = [h["category"]]
        if h.get("kills_count", 0) >= 3 and h.get("headshots") == h.get("kills_count"):
            tags.append("ALL HS")
        if h.get("clutch_vs", 0) > 0:
            tags.append(f"1v{h['clutch_vs']} CLUTCH" + (" WON" if h.get("clutch_won") else ""))
        if h.get("flick_max_deg", 0) >= 20:
            tags.append(f"{h['flick_max_deg']:.0f}° FLICK")
        if h.get("through_smoke", 0) > 0:
            tags.append("THROUGH SMOKE")
        if h.get("blind_kills", 0) > 0:
            tags.append("BLIND")
        if h.get("in_air_kills", 0) > 0:
            tags.append("IN AIR")
        if h.get("noscope_kills", 0) > 0:
            tags.append("NOSCOPE")
        if h.get("wallbang_kills", 0) > 0:
            tags.append("WALLBANG")
        if h.get("collateral_count", 0) > 0:
            tags.append("COLLATERAL")
        if h.get("is_overtime"):
            tags.append("OVERTIME")

        vod_link_at_time = (
            f"{vod_url}?t={seconds_to_twitch_t(start_s)}" if (vod_url and start_s is not None) else None
        )

        manifest_items.append(
            {
                "rank": rank,
                "highlight_id": h["highlight_id"],
                "match_id": h["match_id"],
                "score": h["score"],
                "score_breakdown": h["score_breakdown"],
                "map_name": h["map_name"],
                "map_short": map_short,
                "round_num": h["round_num"],
                "round_score": h["score_text"],
                "lobby_elo": h.get("lobby_elo"),
                "category": h["category"],
                "kills_count": h["kills_count"],
                "primary_weapon": h["primary_weapon"],
                "weapons": h["weapons"],
                "tags": tags,
                "span_s": h["span_s"],
                "best_burst_s": h["best_burst_s"],
                "flick_max_deg": h["flick_max_deg"],
                "flick_max_deg_s": h["flick_max_deg_s"],
                "clutch_vs": h["clutch_vs"],
                "clutch_won": bool(h["clutch_won"]),
                "is_offstream": vod_url is None,
                "vod_url_at_time": vod_link_at_time,
                "vod_slice_s": [start_s, end_s] if start_s is not None else None,
                "twitch_clip_url": clip_url,
                "faceit_match_url": h.get("match_url"),
                "editor_note": h.get("editor_note") or "",
                "hlae_ticks": {
                    "tickrate": h["tickrate"],
                    "round_start_tick": h["round_start_tick"],
                    "preroll_tick": max(1, int(h["first_kill_tick"]) - int(round(5 * float(h["tickrate"] or 64)))),
                    "first_kill_tick": h["first_kill_tick"],
                    "last_kill_tick": h["last_kill_tick"],
                    "round_end_tick": h["round_end_tick"],
                },
                "files": files_info,
            }
        )

    # Write HLAE_GUIDE.txt and manifest.json
    (out_dir / "HLAE_GUIDE.txt").write_text("\n".join(guide_sections), encoding="utf-8")
    manifest = {
        "month": month_key,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "count": len(manifest_items),
        "errors": errors,
        "highlights": manifest_items,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    _emit(progress, tr("exp_done", lcode, out_dir=out_dir))
    return {
        "export_dir": str(out_dir),
        "count": len(manifest_items),
        "errors": errors,
    }
