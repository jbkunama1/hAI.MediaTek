# Konventionen

## Registry media/media.json

```json
{ "items": [ { "id": "movie-603", "type": "movie", "tmdbId": 603, "title": "...", "year": "1999", "overview": "...", "poster": "/abc.jpg", "genres": ["Action"], "rating": 8.2, "status": "want", "note": "" } ] }
```

- id: a-z, 0-9, _ und - (max. 48 Zeichen). TMDB-Titel: movie-ID oder tv-ID, manuelle: manual-xxxx
- type: movie oder tv
- status: want, watching, seen
- poster: TMDB-Pfad (beginnt mit /) oder https-Link, leer erlaubt
- Die Datei ist nur Start-Datenbestand. Laufende Daten liegen in SQLite im Volume /data.

## API

- GET /api/public: Einstellungen, Themes, Titel, Config
- GET /api/tmdb/search?q=&type=: TMDB-Suche (rate-limitiert)
- GET /api/tmdb/providers?type=&id=: Anbieter fuer TMDB_REGION
- GET /api/epg/search?q=: EPG-Treffer
- /api/admin/*: Login, Items, Settings, Export, Import (Session-Cookie + CSRF-Token)
- GET /healthz
