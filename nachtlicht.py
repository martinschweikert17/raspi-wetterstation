#!/usr/bin/env python3
"""Nachtlicht für die Wetterstation (CC0 1.0).

Senkt nachts die Hintergrundbeleuchtung des Displays ab. Eine Berührung
weckt für AUFWECK_MIN Minuten auf volle Helligkeit, wie der Nachtmodus
in wetterstation.html. Zeiten passend zu CONFIG in wetterstation.html halten.

Läuft als root über systemd (schreibt nach /sys/class/backlight und liest
/dev/input). Keine zusätzlichen Pakete nötig.
"""
import glob
import os
import select
import signal
import sys
import time

NACHT_VON, NACHT_BIS = 22, 5   # Stunden, Ortszeit des Pi
AUFWECK_MIN = 10               # Minuten volle Helligkeit nach Berührung
NACHT_HELL = 11                # nachts: 0 … max_brightness (0 = aus)
TAG_HELL = None                # tagsüber: None = max_brightness

BL = os.environ.get("BACKLIGHT") or next(iter(sorted(glob.glob("/sys/class/backlight/*"))), None)


def lies(name):
    with open(os.path.join(BL, name)) as f:
        return int(f.read())


def setze(wert):
    with open(os.path.join(BL, "brightness"), "w") as f:
        f.write(str(wert))


def ist_nacht():
    h = time.localtime().tm_hour
    if NACHT_VON > NACHT_BIS:
        return h >= NACHT_VON or h < NACHT_BIS
    return NACHT_VON <= h < NACHT_BIS


def oeffne_geraete():
    fds = []
    for pfad in glob.glob("/dev/input/event*"):
        try:
            fds.append(os.open(pfad, os.O_RDONLY | os.O_NONBLOCK))
        except OSError:
            pass
    return fds


def main():
    if not BL:
        sys.exit("Keine Hintergrundbeleuchtung unter /sys/class/backlight gefunden")
    tag = TAG_HELL if TAG_HELL is not None else lies("max_brightness")

    def ende(*_):
        setze(tag)          # beim Beenden immer hell zurücklassen
        sys.exit(0)
    signal.signal(signal.SIGTERM, ende)
    signal.signal(signal.SIGINT, ende)

    fds, neu_suchen, wach_bis, beruehrt = [], 0.0, 0.0, False
    while True:
        if time.monotonic() >= neu_suchen:      # Geräte jede Minute neu öffnen (Hotplug)
            for fd in fds:
                os.close(fd)
            fds, neu_suchen = oeffne_geraete(), time.monotonic() + 60

        jetzt = time.monotonic()
        nacht = ist_nacht()
        if beruehrt and nacht and jetzt >= wach_bis:
            wach_bis = jetzt + AUFWECK_MIN * 60
        soll = tag if (not nacht or jetzt < wach_bis) else NACHT_HELL
        if lies("brightness") != soll:
            setze(soll)

        bereit, _, _ = select.select(fds, [], [], 5)
        beruehrt = False
        for fd in bereit:
            try:
                while os.read(fd, 4096):
                    beruehrt = True
            except BlockingIOError:
                pass
            except OSError:
                neu_suchen = 0.0                # Gerät verschwunden


if __name__ == "__main__":
    main()
