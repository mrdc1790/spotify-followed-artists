# Contributor guidance

## Project tracking
For mrdc1790, check the private [Project](https://github.com/users/mrdc1790/projects/1) and issues for substantial work,
bugs, cross-repo or multi-session tasks and material blockers. Skip routine work unless asked.
Reuse items. Add only needed issues, PRs or drafts (`repository-name — outcome`,
exact names joined by ` / `, or `cross-repository` for broad work).
Update status, area and agreed priority at start, changes and finish. Record blockers.
Link repo plans. Mark Done after verification and link evidence. Respect repo boundaries.
Keep secrets, chats and personal data private. Use existing access only.
If blocked, continue authorized work. Report tracking or pending updates.

## Layout and checks

- `spotify_common.py` wraps the Spotify client, `playlist_tools.py` supports playlist workflows, and `artist_snapshots.py` compares saved exports offline.
- Install dependencies with `python -m pip install -r requirements.txt` and run `python -m unittest discover -s tests -v` from the root.
- CI also runs `docker build -t spotify-followed-artists .` and `docker run --rm --network none spotify-followed-artists --help`.
- Review playlist and saved-track changes using the documented dry-run or review paths before any authorized Spotify writes.
