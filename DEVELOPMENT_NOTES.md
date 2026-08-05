# Entwickler-Notizen & Regeln für Pumpen Aproxi

## ⚠️ Wichtige Regeln zur Vermeidung von Fehlern

### 1. HTML-Escaping in Inline-Skripten (`</script>`)
- **Problem:** Wenn in `index.html` innerhalb von JavaScript (z.B. in `doc.write(...)` für Popout-Fenster) ein unescapetes `</script>`-Tag vorkommt, bricht der HTML5-Parser den Haupt-`<script>`-Block vorzeitig ab.
- **Folge:** Der restliche Code unterhalb wird als roher Text auf der Webseite gerendert und Funktionen wie `loadValves()` werden nicht mehr ausgeführt.
- **Regel:** In JavaScript-Strings/Template-Literals **immer** `<\/script>` statt `</script>` schreiben!

---

### 2. Typ-Sicherheit für Datenbank-Einträge (`valvesDb` & `tempExcelDb`)
- **Problem:** Datenbank-Felder in `valves.json` (wie `typ`, `dn`, `weg`, `anschluss`, `pn`, `bestellnummer`) können `null`, `undefined` oder Zahlen (z.B. `15` oder `0.3`) sein.
- **Folge:** Ein direkter Aufruf wie `v.typ.toLowerCase()` löst eine `TypeError`-Exception aus und lässt die gesamte Tabelle/Seitenleiste leer.
- **Regel:** Bei Suchen, Filtern und Sortieren **immer** `String(v.typ || '').toLowerCase()` verwenden.

---

### 3. Zentrale Datenquelle (`Datenbank/valves.json`)
- Die Datei `Datenbank/valves.json` ist die **einzige Quelle der Wahrheit** (Single Source of Truth).
- Beim Speichern im Tabellen-Editor wird per `HTTP PUT` direkt nach `Datenbank/valves.json` geschrieben.
- `embeddedValvesDb` in `index.html` dient lediglich als Ausfallsicherung für den reinen Offline-/file://-Modus.

---

### 4. Zwischenablage / Clipboard API (Strg + V)
- `navigator.clipboard.read()` benötigt im Browser Benutzerinteraktion (`onclick`) und ggf. Berechtigungen.
- Fehler beim Auslesen dürfen nie stumm verschluckt werden: Dem Nutzer muss immer eine Rückmeldung gegeben werden (`showToast`).
- Der Tastatur-Shortcut `Strg + V` (`paste`-Event) funktioniert immer nativ und ohne Berechtigungspopups.
