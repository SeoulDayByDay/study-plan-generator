#!/usr/bin/env python3
"""Exam-countdown study planner that survives missed days.

Most planners break the first time life happens: missed sessions pile onto
tomorrow, review load doubles, and the plan gets abandoned. This one is
built around the three moments that actually kill a study plan:

1. Falling behind  -> ``--missed N`` replans what is left instead of
   doubling tomorrow. It tells you plainly if the remaining work no
   longer fits before the exam.
2. Review pile-up  -> every new topic schedules reviews at +1/+3/+7/+14
   days, and the plan forecasts that load per day. When reviews would
   crowd out the day, new material pauses automatically.
3. The final week  -> new topics stop 7 days before the exam. The last
   week is a mock, error review, and light days, because material first
   seen then gets almost no reviews before test day.

Examples:
  # Classic dated plan (CSV)
  python3 study_plan.py --start 2027-01-01 --days 60 --minutes 90 \
      --topics listening,reading,vocabulary > plan.csv

  # Exam countdown with weekday/weekend budgets, exported to a calendar
  python3 study_plan.py --start 2027-01-01 --exam 2027-03-02 \
      --minutes 60 --weekend-minutes 150 \
      --topics listening,reading,writing --weights reading:2 \
      --format ics > plan.ics

  # You missed 4 days. Replan from today instead of doubling up.
  python3 study_plan.py --start 2027-01-20 --exam 2027-03-02 \
      --minutes 60 --topics listening,reading,writing --missed 4
"""
import argparse
import csv
import datetime as dt
import sys

REVIEW_INTERVALS = (1, 3, 7, 14)
TAPER_DAYS = 7
# A review of one topic session is budgeted at this share of a session.
REVIEW_SHARE = 0.2


def _weighted_rotation(topics, weights):
    """Expand topics by weight, interleaved so heavy topics spread out."""
    counts = {t: max(1, round(weights.get(t, 1))) for t in topics}
    rotation = []
    while any(counts.values()):
        for topic in topics:
            if counts[topic]:
                rotation.append(topic)
                counts[topic] -= 1
    return rotation


def build_plan(start, days, minutes, topics, weekend_minutes=None,
               weights=None, exam=None, missed=0):
    """Build dated rows. With ``exam`` set, ``days`` is derived from it."""
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    if weekend_minutes is not None and weekend_minutes <= 0:
        raise ValueError("weekend_minutes must be positive")
    if not topics:
        raise ValueError("at least one topic is required")
    if missed < 0:
        raise ValueError("missed must not be negative")
    if exam is not None:
        if exam <= start:
            raise ValueError("exam must be after start")
        days = (exam - start).days  # exam day itself is not a study day
    if days <= 0:
        raise ValueError("days must be positive")

    weights = weights or {}
    rotation = _weighted_rotation(topics, weights)
    review_due = {}  # date -> list of topics due for review
    rows = []
    rotation_index = 0

    for offset in range(days):
        day = start + dt.timedelta(days=offset)
        budget = weekend_minutes if (
            weekend_minutes is not None and day.weekday() >= 5
        ) else minutes
        days_to_exam = (exam - day).days if exam else None
        due = review_due.get(day, [])
        # Forecast review load; cap it at 60% of the day so a backlog
        # can never swallow the whole session.
        # Review cost is based on a normal session, not a long weekend
        # budget, so weekend days stay mostly new material.
        review_minutes = min(
            round(budget * 0.6),
            round(len(due) * minutes * REVIEW_SHARE),
        )

        if exam and days_to_exam == TAPER_DAYS:
            phase, topic = "mock", "mock test"
        elif exam and days_to_exam < TAPER_DAYS:
            phase = "taper"
            topic = "error review" if days_to_exam > 1 else "light review"
        elif not exam and (offset + 1) % 7 == 0:
            phase, topic = "review", "review"
        elif due and review_minutes >= budget * 0.6:
            # Reviews alone fill the cap: pause new material today.
            # This is the anti-backlog brake.
            phase, topic = "review", "review (new paused)"
        else:
            phase = "build"
            topic = rotation[rotation_index % len(rotation)]
            rotation_index += 1
            for interval in REVIEW_INTERVALS:
                due_day = day + dt.timedelta(days=interval)
                if exam is None or due_day < exam:
                    review_due.setdefault(due_day, []).append(topic)

        focus_minutes = budget - review_minutes
        if phase in ("mock",):
            focus_minutes, review_minutes = budget, 0
        if phase == "taper" and days_to_exam == 1:
            focus_minutes = min(focus_minutes, 20)
            review_minutes = 0

        rows.append({
            "date": day.isoformat(),
            "day": offset + 1,
            "days_to_exam": days_to_exam if days_to_exam is not None else "",
            "phase": phase,
            "topic": topic,
            "reviews_due": ";".join(due),
            "review_load": len(due),
            "focus_minutes": focus_minutes,
            "review_minutes": review_minutes,
            "blocks": _blocks(focus_minutes + review_minutes),
            "done": "",
            "score_or_notes": "",
        })

    if missed:
        rows = _apply_missed(rows, missed, minutes)
    return rows


