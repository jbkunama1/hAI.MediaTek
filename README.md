<div align="center">

# 🎬 hAI.MediaTek

### Filme & Serien sammeln. Finden, wo sie laufen. Nie wieder vergessen.

*Persönliche Mediathek zum Selbsthosten – mit TMDB-Postern, „Wo läuft es?“ (Stream, Kino) und TV-Check per EPG.*

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-Volume-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img alt="Docker" src="https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
  <img alt="Frontend" src="https://img.shields.io/badge/Frontend-Vanilla%20JS-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" />
</p>

<p>
  <a href="https://github.com/jbkunama1/hAI.MediaTek/actions/workflows/docker-ghcr.yml"><img alt="GHCR Build" src="https://github.com/jbkunama1/hAI.MediaTek/actions/workflows/docker-ghcr.yml/badge.svg" /></a>
  <img alt="TMDB" src="https://img.shields.io/badge/Daten-TMDB-01B4E4?style=flat-square&logo=themoviedatabase&logoColor=white" />
  <img alt="JustWatch" src="https://img.shields.io/badge/Anbieter-JustWatch%20via%20TMDB-FBC500?style=flat-square" />
  <img alt="EPG" src="https://img.shields.io/badge/EPG-XMLTV-E91E63?style=flat-square&logo=probot&logoColor=white" />
  <img alt="Themes" src="https://img.shields.io/badge/Themes-5-19C2C9?style=flat-square" />
  <img alt="Mobile first" src="https://img.shields.io/badge/Mobile--first-ja-39C37E?style=flat-square" />
  <img alt="Port" src="https://img.shields.io/badge/Port-8181-8B5CF6?style=flat-square" />
</p>

<p>
  <a href="#-features"><b>✨ Features</b></a>
  &nbsp;·&nbsp;
  <a href="#-so-benutzt-du-es">🧭 Benutzung</a>
  &nbsp;·&nbsp;
  <a href="#-portainer--docker-self-hosting">🐳 Portainer / Docker</a>
  &nbsp;·&nbsp;
  <a href="#-konfiguration">⚙️ Konfiguration</a>
  &nbsp;·&nbsp;
  <a href="#-epg-format">📺 EPG</a>
</p>

</div>

---

## 🍿 Was ist das?

hAI.MediaTek ist deine persönliche Merkliste für Filme und Serien. Du trägst Titel ein (von Hand oder per TMDB-Suche), das Portal holt Poster, Beschreibung, Bewertung und Genres und zeigt dir per Knopfdruck, **wo ein Titel gerade läuft**: bei einem Streaming-Anbieter, im Kino oder im Fernsehen.

> 🚫 Es gibt **keinen Player und keine Streams**. Das Portal verweist nur darauf, wo du etwas findest.

---

## ✨ Features

| Bereich | Inhalt |
|---|---|
| 🎞️ **Sammlung** | Filme & Serien mit Poster, Jahr, Genre, Bewertung und Status (🕒 Will ich sehen · ▶️ Schaue ich · ✅ Gesehen) |
| 🔎 **Wo läuft es?** | Button auf jeder Karte: TMDB-Treffer, Anbieter in Deutschland (Stream, Gratis, Leihen, Kaufen) und **Kinostart / „Aktuell im Kino“** |
| 📺 **Läuft im TV?** | Button auf jeder Karte: durchsucht das EPG nach dem Titel (auch Original- und deutscher Titel) und zeigt Datum, Uhrzeit und Sender |
| 🔗 **Übernehmen** | Ergebnis mit einem Klick in Notiz, Poster und Infos des Eintrags speichern |
| 🪄 **Alle abgleichen** | Admin-Knopf: gleicht die ganze Sammlung mit TMDB ab |
| ➕ **Film/Serie finden** | TMDB-Suche mit „+ Merken“ |
| 🛠️ **Admin** | Direkt eintragen, bearbeiten, löschen, Einstellungen, Export (JSON & SQLite), Import |
| 🪟 **Glass-Look** | Halbtransparente Karten mit Blur, animierter Hintergrund (respektiert `prefers-reduced-motion`) |
| 🎨 **5 Themes** | Ocean, Neon, Aurora, Sunset, Light – Auswahl wird im Browser gespeichert |
| 📱 **Mobile-first** | Responsives Raster, große Touch-Ziele, Safe-Areas |
| 🔒 **Security** | Strikte CSP, CSRF-Schutz, Login-Sperre, Non-Root, Read-only-Dateisystem |

---

## 🧭 So benutzt du es

1. 🌐 Öffne `http://<host>:8181` – die Sammlung ist öffentlich lesbar.
2. 🔐 Melde dich unter **`/admin`** an (Link „⚙ Admin“ im Header und im Footer).
3. ➕ Zurück auf der Startseite erscheinen **„+ Neu eintragen“**, **✎ Bearbeiten**, **🗑 Löschen** und **„Alle mit TMDB abgleichen“**.
4. 🔎 Auf einer Karte **„Wo läuft es?“** drücken, dann **„Übernehmen“**, um Notiz, Poster und Infos zu speichern.
5. 📺 **„Läuft im TV?“** zeigt die nächsten Sendetermine aus dem EPG (nächste 7 Tage).

