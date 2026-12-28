# MailTrace {FASSUNG}: Manual

MailTrace reads mail from your computer, makes it searchable down to the attachments and puts together what belongs together: matters, commitments, contradictions, open points. It changes nothing in the originals, sends nothing and connects to no server. **Sending and receiving will come at a later stage.** Until then Thunderbird remains your mail program.

## First start

**Windows 10 and 11**

1. Right-click the ZIP file and choose **Extract All**.
2. In the extracted folder double-click **MailTrace starten.bat**. If Windows says “Windows protected your PC”, click **More info** and **Run anyway**. The message appears because the program has no purchased signature.

**Linux** (64-bit, glibc 2.28 or later: Debian 10+, Ubuntu 20.04+, Mint 20+, Fedora 29+)

1. Unpack `MailTrace-{FASSUNG}-Linux.tar.gz`.
2. Run **mailtrace.sh** in the folder. **Menüeintrag anlegen.sh** adds MailTrace to the application menu. It works best with Chrome or Chromium in a window of its own; without either, your default browser opens.

Then click [[Mit Beispielmails ausprobieren]]. 16 invented mails show what the program can do. If something does not work, run **Selbsttest** in the same folder: it checks the computer with invented mails and names the problem.

![Start](bilder/01-einstieg.webp)

## Importing your own mail

**From Thunderbird**

1. Make sure Thunderbird keeps the mail on this computer: right-click the account, **Settings**, **Synchronization & Storage**, **Keep messages for this account on this computer**. Then **File**, **Offline**, **Download/Sync Now**. Without this step Thunderbird often has only the headers.
2. Preferably close Thunderbird so that it moves nothing during the import.
3. In MailTrace click [[Mails einlesen]] and tick the accounts you want. **Nothing is selected by default.** Then [[Weiter]].
4. Say whether the mail is private or work-related, choose a password, [[Anlegen und einlesen]]. The password cannot be reset.

You can read and search while the import is running. You can stop at any time; the next run continues at the same place. Later, [[Nach neuen Mails sehen]] fetches only what is new.

**From Outlook:** MailTrace reads PST, OST and MSG files if you point it to their folder. This is **experimental**: tested with sample files from others, not yet with a real mailbox. Damaged folders are reported and skipped, as are appointments and contacts. The mail is rebuilt in the process; the Outlook file remains the original.

**From Gmail:** in **Google Takeout** select only Gmail and download it. The ZIP file contains an MBOX file; point MailTrace to its folder. Labels are kept.

**Single files** (EML, MBOX) can be dragged into the window.

**Work mail** should only be imported once your employer has approved it. MailTrace then requires a password and a note of who approved it and when, and keeps the mail in a separate archive.

## Searching

Typing words is enough. MailTrace also looks for word forms and tells you below the search box which ones.

| Input | Finds |
|---|---|
| `contract` | contract, contracts; accents do not matter |
| `=contract` | exactly this word only |
| `contract~` | also with typos: one from 4 letters, two from 8 |
| `contract*` | everything that starts like this |
| `*contract*` | also inside a word, such as subcontractor |
| `"first of july"` | exactly this phrase |
| `notice NEAR/5 deadline` | both words, at most 5 words between them |
| `contract carter` | both must occur |
| `contract OR policy` | either of them |
| `contract NOT draft` or `contract -draft` | without draft |
| `(roses OR fair) date:2025` | brackets group |

**AND, OR, NOT, NEAR** must be in capitals.

### All fields

| Field | Example | Meaning |
|---|---|---|
| `subject:` `body:` `quote:` `signatur:` | `body:notice` | only in this part; `body:` is what the sender wrote, without quotes |
| `attachment:` `file:` `type:` | `type:pdf attachment:report` | content, file name, kind |
| `from:` `to:` `cc:` `bcc:` `person:` | `from:"petra lind"` | name or address |
| `domain:` | `domain:company.example` | all addresses of this company, including subdomains |
| `date:` `received:` | `date:2024-01..2024-06` | day, month, year or range; also `today`, `yesterday`, `last-30`, `>=2024-05` |
| `deadline:` `event:` | `deadline:2025-07` | deadlines and dates mentioned in the text |
| `amount:` | `amount:500..900`, `amount:>=1000usd` | amounts in any notation |
| `number:` | `number:VN20241187` | contract, invoice and customer numbers, IBAN; separators do not matter |
| `size:` | `size:>5mb` | size of the mail |
| `account:` `folder:` `label:` | `folder:Archive` | where it is stored |
| `topic:` | `topic:heating` | conversations for which this word is characteristic |
| `has:` | `has:commitment` | attachment, question, deadline, amount, number, cc, bcc, label, matter, commitment, ask, decision, withdrawal, completion, open, contradiction |
| `is:` | `is:unanswered` | read, unread, starred, sent, received, newsletter, answered, unanswered, duplicate, vanished, unreadable, defective |
| `evidence:` | `evidence:hint` | how certain the link to the matter is: documented, hint, confirmed |
| `thread:` `matter:` `related:` | | filled in by the program when you click a connection |

