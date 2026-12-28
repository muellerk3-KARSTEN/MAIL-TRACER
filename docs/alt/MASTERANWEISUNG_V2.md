# MASTER-ANWEISUNG V2 – MailTrace
## Entwicklung eines vollständigen E-Mail-Clients mit Recherche- und Wissensengine

### 1. Ausgangslage und Ziel

Entwickle als verantwortlicher Coding-Agent eine eigenständige, alltagstaugliche E-Mail-Anwendung für Windows 10 und 11. Der Nutzer arbeitet bisher mit Outlook, Thunderbird und Gmail. Die vertraute Übersicht klassischer Desktop-Mailprogramme ist erwünscht; deren Such-, Analyse- und Zusammenhangsfunktionen reichen jedoch nicht aus. Gmail soll als Maildienst nutzbar bleiben, ohne dessen Bedienungsphilosophie übernehmen zu müssen.

MailTrace soll als primäres E-Mail-Programm zum Empfangen, Lesen, Schreiben, Senden und Organisieren dienen und gleichzeitig den gesamten Nachrichtenbestand als persönlichen Wissensraum erschließen. Es soll Sachverhalte, Themen, Beziehungen, Ereignisse, Dokumente, Verpflichtungen und bislang unbekannte Zusammenhänge erkennen. Der Nutzer soll auch Informationen entdecken können, nach denen er noch nicht gesucht hat. Der Arbeitsname ist vorläufig.

### 2. Recherche, Architektur und Projektorganisation

Prüfe Outlook, Thunderbird, Gmail, eM Client, Mailbird, Mailspring, MailStore Home, ePADD, MailXaminer, BitSpool, Relativity, msgvault, Fabric und Gajaro anhand aktueller öffentlicher Dokumentation. Suche weitere geeignete Vorbilder und Open-Source-Bausteine. Erstelle eine belegte Funktionsmatrix für Mailbetrieb, Suche, Analyse, Datenschutz und Anpassbarkeit. Unterscheide dokumentierte, selbst getestete und nicht überprüfbare Fähigkeiten. Behaupte keine unbelegten Alleinstellungsmerkmale. Prüfe Lizenzen und übernimm keine proprietären Implementierungen.

Lege ein eigenständiges Projekt an oder prüfe einen bereits vorhandenen MailTrace-Bestand vor Änderungen. Untersuche autorisiert zugängliche Projekte zur lokalen Wissenssuche, OCR und IncidentTrace auf wiederverwendbare Komponenten, ohne sie zu verändern. Führe MailTrace im Software-Atlas, sofern zugänglich. Dokumentiere Entscheidungen, Arbeitsschritte, Tests und Versionsstände im Logbuch.

Prüfe Tauri oder eine geeignete alternative Desktop-Architektur, SQLite mit FTS5, lokale Volltext-, Vektor- und Graphindizes. Begründe die Wahl anhand von Sicherheit, Wartbarkeit, Ressourcenbedarf, Synchronisationsfähigkeit und Importqualität. Trenne Mailtransport, lokalen Datenbestand, Indexierung, Analyse, optionale KI und Oberfläche durch dokumentierte Schnittstellen. Eine externe Graphdatenbank ist keine Voraussetzung. Die Analyse darf die normale Mailbedienung nicht blockieren. Stelle eine installierbare und möglichst portable Variante bereit.

### 3. Vollständiger E-Mail-Client und Konten

Implementiere mehrere Konten mit separaten Identitäten, einheitlichem Posteingang und kontospezifischen Ansichten. Unterstütze insbesondere Gmail sowie generische IMAP-/SMTP-Konten. Prüfe für Gmail OAuth 2.0 mit IMAP/SMTP oder Gmail API und für Outlook.com/Microsoft 365 die tatsächlich zulässigen OAuth- beziehungsweise Graph-Schnittstellen. Verifiziere aktuelle Anbieteranforderungen, Berechtigungen, App-Registrierung und etwaige Freigaben. Kein Umgehen von Authentifizierung oder Unternehmensrichtlinien. Zugangsdaten und Token gehören in den Betriebssystem-Tresor; keine Client-Geheimnisse im Repository.

