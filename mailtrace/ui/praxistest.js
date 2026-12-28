/* Praxistest: 30 Fragen an den eigenen Bestand. Alles bleibt im Bestand; ausgegeben werden nur Zahlen. */
import { el, knopf, t, zahl, ruf, melde, dialog } from '/ui/kern.js';
import { S } from '/ui/suche.js';
import { ausgeben } from '/ui/ausgabe.js';

const G = { nummern: 'Nummern und Dokumente', zeit: 'Zeiträume und Personen', wort: 'Wörter und Schreibweisen', zusagen: 'Zusagen und Offenes', vorgang: 'Vorgänge und Belege', schwer: 'Schwierige Fälle' };
export const FRAGEN = [
  ['nummern', 'Such eine Rechnung, deren Nummer du kennst.'], ['nummern', 'Such dieselbe Nummer noch einmal, diesmal ohne Bindestriche und Leerzeichen.'], ['nummern', 'Finde alle Mails zu einem Vertrag über seine Vertragsnummer, auch wenn der Betreff etwas anderes sagt.'], ['nummern', 'Finde ein PDF über ein Wort, das nur im Dokument steht und nicht in der Mail.'], ['nummern', 'Finde alle Mails, in denen ein bestimmter Betrag vorkommt, auch in Anhängen.'],
  ['zeit', 'Was hat eine bestimmte Person dir in einem bestimmten Monat geschrieben?'], ['zeit', 'Finde alle Mails einer Firma in zwei Konten innerhalb eines Jahres, ohne Werbung.'], ['zeit', 'Wer hat dir zu einem Thema zuerst geschrieben, und wann?'], ['zeit', 'Finde eine Mail, von der du nur noch weißt: ungefähr wann, mit Anhang, von einer Firma.'], ['zeit', 'Finde eine Mail, bei der eine dritte Person in Kopie stand.'],
  ['wort', 'Such etwas mit Umlaut, einmal mit ü und einmal mit ue.'], ['wort', 'Such ein Wort, das bei dir meist in Zusammensetzungen vorkommt, zum Beispiel Mietvertrag.'], ['wort', 'Such mit einem absichtlichen Tippfehler und der Tilde.'], ['wort', 'Finde eine genaue Formulierung, an die du dich erinnerst.'], ['wort', 'Finde eine englische oder spanische Mail zu einem Thema, das du auch auf Deutsch besprochen hast.'],
  ['zusagen', 'Finde eine Zusage, auf deren Erfüllung du noch wartest.'], ['zusagen', 'Finde eine Frage von dir, auf die nie eine Antwort kam.'], ['zusagen', 'Finde eine Zusage, die später zurückgenommen oder geändert wurde.'], ['zusagen', 'Finde eine Bitte an dich mit einer Frist.'], ['zusagen', 'Prüfe fünf Einträge unter „Offenes mit Frist“: Wie viele stimmen?'],
  ['vorgang', 'Öffne einen Vorgang, den du gut kennst. Fehlt eine Mail?'], ['vorgang', 'Steht in demselben Vorgang eine Mail, die nicht dazugehört?'], ['vorgang', 'Finde einen Vorgang, bei dem der Ansprechpartner gewechselt hat.'], ['vorgang', 'Stell den Zeitregler auf einen früheren Tag: Stimmt der damalige Stand?'], ['vorgang', 'Prüfe fünf vorgeschlagene Verbindungen: Wie viele sind richtig?'],
  ['schwer', 'Such zwei Personen mit gleichem oder ähnlichem Namen. Werden sie auseinandergehalten?'], ['schwer', 'Finde zwei Fassungen desselben Dokuments und den Unterschied zwischen ihnen.'], ['schwer', 'Finde eine Mail, deren Anhang ein eingescanntes Schreiben ist. Sagt MailTrace, dass es nicht lesbar ist?'], ['schwer', 'Such etwas, das es bei dir sicher nicht gibt. Bleibt die Liste leer?'], ['schwer', 'Stell die Frage, wegen der du MailTrace eigentlich haben wolltest.'],
];
const URTEIL = { gut: 'Gefunden', teils: 'Teilweise', nein: 'Nicht gefunden', entfaellt: 'Passt bei mir nicht' };
let daten = null, laeuft = null, zuMails = () => {};
export const beiStart = f => { zuMails = f; };
const lade = async () => { daten = await ruf('praxistest'); daten.antworten ??= {}; };
const sichere = () => ruf('praxistest', { setze: daten });

