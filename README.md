# Raspi-Wetterstation

Wetter-Dashboard für einen Raspberry Pi mit 800×480-Touchscreen, als **einzelne HTML-Datei** ohne Abhängigkeiten, ohne Build-Schritt und ohne API-Schlüssel. Läuft im Chromium-Kioskmodus, aber auch in jedem anderen Browser.

| Seite 1 | Seite 2 |
|---|---|
| ![Seite 1](docs/seite1.png) | ![Seite 2](docs/seite2.png) |

## Funktionen

- **Seite 1:** aktuelles Wetter, gefühlte Temperatur, Sonnenauf-/untergang, Luftdruck mit 3-h-Trend und 24-h-Kurve, Wind, Luftfeuchte/Taupunkt/Niederschlag, nächste 8 Stunden, 6 Tage.
- **Seite 2:** UV-Index, Sonnenschein/Strahlung, Mondphase, Bewölkung tief/mittel/hoch, Sicht, Schnee, CAPE/Gewitterneigung, Nullgradgrenze, Luftqualität (EAQI, Feinstaub, Ozon, NO₂ …), Pollen, Boden (Frost, Temperatur, Feuchte, Verdunstung), 6-Tage-Tabelle.
- **Mehrere Orte**, Auswahl per Antippen des Ortsnamens.
- **Touch-Bedienung:** Wischen oder Punkte antippen für den Seitenwechsel; nach 2 min automatisch zurück auf Seite 1.
- **Nachtmodus** (22–5 Uhr): alles ausser der Uhr abgedunkelt; Antippen weckt für 10 min.
- **Nachtlicht** (optional, `nachtlicht.py`): senkt zur selben Zeit auch die Hintergrundbeleuchtung des Displays ab; eine Berührung schaltet für 10 min auf volle Helligkeit. Läuft als systemd-Dienst, getestet mit dem offiziellen Raspberry-Pi-Touchdisplay (DSI); ohne Zusatzpakete.
- **Wetterdaten sammeln** (optional, `wetterdaten.py`): speichert stündlich die Messwerte der MeteoSchweiz-Station und daraus täglich eine Zeile in `Wetterdaten_<JAHR>.csv` für statistische Auswertungen.
- **Auswertung** (optional, `wetter-dashboard.html`): Jahresübersicht mit Diagrammen und Monatstabelle aus `Wetterdaten_<JAHR>.csv`, im Browser über den eingebauten Python-Webserver (`python3 -m http.server`).
- Für Orte in der Schweiz/Basel zusätzlich **Messwerte** von MeteoSchweiz (Station, Pollen) und dem Lufthygieneamt beider Basel.

## Installation

1. `wetterstation.html` auf den Pi kopieren, z. B. nach `~/wetter/`.
2. Orte und Einstellungen oben im `<script>`-Teil anpassen (Blöcke `ORTE` und `CONFIG`).
3. Im Kioskmodus starten: `wetter.desktop` nach `~/.config/autostart/` kopieren.
4. Optional das Nachtlicht einrichten: `nachtlicht.py` nach `~/wetter/` und `wetter-nachtlicht.service` nach `/etc/systemd/system/` kopieren, dann `sudo systemctl enable --now wetter-nachtlicht`. Zeiten und Nachthelligkeit stehen oben im Skript.
5. Optional Wetterdaten sammeln: `wetterdaten.py` nach `~/wetter/` kopieren und stündlich per cron starten (Zeile in [raspi-wetterstation.md](raspi-wetterstation.md), Abschnitt 9). Die Station steht oben im Skript.
6. Optional die Auswertung anzeigen: `wetter-dashboard.html` in denselben Ordner wie die CSV-Dateien kopieren, dort `python3 -m http.server 8080` starten (oder dauerhaft `wetter-web.service`) und `http://<Pi>:8080/wetter-dashboard.html` öffnen.

Die Pfade in `wetter.desktop` und den `.service`-Dateien gehen von `~/wetter/` und dem Benutzer `mhs` aus; bei Bedarf anpassen.

Ausführliche Notizen zur Einrichtung unter Raspberry Pi OS Trixie (Bildschirmdrehung, Mauszeiger ausblenden, Bildschirmschoner, Nachtlicht, optionaler Webserver): [raspi-wetterstation.md](raspi-wetterstation.md).

## Datenquellen

Die Seite ruft die Daten direkt im Browser ab. **Für die Daten gelten die Bedingungen der jeweiligen Anbieter**, nicht die Lizenz dieses Repositorys:

| Quelle | Bedingungen |
|---|---|
| [Open-Meteo](https://open-meteo.com/) (Vorhersage, Luftqualität) | Daten unter CC BY 4.0; die kostenlose API ist nur für **nicht-kommerzielle** Nutzung |
| [Copernicus CAMS](https://atmosphere.copernicus.eu/) (über Open-Meteo) | Copernicus-Lizenz, Quellenangabe |
| [MeteoSchweiz Open Data](https://opendata.swiss/) (Messwerte, Pollen) | Freie Nutzung mit Quellenangabe |
| [data.bs.ch](https://data.bs.ch/) (Luftmessung Basel) | Siehe Angaben zum Datensatz |

Die Quellen werden in der Statuszeile oben rechts angezeigt.

## Lizenz

[CC0 1.0 Universal](LICENSE): gemeinfrei. Jeder darf den Code ohne Einschränkung und ohne Namensnennung verwenden, ändern und weitergeben.
