
import os
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build

from datetime import datetime, timedelta

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load the .env file
load_dotenv(PROJECT_ROOT / ".env")

# Read configuration
credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
calendar_id = os.getenv("GOOGLE_CALENDAR_ID")

# Permissions needed by our application
SCOPES = [
    "https://www.googleapis.com/auth/calendar.events"
]


def get_calendar_service():

    if not credentials_path or not calendar_id:
        raise ValueError("Google Calendar configuration is missing.")

    key_path = PROJECT_ROOT / credentials_path

    if not key_path.exists():
        raise FileNotFoundError("Google credentials file not found.")

    credentials = service_account.Credentials.from_service_account_file(
        str(key_path),
        scopes=SCOPES
    )

    service = build(
        "calendar",
        "v3",
        credentials=credentials
    )

    return service

def create_event(summary, description, start, duration_minutes=20):

    service = get_calendar_service()

    # Convert the start time into a datetime object
    start_datetime = datetime.fromisoformat(start)

    if start_datetime.tzinfo is None:
        raise ValueError("Appointment time must include a timezone.")

    # Calculate the ending time
    end_datetime = start_datetime + timedelta(
        minutes=duration_minutes
    )

    event = {
        "summary": summary,
        "description": description,
        "start": {
            "dateTime": start_datetime.isoformat(),
            "timeZone": "Africa/Algiers"
        },
        "end": {
            "dateTime": end_datetime.isoformat(),
            "timeZone": "Africa/Algiers"
        }
    }

    created_event = service.events().insert(
        calendarId=calendar_id,
        body=event
    ).execute()

    return created_event


def list_events():

    service = get_calendar_service()

    result = service.events().list(
        calendarId=calendar_id,
        maxResults=50,
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    return result.get("items", [])


def delete_event(event_id):

    service = get_calendar_service()

    service.events().delete(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    return {
        "status": "success",
        "message": "Event deleted successfully."
    }
