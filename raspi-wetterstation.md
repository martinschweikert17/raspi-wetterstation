# Raspberry Pi 4B – Wetterstation Bottmingen

Projektstand vom 30.11.2026, zum Weiterarbeiten auf einer anderen Maschine.

## Hardware & System

| | |
|---|---|
| Gerät | Raspberry Pi 4 Model B |
| OS | Raspberry Pi OS **Trixie**, englische Oberfläche, Desktop unter **Wayland (labwc)** |
| Hostname / User | `raspi-wetterstation` (früher `martins-raspi`) / `mhs` |
| Display | 800×480, **um 180° gedreht** |
| Browser | Chromium (per `sudo apt install chromium` nachinstalliert), Firefox ebenfalls vorhanden |
| Ort | CH-4103 Bottmingen (lat 47.5226, lon 7.5756, Zeitzone Europe/Zurich) |

## Bisher erledigt

### 1. Bildschirm um 180° drehen
- Unter Trixie/Wayland funktioniert `display_rotate` in der `config.txt` **nicht** mehr.
- Gelöst über **Menü → Preferences → Control Centre → Screens**: Rechtsklick auf den Bildschirm → **Orientation → Inverted** → Apply → Keep.
  - Hinweis: In neueren Trixie-Versionen gibt es unter Preferences kein eigenes „Screen Configuration“ mehr, alles liegt im **Control Centre**.
- Alternativen (nicht benötigt):
  - `wlr-randr --output HDMI-A-1 --transform 180` (sofort, nicht dauerhaft)
  - dauerhaft über `~/.config/kanshi/config`: `profile { output HDMI-A-1 enable transform 180 }`
  - Textkonsole/Boot: in `/boot/firmware/cmdline.txt` am Zeilenende `video=HDMI-A-1:1920x1080M@60,rotate=180`

### 2. System aktualisieren
```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt autoremove -y
sudo reboot
```

### 3. Wetter-Dashboard (läuft)
- Einzelne HTML-Datei, keine Abhängigkeiten, kein API-Schlüssel.
- Auf dem Pi: `~/wetter/wetterstation.html` (ursprünglich als `wetter.html` kopiert, dann umbenannt, weil der Autostart `wetterstation.html` erwartet → das war die Ursache von `ERR_FILE_NOT_FOUND`).
- Layout für genau 800×480, skaliert sich in anderen Fenstergrößen automatisch.
- **Bedienung per Touchscreen** (keine Maus, Mauszeiger ausgeblendet):
  - Ortsname oben links antippen → Ortsauswahl (Auswahl bleibt in `localStorage` gespeichert)
  - Links/rechts wischen oder die Punkte oben antippen → Seite 1 / Seite 2
  - Ohne Berührung nach 2 min automatisch zurück auf Seite 1
  - **Nachtmodus** 22:00–5:00 (Ortszeit des Pi): alles ausser der Uhr auf 15 % abgedunkelt. Antippen weckt für einen Zyklus (10 min) auf volle Helligkeit; diese erste Berührung löst sonst nichts aus (kein Seitenwechsel, keine Ortsauswahl). Einstellbar in `CONFIG`: `nachtVon`, `nachtBis`, `nachtHelligkeit`, `aufweckMinuten`.
  - Die Abdunkelung ist rein per Software (CSS); die Hintergrundbeleuchtung des Displays bleibt an.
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
Datei `~/.config/autostart/wetter.desktop`:
```
[Desktop Entry]
Type=Application
Name=Wetterstation
Exec=sh -c "sleep 10; rm -f $HOME/.config/chromium/Singleton*; chromium --kiosk --noerrdialogs --disable-infobars --password-store=basic file://$HOME/wetter/wetterstation.html"
```
- `rm -f …/Singleton*` entfernt die Profilsperre von Chromium. Sie enthält den Gerätenamen; nach einer Umbenennung des Pi oder einem Absturz startet Chromium sonst mit „The profile appears to be in use by another Chromium process“.
- Bewusst über XDG-Autostart statt `~/.config/labwc/autostart`, damit der normale Desktop-Start unangetastet bleibt.
- Firefox-Alternative: `firefox --kiosk file://...` (nicht empfohlen wegen „Sitzung wiederherstellen“-Seite nach Absturz).

