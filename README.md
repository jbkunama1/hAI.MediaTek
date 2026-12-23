# hAI.MediaTek

Persoenliche Mediathek zum Sammeln: Filme und Serien, die du noch schauen willst. Gleiche Basis wie hAI.SharkGames (Glass-Look, 5 Themes, Mobile-first, strikte CSP, Admin unter /admin, SQLite im Volume, GHCR-Image, Portainer-Stack), aber ohne Spiele.

## Features

- Sammlung mit Status: Will ich sehen / Schaue ich / Gesehen
- Poster, Beschreibung, Genre, Bewertung per TMDB
- Suche in der Sammlung (Volltext, Status- und Typ-Filter)
- TMDB-Suche: Wo gibt es den Titel? (Stream / Leihen / Kaufen / Gratis, Region per TMDB_REGION)
- EPG-Suche: Wann laeuft ein Titel im TV? (XMLTV, Quelle per EPG_URL, Aktualisierung alle EPG_REFRESH_H Stunden, bei Fehler neuer Versuch nach 10 Minuten)
- Admin: Titel hinzufuegen (TMDB oder manuell), Status und Notiz aendern, loeschen, Export und Import (JSON, DB)
- 5 Themes (Ocean, Neon, Aurora, Sunset, Light), im Browser gespeichert

## Konfiguration (ENV)

| Variable | Bedeutung | Standard |
|---|---|---|
| PORTAL_PORT | Host-Port | 8181 |
| IMAGE_TAG | Image-Tag | latest |
| ADMIN_PASSWORD | Admin-Passwort, mind. 4 Zeichen, sonst Admin aus | leer |
| TMDB_API_KEY | TMDB v3 API-Key oder v4 Read Access Token | leer |
| TMDB_LANGUAGE | Sprache der Infos | de-DE |
| TMDB_REGION | Region fuer Verfuegbarkeit | DE |
| EPG_URL | XMLTV-Datei (xml oder xml.gz) | leer |
| EPG_REFRESH_H | EPG-Aktualisierung in Stunden | 6 |
| TRUST_PROXY | 1 hinter Reverse Proxy | 0 |
| COOKIE_SECURE | auto, 1 oder 0 | auto |

Der TMDB-Key bleibt serverseitig und landet nie im Frontend oder Repo.

## Deployment (Portainer)

```bash
docker network create highfishNetwork   # falls noch nicht vorhanden
```

1. Portainer: Stacks, Add stack, Build method Repository.
2. Repository URL: https://github.com/jbkunama1/hAI.MediaTek, Compose path: docker-compose.yml (Repo ist privat: Authentication mit GitHub-Token aktivieren).
3. Environment Variables setzen (ADMIN_PASSWORD, TMDB_API_KEY, EPG_URL).
4. Deploy. Erreichbar unter http://HOST:8181, Admin unter /admin.

Ist das GHCR-Paket privat: einmalig `echo TOKEN | docker login ghcr.io -u jbkunama1 --password-stdin` (Scope read:packages).

Update: `docker compose pull && docker compose up -d`

## Projektstruktur

```text
.github/workflows/docker-ghcr.yml   Validierung, Multi-Arch-Build, Trivy, Push nach GHCR
docs/                               Konventionen und Security
media/media.json                    Start-Daten (Dummy), wird beim Build ins Portal kopiert
portal/                             server.py, Frontend, Admin, Dockerfile
docker-compose.yml                  Stack, Port 8181, highfishNetwork
```

## Hinweise

Dieses Produkt nutzt die TMDB API, wird aber nicht von TMDB unterstuetzt oder zertifiziert. Verfuegbarkeitsdaten stammen von JustWatch ueber TMDB. Es gibt keinen Player und keine Streams, nur Sammlung, Infos, Suche und Programmhinweise.
