# Spotify Followed Artists

Turn a Spotify following list into reusable artist exports, genre groups, and playlist previews. These Python tools cover paginated collection, local text-to-Excel conversion, playlist creation with a dry-run option, and preview-first review of duplicate saved recordings.

[Shared Spotify client and export helpers](spotify_common.py) · [Playlist tools](playlist_tools.py) · [Offline tests](tests/test_tools.py)

The personal [live-set tracking guide](docs/LIVE_SET_TRACKING.md) covers the separate Google Sheets workflow and adding a new year.

## Setup

Use Python 3.10 or newer. From the project folder, create an environment and install the tested dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS/Linux, activate with `source .venv/bin/activate`. If PowerShell blocks activation, run `.\.venv\Scripts\python.exe` in place of `python`.

Create an app in the [Spotify developer dashboard](https://developer.spotify.com/dashboard) and register this exact redirect URI:

```text
http://127.0.0.1:8888/callback
```

Set credentials in your terminal session before running tools that access Spotify:

```powershell
$env:SPOTIPY_CLIENT_ID = "your-client-id"
$env:SPOTIPY_CLIENT_SECRET = "your-client-secret"
```

On macOS/Linux, use `export SPOTIPY_CLIENT_ID="..."` and `export SPOTIPY_CLIENT_SECRET="..."`. Optional `SPOTIPY_REDIRECT_URI` overrides the default callback. Spotify commands also load a local `.env` file; values already set in your terminal take precedence.

Authentication opens your browser and stores a local `.spotify_cache`. Credentials and token caches must stay out of Git. Importing the Python modules does not authenticate or change your account.

New Spotify apps run in development mode. The app owner must have Spotify Premium, and only up to five allowlisted Spotify users can make API requests. Add each user in the app's **Users Management** settings; users who are not allowlisted may complete login but their API calls return `403` errors. See Spotify's [quota-mode documentation](https://developer.spotify.com/documentation/web-api/concepts/quota-modes).

## Export and convert followed artists

```powershell
python spotify_followed_artists_list.py
python spotify_followed_artists_condensed_and_spreadsheet.py spotify_followed_artists_YYYYMMDD_HHMMSS.txt
```

Use the actual filename printed by the first command. The converter writes a names-only text file and an Excel workbook beside the input. The workbook includes links, filters, a frozen header, and popularity coloring when data is present.

The exporter preserves API order. `--reverse` reverses that order, but neither order represents verified follow dates. Unavailable follower counts and popularity appear as `N/A` in text and blank cells in Excel. Use `--output filename.txt` to select an export filename.

### Save and compare snapshots

Run the export on two different days or whenever you want to record your following list:

```powershell
python spotify_followed_artists_list.py --snapshot
```

Each run writes `artists.json` and `artists.csv` to a new, Git-ignored folder under `output/` and prints its path. Both include Spotify artist IDs, names, URLs, genres and available statistics, plus a UTC capture timestamp. Use the JSON file for comparisons or to get the exact artist names. The CSV includes a UTF-8 BOM for Excel and prefixes formula-like names with an apostrophe. Its genre column is a JSON array when Spotify supplies genres and blank when it does not.

Compare any two or more JSON snapshots from the same Spotify account. Replace the example paths with the paths printed by your exports:

```powershell
python artist_snapshots.py output/followed-artists-20261125T120000000000Z/artists.json output/followed-artists-20261202T120000000000Z/artists.json
```

The comparison runs offline, sorts snapshots by capture time, and matches artists by Spotify ID. It reports follows, unfollows, and genre changes for each consecutive pair. Genre comparisons require data in both snapshots. The second timestamp in each pair is when a change was first observed in that series. An exact follow or unfollow time is unavailable. Older text and Excel exports can still be used with the existing tools.

Snapshot collection follows the Spotify cursor even when a page contains no artists. If Spotify signals a continuation without a cursor, the export fails before writing a snapshot, so the incomplete result cannot look like a set of unfollows.
The timestamped directory appears after both the CSV and JSON are written.


### Scheduled snapshot exports in Docker

Authorize the exporter once under the Spotify app and account you intend to use.
Save its token cache inside a dedicated private state directory. The container
uses and refreshes that cache and exits if it needs a new interactive grant.

```powershell
$spotifyState = (Get-Item 'C:/private/spotify-state').FullName
$env:SPOTIPY_CACHE_PATH = Join-Path $spotifyState '.spotify_cache'
python spotify_followed_artists_list.py --snapshot
docker build -t spotify-followed-artists .
docker run --rm --env-file 'C:/private/spotify.env' --mount "type=bind,source=$spotifyState,target=/state" spotify-followed-artists
```

Use a private env file with the same `SPOTIPY_CLIENT_ID`,
`SPOTIPY_CLIENT_SECRET` and, if applicable, `SPOTIPY_REDIRECT_URI`. The
container reads followed artists and writes timestamped exports in
`/state/output`. It does not change the account. Schedule the same command
with a host scheduler and avoid overlapping runs against the same token
cache. Keep the env file, token cache and personal exports out of Git.


## Explore genres and artist names

```powershell
python electronic_artists_edm.py --output-dir output
python unique_artists.py output/different_genres.json --genre dubstep --output edm-artists.txt
python hipHopArtists.py Lil --output followed_artists.txt
```

- `electronic_artists_edm.py` groups **all** followed artists by genre. It writes `different_genres.json`, `genres.txt`, and `genres-refined.txt`. Artists may belong to multiple genres; deduplication happens within each genre.
- `unique_artists.py` reads that JSON mapping and writes deduplicated names as both text and JSON. `--genre` matches a genre substring without case sensitivity. Omit it to include every genre. The default output filename `edm-artists.txt` does not itself apply an EDM filter. Choose an output name whose generated `.json` path differs from the input mapping.
- `hipHopArtists.py` matches a name prefix, not a hip-hop genre. Its historical filename is retained.

The three genre files in the repository are a saved snapshot. The JSON and refined report were rebuilt from the supplied `genres.txt`; they are not live Spotify data. Running the genre exporter without `--output-dir` replaces the snapshots in the current directory.

## Build playlists

```powershell
python playlist-40-artists.py --dry-run
python playlist-40-artists.py --name "My Artist Mix"
python playlist-allEDM-artists.py edm-artists.txt --name "Dubstep Mix"
```

The first tool uses the built-in 40-artist list. The second reads one artist name per line; `--include-defaults` also adds the built-in list.

Both resolve up to five tracks per artist, skip artists without an exact name match, and remove duplicate track URIs. The default source is Spotify search results, **not a popularity ranking**. Artist names can be ambiguous; inspect `--dry-run` output before creating a playlist. Use `--market GB` to change the default US market.

Playlists are private unless `--public` is supplied. Each run without `--dry-run` creates a new playlist. All tracks are resolved before creation; a failure while adding batches can leave a partially filled playlist whose ID is printed.

`--source top` uses the legacy artist-top-tracks endpoint only if your app still has access. It fails before creating a playlist when Spotify denies that endpoint.

## Review duplicate saved recordings

```powershell
python unsaveDuplicates.py
python unsaveDuplicates.py --apply
```

The default command previews candidates. `--apply` prints the candidates and requires typing `yes` before removing extra versions from your saved library. Matching requires the same ISRC recording identifier and artist IDs; tracks missing those fields are skipped. The first version encountered is retained. This conservative rule can miss duplicates and should still be reviewed.

## Spotify API compatibility

These tools use Spotipy 2.26.0 and current playlist/library routes. Spotify's [February 2026 API changes](https://developer.spotify.com/documentation/web-api/references/changes/february-2026) remove artist top tracks and some statistics for affected apps. Account access and app quota mode can still limit which commands work. Playlist insertion uses a small compatibility call because this Spotipy version sends a bare array where the endpoint expects an object.

API errors are allowed to stop execution rather than silently publishing incomplete results. Live Spotify actions are not part of the automated tests.

## Development

```powershell
python -m unittest discover -s tests -v
```

The tests cover pagination, genre parsing, missing statistics, Excel output, snapshot comparisons, playlist batching, safe imports, and duplicate detection without contacting Spotify. GitHub Actions runs the same suite on pushes and pull requests on Ubuntu and Windows with Python 3.10 and 3.13.

The shared `spotify_common.py` and `playlist_tools.py` modules hold reusable logic. Existing PyCharm project configuration is included; local workspace settings, environments, caches, and new generated exports are ignored.

## Repository map and common fixes

| Entry point | Purpose |
| --- | --- |
| `spotify_followed_artists_list.py` | Export followed artists from Spotify |
| `spotify_followed_artists_condensed_and_spreadsheet.py` | Convert an existing export locally |
| `electronic_artists_edm.py`, `unique_artists.py` | Export genre groups and select names |
| `playlist-40-artists.py`, `playlist-allEDM-artists.py` | Preview or create artist playlists |
| `unsaveDuplicates.py` | Preview duplicate recordings before optional removal |

Run commands from the repository root so relative input/output paths resolve predictably. Each entry point supports `--help`. Keep generated exports outside tracked snapshots by choosing explicit output paths.

- **Missing credentials:** set both `SPOTIPY_CLIENT_ID` and `SPOTIPY_CLIENT_SECRET` in the same terminal. Alternatively, put both variables in a local `.env` file.
- **Redirect mismatch:** the app dashboard and `SPOTIPY_REDIRECT_URI` must match exactly, including port and path.
- **Forbidden endpoint:** check your app/account access and the API compatibility section above; changing a filename or output folder will not fix an API permission error.
- **Local conversion only:** the text-to-Excel converter and JSON name selector do not need a Spotify login.

Dependency versions are pinned in `requirements.txt`; install those before running the tests. Existing exports and genre snapshots are historical data, not a statement of your current library.
