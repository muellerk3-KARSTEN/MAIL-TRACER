/* Lesebereich und Zusammenhang. */
import { Z, el, knopf, t, zahl, mal, wann, tag, ruf, speichere, groesse, dialog, hervorgehoben, melde } from '/ui/kern.js';
import { S, suche } from '/ui/suche.js';
import { ausgeben, entfernen } from '/ui/ausgabe.js';
import { warum, AUSSAGE, STAND } from '/ui/wissen.js';

const ART = { 'referenz:rechnung': 'Rechnung', 'referenz:vertrag': 'Vertrag', 'referenz:kunde': 'Kunde', 'referenz:auftrag': 'Auftrag', 'referenz:ticket': 'Ticket, Fall', 'referenz:vorgang': 'Vorgang', 'referenz:versicherung': 'Versicherung', 'referenz:angebot': 'Angebot', 'referenz:mitglied': 'Mitglied', iban: 'IBAN', betrag: 'Betrag', frist: 'Frist', datum: 'Datum' };
const MAENGEL = { datum: 'Die Mail enthält kein lesbares Versanddatum.', zone: 'Das Versanddatum nennt keine Zeitzone, die Uhrzeit kann abweichen.', absender: 'Der Absender fehlt.', kennung: 'Die Mail hat keine Kennung, Antworten darauf lassen sich nicht sicher zuordnen.', zeichen: 'Einzelne Zeichen sind beschädigt.', aufbau: 'Der Aufbau der Mail ist fehlerhaft, es kann etwas fehlen.', verschluesselt: 'Die Mail oder ein Teil davon ist verschlüsselt und hier nicht lesbar.', gekuerzt: 'Sehr lange Mail: Durchsuchbar ist nur der Anfang.', umgewandelt: 'Aus einer Outlook-Datei zusammengesetzt. Das Original ist die Outlook-Datei selbst.' };
const FELD = { eigen: 'im Text', betreff: 'im Betreff', zitat: 'im Zitat', signatur: 'in der Signatur', anhang: 'im Anhang' };
let ort, rand, jetzt = null, zurueck = () => {}, nr = 0;
export const bereiche = (a, b, z) => { ort = a; rand = b; zurueck = z; };
const folgen = (m, feld) => m.begriffe.filter(b => !b.feld || b.feld === feld).flatMap(b => b.folgen);

export function leeren() { jetzt = null; ort.replaceChildren(el('div', { klasse: 'leer' }, el('p', { klasse: 'leise' }, t('Links eine Mail auswählen. Mit den Pfeiltasten geht es weiter.')))); rand.replaceChildren(); }
/** satz: Textstelle, die hervorgehoben und angesteuert wird, etwa aus einer Akte. */
export async function oeffne(id, satz) {
  const n = ++nr, m = await ruf('mail', { id, abfrage: satz ? '' : S.erg?.abfrage || '' }); if (n !== nr) return;
  if (satz) m.begriffe = [{ feld: 'eigen', folgen: [satz.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean).slice(0, 60)] }];
  jetzt = m; zeige(m); zusammenhang(m); if (satz) ort.querySelector('mark')?.scrollIntoView({ block: 'center' });
}
export const nochmal = () => { if (jetzt) { zeige(jetzt); zusammenhang(jetzt); } };
export const offen = () => jetzt?.id;

