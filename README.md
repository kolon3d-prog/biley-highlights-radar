# Biley Top-10 CS2 Highlights Radar

> **Russian documentation:** [README_RU.md](./README_RU.md)

Automated monthly CS2 highlight finder, scorer, and exporter built for **FACEIT** (`Biley-iwnl-`) + **Twitch VOD/Clips** (`twitch.tv/bileyiwnl`) + **HLAE** camera paths.

### What it does
1. **Finds every 3K+ FACEIT match** across the current + previous full calendar month (including multi-map BO3 matches), skipping matches with zero multikills before downloading anything.
2. **Parses CS2 `.dem` / `.dem.zst` demos** using `demoparser2` — extracts all `3K / 4K / 5K` rounds plus rare `1K–2K` trickshots (collaterals, jumping noscopes, knife/Zeus kills, blind/smoke kills).
3. **Ranks every highlight** with a transparent, customizable formula (`scoring.yaml`): kills base, burst tempo & dead-air penalty, **3D flick angle & angular speed (`deg` / `deg/s`)**, CS2 modifiers (`HS`, `ALL HS`, `SMOKE`, `BLIND`, `AIR`, `NOSCOPE`, `WALLBANG`, `COLLATERAL`), weapon style, `1vX` clutches, overtime/match point, anti-eco / eco-hero, and a viewer Twitch Clip boost.
4. **Local Review Dashboard (`http://localhost:8765`)** with an **embedded Twitch VOD player** jumping straight to the highlight timestamp (anchored from `finished_at` + auto-detecting `15s DELAY` in VOD titles + `-25s / +25s` reaction buffer), one-click start/end trim controls, score breakdown bars, and a `#1..#10` Top-10 picker.
5. **Exports a ready-to-edit Top-10 package (`exports/YYYY-MM_top10/`)**: `1080p60` Twitch VOD clips (gameplay + facecam + live reaction), matched viewer Twitch Clip backups (in case of DMCA mute), decompressed `.dem` files, ready-to-paste **HLAE** `.cfg` / `HLAE_GUIDE.txt` console commands with per-kill ticks, and `manifest.json` for lower-thirds.

---

## 1. Quick Start on Windows (1-Click Launcher)

1. Install **Python 3.11+** ([python.org](https://www.python.org/downloads/) — check **"Add Python to PATH"**).
2. Install **ffmpeg** (needed to cut Twitch VODs):
   ```powershell
   winget install Gyan.FFmpeg
   ```
3. Download this repository (**Code → Download ZIP** and extract, or `git clone`).
4. Double-click **`start.bat`**.
   - On first run, it automatically creates `.venv`, installs dependencies, creates `.env` and opens it in Notepad.
   - Get a free **FACEIT Server-Side API Key** at [developers.faceit.com](https://developers.faceit.com/), paste it after `FACEIT_API_KEY=`, save and close Notepad.
   - *(No Twitch API keys are required — VODs and Clips are indexed automatically via `yt-dlp`.)*
   - The dashboard opens automatically in your browser at `http://localhost:8765`.

> You can switch between **EN / RU** anytime using the toggle in the top-right bar of the dashboard.

---

## 2. Regular Workflow (Run Every 1–2 Weeks)

FACEIT automatically purges match demos after **30 days**, so syncing every 1–2 weeks keeps your local SQLite database (`data/highlights.db`) complete for the entire month:

1. In the dashboard top bar, click **`↻ Twitch VOD/Clips`**, then **`↻ FACEIT`**.
2. If your FACEIT key is not yet approved for FACEIT's **Downloads API** (`fce.gg/downloads-api-application`), a **`📥 Need demos: N`** button appears listing only the 3K+ matchrooms (with `🏆 ACE` and `4K` badges).
   - Click **Watch Demo** on those FACEIT pages and drop the downloaded `.dem.zst` files into **`data/demos_inbox/`**.
   - Click **`⚡ Parse Inbox`** — demos are compressed/cached, parsed, matched to Twitch VODs/Clips, and ranked automatically.
3. Click through the **Top-30** candidates in the embedded Twitch player, fine-tune start/end timestamps (`±5s / ±10s` or **`⏱ From player`**), pick your **Top 10**, arrange `#1..#10`, and hit **`⬇ Export Selected`**.

---

## 3. Export Output (`exports/YYYY-MM_top10/`)

Files are numbered in countdown order (`10_...` → `01_...`):
- `10_Anubis_4K_ak47_R14_twitch.mp4` — `1080p60` Twitch VOD clip (gameplay + facecam + reaction).
- `10_..._twitch_clip_backup.mp4` — viewer Twitch Clip backup (if matched).
- `demos/10_...dem` — decompressed CS2 demo file ready for `game/csgo/`.
- `hlae/10_..._hlae.cfg` & `HLAE_GUIDE.txt` — `playdemo`, `demo_gototick`, `spec_player` commands and exact per-kill ticks.
- `manifest.json` — full stats & tags (`ALL HS`, `1v3 CLUTCH`, `48° FLICK`, `THROUGH SMOKE`, etc.) for editing overlays.

---

## 4. Customizing Config & Scoring

- **`config.yaml`**: Add FACEIT alt nicknames under `faceit.nicknames`, adjust Twitch channel or pre/post clip buffers (`buffer_before_s` / `buffer_after_s`), or change default language (`en` / `ru`).
- **`scoring.yaml`**: Tweak any scoring weight (kills, burst speed, flicks, modifiers, weapons, clutches, anti-eco, Twitch Clip boost) and hit **`⚖ Rescore`** in the dashboard — scores recalculate instantly from SQLite without re-parsing demos.

---

## 5. CLI Usage (Optional)

```powershell
python run.py sync                     # Index Twitch VODs/Clips + FACEIT 3K+ matches + parse demos
python run.py manual-links             # Print FACEIT room links for 3K+ matches needing .dem files
python run.py parse                    # Parse all demos dropped into data/demos_inbox/
python run.py rescore                  # Recalculate scores after editing scoring.yaml
python run.py prune                    # Delete weak .dem.zst files (keeps Top-30/month + selected)
python run.py status                   # Show DB summary & Top-10
python run.py export --month 2026-12   # Export selected Top-10 from CLI
python run.py serve                    # Start web dashboard (http://localhost:8765)
```
