
FROM python:3.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SPOTIPY_CACHE_PATH=/state/.spotify_cache

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY artist_snapshots.py spotify_common.py spotify_followed_artists_list.py ./

WORKDIR /state
ENTRYPOINT ["python", "/app/spotify_followed_artists_list.py", "--non-interactive"]
CMD ["--snapshot"]
