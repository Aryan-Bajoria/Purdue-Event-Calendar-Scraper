#!/bin/bash

#Find the absolute path of the scripts file
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SCRIPT="$ROOT/src/scraper.py"
CRON_JOB="0 10 * * 1 \"$ROOT/.venv/bin/python3\" \"$SCRIPT\""

(crontab -l 2>/dev/null | grep -F "$SCRIPT") &&  {
    echo "Cron job already exists."
    exit 0
}

(crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -

echo "Cron job set up for every week for 10:00 a.m. every Monday"