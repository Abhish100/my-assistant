"""
calendar_google.py

Google Calendar sync helpers.

Responsibilities:
- build_service(credentials_json_path, token_path) -> googleapiclient.discovery.Resource
- sync_event_to_google(local_event, calendar_id='primary') -> dict
- fetch_google_events(calendar_id='primary', time_min=None, time_max=None) -> list[dict]

Notes:
- Place your OAuth client credentials JSON at: src/resources/credentials.json
- Token will be stored at: src/resources/token.json
- For headless environments use the console flow (run_console) and paste the code into the terminal.
- TODO: map local<->google IDs persistently, conflict resolution, batch sync.
"""

from typing import Optional, List, Dict
from pathlib import Path
import json
from datetime import datetime
import os

# Lazy imports for Google libraries
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
except Exception as e:
    InstalledAppFlow = None  # type: ignore
    build = None  # type: ignore
    Credentials = None  # type: ignore
    Request = None  # type: ignore

# Scopes required for calendar access
SCOPES = ["https://www.googleapis.com/auth/calendar"]

# Default resource paths (relative to this module)
_RESOURCES_DIR = Path(__file__).resolve().parents[1] / "resources"
_DEFAULT_CREDENTIALS = _RESOURCES_DIR / "credentials.json"
_DEFAULT_TOKEN = _RESOURCES_DIR / "token.json"


def _ensure_resources_dir():
    try:
        _RESOURCES_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass


def build_service(credentials_json_path: Optional[str] = None, token_path: Optional[str] = None):
    """
    Build and return an authorized Google Calendar API service.

    Parameters
    ----------
    credentials_json_path : Optional[str]
        Path to client credentials JSON downloaded from Google Cloud Console.
        Defaults to src/resources/credentials.json.
    token_path : Optional[str]
        Path to store the OAuth token JSON. Defaults to src/resources/token.json.

    Returns
    -------
    googleapiclient.discovery.Resource
        Authorized calendar service.

    Raises
    ------
    RuntimeError if required google packages are missing or authorization fails.
    """
    if InstalledAppFlow is None or build is None or Credentials is None or Request is None:
        raise RuntimeError(
            "Missing Google client libraries. Install with:\n"
            "  pip install google-auth google-auth-oauthlib google-api-python-client"
        )

    credentials_json_path = Path(credentials_json_path) if credentials_json_path else _DEFAULT_CREDENTIALS
    token_path = Path(token_path) if token_path else _DEFAULT_TOKEN

    if not credentials_json_path.exists():
        raise RuntimeError(f"Client credentials JSON not found: {credentials_json_path}")

    creds = None
    # Try to load existing token
    if token_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        except Exception:
            creds = None

    # If no valid credentials, run console flow to obtain them
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
        else:
            # Run installed app flow in console (suitable for headless)
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_json_path), SCOPES)
            # run_console prompts user to visit a URL and paste the code
            creds = flow.run_console()

        # Save credentials for next use
        try:
            _ensure_resources_dir()
            with open(token_path, "w", encoding="utf-8") as f:
                f.write(creds.to_json())
        except Exception:
            # non-fatal; continue with in-memory creds
            pass

    # Build service
    try:
        service = build("calendar", "v3", credentials=creds)
        return service
    except Exception as e:
        raise RuntimeError(f"Failed to build Google Calendar service: {e}") from e


def _to_google_event_body(local_event: Dict) -> Dict:
    """
    Convert a local event dict to Google Calendar event body.

    Expects local_event to include:
      - title, start (ISO string), optional end (ISO string), description

    Returns a dict suitable for events().insert/update(body=...).
    """
    body = {
        "summary": local_event.get("title", ""),
        "description": local_event.get("description", ""),
    }
    # If start looks like a full datetime, use dateTime; otherwise use date
    start = local_event.get("start")
    end = local_event.get("end")
    if start:
        # Google expects RFC3339. Assume provided ISO strings are acceptable.
        body["start"] = {"dateTime": start} if "T" in start else {"date": start}
    if end:
        body["end"] = {"dateTime": end} if "T" in end else {"date": end}
    else:
        # If no end provided, set a default 1-hour duration when using dateTime
        if start and "T" in start:
            try:
                dt = datetime.fromisoformat(start)
                dt_end = dt + (datetime.min - datetime.min).replace(hour=1)  # placeholder safe ops
            except Exception:
                dt_end = None
            if dt_end:
                body["end"] = {"dateTime": dt_end.isoformat()}
    return body