Useful: `is:sent has:question is:unanswered` shows your questions without a reply in the archive. `has:commitment has:open from:carter` shows commitments by Carter for which no completion was found.

### Visual search

[[Grafisch]] next to the search box opens the same search as building blocks. You can switch between both at any time.

![Visual search](bilder/06-grafisch.webp)

### When something is uncertain

Without text recognition MailTrace cannot read a scanned attachment. It then does not claim “not found” but tells you how many mails remain unclear. [[Ansehen]] shows exactly those.

**Text recognition:** if the free program Tesseract is installed on the computer, the maintenance section in [[Einstellungen]] reads the scans. It is not included because the package would become many times larger.

### Keeping and comparing searches

- [[Suche speichern]] creates a folder on the left that fills itself.
- [[Vergleichen]] remembers a search. After the next one you see which mails are new and which are gone.
- [[Als Tabelle ausgeben]] writes the results for Excel.

## Matters

A matter collects mails about the same thing, even with different subjects, senders and accounts.

![Matter](bilder/13-vorgang.webp)

**Documented** means that a reply reference, the same number or the same file connects the mails. Two less certain features also connect mails but are marked as a **hint**: a number that is never called a contract number or similar, and a revised version of the same document that went back and forth between the same people. Anything weaker is only suggested to you. Every connection states its reason.

The file shows:

- the **course of events** with commitments, requests, decisions and withdrawals in the original wording. A click jumps to the passage.
- **Open points:** commitments and requests for which the archive contains no completion. That does not mean they are open; perhaps someone phoned.
- **Contradictions:** different amounts, dates or statements on the same thing, both passages side by side.
- **people, connections, numbers, dates in the text** and suggestions for what else might belong here.
- **notes** for what no mail says.

The **time slider** shows how things stood back then: only what had been written by that day.

### Correcting

Recognition works with fixed rules and makes mistakes. [[Falsch erkannt]], [[Ist erledigt]], [[Gehört nicht dazu]], [[Zusammenführen]] and [[Gehört zusammen]] put things right. Your decisions take precedence and survive every new import. They are all listed in [[Einstellungen]] and can be undone.

### Report

[[Bericht]] writes the matter as PDF, HTML, Markdown, table or data. Two options:

- [[Namen und Nummern ersetzen]] turns people into “Person 2”, consistently. Streets, towns, dates and amounts remain. Read it through before passing it on.
- [[Mit Passwort]] creates an HTML file that opens in any browser, but only with the password. Without protection the file lies readable in your Downloads folder.

![Report](bilder/16-bericht.webp)

## Discoveries, people, topics

- **Discoveries:** possible connections, possible contradictions, open points with a deadline, probably the same person under two addresses. Every suggestion states its reason; you decide.
- **People:** whom you write to about what, what is open, which addresses belong together.
- **Topics:** words that characterise individual conversations. This is counting, not understanding.

![Discoveries](bilder/17-entdeckungen.webp)

## Reading a mail

![Context](bilder/05-zusammenhang.webp)

- **Conversation** on the right: all mails of the exchange. A dashed dot stands for a mail that is mentioned but missing.
- **What was recognised:** statements, numbers, amounts and deadlines. A click searches for them everywhere. A dashed outline means uncertain.
- The **formatted view** shows the mail as the sender intended but loads nothing from the internet. Links are deliberately not clickable; their real target is shown below the mail.

## Adapting the interface

The layouts are at the top right. Dividers can be dragged, and each layout remembers its widths. [[Als eigenes Layout speichern]] adds another one under your own name. In the table view you choose the columns yourself. Colours, font size, line height and language are in [[Einstellungen]].

Keys: `/` jumps to the search, `↑` `↓` or `j` `k` move through the list, `Esc` closes.

## Backing up, restoring, removing

- **Back up:** settings, [[Sicherung anlegen]], preferably to another drive. It needs the same password.
- **Restore:** on the start page [[Sicherung prüfen oder wiederherstellen]]. MailTrace compares every mail with its checksum and puts the archive into a new folder. The backup stays unchanged.
- **Remove individual mails:** search for them, [[Treffer entfernen]]. They disappear from MailTrace, not from Thunderbird, and do not return with the next import. Earlier backups still contain them.
- **Delete everything:** close MailTrace and delete the archive folder; its location is in the settings.

**Upgrading from 0.1.0:** open the same archive. MailTrace converts it on first opening and works out the matters. Make a backup first; 0.1.0 can no longer open the converted archive.

## Field test

[[Praxistest]] holds 30 questions to put to your own mail, such as “Find a PDF by a word that appears only in the document”. MailTrace measures time and clicks, you say whether the result was right. The output contains only figures, no mail content and no search words. Only this test shows how good recognition is for you.
