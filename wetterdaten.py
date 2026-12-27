#!/usr/bin/env python3
"""Wetterdaten sammeln für die Statistik (CC0 1.0).

Wird stündlich von cron gestartet. Holt die gemessenen Stundenwerte der
MeteoSchweiz-Station, sammelt sie in stundendaten.csv und schreibt nach
Tagesende eine Zeile in Wetterdaten_<JAHR>.csv. Danach werden die
Stundenwerte des Tages gelöscht. Keine zusätzlichen Pakete nötig.
"""
import csv
import io
import math
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

STATION = "bas"                         # Basel-Binningen
ZONE = ZoneInfo("Europe/Zurich")        # Tagesgrenze 0-24 Uhr Ortszeit
ORDNER = os.environ.get("WETTERDATEN") or os.path.dirname(os.path.abspath(__file__))
WARTETAGE = 3                           # so lange auf fehlende Stunden warten
MIN_STUNDEN = 20                        # darunter wird kein Tageswert gebildet
NACHHOL_STUNDEN = (13, 19)              # Uhrzeiten für die grosse Nachhol-Datei

URL = "https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/{0}/ogd-smn_{0}_h_{1}.csv"
STUNDEN_DATEI = os.path.join(ORDNER, "stundendaten.csv")

# Name in stundendaten.csv -> Spalte bei MeteoSchweiz (Stundenwerte)
FELDER = {
    "temp": "tre200h0", "temp_min": "tre200hn", "temp_max": "tre200hx",
    "taupunkt": "tde200h0", "feuchte": "ure200h0", "druck": "pp0qffh0",
    "wind": "fu3010h0", "boe": "fu3010h1", "richtung": "dkl010h0",
    "strahlung": "gre000h0", "sonne_min": "sre000h0", "regen": "rre150h0",
}
TAGES_SPALTEN = [
    "Datum", "Stunden",
    "Temp_Mittel_C", "Temp_Min_C", "Temp_Max_C", "Taupunkt_Mittel_C", "Feuchte_Mittel_%",
    "Druck_Mittel_hPa", "Druck_Aenderung_Tag_hPa", "Druck_Staerkster_Fall_3h_hPa",
    "Wind_Mittel_kmh", "Boe_Max_kmh", "Wind_aus_West_kmh", "Wind_aus_Sued_kmh",
    "Strahlung_Mittel_W/m2", "Sonne_Summe_h", "Regen_Summe_mm",
]


