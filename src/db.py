"""SQLite database schema and repository helpers."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS players (
    player_id TEXT PRIMARY KEY,
    nickname TEXT NOT NULL,
    steam_id_64 TEXT,
    elo INTEGER,
    updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY,
    player_id TEXT,
    nickname TEXT,
    steam_id_64 TEXT,
    map_name TEXT,
    started_at INTEGER,
    finished_at INTEGER,
    month_key TEXT,              -- YYYY-MM derived from finished_at/started_at
    score_text TEXT,             -- e.g. "13-9"
    result TEXT,                 -- "win" / "loss" / NULL
    lobby_elo INTEGER,
    kills INTEGER DEFAULT 0,
    deaths INTEGER DEFAULT 0,
    triple_kills INTEGER DEFAULT 0,
    quadro_kills INTEGER DEFAULT 0,
    penta_kills INTEGER DEFAULT 0,
    has_multikill INTEGER DEFAULT 0,
    match_url TEXT,
    demo_resource_url TEXT,
    demo_status TEXT DEFAULT 'pending', -- pending | need_manual | downloaded | parsed | expired | pruned | error
    demo_local_path TEXT,
    demo_error TEXT,
    parsed_at INTEGER,
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_matches_month ON matches(month_key);
CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(demo_status);

CREATE TABLE IF NOT EXISTS twitch_vods (
    vod_id TEXT PRIMARY KEY,     -- numeric string without 'v', e.g. "2960364030"
    channel TEXT NOT NULL,
    title TEXT,
    url TEXT NOT NULL,
    started_at INTEGER NOT NULL,
    duration_s INTEGER NOT NULL,
    ended_at INTEGER NOT NULL,
    detected_delay_s INTEGER DEFAULT 0,
    thumbnail TEXT,
    updated_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_vods_window ON twitch_vods(started_at, ended_at);

CREATE TABLE IF NOT EXISTS twitch_clips (
    clip_id TEXT PRIMARY KEY,
    channel TEXT NOT NULL,
    title TEXT,
    url TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    duration_s REAL DEFAULT 0,
    view_count INTEGER DEFAULT 0,
    updated_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_clips_created ON twitch_clips(created_at);

CREATE TABLE IF NOT EXISTS highlights (
    highlight_id TEXT PRIMARY KEY,   -- "{match_id}:r{round_num}:{category}"
    match_id TEXT NOT NULL REFERENCES matches(match_id) ON DELETE CASCADE,
    month_key TEXT NOT NULL,
    player_name TEXT,
    steam_id_64 TEXT,
    map_name TEXT,
    round_num INTEGER NOT NULL,
    score_text TEXT,
    category TEXT NOT NULL,          -- "3K" | "4K" | "5K" | "TRICKSHOT"
    kills_count INTEGER NOT NULL,
    primary_weapon TEXT,
    weapons_json TEXT NOT NULL,      -- list of weapon names
    kills_detail_json TEXT NOT NULL, -- per-kill tick, time, victim, weapon, modifiers, flick
    span_s REAL NOT NULL,
    best_burst_s REAL NOT NULL,
    max_gap_s REAL NOT NULL,
    flick_max_deg REAL DEFAULT 0,
    flick_max_deg_s REAL DEFAULT 0,
    flick_kills_count INTEGER DEFAULT 0,
    headshots INTEGER DEFAULT 0,
    through_smoke INTEGER DEFAULT 0,
    blind_kills INTEGER DEFAULT 0,
    in_air_kills INTEGER DEFAULT 0,
    noscope_kills INTEGER DEFAULT 0,
    wallbang_kills INTEGER DEFAULT 0,
    collateral_count INTEGER DEFAULT 0,
    long_range_hs INTEGER DEFAULT 0,
    clutch_vs INTEGER DEFAULT 0,
    clutch_won INTEGER DEFAULT 0,
    is_pistol_round INTEGER DEFAULT 0,
    is_overtime INTEGER DEFAULT 0,
    is_match_point INTEGER DEFAULT 0,
    avg_attacker_equip REAL DEFAULT 0,
    avg_enemy_equip REAL DEFAULT 0,
    tickrate REAL DEFAULT 64.0,
    demo_end_tick INTEGER DEFAULT 0,
    round_start_tick INTEGER DEFAULT 0,
    first_kill_tick INTEGER DEFAULT 0,
    last_kill_tick INTEGER DEFAULT 0,
    round_end_tick INTEGER DEFAULT 0,
    est_first_kill_unix INTEGER,
    est_last_kill_unix INTEGER,
    -- Twitch VOD match
    twitch_vod_id TEXT,
    twitch_vod_url TEXT,
    twitch_vod_title TEXT,
    vod_delay_s INTEGER DEFAULT 0,
    vod_start_s INTEGER,
    vod_end_s INTEGER,
    custom_vod_start_s INTEGER,      -- user override in dashboard
    custom_vod_end_s INTEGER,        -- user override in dashboard
    -- Twitch Clip match
    twitch_clip_id TEXT,
    twitch_clip_url TEXT,
    twitch_clip_title TEXT,
    twitch_clip_views INTEGER DEFAULT 0,
    -- Scoring
    score REAL DEFAULT 0,
    score_breakdown_json TEXT DEFAULT '{}',
    -- Selection / Top-10
    selected INTEGER DEFAULT 0,
    selected_rank INTEGER,           -- 1..10 (1 = #1 best, 10 = #10)
    editor_note TEXT DEFAULT '',
    updated_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_hl_month_score ON highlights(month_key, score DESC);
CREATE INDEX IF NOT EXISTS idx_hl_match ON highlights(match_id);
CREATE INDEX IF NOT EXISTS idx_hl_selected ON highlights(month_key, selected, selected_rank);
"""


