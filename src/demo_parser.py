"""CS2 demo decompression and highlight extraction powered by demoparser2."""
from __future__ import annotations

import gzip
import logging
import math
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import zstandard as zstd
from demoparser2 import DemoParser

logger = logging.getLogger(__name__)

NON_BULLET_WEAPONS = {
    "hegrenade",
    "inferno",
    "molotov",
    "incgrenade",
    "flashbang",
    "smokegrenade",
    "decoy",
    "planted_c4",
    "world",
    "worldspawn",
}


def normalize_weapon(raw_weapon: str | None) -> str:
    w = (raw_weapon or "").strip().lower()
    if w.startswith("weapon_"):
        w = w[7:]
    if "knife" in w or "bayonet" in w:
        return "knife"
    return w or "unknown"


def spherical_angle_deg(pitch1: float, yaw1: float, pitch2: float, yaw2: float) -> float:
    """Compute true 3D angular distance in degrees between two (pitch, yaw) aim directions."""
    p1 = math.radians(pitch1)
    y1 = math.radians(yaw1)
    p2 = math.radians(pitch2)
    y2 = math.radians(yaw2)

    v1x = math.cos(p1) * math.cos(y1)
    v1y = math.cos(p1) * math.sin(y1)
    v1z = math.sin(p1)

    v2x = math.cos(p2) * math.cos(y2)
    v2y = math.cos(p2) * math.sin(y2)
    v2z = math.sin(p2)

    dot = max(-1.0, min(1.0, v1x * v2x + v1y * v2y + v1z * v2z))
    return math.degrees(math.acos(dot))


def compute_flick_from_samples(
    samples: list[tuple[int, float, float]],
    kill_tick: int,
    tickrate: float = 64.0,
) -> tuple[float, float]:
    """Compute (flick_angle_deg, peak_speed_deg_s) from [(tick, pitch, yaw), ...] prior to kill_tick.

    Uses kill_tick - 1 (or closest tick <= kill_tick) as anchor to minimize post-shot recoil contamination.
    """
    if len(samples) < 2:
        return 0.0, 0.0

    # Keep only ticks <= kill_tick and sort chronologically
    pts = sorted((s for s in samples if s[0] <= kill_tick), key=lambda x: x[0])
    if len(pts) < 2:
        return 0.0, 0.0

    # Prefer tick right before/at shot release (kill_tick - 1) if present to avoid weapon recoil kick
    anchor = pts[-1]
    if anchor[0] == kill_tick and len(pts) >= 2 and pts[-2][0] == kill_tick - 1:
        anchor = pts[-2]
        pts = pts[:-1]

    if len(pts) < 2:
        return 0.0, 0.0

    # 1. Net flick angle: max angular shift from any earlier sample (at least 2 ticks earlier) to anchor
    anchor_tick, anchor_p, anchor_y = anchor
    max_angle = 0.0
    for t, p, y in pts[:-1]:
        if anchor_tick - t < 2:
            continue
        ang = spherical_angle_deg(p, y, anchor_p, anchor_y)
        if ang > max_angle:
            max_angle = ang

    # 2. Peak angular velocity over short 2..4 tick sliding steps
    peak_speed = 0.0
    n = len(pts)
    for i in range(n - 1):
        t1, p1, y1 = pts[i]
        for j in range(i + 1, min(n, i + 5)):
            t2, p2, y2 = pts[j]
            dt_ticks = t2 - t1
            if dt_ticks < 2:
                continue
            dt_s = dt_ticks / tickrate
            ang = spherical_angle_deg(p1, y1, p2, y2)
            spd = ang / dt_s
            if spd > peak_speed:
                peak_speed = spd

    return round(max_angle, 2), round(peak_speed, 1)


def decompress_demo_file(src_path: Path, dest_dem_path: Path) -> Path:
    """Decompress .dem.zst / .dem.gz or copy .dem to dest_dem_path."""
    dest_dem_path.parent.mkdir(parents=True, exist_ok=True)
    name_low = src_path.name.lower()
    if name_low.endswith(".zst"):
        dctx = zstd.ZstdDecompressor()
        with src_path.open("rb") as fin, dest_dem_path.open("wb") as fout:
            dctx.copy_stream(fin, fout)
        return dest_dem_path
    if name_low.endswith(".gz"):
        with gzip.open(src_path, "rb") as fin, dest_dem_path.open("wb") as fout:
            shutil.copyfileobj(fin, fout)
        return dest_dem_path
    if src_path.resolve() != dest_dem_path.resolve():
        shutil.copy2(src_path, dest_dem_path)
    return dest_dem_path


