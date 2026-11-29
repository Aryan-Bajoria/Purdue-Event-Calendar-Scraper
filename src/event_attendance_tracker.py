"""
Event Attendance Tracker

Asks you to select the event you attended
Uses the copy of events.csv in the data directory to fetch event details
Asks you for optional notes on the event
Appends the details to the attendance.csv file for future use
"""

import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
data_dir = BASE_DIR / "data"
events_csv = data_dir / "latest_events.csv"
attendance_csv = data_dir / "attendance.csv"

with open(events_csv, "r", encoding = "utf-8", newline="") as file:
    events = list(csv.DictReader(file))

for i in range(len(events)):
    e = events[i]
    print(f"{i+1}. {e['Title']}")

choice = input("Event number attended(or q to exit): ").strip()
if not choice.isdigit() or not(1 <= int(choice) <= len(events)):
    raise SystemExit

event = events[int(choice) - 1]
event["Notes"] = input("Notes (optional): ").strip()

with open(attendance_csv, "a", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=event.keys())
    if file.tell() == 0:
        writer.writeheader()
    writer.writerow(event)

print(event['Title'], "added to attendance list.")