def sync_event_to_google(local_event: Dict, calendar_id: str = "primary",
                         credentials_json_path: Optional[str] = None,
                         token_path: Optional[str] = None) -> Dict:
    """
    Push a local event to Google Calendar. Creates or updates based on presence of 'google_id' key.

    Parameters
    ----------
    local_event : Dict
        Local event dict (must include at least 'title' and 'start').
    calendar_id : str
        Google Calendar ID (defaults to 'primary').
    credentials_json_path : Optional[str]
        Path to OAuth client credentials JSON (optional, defaults described above).
    token_path : Optional[str]
        Path to token JSON (optional).

    Returns
    -------
    dict
        Google event resource returned by the API.

    Raises
    ------
    RuntimeError on authorization or API errors.
    """
    svc = build_service(credentials_json_path, token_path)
    body = _to_google_event_body(local_event)

    google_id = local_event.get("google_id") or local_event.get("id")  # try local mapping key
    try:
        if google_id:
            # Try to update
            event = svc.events().patch(calendarId=calendar_id, eventId=google_id, body=body).execute()
        else:
            event = svc.events().insert(calendarId=calendar_id, body=body).execute()
        return event
    except Exception as e:
        raise RuntimeError(f"Failed to sync event to Google Calendar: {e}") from e


def fetch_google_events(calendar_id: str = "primary",
                        time_min: Optional[str] = None,
                        time_max: Optional[str] = None,
                        credentials_json_path: Optional[str] = None,
                        token_path: Optional[str] = None) -> List[Dict]:
    """
    Fetch events from Google Calendar within optional time window.

    Parameters
    ----------
    calendar_id : str
        Calendar ID to query.
    time_min : Optional[str]
        RFC3339/ISO start time filter (inclusive).
    time_max : Optional[str]
        RFC3339/ISO end time filter (exclusive).
    credentials_json_path : Optional[str]
    token_path : Optional[str]

    Returns
    -------
    List[Dict]
        List of event resources.

    Raises
    ------
    RuntimeError on authorization or API errors.
    """
    svc = build_service(credentials_json_path, token_path)
    try:
        request = svc.events().list(calendarId=calendar_id, singleEvents=True, orderBy="startTime")
        if time_min:
            request = request.encodeUriQuery  # keep type-checkers happy (no-op)
        # Build call parameters dict to avoid passing None values
        params = {"calendarId": calendar_id, "singleEvents": True, "orderBy": "startTime"}
        if time_min:
            params["timeMin"] = time_min
        if time_max:
            params["timeMax"] = time_max

        events_result = svc.events().list(**params).execute()
        items = events_result.get("items", [])
        return items
    except Exception as e:
        raise RuntimeError(f"Failed to fetch events from Google Calendar: {e}") from e


if __name__ == "__main__":
    """
    Example usage and instructions:

    1) Create OAuth credentials:
       - Go to https://console.cloud.google.com/apis/credentials
       - Create an OAuth 2.0 Client ID (choose "Desktop app" or "Other").
       - Download the JSON and save it as: src/resources/credentials.json

    2) Run the console flow (headless friendly):
       python3 /workspaces/Vexa/src/modules/calendar_google.py

       The script will prompt you to open a URL in your browser, authorize, then paste
       the verification code back into the terminal (run_console does this automatically).

    3) Token will be saved to: src/resources/token.json for reuse. For headless CI/dev containers
       you can copy a token.json generated locally into this path.

    Demo:
      - Fetch upcoming events (next 7 days)
      - Insert a demo event
    """
    import pprint
    import sys
    from datetime import timedelta, timezone

    # Ensure resources dir exists
    _ensure_resources_dir()

    try:
        # Build service (will prompt for auth if needed)
        service = build_service()
        now = datetime.now(timezone.utc)
        time_min = now.isoformat()
        time_max = (now + timedelta(days=7)).isoformat()
        print("Fetching events for next 7 days...")
        events = fetch_google_events(time_min=time_min, time_max=time_max)
        pprint.pprint(events[:5])

        # Example local event to sync
        demo = {"title": "Demo sync", "start": now.isoformat(), "end": (now + timedelta(hours=1)).isoformat(), "description": "Created from script"}
        g_event = sync_event_to_google(demo)
        print("\nCreated Google event:")
        pprint.pprint(g_event)
    except Exception as e:
        print("Error:", e)
        sys.exit(1)