### 5. Bildschirmschoner aus
- **Control Centre → Display → Screen Blanking: off**, oder
- `sudo raspi-config nonint do_blanking 1` und Neustart.

### 6. Mauszeiger ausblenden
`cursor: none` im HTML reicht nicht: Touch bewegt unter Wayland den Zeiger nicht, labwc zeichnet ihn weiter an der Startposition (besonders im Nachtmodus sichtbar). `unclutter` und `X -nocursor` funktionieren nur unter X11.

Lösung: Standardpfeil `left_ptr` des aktiven Zeigerdesigns `PiXtrix` (gesetzt in `/etc/xdg/labwc/environment`) durch einen durchsichtigen 1×1-Zeiger ersetzen. Nur Umbenennen/Löschen reicht **nicht**: `default` ist ein Link auf `left_ptr`, und PiXtrix erbt von `AdwaitaLegacy,Adwaita` – fehlt die Datei, kommt der Adwaita-Pfeil.
```bash
cd /usr/share/icons/PiXtrix/cursors
[ -e left_ptr.bak ] || sudo cp left_ptr left_ptr.bak     # Original sichern
sudo python3 -c 'import struct,sys; sys.stdout.buffer.write(b"Xcur"+struct.pack("<3I",16,0x10000,1)+struct.pack("<3I",0xfffd0002,24,28)+struct.pack("<10I",36,0xfffd0002,24,1,1,1,0,0,0,0))' | sudo tee left_ptr >/dev/null
sudo reboot
```
- Rückgängig: `sudo mv /usr/share/icons/PiXtrix/cursors/left_ptr.bak /usr/share/icons/PiXtrix/cursors/left_ptr`
- Kann nach `apt full-upgrade` (Paket des PiXtrix-Designs) zurückkommen, dann wiederholen.
- Betrifft nur den Pfeil; andere Zeigerformen (Hand, Textcursor) bleiben bei angeschlossener Maus sichtbar.

### 7. Optional: Seite im lokalen Netz anbieten (getestet, derzeit abgeschaltet)
Die Seite holt ihre Daten im Browser selbst, der Pi muss sie nur ausliefern. Mit dem in Python eingebauten Webserver als systemd-Dienst:
```bash
sudo tee /etc/systemd/system/wetter-web.service >/dev/null <<'EOF'
[Unit]
Description=Wetterstation Webseite
After=network-online.target
Wants=network-online.target

[Service]
User=mhs
ExecStart=/usr/bin/python3 -m http.server 8080 --directory /home/mhs/wetter
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl enable --now wetter-web
ln -s wetterstation.html ~/wetter/index.html     # Aufruf ohne Dateinamen
```
- Aufruf: `http://raspi-wetterstation:8080/` (bzw. `http://<IP-des-Pi>:8080/`).
- Jedes Gerät hat eigene Ortsauswahl und eigenen Cache; der Nachtmodus richtet sich nach der Uhr des jeweiligen Geräts.
- Neue Datei per `scp` ist sofort aktiv, kein Neustart nötig.
- Nur im Heimnetz verwenden, **keine Portweiterleitung** in der Internet-Box.
- Abschalten: `sudo systemctl disable --now wetter-web` (Dienstdatei bleibt liegen, Wiedereinschalten mit `sudo systemctl enable --now wetter-web`).

### Kopieren der Datei von Windows
```powershell
scp wetterstation.html mhs@raspi-wetterstation.local:~/wetter/
```

## Offene Ideen / nächste Schritte

- Wischen/Tippen auf dem echten Touchscreen testen (falls Chromium Touch nicht erkennt: Startoption `--touch-events=enabled` ergänzen).
- MeteoSchweiz-Lokalprognose für PLZ 4103 über ein kleines Hilfsskript auf dem Pi (cron) vorfiltern.
- Unwetterwarnungen ergänzen, sobald MeteoSchweiz sie als Open Data anbietet.

## Quellcode

Der vollständige Quellcode liegt separat in `wetterstation.html` (im selben Ordner wie diese Datei).
