"""Referenzbestand Entwicklung. Festgelegt vor der Umsetzung."""
ICH = "Anna Berg <anna.berg@post.example>"
KRAUSE, LIND, FALK, OTT = "Jonas Krause <j.krause@nordlicht-vers.example>", "Petra Lind <lind@hausverwaltung-lind.example>", "Michael Schmidt <m.schmidt@dachbau-falk.example>", "Dr. Heike Ott <ott@gutachten-ott.example>"
SCHMIDT2, CARTER, HALE, RUIZ = "Michael Schmidt <michael.schmidt@tennis-ost.example>", "Olivia Carter <olivia.carter@brightfield.example>", "Sam Hale <s.hale@brightfield.example>", "Lucía Ruiz <l.ruiz@casa-azul.example>"
STROM, NEWS = "Stadtwerke Kundenservice <service@stadtwerke-nord.example>", "Gartenwelt <news@gartenwelt.example>"
V1 = "Wartungsvertrag Entwurf\nVertragsnummer WV-88/2031\nDer Auftragnehmer wartet die Heizungsanlage zweimal im Jahr.\nDie jährliche Pauschale beträgt 1.250,00 EUR.\nDie Kündigungsfrist beträgt drei Monate zum Jahresende.\nErsatzteile werden gesondert berechnet und vorher angekündigt.\nGerichtsstand ist der Sitz des Auftraggebers."
V2 = V1.replace("Entwurf", "Endfassung").replace("1.250,00", "1.390,00").replace("drei Monate", "sechs Monate")
GUTACHTEN = "Gutachten zum Sturmschaden\nObjekt Lindenweg 4\nFestgestellt wurden 38 gelöste Ziegel auf der Westseite.\nDie Ursache ist der Sturm vom 23.11.2024.\nDie Reparaturkosten von 4.870,00 EUR sind angemessen."
AGB = "Allgemeine Hinweise zur Datenverarbeitung\nWir verarbeiten Ihre Daten nach den gesetzlichen Vorschriften.\nAuskunft erhalten Sie jederzeit auf Anfrage."