def compress_demo_to_zst(src_path: Path, dest_zst_path: Path, level: int = 3) -> Path:
    """Store a demo compactly as .dem.zst in demos_cache."""
    dest_zst_path.parent.mkdir(parents=True, exist_ok=True)
    name_low = src_path.name.lower()
    if name_low.endswith(".zst"):
        if src_path.resolve() != dest_zst_path.resolve():
            shutil.copy2(src_path, dest_zst_path)
        return dest_zst_path

    cctx = zstd.ZstdCompressor(level=level, threads=-1)
    if name_low.endswith(".gz"):
        with gzip.open(src_path, "rb") as fin, dest_zst_path.open("wb") as fout:
            cctx.copy_stream(fin, fout)
        return dest_zst_path

    with src_path.open("rb") as fin, dest_zst_path.open("wb") as fout:
        cctx.copy_stream(fin, fout)
    return dest_zst_path


def inspect_demo_identity(demo_path: Path) -> dict[str, Any]:
    """Quickly read map_name and player list (steamids & names) from a demo."""
    with tempfile.TemporaryDirectory(prefix="cs2demo_id_") as tmpdir:
        raw_dem = demo_path
        if demo_path.suffix.lower() in (".zst", ".gz"):
            raw_dem = decompress_demo_file(demo_path, Path(tmpdir) / "temp.dem")
        parser = DemoParser(str(raw_dem))
        header = parser.parse_header() or {}
        pinfo = parser.parse_player_info()
        players = []
        if pinfo is not None and len(pinfo) > 0:
            for row in pinfo.to_dict("records"):
                players.append(
                    {
                        "steam_id_64": str(row.get("steamid", "")).strip(),
                        "name": str(row.get("name", "")).strip(),
                    }
                )
        return {
            "map_name": header.get("map_name") or "",
            "players": players,
        }


def _winner_to_team_num(winner_val: Any) -> int | None:
    if winner_val is None or (isinstance(winner_val, float) and math.isnan(winner_val)):
        return None
    s = str(winner_val).strip().upper()
    if s in ("2", "T", "TERRORIST", "TERRORISTS"):
        return 2
    if s in ("3", "CT", "COUNTERTERRORIST", "COUNTER-TERRORIST"):
        return 3
    return None