export async function seite() {
  await lade(); const a = daten.antworten, fertig = Object.keys(a).length, wurzel = el('main', { klasse: 'bereich wblatt', style: 'flex:1' });
  const zeile = ([g, f], i) => el('li', { klasse: 'karte frage' + (a[i] ? ' fertig' : '') }, el('div', {}, el('b', {}, `${i + 1}. `), t(f)), a[i] && el('p', { klasse: 'klein leise' }, t(URTEIL[a[i].urteil]), a[i].sekunden ? ` · ${t('{0} Sekunden', a[i].sekunden)}` : '', a[i].uebersehen ? ` · ${t('{0} übersehen', a[i].uebersehen)}` : '', a[i].falsch ? ` · ${t('{0} falsch', a[i].falsch)}` : '', a[i].suche ? ` · ${a[i].suche}` : ''),
    el('div', { klasse: 'taten' }, knopf(t(a[i] ? 'Noch einmal' : 'Los'), () => starte(i), a[i] ? 'still klein' : 'klein')));
  wurzel.append(el('div', { klasse: 'akte' }, el('h1', {}, t('Praxistest')), el('p', {}, t('30 Fragen an deine eigenen Mails. Erst sie zeigen, ob Suche und Vorgänge bei dir taugen; geprüft ist bisher nur mit erfundenen Mails. Du musst nicht alle an einem Tag schaffen.')), el('p', { klasse: 'leise' }, t('Ein Klick auf „Los“ startet die Uhr und bringt dich zur Suche. Oben steht dann die Frage; dort sagst du, wie es ausging.')),
    el('div', { klasse: 'reihe', style: 'margin:1rem 0' }, el('progress', { max: 30, value: fertig, 'aria-label': t('Fortschritt') }), el('span', {}, t('{0} von {1}', fertig, 30)), fertig > 0 && knopf(t('Ergebnis ausgeben (nur Zahlen)'), () => ausgeben(t('Praxistest ausgeben'), 'ausgabe_text', { name: 'Praxistest.md', text: bericht() })), fertig > 0 && knopf(t('Von vorn beginnen'), async () => { if (!await frage()) return; daten = { antworten: {} }; await sichere(); wurzel.replaceWith(await seite()); }, 'still')),
    Object.entries(G).map(([k, n]) => [el('h2', {}, t(n)), el('ol', { klasse: 'stapel', style: 'gap:.5rem' }, FRAGEN.map((f, i) => f[0] === k && zeile(f, i)))])));
  return wurzel;
}
const frage = () => new Promise(ja => { let r = false; const d = dialog(t('Alle Antworten löschen?'), el('div', { klasse: 'reihe' }, knopf(t('Löschen'), () => { r = true; d.close(); }, 'haupt'), knopf(t('Abbrechen'), () => d.close())), () => ja(r)); });

function starte(i) {
  laeuft?.leiste.remove(); const leiste = el('div', { klasse: 'testleiste', role: 'region', 'aria-label': t('Praxistest') }, el('span', {}, el('b', {}, `${i + 1}. `), t(FRAGEN[i][1])), el('div', { klasse: 'reihe' }, Object.entries(URTEIL).map(([k, n]) => knopf(t(n), () => beende(k), 'klein')), knopf(t('Abbrechen'), () => { leiste.remove(); laeuft = null; }, 'still klein')));
  laeuft = { i, seit: Date.now(), klicks: 0, leiste }; document.querySelector('.kopf').after(leiste); zuMails();
}
document.addEventListener('click', () => { if (laeuft) laeuft.klicks++; }, true);
function beende(urteil) {
  const l = laeuft, r = { urteil, sekunden: Math.round((Date.now() - l.seit) / 1000), klicks: Math.max(0, l.klicks - 1), suche: S.text }; l.leiste.remove(); laeuft = null;
  const fertig = async () => { daten.antworten[l.i] = r; await sichere(); document.dispatchEvent(new CustomEvent('zeige-art', { detail: 'praxistest' })); };
  if (urteil === 'entfaellt') return fertig();
  const n = (k, text) => { const f = el('input', { type: 'number', min: 0, klasse: 'zahl', wert: '0', oninput: e => { r[k] = Math.max(0, +e.target.value || 0); } }); return el('label', { klasse: 'reihe' }, f, t(text)); };
  const bel = el('div', { klasse: 'gruppe' }), male = () => bel.replaceChildren(...[['ja', 'Ja'], ['nein', 'Nein'], ['', 'Weiß nicht']].map(([k, v]) => el('button', { type: 'button', klasse: 'k' + ((r.belege || '') === k ? ' an' : ''), onclick: () => { r.belege = k; male(); } }, t(v)))); male();
  const d = dialog(t('Wie war das Ergebnis?'), el('div', { klasse: 'stapel' }, n('uebersehen', 'Mails hätten dabei sein müssen, fehlten aber'), n('falsch', 'Mails waren dabei, gehörten aber nicht dazu'), el('div', { klasse: 'feldzeile' }, el('span', {}, t('Führten die Belege zur richtigen Stelle?')), bel), el('p', { klasse: 'leise klein' }, t('Gebraucht: {0} Sekunden, {1} Klicks.', r.sekunden, r.klicks)), el('div', {}, knopf(t('Speichern'), () => d.close(), 'haupt'))), fertig);
}
function bericht() {
  const a = daten.antworten, w = Object.entries(a).filter(([, x]) => x.urteil !== 'entfaellt').map(([, x]) => x), z = k => w.filter(x => x.urteil === k).length, summe = k => w.reduce((s, x) => s + (x[k] || 0), 0), mitte = k => { const l = w.map(x => x[k] || 0).sort((x, y) => x - y); return l.length ? l[Math.floor(l.length / 2)] : 0; };
  return [`# MailTrace, ${t('Praxistest')}`, '', t('Enthält keine Mailinhalte und keine Suchwörter.'), '', `| ${t('Angabe')} | ${t('Wert')} |`, '|---|---|', ...[[t('Beantwortet'), w.length], ...['gut', 'teils', 'nein'].map(k => [t(URTEIL[k]), z(k)]), [t('Übersehene Mails'), summe('uebersehen')], [t('Falsch dabei'), summe('falsch')], [t('Belege richtig'), w.filter(x => x.belege === 'ja').length], [t('Belege falsch'), w.filter(x => x.belege === 'nein').length], [t('Sekunden je Frage, Mitte'), mitte('sekunden')], [t('Klicks je Frage, Mitte'), mitte('klicks')]].map(x => `| ${x[0]} | ${x[1]} |`), '',
    `| ${t('Frage')} | ${t('Ergebnis')} | ${t('Übersehen')} | ${t('Falsch')} | ${t('Sekunden')} |`, '|---|---|---|---|---|', ...FRAGEN.map((f, i) => a[i] && `| ${i + 1} | ${t(URTEIL[a[i].urteil])} | ${a[i].uebersehen || 0} | ${a[i].falsch || 0} | ${a[i].sekunden || 0} |`).filter(Boolean)].join('\n') + '\n';
}
export { melde, zahl };
