# Security-Checkliste

- Strikte CSP: script-src und style-src nur self, keine Inline-Skripte
- Alle Texte per textContent, Links nur https
- TMDB-Key nur serverseitig (ENV), nie in Logs oder Antworten
- Admin nur mit ADMIN_PASSWORD ab 4 Zeichen (bewusste Entscheidung, bei oeffentlichem Zugriff besser laenger waehlen), Login-Sperre nach 5 Fehlversuchen, HttpOnly und SameSite=Strict Cookie, CSRF-Token, Origin-Pruefung
- Public-Endpunkte (TMDB, EPG) mit Rate-Limit pro IP
- Container: Non-Root, read_only, cap_drop ALL, no-new-privileges, Ressourcenlimits
- CI: Trivy-Scan (CRITICAL, HIGH) vor dem Push
- EPG_URL ist nur per ENV setzbar (kein SSRF ueber die Oberflaeche)
