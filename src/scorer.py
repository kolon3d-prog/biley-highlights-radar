"""Transparent, YAML-configurable CS2 highlight scoring engine."""
from __future__ import annotations

import math
from typing import Any


def score_highlight(h: dict[str, Any], cfg: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    """Calculate total highlight score and detailed factor breakdown from raw metrics + scoring.yaml."""
    kills = int(h.get("kills_count", 0))
    kills_key = min(5, max(1, kills))

    # 1. Base kill score
    kills_cfg = cfg.get("kills_base", {})
    base_pts = float(kills_cfg.get(kills_key, kills_cfg.get(str(kills_key), 25.0)))

    # 2. Tempo / burst speed + dead-air gap penalty
    tempo_cfg = cfg.get("tempo", {})
    best_burst = float(h.get("best_burst_s", h.get("span_s", 10.0)))
    max_gap = float(h.get("max_gap_s", 0.0))

    fast_s = float(tempo_cfg.get("fast_span_s", 2.0))
    slow_s = float(tempo_cfg.get("slow_span_s", 16.0))
    max_burst = float(tempo_cfg.get("max_burst_bonus", 22.0))

    if kills <= 1:
        burst_pts = 0.0
    elif best_burst <= fast_s:
        burst_pts = max_burst
    elif best_burst >= slow_s:
        burst_pts = 0.0
    else:
        ratio = 1.0 - (best_burst - fast_s) / max(0.1, (slow_s - fast_s))
        burst_pts = max_burst * ratio

    pen_gap = float(tempo_cfg.get("penalty_gap_s", 15.0))
    pen_rate = float(tempo_cfg.get("penalty_per_extra_sec", 0.45))
    pen_max = float(tempo_cfg.get("max_gap_penalty", 14.0))
    gap_penalty = 0.0
    if max_gap > pen_gap:
        gap_penalty = -min(pen_max, (max_gap - pen_gap) * pen_rate)

    # 3. Flick score
    flick_cfg = cfg.get("flick", {})
    f_deg = float(h.get("flick_max_deg", 0.0))
    f_spd = float(h.get("flick_max_deg_s", 0.0))
    f_cnt = int(h.get("flick_kills_count", 0))

    flick_pts = 0.0
    if f_deg >= float(flick_cfg.get("min_angle_deg", 12.0)) and f_spd >= float(flick_cfg.get("min_speed_deg_s", 140.0)):
        best_flick = (
            f_deg * float(flick_cfg.get("angle_weight", 0.28))
            + f_spd * float(flick_cfg.get("speed_weight", 0.015))
        )
        best_flick = min(float(flick_cfg.get("max_best_flick_bonus", 24.0)), best_flick)
        extra_cnt = max(0, f_cnt - 1)
        extra_flick = min(
            float(flick_cfg.get("max_extra_flick_bonus", 10.5)),
            extra_cnt * float(flick_cfg.get("extra_flick_kill_bonus", 3.5)),
        )
        flick_pts = best_flick + extra_flick

    # 4. CS2 Kill Modifiers
    mod_cfg = cfg.get("modifiers", {})
    hs = int(h.get("headshots", 0))
    smoke = int(h.get("through_smoke", 0))
    blind = int(h.get("blind_kills", 0))
    air = int(h.get("in_air_kills", 0))
    noscope = int(h.get("noscope_kills", 0))
    wallbang = int(h.get("wallbang_kills", 0))
    collat = int(h.get("collateral_count", 0))
    long_hs = int(h.get("long_range_hs", 0))

    hs_pts = hs * float(mod_cfg.get("headshot_per_kill", 2.5))
    all_hs_pts = float(mod_cfg.get("all_headshots_bonus", 8.0)) if (kills >= 3 and hs == kills) else 0.0
    smoke_pts = smoke * float(mod_cfg.get("through_smoke_per_kill", 9.0))
    blind_pts = blind * float(mod_cfg.get("blind_per_kill", 11.0))
    air_pts = air * float(mod_cfg.get("in_air_per_kill", 12.0))
    noscope_pts = noscope * float(mod_cfg.get("noscope_per_kill", 11.0))
    wallbang_pts = wallbang * float(mod_cfg.get("wallbang_per_kill", 7.5))
    collat_pts = collat * float(mod_cfg.get("collateral_bonus", 18.0))
    long_hs_pts = long_hs * float(mod_cfg.get("long_range_hs_bonus", 3.0))

    modifiers_pts = (
        hs_pts + all_hs_pts + smoke_pts + blind_pts + air_pts
        + noscope_pts + wallbang_pts + collat_pts + long_hs_pts
    )

    # 5. Weapon style bonus (average across kills)
    w_cfg = cfg.get("weapons", {})
    weapons = h.get("weapons") or ([h.get("primary_weapon")] if h.get("primary_weapon") else [])
    if weapons:
        weapon_pts = sum(float(w_cfg.get(str(w).lower(), 0.0)) for w in weapons) / len(weapons)
    else:
        weapon_pts = 0.0

    # 6. Context: clutch 1vX, overtime/matchpoint, eco hero, anti-eco
    ctx_cfg = cfg.get("context", {})
    clutch_vs = min(5, max(0, int(h.get("clutch_vs", 0))))
    clutch_won = bool(h.get("clutch_won", False))
    clutch_pts = 0.0
    if clutch_vs > 0:
        c_map = ctx_cfg.get("clutch_won_bonus", {})
        c_raw = float(c_map.get(clutch_vs, c_map.get(str(clutch_vs), 0.0)))
        clutch_pts = c_raw if clutch_won else c_raw * float(ctx_cfg.get("clutch_lost_multiplier", 0.25))

    pressure_pts = 0.0
    if bool(h.get("is_overtime", False)):
        pressure_pts += float(ctx_cfg.get("overtime_bonus", 7.0))
    if bool(h.get("is_match_point", False)):
        pressure_pts += float(ctx_cfg.get("match_point_bonus", 5.0))

    is_pistol = bool(h.get("is_pistol_round", False))
    att_eq = float(h.get("avg_attacker_equip", 0.0))
    en_eq = float(h.get("avg_enemy_equip", 0.0))

    eco_hero_pts = 0.0
    if (
        not is_pistol
        and att_eq > 0
        and en_eq >= float(ctx_cfg.get("eco_hero_enemy_min_equip", 3500))
        and att_eq <= float(ctx_cfg.get("eco_hero_attacker_max_equip", 2000))
    ):
        eco_hero_pts = float(ctx_cfg.get("eco_hero_bonus", 10.0))

    subtotal = base_pts + burst_pts + gap_penalty + flick_pts + modifiers_pts + weapon_pts + clutch_pts + pressure_pts + eco_hero_pts

    anti_eco_mult = 1.0
    if (
        not is_pistol
        and 0 < en_eq < float(ctx_cfg.get("anti_eco_enemy_equip_threshold", 1800))
    ):
        anti_eco_mult = float(ctx_cfg.get("anti_eco_multiplier", 0.72))

    # 7. Twitch Clip crowd-validation boost
    tw_cfg = cfg.get("twitch", {})
    twitch_pts = 0.0
    if h.get("twitch_clip_id") or h.get("twitch_clip_url"):
        views = max(0, int(h.get("twitch_clip_views", 0)))
        tw_raw = (
            float(tw_cfg.get("matched_clip_base_bonus", 6.0))
            + math.log10(views + 1.0) * float(tw_cfg.get("matched_clip_views_log_weight", 1.8))
        )
        twitch_pts = min(float(tw_cfg.get("max_clip_bonus", 12.0)), tw_raw)

    total = max(0.0, subtotal * anti_eco_mult + twitch_pts)

    breakdown = {
        "kills_base": round(base_pts, 2),
        "tempo_burst": round(burst_pts, 2),
        "tempo_gap_penalty": round(gap_penalty, 2),
        "flick": round(flick_pts, 2),
        "modifiers": round(modifiers_pts, 2),
        "modifiers_detail": {
            "headshots": round(hs_pts, 2),
            "all_hs": round(all_hs_pts, 2),
            "through_smoke": round(smoke_pts, 2),
            "blind": round(blind_pts, 2),
            "in_air": round(air_pts, 2),
            "noscope": round(noscope_pts, 2),
            "wallbang": round(wallbang_pts, 2),
            "collateral": round(collat_pts, 2),
            "long_range_hs": round(long_hs_pts, 2),
        },
        "weapon": round(weapon_pts, 2),
        "clutch": round(clutch_pts, 2),
        "pressure": round(pressure_pts, 2),
        "eco_hero": round(eco_hero_pts, 2),
        "anti_eco_multiplier": round(anti_eco_mult, 2),
        "twitch_clip_boost": round(twitch_pts, 2),
        "total": round(total, 2),
    }
    return round(total, 2), breakdown
