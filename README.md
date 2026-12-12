# Study Plan Generator — the one that survives missed days

Most study planners work until you miss a day. Then the missed sessions
pile onto tomorrow, the review queue doubles, and the plan gets quietly
abandoned. This tool is built around that moment instead.

## What it does differently

- **Missed days replan, they don't double.** `--missed 4` spreads the
  catch-up as a small daily top-up capped at 25% of your budget. If the
  remaining work no longer fits before the exam, it says so and tells
  you to drop scope — it doesn't hide the overflow.
- **Review load is forecast, not a surprise.** Every new topic schedules
  reviews at +1/+3/+7/+14 days. Each row shows what is due and how many
  minutes it costs. When reviews would fill 60% of the day, new material
  pauses automatically for that day.
- **The final week tapers.** New topics stop 7 days before the exam:
  one mock test, then error review, then a light final day. Material
  first seen in the last week gets almost no reviews before test day,
  so the plan protects what is already in memory.
- **Weekdays and weekends differ.** `--minutes 60 --weekend-minutes 150`
  matches a work schedule instead of pretending every day is equal.
- **Weak areas get more time.** `--weights reading:2` rotates a weak
  topic in twice as often.
- **Sessions split into finishable blocks.** 90 minutes becomes
  `25+25+25+15`, so a bad day still has a block you can complete.
- **Calendar export.** `--format ics` writes a file Google Calendar and
  Apple Calendar can import, one event per study day.

## Use it

Exam countdown (recommended):

```bash
python3 study_plan.py --start 2027-01-01 --exam 2027-03-02 \
  --minutes 60 --weekend-minutes 150 \
  --topics listening,reading,writing --weights reading:2 > plan.csv
```

Fell behind? Replan from today:

```bash
python3 study_plan.py --start 2027-01-20 --exam 2027-03-02 \
  --minutes 60 --topics listening,reading,writing --missed 4 > plan.csv
```

Calendar file instead of CSV:

```bash
python3 study_plan.py --start 2027-01-01 --exam 2027-03-02 \
  --minutes 60 --topics listening,reading,writing \
  --format ics > plan.ics
```

Classic fixed-length plan still works:

```bash
python3 study_plan.py --start 2027-01-01 --days 60 --minutes 90 \
  --topics listening,reading,vocabulary > plan.csv
```

Open the CSV in Excel, Google Sheets, or LibreOffice. Columns include
the phase (build / review / mock / taper), topics due for review, the
review load, and blank columns for completion and notes. It contains no
exam questions and makes no score promises.

## Test

```bash
python3 -m unittest -v
```

By Hiri at SeoulDayByDay.
