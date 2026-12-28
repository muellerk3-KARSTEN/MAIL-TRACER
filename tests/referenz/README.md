# Referenzfälle der Wissensengine

Festgelegt **vor** der Umsetzung der Stufe 2 (siehe Git-Verlauf). Alles ist erfunden.

- `entwicklung.py`: daran wird entwickelt und nachgebessert.
- `zurueckgehalten.py`: andere Themen, andere Formulierungen. Wird erst nach Abschluss der Entwicklung ausgeführt. Das erste Ergebnis wird unverändert dokumentiert, auch wenn es schlecht ist.

Erwartungen werden nicht geändert, um eine Prüfung zu bestehen. Zeigt sich ein echter Fehler in einer Erwartung, steht die Änderung mit Grund im Logbuch.

Beide Bestände stammen vom selben Entwickler wie die Regeln. Sie sind deshalb **nicht unabhängig** und sagen nichts über echte Mails aus.

## Bedeutung der Erwartungen

| Schlüssel | Bedeutung |
|---|---|
| `vorgaenge` | Mengen von Mails, die zu einer Sache gehören. Mails, die nirgends stehen, bilden mit keiner Mail außerhalb ihres eigenen Gesprächs einen Vorgang. |
| `nie` | Paare, die auf keinen Fall im selben Vorgang stehen dürfen. |
| `aussagen` | (Mail, Art, Textstück). Arten: `zusage` (Absender verpflichtet sich), `bitte` (Absender verlangt etwas), `entscheidung`, `widerruf` (nimmt zurück, sagt ab, verschiebt), `erledigt` (Vollzug gemeldet). |
| `keine_aussage` | Mails, in denen keine dieser Arten erkannt werden darf. |
| `widersprueche` | Paare von Mails mit unvereinbaren Angaben zur selben Sache. Eine ausdrücklich angekündigte Änderung zählt mit, denn auch sie muss auffallen. |
| `offen` | Zusagen und Bitten, für die im Bestand am Ende kein Vollzug steht. |
| `dokumente` | (Mail, Mail, Art): `gleich` dieselbe Datei, `fassung` ähnlicher Text mit Änderungen. |
