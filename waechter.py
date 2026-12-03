#!/usr/bin/env python3
"""Termin-Wächter Bauakteneinsicht Stadt Köln (GitHub Actions).

Liest die freien Slots der öffentlichen Buchungsseite und schickt per ntfy
eine Push-Meldung, sobald ein Slot vor MELDEN_VOR frei wird. Bucht nichts.
Bereits gemeldete Slots stehen in state.json (wird vom Workflow committet).
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

URL = "https://termine.stadt-koeln.de/m/zentrale-dienste/extern/calendar/?uid=a0d8813c-5aca-496e-b58b-02d7539baf0f"
STATE = Path(__file__).with_name("state.json")


def push(topic, title, text, prio="urgent", tags="rotating_light"):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}", data=text.encode(),
        headers={"Title": title,
                 "Priority": prio, "Tags": tags, "Click": URL})
    urllib.request.urlopen(req, timeout=30)


def main():
    topic = os.environ["NTFY_TOPIC"]
    stichtag = dt.date.fromisoformat(os.environ.get("MELDEN_VOR", "2027-02-22"))
    state = json.loads(STATE.read_text()) if STATE.exists() else {}

    if os.environ.get("TEST") == "1":
        push(topic, "Bauakten-Waechter Test", "Test: Push kommt an. Tippen oeffnet die Buchungsseite.", "high", "white_check_mark")
        print("Testmeldung gesendet")
        return 0

    html = None
    for versuch in range(3):
        try:
            req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
            html = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace")
            break
        except Exception as e:
            print(f"Versuch {versuch + 1}: {e}")
            time.sleep(20)
    if html is None:
        # Seite nicht erreichbar: still beenden, erst nach mehreren Fehlschlaegen in Folge warnen
        state["fehler_in_folge"] = state.get("fehler_in_folge", 0) + 1
        if state["fehler_in_folge"] == 6:
            push(topic, "Bauakten-Waechter", "Stadt-Seite seit mehreren Laeufen nicht erreichbar.", "default", "warning")
        STATE.write_text(json.dumps(state, indent=2) + "\n")
        return 0
    state["fehler_in_folge"] = 0
    slots = sorted({dt.datetime.fromisoformat(s[:19]) for s in re.findall(r'data-slot-from="([^"]+)"', html)})

    if not slots:
        if not state.get("warnung_link"):
            push(topic, "Bauakten-Waechter", "Keine Termine lesbar. Seite geaendert? Bitte pruefen.", "high", "warning")
            state["warnung_link"] = True
            STATE.write_text(json.dumps(state, indent=2) + "\n")
        print("keine Slots lesbar")
        return 0
    state["warnung_link"] = False

    treffer = [s for s in slots if s.date() < stichtag]
    gemeldet = set(state.get("gemeldet", []))
    neu = [s for s in treffer if s.isoformat() not in gemeldet]
    if neu:
        tage = ", ".join(sorted({s.strftime("%d.%m.") for s in neu}))
        push(topic, "Bauakte: frueherer Termin frei!",
             f"{len(neu)} Slot(s), fruehester {neu[0].strftime('%d.%m.%Y %H:%M')} (Tage: {tage}). Tippen zum Buchen.")
    state["gemeldet"] = sorted((gemeldet | {s.isoformat() for s in neu}) & {s.isoformat() for s in treffer})
    STATE.write_text(json.dumps(state, indent=2) + "\n")
    print(f"fruehester Slot {slots[0]:%d.%m.%Y %H:%M}, {len(treffer)} vor {stichtag:%d.%m.%Y}, neu gemeldet {len(neu)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