# id: (von, an, Datum, Betreff, Text, Antwort auf, [(Dateiname, Text)])
MAILS = {
 # Vorgang Sturmschaden: drei Gespräche, vier Absender, wechselnde Betreffe
 "s1": (LIND, [ICH], "2024-11-25", "Ziegel im Hof", "Liebe Frau Berg,\n\nnach dem Sturm liegen mehrere Ziegel im Hof. Das betrifft Ihre Wohngebäudeversicherung, Vertrag Nr. VN-2024/1187. Bitte melden Sie den Schaden bis zum 29.11.2024.\n\nHerzliche Grüße\nPetra Lind", None, []),
 "s2": (ICH, [KRAUSE], "2024-11-26", "Schadensmeldung", "Guten Tag Herr Krause,\n\nzu meinem Vertrag VN-2024/1187 melde ich einen Sturmschaden am Dach. Ich schicke Ihnen den Kostenvoranschlag bis Ende der Woche.\n\nViele Grüße\nAnna Berg", None, []),
 "s3": (KRAUSE, [ICH], "2024-11-27", "AW: Schadensmeldung", "Sehr geehrte Frau Berg,\n\nIhre Schadennummer lautet SC-440917. Wir übernehmen die Kosten vollständig. Die Gutachterin kommt am 03.12.2024.\n\nMit freundlichen Grüßen\nJonas Krause", "s2", []),
 "s4": (FALK, [ICH], "2024-11-29", "Angebot Dach", "Hallo Frau Berg,\n\nanbei unser Angebot Nr. DF-5521 über 4.870,00 €. Es gilt bis zum 20.12.2024.\n\nMfG\nMichael Schmidt\nDachbau Falk", None, [("Angebot.pdf", "Angebot Nr. DF-5521\nDachreparatur Lindenweg 4\nGesamtbetrag 4.870,00 EUR\nVersicherung VN-2024/1187")]),
 "s5": (ICH, [KRAUSE], "2024-11-29", "Kostenvoranschlag zu SC-440917", "Guten Tag Herr Krause,\n\nwie versprochen erhalten Sie anbei den Kostenvoranschlag.\n\nViele Grüße\nAnna Berg", None, [("Angebot.pdf", "Angebot Nr. DF-5521\nDachreparatur Lindenweg 4\nGesamtbetrag 4.870,00 EUR\nVersicherung VN-2024/1187")]),
 "s6": (OTT, [KRAUSE, ICH], "2024-12-05", "Gutachten Lindenweg 4", "Guten Tag,\n\nim Anhang finden Sie mein Gutachten zu SC-440917.\n\nFreundliche Grüße\nHeike Ott", None, [("Gutachten.pdf", GUTACHTEN)]),
 "s7": (KRAUSE, [ICH], "2024-12-12", "Ihr Schreiben", "Sehr geehrte Frau Berg,\n\nin der Sache SC-440917 können wir die Kosten nun doch nicht vollständig übernehmen. Wir haben entschieden, 4.370,00 EUR zu erstatten. Die Selbstbeteiligung von 500,00 EUR tragen Sie.\n\nMit freundlichen Grüßen\nJonas Krause", None, []),
 "s8": (ICH, [KRAUSE], "2024-12-13", "AW: Ihr Schreiben", "Guten Tag Herr Krause,\n\nam 27.11.2024 haben Sie die vollständige Übernahme zugesagt. Bitte nehmen Sie dazu Stellung.\n\nViele Grüße\nAnna Berg", "s7", []),
 "s9": (KRAUSE, [ICH], "2025-01-08", "Zahlung", "Sehr geehrte Frau Berg,\n\nwir haben heute 4.370,00 EUR zu SC-440917 auf Ihr Konto überwiesen.\n\nMit freundlichen Grüßen\nJonas Krause", None, []),
 # Vorgang Wartungsvertrag: Englisch, zwei Absender, zwei Fassungen, Rückzug
 "w1": (CARTER, [ICH], "2025-05-05", "Maintenance contract draft", "Hi Anna,\n\nplease find the draft attached. Please confirm the annual fee by May 15, 2025.\n\nBest regards\nOlivia Carter", None, [("Wartungsvertrag.docx", V1)]),
 "w2": (ICH, [CARTER], "2025-05-12", "Re: Maintenance contract draft", "Hi Olivia,\n\nthe fee of EUR 1,250.00 is fine for us. We will sign the contract by June 1, 2025.\n\nBest regards\nAnna Berg", "w1", []),
 "w3": (HALE, [ICH], "2025-05-28", "Final version", "Hi Anna,\n\nI am taking over from Olivia. Attached is the final version of contract no. WV-88/2031.\n\nBest regards\nSam Hale", None, [("Contract_final.docx", V2)]),
 "w4": (ICH, [HALE], "2025-06-03", "Signature", "Hi Sam,\n\nregarding WV-88/2031: we have to postpone the signature. The annual fee is now EUR 1,390.00, we agreed on EUR 1,250.00.\n\nBest regards\nAnna Berg", None, []),
 # Vorgang Ferienhaus: Spanisch, über zwei Gespräche mit Buchungsnummer
 "f1": (RUIZ, [ICH], "2025-05-20", "Reserva en agosto", "Hola Anna:\n\nLe confirmamos la reserva. Número de reserva: CA-7719. El importe es de 840,00 EUR. Le rogamos que pague antes del 1 de julio de 2025.\n\nUn saludo\nLucía Ruiz", None, []),
 "f2": (ICH, [RUIZ], "2025-06-28", "Pago CA-7719", "Hola Lucía:\n\nHe pagado hoy los 840,00 EUR.\n\nUn saludo\nAnna", None, []),
 "f3": (RUIZ, [ICH], "2025-07-30", "Llaves", "Hola Anna:\n\nLe enviaremos el código de la puerta el 8 de agosto de 2025 para su reserva CA-7719.\n\nUn saludo\nLucía Ruiz", None, []),
 # Fallen
 "t1": (SCHMIDT2, [ICH], "2025-06-02", "Turnier", "Hallo Anna,\n\nspielst du am 14.06.2025 mit?\n\nLG\nMichael", None, []),
 "k1": (STROM, [ICH], "2024-12-01", "Ihre Rechnung", "Sehr geehrte Frau Berg,\n\nIhre Rechnung Nr. R-100200 über 88,40 EUR liegt bei.\n\nKundennummer: 7788990", None, [("Hinweise.pdf", AGB)]),
 "k2": (STROM, [ICH], "2025-03-01", "Ihre Rechnung", "Sehr geehrte Frau Berg,\n\nIhre Rechnung Nr. R-100317 über 91,10 EUR liegt bei.\n\nKundennummer: 7788990", None, [("Hinweise.pdf", AGB)]),
 "n1": (NEWS, [ICH], "2025-06-05", "Rosen im Angebot", "Unsere Rosen ab 9,90 €. Wir versprechen Ihnen einen blühenden Sommer! Nur bis zum 30.06.2025.", None, []),
 "p1": (LIND, [ICH], "2025-06-25", "Schlüssel", "Liebe Frau Berg,\n\ndie Schlüssel liegen ab dem 02.07.2025 bereit.\n\nHerzliche Grüße\nPetra Lind", None, []),
 "h1": (LIND, [ICH], "2025-02-10", "Hausordnung", "Liebe Frau Berg,\n\nzur Information: Die Treppenhausreinigung findet mittwochs statt. Früher hieß es, wir werden donnerstags reinigen lassen.\n\nHerzliche Grüße\nPetra Lind", None, []),
}
RUNDMAIL = {"n1"}
ERWARTET = {
 "vorgaenge": [{"s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9"}, {"w1", "w2", "w3", "w4"}, {"f1", "f2", "f3"}],
 "nie": [("s4", "t1"), ("k1", "k2"), ("k1", "s9"), ("p1", "s1"), ("n1", "f1"), ("h1", "p1"), ("w2", "f1")],
 "aussagen": [("s1", "bitte", "melden Sie den Schaden"), ("s2", "zusage", "schicke Ihnen den Kostenvoranschlag"), ("s3", "zusage", "übernehmen die Kosten"), ("s5", "erledigt", "anbei den Kostenvoranschlag"), ("s7", "widerruf", "nun doch nicht"), ("s7", "entscheidung", "haben entschieden"),
              ("s8", "bitte", "nehmen Sie dazu Stellung"), ("s9", "erledigt", "überwiesen"), ("w1", "bitte", "confirm the annual fee"), ("w2", "zusage", "will sign the contract"), ("w4", "widerruf", "have to postpone"), ("f1", "bitte", "pague antes del"), ("f1", "entscheidung", "confirmamos la reserva"), ("f2", "erledigt", "He pagado"), ("f3", "zusage", "enviaremos el código")],
 "keine_aussage": ["t1", "n1", "p1", "h1", "k1", "k2"],
 "widersprueche": [("s3", "s7"), ("w1", "w3"), ("w2", "w4")],
 "offen": [("w2", "zusage"), ("f3", "zusage"), ("s8", "bitte")],
 "dokumente": [("s4", "s5", "gleich"), ("k1", "k2", "gleich"), ("w1", "w3", "fassung")],
}
