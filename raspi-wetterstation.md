# Raspberry Pi 4B – Wetterstation Bottmingen

Projektstand vom 30.11.2026, zum Weiterarbeiten auf einer anderen Maschine.

## Hardware & System

| | |
|---|---|
| Gerät | Raspberry Pi 4 Model B |
| OS | Raspberry Pi OS **Trixie**, englische Oberfläche, Desktop unter **Wayland (labwc)** |
| Hostname / User | `raspi-wetterstation` (früher `martins-raspi`) / `mhs` |
| Display | offizielles Raspberry-Pi-Touchdisplay 800×480 an `DSI-1`, **um 180° gedreht** |
| Browser | Chromium (per `sudo apt install chromium` nachinstalliert), Firefox ebenfalls vorhanden |
| Ort | CH-4103 Bottmingen (lat 47.5226, lon 7.5756, Zeitzone Europe/Zurich) |

## Bisher erledigt

### 1. Bildschirm um 180° drehen
- Unter Trixie/Wayland funktioniert `display_rotate` in der `config.txt` **nicht** mehr.
- Gelöst über **Menü → Preferences → Control Centre → Screens**: Rechtsklick auf den Bildschirm → **Orientation → Inverted** → Apply → Keep.
  - Hinweis: In neueren Trixie-Versionen gibt es unter Preferences kein eigenes „Screen Configuration“ mehr, alles liegt im **Control Centre**.
- Alternativen (nicht benötigt; der Ausgang heisst hier `DSI-1`, nicht `HDMI-A-1`):

  Sofort drehen, nicht dauerhaft:

        wlr-randr --output DSI-1 --transform 180

  Dauerhaft: diese Zeile in `~/.config/kanshi/config` eintragen:

        profile { output DSI-1 enable transform 180 }

  Textkonsole beim Booten: in `/boot/firmware/cmdline.txt` am Zeilenende anhängen:

        video=DSI-1:800x480M@60,rotate=180

### 2. System aktualisieren
Paketlisten holen:

    sudo apt update

Alles aktualisieren:

    sudo apt full-upgrade -y

Nicht mehr benötigte Pakete entfernen:

    sudo apt autoremove -y

Neu starten:

    sudo reboot

### 3. Wetter-Dashboard (läuft)
- Einzelne HTML-Datei, keine Abhängigkeiten, kein API-Schlüssel.
- Auf dem Pi: `~/wetter/wetterstation.html` (ursprünglich als `wetter.html` kopiert, dann umbenannt, weil der Autostart `wetterstation.html` erwartet → das war die Ursache von `ERR_FILE_NOT_FOUND`).
- Layout für genau 800×480, skaliert sich in anderen Fenstergrößen automatisch.
- **Bedienung per Touchscreen** (keine Maus, Mauszeiger ausgeblendet):
  - Ortsname oben links antippen → Ortsauswahl (Auswahl bleibt in `localStorage` gespeichert)
  - Links/rechts wischen oder die Punkte oben antippen → Seite 1 / Seite 2
  - Ohne Berührung nach 2 min automatisch zurück auf Seite 1
  - **Nachtmodus** 22:00–5:00 (Ortszeit des Pi): alles ausser der Uhr auf 15 % abgedunkelt. Antippen weckt für einen Zyklus (10 min) auf volle Helligkeit; diese erste Berührung löst sonst nichts aus (kein Seitenwechsel, keine Ortsauswahl). Einstellbar in `CONFIG`: `nachtVon`, `nachtBis`, `nachtHelligkeit`, `aufweckMinuten`.
  - Die Seite dunkelt nur per CSS ab. Die Hintergrundbeleuchtung regelt das Hilfsskript `nachtlicht.py` (Abschnitt 8).
