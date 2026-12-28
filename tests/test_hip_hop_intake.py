import unittest

from hip_hop_intake import plan_intake


class HipHopIntakeTests(unittest.TestCase):
    def setUp(self):
        self.artists = ["Aster", "Forest", "Zephyr"]
        self.table = {
            "range": {"sheetId": 42, "endColumnIndex": 9, "endRowIndex": 4},
            "columnProperties": [
                {"columnName": "Artist"},
                *[{
                    "columnIndex": index,
                    "columnType": "DROPDOWN",
                    "dataValidationRule": {"condition": {
                        "type": "ONE_OF_LIST",
                        "values": [{"userEnteredValue": f"{step / 4:.2f}"} for step in range(4, 21)],
                    }},
                } for index in range(1, 8)],
                {"columnName": "Total Score"},
            ],
        }

    def test_insert_names_only_inherit_dropdowns_copy_formula_and_sort_full_rows(self):
        names = ["Blue Echo", "=Literal"]
        plan = plan_intake(self.table, self.artists, names)
        insert, write, copy, sort = plan["requests"]
        self.assertEqual(insert["insertDimension"]["range"], {
            "sheetId": 42, "dimension": "ROWS", "startIndex": 3, "endIndex": 5,
        })
        self.assertTrue(insert["insertDimension"]["inheritFromBefore"])
        self.assertEqual(write["updateCells"]["range"]["endColumnIndex"], 1)
        self.assertEqual(write["updateCells"]["rows"][1]["values"][0]["userEnteredValue"],
                         {"stringValue": "=Literal"})
        self.assertEqual(copy["copyPaste"]["pasteType"], "PASTE_FORMULA")
        self.assertEqual(copy["copyPaste"]["source"]["startRowIndex"], 2)
        self.assertEqual(copy["copyPaste"]["destination"]["startColumnIndex"], 8)
        self.assertEqual(sort["sortRange"]["range"], {
            "sheetId": 42, "startRowIndex": 1, "endRowIndex": 6, "startColumnIndex": 0, "endColumnIndex": 9,
        })
        self.table["range"]["endRowIndex"] += 2
        replay = plan_intake(self.table, sorted(self.artists + names), names)
        self.assertEqual(replay["requests"], [])
        self.assertEqual(replay["skipped"], names)

    def test_repeated_spellings_and_alias_candidates_do_not_duplicate_an_artist(self):
        plan = plan_intake(self.table, self.artists, ["Áster", "Rain", "R.A.I.N.", "Sun", "Sun"])
        self.assertEqual(plan["review"], ["Áster", "Rain", "R.A.I.N."])
        self.assertEqual(plan["additions"], ["Sun"])
        self.assertEqual(plan["skipped"], ["Sun"])

    def test_incomplete_duplicate_or_invalid_rating_options_block_planning(self):
        condition = self.table["columnProperties"][7]["dataValidationRule"]["condition"]
        choices = condition["values"]
        for replacement in ["1.00", "4.9", "six", "NaN", "6"]:
            with self.subTest(replacement=replacement):
                condition["values"] = choices[:-1] + [{"userEnteredValue": replacement}]
                with self.assertRaisesRegex(ValueError, "quarter steps"):
                    plan_intake(self.table, self.artists, ["Sky"])
        condition["values"] = choices[:1]
        with self.assertRaisesRegex(ValueError, "quarter steps"):
            plan_intake(self.table, self.artists, ["Sky"])

    def test_partial_snapshot_or_unexpected_native_structure_stops_the_batch(self):
        with self.assertRaises(ValueError):
            plan_intake(self.table, self.artists[:-1], ["Sky"])
        self.table["columnProperties"][2]["columnType"] = "NUMBER"
        with self.assertRaises(ValueError):
            plan_intake(self.table, self.artists, ["Sky"])