function zeige(m) {
  let html = m.hat_html && Z.ansicht.gestaltet && !m.begriffe.length;
  const koerper = el('div');
  const person = p => el('button', { type: 'button', klasse: 'verweis', style: 'font-weight:inherit;text-align:left', title: t('Alle Mails mit {0}', p.adresse || p.name), onclick: () => suche('beteiligt:' + (p.adresse || `"${p.name}"`), { merken: true }) }, p.name ? `${p.name}${p.adresse ? ` <${p.adresse}>` : ''}` : p.adresse);
  const zeile = (r, n) => { const l = m.leute.filter(p => p.rolle === r); return l.length ? [el('dt', {}, t(n)), el('dd', {}, l.slice(0, 25).map((p, i) => [i ? ', ' : '', person(p)]), l.length > 25 && t(' und {0} weitere', l.length - 25))] : []; };
  const art = el('div', { klasse: 'gruppe' }); const male = () => {
    art.replaceChildren(...[[false, 'Text'], [true, 'Gestaltet']].map(([v, n]) => el('button', { type: 'button', klasse: 'k' + (html === v ? ' an' : ''), 'aria-pressed': String(html === v), onclick: () => { html = v; Z.ansicht.gestaltet = v; import('/ui/kern.js').then(k => k.ansichtAendern({ gestaltet: v })); male(); } }, t(n))));
    koerper.replaceChildren(html ? el('iframe', { src: '/html/' + m.id, sandbox: '', title: t('Mail in der Gestaltung des Absenders') }) : text(m));
  }; male();
  const marken = () => [...koerper.querySelectorAll('mark')]; let stelle = -1;
  const springe = d => { const k = marken(); if (!k.length) return; for (const x of ort.querySelectorAll('details')) if (x.querySelector('mark')) x.open = true; stelle = (stelle + d + k.length) % k.length; k[stelle].scrollIntoView({ block: 'center' }); k.forEach((x, i) => { x.style.outline = i === stelle ? '.12rem solid var(--signal)' : ''; }); };
  const anz = html ? 0 : marken().length, an = m.anhaenge_liste.filter(a => !a.eingebettet);
  ort.replaceChildren(el('article', { klasse: 'mail' }, knopf(t('Zurück zur Liste'), () => zurueck('liste'), 'still zurueck'), el('h1', {}, hervorgehoben(m.betreff || t('(ohne Betreff)'), folgen(m, 'betreff'))),
    el('dl', { klasse: 'leute' }, zeile('von', 'Von'), zeile('an', 'An'), zeile('cc', 'CC'), zeile('bcc', 'BCC'), zeile('antwort', 'Antwort an'), el('dt', {}, t('Datum')), el('dd', {}, wann(m.gesendet, true))),
    el('div', { klasse: 'werkzeug' }, m.hat_html && art, anz > 0 && [knopf('↑', () => springe(-1), '', { 'aria-label': t('Vorige Fundstelle') }), knopf('↓', () => springe(1), '', { 'aria-label': t('Nächste Fundstelle') }), el('span', { klasse: 'leise' }, mal(anz, 'Fundstelle', 'Fundstellen'))],
      knopf(t('Original speichern'), () => ausgeben(t('Mail speichern'), 'ausgabe_eml', { id: m.id }), 'still', { title: t('Die unveränderte Mail als EML-Datei') }), knopf(t('Entfernen'), () => entfernen({ mails: [m.id] }, m.betreff, () => document.dispatchEvent(new Event('lauf-da'))), 'still', { title: t('Aus dem Bestand von MailTrace entfernen') }), knopf(t('Zusammenhang'), () => zurueck('kontext'), 'still zurueck')),
    el('div', { klasse: 'stapel' }, m.maengel.filter(x => MAENGEL[x] && x !== 'kennung').map(x => el('p', { klasse: 'hinweis' }, t(MAENGEL[x]))), m.fehlt_vorgaenger && el('p', { klasse: 'hinweis' }, t('Diese Mail antwortet auf eine Mail, die im Bestand fehlt.')), m.zwilling > 0 && el('p', { klasse: 'hinweis' }, t('Es gibt eine zweite Fassung mit derselben Kennung, aber anderem Inhalt.')),
      m.links.some(l => l.verdacht) && el('p', { klasse: 'hinweis' }, t('Vorsicht: Mindestens ein Verweis führt woanders hin, als sein Text sagt. Siehe unten.')), m.fremd.bilder > 0 && el('p', { klasse: 'hinweis ruhig' }, t('Nicht aus dem Internet geladen: {0}.', mal(m.fremd.bilder, 'Bild', 'Bilder')), m.fremd.zaehlpixel > 0 && ' ' + t('Darunter sind Zählpixel, die dem Absender das Öffnen melden.')),
      koerper, an.length > 0 && el('section', { klasse: 'stapel', style: 'gap:.5rem' }, el('h2', { style: 'font-size:1.05rem' }, mal(an.length, 'Anhang', 'Anhänge')), an.map(a => anhang(m, a))),
      m.links.length > 0 && el('details', {}, el('summary', {}, mal(m.links.length, 'Verweis', 'Verweise')), el('ul', { klasse: 'stapel', style: 'gap:.5rem;margin-top:.5rem' }, m.links.map(l => el('li', { klasse: 'fundtext' }, el('b', { klasse: l.verdacht ? 'warn' : '' }, l.text && l.text !== l.ziel ? l.text : t('ohne Text')), l.verdacht && el('span', { klasse: 'warn' }, ' ' + t('führt woanders hin')), el('br'), el('span', { klasse: 'leise' }, l.ziel), ' ', el('button', { type: 'button', klasse: 'verweis', onclick: () => navigator.clipboard.writeText(l.ziel).then(() => melde(t('Adresse kopiert.'))) }, t('Adresse kopieren')))))))));
  ort.scrollTop = 0;
}
function text(m) {
  const k = m.abschnitte.map(([a, x]) => {
    if (!x.trim()) return x; const h = hervorgehoben(x.replace(/^\n+|\n+$/g, ''), folgen(m, a));
    if (a === 'zitat') { const auf = h.length > 1 || x.length < 500; return el('details', { klasse: 'zitat', open: auf }, el('summary', {}, t('Zitierter Text')), h); }
    return el('div', { klasse: a }, h);
  });
  return el('div', { klasse: 'koerper' }, k.length ? k : el('p', { klasse: 'leise' }, t('Diese Mail enthält keinen Text.')));
}
function anhang(m, a) {
  const f = m.fundstellen.find(x => x.anhang === a.id);
  const laden = async () => { if (a.gefaehrlich && !await frage(a)) return; speichere(await fetch('/anhang/' + a.id)); };
  return el('div', { klasse: 'anhang' }, el('span', { klasse: 'name' }, hervorgehoben(a.name, folgen(m, 'dateiname')), el('span', { klasse: 'leise', style: 'font-weight:400' }, ' ' + groesse(a.groesse))),
    el('div', { klasse: 'fundtext' }, a.gefaehrlich && el('span', { klasse: 'warn' }, t('Diese Dateiart kann Programme starten.') + ' '), f ? [f.vor, f.teile.map(([x, y]) => y ? el('mark', {}, x) : x), f.nach] : a.zustand === 'gelesen' ? el('span', { klasse: 'leise' }, t(a.hinweis || 'Durchsuchbar')) : a.zustand === 'offen' ? el('span', { klasse: 'leise' }, t('Wird noch gelesen')) : el('span', { klasse: 'warn' }, t(a.hinweis))),
    el('div', { klasse: 'knoepfe' }, a.zeichen > 0 && knopf(t('Text ansehen'), async () => { const x = await ruf('anhangtext', { id: a.id }); dialog(a.name, el('div', { klasse: 'koerper', style: 'max-height:65vh;overflow:auto' }, hervorgehoben(x.text, folgen(m, 'anhang')))); }), knopf(t('Speichern'), laden)));
}
function frage(a) { return new Promise(ja => { let r = false; const d = dialog(t('Datei wirklich speichern?'), el('div', { klasse: 'stapel' }, el('p', {}, t('„{0}“ kann beim Öffnen Programme ausführen. Speichere sie nur, wenn du sie vom Absender erwartet hast.', a.name)), el('div', { klasse: 'reihe' }, knopf(t('Nicht speichern'), () => d.close(), 'haupt'), knopf(t('Trotzdem speichern'), () => { r = true; d.close(); }))), () => ja(r)); }); }

