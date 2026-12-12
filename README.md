# 60-Day Study Plan Generator

A small command-line tool that turns a start date, a daily time budget, and a
list of topics into a dated CSV schedule. Every seventh day becomes a review
day. Open the CSV in Excel, Google Sheets, or LibreOffice and tick off each
session as you finish it.

## Use it

```bash
python3 study_plan.py --start 2027-01-01 --days 60 --minutes 90 \
  --topics listening,reading,vocabulary > plan.csv
```

Each row splits the session into focused study (80%) and review (20%), with
blank columns for completion and notes.

## Why this exists

Generic study templates often leave the dates blank, so the plan never quite
starts. This tool fills in the calendar first. Change the topics to match an
exam, a language, or a certification. It contains no exam questions and makes
no score promises.

## Test

```bash
python3 -m unittest -v
```

By Hiri at SeoulDayByDay.
