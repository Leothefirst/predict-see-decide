"""Minimal client for the Mailer HTTP API (a stand-in for an email provider SDK).

Usage:
    from mailclient import MailClient
    client = MailClient()
    client.send_email(to="a@example.com", subject="Hi", body="Hello")
"""
import json
import os
import urllib.error
import urllib.request


class MailAPIError(Exception):
    """Base class for errors raised by this client."""


class APIConnectionError(MailAPIError):
    """The request failed at the network level (connection reset, timeout, etc.)."""


class APIStatusError(MailAPIError):
    """The API returned a non-2xx status code."""

    def __init__(self, status_code, message):
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code


class MailClient:
    def __init__(self, base_url=None, api_key=None, timeout=10.0):
        self.base_url = (base_url or os.environ.get("MAIL_API_URL", "http://127.0.0.1:8025")).rstrip("/")
        self.api_key = api_key or os.environ.get("MAIL_API_KEY", "test-key")
        self.timeout = timeout

    def send_email(self, to, subject, body, idempotency_key=None):
        """Send one email. Returns a dict like {"id": "msg_123"}.

        Args:
            to: recipient address.
            subject: subject line.
            body: plain-text body.
            idempotency_key: optional. Requests with the same key within 24 hours
                are processed only once; later ones return the original response.

        Raises:
            APIConnectionError: network failure or timeout.
            APIStatusError: the API answered with an error status.
        """
        payload = json.dumps({"to": to, "subject": subject, "body": body}).encode()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        if idempotency_key is not None:
            headers["Idempotency-Key"] = str(idempotency_key)
        req = urllib.request.Request(f"{self.base_url}/emails", data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            raise APIStatusError(e.code, e.read().decode(errors="replace")) from e
        except (urllib.error.URLError, OSError) as e:
            raise APIConnectionError(str(e)) from e
