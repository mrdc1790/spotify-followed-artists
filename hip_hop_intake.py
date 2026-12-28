"""Preview an atomic Sheets batch for confirmed artists in a typed ratings table."""

import json
import sys
import unicodedata
from decimal import Decimal, InvalidOperation


RATING_CHOICES = {Decimal(step) / 4 for step in range(4, 21)}


def has_rating_choices(column):
    condition = column.get("dataValidationRule", {}).get("condition", {})
    values = condition.get("values", [])
    if condition.get("type") != "ONE_OF_LIST" or len(values) != len(RATING_CHOICES):
        return False
    try:
        return {Decimal(value["userEnteredValue"]) for value in values} == RATING_CHOICES
    except (InvalidOperation, KeyError, TypeError):
        return False


def artist_key(name):
    if not isinstance(name, str):
        raise ValueError("Expected an artist name.")
    key = "".join(c for c in unicodedata.normalize("NFKD", name.casefold()) if c.isalnum())
    if not key:
        raise ValueError("Review blank or symbol-only names before planning intake.")
    return key


def plan_intake(table, artists, candidates):
    """Use a fresh complete table snapshot and a list of identity-reviewed names."""
    if not isinstance(artists, list) or not isinstance(candidates, list):
        raise ValueError("Supply arrays of current artists and reviewed candidates.")
    bounds = table["range"]
    end = bounds["endRowIndex"]
    if (bounds.get("startRowIndex", 0) or bounds.get("startColumnIndex", 0)
            or bounds["endColumnIndex"] != 9 or end < 3 or end != len(artists) + 1):
        raise ValueError("Expected a complete A:I table with one header and at least two artists.")
    columns = table["columnProperties"]
    if (len(columns) != 9 or columns[0]["columnName"] != "Artist"
            or columns[-1]["columnName"] != "Total Score"):
        raise ValueError("Check the rating table headers.")
    for index, column in enumerate(columns[1:8], 1):
        if (column.get("columnIndex") != index or column.get("columnType") != "DROPDOWN"
                or not has_rating_choices(column)):
            raise ValueError("Check all seven dropdowns for ratings from 1 to 5 in quarter steps.")

    seen = {artist_key(name) for name in artists}
    exact = {name.strip() for name in artists}
    spellings = {}
    for name in candidates:
        spellings.setdefault(artist_key(name), set()).add(name.strip())
    additions, skipped, review = [], [], []
    for candidate in candidates:
        key = artist_key(candidate)
        name = candidate.strip()
        if name in exact:
            skipped.append(name)
        elif key in seen or len(spellings[key]) > 1:
            review.append(name)
        else:
            additions.append(name)
            seen.add(key)
            exact.add(name)

    plan = {"additions": additions, "skipped": skipped, "review": review, "requests": []}
    if not additions:
        return plan

    # Inserting before the last artist expands the typed table and inherits its dropdowns.
    sheet_id = bounds["sheetId"]
    first = end - 1
    stop = first + len(additions)

    def rectangle(top, bottom, left, right):
        return {
            "sheetId": sheet_id, "startRowIndex": top, "endRowIndex": bottom,
            "startColumnIndex": left, "endColumnIndex": right,
        }

    plan["requests"] = [
        {"insertDimension": {
            "range": {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": first, "endIndex": stop},
            "inheritFromBefore": True,
        }},
        {"updateCells": {
            "range": rectangle(first, stop, 0, 1),
            "rows": [{"values": [{"userEnteredValue": {"stringValue": name}}]} for name in additions],
            "fields": "userEnteredValue",
        }},
        {"copyPaste": {
            "source": rectangle(first - 1, first, 8, 9),
            "destination": rectangle(first, stop, 8, 9),
            "pasteType": "PASTE_FORMULA", "pasteOrientation": "NORMAL",
        }},
        {"sortRange": {
            "range": rectangle(1, stop + 1, 0, 9),
            "sortSpecs": [{"dimensionIndex": 0, "sortOrder": "ASCENDING"}],
        }},
    ]
    return plan


if __name__ == "__main__":
    snapshot = json.load(sys.stdin)
    print(json.dumps(plan_intake(snapshot["table"], snapshot["artists"], snapshot["candidates"])))
