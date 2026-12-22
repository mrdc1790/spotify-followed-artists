import unittest
from datetime import date

from set_note_intake import plan_sets, read_notebook


class SetNoteIntakeTests(unittest.TestCase):
    def test_comma_heading_keeps_separate_event_and_excludes_festivals(self):
        parsed = read_notebook(
            "2026\nDecember:\n19 w friends\nAct A - 9\n"
            "19, Afters at a gallery\n• Act B - 8\nOverall festivals:\n"
            "20: Festival\nAct C - 10\n",
            date(2026, 11, 28),
        )
        self.assertEqual(
            [(r["artist"], r["event"]) for r in parsed["records"]],
            [("Act A", ""), ("Act B", "Afters at a gallery")],
        )
        self.assertEqual(parsed["review"], [])

    def test_existing_notebook_format_and_year_rollover(self):
        parsed = read_notebook(
            "2026:\nNovember:\n28: w friends\nOlder act - 9\n"
            "December:\n5: w friends\n• Duo A b2b Duo B - 8.25\n3420 - ?\n"
            "2027\nJanuary:\n3: Festival night\nSolo artist - 9/10\n"
            "Overall festivals:\nSome festival 2026\n",
            date(2026, 11, 28),
        )
        self.assertEqual(
            [(r["date"], r["artist"], r["rating"]) for r in parsed["records"]],
            [
                ("2026-12-05", "Duo A b2b Duo B", 8.25),
                ("2026-12-05", "3420", None),
                ("2027-01-03", "Solo artist", 9),
            ],
        )
        self.assertEqual(parsed["review"], [])
        self.assertEqual([r["event"] for r in parsed["records"]], ["", "", "Festival night"])

    def test_festival_range_and_approximate_scores(self):
        parsed = read_notebook(
            "2026\nDecember\n5-6: Festival\n5:\nKnown act - 8.5\n"
            "Afters at a club - 5\nAnother act - 8+\n6:\nLast act - 10\n",
            date(2026, 11, 28),
        )
        self.assertEqual([r["event"] for r in parsed["records"]], ["Festival"] * 3)
        self.assertEqual([r["rating"] for r in parsed["records"]], [8.5, 8, 10])
        self.assertEqual(
            [r["reason"] for r in parsed["review"]],
            ["billing unspecified"],
        )

    def test_plan_replays_without_a_duplicate_and_preserves_existing_rating(self):
        parsed = read_notebook(
            "2026-12-05 | Show\nOld alias - 9\nFillable - 8\nNew add - ?\n",
            date(2026, 11, 28),
        )
        existing = [
            {"date": "2026-12-05", "artist": "Canonical", "rating": 8},
            {"date": "2026-12-05", "artist": "Fillable", "rating": None},
        ]
        aliases = {"Old alias": "Canonical"}
        plan = plan_sets(parsed, existing, aliases)
        self.assertEqual([r["artist"] for r in plan["additions"]], ["New add"])
        self.assertEqual(plan["rating_fills"][0]["record"]["rating"], 8)
        self.assertEqual(plan["review"][0]["reason"], "existing rating differs")
        replay = plan_sets(parsed, [existing[0], plan["rating_fills"][0]["record"], *plan["additions"]], aliases)
        self.assertEqual(replay["additions"], [])
        self.assertEqual(replay["rating_fills"], [])
        self.assertEqual(replay["unchanged"], 2)

    def test_repeated_billing_is_held_for_review(self):
        parsed = read_notebook(
            "2026-12-05\nSame Act - 8\nSame act - 9\n", date(2026, 11, 28)
        )
        plan = plan_sets(parsed, [], {})
        self.assertEqual(plan["additions"], [])
        self.assertEqual(len(plan["review"]), 2)


if __name__ == "__main__":
    unittest.main()
