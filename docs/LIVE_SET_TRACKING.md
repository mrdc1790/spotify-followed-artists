# Live-set tracking in Google Sheets

Use one performance per line in the Google Doc, under its existing year, month and day headings. For example:

```text
2027
January:
9: Example festival
Artist A b2b Artist B - 8.5
Artist C - ?
```

Place new shows above **Overall festivals**. Keep the billed artists together on a joint-set line. A `?` leaves the rating blank and the set still counts. For separately seen performances on the same day, include a billing distinction such as `(DJ set)`. Incomplete dates, uncertain billing and conflicts go to review.

Plain text is enough. After importing or matching a new entry, the job bolds the day heading and aligns the set lines in the Doc. New Sheet rows inherit the existing layout. Use the notebook's exact score to settle verified historical discrepancies. Keep qualifiers such as `ish` or `+` in the notebook and import their numeric part into Sheets. Use an alias for a distinct performance that should count toward the same artist and keep the original billing in the set log.

The Monday 9 a.m. Eastern job reads the notebook, appends eligible rows to the matching yearly tabs of **Sets I've Seen**, and refreshes the separate ratings workbook. `AllShows` combines the yearly tabs. `Set history` expands joint bills and links each credit to the original performance. `Career metadata` calculates yearly counts and career totals. The job copies artist keys and totals from `Artist counts!A:C` to `Live set counts!A:B`. `Have Seen Live # (counts b2b)` looks up those totals. Each confirmed B2B earns one credit per billed artist.

The notebook's legacy import has a fixed reconciliation date held in the private schedule. Replaying the same entries skips existing date and billing matches. For older corrections, update the matching year row after reviewing the Doc against the log. Treat a festival takeover as context for its separate sets unless the notebook identifies an additional performance you saw. Unknown DJ entries stay in the notebook until the billing can be established.

## Check an import

Export or copy the Doc as UTF-8 text, then preview locally. The command outputs a plan and does not write to Sheets.

```powershell
python set_note_intake.py path/to/notebook.txt --after 2026-11-28
python set_note_intake.py path/to/notebook.txt --after 2026-11-28 --existing path/to/year-rows.json
python -m unittest discover -s tests -v
```

The optional JSON has `rows` with ISO `date`, billed `artist`, and a numeric or null `rating`, plus an optional `aliases` object mapping logged names to canonical names. Each row may also carry its spreadsheet row number. Inspect additions, blank-score fills and conflicts. Replay the preview against the updated rows and expect zero new writes.

## Spotify refresh in the same job

The job runs the followed-artist export with `--non-interactive` and converts the resulting text into its condensed text and XLSX outputs. It refreshes the existing inventory in place after validating the full capture. Spotify's artist ID is the stable identifier in the artist URL. A follow absent from the preceding capture can reappear in the next one. Compare known exports for previous sightings and always check existing rating rows before inserting, including name variants and aliases. Snapshot timing does not establish when someone followed an artist.

Resolve both blank and ambiguous genre fields with reliable evidence tied to the artist ID. Record unresolved candidates in the ignored local review report. Keep existing ratings attached to their artists, protect formula and validation ranges when adding a row, and leave unscored inputs blank. The live hip-hop and EDM Sheets retain their own rubrics. If cached Spotify authorization expires or is revoked, the non-interactive run stops that stage and can resume after the owner signs in once through the normal command.

If Spotify needs a sign-in, the job sends a Codex update titled **Action needed: reconnect Spotify** and still runs the set-log work. From the checkout, run `.\venv\Scripts\python.exe spotify_followed_artists_list.py` and finish Spotify consent if prompted.

## Add another year

1. Create a blank tab named `YYYYsets` using the latest yearly tab as the layout. Keep the headers in this order: **Date**, **Event**, **Artist(s)**, **Rating**, **Notes**, **Attendees**. Keep dates in column A and artist billing in column C. The old year's entries stay in their original tab.
2. Open the new tab and copy its numeric `gid` from the Sheets address bar. In `AllShows!A2`, copy the latest year's `HSTACK` inside `VSTACK`. Change every tab reference in the copy to the new tab and change the link's `gid` to the new tab ID. This block puts the columns in the order AllShows expects and builds the links for Set history.
3. Add the `YYYYsets` header to the yearly columns of `Career metadata`. In the `LET` formula in `A2`, copy the latest `setsInYYYY` definition and use the new year as an exact `COUNTIFS` criterion. Include that definition in the final `HSTACK` in the same position as its header. Keep **Artist** and **Total Sets Seen** in A:B. Move the **Set History** hyperlink formula to the column immediately after the expanded calculation, and extend the year-header reference in the annual summary in column M if needed.
4. Check that existing totals agree across `Career metadata`, `Artist counts`, `Sets Ranked`, and the ratings workbook. With the first dated entry, verify the new year's count, career total, and link to the source row. The ratings workbook should pick up the new total on the next Monday sync. Keep the export and destination headers in place so the sync can recognize them.

## Career totals and set history

**Career metadata** shows distinct logged sets and artist counts by year, plus
all-time totals. A B2B counts as one logged set and once for each artist in
that set. Multiple sets by the same artist in one year remain separate rows
in the artist set history. Type an artist or known alias in `Q2` on **Career
metadata** to see each dated set and open its original log row. The all-time
artist count includes artists represented only by Earlier Manual. The
all-time set count uses dated log rows.

Changes to an existing year tab recalculate within **Sets I've Seen**.
The separate ratings workbook receives its copy through the weekly sync.
Keep `Artist counts!A:C` and `Live set counts!A:B` available for that
transfer. **Ranked EDM** is a sorted display of artists with positive
weighted scores. Enter new category ratings as numbers from 1 to 5
in the input tab. The weighted score is calculated out of 10.
