"""Tests for DB, Twitch VOD delay sync, pruning, HLAE export, and FastAPI endpoints."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from src.config import load_config
from src.db import Database
from src.exporter import export_selected_highlights
from src.pipeline import HighlightPipeline, compute_wall_clock_window, extract_match_id_from_filename
from src.twitch_client import detect_stream_delay_s
from src.web.app import create_app


def _make_test_env(tmp_path: Path):
    base_dir = Path(__file__).resolve().parent.parent
    cfg = load_config(base_dir=base_dir)
    cfg.raw["storage"]["db_path"] = str(tmp_path / "test.db")
    cfg.raw["storage"]["demos_inbox_dir"] = str(tmp_path / "inbox")
    cfg.raw["storage"]["demos_cache_dir"] = str(tmp_path / "cache")
    cfg.raw["storage"]["exports_dir"] = str(tmp_path / "exports")
    cfg.ensure_dirs()
    db = Database(cfg.db_path)
    pipe = HighlightPipeline(cfg, db)
    return cfg, db, pipe


def test_detect_stream_delay_from_title():
    assert detect_stream_delay_s("🔴 THIS 35 YEAR OLD DESTROYS FACEIT 🔴 15s DELAY 🔴") == 15
    assert detect_stream_delay_s("Grinding elo delay: 30 sec") == 30
    assert detect_stream_delay_s("🔴 720hz OLED GAMEPLAY 🔴 DAY 16") == 0


def test_extract_match_id_from_filename():
    p = Path("1-a1b2c3d4-e5f6-7890-abcd-ef1234567890.dem.zst")
    assert extract_match_id_from_filename(p) == "1-a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    assert extract_match_id_from_filename(Path("random_match.dem")) is None


def test_wall_clock_sync_and_vod_delay_matching(tmp_path: Path):
    cfg, db, pipe = _make_test_env(tmp_path)

    # Stream starts at 1_700_000_000, duration 4h, 15s delay
    vod_start = 1_700_000_000
    db.upsert_vod(
        {
            "vod_id": "2960364030",
            "channel": "bileyiwnl",
            "title": "FACEIT GRIND 15s DELAY",
            "url": "https://www.twitch.tv/videos/2960364030",
            "started_at": vod_start,
            "duration_s": 14400,
            "detected_delay_s": 15,
        }
    )
    # Viewer clipped it 40 seconds after the kills
    match_finished = vod_start + 3600  # 1 hour into stream
    # Highlight occurred 600s before match end (tick 64000 vs end 102400 at 64 tick)
    est_first, est_last = compute_wall_clock_window(
        {"started_at": match_finished - 2000, "finished_at": match_finished},
        first_kill_tick=64000,
        last_kill_tick=64320,  # 5s span
        demo_end_tick=102400,  # 600s after first_kill_tick
        tickrate=64.0,
    )
    assert est_first == match_finished - 600
    assert est_last == est_first + 5

    db.upsert_clip(
        {
            "clip_id": "clip_999",
            "channel": "bileyiwnl",
            "title": "INSANE 4K",
            "url": "https://www.twitch.tv/bileyiwnl/clip/TestClip",
            "created_at": est_last + 45,
            "duration_s": 25.0,
            "view_count": 320,
        }
    )

    h = {
        "est_first_kill_unix": est_first,
        "est_last_kill_unix": est_last,
    }
    pipe._attach_twitch_match(h)
    # Expected VOD offset: (3600 - 600) + 15s delay - 25s buffer = 2990
    assert h["twitch_vod_id"] == "2960364030"
    assert h["vod_start_s"] == 2990
    assert h["vod_end_s"] == 3000 + 5 + 15 + 25  # 3045
    assert h["twitch_clip_id"] == "clip_999"
    assert h["twitch_clip_views"] == 320


def test_pruning_export_and_fastapi_dashboard(tmp_path: Path):
    cfg, db, pipe = _make_test_env(tmp_path)

    # Create 2 matches with dummy .dem files in cache
    demo1 = cfg.demos_cache_dir / "m1.dem"
    demo2 = cfg.demos_cache_dir / "m2.dem"
    demo1.write_bytes(b"DEMO_DATA_1")
    demo2.write_bytes(b"DEMO_DATA_2")

    for mid, dpath in [("m1", demo1), ("m2", demo2)]:
        db.upsert_match(
            {
                "match_id": mid,
                "map_name": "de_anubis",
                "finished_at": 1_797_000_000,
                "month_key": "2026-12",
                "has_multikill": True,
                "demo_status": "parsed",
                "demo_local_path": str(dpath),
            }
        )

    db.upsert_highlight(
        {
            "highlight_id": "m1:r12:4K",
            "match_id": "m1",
            "month_key": "2026-12",
            "player_name": "Biley-iwnl-",
            "steam_id_64": "76561198000000001",
            "map_name": "de_anubis",
            "round_num": 12,
            "score_text": "6-5",
            "category": "4K",
            "kills_count": 4,
            "primary_weapon": "deagle",
            "weapons": ["deagle"] * 4,
            "kills_detail": [
                {"tick": 40000, "weapon": "deagle", "weapon_norm": "deagle", "victim_name": "enemy1", "headshot": True, "is_flick": True, "flick_deg": 42.0, "flick_deg_s": 510.0}
            ],
            "span_s": 3.2,
            "best_burst_s": 2.1,
            "max_gap_s": 1.2,
            "flick_max_deg": 42.0,
            "flick_max_deg_s": 510.0,
            "flick_kills_count": 2,
            "headshots": 4,
            "clutch_vs": 2,
            "clutch_won": True,
            "tickrate": 64.0,
            "first_kill_tick": 40000,
            "last_kill_tick": 40205,
            "round_start_tick": 38000,
            "round_end_tick": 41000,
            "twitch_vod_id": "2960364030",
            "twitch_vod_url": "https://www.twitch.tv/videos/2960364030",
            "vod_start_s": 1200,
            "vod_end_s": 1255,
            "score": 95.5,
            "score_breakdown": {"kills_base": 52.0, "total": 95.5},
        }
    )
    db.upsert_highlight(
        {
            "highlight_id": "m2:r5:3K",
            "match_id": "m2",
            "month_key": "2026-12",
            "player_name": "Biley-iwnl-",
            "map_name": "de_mirage",
            "round_num": 5,
            "category": "3K",
            "kills_count": 3,
            "primary_weapon": "mp9",
            "weapons": ["mp9"] * 3,
            "kills_detail": [],
            "span_s": 28.0,
            "best_burst_s": 28.0,
            "max_gap_s": 20.0,
            "score": 24.0,
            "score_breakdown": {"kills_base": 32.0, "total": 24.0},
        }
    )

    # Test FastAPI dashboard endpoints
    app = create_app(cfg, db)
    client = TestClient(app)

    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "BILEY TOP-10" in r_root.text

    r_ov = client.get("/api/overview?month=2026-12")
    assert r_ov.status_code == 200
    assert r_ov.json()["stats"]["highlights_total"] == 2

    # Update custom trim
    r_trim = client.post(
        "/api/highlights/m1:r12:4K/trim",
        json={"custom_vod_start_s": 1210, "custom_vod_end_s": 1250},
    )
    assert r_trim.status_code == 200
    assert r_trim.json()["highlight"]["effective_vod_start_s"] == 1210

    # Save Top selection (only m1:r12:4K)
    r_sel = client.post("/api/selection/2026-12", json={"ordered_ids": ["m1:r12:4K"]})
    assert r_sel.status_code == 200
    assert len(r_sel.json()["selected"]) == 1

    # Prune keeping only Top-1 per month -> m1 survives, m2 gets pruned!
    prune_res = pipe.prune_weak_demos(keep_top_per_month=1)
    assert prune_res["deleted_files"] == 1
    assert demo1.exists()
    assert not demo2.exists()

    # Export Top-10 (without network Twitch download) -> verify .dem, HLAE cfg, HLAE_GUIDE.txt, manifest.json
    exp = export_selected_highlights(cfg, db, "2026-12", download_twitch=False)
    out_dir = Path(exp["export_dir"])
    assert (out_dir / "manifest.json").exists()
    assert (out_dir / "HLAE_GUIDE.txt").exists()
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["count"] == 1
    item = manifest["highlights"][0]
    assert item["rank"] == 1
    assert item["vod_slice_s"] == [1210, 1250]
    assert (out_dir / item["files"]["demo_file"]).exists()
    assert (out_dir / item["files"]["hlae_cfg"]).exists()
    cfg_txt = (out_dir / item["files"]["hlae_cfg"]).read_text(encoding="utf-8")
    assert "demo_gototick 39680" in cfg_txt
    assert 'spec_player "Biley-iwnl-"' in cfg_txt

    # Verify English localization across API errors, overview default_language, and HLAE export
    r_bad_trim_en = client.post(
        "/api/highlights/m1:r12:4K/trim",
        headers={"X-Lang": "en"},
        json={"custom_vod_start_s": 1300, "custom_vod_end_s": 1200},
    )
    assert r_bad_trim_en.status_code == 400
    assert "End timestamp must be after start" in r_bad_trim_en.json()["detail"]

    exp_en = export_selected_highlights(cfg, db, "2026-12", download_twitch=False, overwrite=True, lang="en")
    out_dir_en = Path(exp_en["export_dir"])
    guide_en = (out_dir_en / "HLAE_GUIDE.txt").read_text(encoding="utf-8")
    assert "Copy demos/" in guide_en
    assert "Key ticks" in guide_en
    assert "Скопируй" not in guide_en
