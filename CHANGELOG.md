# Changelog

Alle relevanten Änderungen an **Motion Light Plus** werden hier dokumentiert.

Das Projekt verwendet [Semantic Versioning](https://semver.org/).

## [1.3.0] - 2026-12-24

Bestehende Automationen laufen ohne Anpassung weiter: Alle Input-Namen sind gleich geblieben, neue Inputs haben Standardwerte.

### Behoben

- Nachlaufzeit beginnt bei neuer Bewegung wirklich von vorne; ältere Wartezeiten schalten das Licht nicht mehr zu früh aus
- Watchdog verkürzt den Nachlauf nach langer Bewegung nicht mehr
- Putzmodus wird nicht mehr abgebrochen, wenn er kurz nach Beginn des Schlafmodus gestartet wurde
- Maximale Leuchtdauer im Schlafmodus gilt auch nach dem Ende von Dauerlicht oder Putzmodus
- Nicht verfügbarer Dauerlicht-Schalter schaltet das Licht nicht mehr aus
- Nicht verfügbare Bewegungsmelder gelten nicht mehr als „keine Bewegung“; als Sicherheitsgrenze bleibt der Watchdog
- Nach dem Putzmodus wird bei Bewegung immer auf die aktuelle Betriebsart zurückgestellt, auch bei hohem Lux-Wert
- Putzmodus endet auch nach einem Neustart oder Neuladen zur vorgesehenen Zeit
- `min_version` auf `2024.10.0` korrigiert (nötig für `triggers:`/`actions:`)

### Hinzugefügt

- Eigene Nachlaufzeit für Nacht- und Schlafmodus (`-1` = allgemeine Nachlaufzeit)
- Nacht- und Schlafmodus wahlweise nach Uhrzeit, Schalter/Zeitplan oder Sonnenstand
- Umschalten brennenden Lichts bei jedem Moduswechsel, solange Bewegung erkannt wird
- Einschalten, wenn es bei laufender Bewegung dunkel wird
- Wählbares Verhalten bei ausgefallenem Helligkeitssensor
- Option „Manuell eingestelltes Licht nicht verändern“
- Mehrere Leuchten sowie Bereiche, Etagen, Labels und Geräte
- Eigene Aktionen nach dem Ein- und Ausschalten
- Einstellbare Helligkeit im Putzmodus
- Automatische Tests und Release-Workflow auf GitHub

### Geändert

- Ablauf neu aufgebaut (`mode: restart`): ein Lauf, der die Lage aus den aktuellen Zuständen ableitet
- Die Automation startet nur noch durch die ausgewählten Entitäten, verwendete Zeit-/Sonnengrenzen sowie Start und Neuladen; `state_changed`-Event-Trigger und 5-Minuten-Raster entfallen
- 20 statt 5 gespeicherte Traces
- Schlafmodus-Beginn schaltet ausgeschaltetes Licht nicht mehr ein

## [1.2.2] - 2026-10-10

### Geändert

- Versionsnummer zusätzlich direkt in der sichtbaren Blueprint-Beschreibung ergänzt
- Versionsangaben in Blueprint und README auf `1.2.2` synchronisiert

## [1.2.1] - 2026-10-10

### Behoben

- Globalen ungefilterten `state_changed`-Trigger entfernt, der zuvor auf jede Zustandsänderung in Home Assistant reagierte
- Dauerlicht-Override reagiert jetzt nur noch auf Änderungen der tatsächlich konfigurierten Override-Entity
- Putzmodus reagiert jetzt nur noch auf Änderungen des tatsächlich konfigurierten `input_button`
- Dadurch deutlich weniger unnötige Automation-Ausführungen und geringere Last auf dem Home-Assistant-Event-Loop

### Geändert

- Versionsangabe des Blueprints auf `1.2.1` aktualisiert
- README um einen Hinweis zum Ereignis- und Performance-Verhalten ergänzt

## [1.2.0] - 2026-10-10

### Hinzugefügt

- Neuer optionaler **Schlafmodus** als Untermodus des Nachtmodus
- Eigenes Schlafmodus-Zeitfenster innerhalb des Nachtmodus
- Eigene Helligkeit für den Schlafmodus
- Eigene Farbtemperatur für den Schlafmodus
- Eigene Fade-In- und Fade-Out-Zeiten für den Schlafmodus
- Konfigurierbare maximale Leuchtdauer pro Aktivierung im Schlafmodus
- Erneute Aktivierung des Schlafmodus durch eine neue Bewegung nach Ablauf der maximalen Leuchtdauer
- Konfigurierbare **Fade-In- und Fade-Out-Zeiten für alle relevanten Betriebsmodi**:
  - Normalbetrieb
  - Nachtmodus
  - Schlafmodus
  - Dauerlicht
  - Putzmodus
- Erweiterte README mit:
  - empfohlenen Farbtemperaturen
  - empfohlenen Home-Assistant-Helpern
  - vollständiger Beispielkonfiguration
  - Nachtmodus-Beispiel
  - Schlafmodus-Beispiel
  - beispielhaftem Tagesablauf
- Separate `REQUIREMENTS.md` mit nummerierten Anforderungen

### Geändert

- Betriebspriorität um Schlafmodus erweitert:
  1. Automatik aus
  2. Dauerlicht
  3. Putzmodus
  4. Schlafmodus
  5. Nachtmodus
  6. Normalbetrieb
  7. Watchdog
- Nacht- und Schlafmodus werden als zeitabhängige Untermodi der Bewegungsautomatik behandelt
- Lux-Prüfung bleibt auf den normalen Tagesbetrieb beschränkt
- README an den erweiterten Funktionsumfang angepasst

## [1.1.2] - 2026-08-26

### Geändert

- Blueprint-Beschreibung visuell überarbeitet und klarer strukturiert
- Vollständige Kurzbeschreibung in Deutsch und Englisch ergänzt
- Grundfunktion, optionale Betriebsarten, Sicherheitslogik und Prioritäten direkt in der Blueprint-Beschreibung verständlicher dargestellt

## [1.1.1] - 2026-08-26

### Geändert

- README auf das feste Repository `vandecook/motion-light-plus` angepasst
- Platzhalter `<USER>` und `<REPO>` entfernt
- Hinweise zum Hochladen aus der README entfernt
- Blueprint-Beschreibung erweitert und Funktionsweise, Overrides, Prioritäten sowie Sicherheitslogik direkt im Blueprint dokumentiert
- `source_url` zum GitHub-Repository im Blueprint ergänzt
- Versionsangabe im Blueprint-Header mit README und Changelog synchronisiert

## [1.1.0] - 2026-08-26

### Geändert

- Lux-Grenzwert gilt nur noch im Tagesbetrieb
- Im konfigurierten Nachtzeitfenster wird die Lux-Prüfung übersprungen, damit Bewegung das gedimmte Nachtlicht zuverlässig einschalten kann
- Rückkehr aus Dauerlicht/Putzmodus berücksichtigt tagsüber ebenfalls den Lux-Grenzwert

## [1.0.0] - 2026-08-26

### Hinzugefügt

- Unterstützung für einen oder mehrere Bewegungs-/Präsenzsensoren
- Optionaler Helligkeitssensor mit Lux-Grenzwert
- Konfigurierbare Tageshelligkeit
- Optionaler Nachtmodus mit eigener Helligkeit und Zeitfenster
- Optionale Farbtemperatur für Tag, Nacht, Dauerlicht und Putzmodus
- Optionaler Dauerlicht-Override
- Optionaler Putzmodus über `input_button`
- Optionaler Schalter zum vollständigen Deaktivieren der Automatik
- Restart-Fallback nach Home-Assistant-Neustart
- Watchdog gegen dauerhaft eingeschaltetes Licht ohne Bewegung
