"""Configuration loader for highlights_tool."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class AppConfig:
    base_dir: Path
    raw: dict[str, Any]
    scoring: dict[str, Any]
    faceit_api_key: str
    faceit_downloads_api_key: str

    @property
    def faceit(self) -> dict[str, Any]:
        return self.raw["faceit"]

    @property
    def twitch(self) -> dict[str, Any]:
        return self.raw["twitch"]

    @property
    def parser(self) -> dict[str, Any]:
        return self.raw["parser"]

    @property
    def storage(self) -> dict[str, Any]:
        return self.raw["storage"]

    @property
    def dashboard(self) -> dict[str, Any]:
        return self.raw["dashboard"]

    @property
    def db_path(self) -> Path:
        return self._resolve(self.storage["db_path"])

    @property
    def demos_inbox_dir(self) -> Path:
        return self._resolve(self.storage["demos_inbox_dir"])

    @property
    def demos_cache_dir(self) -> Path:
        return self._resolve(self.storage["demos_cache_dir"])

    @property
    def exports_dir(self) -> Path:
        return self._resolve(self.storage["exports_dir"])

    def _resolve(self, p: str) -> Path:
        path = Path(p)
        return path if path.is_absolute() else self.base_dir / path

    def ensure_dirs(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.demos_inbox_dir.mkdir(parents=True, exist_ok=True)
        self.demos_cache_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)


def load_config(
    config_path: Path | None = None,
    scoring_path: Path | None = None,
    base_dir: Path | None = None,
) -> AppConfig:
    root = base_dir or BASE_DIR
    load_dotenv(root / ".env", override=False)

    cfg_file = config_path or (root / "config.yaml")
    scr_file = scoring_path or (root / "scoring.yaml")

    with cfg_file.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    with scr_file.open("r", encoding="utf-8") as f:
        scoring = yaml.safe_load(f)

    api_key = os.getenv("FACEIT_API_KEY", "").strip()
    if api_key == "your_faceit_server_api_key_here":
        api_key = ""
    dl_key = os.getenv("FACEIT_DOWNLOADS_API_KEY", "").strip() or api_key

    cfg = AppConfig(
        base_dir=root,
        raw=raw,
        scoring=scoring,
        faceit_api_key=api_key,
        faceit_downloads_api_key=dl_key,
    )
    cfg.ensure_dirs()
    return cfg


def reload_scoring(cfg: AppConfig) -> dict[str, Any]:
    scr_file = cfg.base_dir / "scoring.yaml"
    with scr_file.open("r", encoding="utf-8") as f:
        cfg.scoring = yaml.safe_load(f)
    return cfg.scoring
