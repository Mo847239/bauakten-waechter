# Bauakten-Wächter

Prüft alle 10 Minuten die öffentliche Terminbuchung „Archivierte Bauakten einsehen“ der Stadt Köln und schickt eine Push-Meldung per ntfy, sobald ein Termin vor dem Stichtag frei wird. Bucht nichts.

- Stichtag: Repo-Variable `MELDEN_VOR` (Format `JJJJ-MM-TT`)
- ntfy-Kanal: Secret `NTFY_TOPIC`
- Test: Actions → Bauakten-Waechter → Run workflow → „Nur Testmeldung senden“
- Abschalten: Actions → Bauakten-Waechter → Disable workflow
