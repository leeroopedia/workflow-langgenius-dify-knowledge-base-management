"""
Low-level HTTP client for the Dify API.

Handles authentication, request formatting, and error handling
for all knowledge base API endpoints.
"""

from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)


class DifyAPIError(Exception):
    """Raised when the Dify API returns an error response."""

    def __init__(self, status_code: int, message: str, code: str = "") -> None:
        self.status_code = status_code
        self.code = code
        super().__init__(f"Dify API error {status_code}: {message} (code={code})")


class DifyHTTPClient:
    """HTTP client for Dify API with authentication and error handling.

    Args:
        base_url: The Dify API base URL (e.g. ``http://localhost/v1``).
        api_key: API key for authentication.
        timeout: Request timeout in seconds.
    """

    def __init__(self, base_url: str, api_key: str, timeout: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        })

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _handle_response(self, response: requests.Response) -> dict[str, Any]:
        """Parse response JSON and raise on error status codes."""
        if response.status_code >= 400:
            try:
                body = response.json()
                message = body.get("message", response.text)
                code = body.get("code", "")
            except (ValueError, KeyError):
                message = response.text
                code = ""
            raise DifyAPIError(response.status_code, message, code)

        if response.status_code == 204:
            return {}

        return response.json()

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a GET request."""
        logger.debug("GET %s params=%s", path, params)
        resp = self._session.get(self._url(path), params=params, timeout=self.timeout)
        return self._handle_response(resp)

    def post(self, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a POST request with JSON body."""
        logger.debug("POST %s", path)
        resp = self._session.post(self._url(path), json=json, timeout=self.timeout)
        return self._handle_response(resp)

    def put(self, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a PUT request with JSON body."""
        logger.debug("PUT %s", path)
        resp = self._session.put(self._url(path), json=json, timeout=self.timeout)
        return self._handle_response(resp)

    def patch(self, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a PATCH request with JSON body."""
        logger.debug("PATCH %s", path)
        resp = self._session.patch(self._url(path), json=json, timeout=self.timeout)
        return self._handle_response(resp)

    def delete(self, path: str) -> dict[str, Any]:
        """Send a DELETE request."""
        logger.debug("DELETE %s", path)
        resp = self._session.delete(self._url(path), timeout=self.timeout)
        return self._handle_response(resp)

    def upload_file(self, path: str, file_path: str) -> dict[str, Any]:
        """Upload a file via multipart form data.

        Args:
            path: API endpoint path.
            file_path: Local path to the file to upload.

        Returns:
            Parsed JSON response containing file metadata.
        """
        logger.debug("UPLOAD %s file=%s", path, file_path)
        headers = {"Authorization": self._session.headers["Authorization"]}
        with open(file_path, "rb") as f:
            resp = requests.post(
                self._url(path),
                files={"file": f},
                headers=headers,
                timeout=self.timeout,
            )
        return self._handle_response(resp)
