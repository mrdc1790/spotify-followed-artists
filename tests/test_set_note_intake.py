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

    def test_joint_billing_is_one_performance_and_solo_credits_stay_separate(self):
        parsed = read_notebook(
            "2026-12-05 | Synthetic hall\nNorth B2B South - 8\nNorth - 7\nSouth - 9\n",
            date(2026, 12, 1),
        )
        aliases = {"North B2B South": "North and South"}
        existing = [{"date": "2026-12-05", "artist": "North and South", "rating": 8}]
        plan = plan_sets(parsed, existing, aliases)
        self.assertEqual(plan["unchanged"], 1)
        self.assertEqual([row["artist"] for row in plan["additions"]], ["North", "South"])
        replay = plan_sets(parsed, existing + plan["additions"], aliases)
        self.assertEqual(replay, {"additions": [], "unchanged": 3, "rating_fills": [], "review": []})

    def test_alias_collision_cannot_fill_a_score_on_the_wrong_show(self):
        parsed = read_notebook("2026-12-05\nEarly Name - 8\n", date(2026, 12, 1))
        existing = [{"date": "2026-12-05", "artist": artist, "rating": None}
                    for artist in ("Early Name", "Later Name")]
        plan = plan_sets(parsed, existing, {"Early Name": "Later Name"})
        self.assertEqual(plan["review"], [{"line": 2, "reason": "ambiguous repeat billing"}])
        self.assertEqual(plan["rating_fills"], [])
        self.assertEqual(plan["additions"], [])

    def test_date_correction_needs_review_before_replaying_the_export(self):
        parsed = read_notebook(
            "2027-01-01 | Synthetic hall\nOld Billing - 8\n", date(2026, 12, 30)
        )
        aliases = {"Old Billing": "New Billing"}
        previous = {"date": "2026-12-31", "artist": "New Billing", "rating": 8}
        plan = plan_sets(parsed, [previous], aliases)
        # Dates distinguish genuine repeats too. The preview cannot infer a correction.
        self.assertEqual(plan["additions"], parsed["records"])
        corrected = {**previous, "date": "2027-01-01"}
        replay = plan_sets(parsed, [corrected], aliases)
        self.assertEqual(replay, {"additions": [], "unchanged": 1, "rating_fills": [], "review": []})

    def test_repeated_billing_is_held_for_review(self):
        parsed = read_notebook(
            "2026-12-05\nSame Act - 8\nSame act - 9\n", date(2026, 11, 28)
        )
        plan = plan_sets(parsed, [], {})
        self.assertEqual(plan["additions"], [])
        self.assertEqual(len(plan["review"]), 2)


if __name__ == "__main__":
    unittest.main()
