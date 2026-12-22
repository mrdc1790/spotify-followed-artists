"""Preview dated performances from a plain-text set notebook."""

import argparse
import calendar
from collections import Counter, defaultdict
import json
import re
import unicodedata
from datetime import date
from pathlib import Path


MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
YEAR = re.compile(r"(20\d{2}):?")
ISO_DATE = re.compile(r"(20\d{2}-\d{2}-\d{2})(?:\s*\|\s*(.+))?")
SET = re.compile(
    r"(.+?)\s+[-–—]\s*(\?|-?\d+(?:\.\d+)?(?:\+|ish)?(?:/10)?)"
    r"(?:\s+(.+))?",
    re.IGNORECASE,
)
DAY = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?(?:\s*[:,.)]\s*|\s+|$)(.*)", re.I)
DATE_RANGE = re.compile(r"(\d{1,2})\s*[-–]\s*(\d{1,2})(?=[:\s]|$)\s*:?\s*(.*)")


def event_label(label):
    return re.split(r"(?i)(?:^|\s)w(?:ith)?\s+", label, maxsplit=1)[0].rstrip(":").strip()


def read_notebook(text, after):
    """Return candidate rows and entries needing review after the supplied date."""
    year = month = 0
    show_date = None
    festival = ""
    event = ""
    watching = True
    records = []
    review = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip().lstrip("•").strip()
        if not line:
            continue
        if line.lower().rstrip(":") == "overall festivals":
            watching = False
            show_date = None
            year = month = 0
            continue
        if match := YEAR.fullmatch(line):
            year = int(match[1])
            month = 0
            show_date = None
            festival = ""
            watching = True
            continue
        if match := ISO_DATE.fullmatch(line):
            try:
                show_date = date.fromisoformat(match[1])
            except ValueError:
                review.append({"line": number, "reason": "invalid date"})
                show_date = None
                continue
            year, month = show_date.year, show_date.month
            event = match[2] or ""
            festival = ""
            watching = True
            continue
        if not watching:
            continue
        if line.lower().rstrip(":") in MONTHS:
            month = MONTHS[line.lower().rstrip(":")]
            show_date = None
            festival = ""
            continue
        if match := DATE_RANGE.fullmatch(line):
            festival = event_label(match[3])
            show_date = None
            continue
        if match := SET.fullmatch(line):
            if not show_date or show_date <= after:
                continue
            artist, rating, comment = match.groups()
            if artist.strip() == "?" or re.match(
                r"(?i)^(?:afters?\b|surprise afters\b|local dj\b|unknown\b)", artist
            ):
                review.append({"line": number, "reason": "billing unspecified"})
                continue
            rating = rating.lower().removesuffix("/10").removesuffix("ish").removesuffix("+")
            if rating == "?":
                score = None
            elif not 0 <= float(rating) <= 10:
                review.append({"line": number, "reason": "invalid rating"})
                continue
            else:
                score = float(rating)
            records.append({
                "line": number,
                "date": show_date.isoformat(),
                "event": event,
                "artist": artist.strip(),
                "rating": score,
                "comment": comment or "",
            })
            continue
        if match := DAY.fullmatch(line):
            show_date = None
            if year and month:
                try:
                    show_date = date(year, month, int(match[1]))
                except ValueError:
                    if (year, month) >= (after.year, after.month):
                        review.append({"line": number, "reason": "invalid day"})
            event = event_label(match[2]) or festival
            continue
        if show_date and show_date > after:
            review.append({"line": number, "reason": "unstructured show text"})
    return {"records": records, "review": review}


def artist_key(artist):
    folded = unicodedata.normalize("NFKD", artist.casefold())
    return re.sub(r"[^a-z0-9]", "", folded)


def plan_sets(parsed, existing, aliases):
    """Compare candidates with rows keyed by ISO date and normalized billing."""
    alias_keys = {artist_key(a): artist_key(b) for a, b in aliases.items()}

    def key(row):
        name = artist_key(row["artist"])
        return row["date"], alias_keys.get(name, name)

    logged = defaultdict(list)
    for row in existing:
        logged[key(row)].append(row)
    duplicate_candidates = Counter(key(row) for row in parsed["records"])
    additions, rating_fills, unchanged = [], [], 0
    review = list(parsed["review"])
    for record in parsed["records"]:
        k = key(record)
        matches = logged[k]
        rating = record["rating"]
        if not k[1] or duplicate_candidates[k] > 1 or len(matches) > 1:
            review.append({"line": record["line"], "reason": "ambiguous repeat billing"})
        elif not matches:
            additions.append(record)
        elif rating is None or rating == matches[0].get("rating"):
            unchanged += 1
        elif matches[0].get("rating") in (None, "", "?"):
            rating_fills.append({"record": record, "existing": matches[0]})
        else:
            review.append({"line": record["line"], "reason": "existing rating differs"})
    return {"additions": additions, "rating_fills": rating_fills, "unchanged": unchanged, "review": review}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 text exported from the notebook")
    parser.add_argument("--after", required=True, type=date.fromisoformat, help="last reconciled date")
    parser.add_argument("--existing", type=Path, help="JSON with existing ISO-dated rows and aliases")
    args = parser.parse_args()
    result = read_notebook(args.input.read_text(encoding="utf-8-sig"), args.after)
    if args.existing is not None:
        existing = json.loads(args.existing.read_text(encoding="utf-8-sig"))
        result = plan_sets(result, existing["rows"], existing.get("aliases", {}))
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
