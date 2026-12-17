# GEO Visibility Audit

**Wie sichtbar ist eine Marke in den Antworten von ChatGPT, Claude, Gemini und Perplexity?**

Immer mehr Menschen fragen KI-Assistenten statt Google: *„Welches ist das beste Olivenöl?"*
Wer dort nicht genannt wird, wird nicht gefunden. Dieses Tool misst das – automatisch und wiederholbar.

## Web-App (ohne Installation)

**Live:** https://neda-salahian.github.io/geo-visibility-audit/

Marke und Fragen eintragen, Antworten aus ChatGPT, Claude, Gemini und Perplexity einfügen (oder automatisch per kostenlosem Gemini-Key abfragen) – der Report entsteht sofort im Browser. Alle Daten bleiben lokal.

## So funktioniert die Pipeline (agentisch)

```
 config.json (Marke, Fragen)
        │
 1. ASK      ──► gleiche Kaufberatungs-Fragen an mehrere KI-Assistenten
 2. DETECT   ──► regelbasiert: wird die Marke genannt? an welcher Stelle?
 3. ANALYSE  ──► Analyse-Agent (LLM) extrahiert als JSON: Wettbewerber, Rang, Tonalität, Quellen
 4. ADVISE   ──► zweiter Agent macht aus den Kennzahlen priorisierte Empfehlungen
 5. REPORT   ──► eine HTML-Datei in reports/  (+ Rohdaten als JSON)
```

Mensch im Loop: Die Zahlen aus Schritt 2 sind deterministisch und prüfbar; die Agenten-Auswertung
(Schritt 3–4) wird im Report neben den Rohantworten gezeigt, damit man sie kontrollieren kann.

## Kennzahlen

- **Mention Rate** – Anteil der Antworten, in denen die Marke vorkommt
- **Ø Rang** – an welcher Stelle die Marke genannt wird
- **Wettbewerber** – welche Marken die KI stattdessen empfiehlt
- **Quellen & Kriterien** – worauf sich die KI stützt (Tests, Auszeichnungen, Shops) → Hebel für GEO

## Start

```bash
# mindestens ein Key genügt; nur Python 3, keine Pakete nötig
export ANTHROPIC_API_KEY=...
export OPENAI_API_KEY=...        # optional
export GEMINI_API_KEY=...        # optional
export PERPLEXITY_API_KEY=...    # optional (liefert auch Quellen-Links)

python3 run_audit.py --runs 2

# Ohne API-Key: Antworten aus den kostenlosen Chat-Apps einfügen
python3 run_audit.py --template answers
python3 run_audit.py --manual answers
open reports/*.html
```

Marke und Fragen in `config.json` anpassen – das Tool funktioniert für jede Marke.

## Tests

```bash
python3 -m unittest discover tests
```

## Beispiel-Case

`config.json` enthält als Beispiel die Marke **Jordan Olivenöl** mit 10 typischen Kaufberatungs-Fragen
auf Deutsch. Ergebnisse sind eine Momentaufnahme – KI-Antworten schwanken, daher `--runs` > 1.

---
*Gebaut von Neda Salahian – Web, Daten & KI-gestütztes Marketing.*