- **Seite 1:** Aktuell (Symbol, Temperatur, Beschreibung, gefühlte Temperatur, Max/Min, Sonnenauf-/untergang), Luftdruck mit 3-h-Trend (±1 hPa) und 24-h-Kurve, Wind, Luftfeuchte/Taupunkt/Niederschlag, nächste 8 Stunden, 6 Tage.
- **Seite 2:** UV-Index (aktuell, Tagesmax, wolkenlos), Sonnenscheindauer/Tageslicht/Globalstrahlung, Mondphase (lokal berechnet, auf der Südhalbkugel gespiegelt), Bewölkung tief/mittel/hoch, Sicht, Schneehöhe, CAPE/Gewitterneigung, Nullgradgrenze, Feuchtkugeltemperatur, Luftqualität (EAQI-Stufe, PM2.5, PM10, O₃, NO₂, SO₂, CO, NH₃, Staub, AOD), Pollen (7 gemessene Arten + Beifuss/Ambrosia aus Modell; ohne Pollendaten stattdessen UV-Verlauf), Boden (Bodenfrost, Temperatur, Feuchte, Verdunstung ET₀), 6-Tage-Tabelle (Regen, Regendauer, Schnee, Sonne, UV max).
- Aktualisierung alle 10 Minuten (genau ein geplanter Abruf; bei Fehler nach 1 Minute); Daten pro Ort in `localStorage` als Fallback; kompletter Reload alle 24 h.
- Symbole als Inline-SVG (keine Emoji, da Emoji-Schrift auf dem Pi evtl. fehlt). Kiosk beenden mit **Alt+F4**.
- Farben: Beschriftungen und Einheiten bläulich (`#8fa0b8`), Zahlen weiss (`#e8edf4`). In Textzeilen färbt die Funktion `zahlenHervorheben()` nach jedem Rendern nur die Zahlen weiss (inkl. Uhrzeiten, ° und Vorzeichen). Wertungsfarben bleiben farbig (UV-Stufe, Luftqualität, Pollen, Drucktrend steigend/fallend, Bodenfrost).
- Orte ändern/ergänzen: oben im `<script>` im Block `ORTE`.

#### Datenquellen
| Quelle | Verwendung | Orte |
|---|---|---|
| Open-Meteo Forecast, Modelle `meteoswiss_icon_ch1` → `meteoswiss_icon_ch2` → `best_match` | Vorhersage; pro Stunde/Tag das erste Modell mit Daten, fehlende Grössen (UV, Sicht, Bodenfeuchte) aus dem nächsten | Bottmingen |
| Open-Meteo Forecast (Standardmodell) | Vorhersage | Soshanguve |
| MeteoSchweiz SwissMetNet, Station Basel-Binningen (`bas`), `ogd-smn_bas_t_now.csv` | Aktuelle Messwerte (10 min, UTC): Temperatur, Feuchte, Taupunkt, Luftdruck QFF, Wind, Niederschlag, Sonne, Strahlung, Boden. Nur genutzt wenn < 40 min alt. Druckverlauf wird in `localStorage` gesammelt (Datei reicht nur bis 00 UTC) | Bottmingen |
| MeteoSchweiz Pollenstation Basel (`pbs`), `ogd-pollen_pbs_h_now.csv` | Hasel, Erle, Esche, Birke, Buche, Eiche, Gräser (Tagesmittel der heutigen Stundenwerte, Klassen nach MeteoSchweiz) | Bottmingen |
| data.bs.ch Datensatz 100049 (Lufthygieneamt beider Basel, St. Johannplatz) | Gemessen PM10, PM2.5, O₃, NO₂ (stündlich) | Bottmingen |
| Open-Meteo Air Quality (CAMS Europa bzw. global) | Übrige Luftwerte, EAQI, Pollen-Modell (nur Europa) | beide |

Nicht nutzbar: MeteoSchweiz-Lokalprognose pro PLZ (33 MB pro Grösse, zu gross für den Browser), Unwetterwarnungen (nicht als Open Data gefunden), Südafrika: keine offenen lokalen Quellen (SAWS ohne API, WAQI nur mit Token).

### 4. Autostart im Kiosk-Modus
Die Datei `wetter.desktop` liegt im Projekt. Auf dem Pi (nachdem sie nach `~/wetter/` kopiert wurde):

Ordner anlegen, falls er fehlt:

    mkdir -p ~/.config/autostart