function zusammenhang(m) {
  const g = m.gespraech_liste, f = {}; for (const x of m.funde) if (x.art !== 'datum') { const k = x.art + x.norm; (f[k] ??= { ...x, orte: new Set() }).orte.add(x.feld === 'anhang' ? x.datei : t(FELD[x.feld])); }
  const punkt = x => el('li', { klasse: (x.id === m.id ? 'hier ' : '') + (x.richtung === 'gesendet' ? 'raus' : '') }, el('button', { type: 'button', 'aria-current': x.id === m.id ? 'true' : null, onclick: () => x.id !== m.id && oeffne(x.id) }, el('span', { klasse: 'leise klein' }, wann(x.gesendet)), ' ', x.richtung === 'gesendet' ? t('Ich') : x.von_name || x.von, x.betreff && el('div', { klasse: 'klein leise' }, x.betreff)));
  const suchen = x => ({ betrag: () => `betrag:${(x.norm.split(' ')[0])}${x.norm.split(' ')[1].toLowerCase()}`, frist: () => 'frist:' + x.norm }[x.art] || (() => 'nummer:' + (/[\s()]/.test(x.wert) ? `"${x.norm}"` : x.wert)))();
  rand.replaceChildren(el('div', { klasse: 'kontext' }, knopf(t('Zurück zur Mail'), () => zurueck('lesen'), 'still zurueck'),
    el('h2', {}, g.length > 1 ? t('Gespräch mit {0} Mails', zahl(g.length)) : t('Gespräch')), el('ol', { klasse: 'spur' }, m.fehlend > 0 && el('li', { klasse: 'fehlt' }, t(m.fehlend === 1 ? '1 Mail wird erwähnt, fehlt aber im Bestand.' : '{0} Mails werden erwähnt, fehlen aber im Bestand.', m.fehlend)), g.map(punkt)),
    m.vorgang ? [el('h2', {}, t('Vorgang')), el('button', { type: 'button', klasse: 'vz karte', onclick: () => document.dispatchEvent(new CustomEvent('zeige-vorgang', { detail: m.vorgang.id })) }, el('b', {}, m.vorgang.titel), el('span', { klasse: 'klein leise' }, mal(m.vorgang.mails, 'Mail', 'Mails')), el('span', { klasse: 'reihe marken' }, m.vorgang.offen > 0 && el('span', { klasse: 'marke2' }, t('{0} offen', m.vorgang.offen)), m.vorgang.widersprueche > 0 && el('span', { klasse: 'marke2 rot' }, mal(m.vorgang.widersprueche, 'Widerspruch', 'Widersprüche'))))] : el('p', { style: 'margin-top:1rem' }, el('button', { type: 'button', klasse: 'verweis klein', onclick: async () => { const r = await ruf('entscheiden', { art: 'akte', a: m.id, mail: m.id }); if (r.vorgang) document.dispatchEvent(new CustomEvent('zeige-vorgang', { detail: r.vorgang })); } }, t('Eigene Akte anlegen'))),
    m.aussagen.length > 0 && [el('h2', {}, t('Darin erkannt')), el('ul', { klasse: 'aussagen' }, m.aussagen.filter(x => x.status !== 'verworfen').map(x => el('li', { klasse: 'aussage a-' + x.art }, el('b', { klasse: 'klein' }, t(AUSSAGE[x.art])), x.stand && el('span', { klasse: 'marke2 ' + (['offen', 'verschoben'].includes(x.stand) ? 'rot' : x.stand === 'widerrufen' ? 'grau' : 'gruen') }, t(STAND[x.stand])), el('button', { type: 'button', klasse: 'beleg', onclick: () => oeffne(m.id, x.text) }, x.text), x.durch > 0 && el('button', { type: 'button', klasse: 'verweis klein', onclick: () => oeffne(x.durch) }, t('Beleg dafür')))))],
    m.widersprueche.length > 0 && [el('h2', {}, t('Steht im Widerspruch')), el('ul', { klasse: 'aussagen' }, m.widersprueche.map(x => { const and = x.a === m.id ? 'b' : 'a'; return el('li', { klasse: 'wider' }, el('button', { type: 'button', klasse: 'beleg', onclick: () => oeffne(x[and], x.art === 'fassung' ? null : x['text_' + and]) }, x['text_' + and])); }))],
    m.verwandt.length > 0 && [el('h2', {}, t(m.vorgang ? 'Verbundene Mails' : 'Könnte dazugehören')), el('ul', { klasse: 'verbund stapel', style: 'gap:.15rem' }, m.verwandt.map(v => el('li', {}, el('button', { type: 'button', onclick: () => oeffne(v.id) }, el('span', { klasse: 'leise klein' }, wann(v.gesendet)), ' ', v.betreff || t('(ohne Betreff)'), el('div', { klasse: 'klein ' + (v.belegt ? 'gut' : 'leise') }, t(v.belegt ? 'Belegt' : 'Hinweis') + ': ' + v.gruende.map(warum).join('; '))))))],
    Object.keys(f).length > 0 && [el('h2', {}, t('Im Text gefunden')), el('p', { klasse: 'leise klein', style: 'margin-bottom:.5rem' }, t('Ein Klick sucht dieselbe Angabe in allen Mails.')), el('div', { klasse: 'funde' }, Object.values(f).slice(0, 40).map(x => el('button', { type: 'button', klasse: x.sicher ? '' : 'unsicher', title: `${[...x.orte].join(', ')}. ${t('Erkannt an')}: ${t(x.methode)}${x.sicher ? '' : '. ' + t('Unsicher erkannt')}`, onclick: () => suche(suchen(x), { merken: true }) }, el('small', {}, t(ART[x.art])), x.art === 'frist' ? tag(x.norm) : x.wert)))],
    el('h2', {}, t('Fundort')), el('ul', { klasse: 'fundtext stapel', style: 'gap:.3rem' }, m.fundorte.length ? m.fundorte.map(o => el('li', { title: o.datei }, `${o.quelle}: ${o.ordner}`, JSON.parse(o.labels).length > 0 && el('span', { klasse: 'leise' }, ' (' + JSON.parse(o.labels).join(', ') + ')'))) : el('li', { klasse: 'warn' }, t('In der Quelle nicht mehr vorhanden, hier aber aufbewahrt.')))));
  rand.scrollTop = 0;
}
