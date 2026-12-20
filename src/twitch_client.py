"""Twitch VOD & Clips indexing and segment downloading via yt-dlp."""
from __future__ import annotations

import json
import logging
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Matches "15s DELAY", "30 sec delay", "delay 20s", "15S DELAY"
DELAY_PATTERNS = [
    re.compile(r"\b(\d{1,3})\s*(?:s|sec|secs|seconds?)\s*delay\b", re.IGNORECASE),
    re.compile(r"\bdelay\s*[:=]?\s*(\d{1,3})\s*(?:s|sec|secs|seconds?)?\b", re.IGNORECASE),
]


def detect_stream_delay_s(title: str | None) -> int:
    """Detect explicit stream delay advertised in Twitch VOD title (e.g. '15s DELAY')."""
    if not title:
        return 0
    for pat in DELAY_PATTERNS:
        m = pat.search(title)
        if m:
            val = int(m.group(1))
            if 1 <= val <= 300:
                return val
    return 0


def seconds_to_hms(seconds: int | float) -> str:
    s = max(0, int(round(seconds)))
    h = s // 3600
    m = (s % 3600) // 60
    rem = s % 60
    return f"{h:02d}:{m:02d}:{rem:02d}"


def seconds_to_twitch_t(seconds: int | float) -> str:
    s = max(0, int(round(seconds)))
    h = s // 3600
    m = (s % 3600) // 60
    rem = s % 60
    return f"{h}h{m}m{rem}s"


def _run_ytdlp_json(args: list[str], timeout: int = 90) -> dict[str, Any]:
    cmd = ["yt-dlp", "--no-warnings", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"yt-dlp failed ({proc.returncode}): {err[:400]}")
    return json.loads(proc.stdout)


def _fetch_single_vod_meta(vod_url: str) -> dict[str, Any] | None:
    try:
        data = _run_ytdlp_json(["--skip-download", "--dump-json", vod_url], timeout=60)
        ts = data.get("timestamp") or data.get("release_timestamp")
        if not ts:
            return None
        return {
            "vod_id": str(data.get("id", "")).lstrip("v"),
            "title": data.get("title") or "",
            "url": data.get("webpage_url") or vod_url,
            "started_at": int(ts),
            "duration_s": int(data.get("duration") or 0),
            "thumbnail": data.get("thumbnail"),
        }
    except Exception as exc:
        logger.warning("Failed to fetch VOD metadata for %s: %s", vod_url, exc)
        return None


class TwitchClient:
    def __init__(
        self,
        channel: str,
        video_format: str = "bestvideo[height<=1080][fps<=60]+bestaudio/best[height<=1080]/best",
        detect_title_delay: bool = True,
    ):
        self.channel = channel.strip().lower()
        self.video_format = video_format
        self.detect_title_delay = detect_title_delay

    def fetch_vods(
        self,
        known_vod_ids: set[str] | None = None,
        max_workers: int = 6,
    ) -> list[dict[str, Any]]:
        """Index channel archive VODs. Only fetches detailed timestamp for VODs not in known_vod_ids."""
        known = known_vod_ids or set()
        archives_url = f"https://www.twitch.tv/{self.channel}/videos?filter=archives"
        playlist = _run_ytdlp_json(["--flat-playlist", "--dump-single-json", archives_url], timeout=90)
        entries = playlist.get("entries") or []

        to_fetch: list[str] = []
        for e in entries:
            raw_id = str(e.get("id") or "").lstrip("v")
            if not raw_id:
                continue
            if raw_id in known:
                continue
            vod_url = e.get("url") or f"https://www.twitch.tv/videos/{raw_id}"
            to_fetch.append(vod_url)

        if not to_fetch:
            return []

        vods: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {pool.submit(_fetch_single_vod_meta, u): u for u in to_fetch}
            for fut in as_completed(futures):
                meta = fut.result()
                if not meta or not meta.get("vod_id"):
                    continue
                delay_s = detect_stream_delay_s(meta.get("title")) if self.detect_title_delay else 0
                meta["channel"] = self.channel
                meta["detected_delay_s"] = delay_s
                vods.append(meta)

        vods.sort(key=lambda x: x["started_at"], reverse=True)
        return vods

    def fetch_clips(self, clips_range: str = "30d", max_clips: int = 200) -> list[dict[str, Any]]:
        """Fetch recent viewer-created Twitch clips via yt-dlp (no API key needed)."""
        clips_url = f"https://www.twitch.tv/{self.channel}/clips?filter=clips&range={clips_range}"
        playlist = _run_ytdlp_json(
            ["--flat-playlist", "--playlist-end", str(max_clips), "--dump-single-json", clips_url],
            timeout=90,
        )
        clips: list[dict[str, Any]] = []
        for e in playlist.get("entries") or []:
            ts = e.get("timestamp")
            clip_id = str(e.get("id") or "").strip()
            url = e.get("url") or e.get("webpage_url")
            if not clip_id or not ts or not url:
                continue
            clips.append(
                {
                    "clip_id": clip_id,
                    "channel": self.channel,
                    "title": e.get("title") or "",
                    "url": url,
                    "created_at": int(ts),
                    "duration_s": float(e.get("duration") or 0.0),
                    "view_count": int(e.get("view_count") or 0),
                }
            )
        return clips

    def download_vod_section(
        self,
        vod_url: str,
        start_s: int,
        end_s: int,
        output_path: Path,
        overwrite: bool = False,
    ) -> Path:
        """Download a 1080p60 slice [start_s, end_s] from a Twitch VOD using yt-dlp + ffmpeg."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.exists() and not overwrite:
            return output_path

        start_s = max(0, int(start_s))
        end_s = max(start_s + 3, int(end_s))
        section = f"*{seconds_to_hms(start_s)}-{seconds_to_hms(end_s)}"

        # Use clean template so yt-dlp writes exactly to output_path
        cmd = [
            "yt-dlp",
            "--no-warnings",
            "--force-overwrites",
            "--download-sections",
            section,
            "--force-keyframes-at-cuts",
            "-f",
            self.video_format,
            "--merge-output-format",
            "mp4",
            "-o",
            str(output_path),
            vod_url,
        ]
        logger.info("Downloading Twitch VOD slice %s -> %s", section, output_path.name)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if proc.returncode != 0 or not output_path.exists():
            err = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"Failed to download Twitch VOD section {section}: {err[:500]}")
        return output_path

    def download_clip(self, clip_url: str, output_path: Path, overwrite: bool = False) -> Path:
        """Download a full viewer Twitch Clip (useful as DMCA-unmuted audio backup)."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.exists() and not overwrite:
            return output_path

        cmd = [
            "yt-dlp",
            "--no-warnings",
            "--force-overwrites",
            "-f",
            "best[ext=mp4]/best",
            "--merge-output-format",
            "mp4",
            "-o",
            str(output_path),
            clip_url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0 or not output_path.exists():
            err = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"Failed to download Twitch Clip {clip_url}: {err[:400]}")
        return output_path