Datei an ihren Platz kopieren:

    cp ~/wetter/wetter.desktop ~/.config/autostart/

Inhalt der Datei (zur Information):

    [Desktop Entry]
    Type=Application
    Name=Wetterstation
    Exec=sh -c "sleep 10; rm -f $HOME/.config/chromium/Singleton*; chromium --kiosk --noerrdialogs --disable-infobars --password-store=basic file://$HOME/wetter/wetterstation.html"

- `rm -f …/Singleton*` entfernt die Profilsperre von Chromium. Sie enthält den Gerätenamen; nach einer Umbenennung des Pi oder einem Absturz startet Chromium sonst mit „The profile appears to be in use by another Chromium process“.
- Bewusst über XDG-Autostart statt `~/.config/labwc/autostart`, damit der normale Desktop-Start unangetastet bleibt.
- Firefox-Alternative: `firefox --kiosk file://...` (nicht empfohlen wegen „Sitzung wiederherstellen“-Seite nach Absturz).

### 5. Bildschirmschoner aus
Entweder **Control Centre → Display → Screen Blanking: off**, oder auf der Kommandozeile:

    sudo raspi-config nonint do_blanking 1

Danach neu starten:

    sudo reboot

### 6. Mauszeiger ausblenden
`cursor: none` im HTML reicht nicht: Touch bewegt unter Wayland den Zeiger nicht, labwc zeichnet ihn weiter an der Startposition (besonders im Nachtmodus sichtbar). `unclutter` und `X -nocursor` funktionieren nur unter X11.

Lösung: Standardpfeil `left_ptr` des aktiven Zeigerdesigns `PiXtrix` (gesetzt in `/etc/xdg/labwc/environment`) durch einen durchsichtigen 1×1-Zeiger ersetzen. Nur Umbenennen/Löschen reicht **nicht**: `default` ist ein Link auf `left_ptr`, und PiXtrix erbt von `AdwaitaLegacy,Adwaita` – fehlt die Datei, kommt der Adwaita-Pfeil.
In den Ordner des Zeigerdesigns wechseln:

    cd /usr/share/icons/PiXtrix/cursors

Original sichern (nur beim ersten Mal; existiert `left_ptr.bak` schon, überspringen):

    sudo cp left_ptr left_ptr.bak

Durchsichtigen Zeiger schreiben (ein einziger, langer Befehl):

    sudo python3 -c 'import struct,sys; sys.stdout.buffer.write(b"Xcur"+struct.pack("<3I",16,0x10000,1)+struct.pack("<3I",0xfffd0002,24,28)+struct.pack("<10I",36,0xfffd0002,24,1,1,1,0,0,0,0))' | sudo tee left_ptr >/dev/null

Neu starten:

    sudo reboot

Rückgängig machen (danach neu starten):

    sudo mv /usr/share/icons/PiXtrix/cursors/left_ptr.bak /usr/share/icons/PiXtrix/cursors/left_ptr

- Kann nach `apt full-upgrade` (Paket des PiXtrix-Designs) zurückkommen, dann wiederholen.
- Betrifft nur den Pfeil; andere Zeigerformen (Hand, Textcursor) bleiben bei angeschlossener Maus sichtbar.

### 7. Optional: Seite im lokalen Netz anbieten (getestet, derzeit abgeschaltet)
Die Seite holt ihre Daten im Browser selbst, der Pi muss sie nur ausliefern. Dafür dient der in Python eingebaute Webserver als systemd-Dienst; die Dienstdatei `wetter-web.service` liegt im Projekt.

Dienstdatei an ihren Platz kopieren (nachdem sie nach `~/wetter/` kopiert wurde):

    sudo cp ~/wetter/wetter-web.service /etc/systemd/system/

Dienst einschalten und sofort starten:

    sudo systemctl enable --now wetter-web

Optional, damit der Aufruf ohne Dateinamen funktioniert:

    ln -s wetterstation.html ~/wetter/index.html

Abschalten (Dienstdatei bleibt liegen):

    sudo systemctl disable --now wetter-web

