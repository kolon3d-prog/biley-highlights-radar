"""Unit tests for CS2 highlight scoring formula and 3D flick math."""
from __future__ import annotations

from pathlib import Path

import yaml

from src.demo_parser import compute_flick_from_samples, normalize_weapon, spherical_angle_deg
from src.scorer import score_highlight

SCORING_CFG = yaml.safe_load((Path(__file__).resolve().parent.parent / "scoring.yaml").read_text(encoding="utf-8"))


def _base_hl(**overrides):
    h = {
        "kills_count": 3,
        "category": "3K",
        "primary_weapon": "ak47",
        "weapons": ["ak47", "ak47", "ak47"],
        "span_s": 5.0,
        "best_burst_s": 5.0,
        "max_gap_s": 3.0,
        "flick_max_deg": 0.0,
        "flick_max_deg_s": 0.0,
        "flick_kills_count": 0,
        "headshots": 1,
        "through_smoke": 0,
        "blind_kills": 0,
        "in_air_kills": 0,
        "noscope_kills": 0,
        "wallbang_kills": 0,
        "collateral_count": 0,
        "long_range_hs": 0,
        "clutch_vs": 0,
        "clutch_won": False,
        "is_pistol_round": False,
        "is_overtime": False,
        "is_match_point": False,
        "avg_attacker_equip": 4500.0,
        "avg_enemy_equip": 4200.0,
        "twitch_clip_id": None,
        "twitch_clip_views": 0,
    }
    h.update(overrides)
    return h


def test_spherical_angle_yaw_wraparound():
    # Across ±180 seam: -179 deg to +179 deg is 2 deg, NOT 358 deg!
    ang = spherical_angle_deg(0.0, -179.0, 0.0, 179.0)
    assert abs(ang - 2.0) < 0.01

    # 45 degree horizontal flick
    ang45 = spherical_angle_deg(0.0, 10.0, 0.0, 55.0)
    assert abs(ang45 - 45.0) < 0.01


def test_compute_flick_ignores_recoil_tick_and_measures_speed():
    # Steady aim at yaw=0 until tick 100, then snaps 40 deg in 4 ticks (~62.5 ms -> 640 deg/s),
    # then recoil jumps pitch by +12 on kill tick 105
    samples = [
        (96, 0.0, 0.0),
        (98, 0.0, 0.0),
        (100, 0.0, 0.0),
        (102, 0.0, 20.0),
        (104, 0.0, 40.0),
        (105, -12.0, 40.0),  # recoil tick
    ]
    ang, spd = compute_flick_from_samples(samples, kill_tick=105, tickrate=64.0)
    assert 39.5 <= ang <= 40.5
    assert spd >= 600.0


def test_normalize_weapon_knives():
    assert normalize_weapon("knife_karambit") == "knife"
    assert normalize_weapon("weapon_bayonet") == "knife"
    assert normalize_weapon("weapon_usp_silencer") == "usp_silencer"


def test_ace_beats_4k_beats_3k():
    s3, _ = score_highlight(_base_hl(kills_count=3, weapons=["ak47"] * 3), SCORING_CFG)
    s4, _ = score_highlight(_base_hl(kills_count=4, weapons=["ak47"] * 4), SCORING_CFG)
    s5, _ = score_highlight(_base_hl(kills_count=5, weapons=["ak47"] * 5), SCORING_CFG)
    assert s5 > s4 > s3


def test_fast_burst_beats_stretched_round():
    fast, b_fast = score_highlight(_base_hl(best_burst_s=1.8, max_gap_s=1.0), SCORING_CFG)
    slow, b_slow = score_highlight(_base_hl(best_burst_s=18.0, max_gap_s=35.0), SCORING_CFG)
    assert fast > slow + 20.0
    assert b_fast["tempo_burst"] > 0
    assert b_slow["tempo_gap_penalty"] < 0


def test_modifiers_and_flick_boost_score():
    plain, _ = score_highlight(_base_hl(), SCORING_CFG)
    insane, brk = score_highlight(
        _base_hl(
            headshots=3,
            through_smoke=1,
            blind_kills=1,
            in_air_kills=1,
            flick_max_deg=48.0,
            flick_max_deg_s=520.0,
            flick_kills_count=2,
            clutch_vs=3,
            clutch_won=True,
            is_overtime=True,
            twitch_clip_id="clip123",
            twitch_clip_views=500,
        ),
        SCORING_CFG,
    )
    assert insane > plain + 70.0
    assert brk["modifiers_detail"]["all_hs"] > 0
    assert brk["flick"] > 15.0
    assert brk["clutch"] == 18.0
    assert brk["twitch_clip_boost"] > 6.0


def test_anti_eco_penalizes_buy_round_but_not_pistol_round():
    # Farming eco with MP9 on a regular round gets penalized
    buy_vs_buy, b1 = score_highlight(_base_hl(avg_enemy_equip=4000, is_pistol_round=False), SCORING_CFG)
    buy_vs_eco, b2 = score_highlight(_base_hl(avg_enemy_equip=900, is_pistol_round=False), SCORING_CFG)
    pistol_round, b3 = score_highlight(
        _base_hl(primary_weapon="usp_silencer", weapons=["usp_silencer"] * 3, avg_enemy_equip=900, is_pistol_round=True),
        SCORING_CFG,
    )
    assert b1["anti_eco_multiplier"] == 1.0
    assert b2["anti_eco_multiplier"] < 1.0
    assert buy_vs_eco < buy_vs_buy
    assert b3["anti_eco_multiplier"] == 1.0
    assert pistol_round > buy_vs_eco


def test_eco_hero_bonus_deagle_vs_fullbuy():
    eco_hero, brk = score_highlight(
        _base_hl(primary_weapon="deagle", weapons=["deagle"] * 3, avg_attacker_equip=1050, avg_enemy_equip=4600),
        SCORING_CFG,
    )
    assert brk["eco_hero"] == 10.0
    assert brk["weapon"] == 9.0
    assert eco_hero > 60.0
