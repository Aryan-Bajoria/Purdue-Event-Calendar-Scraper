import requests
import json
from datetime import datetime, time

#TODO: Add comments for each function and a few to explain important parts
#TODO: Explain a few of the presets in the config.json file
#TODO: Give the user iptions to set up the config.json file by listing things in the readme and python: i.e. what the fields can be

"""
Scraper.py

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
    Parses a 24 hour timestring into a datetime object.
    
    Args:
        time_str: The string to be converted.
    
    Returns:
        The converted datetime object.
    
    Raises:
        ValueError: If the format is invalid.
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

        if not day_prefs:
            continue

        if instance.get("all_day"):
            return True

        event_time = start_date.time()
        pref_start = parse_time(day_prefs["start"]) if day_prefs.get("start") else time.min
        pref_end = parse_time(day_prefs["end"]) if day_prefs.get("end") else time.max

        if pref_start <= event_time <= pref_end:
            return True
        
    return False
## Add negative event type searches too, say if the user doesn't want to go to a certain type of event
## Convert all relevant fields to text, so that the search is consistent
def match_search(
    search_words,
    omit_event_types,
    omit_event_words,
    event,
    event_type = None,
    audience = None,
    keywords = None,
    event_preferences = None,
    time_preferences = None
    ):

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
    
    if event_type:
        target_types = (
            [t.lower() for t in event_type]
            if isinstance(event_type, list)
            else [event_type.lower()]
        )
        if not any(et in target_types for et in event_types):
            return False
    elif event_preferences:
        preferred_types = [t.lower() for t in event_preferences.get("preferred_event_types", [])]
        if preferred_types and not any(et in preferred_types for et in event_types):
            return False

    if time_preferences and not check_time_preferences(event.get("event_instances", []), time_preferences):
        return False
    return True

def load_config(config_path = "../config.json"):
    with open(config_path, "rt", encoding = "utf-8") as file:
        return json.load(file)

def main():
    config = load_config("config.json")

    API_URL = "https://events.purdue.edu/api/2/events?days=7&pp=100" # Fetches events for the next seven days
    response = requests.get(API_URL)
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
            audience = config.get("audience"),
            keywords = config.get("keywords"),
            event_preferences = config.get("event_preferences"),
            time_preferences = config.get("time_preferences"),
        ):
            filtered_events.append(event)

    print(filtered_events_titles)

if __name__ == "__main__":
    main()
