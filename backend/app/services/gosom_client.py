from __future__ import annotations

import httpx

from app.core.config import get_settings


class GmapsScraperError(Exception):
    pass


class GmapsScraperClient:
    def __init__(self, base_url: str | None = None, timeout: float = 120.0) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.gmaps_scraper_url).rstrip("/")
        self.timeout = timeout

    def create_job(self, body: dict) -> str:
        response = httpx.post(
            f"{self.base_url}/api/v1/jobs",
            json=body,
            timeout=self.timeout,
        )
        if response.status_code not in {200, 201}:
            raise GmapsScraperError(
                f"create job failed ({response.status_code}): {response.text}"
            )
        payload = response.json()
        job_id = payload.get("id")
        if not job_id:
            raise GmapsScraperError("create job response missing id")
        return str(job_id)

    def get_job(self, job_id: str) -> dict:
        response = httpx.get(
            f"{self.base_url}/api/v1/jobs/{job_id}",
            timeout=self.timeout,
        )
        if response.status_code == 404:
            raise GmapsScraperError(f"job not found: {job_id}")
        if response.status_code != 200:
            raise GmapsScraperError(
                f"get job failed ({response.status_code}): {response.text}"
            )
        data = response.json()
        if not isinstance(data, dict):
            raise GmapsScraperError("invalid job payload")
        return data

    def download_csv(self, job_id: str) -> str:
        text = self.try_download_csv(job_id)
        if text is None:
            raise GmapsScraperError("download failed or no data yet")
        return text

    def try_download_csv(self, job_id: str) -> str | None:
        try:
            response = httpx.get(
                f"{self.base_url}/api/v1/jobs/{job_id}/download",
                timeout=min(self.timeout, 45.0),
            )
        except httpx.HTTPError:
            return None
        if response.status_code != 200 or not response.text.strip():
            return None
        return response.text

    def health(self) -> bool:
        try:
            response = httpx.get(f"{self.base_url}/", timeout=10.0)
            return response.status_code == 200
        except httpx.HTTPError:
            return False
