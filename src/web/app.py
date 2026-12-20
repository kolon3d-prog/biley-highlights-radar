"""FastAPI backend for Biley Top-10 Highlights local web dashboard."""
from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ..config import AppConfig, load_config
from ..db import Database
from ..exporter import export_selected_highlights
from ..i18n import normalize_lang, tr
from ..pipeline import HighlightPipeline

STATIC_DIR = Path(__file__).resolve().parent / "static"


class TrimUpdate(BaseModel):
    custom_vod_start_s: int | None = None
    custom_vod_end_s: int | None = None


class NoteUpdate(BaseModel):
    editor_note: str = ""


class SelectionUpdate(BaseModel):
    ordered_ids: list[str]


class ExportRequest(BaseModel):
    download_twitch: bool = True
    overwrite: bool = False


class JobManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}

    def start(self, kind: str, target_fn: Any, lang: str = "ru") -> dict[str, Any]:
        job_id = uuid.uuid4().hex[:10]
        job = {
            "job_id": job_id,
            "kind": kind,
            "status": "running",
            "started_at": int(time.time()),
            "finished_at": None,
            "logs": [],
            "result": None,
            "error": None,
        }
        with self._lock:
            # Keep last 20 jobs
            if len(self._jobs) > 20:
                oldest = sorted(self._jobs.values(), key=lambda x: x["started_at"])[:5]
                for o in oldest:
                    self._jobs.pop(o["job_id"], None)
            self._jobs[job_id] = job

        def log_cb(msg: str) -> None:
            with self._lock:
                job["logs"].append(msg)

        def runner() -> None:
            try:
                res = target_fn(log_cb)
                with self._lock:
                    job["status"] = "done"
                    job["result"] = res
                    job["finished_at"] = int(time.time())
            except Exception as exc:
                with self._lock:
                    job["status"] = "error"
                    job["error"] = str(exc)
                    job["logs"].append(tr("err_job_prefix", lang, err=exc))
                    job["finished_at"] = int(time.time())

        t = threading.Thread(target=runner, daemon=True)
        t.start()
        return dict(job)

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            return sorted(
                (dict(j, logs=list(j["logs"])) for j in self._jobs.values()),
                key=lambda x: x["started_at"],
                reverse=True,
            )

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            j = self._jobs.get(job_id)
            return dict(j, logs=list(j["logs"])) if j else None