def now_ts() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def month_key_from_ts(ts: int | None) -> str:
    if not ts:
        return datetime.now(timezone.utc).strftime("%Y-%m")
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m")


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)

    # ---------- Players ----------

    def upsert_player(self, player_id: str, nickname: str, steam_id_64: str | None, elo: int | None) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO players (player_id, nickname, steam_id_64, elo, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(player_id) DO UPDATE SET
                    nickname=excluded.nickname,
                    steam_id_64=COALESCE(excluded.steam_id_64, players.steam_id_64),
                    elo=COALESCE(excluded.elo, players.elo),
                    updated_at=excluded.updated_at
                """,
                (player_id, nickname, steam_id_64, elo, now_ts()),
            )

    def get_known_steam_ids(self) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT steam_id_64 FROM players WHERE steam_id_64 IS NOT NULL AND steam_id_64 != ''"
            ).fetchall()
            return [r["steam_id_64"] for r in rows]

    # ---------- Matches ----------

    def upsert_match(self, m: dict[str, Any]) -> None:
        ts_ref = m.get("finished_at") or m.get("started_at")
        m_key = m.get("month_key") or month_key_from_ts(ts_ref)
        has_mk = 1 if (
            (m.get("triple_kills") or 0)
            + (m.get("quadro_kills") or 0)
            + (m.get("penta_kills") or 0)
            > 0
            or m.get("has_multikill")
        ) else 0
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO matches (
                    match_id, player_id, nickname, steam_id_64, map_name,
                    started_at, finished_at, month_key, score_text, result,
                    lobby_elo, kills, deaths, triple_kills, quadro_kills, penta_kills,
                    has_multikill, match_url, demo_resource_url, demo_status,
                    demo_local_path, demo_error, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(match_id) DO UPDATE SET
                    player_id=COALESCE(excluded.player_id, matches.player_id),
                    nickname=COALESCE(excluded.nickname, matches.nickname),
                    steam_id_64=COALESCE(excluded.steam_id_64, matches.steam_id_64),
                    map_name=COALESCE(excluded.map_name, matches.map_name),
                    started_at=COALESCE(excluded.started_at, matches.started_at),
                    finished_at=COALESCE(excluded.finished_at, matches.finished_at),
                    month_key=COALESCE(excluded.month_key, matches.month_key),
                    score_text=COALESCE(excluded.score_text, matches.score_text),
                    result=COALESCE(excluded.result, matches.result),
                    lobby_elo=COALESCE(excluded.lobby_elo, matches.lobby_elo),
                    kills=CASE WHEN excluded.kills > 0 THEN excluded.kills ELSE matches.kills END,
                    deaths=CASE WHEN excluded.deaths > 0 THEN excluded.deaths ELSE matches.deaths END,
                    triple_kills=MAX(excluded.triple_kills, matches.triple_kills),
                    quadro_kills=MAX(excluded.quadro_kills, matches.quadro_kills),
                    penta_kills=MAX(excluded.penta_kills, matches.penta_kills),
                    has_multikill=MAX(excluded.has_multikill, matches.has_multikill),
                    match_url=COALESCE(excluded.match_url, matches.match_url),
                    demo_resource_url=COALESCE(excluded.demo_resource_url, matches.demo_resource_url),
                    demo_local_path=COALESCE(excluded.demo_local_path, matches.demo_local_path)
                """,
                (
                    m["match_id"],
                    m.get("player_id"),
                    m.get("nickname"),
                    m.get("steam_id_64"),
                    m.get("map_name"),
                    m.get("started_at"),
                    m.get("finished_at"),
                    m_key,
                    m.get("score_text"),
                    m.get("result"),
                    m.get("lobby_elo"),
                    m.get("kills", 0),
                    m.get("deaths", 0),
                    m.get("triple_kills", 0),
                    m.get("quadro_kills", 0),
                    m.get("penta_kills", 0),
                    has_mk,
                    m.get("match_url"),
                    m.get("demo_resource_url"),
                    m.get("demo_status", "pending"),
                    m.get("demo_local_path"),
                    m.get("demo_error"),
                    now_ts(),
                ),
            )

    def update_match_demo_state(
        self,
        match_id: str,
        status: str,
        local_path: str | None = None,
        error: str | None = None,
        parsed_at: int | None = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE matches
                SET demo_status = ?,
                    demo_local_path = COALESCE(?, demo_local_path),
                    demo_error = ?,
                    parsed_at = COALESCE(?, parsed_at)
                WHERE match_id = ?
                """,
                (status, local_path, error, parsed_at, match_id),
            )

    def clear_match_demo_path(self, match_id: str, status: str = "pruned") -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE matches SET demo_status = ?, demo_local_path = NULL WHERE match_id = ?",
                (status, match_id),
            )

    def get_match(self, match_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM matches WHERE match_id = ?", (match_id,)).fetchone()
            return dict(row) if row else None

    def list_matches(
        self,
        month_key: str | None = None,
        only_multikill: bool = False,
        statuses: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if month_key:
            clauses.append("month_key = ?")
            params.append(month_key)
        if only_multikill:
            clauses.append("has_multikill = 1")
        if statuses:
            placeholders = ",".join("?" for _ in statuses)
            clauses.append(f"demo_status IN ({placeholders})")
            params.extend(statuses)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM matches {where} ORDER BY COALESCE(finished_at, started_at, created_at) DESC",
                params,
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------- Twitch VODs & Clips ----------

    def upsert_vod(self, vod: dict[str, Any]) -> None:
        started_at = int(vod["started_at"])
        duration_s = int(vod["duration_s"])
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO twitch_vods (
                    vod_id, channel, title, url, started_at, duration_s, ended_at,
                    detected_delay_s, thumbnail, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(vod_id) DO UPDATE SET
                    title=excluded.title,
                    url=excluded.url,
                    started_at=excluded.started_at,
                    duration_s=excluded.duration_s,
                    ended_at=excluded.ended_at,
                    detected_delay_s=excluded.detected_delay_s,
                    thumbnail=COALESCE(excluded.thumbnail, twitch_vods.thumbnail),
                    updated_at=excluded.updated_at
                """,
                (
                    str(vod["vod_id"]).lstrip("v"),
                    vod["channel"],
                    vod.get("title"),
                    vod["url"],
                    started_at,
                    duration_s,
                    started_at + duration_s,
                    int(vod.get("detected_delay_s", 0)),
                    vod.get("thumbnail"),
                    now_ts(),
                ),
            )

    def get_existing_vod_ids(self) -> set[str]:
        with self.connect() as conn:
            rows = conn.execute("SELECT vod_id FROM twitch_vods").fetchall()
            return {r["vod_id"] for r in rows}

    def list_vods(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM twitch_vods ORDER BY started_at DESC").fetchall()
            return [dict(r) for r in rows]

    def find_vod_for_timestamp(self, unix_ts: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM twitch_vods
                WHERE started_at <= ? AND ended_at >= ?
                ORDER BY started_at DESC
                LIMIT 1
                """,
                (unix_ts, unix_ts),
            ).fetchone()
            return dict(row) if row else None

    def upsert_clip(self, clip: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO twitch_clips (
                    clip_id, channel, title, url, created_at, duration_s, view_count, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(clip_id) DO UPDATE SET
                    title=excluded.title,
                    url=excluded.url,
                    created_at=excluded.created_at,
                    duration_s=excluded.duration_s,
                    view_count=MAX(excluded.view_count, twitch_clips.view_count),
                    updated_at=excluded.updated_at
                """,
                (
                    str(clip["clip_id"]),
                    clip["channel"],
                    clip.get("title"),
                    clip["url"],
                    int(clip["created_at"]),
                    float(clip.get("duration_s", 0.0)),
                    int(clip.get("view_count", 0)),
                    now_ts(),
                ),
            )

    def find_clip_for_window(self, start_unix: int, end_unix: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM twitch_clips
                WHERE created_at >= ? AND created_at <= ?
                ORDER BY view_count DESC
                LIMIT 1
                """,
                (start_unix, end_unix),
            ).fetchone()
            return dict(row) if row else None

    # ---------- Highlights ----------

    def upsert_highlight(self, h: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO highlights (
                    highlight_id, match_id, month_key, player_name, steam_id_64,
                    map_name, round_num, score_text, category, kills_count,
                    primary_weapon, weapons_json, kills_detail_json,
                    span_s, best_burst_s, max_gap_s,
                    flick_max_deg, flick_max_deg_s, flick_kills_count,
                    headshots, through_smoke, blind_kills, in_air_kills,
                    noscope_kills, wallbang_kills, collateral_count, long_range_hs,
                    clutch_vs, clutch_won, is_pistol_round, is_overtime, is_match_point,
                    avg_attacker_equip, avg_enemy_equip,
                    tickrate, demo_end_tick, round_start_tick, first_kill_tick,
                    last_kill_tick, round_end_tick,
                    est_first_kill_unix, est_last_kill_unix,
                    twitch_vod_id, twitch_vod_url, twitch_vod_title, vod_delay_s,
                    vod_start_s, vod_end_s,
                    twitch_clip_id, twitch_clip_url, twitch_clip_title, twitch_clip_views,
                    score, score_breakdown_json, updated_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?
                )
                ON CONFLICT(highlight_id) DO UPDATE SET
                    month_key=excluded.month_key,
                    player_name=excluded.player_name,
                    steam_id_64=excluded.steam_id_64,
                    map_name=excluded.map_name,
                    score_text=excluded.score_text,
                    category=excluded.category,
                    kills_count=excluded.kills_count,
                    primary_weapon=excluded.primary_weapon,
                    weapons_json=excluded.weapons_json,
                    kills_detail_json=excluded.kills_detail_json,
                    span_s=excluded.span_s,
                    best_burst_s=excluded.best_burst_s,
                    max_gap_s=excluded.max_gap_s,
                    flick_max_deg=excluded.flick_max_deg,
                    flick_max_deg_s=excluded.flick_max_deg_s,
                    flick_kills_count=excluded.flick_kills_count,
                    headshots=excluded.headshots,
                    through_smoke=excluded.through_smoke,
                    blind_kills=excluded.blind_kills,
                    in_air_kills=excluded.in_air_kills,
                    noscope_kills=excluded.noscope_kills,
                    wallbang_kills=excluded.wallbang_kills,
                    collateral_count=excluded.collateral_count,
                    long_range_hs=excluded.long_range_hs,
                    clutch_vs=excluded.clutch_vs,
                    clutch_won=excluded.clutch_won,
                    is_pistol_round=excluded.is_pistol_round,
                    is_overtime=excluded.is_overtime,
                    is_match_point=excluded.is_match_point,
                    avg_attacker_equip=excluded.avg_attacker_equip,
                    avg_enemy_equip=excluded.avg_enemy_equip,
                    tickrate=excluded.tickrate,
                    demo_end_tick=excluded.demo_end_tick,
                    round_start_tick=excluded.round_start_tick,
                    first_kill_tick=excluded.first_kill_tick,
                    last_kill_tick=excluded.last_kill_tick,
                    round_end_tick=excluded.round_end_tick,
                    est_first_kill_unix=COALESCE(excluded.est_first_kill_unix, highlights.est_first_kill_unix),
                    est_last_kill_unix=COALESCE(excluded.est_last_kill_unix, highlights.est_last_kill_unix),
                    twitch_vod_id=COALESCE(excluded.twitch_vod_id, highlights.twitch_vod_id),
                    twitch_vod_url=COALESCE(excluded.twitch_vod_url, highlights.twitch_vod_url),
                    twitch_vod_title=COALESCE(excluded.twitch_vod_title, highlights.twitch_vod_title),
                    vod_delay_s=COALESCE(excluded.vod_delay_s, highlights.vod_delay_s),
                    vod_start_s=COALESCE(excluded.vod_start_s, highlights.vod_start_s),
                    vod_end_s=COALESCE(excluded.vod_end_s, highlights.vod_end_s),
                    twitch_clip_id=COALESCE(excluded.twitch_clip_id, highlights.twitch_clip_id),
                    twitch_clip_url=COALESCE(excluded.twitch_clip_url, highlights.twitch_clip_url),
                    twitch_clip_title=COALESCE(excluded.twitch_clip_title, highlights.twitch_clip_title),
                    twitch_clip_views=MAX(COALESCE(excluded.twitch_clip_views, 0), highlights.twitch_clip_views),
                    score=excluded.score,
                    score_breakdown_json=excluded.score_breakdown_json,
                    updated_at=excluded.updated_at
                """,
                (
                    h["highlight_id"],
                    h["match_id"],
                    h["month_key"],
                    h.get("player_name"),
                    h.get("steam_id_64"),
                    h.get("map_name"),
                    int(h["round_num"]),
                    h.get("score_text"),
                    h["category"],
                    int(h["kills_count"]),
                    h.get("primary_weapon"),
                    json.dumps(h.get("weapons", []), ensure_ascii=False),
                    json.dumps(h.get("kills_detail", []), ensure_ascii=False),
                    float(h["span_s"]),
                    float(h["best_burst_s"]),
                    float(h["max_gap_s"]),
                    float(h.get("flick_max_deg", 0.0)),
                    float(h.get("flick_max_deg_s", 0.0)),
                    int(h.get("flick_kills_count", 0)),
                    int(h.get("headshots", 0)),
                    int(h.get("through_smoke", 0)),
                    int(h.get("blind_kills", 0)),
                    int(h.get("in_air_kills", 0)),
                    int(h.get("noscope_kills", 0)),
                    int(h.get("wallbang_kills", 0)),
                    int(h.get("collateral_count", 0)),
                    int(h.get("long_range_hs", 0)),
                    int(h.get("clutch_vs", 0)),
                    int(bool(h.get("clutch_won", False))),
                    int(bool(h.get("is_pistol_round", False))),
                    int(bool(h.get("is_overtime", False))),
                    int(bool(h.get("is_match_point", False))),
                    float(h.get("avg_attacker_equip", 0.0)),
                    float(h.get("avg_enemy_equip", 0.0)),
                    float(h.get("tickrate", 64.0)),
                    int(h.get("demo_end_tick", 0)),
                    int(h.get("round_start_tick", 0)),
                    int(h.get("first_kill_tick", 0)),
                    int(h.get("last_kill_tick", 0)),
                    int(h.get("round_end_tick", 0)),
                    h.get("est_first_kill_unix"),
                    h.get("est_last_kill_unix"),
                    h.get("twitch_vod_id"),
                    h.get("twitch_vod_url"),
                    h.get("twitch_vod_title"),
                    int(h.get("vod_delay_s", 0)),
                    h.get("vod_start_s"),
                    h.get("vod_end_s"),
                    h.get("twitch_clip_id"),
                    h.get("twitch_clip_url"),
                    h.get("twitch_clip_title"),
                    int(h.get("twitch_clip_views", 0)),
                    float(h.get("score", 0.0)),
                    json.dumps(h.get("score_breakdown", {}), ensure_ascii=False),
                    now_ts(),
                ),
            )

    def update_highlight_twitch(
        self,
        highlight_id: str,
        vod: dict[str, Any] | None,
        vod_start_s: int | None,
        vod_end_s: int | None,
        clip: dict[str, Any] | None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE highlights
                SET twitch_vod_id = ?,
                    twitch_vod_url = ?,
                    twitch_vod_title = ?,
                    vod_delay_s = ?,
                    vod_start_s = ?,
                    vod_end_s = ?,
                    twitch_clip_id = ?,
                    twitch_clip_url = ?,
                    twitch_clip_title = ?,
                    twitch_clip_views = ?,
                    updated_at = ?
                WHERE highlight_id = ?
                """,
                (
                    vod["vod_id"] if vod else None,
                    vod["url"] if vod else None,
                    vod["title"] if vod else None,
                    int(vod.get("detected_delay_s", 0)) if vod else 0,
                    vod_start_s,
                    vod_end_s,
                    clip["clip_id"] if clip else None,
                    clip["url"] if clip else None,
                    clip["title"] if clip else None,
                    int(clip.get("view_count", 0)) if clip else 0,
                    now_ts(),
                    highlight_id,
                ),
            )

    def update_highlight_score(self, highlight_id: str, score: float, breakdown: dict[str, Any]) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE highlights
                SET score = ?, score_breakdown_json = ?, updated_at = ?
                WHERE highlight_id = ?
                """,
                (round(float(score), 2), json.dumps(breakdown, ensure_ascii=False), now_ts(), highlight_id),
            )

    def update_highlight_trim(
        self,
        highlight_id: str,
        custom_start_s: int | None,
        custom_end_s: int | None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE highlights
                SET custom_vod_start_s = ?, custom_vod_end_s = ?, updated_at = ?
                WHERE highlight_id = ?
                """,
                (custom_start_s, custom_end_s, now_ts(), highlight_id),
            )

    def update_highlight_selection(
        self,
        highlight_id: str,
        selected: bool,
        selected_rank: int | None = None,
        editor_note: str | None = None,
    ) -> None:
        with self.connect() as conn:
            if editor_note is not None:
                conn.execute(
                    """
                    UPDATE highlights
                    SET selected = ?, selected_rank = ?, editor_note = ?, updated_at = ?
                    WHERE highlight_id = ?
                    """,
                    (1 if selected else 0, selected_rank, editor_note, now_ts(), highlight_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE highlights
                    SET selected = ?, selected_rank = ?, updated_at = ?
                    WHERE highlight_id = ?
                    """,
                    (1 if selected else 0, selected_rank, now_ts(), highlight_id),
                )

    def save_month_selection_order(self, month_key: str, ordered_ids: list[str]) -> None:
        """Save ordered selection list where index 0 = #10 (or lowest rank) ... last = #1,
        OR caller passes list ordered from #1 (best) to #N. Here we expect #1 first (rank 1..N)."""
        with self.connect() as conn:
            conn.execute(
                "UPDATE highlights SET selected = 0, selected_rank = NULL WHERE month_key = ?",
                (month_key,),
            )
            ts = now_ts()
            for rank, hid in enumerate(ordered_ids, start=1):
                conn.execute(
                    """
                    UPDATE highlights
                    SET selected = 1, selected_rank = ?, updated_at = ?
                    WHERE highlight_id = ?
                    """,
                    (rank, ts, hid),
                )

    def get_highlight(self, highlight_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT h.*, m.demo_local_path, m.demo_status, m.match_url, m.lobby_elo,
                       m.started_at AS match_started_at, m.finished_at AS match_finished_at
                FROM highlights h
                JOIN matches m ON m.match_id = h.match_id
                WHERE h.highlight_id = ?
                """,
                (highlight_id,),
            ).fetchone()
            return self._hydrate_highlight(dict(row)) if row else None

    def list_highlights(
        self,
        month_key: str | None = None,
        map_name: str | None = None,
        category: str | None = None,
        weapon: str | None = None,
        vod_filter: str | None = None,  # "all" | "vod" | "offstream"
        only_selected: bool = False,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if month_key and month_key != "all":
            clauses.append("h.month_key = ?")
            params.append(month_key)
        if map_name and map_name != "all":
            clauses.append("h.map_name = ?")
            params.append(map_name)
        if category and category != "all":
            clauses.append("h.category = ?")
            params.append(category)
        if weapon and weapon != "all":
            clauses.append("h.primary_weapon = ?")
            params.append(weapon)
        if vod_filter == "vod":
            clauses.append("h.twitch_vod_id IS NOT NULL")
        elif vod_filter == "offstream":
            clauses.append("h.twitch_vod_id IS NULL")
        if only_selected:
            clauses.append("h.selected = 1")

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order = (
            "ORDER BY h.selected_rank ASC, h.score DESC"
            if only_selected
            else "ORDER BY h.score DESC, h.kills_count DESC, h.best_burst_s ASC"
        )
        limit_sql = f"LIMIT {int(limit)}" if limit else ""

        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT h.*, m.demo_local_path, m.demo_status, m.match_url, m.lobby_elo,
                       m.started_at AS match_started_at, m.finished_at AS match_finished_at
                FROM highlights h
                JOIN matches m ON m.match_id = h.match_id
                {where}
                {order}
                {limit_sql}
                """,
                params,
            ).fetchall()
            return [self._hydrate_highlight(dict(r)) for r in rows]

    def list_months(self) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT month_key FROM (
                    SELECT month_key FROM highlights
                    UNION
                    SELECT month_key FROM matches WHERE month_key IS NOT NULL
                )
                ORDER BY month_key DESC
                """
            ).fetchall()
            return [r["month_key"] for r in rows if r["month_key"]]

    def get_summary_stats(self, month_key: str | None = None) -> dict[str, Any]:
        clause = "WHERE month_key = ?" if month_key and month_key != "all" else ""
        params = [month_key] if clause else []
        with self.connect() as conn:
            m_total = conn.execute(f"SELECT COUNT(*) FROM matches {clause}", params).fetchone()[0]
            m_mk = conn.execute(
                f"SELECT COUNT(*) FROM matches {clause + (' AND' if clause else 'WHERE')} has_multikill = 1",
                params,
            ).fetchone()[0]
            m_parsed = conn.execute(
                f"SELECT COUNT(*) FROM matches {clause + (' AND' if clause else 'WHERE')} demo_status IN ('parsed','pruned')",
                params,
            ).fetchone()[0]
            m_manual = conn.execute(
                f"SELECT COUNT(*) FROM matches {clause + (' AND' if clause else 'WHERE')} has_multikill = 1 AND demo_status IN ('pending','need_manual')",
                params,
            ).fetchone()[0]
            h_total = conn.execute(f"SELECT COUNT(*) FROM highlights {clause}", params).fetchone()[0]
            h_vod = conn.execute(
                f"SELECT COUNT(*) FROM highlights {clause + (' AND' if clause else 'WHERE')} twitch_vod_id IS NOT NULL",
                params,
            ).fetchone()[0]
            h_selected = conn.execute(
                f"SELECT COUNT(*) FROM highlights {clause + (' AND' if clause else 'WHERE')} selected = 1",
                params,
            ).fetchone()[0]
            vods_total = conn.execute("SELECT COUNT(*) FROM twitch_vods").fetchone()[0]
            clips_total = conn.execute("SELECT COUNT(*) FROM twitch_clips").fetchone()[0]
            return {
                "matches_total": m_total,
                "matches_with_multikill": m_mk,
                "matches_parsed": m_parsed,
                "matches_needing_demo": m_manual,
                "highlights_total": h_total,
                "highlights_with_vod": h_vod,
                "highlights_offstream": h_total - h_vod,
                "highlights_selected": h_selected,
                "twitch_vods_indexed": vods_total,
                "twitch_clips_indexed": clips_total,
            }

    @staticmethod
    def _hydrate_highlight(d: dict[str, Any]) -> dict[str, Any]:
        d["weapons"] = json.loads(d.get("weapons_json") or "[]")
        d["kills_detail"] = json.loads(d.get("kills_detail_json") or "[]")
        d["score_breakdown"] = json.loads(d.get("score_breakdown_json") or "{}")
        d["effective_vod_start_s"] = (
            d["custom_vod_start_s"] if d.get("custom_vod_start_s") is not None else d.get("vod_start_s")
        )
        d["effective_vod_end_s"] = (
            d["custom_vod_end_s"] if d.get("custom_vod_end_s") is not None else d.get("vod_end_s")
        )
        return d
