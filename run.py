#!/usr/bin/env python3
"""CLI entrypoint for Biley Monthly Top-10 Highlights Pipeline."""
from __future__ import annotations

import argparse
import logging
import sys
import webbrowser
from datetime import datetime, timezone

import uvicorn

from src.config import load_config
from src.db import Database
from src.exporter import export_selected_highlights
from src.pipeline import HighlightPipeline
from src.web.app import create_app


def _setup_logging(verbose: bool = False) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def _print_cb(msg: str) -> None:
    print(f"  {msg}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="run.py",
        description="Biley Monthly Top-10 CS2 Highlights Pipeline (FACEIT + Twitch + HLAE)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging / Подробный вывод логов")
    parser.add_argument("--lang", choices=["ru", "en"], default=None, help="Output language (ru/en, default from config.yaml)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sync = sub.add_parser("sync", help="Синхронизировать Twitch VOD/Clips + FACEIT матчи + распарсить демки")
    p_sync.add_argument("--days", type=int, default=None, help="Глубина выборки FACEIT в днях (по умолчанию из config.yaml)")
    p_sync.add_argument("--skip-faceit", action="store_true", help="Пропустить FACEIT (только Twitch + локальные демки)")

    sub.add_parser("sync-twitch", help="Проиндексировать Twitch VOD (60 дн.) и зрительские клипы")

    p_faceit = sub.add_parser("sync-faceit", help="Подтянуть матчи FACEIT с 3K+ и скачать доступные демки")
    p_faceit.add_argument("--days", type=int, default=None, help="Глубина выборки в днях")

    p_parse = sub.add_parser("parse", help="Подхватить .dem/.zst из data/demos_inbox/ и распарсить все скачанные демки")
    p_parse.add_argument("--reparse", action="store_true", help="Перепарсить уже разобранные демки заново")
    p_parse.add_argument("--all-players", action="store_true", help="Парсить всех игроков (полезно для теста на сторонней демке)")

    sub.add_parser("rescore", help="Пересчитать очки всех хайлайтов по обновлённому scoring.yaml (без перепарсинга)")

    p_prune = sub.add_parser("prune", help="Удалить .dem.zst слабых матчей, оставив Топ-30 месяца и выбранные")
    p_prune.add_argument("--keep-top", type=int, default=None, help="Сколько топ-кандидатов месяца сохранять с .dem.zst")

    p_manual = sub.add_parser("manual-links", help="Показать ссылки FACEIT на матчи с 3K+, которым нужна ручная загрузка .dem")
    p_manual.add_argument("--month", type=str, default=None, help="Месяц YYYY-MM (опционально)")

    p_status = sub.add_parser("status", help="Показать статистику базы и Топ-10 текущего месяца")
    p_status.add_argument("--month", type=str, default=None, help="Месяц YYYY-MM")

    p_export = sub.add_parser("export", help="Экспортировать выбранный Топ-10 (Twitch 1080p60 + .dem + HLAE + manifest.json)")
    p_export.add_argument("--month", type=str, required=True, help="Месяц YYYY-MM (например, 2026-12)")
    p_export.add_argument("--no-twitch", action="store_true", help="Не качать видео с Twitch (только .dem + HLAE + manifest)")
    p_export.add_argument("--overwrite", action="store_true", help="Перезаписать существующие файлы")

    p_serve = sub.add_parser("serve", help="Запустить локальный веб-дашборд отбора Топ-10")
    p_serve.add_argument("--host", type=str, default=None)
    p_serve.add_argument("--port", type=int, default=None)
    p_serve.add_argument("--no-browser", action="store_true", help="Не открывать браузер автоматически")

    args = parser.parse_args()
    _setup_logging(args.verbose)

    cfg = load_config()
    lang = args.lang or str(cfg.dashboard.get("language", "ru"))
    if args.lang:
        cfg.dashboard["language"] = lang
    db = Database(cfg.db_path)
    pipe = HighlightPipeline(cfg, db)

    if args.command == "sync-twitch":
        res = pipe.sync_twitch(progress=_print_cb, lang=lang)
        print("Done:" if lang == "en" else "Готово:", res)
        return 0

    if args.command == "sync-faceit":
        res = pipe.sync_faceit(lookback_days=args.days, progress=_print_cb, lang=lang)
        print("Done:" if lang == "en" else "Готово:", res)
        return 0

    if args.command == "parse":
        res = pipe.ingest_and_parse_demos(
            reparse=args.reparse,
            parse_all_players_if_unknown=args.all_players,
            progress=_print_cb,
            lang=lang,
        )
        print("Done:" if lang == "en" else "Готово:", res)
        return 0

    if args.command == "sync":
        pipe.sync_twitch(progress=_print_cb, lang=lang)
        if not args.skip_faceit:
            if not cfg.faceit_api_key:
                msg = (
                    "\n[!] FACEIT_API_KEY is not set in .env — skipping FACEIT step. See README_EN.md.\n"
                    if lang == "en"
                    else "\n[!] FACEIT_API_KEY не задан в .env — шаг FACEIT пропущен. См. README.md.\n"
                )
                print(msg)
            else:
                pipe.sync_faceit(lookback_days=args.days, progress=_print_cb, lang=lang)
        pipe.ingest_and_parse_demos(progress=_print_cb, lang=lang)
        q = pipe.get_manual_download_queue()
        if q:
            if lang == "en":
                print(f"\n[!] 3K+ matches awaiting .dem in {cfg.demos_inbox_dir}: {len(q)}")
                print("    Run `python run.py manual-links` or open the dashboard `python run.py serve`.")
            else:
                print(f"\n[!] Матчи с 3K+, ожидающие .dem в {cfg.demos_inbox_dir}: {len(q)}")
                print("    Запусти `python run.py manual-links` или открой дашборд `python run.py serve`.")
        return 0

    if args.command == "rescore":
        n = pipe.rescore_all(progress=_print_cb, lang=lang)
        print(f"Rescored highlights: {n}" if lang == "en" else f"Пересчитано хайлайтов: {n}")
        return 0

    if args.command == "prune":
        res = pipe.prune_weak_demos(keep_top_per_month=args.keep_top, progress=_print_cb, lang=lang)
        print("Done:" if lang == "en" else "Готово:", res)
        return 0

    if args.command == "manual-links":
        q = pipe.get_manual_download_queue(month_key=args.month)
        if not q:
            print("No matches waiting for manual .dem download!" if lang == "en" else "Нет матчей, ожидающих ручной загрузки .dem!")
            return 0
        if lang == "en":
            print(f"Download .dem.zst from the match pages below and drop them into: {cfg.demos_inbox_dir}\n")
        else:
            print(f"Скачай .dem.zst со страниц ниже и положи файлы в: {cfg.demos_inbox_dir}\n")
        for i, m in enumerate(q, start=1):
            dt = (
                datetime.fromtimestamp(m["finished_at"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
                if m.get("finished_at")
                else "n/a"
            )
            mk = f"3K:{m['triple_kills']} 4K:{m['quadro_kills']} 5K:{m['penta_kills']}"
            print(f"{i:2d}. [{dt}] {m.get('map_name') or '?':10s} ({mk}) -> {m.get('match_url')}")
        print("\nThen run: python run.py parse" if lang == "en" else "\nПосле загрузки запусти: python run.py parse")
        return 0

    if args.command == "status":
        months = db.list_months()
        mkey = args.month or (months[0] if months else None)
        stats = db.get_summary_stats(mkey)
        header = f"=== Stats (month: {mkey or 'all'}) ===" if lang == "en" else f"=== Статистика (месяц: {mkey or 'все'}) ==="
        print(header)
        for k, v in stats.items():
            print(f"  {k}: {v}")
        if mkey:
            top = db.list_highlights(month_key=mkey, limit=10)
            if top:
                print(f"\n=== Top-10 by score ({mkey}) ===" if lang == "en" else f"\n=== Топ-10 по скору ({mkey}) ===")
                for i, h in enumerate(top, start=1):
                    vod_tag = "VOD" if h.get("twitch_vod_id") else "OFF"
                    print(
                        f"  {i:2d}. [{h['score']:5.1f}] {h['category']:9s} {h['map_name']:10s} "
                        f"R{h['round_num']:02d} {h['primary_weapon']:13s} "
                        f"burst={h['best_burst_s']:.1f}s flick={h['flick_max_deg']:.0f}deg [{vod_tag}]"
                    )
        return 0

    if args.command == "export":
        res = export_selected_highlights(
            cfg,
            db,
            args.month,
            download_twitch=not args.no_twitch,
            overwrite=args.overwrite,
            progress=_print_cb,
            lang=lang,
        )
        print("Export complete:" if lang == "en" else "Экспорт завершён:", res)
        return 0

    if args.command == "serve":
        host = args.host or cfg.dashboard.get("host", "127.0.0.1")
        port = args.port or int(cfg.dashboard.get("port", 8765))
        url = f"http://localhost:{port}" + ("?lang=en" if lang == "en" else "")
        print(f"Dashboard running at: {url}" if lang == "en" else f"Запуск дашборда: {url}")
        if not args.no_browser:
            webbrowser.open(url)
        app = create_app(cfg, db)
        uvicorn.run(app, host=host, port=port, log_level="info")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
