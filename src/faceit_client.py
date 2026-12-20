"""FACEIT Data API v4 and Downloads API v2 client."""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

logger = logging.getLogger(__name__)

DATA_API_BASE = "https://open.faceit.com/data/v4"
DOWNLOADS_API_URL = "https://open.faceit.com/download/v2/demos/download"


class FaceitError(Exception):
    """Base FACEIT API error."""


class FaceitAuthError(FaceitError):
    """Missing or invalid FACEIT Data API key."""


class DownloadsApiUnauthorizedError(FaceitError):
    """FACEIT API key is not approved for Downloads API (401/403)."""


class DemoExpiredError(FaceitError):
    """FACEIT demo no longer available (30-day retention or 404/410)."""


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None or val == "":
        return default
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return default


def _normalize_timestamp(val: Any) -> int | None:
    if val is None or val == "":
        return None
    s = str(val).strip()
    try:
        num = int(float(s))
        # FACEIT sometimes returns milliseconds (13 digits)
        if num > 10_000_000_000:
            num //= 1000
        return num if num > 0 else None
    except (ValueError, TypeError):
        pass
    # FACEIT /games/cs2/stats returns Created At / Updated At as ISO-8601 strings
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        ts = int(dt.timestamp())
        return ts if ts > 0 else None
    except ValueError:
        return None


def _normalize_faceit_url(url: str | None, match_id: str) -> str:
    if not url:
        return f"https://www.faceit.com/en/cs2/room/{match_id}"
    return url.replace("{lang}", "en")


