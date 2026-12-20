"""Integration test of CS2 demo parser against an optional local CS2 .dem file (read-only)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

from src.demo_parser import parse_demo_highlights
from src.scorer import score_highlight

_ENV_DEMO = os.getenv("SAMPLE_CS2_DEMO", "").strip()
REAL_DEMO = Path(_ENV_DEMO) if _ENV_DEMO else None
SCORING_CFG = yaml.safe_load((Path(__file__).resolve().parent.parent / "scoring.yaml").read_text(encoding="utf-8"))


@pytest.mark.skipif(not REAL_DEMO or not REAL_DEMO.exists(), reason="Set SAMPLE_CS2_DEMO env var to run real .dem integration test")
def test_parse_real_cs2_demo_end_to_end():
    assert REAL_DEMO is not None
    res = parse_demo_highlights(
        demo_path=REAL_DEMO,
        match_id="test-real-demo",
        month_key="2026-12",
        target_steam_ids=None,  # parse all players to verify extraction on a real CS2 demo
        target_names=None,
        include_rare_trickshots=True,
    )
    assert res["map_name"]
    assert res["tickrate"] in (64.0, 128.0)
    assert res["demo_end_tick"] > 10000
    assert len(res["players"]) >= 10
    assert len(res["highlights"]) >= 1

    # Score every extracted highlight and ensure valid non-zero scores & exact round score alignment
    scored = []
    for h in res["highlights"]:
        sc, brk = score_highlight(h, SCORING_CFG)
        assert sc > 0
        assert brk["total"] == sc
        assert h["first_kill_tick"] > 0
        assert h["last_kill_tick"] >= h["first_kill_tick"]
        a, b = (int(x) for x in h["score_text"].split("-"))
        assert a + b == h["round_num"] - 1
        scored.append((sc, h))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_sc, top_h = scored[0]
    assert top_sc >= 30.0
    assert top_h["category"] in ("3K", "4K", "5K", "TRICKSHOT")