- Aufruf im Browser: `http://raspi-wetterstation:8080/` (bzw. `http://<IP-des-Pi>:8080/`).
- Jedes Gerät hat eigene Ortsauswahl und eigenen Cache; der Nachtmodus richtet sich nach der Uhr des jeweiligen Geräts.
- Neue Datei per `scp` ist sofort aktiv, kein Neustart nötig.
- Nur im Heimnetz verwenden, **keine Portweiterleitung** in der Internet-Box.

### 8. Hintergrundbeleuchtung nachts absenken (`nachtlicht.py`, läuft)
Display: offizielles Raspberry-Pi-Touchdisplay an DSI-1, Beleuchtung `/sys/class/backlight/10-0045` (0–255). Eine Webseite kann die Beleuchtung nicht steuern, deshalb läuft dafür ein kleines Python-Skript als systemd-Dienst (ohne Zusatzpakete):
- 22:00–5:00 Helligkeit `NACHT_HELL` (Standard 15), sonst voll.
- Jede Berührung (liest `/dev/input/event*`) weckt für 10 min auf volle Helligkeit, parallel zum Nachtmodus der Seite.
- Einstellungen oben im Skript; Zeiten passend zu `CONFIG` in `wetterstation.html` halten.
- Beim Beenden des Dienstes wird die volle Helligkeit wiederhergestellt.

**Nachtwert ausprobieren** (0 = ganz aus, 255 = voll):

    echo 15 | sudo tee /sys/class/backlight/10-0045/brightness

Wieder voll hell:

    echo 255 | sudo tee /sys/class/backlight/10-0045/brightness

**Einrichten**

1. Beide Dateien vom Rechner auf den Pi kopieren:

        scp nachtlicht.py wetter-nachtlicht.service mhs@raspi-wetterstation:~/wetter/

2. Auf dem Pi die Dienstdatei an ihren Platz kopieren:

        sudo cp ~/wetter/wetter-nachtlicht.service /etc/systemd/system/

3. Dienst einschalten und sofort starten:

        sudo systemctl enable --now wetter-nachtlicht

**Bedienung**

Nach Änderungen am Skript neu starten:

    sudo systemctl restart wetter-nachtlicht

Status und Fehlermeldungen anzeigen:

    systemctl status wetter-nachtlicht

Abschalten (startet auch nach Neustart nicht mehr):

    sudo systemctl disable --now wetter-nachtlicht

### 9. Wetterdaten für die Statistik sammeln (`wetterdaten.py`, läuft)
Python-Skript ohne Zusatzpakete, stündlich per cron des Benutzers `mhs` (kein sudo nötig):
- Quelle: gemessene Stundenwerte der MeteoSchweiz-Station Basel-Binningen (`ogd-smn_bas_h_now.csv`), unabhängig von der angezeigten Seite und vom gewählten Ort.
- `~/wetter/stundendaten.csv`: Stundenwerte des laufenden Tages (Zeit in UTC, Ende der Stunde). Werden gelöscht, sobald der Tageswert gespeichert ist.
- `~/wetter/Wetterdaten_<JAHR>.csv`: eine Zeile pro Tag (0–24 Uhr Ortszeit), jedes Jahr eine neue Datei. Trennzeichen Semikolon, Dezimalpunkt, UTF-8.
- War der Pi aus oder das Netz weg, werden fehlende Stunden um 13 oder 19 Uhr aus `ogd-smn_bas_h_recent.csv` nachgeholt (reicht bis Jahresbeginn zurück). Tage mit weniger als 20 Stundenwerten werden ausgelassen.

Einrichten: `wetterdaten.py` nach `~/wetter/` kopieren, dann `crontab -e` und diese Zeile eintragen:

    25 * * * * /usr/bin/python3 /home/mhs/wetter/wetterdaten.py >> /home/mhs/wetter/wetterdaten.log 2>&1

Fehlermeldungen stehen in `~/wetter/wetterdaten.log` (leer = alles in Ordnung).