def _blocks(total_minutes, block=25):
    """Split a session into finishable blocks, e.g. 90 -> '25+25+25+15'."""
    if total_minutes <= 0:
        return ""
    parts = []
    remaining = total_minutes
    while remaining > block:
        parts.append(block)
        remaining -= block
    parts.append(remaining)
    return "+".join(str(p) for p in parts)


def _apply_missed(rows, missed, minutes):
    """Annotate a replan after missed days; never double tomorrow.

    The missed sessions are spread as a small daily top-up capped at
    25% of the daily budget. Anything that cannot fit before the end
    of the plan is reported as scope to drop, not hidden.
    """
    if not rows:
        return rows
    missed_minutes = missed * minutes
    cap_per_day = max(5, round(minutes * 0.25))
    capacity = cap_per_day * len(rows)
    top_up = min(cap_per_day, -(-missed_minutes // len(rows)))
    for row in rows:
        row["catch_up_minutes"] = top_up
    overflow = missed_minutes - capacity
    rows[0]["score_or_notes"] = (
        f"Replanned after {missed} missed day(s): +{top_up} min/day "
        f"catch-up (capped, no doubling)."
        + (f" {overflow} min do not fit before the exam - drop scope, "
           f"starting with your strongest topic." if overflow > 0 else
           " Everything still fits.")
    )
    return rows


def feasibility(rows, minutes):
    """Plain-language check: does the catch-up load actually fit?"""
    if not rows or "catch_up_minutes" not in rows[0]:
        return None
    return rows[0]["score_or_notes"]


def to_ics(rows, title="Study session"):
    """Render rows as an iCalendar file for Google/Apple Calendar."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//SeoulDayByDay//study-plan-generator//EN"]
    for row in rows:
        date = row["date"].replace("-", "")
        summary = f"{title}: {row['topic']}"
        if row["reviews_due"]:
            summary += f" (review: {row['reviews_due']})"
        lines += [
            "BEGIN:VEVENT",
            f"UID:{date}-{row['day']}@seouldaybyday",
            f"DTSTART;VALUE=DATE:{date}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{row['focus_minutes']} min focus + "
            f"{row['review_minutes']} min review. Blocks: {row['blocks']}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _parse_weights(text):
    weights = {}
    for item in (text or "").split(","):
        if ":" in item:
            topic, _, value = item.partition(":")
            weights[topic.strip()] = float(value)
    return weights


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=60)
    parser.add_argument("--exam", help="exam date YYYY-MM-DD; overrides --days")
    parser.add_argument("--minutes", type=int, default=90,
                        help="weekday minutes per day")
    parser.add_argument("--weekend-minutes", type=int, default=None)
    parser.add_argument("--topics", default="listening,reading,vocabulary")
    parser.add_argument("--weights", default="",
                        help="e.g. reading:2,writing:1 for weak areas")
    parser.add_argument("--missed", type=int, default=0,
                        help="days you fell behind; replans without doubling")
    parser.add_argument("--format", choices=("csv", "ics"), default="csv")
    args = parser.parse_args()

    try:
        rows = build_plan(
            dt.date.fromisoformat(args.start),
            args.days,
            args.minutes,
            [t.strip() for t in args.topics.split(",") if t.strip()],
            weekend_minutes=args.weekend_minutes,
            weights=_parse_weights(args.weights),
            exam=dt.date.fromisoformat(args.exam) if args.exam else None,
            missed=args.missed,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if args.format == "ics":
        sys.stdout.write(to_ics(rows))
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