def zahl(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def hole(art):
    """Stundenwerte laden; art: "now" (heute) oder "recent" (laufendes Jahr bis gestern)."""
    with urllib.request.urlopen(URL.format(STATION, art), timeout=60) as r:
        text = r.read().decode("cp1252")
    zeilen = csv.DictReader(io.StringIO(text), delimiter=";")
    fehlt = {"reference_timestamp", *FELDER.values()} - set(zeilen.fieldnames or [])
    if fehlt:
        raise ValueError(f"Spalten fehlen in der Datei von MeteoSchweiz: {sorted(fehlt)}")
    daten = {}
    for z in zeilen:
        t = datetime.strptime(z["reference_timestamp"], "%d.%m.%Y %H:%M").replace(tzinfo=timezone.utc)
        werte = {name: zahl(z[spalte]) for name, spalte in FELDER.items()}
        if any(w is not None for w in werte.values()):
            daten[t] = werte
    return daten


def tag_von(t):
    """Ortstag einer Stunde. Der Zeitstempel ist das ENDE der Stunde, 0 Uhr zählt also zum Vortag."""
    return (t - timedelta(hours=1)).astimezone(ZONE).date()


def stunden_des_tages(tag):
    """Alle Stunden-Zeitstempel (UTC) eines Ortstags; bei Zeitumstellung 23 oder 25."""
    def mitternacht(d):
        return datetime(d.year, d.month, d.day, tzinfo=ZONE).astimezone(timezone.utc)
    t, ende, liste = mitternacht(tag), mitternacht(tag + timedelta(days=1)), []
    while t < ende:
        t += timedelta(hours=1)
        liste.append(t)
    return liste


def schreibe(pfad, spalten, zeilen):
    """Datei vollständig ersetzen; bei Stromausfall bleibt die alte erhalten."""
    neu = pfad + ".neu"
    with open(neu, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(spalten)
        w.writerows(zeilen)
        f.flush()
        os.fsync(f.fileno())
    os.replace(neu, pfad)


def lies(pfad):
    if not os.path.exists(pfad):
        return []
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def lies_stunden():
    return {datetime.fromisoformat(z["zeit_utc"]).replace(tzinfo=timezone.utc):
            {name: zahl(z.get(name)) for name in FELDER} for z in lies(STUNDEN_DATEI)}


def schreibe_stunden(daten):
    schreibe(STUNDEN_DATEI, ["zeit_utc", *FELDER],
             [[t.strftime("%Y-%m-%dT%H:%M")] + ["" if w is None else w for w in daten[t].values()]
              for t in sorted(daten)])


def jahresdatei(jahr):
    return os.path.join(ORDNER, f"Wetterdaten_{jahr}.csv")


def letzter_tag(heute):
    """Jüngster bereits gespeicherter Tag (laufendes oder voriges Jahr)."""
    for jahr in (heute.year, heute.year - 1):
        zeilen = lies(jahresdatei(jahr))
        if zeilen:
            return max(date.fromisoformat(z["Datum"]) for z in zeilen)
    return None


def tageswerte(tag, daten):
    zeiten = stunden_des_tages(tag)
    stunden = [daten.get(t) or dict.fromkeys(FELDER) for t in zeiten]

    def fasse(funktion, werte, stellen=1):
        gut = [w for w in werte if w is not None]
        return round(funktion(gut), stellen) + 0.0 if len(gut) >= MIN_STUNDEN else ""   # + 0.0: kein "-0.0"

    def reihe(name):
        return [s[name] for s in stunden]

    def mittel(werte):
        return sum(werte) / len(werte)

    def windanteil(funktion):
        # Richtung in Grad lässt sich nicht mitteln (350° und 10° ergäben Süd), der West-/Südanteil schon
        return [None if s["wind"] is None or s["richtung"] is None
                else s["wind"] * funktion(math.radians(s["richtung"])) for s in stunden]

    druck = reihe("druck")
    anfang = [p for p in druck[:3] if p is not None]
    ende = [p for p in druck[-3:] if p is not None]
    aenderung = round(mittel(ende) - mittel(anfang), 1) + 0.0 if anfang and ende else ""
    diff3 = [b - a for a, b in zip(druck, druck[3:]) if a is not None and b is not None]
    fall = round(max(0.0, -min(diff3)), 1) if len(diff3) >= MIN_STUNDEN - 3 else ""

    return [
        tag.isoformat(), sum(t in daten for t in zeiten),
        fasse(mittel, reihe("temp")), fasse(min, reihe("temp_min")), fasse(max, reihe("temp_max")),
        fasse(mittel, reihe("taupunkt")), fasse(mittel, reihe("feuchte")),
        fasse(mittel, druck), aenderung, fall,
        fasse(mittel, reihe("wind")), fasse(max, reihe("boe")),
        fasse(mittel, windanteil(lambda r: -math.sin(r))), fasse(mittel, windanteil(lambda r: -math.cos(r))),
        fasse(mittel, reihe("strahlung"), 0), fasse(lambda w: sum(w) / 60, reihe("sonne_min")),
        fasse(sum, reihe("regen")),
    ]


def speichere_tag(tag, daten):
    pfad = jahresdatei(tag.year)
    zeilen = [[z.get(s, "") for s in TAGES_SPALTEN] for z in lies(pfad)]
    schreibe(pfad, TAGES_SPALTEN, zeilen + [tageswerte(tag, daten)])


def main(jetzt=None):
    jetzt = jetzt or datetime.now(ZONE)
    heute = jetzt.date()
    daten = lies_stunden()
    fehler = False
    try:
        daten.update(hole("now"))
    except Exception as e:                      # Netz weg: beim nächsten Lauf erneut
        print(f"{jetzt:%Y-%m-%d %H:%M} Abruf fehlgeschlagen: {e}", file=sys.stderr)
        fehler = True

    letzter = letzter_tag(heute)
    if letzter:
        daten = {t: w for t, w in daten.items() if tag_von(t) > letzter}
        tag = letzter + timedelta(days=1)
    else:
        tag = min(map(tag_von, daten), default=heute)
    schreibe_stunden(daten)

    def fehlen(d):
        return sum(t not in daten for t in stunden_des_tages(d))

    # Lücken (Pi aus, Netz weg) aus der Datei des laufenden Jahres füllen
    offen = [tag + timedelta(days=i) for i in range((heute - tag).days)]
    nachgeholt = False
    if jetzt.hour in NACHHOL_STUNDEN and any(fehlen(d) for d in offen):
        try:
            for t, w in hole("recent").items():
                if tag_von(t) >= tag:
                    daten.setdefault(t, w)
            nachgeholt = True
            schreibe_stunden(daten)
        except Exception as e:
            print(f"{jetzt:%Y-%m-%d %H:%M} Nachholen fehlgeschlagen: {e}", file=sys.stderr)
            fehler = True

    for d in offen:
        n = fehlen(d)
        if n:
            if not (nachgeholt and (heute - d).days > WARTETAGE):
                break                           # Reihenfolge einhalten, später weitermachen
            if len(stunden_des_tages(d)) - n < MIN_STUNDEN:
                print(f"{d}: zu wenige Stundenwerte, Tag ausgelassen", file=sys.stderr)
                continue
        speichere_tag(d, daten)
        daten = {t: w for t, w in daten.items() if tag_von(t) > d}
        schreibe_stunden(daten)
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
