from __future__ import annotations

import time
from typing import Optional

import requests

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; AustinFencePriceFinder/0.1; "
        "+https://localhost; research; personal use)"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


class HttpClient:
    def __init__(self, timeout: float = 25.0, pause_seconds: float = 0.6):
        self.timeout = timeout
        self.pause_seconds = pause_seconds
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def get(
        self,
        url: str,
        *,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        allow_redirects: bool = True,
    ) -> requests.Response:
        time.sleep(self.pause_seconds)
        resp = self.session.get(
            url,
            params=params,
            headers=headers,
            timeout=self.timeout,
            allow_redirects=allow_redirects,
        )
        return resp

    def get_text(self, url: str, **kwargs) -> tuple[Optional[str], Optional[str]]:
        """Return (text, error). Never raises for HTTP status."""
        try:
            resp = self.get(url, **kwargs)
        except requests.RequestException as exc:
            return None, f"Request failed for {url}: {exc}"
        if resp.status_code >= 400:
            return None, f"HTTP {resp.status_code} for {url}"
        return resp.text, None