def _safe_float(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        f = float(val)
        return default if math.isnan(f) else f
    except (ValueError, TypeError):
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    return int(round(_safe_float(val, float(default))))


def _safe_bool(val: Any) -> bool:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return False
    return bool(val)


def _estimate_tickrate(event_dfs: list[Any]) -> float:
    ratios: list[float] = []
    for df in event_dfs:
        if df is None or len(df) < 2:
            continue
        if "tick" not in df.columns or "game_time" not in df.columns:
            continue
        sub = df[["tick", "game_time"]].dropna().sort_values("tick")
        if len(sub) < 2:
            continue
        ticks = sub["tick"].to_numpy(dtype=float)
        times = sub["game_time"].to_numpy(dtype=float)
        for i in range(len(ticks) - 1):
            dt = times[i + 1] - times[i]
            dk = ticks[i + 1] - ticks[i]
            if dt > 2.0 and dk > 50:
                r = dk / dt
                if 30.0 <= r <= 140.0:
                    ratios.append(r)
    if not ratios:
        return 64.0
    med = float(np.median(ratios))
    # Snap cleanly to standard CS2 64.0 or 128.0 if within 2%
    if abs(med - 64.0) < 1.5:
        return 64.0
    if abs(med - 128.0) < 2.5:
        return 128.0
    return round(med, 2)


def _is_match_point(score_a: int, score_b: int) -> bool:
    hi = max(score_a, score_b)
    if hi == 12 and min(score_a, score_b) < 12:
        return True
    # CS2 MR3 OT: win at 16, 19, 22, 25... -> match point at 15, 18, 21, 24...
    if hi >= 15 and (hi - 15) % 3 == 0 and score_a != score_b:
        return True
    return False


def _is_rare_trickshot(kills: list[dict[str, Any]], collateral_count: int) -> bool:
    if not kills or len(kills) >= 3:
        return False
    if collateral_count > 0:
        return True
    for k in kills:
        w = normalize_weapon(k["weapon"])
        if w in ("knife", "taser"):
            return True
        if k["noscope"] and k["in_air"]:
            return True
        if k["in_air"] and k["headshot"]:
            return True
        if k["blind"] and k["through_smoke"]:
            return True
        if k["noscope"] and (k["through_smoke"] or k["blind"] or k["wallbang"]):
            return True
    # Double kill within 3.5s where BOTH kills carry a special modifier
    if len(kills) == 2:
        span = kills[1]["time_s"] - kills[0]["time_s"]
        special = [
            (k["through_smoke"] or k["blind"] or k["in_air"] or k["noscope"] or k["wallbang"])
            for k in kills
        ]
        if span <= 3.5 and all(special):
            return True
    return False


def parse_demo_highlights(
    demo_path: Path,
    match_id: str,
    month_key: str,
    target_steam_ids: set[str] | None = None,
    target_names: set[str] | None = None,
    include_rare_trickshots: bool = True,
    flick_window_ms: int = 250,
    flick_min_angle_deg: float = 12.0,
    flick_min_speed_deg_s: float = 140.0,
    long_range_threshold_m: float = 32.0,
) -> dict[str, Any]:
    """Parse a CS2 .dem / .dem.zst / .dem.gz file and extract all highlight candidates.

    Returns:
        {
            "map_name": str,
            "tickrate": float,
            "demo_end_tick": int,
            "players": [...],
            "highlights": [dict, ...],
        }
    """
    with tempfile.TemporaryDirectory(prefix="cs2demo_parse_") as tmpdir:
        raw_dem = demo_path
        if demo_path.suffix.lower() in (".zst", ".gz"):
            safe_mid = match_id.replace("#", "_")
            raw_dem = decompress_demo_file(demo_path, Path(tmpdir) / f"{safe_mid}.dem")

        parser = DemoParser(str(raw_dem))
        header = parser.parse_header() or {}
        map_name = str(header.get("map_name") or "").strip()

        pinfo_df = parser.parse_player_info()
        players: list[dict[str, str]] = []
        steam_to_name: dict[str, str] = {}
        if pinfo_df is not None and len(pinfo_df) > 0:
            for row in pinfo_df.to_dict("records"):
                sid = str(row.get("steamid", "")).strip()
                nm = str(row.get("name", "")).strip()
                if sid:
                    steam_to_name[sid] = nm
                    players.append({"steam_id_64": sid, "name": nm})

        # Resolve target steam IDs if nicknames provided
        resolved_sids: set[str] | None = None
        if target_steam_ids or target_names:
            resolved_sids = {str(s).strip() for s in (target_steam_ids or set()) if str(s).strip()}
            low_names = {n.strip().lower() for n in (target_names or set()) if n.strip()}
            for sid, nm in steam_to_name.items():
                nm_low = nm.lower()
                if any(tn == nm_low or tn in nm_low or nm_low in tn for tn in low_names):
                    resolved_sids.add(sid)

        events = dict(
            parser.parse_events(
                ["player_death", "round_start", "round_end", "round_freeze_end", "round_officially_ended"],
                player=["team_num", "is_alive", "current_equip_value"],
                other=["total_rounds_played", "is_warmup_period", "game_time"],
            )
        )

        deaths_df = events.get("player_death")
        rstart_df = events.get("round_start")
        rend_df = events.get("round_end")
        rfreeze_df = events.get("round_freeze_end")
        rofficial_df = events.get("round_officially_ended")

        tickrate = _estimate_tickrate([deaths_df, rstart_df, rend_df, rfreeze_df, rofficial_df])

        # Determine demo_end_tick
        end_candidates = [0]
        for df in (rofficial_df, rend_df, deaths_df, rstart_df):
            if df is not None and len(df) > 0 and "tick" in df.columns:
                end_candidates.append(_safe_int(df["tick"].max(), 0))
        demo_end_tick = max(end_candidates)

        if deaths_df is None or len(deaths_df) == 0:
            return {
                "map_name": map_name,
                "tickrate": tickrate,
                "demo_end_tick": demo_end_tick,
                "players": players,
                "highlights": [],
            }

        # Filter out warmup events and find the live match start tick (skipping FACEIT knife round)
        live_start_tick = 0
        if rstart_df is not None and len(rstart_df) > 0:
            rs = rstart_df.copy()
            if "is_warmup_period" in rs.columns:
                rs = rs[rs["is_warmup_period"] != True]  # noqa: E712
            if len(rs) > 0 and "total_rounds_played" in rs.columns:
                r0 = rs[rs["total_rounds_played"] == 0].sort_values("tick")
                if len(r0) > 0:
                    # Last round_start with total_rounds_played == 0 is live Round 1 (after knife round / restart)
                    live_start_tick = _safe_int(r0.iloc[-1]["tick"], 0)

        # Build round metadata table keyed by round_num = total_rounds_played + 1
        rounds_meta: dict[int, dict[str, Any]] = {}
        if rstart_df is not None and len(rstart_df) > 0:
            for row in rstart_df.to_dict("records"):
                if _safe_bool(row.get("is_warmup_period")):
                    continue
                tk = _safe_int(row.get("tick"), 0)
                if tk < live_start_tick:
                    continue
                rnum = _safe_int(row.get("total_rounds_played"), 0) + 1
                if rnum not in rounds_meta or tk > rounds_meta[rnum]["round_start_tick"]:
                    rounds_meta[rnum] = {
                        "round_num": rnum,
                        "round_start_tick": tk,
                        "freeze_end_tick": tk,
                        "round_end_tick": tk,
                        "winner": None,
                    }

        if rfreeze_df is not None and len(rfreeze_df) > 0:
            for row in rfreeze_df.to_dict("records"):
                if _safe_bool(row.get("is_warmup_period")):
                    continue
                tk = _safe_int(row.get("tick"), 0)
                if tk < live_start_tick:
                    continue
                rnum = _safe_int(row.get("total_rounds_played"), 0) + 1
                if rnum in rounds_meta:
                    rounds_meta[rnum]["freeze_end_tick"] = tk

        if rend_df is not None and len(rend_df) > 0:
            for row in rend_df.to_dict("records"):
                if _safe_bool(row.get("is_warmup_period")):
                    continue
                tk = _safe_int(row.get("tick"), 0)
                if tk < live_start_tick:
                    continue
                winner = _winner_to_team_num(row.get("winner"))
                if winner is None:
                    continue
                # In demoparser2, round_end fires AFTER total_rounds_played increments (so round 1 -> 1, round 2 -> 2)
                rnum = _safe_int(row.get("round"), 0) or _safe_int(row.get("total_rounds_played"), 0)
                if rnum <= 0:
                    continue
                if rnum not in rounds_meta:
                    rounds_meta[rnum] = {
                        "round_num": rnum,
                        "round_start_tick": tk,
                        "freeze_end_tick": tk,
                        "round_end_tick": tk,
                        "winner": winner,
                    }
                else:
                    rounds_meta[rnum]["round_end_tick"] = max(rounds_meta[rnum]["round_end_tick"], tk)
                    rounds_meta[rnum]["winner"] = winner

        if rofficial_df is not None and len(rofficial_df) > 0:
            for row in rofficial_df.to_dict("records"):
                if _safe_bool(row.get("is_warmup_period")):
                    continue
                tk = _safe_int(row.get("tick"), 0)
                if tk < live_start_tick:
                    continue
                trp = _safe_int(row.get("total_rounds_played"), 0)
                rnum = trp if trp in rounds_meta else trp + 1
                if rnum in rounds_meta:
                    rounds_meta[rnum]["round_end_tick"] = max(rounds_meta[rnum]["round_end_tick"], tk)

        # Compute cumulative score at the start of each round (tracking CT/T side swaps at halftime R13 & OT)
        score_t = 0
        score_ct = 0
        for rnum in sorted(rounds_meta.keys()):
            if rnum == 13 or (rnum >= 28 and (rnum - 28) % 3 == 0):
                score_ct, score_t = score_t, score_ct
            rm = rounds_meta[rnum]
            rm["score_t_before"] = score_t
            rm["score_ct_before"] = score_ct
            rm["score_text"] = f"{score_ct}-{score_t}"
            if rm["winner"] == 2:
                score_t += 1
            elif rm["winner"] == 3:
                score_ct += 1

        # Group all live deaths by round_num and by (round_num, attacker_steamid)
        deaths_by_round: dict[int, list[dict[str, Any]]] = defaultdict(list)
        kills_by_round_player: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)

        for row in deaths_df.to_dict("records"):
            if _safe_bool(row.get("is_warmup_period")):
                continue
            tk = _safe_int(row.get("tick"), 0)
            if tk < live_start_tick:
                continue
            rnum = _safe_int(row.get("total_rounds_played"), 0) + 1
            att_sid = str(row.get("attacker_steamid") or "").strip()
            vic_sid = str(row.get("user_steamid") or "").strip()
            att_team = _safe_int(row.get("attacker_team_num"), 0)
            vic_team = _safe_int(row.get("user_team_num"), 0)

            d_rec = {
                "tick": tk,
                "time_s": round(tk / tickrate, 3),
                "round_num": rnum,
                "attacker_steamid": att_sid,
                "attacker_name": str(row.get("attacker_name") or steam_to_name.get(att_sid, "")),
                "attacker_team": att_team,
                "victim_steamid": vic_sid,
                "victim_name": str(row.get("user_name") or steam_to_name.get(vic_sid, "")),
                "victim_team": vic_team,
                "weapon": str(row.get("weapon") or "unknown"),
                "headshot": _safe_bool(row.get("headshot")),
                "through_smoke": _safe_bool(row.get("thrusmoke")),
                "blind": _safe_bool(row.get("attackerblind")),
                "in_air": _safe_bool(row.get("attackerinair")),
                "noscope": _safe_bool(row.get("noscope")),
                "wallbang": _safe_int(row.get("penetrated"), 0) > 0,
                "distance_m": round(_safe_float(row.get("distance"), 0.0), 1),
                "attacker_equip": _safe_float(row.get("attacker_current_equip_value"), 0.0),
                "victim_equip": _safe_float(row.get("user_current_equip_value"), 0.0),
            }
            deaths_by_round[rnum].append(d_rec)

            # Valid enemy kill by attacker
            if not att_sid or att_sid == vic_sid:
                continue
            if att_team and vic_team and att_team == vic_team:
                continue
            if resolved_sids is not None and att_sid not in resolved_sids:
                continue
            kills_by_round_player[(rnum, att_sid)].append(d_rec)

        # Filter to candidate (round_num, attacker_steamid) pairs
        candidates: list[tuple[int, str, str, list[dict[str, Any]], int]] = []
        for (rnum, att_sid), klist in sorted(kills_by_round_player.items()):
            klist.sort(key=lambda x: x["tick"])

            # Collateral detection: 2+ bullet kills on exact same tick
            tick_counts = Counter(
                k["tick"] for k in klist if normalize_weapon(k["weapon"]) not in NON_BULLET_WEAPONS
            )
            collateral_count = sum(1 for cnt in tick_counts.values() if cnt >= 2)

            if len(klist) >= 3:
                cat = "5K" if len(klist) >= 5 else f"{len(klist)}K"
                candidates.append((rnum, att_sid, cat, klist, collateral_count))
            elif include_rare_trickshots and _is_rare_trickshot(klist, collateral_count):
                candidates.append((rnum, att_sid, "TRICKSHOT", klist, collateral_count))

        if not candidates:
            return {
                "map_name": map_name,
                "tickrate": tickrate,
                "demo_end_tick": demo_end_tick,
                "players": players,
                "highlights": [],
            }

        # Collect ticks needed for flick analysis & clutch alive tracking in a single parse_ticks call
        flick_window_ticks = max(4, int(round((flick_window_ms / 1000.0) * tickrate)))
        ticks_needed: set[int] = set()
        candidate_rounds = {rnum for rnum, _, _, _, _ in candidates}

        for _, _, _, klist, _ in candidates:
            for k in klist:
                kt = k["tick"]
                for t in range(max(1, kt - flick_window_ticks), kt + 1):
                    ticks_needed.add(t)

        for rnum in candidate_rounds:
            for d in deaths_by_round.get(rnum, []):
                ticks_needed.add(max(1, d["tick"] - 1))
                ticks_needed.add(d["tick"] + 1)

        # Fetch pitch/yaw/is_alive/team_num once for all needed ticks
        aim_by_player_tick: dict[tuple[str, int], tuple[float, float]] = {}
        alive_by_tick: dict[int, list[tuple[str, int, bool]]] = defaultdict(list)

        if ticks_needed:
            sorted_ticks = sorted(ticks_needed)
            tdf = parser.parse_ticks(["pitch", "yaw", "is_alive", "team_num"], ticks=sorted_ticks)
            if tdf is not None and len(tdf) > 0:
                for row in tdf.itertuples(index=False):
                    sid = str(getattr(row, "steamid", "")).strip()
                    tk = int(getattr(row, "tick", 0))
                    pitch = _safe_float(getattr(row, "pitch", 0.0), 0.0)
                    yaw = _safe_float(getattr(row, "yaw", 0.0), 0.0)
                    is_alive = _safe_bool(getattr(row, "is_alive", False))
                    tnum = _safe_int(getattr(row, "team_num", 0), 0)
                    aim_by_player_tick[(sid, tk)] = (pitch, yaw)
                    alive_by_tick[tk].append((sid, tnum, is_alive))

        # Assemble structured highlight records
        highlights: list[dict[str, Any]] = []
        for rnum, att_sid, category, klist, collateral_count in candidates:
            rm = rounds_meta.get(rnum, {})
            att_name = klist[0]["attacker_name"] or steam_to_name.get(att_sid, att_sid)
            att_team = klist[0]["attacker_team"]

            # Compute per-kill flick metrics
            flick_max_deg = 0.0
            flick_max_deg_s = 0.0
            flick_kills_count = 0
            kills_detail: list[dict[str, Any]] = []

            for k in klist:
                kt = k["tick"]
                samples = []
                for t in range(max(1, kt - flick_window_ticks), kt + 1):
                    py = aim_by_player_tick.get((att_sid, t))
                    if py is not None:
                        samples.append((t, py[0], py[1]))
                f_deg, f_spd = compute_flick_from_samples(samples, kt, tickrate=tickrate)
                is_flick = f_deg >= flick_min_angle_deg and f_spd >= flick_min_speed_deg_s
                if is_flick:
                    flick_kills_count += 1
                if f_deg > flick_max_deg:
                    flick_max_deg = f_deg
                if f_spd > flick_max_deg_s:
                    flick_max_deg_s = f_spd

                k_copy = dict(k)
                k_copy["weapon_norm"] = normalize_weapon(k["weapon"])
                k_copy["flick_deg"] = f_deg
                k_copy["flick_deg_s"] = f_spd
                k_copy["is_flick"] = is_flick
                kills_detail.append(k_copy)

            # Clutch 1vX detection from alive snapshots at every death in the round
            clutch_vs = 0
            round_deaths = sorted(deaths_by_round.get(rnum, []), key=lambda x: x["tick"])
            check_ticks = sorted({max(1, d["tick"] - 1) for d in round_deaths} | {d["tick"] + 1 for d in round_deaths})
            for ct in check_ticks:
                snap = alive_by_tick.get(ct)
                if not snap:
                    continue
                target_alive = False
                teammates_alive = 0
                enemies_alive = 0
                for sid, tnum, alive in snap:
                    if not alive or tnum not in (2, 3):
                        continue
                    if sid == att_sid:
                        target_alive = True
                    elif tnum == att_team:
                        teammates_alive += 1
                    else:
                        enemies_alive += 1
                if target_alive and teammates_alive == 0 and enemies_alive >= 1:
                    if enemies_alive > clutch_vs:
                        clutch_vs = enemies_alive

            clutch_won = clutch_vs > 0 and rm.get("winner") is not None and rm.get("winner") == att_team

            # Tempo & burst metrics
            kill_ticks = [k["tick"] for k in klist]
            first_tick = kill_ticks[0]
            last_tick = kill_ticks[-1]
            span_s = round((last_tick - first_tick) / tickrate, 2)
            gaps = [(kill_ticks[i + 1] - kill_ticks[i]) / tickrate for i in range(len(kill_ticks) - 1)]
            max_gap_s = round(max(gaps, default=0.0), 2)
            if len(kill_ticks) >= 3:
                best_burst_s = round(
                    min((kill_ticks[i + 2] - kill_ticks[i]) / tickrate for i in range(len(kill_ticks) - 2)),
                    2,
                )
            else:
                best_burst_s = span_s

            # Weapons & modifiers
            weapons_norm = [normalize_weapon(k["weapon"]) for k in klist]
            primary_weapon = Counter(weapons_norm).most_common(1)[0][0]
            headshots = sum(1 for k in klist if k["headshot"])
            through_smoke = sum(1 for k in klist if k["through_smoke"])
            blind_kills = sum(1 for k in klist if k["blind"])
            in_air_kills = sum(1 for k in klist if k["in_air"])
            noscope_kills = sum(1 for k in klist if k["noscope"])
            wallbang_kills = sum(1 for k in klist if k["wallbang"])
            long_range_hs = sum(
                1 for k in klist if k["headshot"] and k["distance_m"] >= long_range_threshold_m
            )

            avg_att_equip = round(sum(k["attacker_equip"] for k in klist) / len(klist), 1)
            avg_enemy_equip = round(sum(k["victim_equip"] for k in klist) / len(klist), 1)

            score_ct_b = rm.get("score_ct_before", 0)
            score_t_b = rm.get("score_t_before", 0)
            is_pistol = rnum in (1, 13)
            is_overtime = rnum >= 25
            is_match_point = _is_match_point(score_ct_b, score_t_b)

            # Unique ID includes steam_id suffix only if multiple players parsed (testing)
            suffix = "" if resolved_sids is not None and len(resolved_sids) <= 1 else f":{att_sid[-4:]}"
            highlight_id = f"{match_id}:r{rnum}:{category}{suffix}"

            highlights.append(
                {
                    "highlight_id": highlight_id,
                    "match_id": match_id,
                    "month_key": month_key,
                    "player_name": att_name,
                    "steam_id_64": att_sid,
                    "map_name": map_name,
                    "round_num": rnum,
                    "score_text": rm.get("score_text", ""),
                    "category": category,
                    "kills_count": len(klist),
                    "primary_weapon": primary_weapon,
                    "weapons": weapons_norm,
                    "kills_detail": kills_detail,
                    "span_s": span_s,
                    "best_burst_s": best_burst_s,
                    "max_gap_s": max_gap_s,
                    "flick_max_deg": flick_max_deg,
                    "flick_max_deg_s": flick_max_deg_s,
                    "flick_kills_count": flick_kills_count,
                    "headshots": headshots,
                    "through_smoke": through_smoke,
                    "blind_kills": blind_kills,
                    "in_air_kills": in_air_kills,
                    "noscope_kills": noscope_kills,
                    "wallbang_kills": wallbang_kills,
                    "collateral_count": collateral_count,
                    "long_range_hs": long_range_hs,
                    "clutch_vs": clutch_vs,
                    "clutch_won": clutch_won,
                    "is_pistol_round": is_pistol,
                    "is_overtime": is_overtime,
                    "is_match_point": is_match_point,
                    "avg_attacker_equip": avg_att_equip,
                    "avg_enemy_equip": avg_enemy_equip,
                    "tickrate": tickrate,
                    "demo_end_tick": demo_end_tick,
                    "round_start_tick": rm.get("freeze_end_tick") or rm.get("round_start_tick") or first_tick,
                    "first_kill_tick": first_tick,
                    "last_kill_tick": last_tick,
                    "round_end_tick": rm.get("round_end_tick") or last_tick,
                }
            )

        return {
            "map_name": map_name,
            "tickrate": tickrate,
            "demo_end_tick": demo_end_tick,
            "players": players,
            "highlights": highlights,
        }
