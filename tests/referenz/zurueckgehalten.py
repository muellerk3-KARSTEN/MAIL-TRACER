"""Zurückgehaltener Referenzbestand. Festgelegt vor der Umsetzung, ausgeführt erst nach Abschluss der Entwicklung."""
ICH = "Tobias Rehm <t.rehm@rehm-atelier.example>"
WEISS, AMT, KOCH, BANK = "Carla Weiß <c.weiss@moebel-weiss.example>", "Bauamt Musterstadt <bauamt@musterstadt.example>", "Ingrid Koch <koch@koch-statik.example>", "Kundenbetreuung <kontakt@regiobank.example>"
MILLER, JONES, GOMEZ, WEISS2 = "Grace Miller <grace@millerprints.example>", "Accounts <accounts@millerprints.example>", "Javier Gómez <jgomez@imprenta-sol.example>", "Carla Weiß <carla.weiss@chor.example>"
P1 = "Plan Dachausbau Atelier\nMaßstab 1:50\nDie Gaube ist 2,40 m breit und liegt auf der Nordseite.\nDie Dämmung besteht aus Holzfaser mit 200 mm Stärke.\nDer Zugang erfolgt über eine Raumspartreppe.\nRettungsweg ist das Fenster zur Straße."
P2 = P1.replace("2,40 m breit", "1,90 m breit").replace("Nordseite", "Ostseite")
MAILS = {
 # Bauantrag: Behörde, Statikerin, drei Gespräche
 "b1": (ICH, [AMT], "2024-02-05", "Antrag Gaube", "Sehr geehrte Damen und Herren,\n\nhiermit reiche ich meinen Bauantrag für eine Dachgaube ein. Der Plan liegt bei.\n\nMit freundlichen Grüßen\nTobias Rehm", None, [("Plan.pdf", P1)]),
 "b2": (AMT, [ICH], "2024-02-19", "Eingangsbestätigung", "Sehr geehrter Herr Rehm,\n\nIhr Antrag ist eingegangen und wird unter dem Aktenzeichen BA-2024-0386 geführt. Reichen Sie uns bitte den Standsicherheitsnachweis bis spätestens 15.03.2024 nach.\n\nIm Auftrag\nBauamt", None, []),
 "b3": (ICH, [KOCH], "2024-02-20", "Statik für meine Gaube", "Liebe Frau Koch,\n\nkönnten Sie mir bitte einen Nachweis für das Verfahren BA-2024-0386 erstellen?\n\nBeste Grüße\nTobias Rehm", None, []),
 "b4": (KOCH, [ICH], "2024-02-22", "AW: Statik für meine Gaube", "Lieber Herr Rehm,\n\ndas mache ich gern. Sie bekommen die Berechnung von mir bis zum 08.03.2024. Mein Honorar beträgt 780,00 EUR.\n\nBeste Grüße\nIngrid Koch", "b3", []),
 "b5": (KOCH, [ICH], "2024-03-07", "Berechnung fertig", "Lieber Herr Rehm,\n\nim Anhang die fertige Berechnung zu BA-2024-0386.\n\nBeste Grüße\nIngrid Koch", None, [("Statik.pdf", "Standsicherheitsnachweis\nBauvorhaben BA-2024-0386\nSparren 80/180, Nachweis erfüllt.")]),
 "b6": (AMT, [ICH], "2024-04-11", "Bescheid", "Sehr geehrter Herr Rehm,\n\nIhr Vorhaben BA-2024-0386 wird genehmigt.\n\nIm Auftrag\nBauamt", None, []),
 "b7": (ICH, [AMT], "2024-06-01", "Geänderter Plan", "Sehr geehrte Damen und Herren,\n\nzum Aktenzeichen BA-2024-0386 sende ich Ihnen die geänderte Zeichnung.\n\nMit freundlichen Grüßen\nTobias Rehm", None, [("Plan_neu.pdf", P2)]),
 # Tischbestellung: Lieferzusage, Verschiebung, Preisabweichung
 "m1": (WEISS, [ICH], "2024-05-02", "Auftragsbestätigung", "Guten Tag Herr Rehm,\n\nvielen Dank für Ihren Auftrag Nr. AB-90412. Der Kaufpreis beträgt 2.150,00 EUR. Wir liefern den Tisch am 14.06.2024.\n\nFreundliche Grüße\nCarla Weiß", None, []),
 "m2": (WEISS, [ICH], "2024-06-10", "Liefertermin", "Guten Tag Herr Rehm,\n\nleider verzögert sich Ihre Bestellung AB-90412. Der Termin am 14.06.2024 entfällt.\n\nFreundliche Grüße\nCarla Weiß", None, []),
 "m3": (WEISS, [ICH], "2024-07-01", "Rechnung", "Guten Tag Herr Rehm,\n\nfür AB-90412 stellen wir Ihnen den Kaufpreis von 2.290,00 EUR in Rechnung. Bitte überweisen Sie den Betrag bis zum 15.07.2024.\n\nFreundliche Grüße\nCarla Weiß", None, []),
 "m4": (ICH, [WEISS], "2024-07-03", "Re: Rechnung", "Guten Tag Frau Weiß,\n\nvereinbart waren 2.150,00 EUR. Wie kommt der höhere Betrag zustande?\n\nFreundliche Grüße\nTobias Rehm", "m3", []),
 # Drucke: Englisch, zwei Absender derselben Firma
 "g1": (MILLER, [ICH], "2025-01-14", "Print order", "Hi Tobias,\n\nyour order number is MP-3307. I'll send you the proofs next week.\n\nCheers\nGrace", None, []),
 "g2": (MILLER, [ICH], "2025-01-22", "Proofs", "Hi Tobias,\n\nhere are the proofs for MP-3307. Let me know by January 31, 2025 whether we can print.\n\nCheers\nGrace", None, [("proofs.pdf", "Proof sheet MP-3307\nPaper cotton rag 310 gsm\nEdition of 25")]),
 "g3": (ICH, [MILLER], "2025-01-25", "Re: Proofs", "Hi Grace,\n\nlooks great, approved. Go ahead with the print run.\n\nBest\nTobias", "g2", []),
 "g4": (JONES, [ICH], "2025-02-10", "Your invoice", "Dear customer,\n\nplease settle invoice no. 55120 for order MP-3307 within 14 days. Total: USD 640.00.\n\nMiller Prints Accounts", None, []),
 # Spanische Druckerei: Absage
 "e1": (GOMEZ, [ICH], "2025-03-03", "Presupuesto", "Estimado Tobias:\n\nle adjunto el presupuesto PR-2025-88. Mantenemos el precio hasta el 31 de marzo de 2025.\n\nAtentamente\nJavier Gómez", None, [("presupuesto.pdf", "Presupuesto PR-2025-88\n500 catálogos\nTotal 1.120,00 EUR")]),
 "e2": (GOMEZ, [ICH], "2025-03-20", "Cambio", "Estimado Tobias:\n\nlamentablemente tenemos que retirar la oferta PR-2025-88.\n\nAtentamente\nJavier Gómez", None, []),
 # Fallen
 "c1": (WEISS2, [ICH], "2024-06-11", "Probe am Freitag", "Lieber Tobias,\n\nam Freitag singen wir Brahms. Bringst du Noten mit?\n\nCarla", None, []),
 "r1": (BANK, [ICH], "2024-07-02", "Rechnung", "Sehr geehrter Herr Rehm,\n\nder Kontoauszug steht im Postfach bereit.\n\nIhre Regiobank", None, []),
 "r2": (BANK, [ICH], "2024-10-02", "Kontoauszug", "Sehr geehrter Herr Rehm,\n\nder Kontoauszug steht im Postfach bereit.\n\nIhre Regiobank", None, []),
 "x1": (KOCH, [ICH], "2024-11-05", "Vortrag", "Lieber Herr Rehm,\n\nman sagt, dass Holzbauten länger halten werden als Beton. Darüber spreche ich am 20.11.2024.\n\nBeste Grüße\nIngrid Koch", None, []),
}
RUNDMAIL = set()
ERWARTET = {
 "vorgaenge": [{"b1", "b2", "b3", "b4", "b5", "b6", "b7"}, {"m1", "m2", "m3", "m4"}, {"g1", "g2", "g3", "g4"}, {"e1", "e2"}],
 "nie": [("m1", "c1"), ("m3", "r1"), ("r1", "r2"), ("b4", "x1"), ("g1", "e1"), ("b2", "m1")],
 "aussagen": [("b2", "bitte", "Reichen Sie uns bitte"), ("b3", "bitte", "könnten Sie mir bitte"), ("b4", "zusage", "Sie bekommen die Berechnung"), ("b5", "erledigt", "im Anhang die fertige"), ("b6", "entscheidung", "wird genehmigt"), ("m1", "zusage", "liefern den Tisch"), ("m2", "widerruf", "entfällt"), ("m3", "bitte", "überweisen Sie den Betrag"),
              ("g1", "zusage", "I'll send you the proofs"), ("g2", "bitte", "Let me know by"), ("g2", "erledigt", "here are the proofs"), ("g3", "entscheidung", "approved"), ("g4", "bitte", "please settle"), ("e2", "widerruf", "retirar la oferta")],
 "keine_aussage": ["c1", "r1", "r2", "x1"],
 "widersprueche": [("m1", "m2"), ("m1", "m3"), ("m3", "m4")],
 "offen": [("m3", "bitte"), ("g4", "bitte")],
 "dokumente": [("b1", "b7", "fassung")],
}