Ermögliche Empfangen, Schreiben, Senden, Antworten, Allen antworten, Weiterleiten, Entwürfe mit automatischer Sicherung, Postausgang, gesendete Nachrichten, Anhänge, CC/BCC, Signaturen, Kontaktvorschläge, Klartext und sicheres HTML. Ergänze Lesestatus, Markierungen, Prioritäten, Ordner, Archiv, Papierkorb, Spam, Kategorien, Regeln, Mehrfachauswahl und konfigurierbare Benachrichtigungen. Biete lokale Kontakte und Gruppen. Kalenderintegration ist keine Voraussetzung. Unterstütze Tastenkürzel, einen eigenen Verfassen-Bereich und eine Warnung bei fehlenden angekündigten Anhängen oder versehentlich falscher Absenderidentität.

Bilde Gmail-Labels und Mehrfachzuordnungen korrekt ab, ohne Gmail-Nachrichten durch mehrere Ordner zu vervielfachen. Erhalte kontospezifische Eigenschaften. Implementiere initiale und inkrementelle Synchronisation, Hintergrundabruf, Wiederverbindung, Fortschritt, Offline-Lesen und Entwürfe, Konfliktbehandlung, Wiederaufnahme und nachvollziehbare Fehlerzustände. Sendevorgänge erhalten eindeutige Zustände; bei unklarer Serverbestätigung keine blinde Wiederholung mit Doppelversand. Zeige ausstehende Aktionen transparent an. Der Nutzer muss entscheiden können, wann eine offline erstellte Nachricht versendet wird.

Erlaube bewusst ausgelöste Standardaktionen am Server einschließlich Verschieben, Archivieren und Löschen mit klarer Anzeige der Auswirkungen, Schutz vor unbeabsichtigten Massenaktionen und Rückgängig-Funktion, soweit technisch möglich. Keine automatische Löschung, kein automatischer Versand und keine serverseitigen Änderungen durch die Analyse-Engine. Teste zunächst mit lokalen Testservern und synthetischen Konten. Reale Testkonten nur bei ausdrücklicher Autorisierung. Falls produktive OAuth-Freigaben fehlen, implementiere die unabhängigen Teile und kennzeichne die Integration als nicht live verifiziert.

### 4. Historischer Import und Datenhaltung

Unterstütze EML, MBOX, Maildir, Thunderbird-Bestände sowie MSG und PST, soweit zuverlässige lizenzkonforme Parser verfügbar sind. Biete Drag-and-drop, mehrere Quellen, Unterordner, inkrementellen Import, Unterbrechung und Wiederaufnahme. Erhalte importierte Originalnachrichten unverändert. Speichere Herkunft, Importzeit, Hashwerte, Ordner beziehungsweise Labels, Header, Anhänge und Fundstellen. Fasse Duplikate logisch zusammen, bewahre aber sämtliche Herkunftsbezüge. Ein Importfehler darf den übrigen Bestand nicht unbrauchbar machen.

Unterscheide aktive synchronisierte Postfächer von lokalen historischen Archiven. Ein historischer Import darf keine Nachrichten in ein Live-Konto hochladen. Der Nutzer kann beide gemeinsam durchsuchen oder getrennt betrachten. Nicht unterstützte Formate und unvollständig importierte Inhalte sind sichtbar zu kennzeichnen.

### 5. Professionelle Suchzentrale

Entwickle die Suche als eigenständige Kernfunktion, nicht als einfaches Suchfeld. Implementiere eine Schnellsuche, eine grafische erweiterte Suche, einen dokumentierten Abfrageeditor und eine optionale semantische Suche. Grafische und textuelle Abfragen sollen, soweit dieselbe Abfrage darstellbar ist, verlustfrei ineinander überführbar sein. Ungültige Abfragen erhalten verständliche Fehlermeldungen.

Unterstütze exakte Wortfolgen, Teilwort- und Präfixsuche, Wortabstände, Ausschlüsse, AND/OR/NOT, verschachtelte Gruppen, Datums- und Zahlenbereiche, optionale Tippfehlertoleranz und sprachgerechte Normalisierung. Prüfe deutsche Umlaute, ß, Wortformen und zusammengesetzte Wörter sowie englische Texte. Exakte Suche bleibt von toleranter und semantischer Suche getrennt.

Biete kombinierbare Filter für Konto, Quelle, Ordner, Label, Absender, Empfänger, CC/BCC soweit vorhanden, Domain, Richtung, Betreff, eigenen Nachrichtentext, Zitate, Signaturen, Sende-, Empfangs- und Ereignisdatum, Anhangstyp, Dateiname, Anhanginhalt, Nachrichtengröße, Lesestatus, Markierung, Person, Firma, Thema, Vorgang, erkannte Referenz, Betrag, Frist, Verpflichtung und Belegstatus. Unbekannte oder nicht indexierte Werte müssen von negativen Treffern unterscheidbar bleiben. BCC darf nur angezeigt werden, wenn die Information tatsächlich vorliegt.

Implementiere dynamische Facetten mit Trefferzahlen, Filterchips, Suche innerhalb von Ergebnissen, sortierbare Spalten, Trefferhervorhebung im Original, Vorschau, Suchverlauf, Favoriten, gespeicherte Abfragen und intelligente virtuelle Ordner. Zeige, warum eine Nachricht gefunden wurde. Ermögliche das Umschalten zwischen einzelnen Nachrichten, Konversationen, Vorgängen und Dokumenten als Ergebniseinheit. Virtuelle Ordner dürfen keine physische Verschiebung auslösen.

Prüfe unter anderem folgende Abfragen: Nachrichten einer Firma in zwei Konten innerhalb eines Zeitraums, aber ohne Newsletter; PDFs mit einer Vertragsnummer, obwohl der Betreff anders lautet; alle Erwähnungen eines Betrags in Nachrichten und Anhängen; gesendete Fragen ohne erkennbare Antwort im vorhandenen Bestand; alle nach einer Zusage gefundenen Nachrichten zum selben Vorgang. Erkläre Abfragelogik und Einschränkungen. Indexierung und Suche müssen auch ohne KI verwendbar sein.

### 6. Analyse- und Wissensengine

Implementiere Konversationsrekonstruktion anhand von Message-ID, In-Reply-To, References, Zitaten, Weiterleitungen und Inhalt. Trenne eigenen Nachrichtentext von Signaturen und zitiertem Alttext. Erkenne Vorgänge über unterschiedliche Betreffzeilen, Postfächer, Absender und Jahre hinweg. Berücksichtige exakte Referenzen, Entitäten, zeitliche Nähe und semantische Ähnlichkeit als getrennte Indizien. Vermeide falsche Zusammenführungen durch häufige Namen oder generische Begriffe.

Erkenne Personen, Firmen, Abteilungen, Adressen, Vertrags-, Rechnungs-, Kunden-, Ticket- und Vorgangsnummern, Beträge, Daten und Fristen. Unterscheide gesicherte Identitäten von möglichen Aliasen. Bilde Themen, Unterthemen und Themenentwicklungen; erlaube Mehrfachzuordnungen. Erzeuge einen Wissensgraphen mit typisierten Beziehungen zwischen Nachrichten, Personen, Organisationen, Dokumenten, Themen, Referenzen und Ereignissen.

Rekonstruiere Chronologien mit getrenntem Versand-, Empfangs- und Ereignisdatum, Zeitzonen, ungenauen und widersprüchlichen Zeitangaben. Extrahiere Zusagen, Entscheidungen, Fragen, Fristen, Verantwortlichkeiten, Widerrufe, Änderungen und mögliche Widersprüche. Zeige offene Angelegenheiten und mögliche Lücken, etwa zitierte, aber fehlende Nachrichten oder erwähnte Anhänge. Fehlende Nachrichten beweisen keine ausgebliebene Handlung.

Analysiere Dokumente mit lokaler Textextraktion aus PDF und Office-Dateien, OCR für Bilder und Scans, Hashvergleich, Ähnlichkeitssuche und Versionsvergleich. Kennzeichne unlesbare oder verschlüsselte Anhänge. Implementiere einen Explorationsmodus, der selbstständig neue, begründete Beziehungen vorschlägt, und eine historische Zustandsrekonstruktion zu einem gewählten Stichtag, die damaliges Wissen von späteren Erkenntnissen trennt.

Verbinde den täglichen Mailbetrieb mit der Wissensengine: Zeige beim Lesen einer Nachricht frühere Korrespondenz zum selben Vorgang, relevante Dokumente, beteiligte Personen, mögliche Referenzen, offene Fragen und gegebenenfalls widersprüchliche Aussagen. Erkenne neue Nachrichten als mögliche Fortsetzung älterer Vorgänge. Beim Verfassen darf der Nutzer passende frühere Quellen einsehen und bewusst übernehmen. Keine automatisch eingefügten oder versendeten Inhalte.

### 7. Nachweislogik und optionale lokale KI

Baue einen deterministischen Kern, der unabhängig von Sprachmodellen nutzbar bleibt. Ergänze optionale lokale Embedding- und Sprachmodelle für semantische Suche, Zusammenfassungen und natürliche Fragen mit überprüfbaren Quellen. Prüfe Hardware, mehrsprachige Modelle und CPU-Betrieb. Modell-Downloads separat autorisieren; keine obligatorischen Cloud-APIs.

Jede abgeleitete Aussage und Beziehung erhält Quellen-ID, konkrete Textstelle, Herkunft, Methode, Begründung und Status: belegt, plausibler Hinweis, unklar, vom Nutzer bestätigt oder verworfen. Unterscheide Aussagen eines Absenders von verifizierten Ergebnissen. Numerische Konfidenzen dürfen keine unbelegte Sicherheit vortäuschen. Nutzer können Beziehungen korrigieren, Vorgänge aufteilen oder zusammenführen. Korrekturen bleiben bei Neuindexierung erhalten. Modellversionen und Analyseläufe sind nachvollziehbar. KI-Ausgaben gelten als Vorschläge, niemals als selbstständige Handlungsanweisung.

### 8. Eigenständiges Look and Feel und Arbeitsflächen

Entwickle ein hochwertiges, ruhiges Desktop-App-Design mit eigener visueller Identität. Verwende die vertraute Logik klassischer Desktop-Mailprogramme, ohne Outlook oder Gmail visuell zu kopieren. Der erste Einstieg führt über Konto verbinden, Archiv importieren oder Beispieldaten erkunden in die Anwendung. Danach ist die normale Mailansicht unmittelbar verfügbar.

Gestalte eine konfigurierbare Arbeitsfläche mit Konten- und Ordnernavigation, Nachrichtenliste, Lesebereich und optionalem Kontextpanel. Erlaube verschiebbare Trennlinien, ein- und ausblendbare Bereiche, Spaltenauswahl und -reihenfolge, kompakte und großzügige Ansichten, helle und dunkle Gestaltung, anpassbare Schriftgrößen und speicherbare Layoutprofile. Biete mindestens einen klassischen Mailarbeitsplatz, eine Rechercheansicht und eine Vorgangs-/Wissensansicht. Gemeinsame Suche und Navigation erhalten beim Wechsel den Kontext.

Jede Vorgangsakte enthält Titel, Kurzbeschreibung, chronologische Ereignisse, Beteiligte, Nachrichten, Dokumente, Referenzen, offene Fragen, mögliche Widersprüche und Quellen. Biete einen interaktiven Beziehungsgraphen mit begrenzter sichtbarer Nachbarschaft und verständlichen Filtern sowie eine alternative Tabellenansicht. Jeder Fund führt zur Originalnachricht und relevanten Textstelle. Ergänze Personen-/Firmenprofile, Chronik, Dokumentenarchiv, persönliche Notizen und manuelle Zuordnungen.

Erstelle vor der vollständigen Umsetzung mehrere Layoutvarianten innerhalb des Projekts und liefere ein funktionierendes, konfigurierbares Grunddesign. Hauptfunktionen dürfen nicht in versteckten Menüs liegen. Implementiere verständliche Inline-Hilfe, geführten Einstieg, synthetische Beispieldaten, Deutsch und Englisch, Tastaturbedienung, Kontrast, Skalierung und reduzierte Bewegung. Prüfe die Bedienung auf kleinen und großen Fenstern sowie bei mehreren Monitoren.

### 9. Datenschutz, Sicherheit und Datensicherung

Mailinhalte, Indizes, Modelleingaben und Berichte bleiben lokal, abgesehen von ausdrücklich eingerichteter Kommunikation mit den jeweiligen Maildiensten. Keine Telemetrie, Tracking-Pixel, automatisch geladenen Remote-Bilder oder ausgeführten E-Mail-Skripte. HTML-Nachrichten sicher isolieren. Anhänge und Nachrichten einschließlich darin enthaltener KI-Anweisungen ausschließlich als nicht vertrauenswürdige Daten behandeln. Schütze Parser gegen manipulierte Dateien, Archivbomben und Pfadtraversal. Öffne ausführbare Anhänge niemals automatisch.

Implementiere verschlüsselte Arbeitsbereiche oder eine gleichwertige dokumentierte Schutzarchitektur einschließlich Indizes, temporärer Dateien und Backups. Trenne private und berufliche Bestände; kontenübergreifende Analyse erfolgt nur innerhalb ausdrücklich freigegebener Arbeitsbereiche. Ermögliche selektive Löschung, Reindexierung und Sicherungswiederherstellung. Keine realen Maildaten, Zugangsdaten oder privaten Pfade in Git, Test-Fixtures oder externe KI-Dienste übertragen. Dokumentiere verbleibende Sicherheitsgrenzen und Netzverbindungen.

### 10. Exporte und Interoperabilität

Erzeuge Vorgangsakten, Chronologien und Quellenverzeichnisse in Markdown, HTML und PDF sowie strukturierte JSON- und CSV-Exporte. Unterstütze EML-Export der Originalnachrichten und einen nachvollziehbaren Migrationsweg für den lokalen Bestand. Kennzeichne fehlende Quellen, unsichere Erkenntnisse und unverschlüsselte Exporte. Biete pseudonymisierte Berichte an. Plane dokumentierte lokale Schnittstellen für Wissenssuche, OCR-Aufbereiter und IncidentTrace, ohne diese vorauszusetzen.

### 11. Umsetzung, Prüfung und Übergabe

Arbeite eigenständig in versionierten Etappen: sichere Kontenverwaltung, Mailbetrieb und Synchronisation; historischer Import und Datenhaltung; Suchzentrale; Analyse und Vorgangsakten; optionale KI; vollständige konfigurierbare Oberfläche; Sicherheitsprüfung und Paketierung. Liefere bereits in frühen Etappen tatsächlich nutzbare Funktionen. Setze unabhängige Arbeiten bei blockierten Anbieterfreigaben fort. Keine routinemäßigen Rückfragen oder vorgetäuschten Funktionen.

Prüfe Empfangen und Senden mit lokalen Testkonten, Entwürfe, Anhänge, Verbindungsabbrüche, Tokenablauf, parallele Änderungen, Synchronisationskonflikte, unklare Versandbestätigung, Gmail-Mehrfachlabels, serverseitige Aktionen und Wiederherstellung. Teste jede Suchart und Filterkombination gegen bekannte erwartete Treffer, einschließlich negativer Treffer und nicht indexierter Inhalte. Erstelle synthetische mehrsprachige Bestände mit fehlenden Originalen, wechselnden Betreffzeilen, gleichnamigen Personen, widersprüchlichen Zusagen, Dokumentversionen und mehreren Postfächern. Prüfe falsche Verknüpfungen, übersehene Beziehungen, Datumsfehler, fehlerhafte Anhänge, Wiederaufnahme, Quellenbelege, manuelle Korrekturen und Offline-Funktion.

Miss Präzision und Trefferquote der Analyse gegen manuell festgelegte Referenzfälle nach Beziehungstyp. Teste mit 1.000, 10.000 und 100.000 synthetischen Nachrichten. Protokolliere Hardware, Import- und Indexierungsdauer, Suchlatenzen, RAM, Indexgröße und Reaktionsfähigkeit während laufender Analyse. Prüfe sämtliche Hauptwege in der tatsächlichen Oberfläche, Layoutprofile nach Neustart und Fehlerzustände. Korrigiere erkannte Fehler und wiederhole betroffene Tests. Keine behaupteten Testerfolge ohne Ausführung.

Liefere Quellcode, reproduzierbare Builds, Installations- beziehungsweise Portable-Paket, Benutzerhandbuch, Architektur- und Datenmodelldokumentation, Suchsyntax-Referenz, Kontoeinrichtungsanleitung, Lizenzübersicht, Funktionsmatrix, Testprotokoll und Logbuch. Unterscheide implementierte, getestete, nicht live verifizierte und fehlende Fähigkeiten. Die Abnahme erfordert einen nutzbaren Mailclient, eine nachweislich funktionierende differenzierte Suche, belegbare Vorgangsanalysen und eine individuell konfigurierbare Oberfläche; offene Anbieterfreigaben sind separat auszuweisen.

Beginne mit der Markt- und Bestandsprüfung, lege die Architektur fest und implementiere anschließend die vollständige Anwendung gemäß dieser Anweisung.