| Spalten | Bildung |
|---|---|
| Temperatur, Taupunkt, Feuchte, Druck (QFF), Wind, Strahlung | Tagesmittel |
| Temperatur Min/Max, Böe Max | Tagesextrem |
| Regen, Sonne | Tagessumme |
| `Druck_Aenderung_Tag_hPa` | Mittel der letzten 3 minus Mittel der ersten 3 Stunden des Tages |
| `Druck_Staerkster_Fall_3h_hPa` | grösster Druckfall innerhalb von 3 Stunden (0 = kein Fall) |
| `Wind_aus_West_kmh`, `Wind_aus_Sued_kmh` | Tagesmittel des West-/Südanteils (negativ = Ost/Nord) |

Weggelassen: Windrichtung in Grad (350° und 10° ergäben im Mittel Süd), alles, was sich nicht sinnvoll mitteln lässt oder nur aus Modellen stammt (Wettersymbol, UV, CAPE, Bewölkung, Mondphase), sowie für diesen Zweck Unwichtiges (Bodentemperaturen, Luftqualität, Pollen).

#### Lassen sich Umschwünge zu schlechtem Wetter vorhersagen?
Teilweise. Geprüft mit Stundenwerten der Station: Modell (logistische Regression) mit 2010–2020 angelernt, an 2021–2026 getestet. Frage: Folgt auf einen trockenen Tag (< 1 mm) ein Regentag (≥ 3 mm)? Das war an 15 % der trockenen Tage so.

| Verwendete Daten | Trennschärfe (AUC; 0,5 = Zufall, 1 = perfekt) | richtige Warnungen* |
|---|---|---|
| nur Tagesmittel | 0,73 | 36 % |
| + Min/Max, Summen, Böe | 0,74 | 37 % |
| + West-/Südwind | 0,77 | 39 % |
| + Druckänderung im Tag (alle Spalten) | 0,81 | 46 % |

\* wenn so oft gewarnt wird, wie es tatsächlich Umschwünge gibt; blindes Raten: 15 %.

Am wichtigsten sind Luftdruck (Höhe und Änderung im Tag) und Südwindanteil; Feuchte und Temperatur allein sagen fast nichts. Für verlässliche Vorhersagen ist die Modellvorhersage auf der Seite besser. Zum Anlernen braucht es mehrere Jahre; MeteoSchweiz bietet die Stundenwerte früherer Jahre zum Herunterladen an (`ogd-smn_bas_h_historical_2020-2029.csv`).

### 10. Auswertung im Browser (`wetter-dashboard.html`)
Liest `Wetterdaten_<JAHR>.csv` aus demselben Ordner und lädt sie stündlich neu. Gibt es mehrere Jahre, erscheinen oben Knöpfe zur Auswahl (vom laufenden Jahr rückwärts, bis eine Datei fehlt).

- Braucht einen Webserver, direkt als Datei geöffnet darf der Browser die CSV nicht lesen. Dauerhaft mit dem Dienst aus Abschnitt 7:

        sudo systemctl enable --now wetter-web

- Oder nur vorübergehend (beenden mit Strg+C):

        python3 -m http.server 8080 --directory ~/wetter

- Aufruf: `http://raspi-wetterstation:8080/wetter-dashboard.html`

### Dateien auf den Pi kopieren
Von Linux oder Windows (PowerShell), im Projektordner:

    scp wetterstation.html wetter-dashboard.html nachtlicht.py wetterdaten.py wetter.desktop wetter-nachtlicht.service wetter-web.service mhs@raspi-wetterstation.local:~/wetter/

## Offene Ideen / nächste Schritte

- Wischen/Tippen auf dem echten Touchscreen testen (falls Chromium Touch nicht erkennt: Startoption `--touch-events=enabled` ergänzen).
- MeteoSchweiz-Lokalprognose für PLZ 4103 über ein kleines Hilfsskript auf dem Pi (cron) vorfiltern.
- Unwetterwarnungen ergänzen, sobald MeteoSchweiz sie als Open Data anbietet.

## Quellcode

Der vollständige Quellcode liegt separat in `wetterstation.html` (im selben Ordner wie diese Datei).