class FaceitClient:
    def __init__(
        self,
        api_key: str,
        downloads_api_key: str | None = None,
        timeout: float = 30.0,
    ):
        self.api_key = api_key.strip()
        self.downloads_api_key = (downloads_api_key or api_key).strip()
        self.timeout = timeout
        self._client = httpx.Client(
            timeout=timeout,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
            },
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "FaceitClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _require_key(self) -> None:
        if not self.api_key:
            raise FaceitAuthError(
                "Не задан FACEIT_API_KEY в файле .env. "
                "Создай бесплатный Server-Side API ключ на https://developers.faceit.com/ "
                "и добавь его в .env (см. .env.example)."
            )

    def _request_json(self, method: str, url: str, retries: int = 3, **kwargs: Any) -> dict[str, Any]:
        self._require_key()
        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                resp = self._client.request(method, url, **kwargs)
                if resp.status_code == 401:
                    raise FaceitAuthError("FACEIT API вернул 401 Unauthorized — проверь FACEIT_API_KEY в .env.")
                if resp.status_code == 429:
                    wait_s = 1.5 * (attempt + 1)
                    logger.warning("FACEIT rate limit (429), sleeping %.1fs...", wait_s)
                    time.sleep(wait_s)
                    continue
                if resp.status_code >= 500:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                resp.raise_for_status()
                return resp.json()
            except FaceitAuthError:
                raise
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    raise FaceitError(f"404 Not Found: {url}") from exc
                last_exc = exc
                time.sleep(1.0 * (attempt + 1))
            except httpx.RequestError as exc:
                last_exc = exc
                time.sleep(1.0 * (attempt + 1))
        raise FaceitError(f"FACEIT API request failed for {url}: {last_exc}")

    # ---------- Player & Match Discovery ----------

    def get_player_by_nickname(self, nickname: str, game: str = "cs2") -> dict[str, Any]:
        data = self._request_json("GET", f"{DATA_API_BASE}/players", params={"nickname": nickname})
        games = data.get("games") or {}
        game_info = games.get(game) or games.get("csgo") or {}
        steam_id_64 = str(game_info.get("game_player_id") or data.get("steam_id_64") or "").strip() or None
        elo = _safe_int(game_info.get("faceit_elo"), 0) or None
        return {
            "player_id": data["player_id"],
            "nickname": data.get("nickname", nickname),
            "steam_id_64": steam_id_64,
            "elo": elo,
        }

    def get_recent_match_stats(
        self,
        player_id: str,
        game: str = "cs2",
        max_matches: int = 200,
    ) -> list[dict[str, Any]]:
        """Fetch recent matches WITH per-match Triple/Quadro/Penta stats in batches of 100."""
        results: list[dict[str, Any]] = []
        offset = 0
        page_size = 100
        while offset < max_matches:
            batch_limit = min(page_size, max_matches - offset)
            data = self._request_json(
                "GET",
                f"{DATA_API_BASE}/players/{player_id}/games/{game}/stats",
                params={"offset": offset, "limit": batch_limit},
            )
            items = data.get("items") or []
            if not items:
                break
            for item in items:
                st = item.get("stats") or {}
                match_id = st.get("Match Id")
                if not match_id:
                    continue
                finished_at = _normalize_timestamp(st.get("Match Finished At") or st.get("Updated At"))
                started_at = _normalize_timestamp(st.get("Created At"))
                t3 = _safe_int(st.get("Triple Kills"))
                t4 = _safe_int(st.get("Quadro Kills"))
                t5 = _safe_int(st.get("Penta Kills"))
                res_raw = str(st.get("Result", "")).strip()
                result = "win" if res_raw == "1" else ("loss" if res_raw == "0" else None)
                results.append(
                    {
                        "match_id": match_id,
                        "map_round": _safe_int(st.get("Match Round"), 1) or 1,
                        "best_of": _safe_int(st.get("Best Of"), 1) or 1,
                        "map_name": st.get("Map"),
                        "started_at": started_at,
                        "finished_at": finished_at,
                        "score_text": st.get("Score"),
                        "result": result,
                        "kills": _safe_int(st.get("Kills")),
                        "deaths": _safe_int(st.get("Deaths")),
                        "triple_kills": t3,
                        "quadro_kills": t4,
                        "penta_kills": t5,
                        "has_multikill": (t3 + t4 + t5) > 0,
                        "match_url": f"https://www.faceit.com/en/cs2/room/{match_id}",
                    }
                )
            if len(items) < batch_limit:
                break
            offset += batch_limit
        return results

    def get_match_history(
        self,
        player_id: str,
        game: str = "cs2",
        since_unix: int | None = None,
        max_matches: int = 200,
    ) -> list[dict[str, Any]]:
        """Fallback/complement: player match history gives exact started_at/finished_at and faceit_url."""
        results: list[dict[str, Any]] = []
        offset = 0
        page_size = 100
        while offset < max_matches:
            batch_limit = min(page_size, max_matches - offset)
            params: dict[str, Any] = {"game": game, "offset": offset, "limit": batch_limit}
            if since_unix:
                params["from"] = int(since_unix)
            data = self._request_json(
                "GET",
                f"{DATA_API_BASE}/players/{player_id}/history",
                params=params,
            )
            items = data.get("items") or []
            if not items:
                break
            for item in items:
                match_id = item.get("match_id")
                if not match_id:
                    continue
                results.append(
                    {
                        "match_id": match_id,
                        "started_at": _normalize_timestamp(item.get("started_at")),
                        "finished_at": _normalize_timestamp(item.get("finished_at")),
                        "match_url": _normalize_faceit_url(item.get("faceit_url"), match_id),
                    }
                )
            if len(items) < batch_limit:
                break
            offset += batch_limit
        return results

    def get_match_details(self, match_id: str) -> dict[str, Any]:
        """Fetch demo_url list, exact timestamps, map, and average lobby ELO for a match."""
        data = self._request_json("GET", f"{DATA_API_BASE}/matches/{match_id}")
        demos_raw = data.get("demo_url") or []
        if isinstance(demos_raw, list):
            demo_urls = [u for u in demos_raw if isinstance(u, str) and u.strip()]
        elif isinstance(demos_raw, str) and demos_raw.strip():
            demo_urls = [demos_raw.strip()]
        else:
            demo_urls = []
        demo_resource = demo_urls[0] if demo_urls else None

        map_name = None
        voting = data.get("voting") or {}
        if isinstance(voting.get("map"), dict):
            picks = voting["map"].get("pick") or []
            if picks:
                map_name = picks[0]

        # Average lobby skill/elo if available in teams
        elos: list[int] = []
        teams = data.get("teams") or {}
        for team_obj in teams.values():
            if not isinstance(team_obj, dict):
                continue
            stats = team_obj.get("stats") or {}
            rating = _safe_int(stats.get("rating"), 0)
            if rating > 500:
                elos.append(rating)
        lobby_elo = int(sum(elos) / len(elos)) if elos else None

        score_text = None
        res_score = (data.get("results") or {}).get("score") or {}
        if "faction1" in res_score and "faction2" in res_score:
            score_text = f"{res_score['faction1']}-{res_score['faction2']}"

        return {
            "match_id": match_id,
            "map_name": map_name,
            "started_at": _normalize_timestamp(data.get("started_at")),
            "finished_at": _normalize_timestamp(data.get("finished_at")),
            "score_text": score_text,
            "lobby_elo": lobby_elo,
            "match_url": _normalize_faceit_url(data.get("faceit_url"), match_id),
            "demo_resource_url": demo_resource,
            "demo_resource_urls": demo_urls,
        }

    def get_match_player_stats(self, match_id: str, player_id: str) -> list[dict[str, Any]]:
        """Per-match stats fallback returning one entry per map (supports BO1 and BO3)."""
        try:
            data = self._request_json("GET", f"{DATA_API_BASE}/matches/{match_id}/stats")
        except FaceitError:
            return []
        maps_out: list[dict[str, Any]] = []
        rounds = data.get("rounds") or []
        best_of = len(rounds) if len(rounds) > 1 else 1
        for idx, rd in enumerate(rounds, start=1):
            r_stats = rd.get("round_stats") or {}
            for team in rd.get("teams") or []:
                for pl in team.get("players") or []:
                    if pl.get("player_id") == player_id:
                        ps = pl.get("player_stats") or {}
                        t3 = _safe_int(ps.get("Triple Kills"))
                        t4 = _safe_int(ps.get("Quadro Kills"))
                        t5 = _safe_int(ps.get("Penta Kills"))
                        res_raw = str(ps.get("Result", "")).strip()
                        maps_out.append(
                            {
                                "match_id": match_id,
                                "map_round": idx,
                                "best_of": best_of,
                                "map_name": r_stats.get("Map"),
                                "score_text": r_stats.get("Score"),
                                "result": "win" if res_raw == "1" else ("loss" if res_raw == "0" else None),
                                "kills": _safe_int(ps.get("Kills")),
                                "deaths": _safe_int(ps.get("Deaths")),
                                "triple_kills": t3,
                                "quadro_kills": t4,
                                "penta_kills": t5,
                                "has_multikill": (t3 + t4 + t5) > 0,
                            }
                        )
        return maps_out

    # ---------- Downloads API v2 ----------

    def get_signed_demo_url(self, resource_url: str) -> str:
        if not self.downloads_api_key:
            raise DownloadsApiUnauthorizedError("FACEIT_DOWNLOADS_API_KEY / FACEIT_API_KEY не задан.")
        resp = self._client.post(
            DOWNLOADS_API_URL,
            headers={
                "Authorization": f"Bearer {self.downloads_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={"resource_url": resource_url},
        )
        if resp.status_code in (401, 403):
            raise DownloadsApiUnauthorizedError(
                f"FACEIT Downloads API недоступен ({resp.status_code}) — ключ ещё не одобрен на fce.gg/downloads-api-application."
            )
        if resp.status_code in (404, 410):
            raise DemoExpiredError(f"Демка недоступна/удалена ({resp.status_code}): {resource_url}")
        resp.raise_for_status()
        payload = resp.json().get("payload") or {}
        signed = payload.get("download_url")
        if not signed:
            raise FaceitError(f"Downloads API не вернул download_url: {resp.text[:300]}")
        return signed

    def download_demo_via_api(self, resource_url: str, dest_path: Path) -> Path:
        signed_url = self.get_signed_demo_url(resource_url)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
        try:
            with httpx.stream("GET", signed_url, timeout=180.0, follow_redirects=True) as resp:
                if resp.status_code in (404, 410):
                    raise DemoExpiredError(f"Файл демки удалён на CDN ({resp.status_code})")
                resp.raise_for_status()
                with tmp_path.open("wb") as f:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
            tmp_path.replace(dest_path)
            return dest_path
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise
