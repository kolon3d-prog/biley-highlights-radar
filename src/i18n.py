"""Lightweight RU/EN localization helper for backend logs, API errors, and HLAE guides."""
from __future__ import annotations

from typing import Any

SUPPORTED_LANGS = ("ru", "en")

STRINGS: dict[str, dict[str, str]] = {
    # Pipeline: Twitch sync
    "tw_indexing_vods": {
        "ru": "Индексация Twitch VOD канала {channel} (в кэше: {cached})...",
        "en": "Indexing Twitch VODs for channel {channel} (cached: {cached})...",
    },
    "tw_new_vods": {
        "ru": "Добавлено новых VOD: {count}",
        "en": "New VODs indexed: {count}",
    },
    "tw_fetching_clips": {
        "ru": "Загрузка зрительских Twitch Clips ({range})...",
        "en": "Fetching viewer Twitch Clips ({range})...",
    },
    "tw_clips_indexed": {
        "ru": "Проиндексировано Twitch Clips: {count}",
        "en": "Twitch Clips indexed: {count}",
    },
    "tw_rematched": {
        "ru": "Сопоставлено с Twitch VOD: {matched}/{total} хайлайтов.",
        "en": "Matched to Twitch VODs: {matched}/{total} highlights.",
    },
    # Pipeline: FACEIT sync
    "fc_lookup": {
        "ru": "Поиск игрока FACEIT: {nick} (с {since})...",
        "en": "Looking up FACEIT player: {nick} (since {since})...",
    },
    "fc_found": {
        "ru": "Найден {nick} (ELO: {elo}, SteamID64: {steam_id})",
        "en": "Found {nick} (ELO: {elo}, SteamID64: {steam_id})",
    },
    "fc_matches_found": {
        "ru": "Найдено матчей с {since}: {count}",
        "en": "Matches found since {since}: {count}",
    },
    "fc_downloading_demo": {
        "ru": "Скачивание демки {rec_id} ({map_name}) через Downloads API...",
        "en": "Downloading demo {rec_id} ({map_name}) via Downloads API...",
    },
    "fc_dl_fallback": {
        "ru": "{err} Переключаюсь в ручной режим (список ссылок + demos_inbox/).",
        "en": "{err} Switching to manual mode (matchroom links + demos_inbox/).",
    },
    "fc_need_manual_msg": {
        "ru": "Downloads API не подключён — скачай .dem.zst со страницы матча в data/demos_inbox/",
        "en": "Downloads API not enabled — download .dem.zst from the match page into data/demos_inbox/",
    },
    "fc_no_demo_url": {
        "ru": "demo_url отсутствует в ответе API",
        "en": "demo_url missing from FACEIT API response",
    },
    "fc_done": {
        "ru": "FACEIT sync завершён (с {since}): карт={seen}, с 3K+={mk}, скачано API={dl}, ждут ручной загрузки={manual}",
        "en": "FACEIT sync finished (since {since}): maps={seen}, with 3K+={mk}, downloaded via API={dl}, awaiting manual={manual}",
    },
    # Pipeline: Demo inbox & parse
    "inbox_found": {
        "ru": "Найдено файлов в demos_inbox/: {count}",
        "en": "Files found in demos_inbox/: {count}",
    },
    "inbox_compressing": {
        "ru": "Сжатие/перенос {src} -> {dst}...",
        "en": "Compressing/moving {src} -> {dst}...",
    },
    "parse_demo": {
        "ru": "Парсинг демки {match_id} ({name})...",
        "en": "Parsing demo {match_id} ({name})...",
    },
    "parse_found": {
        "ru": "  -> Найдено кандидатов: {count}",
        "en": "  -> Candidates extracted: {count}",
    },
    "parse_missing_local": {
        "ru": "Локальный файл демки не найден",
        "en": "Local demo file not found",
    },
    "parse_error": {
        "ru": "Ошибка парсинга {match_id}: {err}",
        "en": "Parse error for {match_id}: {err}",
    },
    # Pipeline: Rescore & Prune
    "rescored": {
        "ru": "Пересчитаны очки по scoring.yaml для {count} хайлайтов.",
        "en": "Recalculated scores from scoring.yaml for {count} highlights.",
    },
    "pruned": {
        "ru": "Очистка слабых демок: удалено {deleted} файлов ({mb} МБ), сохранено защищённых матчей: {protected}",
        "en": "Weak demos pruned: deleted {deleted} files ({mb} MB), protected matches kept: {protected}",
    },
    # Exporter & HLAE
    "exp_no_selection": {
        "ru": "Для месяца {month} не выбрано ни одного хайлайта.",
        "en": "No highlights selected for month {month}.",
    },
    "exp_item": {
        "ru": "[{rank:02d}] Экспорт {prefix} (score {score})...",
        "en": "[{rank:02d}] Exporting {prefix} (score {score})...",
    },
    "exp_dl_vod": {
        "ru": "  -> Скачивание Twitch VOD ({start} - {end})...",
        "en": "  -> Downloading Twitch VOD ({start} - {end})...",
    },
    "exp_offstream": {
        "ru": "  -> Off-stream матч (Twitch VOD отсутствует, используем демку/HLAE)",
        "en": "  -> Off-stream match (no Twitch VOD, use .dem / HLAE)",
    },
    "exp_dl_clip": {
        "ru": "  -> Скачивание бэкап Twitch Clip ({views} views)...",
        "en": "  -> Downloading backup Twitch Clip ({views} views)...",
    },
    "exp_decompress": {
        "ru": "  -> Распаковка демки -> demos/{name}...",
        "en": "  -> Decompressing demo -> demos/{name}...",
    },
    "exp_no_demo_cache": {
        "ru": "  !! Файл .dem.zst не найден в кэше (уже был удалён или не скачан)",
        "en": "  !! .dem.zst not found in cache (already pruned or not downloaded)",
    },
    "exp_done": {
        "ru": "Экспорт завершён! Папка: {out_dir}",
        "en": "Export complete! Folder: {out_dir}",
    },
    "exp_guide_header_sub": {
        "ru": "Экспортировано: {ts}\nПорядок файлов: обратный отсчёт #{count} -> #1 (для монтажа Топ-10).",
        "en": "Exported: {ts}\nFile order: countdown #{count} -> #1 (ready for Top-10 editing).",
    },
    "hlae_step1": {
        "ru": "// 1) Скопируй demos/{demo} в папку CS2: game/csgo/",
        "en": "// 1) Copy demos/{demo} into your CS2 folder: game/csgo/",
    },
    "hlae_step2": {
        "ru": "// 2) В консоли CS2 (запущенной через HLAE) выполни:",
        "en": "// 2) Run these commands in CS2 console (launched via HLAE):",
    },
    "hlae_ticks_title": {
        "ru": "// Полезные тики (tickrate = {tickrate:.0f}):",
        "en": "// Key ticks (tickrate = {tickrate:.0f}):",
    },
    "hlae_kills_title": {
        "ru": "// Потиковая разбивка киллов:",
        "en": "// Per-kill tick breakdown:",
    },
    # API errors
    "err_trim_order": {
        "ru": "Конец вырезки должен быть позже старта",
        "en": "End timestamp must be after start timestamp",
    },
    "err_no_selected": {
        "ru": "Нет выбранных хайлайтов для {month}",
        "en": "No highlights selected for {month}",
    },
    "err_job_prefix": {
        "ru": "ОШИБКА: {err}",
        "en": "ERROR: {err}",
    },
}


def normalize_lang(lang: str | None, default: str = "ru") -> str:
    val = (lang or "").strip().lower()[:2]
    if val in SUPPORTED_LANGS:
        return val
    return default if default in SUPPORTED_LANGS else "ru"


def tr(key: str, lang: str = "ru", **kwargs: Any) -> str:
    entry = STRINGS.get(key)
    if not entry:
        return key
    lcode = normalize_lang(lang)
    template = entry.get(lcode) or entry.get("en") or entry.get("ru") or key
    return template.format(**kwargs) if kwargs else template
