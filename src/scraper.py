import requests
import json
import csv
import shutil
from pathlib import Path
from datetime import datetime, time

"""
Scraper

Uses the Purdue Events Calendar API to fetch events from the next 7 days.
Finds your preferences from a config file.
Matches your preferences to the events.
Saves relevant events as a csv file on your desktop.
"""

def parse_time(time_str):
    """
    Parses a 24 hour timestring into a datetime object.
    
    Args:
        time_str: The string to be converted.
    
    Returns:
        The converted datetime object.
    
    Raises:
        ValueError: If the format is invalid.
    """
    return datetime.strptime(time_str, "%H:%M").time()


def check_time_preferences(event_instances, time_preferences):
    """
    Checks if any of the event timings are within a user's time preferences

    Args:
        event_instances: A list of event instance dictionaries.
        time_preferences: A disctionary with optional weekdays and weekends 
            preference options for the user.

    Returns:
        True if atleast one of the event start timings lands within the user's
        preference window, if provided. Also returns True f the time preferences are not provided.
        Otherwise returns False.

    Raises:
        ValueError: If a start or end time is not in valid "HH:MM" format.
    """

    if not event_instances or not time_preferences:
        return True

    weekdays = time_preferences.get("weekdays", {})
    weekends = time_preferences.get("weekends", {})

    for item in event_instances:
        instance = item.get("event_instance", {})
        start_str = instance.get("start")
        if not start_str:
            continue

        try:
            start_date = datetime.fromisoformat(start_str)
        except ValueError:
            continue

        is_weekend = start_date.weekday() >= 5
        day_prefs = weekends if is_weekend else weekdays

        if not day_prefs or not day_prefs.get("enabled", True):
            continue

        if instance.get("all_day"):
            return True

        event_time = start_date.time()
        pref_start = parse_time(day_prefs["start_time"]) if day_prefs.get("start_time") else time.min
        pref_end = parse_time(day_prefs["end_time"]) if day_prefs.get("end_time") else time.max

        if pref_start <= event_time <= pref_end:
            return True
    return False


def match_search(
    search_words,
    omit_event_types,
    omit_event_words,
    event,
    audience = None,
    keywords = None,
    event_preferences = None,
    time_preferences = None
    ):
    """
    Matches events against user preferences

    Args:
        search_words: A list of words of user-interest to search for.
        omit_event_types: A list of event types to omit from the results.
        omit_event_words: A list of words to omit from the results.
        event: The event object being matched to user preferences.
        audience: Optional string/list specifying the event audience(s).
        keywords: Disctionary with include/exclude wordlists.
        event_preferences: Optional dictionary specifying the event type(s).
        time_preferences: Optional dictionary with "weekdays" and "weekends" time periods specifying the time preferences.

    Returns:
        True if the event matches on all criteria, False otherwise.

    Raises:
        ValueError: if time_preferences not in proper format
    
    """

    filters = event.get("filters", {})
    keywords = keywords or {}

    include_words = [keyword.lower() for keyword in keywords.get("include", [])] +[word.lower() for word in (search_words or [])]
    exclude_words = [keyword.lower() for keyword in keywords.get("exclude", [])] +[word.lower() for word in (omit_event_words or [])]

    #String of all relevant, searchable fields in the event fetched from the API
    searchable_text = " ".join([
        str(event.get("title") or ""),
        str(event.get("description") or ""),
        str(event.get("description_text") or ""),
        " ".join(event.get("keywords") or []),
        " ".join(event.get("tags") or []),
    ]).lower()

    if any(word in searchable_text for word in exclude_words):
        return False

    if include_words and not any(word in searchable_text for word in include_words):
        return False

    if audience:
        event_audiences = [
            aud.get("name", "").lower()
            for aud in filters.get("event_audience", [])
        ]

        #Runs the comprehension if audience is a list
        target_audiences = (
            [aud.lower() for aud in audience]
            if isinstance(audience, list)
            else [audience.lower()]
        )
        if not any(aud in target_audiences for aud in event_audiences):
            return False

    event_types = [et.get("name", "").lower() for et in filters.get("event_types", [])]
    omitted_types = [ot.lower() for ot in (omit_event_types or [])]

    if any(et in omitted_types for et in event_types):
        return False
    
    if event_preferences:
        preferred_types = [t.lower() for t in event_preferences.get("preferred_event_types", [])]
        if preferred_types and not any(et in preferred_types for et in event_types):
            return False

    if time_preferences and not check_time_preferences(event.get("event_instances", []), time_preferences):
        return False
    return True

def load_config(config_path = "config.json"):
    """
    Loads the config.json file

    Args:
        config_path: Path to the config.json file
    
    Returns:
        Loaded config file as a python dictionary object.
    
    Raises:
        FileNotFoundError: If the config file does not exist at the config path
        json.JSONDecodeError: If the config file contains invalid json.  
    """
    with open(config_path, "rt", encoding = "utf-8") as file:
        return json.load(file)


def main():
    BASE_DIR = Path(__file__).resolve().parent.parent
    config = load_config(BASE_DIR / "config.json")

    API_URL = "https://events.purdue.edu/api/2/events?days=7&pp=100" # Fetches events for the next seven days
    response = requests.get(API_URL, timeout=15)
    response.raise_for_status()
    data = response.json()

    # Use this to see the format of a single event fetched from the api.
    # print(data['events'][0]) 

    events = data['events']

    filtered_events = []

    for item in events:
        event = item.get("event", {})
        if match_search(
            search_words=config.get("search_words"),
            omit_event_types = config.get("omit_event_types"),
            omit_event_words = config.get("omit_event_words"),
            event = event,
            audience = config.get("audience_type"),
            keywords = config.get("keywords"),
            event_preferences = config.get("event_preferences"),
            time_preferences = config.get("time_preferences"),
        ):
            filtered_events.append(event)

    output_config = config.get("output", {})
    output_dir = Path(output_config.get("directory", ".")).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / output_config.get("filename", "events.csv")

    fields = ["Title", "Start Time", "End Time", "Location", "Link"]
    with open(output_file, "wt", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for event in filtered_events:
            instances = event.get("event_instances", [])
            first_instance = instances[0].get("event_instance", {}) if instances else {}

            writer.writerow({
                "Title" : event.get("title", ""),
                "Start Time" : first_instance.get("start", ""),
                "End Time" : "All Day" if first_instance.get("all_day") else (first_instance.get("end") or ""),
                "Location" : event.get("location_name") or "",
                "Link" : event.get("localist_url", "")
            })

    # Makes a copy in the data directory for easier access by the attendance tracker
    data_dir = BASE_DIR / "data"
    data_dir.mkdir(exist_ok=True)
    shutil.copy2(output_file, data_dir / "latest_events.csv")

    print(f"Saved {len(filtered_events)} events to {output_dir}")


if __name__ == "__main__":
    main()
