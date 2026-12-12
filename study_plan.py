#!/usr/bin/env python3
"""Generate a dated study schedule as CSV.

Example:
  python3 study_plan.py --start 2027-01-01 --days 60 --minutes 90 \
      --topics listening,reading,vocabulary > plan.csv
"""
import argparse
import csv
import datetime as dt
import sys


def build_plan(start: dt.date, days: int, minutes: int, topics: list[str]):
    if days <= 0:
        raise ValueError("days must be positive")
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    if not topics:
        raise ValueError("at least one topic is required")

    rows = []
    for offset in range(days):
        day = start + dt.timedelta(days=offset)
        # Every seventh day is review; other days rotate through topics.
        topic = "review" if (offset + 1) % 7 == 0 else topics[offset % len(topics)]
        focus_minutes = round(minutes * 0.8)
        rows.append(
            {
                "date": day.isoformat(),
                "day": offset + 1,
                "topic": topic,
                "focus_minutes": focus_minutes,
                "review_minutes": minutes - focus_minutes,
                "done": "",
                "score_or_notes": "",
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=60)
    parser.add_argument("--minutes", type=int, default=90)
    parser.add_argument("--topics", default="listening,reading,vocabulary")
    args = parser.parse_args()

    try:
        start = dt.date.fromisoformat(args.start)
        topics = [item.strip() for item in args.topics.split(",") if item.strip()]
        rows = build_plan(start, args.days, args.minutes, topics)
    except ValueError as exc:
        parser.error(str(exc))

    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