def create_app(cfg: AppConfig | None = None, db: Database | None = None) -> FastAPI:
    app_cfg = cfg or load_config()
    app_db = db or Database(app_cfg.db_path)
    pipeline = HighlightPipeline(app_cfg, app_db)
    jobs = JobManager()

    default_lang = normalize_lang(str(app_cfg.dashboard.get("language", "ru")))

    def _req_lang(request: Request, lang_param: str | None = None) -> str:
        raw = lang_param or request.headers.get("X-Lang") or request.query_params.get("lang")
        return normalize_lang(raw, default=default_lang)

    app = FastAPI(title="Biley Top-10 Highlights Dashboard", version="1.0.0")
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(str(STATIC_DIR / "index.html"))

    @app.get("/api/overview")
    def api_overview(month: str | None = Query(default=None)) -> dict[str, Any]:
        months = app_db.list_months()
        active_month = month if month else (months[0] if months else "all")
        stats = app_db.get_summary_stats(None if active_month == "all" else active_month)
        manual_queue = pipeline.get_manual_download_queue(
            None if active_month == "all" else active_month
        )
        # Collect distinct maps & weapons for filter dropdowns
        all_hl = app_db.list_highlights(month_key=None if active_month == "all" else active_month)
        maps = sorted({h["map_name"] for h in all_hl if h.get("map_name")})
        weapons = sorted({h["primary_weapon"] for h in all_hl if h.get("primary_weapon")})
        return {
            "default_language": default_lang,
            "active_month": active_month,
            "months": months,
            "stats": stats,
            "maps": maps,
            "weapons": weapons,
            "has_faceit_api_key": bool(app_cfg.faceit_api_key),
            "demos_inbox_dir": str(app_cfg.demos_inbox_dir),
            "exports_dir": str(app_cfg.exports_dir),
            "manual_queue": [
                {
                    "match_id": m["match_id"],
                    "map_name": m.get("map_name"),
                    "score_text": m.get("score_text"),
                    "triple_kills": m.get("triple_kills", 0),
                    "quadro_kills": m.get("quadro_kills", 0),
                    "penta_kills": m.get("penta_kills", 0),
                    "finished_at": m.get("finished_at"),
                    "match_url": m.get("match_url"),
                    "demo_error": m.get("demo_error"),
                }
                for m in manual_queue
            ],
        }

    @app.get("/api/highlights")
    def api_highlights(
        month: str = Query(default="all"),
        map_name: str = Query(default="all"),
        category: str = Query(default="all"),
        weapon: str = Query(default="all"),
        vod: str = Query(default="all"),
        only_selected: bool = Query(default=False),
        limit: int = Query(default=30, ge=1, le=500),
    ) -> dict[str, Any]:
        items = app_db.list_highlights(
            month_key=month,
            map_name=map_name,
            category=category,
            weapon=weapon,
            vod_filter=vod,
            only_selected=only_selected,
            limit=limit,
        )
        selected_items = app_db.list_highlights(
            month_key=month,
            only_selected=True,
        )
        return {
            "highlights": items,
            "selected": selected_items,
            "count": len(items),
        }

    @app.post("/api/highlights/{highlight_id}/trim")
    def api_update_trim(highlight_id: str, body: TrimUpdate, request: Request) -> dict[str, Any]:
        lcode = _req_lang(request)
        hl = app_db.get_highlight(highlight_id)
        if not hl:
            raise HTTPException(status_code=404, detail="Highlight not found")
        if (
            body.custom_vod_start_s is not None
            and body.custom_vod_end_s is not None
            and body.custom_vod_end_s <= body.custom_vod_start_s
        ):
            raise HTTPException(status_code=400, detail=tr("err_trim_order", lcode))
        app_db.update_highlight_trim(highlight_id, body.custom_vod_start_s, body.custom_vod_end_s)
        return {"ok": True, "highlight": app_db.get_highlight(highlight_id)}

    @app.post("/api/highlights/{highlight_id}/note")
    def api_update_note(highlight_id: str, body: NoteUpdate) -> dict[str, Any]:
        hl = app_db.get_highlight(highlight_id)
        if not hl:
            raise HTTPException(status_code=404, detail="Highlight not found")
        app_db.update_highlight_selection(
            highlight_id,
            bool(hl["selected"]),
            hl.get("selected_rank"),
            editor_note=body.editor_note,
        )
        return {"ok": True, "highlight": app_db.get_highlight(highlight_id)}

    @app.post("/api/selection/{month_key}")
    def api_save_selection(month_key: str, body: SelectionUpdate) -> dict[str, Any]:
        if month_key == "all":
            # Group updates directly on each highlight without clearing other months
            for rank, hid in enumerate(body.ordered_ids, start=1):
                app_db.update_highlight_selection(hid, True, rank)
        else:
            app_db.save_month_selection_order(month_key, body.ordered_ids)
        return {
            "ok": True,
            "selected": app_db.list_highlights(month_key=month_key, only_selected=True),
        }

    # ---------- Async Background Actions ----------

    @app.post("/api/actions/sync-twitch")
    def api_sync_twitch(request: Request) -> dict[str, Any]:
        lcode = _req_lang(request)
        return jobs.start("sync_twitch", lambda cb: pipeline.sync_twitch(progress=cb, lang=lcode), lang=lcode)

    @app.post("/api/actions/sync-faceit")
    def api_sync_faceit(request: Request) -> dict[str, Any]:
        lcode = _req_lang(request)
        return jobs.start("sync_faceit", lambda cb: pipeline.sync_faceit(progress=cb, lang=lcode), lang=lcode)

    @app.post("/api/actions/parse-inbox")
    def api_parse_inbox(request: Request) -> dict[str, Any]:
        lcode = _req_lang(request)
        return jobs.start("parse_inbox", lambda cb: pipeline.ingest_and_parse_demos(progress=cb, lang=lcode), lang=lcode)

    @app.post("/api/actions/rescore")
    def api_rescore(request: Request) -> dict[str, Any]:
        lcode = _req_lang(request)
        count = pipeline.rescore_all(lang=lcode)
        return {"ok": True, "rescored": count}

    @app.post("/api/actions/prune")
    def api_prune(request: Request) -> dict[str, Any]:
        lcode = _req_lang(request)
        res = pipeline.prune_weak_demos(lang=lcode)
        return {"ok": True, **res}

    @app.post("/api/actions/export/{month_key}")
    def api_export(month_key: str, request: Request, body: ExportRequest | None = None) -> dict[str, Any]:
        lcode = _req_lang(request)
        req = body or ExportRequest()
        selected = app_db.list_highlights(month_key=month_key, only_selected=True)
        if not selected:
            raise HTTPException(status_code=400, detail=tr("err_no_selected", lcode, month=month_key))
        return jobs.start(
            f"export_{month_key}",
            lambda cb: export_selected_highlights(
                app_cfg,
                app_db,
                month_key,
                download_twitch=req.download_twitch,
                overwrite=req.overwrite,
                progress=cb,
                lang=lcode,
            ),
            lang=lcode,
        )

    @app.get("/api/jobs")
    def api_jobs() -> dict[str, Any]:
        return {"jobs": jobs.list_jobs()}

    @app.get("/api/jobs/{job_id}")
    def api_job_detail(job_id: str) -> dict[str, Any]:
        j = jobs.get_job(job_id)
        if not j:
            raise HTTPException(status_code=404, detail="Job not found")
        return j

    return app
