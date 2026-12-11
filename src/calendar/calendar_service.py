
import os
from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build
from datetime import datetime, timedelta
# Load the variables from our .env file
load_dotenv()

# Permission required to read and modify Google Calendar
SCOPES = ["https://www.googleapis.com/auth/calendar"]


def get_calendar_service():

    # Get the credentials file path from .env
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    # Get the calendar ID from .env
    calendar_id = os.getenv("GOOGLE_CALENDAR_ID")

    if not credentials_path:
        raise ValueError("Google credentials path is missing.")

    if not calendar_id:
        raise ValueError("Google Calendar ID is missing.")

    # Authenticate our Python application
    credentials = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=SCOPES
    )

    # Build the Google Calendar service
    service = build("calendar", "v3", credentials=credentials)

    return service, calendar_id



def get_events(service, calendar_id):

    result = service.events().list(
        calendarId=calendar_id,
        maxResults=20,
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    events = result.get("items", [])

    return events


def create_event(service, calendar_id, appointment):
    start = datetime.fromisoformat(appointment["start"])

    end = start + timedelta(
        minutes=appointment["duration_minutes"]
    )

    event = {
        "summary": f"Appointment - {appointment['name']}",
        "description": f"Patient phone: {appointment['phone']}",
        "start": {
            "dateTime": start.isoformat(),
            "timeZone": "Africa/Algiers"
        },
        "end": {
            "dateTime": end.isoformat(),
            "timeZone": "Africa/Algiers"
        }
    }

    created_event = service.events().insert(
        calendarId=calendar_id,
        body=event
    ).execute()

    return created_event


    created_event = service.events().insert(
        calendarId=calendar_id,
        body=event
    ).execute()

    print("Appointment created successfully!")
    print("Event ID:", created_event["id"])


def delete_event(service, calendar_id, event_id):

    service.events().delete(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    print("Appointment deleted successfully!")


def update_event(service, calendar_id, event_id):

    # Retrieve the existing event
    event = service.events().get(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()

    # Change its starting time
    event["start"] = {
        "dateTime": "2026-12-06T10:00:00+01:00",
        "timeZone": "Africa/Algiers"
    }

    # Change its ending time
    event["end"] = {
        "dateTime": "2026-12-06T10:20:00+01:00",
        "timeZone": "Africa/Algiers"
    }

    # Send the updated event to Google
    updated_event = service.events().update(
        calendarId=calendar_id,
        eventId=event_id,
        body=event
    ).execute()

    print("Appointment updated successfully!")
    print("New start:", updated_event["start"]["dateTime"])
#translate Google Calendar events into the format our scheduler already understands.

def convert_events_to_appointments(events):

    appointments = []

    for event in events:

        start_info = event.get("start", {})
        end_info = event.get("end", {})

        if "dateTime" not in start_info or "dateTime" not in end_info:
            continue

        start = datetime.fromisoformat(start_info["dateTime"])
        end = datetime.fromisoformat(end_info["dateTime"])

        duration = int((end - start).total_seconds() / 60)

        # Extract the patient's name
        summary = event.get("summary", "Unknown")
        name = summary.removeprefix("Appointment - ").strip()

        # Extract the patient's phone number
        description = event.get("description", "")
        if description.startswith("Patient phone: "):
            phone = description.removeprefix("Patient phone: ").strip()
        else:
            phone = ""

        appointment = {
            "name": name,
            "phone": phone,
            "start": start.isoformat(),
            "duration_minutes": duration,
            "event_id": event.get("id")
        }

        appointments.append(appointment)

    return appointments


