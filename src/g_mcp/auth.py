"""Google OAuth2 authentication flow for Search Console and Analytics."""

import json
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/webmasters.readonly",
    "https://www.googleapis.com/auth/analytics.readonly",
]

DEFAULT_TOKEN_PATH = Path.home() / ".config" / "g-mcp" / "token.json"
DEFAULT_CREDENTIALS_PATH = Path.home() / ".config" / "g-mcp" / "credentials.json"


def get_credentials(
    credentials_path: Path | None = None,
    token_path: Path | None = None,
) -> Credentials:
    credentials_path = credentials_path or Path(
        os.environ.get("G_MCP_CREDENTIALS", DEFAULT_CREDENTIALS_PATH)
    )
    token_path = token_path or Path(
        os.environ.get("G_MCP_TOKEN", DEFAULT_TOKEN_PATH)
    )

    token_path.parent.mkdir(parents=True, exist_ok=True)

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json())
    elif not creds or not creds.valid:
        if not credentials_path.exists():
            raise FileNotFoundError(
                f"OAuth credentials file not found at {credentials_path}. "
                "Download it from Google Cloud Console > APIs & Services > Credentials "
                "and save it there, or set G_MCP_CREDENTIALS env var."
            )
        flow = InstalledAppFlow.from_client_secrets_file(
            str(credentials_path), SCOPES
        )
        creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())

    return creds
