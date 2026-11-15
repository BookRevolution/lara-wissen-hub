# Lara-Guides: PDF → Landingpage → Vercel

Jeder Ordner in `pipeline/guides/<kürzel>/` ist ein Guide:

| Datei | Inhalt |
|---|---|
| `guide.json` | Titel, Keyword, Navigation, Hub-Karte, Bild-Links (`hero_url`, `sec_url`) |
| `content.html` | Die Abschnitte der Seite, gebaut aus den Bausteinen in `_template/template.html` |
| `hero-src.*`, `sec-src.*` | Fotos (werden beim ersten Lauf aus den Bild-Links geladen und hier abgelegt) |

Ein Push in `pipeline/guides/` startet `.github/workflows/guide.yml`:
1. `build.py` baut `dist/` (Seite, hero.webp, sec.webp, og.jpg) und trägt den Guide in den Hub ein (Karte, Thumbnail, Zähler).
2. Der Guide geht als Vercel-Projekt `lara-<kürzel>` live, die Adresse `lara-<kürzel>.vercel.app` wird per Alias gesetzt.
3. Hub-Änderungen werden ins Repo zurückgeschrieben und der Hub wird neu veröffentlicht.

Einmalig nötig: Repo-Secret `VERCEL_TOKEN`. Optional: Variablen `VERCEL_SCOPE` (Standard `roland2`) und `HUB_PROJECT` (Standard `hub`) und `HUB_ALIAS` (Standard `lara-wissen.vercel.app`).
Erneut veröffentlichen ohne Änderung: Actions → „Guide bauen und veröffentlichen“ → Run workflow → Kürzel eintragen.
