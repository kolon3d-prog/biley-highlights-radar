"""Regression tests for FACEIT sync: calendar-month lookback, BO3 multi-map stats, and ISO timestamps."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config import load_config
from src.db import Database
from src.faceit_client import _normalize_timestamp
from src.pipeline import HighlightPipeline, compute_since_unix, extract_match_id_from_filename


def test_normalize_timestamp_parses_iso8601_and_millis():
    # FACEIT returns Created At as ISO-8601 and Match Finished At as epoch ms
    ts_iso = _normalize_timestamp("2026-12-16T18:57:27.932Z")
    ts_ms = _normalize_timestamp(1797447447000)
    assert ts_iso == 1797447447
    assert ts_ms == 1797447447


def test_default_lookback_covers_full_previous_calendar_month():
    # On Dec 20, 2026, default lookback must cover ALL of November 2026 (including Nov 9 Ace!)
    now_dec20 = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)
    base_dir = Path(__file__).resolve().parent.parent
    cfg = load_config(base_dir=base_dir)
    since_ts = compute_since_unix(cfg.faceit, now=now_dec20)
    nov_1 = int(datetime(2026, 11, 1, 0, 0, tzinfo=timezone.utc).timestamp())
    nov_9_ace = int(datetime(2026, 11, 9, 15, 21, tzinfo=timezone.utc).timestamp())
    assert since_ts <= nov_1
    assert since_ts <= nov_9_ace


def test_bo3_multimap_preserves_multikill_map_and_demo_url(tmp_path: Path):
    base_dir = Path(__file__).resolve().parent.parent
    cfg = load_config(base_dir=base_dir)
    cfg.raw["storage"]["db_path"] = str(tmp_path / "bo3.db")
    cfg.raw["storage"]["demos_inbox_dir"] = str(tmp_path / "inbox")
    cfg.raw["storage"]["demos_cache_dir"] = str(tmp_path / "cache")
    cfg.raw["storage"]["exports_dir"] = str(tmp_path / "exports")
    cfg.raw["faceit"]["downloads_api_mode"] = "off"
    cfg.faceit_api_key = "dummy-key"
    cfg.ensure_dirs()
    db = Database(cfg.db_path)
    pipe = HighlightPipeline(cfg, db)

    bo3_mid = "1-7fd50a0c-1521-48ee-a90e-ed30256e33de"
    nov9_mid = "1-6db9ad98-45a1-4c81-9a45-5e65001e9550"
    nov19_mid = "1-fb9ba5b6-2059-41eb-ac1a-e4382c100219"

    nov24_ts = int(datetime(2026, 11, 24, 20, 29, tzinfo=timezone.utc).timestamp())
    nov9_ts = int(datetime(2026, 11, 9, 15, 21, tzinfo=timezone.utc).timestamp())
    nov19_ts = int(datetime(2026, 11, 19, 16, 40, tzinfo=timezone.utc).timestamp())

    fake_client = MagicMock()
    fake_client.__enter__.return_value = fake_client
    fake_client.get_player_by_nickname.return_value = {
        "player_id": "pid-biley",
        "nickname": "Biley-iwnl-",
        "steam_id_64": "76561199106102216",
        "elo": 3226,
    }
    # Notice newest-first order: BO3 Map 2 (de_ancient, 3K+4K) comes BEFORE Map 1 (de_inferno, 0)!
    fake_client.get_recent_match_stats.return_value = [
        {
            "match_id": bo3_mid,
            "map_round": 2,
            "best_of": 3,
            "map_name": "de_ancient",
            "started_at": nov24_ts - 2400,
            "finished_at": nov24_ts,
            "score_text": "5 / 13",
            "result": "loss",
            "kills": 20,
            "deaths": 14,
            "triple_kills": 1,
            "quadro_kills": 1,
            "penta_kills": 0,
            "has_multikill": True,
            "match_url": f"https://www.faceit.com/en/cs2/room/{bo3_mid}",
        },
        {
            "match_id": bo3_mid,
            "map_round": 1,
            "best_of": 3,
            "map_name": "de_inferno",
            "started_at": nov24_ts - 5000,
            "finished_at": nov24_ts - 2600,
            "score_text": "8 / 13",
            "result": "loss",
            "kills": 12,
            "deaths": 16,
            "triple_kills": 0,
            "quadro_kills": 0,
            "penta_kills": 0,
            "has_multikill": False,
            "match_url": f"https://www.faceit.com/en/cs2/room/{bo3_mid}",
        },
        {
            "match_id": nov19_mid,
            "map_round": 1,
            "best_of": 1,
            "map_name": "de_dust2",
            "started_at": nov19_ts - 2000,
            "finished_at": nov19_ts,
            "score_text": "13 / 7",
            "result": "win",
            "kills": 27,
            "deaths": 11,
            "triple_kills": 3,
            "quadro_kills": 0,
            "penta_kills": 1,
            "has_multikill": True,
            "match_url": f"https://www.faceit.com/en/cs2/room/{nov19_mid}",
        },
        {
            "match_id": nov9_mid,
            "map_round": 1,
            "best_of": 1,
            "map_name": "de_nuke",
            "started_at": nov9_ts - 2000,
            "finished_at": nov9_ts,
            "score_text": "13 / 9",
            "result": "win",
            "kills": 29,
            "deaths": 12,
            "triple_kills": 3,
            "quadro_kills": 0,
            "penta_kills": 1,
            "has_multikill": True,
            "match_url": f"https://www.faceit.com/en/cs2/room/{nov9_mid}",
        },
    ]
    fake_client.get_match_history.return_value = [
        {"match_id": bo3_mid, "started_at": nov24_ts - 5000, "finished_at": nov24_ts, "match_url": f"https://www.faceit.com/en/cs2/room/{bo3_mid}"},
        {"match_id": nov19_mid, "started_at": nov19_ts - 2000, "finished_at": nov19_ts, "match_url": f"https://www.faceit.com/en/cs2/room/{nov19_mid}"},
        {"match_id": nov9_mid, "started_at": nov9_ts - 2000, "finished_at": nov9_ts, "match_url": f"https://www.faceit.com/en/cs2/room/{nov9_mid}"},
    ]

    def fake_details(mid):
        if mid == bo3_mid:
            return {
                "match_id": bo3_mid,
                "map_name": "de_inferno",
                "started_at": nov24_ts - 5000,
                "finished_at": nov24_ts,
                "score_text": "0-2",
                "lobby_elo": 3300,
                "match_url": f"https://www.faceit.com/en/cs2/room/{bo3_mid}",
                "demo_resource_url": f"https://cdn/{bo3_mid}-1-1.dem.zst",
                "demo_resource_urls": [
                    f"https://cdn/{bo3_mid}-1-1.dem.zst",
                    f"https://cdn/{bo3_mid}-2-1.dem.zst",
                ],
            }
        return {
            "match_id": mid,
            "map_name": "de_nuke" if mid == nov9_mid else "de_dust2",
            "started_at": nov9_ts - 2000 if mid == nov9_mid else nov19_ts - 2000,
            "finished_at": nov9_ts if mid == nov9_mid else nov19_ts,
            "score_text": "13-9",
            "lobby_elo": 3250,
            "match_url": f"https://www.faceit.com/en/cs2/room/{mid}",
            "demo_resource_url": f"https://cdn/{mid}-1-1.dem.zst",
            "demo_resource_urls": [f"https://cdn/{mid}-1-1.dem.zst"],
        }

    fake_client.get_match_details.side_effect = fake_details

    with patch("src.pipeline.FaceitClient", return_value=fake_client):
        pipe.sync_faceit(lookback_days=62)

    nov_mk = db.list_matches(month_key="2026-11", only_multikill=True)
    # Must contain BOTH Nov aces + BO3 Map 2 (de_ancient)!
    assert len(nov_mk) == 3
    aces = [m for m in nov_mk if m["penta_kills"] > 0]
    assert len(aces) == 2

    bo3_ancient = [m for m in nov_mk if m["map_name"] == "de_ancient"]
    assert len(bo3_ancient) == 1
    assert bo3_ancient[0]["triple_kills"] == 1
    assert bo3_ancient[0]["quadro_kills"] == 1
    assert bo3_ancient[0]["demo_resource_url"].endswith("-2-1.dem.zst")

    # Verify inbox filename matching for BO3 map 2 demo file
    assert extract_match_id_from_filename(Path(f"{bo3_mid}-2-1.dem.zst")) == f"{bo3_mid}#m2"
    assert extract_match_id_from_filename(Path(f"{nov9_mid}-1-1.dem.zst")) == nov9_mid
