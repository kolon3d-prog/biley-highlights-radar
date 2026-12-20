# Biley Monthly Top-10 Highlights Pipeline

> **English documentation:** [README.md](./README.md)

Инструмент для ежемесячного сбора, оценки и отбора **Топ-10 хайлайтов CS2** с матчей FACEIT (`Biley-iwnl-`), сопоставления с **Twitch VOD / Clips** (`twitch.tv/bileyiwnl`) и выгрузки готового монтажного пакета (1080p60 Twitch-фрагменты + `.dem` файлы + тики/команды для **HLAE** + `manifest.json`).

---

## 1. Быстрая настройка (1 минута)

1. Установи **Python 3.11+** и **`ffmpeg`** (`winget install Gyan.FFmpeg`).
2. Запусти **`start.bat`** двойным кликом (или вручную: `Copy-Item .env.example .env`, `pip install -r requirements.txt`).
3. Получи бесплатный **Server-Side API Key** на [developers.faceit.com](https://developers.faceit.com/) и впиши его в `.env`:
   ```env
   FACEIT_API_KEY=ваш_ключ
   ```
   *(Для Twitch никаких API-ключей не нужно — VOD'ы и клипы читаются через `yt-dlp`.)*
4. Переключить интерфейс на русский можно кнопкой **`RU`** в правом верхнем углу дашборда (выбор запоминается) или в `config.yaml` (`dashboard.language: "ru"`).

---

## 2. Регулярный рабочий процесс (раз в 1–2 недели)

Чтобы не упереться в **30-дневный лимит хранения демок на FACEIT**, запускай сбор 2–4 раза в месяц — данные накапливаются инкрементально в `data/highlights.db`:

```powershell
python run.py --lang ru sync          # Индексация Twitch VOD/Clips + матчи FACEIT с 3K+ + парсинг
python run.py --lang ru manual-links  # Ссылки на матчи с 3K+ (если Downloads API ещё не одобрен)
python run.py --lang ru parse         # Парсинг .dem/.zst, скинутых в data/demos_inbox/
python run.py --lang ru serve         # Запуск веб-дашборда (http://localhost:8765)
```

---

## 3. Что попадает в итоговую папку `exports/YYYY-MM_top10/`

Файлы нумеруются в порядке обратного отсчёта (`10_...` → `01_...`):
- `10_Anubis_4K_ak47_R14_twitch.mp4` — 1080p60 фрагмент с Twitch VOD (геймплей + вебка + реакция).
- `10_..._twitch_clip_backup.mp4` — зрительский Twitch Clip (если совпал, как страховка на случай DMCA-мьюта в VOD).
- `demos/10_...dem` — распакованная CS2-демка для пролёток.
- `hlae/10_..._hlae.cfg` и общий `HLAE_GUIDE.txt` — готовые консольные команды `playdemo`, `demo_gototick`, `spec_player` и тики каждого килла.
- `manifest.json` — все метрики и бейджи для титров в DaVinci Resolve.

---

## 4. Полезные команды CLI

```powershell
python run.py status                 # Сводка по базе и текущий Топ-10
python run.py rescore                # Мгновенный пересчёт после правки scoring.yaml (демки не нужны)
python run.py prune                  # Удалить .dem.zst слабых матчей (Топ-30 месяца и выбранные защищены)
python run.py export --month 2026-12 # Экспорт выбранного Топ-10 из терминала
```
