# Wie gut erkennt die Wissensengine?

Gemessen an erfundenen Mails. Die Erwartungen wurden vor der Umsetzung festgelegt (Commit `c96cb52`) und seitdem nicht geändert. Sie stehen in `tests/referenz/`.

**Was diese Zahlen nicht sagen:** Regeln und Prüfbestand stammen vom selben Entwickler. Beide Bestände sind klein (22 und 21 Mails) und sauber geschrieben. Über echte Mails sagt das nichts. Dafür ist der Praxistest da.

## Zurückgehaltener Bestand, erste Auswertung

Commit `5d42b68`, Regeln vorher eingefroren. **Das ist die aussagekräftigste Zahl.**

| Art | erwartet | gefunden | davon richtig | Trefferquote | Präzision |
|---|---|---|---|---|---|
| vorgaenge | 31 | 27 | 27 | 87 % | 100 % |
| aussagen | 14 | 16 | 13 | 93 % | 81 % |
| widersprueche | 3 | 3 | 2 | 67 % | 67 % |
| offen | 2 | 5 | 2 | 100 % | 40 % |
| dokumente | 1 | 1 | 1 | 100 % | 100 % |

Verbotene Verbindungen: 0 von 6. Aussagen in Mails ohne Aussage: 0 (geprüft 4 Mails).
- übersehen, vorgaenge: ['g1', 'g2']
- übersehen, vorgaenge: ['g1', 'g3']
- übersehen, vorgaenge: ['g2', 'g4']
- übersehen, vorgaenge: ['g3', 'g4']
- übersehen, aussagen: ('g2', 'erledigt', 'here are the proofs')
- zusätzlich, aussagen: ('b4', 'zusage', 'das mache ich gern.')
- zusätzlich, aussagen: ('g3', 'entscheidung', 'Go ahead with the print run.')
- zusätzlich, aussagen: ('m2', 'widerruf', 'leider verzögert sich Ihre Bestellung AB-90412.')
- übersehen, widersprueche: ('m3', 'm4')
- zusätzlich, widersprueche: ('b1', 'b7')
- zusätzlich, offen: ('b2', 'bitte')
- zusätzlich, offen: ('b4', 'zusage')
- zusätzlich, offen: ('g1', 'zusage')

### Was daraus folgte

| Befund | Ursache | Änderung |
|---|---|---|
| MP-3307 nicht als Kennzeichen erkannt, dadurch ein Vorgang zerrissen | Ausschlussliste hielt „MP…“ für eine Bezeichnung wie MP3 | Ausschluss auf Normen beschränkt |
| „vereinbart waren 2.150 EUR“ nicht als Gegenangabe gemeldet | Das Wertepaar war an anderer Stelle schon gemeldet | Unterdrückt wird nur noch innerhalb derselben Mail |
| „Das mache ich gern“ blieb offen | Der Satz nennt die Sache nicht | übernimmt die Sache aus der übrigen Zusage |

Damit ist dieser Bestand verbraucht. Die folgenden Zahlen zeigen nur, dass die Änderungen wirken.

## Nach der Änderung

### Entwicklungsbestand

| Art | erwartet | gefunden | davon richtig | Trefferquote | Präzision |
|---|---|---|---|---|---|
| vorgaenge | 42 | 42 | 42 | 100 % | 100 % |
| aussagen | 15 | 15 | 15 | 100 % | 100 % |
| widersprueche | 3 | 3 | 3 | 100 % | 100 % |
| offen | 3 | 3 | 3 | 100 % | 100 % |
| dokumente | 3 | 3 | 3 | 100 % | 100 % |

Verbotene Verbindungen: 0 von 7. Aussagen in Mails ohne Aussage: 0 (geprüft 6 Mails).

### Zurückgehaltener Bestand, zweite Auswertung

| Art | erwartet | gefunden | davon richtig | Trefferquote | Präzision |
|---|---|---|---|---|---|
| vorgaenge | 31 | 31 | 31 | 100 % | 100 % |
| aussagen | 14 | 17 | 14 | 100 % | 82 % |
| widersprueche | 3 | 4 | 3 | 100 % | 75 % |
| offen | 2 | 3 | 2 | 100 % | 67 % |
| dokumente | 1 | 1 | 1 | 100 % | 100 % |

Verbotene Verbindungen: 0 von 6. Aussagen in Mails ohne Aussage: 0 (geprüft 4 Mails).
- zusätzlich, aussagen: ('b4', 'zusage', 'das mache ich gern.')
- zusätzlich, aussagen: ('g3', 'entscheidung', 'Go ahead with the print run.')
- zusätzlich, aussagen: ('m2', 'widerruf', 'leider verzögert sich Ihre Bestellung AB-90412.')
- zusätzlich, widersprueche: ('b1', 'b7')
- zusätzlich, offen: ('b2', 'bitte')

Zwei Punkte bleiben bewusst so: Die Aufforderung des Bauamts gilt als offen, weil im Bestand keine Mail steht, mit der der Nachweis eingereicht wurde. Und die geänderte Gaubenbreite zwischen zwei Planfassungen wird gemeldet, obwohl sie in den Erwartungen fehlt; das ist eher eine Lücke der Erwartung.