> 💡 Die TMDB-Suche nimmt den ersten Treffer. Bei Titeln mit mehreren Verfilmungen lohnt sich ein kurzer Blick auf den angezeigten Treffer, bevor du übernimmst.

---

## 🐳 Portainer & Docker (Self-Hosting)

Das Multi-Arch-Image (`linux/amd64` + `linux/arm64`) wird bei jedem Push auf `main` per GitHub Actions nach **`ghcr.io/jbkunama1/hai-mediatek`** gebaut.

### Voraussetzungen

```bash
docker network create highfishNetwork   # falls noch nicht vorhanden
```

Ist das Repo (und damit das GHCR-Paket) privat, vorher einmalig anmelden – Token mit Scope `read:packages`:

```bash
echo <TOKEN> | docker login ghcr.io -u jbkunama1 --password-stdin
```

### Option A: Portainer-Stack direkt aus GitHub

1. In Portainer: **Stacks → Add stack**.
2. **Build method:** `Repository`
   - **Repository URL:** `https://github.com/jbkunama1/hAI.MediaTek`
   - **Compose path:** `docker-compose.yml`
   - Bei privatem Repo: Authentication aktivieren (GitHub-Token mit Leserecht).
3. **Environment Variables** setzen (siehe [Konfiguration](#-konfiguration)).
4. **Deploy the stack**.

### Option B: Docker Compose

```bash
docker compose pull
docker compose up -d
```

Danach erreichbar unter `http://<host>:8181`.

### Update nach neuem Build

```bash
docker compose pull && docker compose up -d
```

In Portainer: Stack öffnen → **Pull and redeploy** (Option „Re-pull image“ aktiv).

### 🛡️ Sicherheitseigenschaften des Containers

- Non-Root-Runtime (UID `10001`), Port `8080` intern
- `read_only: true`, `tmpfs` für `/tmp`, Daten nur im Volume `/data`
- `cap_drop: ALL`, `no-new-privileges:true`, Ressourcenlimits (`512 MB` RAM, `1.0` CPU)
- Strikte Content-Security-Policy und Security-Header
- Login mit Sperre nach Fehlversuchen, Session-Cookie `HttpOnly` + `SameSite=Strict`, CSRF-Token
- Healthcheck über `/healthz` (Timeout 10 s, Startphase 120 s – wichtig für kleine Rechner wie den Raspberry Pi)

> 💡 **Reverse-Proxy / Cloudflare:** Setze `TRUST_PROXY=1`, wenn das Portal hinter Nginx, Traefik, Cloudflare Tunnel oder Plesk läuft, und stelle bei Cloudflare SSL/TLS auf **Full (strict)**.

---

## ⚙️ Konfiguration

| Variable | Standard | Bedeutung |
|---|---|---|
| `ADMIN_PASSWORD` | – | Admin-Passwort (mindestens 4 Zeichen). Ohne Passwort ist der Admin deaktiviert |
| `TMDB_API_KEY` | – | TMDB-Zugang (API-Key oder „API Read Access Token“) für Suche, Poster, Anbieter, Kinostart |
| `TMDB_LANGUAGE` | `de-DE` | Sprache der TMDB-Texte |
| `TMDB_REGION` | `DE` | Land für Anbieter und Kinostart |
| `EPG_URL` | – | Link auf eine XMLTV-Datei (optional) |
| `EPG_REFRESH_H` | `6` | Neuladen des EPG in Stunden |
| `TRUST_PROXY` | `0` | `1` hinter Reverse-Proxy |
| `COOKIE_SECURE` | `auto` | Secure-Cookie bei HTTPS |
| `PORTAL_PORT` | `8181` | Host-Port |
| `IMAGE_TAG` | `latest` | Image-Version |

> 🔑 Trage Schlüssel und Passwörter nur als Stack-Variablen in Portainer ein, nie ins Repo.

---

## 📺 EPG-Format

Das Portal liest **XMLTV** (`xmltv.xml`, optional als `.gz`).

```xml
<tv>
  <channel id="ZDF.de"><display-name>ZDF</display-name></channel>
  <programme start="20261224201500 +0100" stop="20261224214500 +0100" channel="ZDF.de">
    <title>Titel der Sendung</title>
    <desc>Kurzbeschreibung</desc>
  </programme>
</tv>
```

- 📏 Maximal 60 MB (`EPG_MAX_MB`)
- 🗓️ Es werden nur Sendungen der nächsten 7 Tage behalten
- 🔁 Bei Fehlern neuer Versuch nach 10 Minuten

---

## 🧱 Projektstruktur

```text
.
├── .github/workflows/docker-ghcr.yml   # Build, Multi-Arch-Image, Push nach GHCR
├── docs/                               # Konventionen, Security, GitHub-Pages-Landingpage
├── media/                              # Start-Daten der Sammlung
├── portal/                             # Python-Server, Frontend (HTML/CSS/JS), Dockerfile
└── docker-compose.yml                  # Stack: Image aus GHCR, Port 8181, highfishNetwork
```

---

## 🙏 Daten & Hinweise

Daten und Poster stammen von [TMDB](https://www.themoviedb.org/). Die Verfügbarkeit liefert JustWatch über TMDB. Dieses Produkt nutzt die TMDB-API, ist aber nicht von TMDB zertifiziert.

---

## 📄 Lizenz

Für dieses Repo ist noch keine Lizenz festgelegt.
