/* Suchzentrale: Abfragezeile, Bedingungen als Marken, grafische Suche, Filter mit Trefferzahlen. */
import { Z, el, knopf, t, zahl, mal, ruf, melde, sprache } from '/ui/kern.js';

export const S = { text: '', baum: null, einheit: 'mails', sortierung: 'datum', ungewisse: false, erg: null, nav: null };
export const FELDNAMEN = { betreff: 'Betreff', text: 'Eigener Text', zitat: 'Zitierter Text', signatur: 'Signatur', anhang: 'Anhangsinhalt', datei: 'Dateiname', von: 'Von', an: 'An', cc: 'CC', bcc: 'BCC', beteiligt: 'Beteiligt', domain: 'Domain', konto: 'Konto', ordner: 'Ordner', label: 'Label',
  datum: 'Gesendet am', empfangen: 'Empfangen am', ereignis: 'Datum im Text', frist: 'Frist im Text', betrag: 'Betrag', nummer: 'Nummer', groesse: 'Größe', typ: 'Anhangstyp', hat: 'Enthält', ist: 'Status', gespraech: 'Gespräch', vorgang: 'Vorgang', thema: 'Schlagwort', bezug: 'Verbunden mit Mail', beleg: 'Belegstatus', status: 'Status' };
export const WERTE = { gelesen: 'gelesen', ungelesen: 'ungelesen', markiert: 'markiert', gesendet: 'gesendet', empfangen: 'empfangen', rundmail: 'Rundmail', beantwortet: 'beantwortet', unbeantwortet: 'ohne erkennbare Antwort', mehrfach: 'mehrfach abgelegt', verschwunden: 'nicht mehr in der Quelle', unlesbar: 'mit unlesbarem Anhang', mangelhaft: 'mit Aufbaufehlern',
  anhang: 'Anhang', frage: 'Frage', frist: 'Frist', betrag: 'Betrag', nummer: 'Nummer', cc: 'CC', bcc: 'BCC', label: 'Label', zusage: 'Zusage', bitte: 'Bitte', entscheidung: 'Entscheidung', widerruf: 'Widerruf, Änderung', erledigt: 'Vollzug', offenes: 'Offenes', widerspruch: 'möglicher Widerspruch', vorgang: 'Vorgang', belegt: 'belegt', hinweis: 'nur Hinweis', bestaetigt: 'von dir bestätigt', bild: 'Bild', archiv: 'Archiv (ZIP)', nachricht: 'E-Mail', kalender: 'Kalender', text: 'Text', excel: 'Excel, Tabelle', word: 'Word, Text', pdf: 'PDF', powerpoint: 'PowerPoint' };
const MODI = { normal: 'mit Wortformen', genau: 'genau dieses Wort', tolerant: 'mit Tippfehlern', anfang: 'als Wortanfang', teil: 'als Wortteil', folge: 'als Wortfolge' };
const HINWEISE = { unbeantwortet: 'Ohne erkennbare Antwort heißt: In diesem Bestand liegt keine. Es kann trotzdem eine geben, zum Beispiel am Telefon oder in einem anderen Postfach.', zu_viele_formen: 'Sehr viele passende Wörter: Gesucht wurde mit den 800 kürzesten.', offenes: 'Offen heißt: In diesem Bestand steht kein Vollzug. Vielleicht wurde es am Telefon oder an anderer Stelle erledigt.', nahe_begrenzt: 'Beim Wortabstand wurden je Wort nur die ersten 40 Wortformen geprüft.' };

let neu = () => {}, zuMails = () => {}, feld, marken, bauKasten, bauOffen = false, reihe = 0, uhr, vorschlagKasten, wahl = -1;
export const beiTreffern = f => { neu = f; };
export const beiMailwunsch = f => { zuMails = f; };
let gegen = '';

export async function suche(text, mehr = {}) {
  if (text != null && typeof text === 'string') { S.text = text; if (feld && feld.value !== text) feld.value = text; }
  if (mehr.zuMails) zuMails();
  Object.assign(S, { ungewisse: false }, mehr);
  const nr = ++reihe;
  let r;
  try { r = await ruf('suchen', { text: S.text, einheit: S.einheit, sortierung: S.sortierung, ungewisse: S.ungewisse, merken: !!mehr.merken, ab: 0, anzahl: 60 }, true); }
  catch (f) { if (nr === reihe) fehler(f); return; }
  if (nr !== reihe) return;
  S.erg = r; S.baum = r.baum; fehler(null); zeigeMarken(); if (bauOffen) zeigeBau(); neu(r);
}
export const nachladen = (ab, anzahl) => ruf('suchen', { text: S.text, einheit: S.einheit, sortierung: S.sortierung, ungewisse: S.ungewisse, ab, anzahl, facetten: false }, true);
/** Eine Bedingung hinzufügen; ist sie schon da, wieder entfernen. */
export function umschalten(bed) {
  const teile = oben().map(x => x.text);
  suche(teile.includes(bed) ? teile.filter(x => x !== bed).join(' ') : [...teile, bed].join(' '), { merken: true });
}
/** Oberste Bedingungen der Abfrage, einzeln entfernbar. */
export function oben() {
  const b = S.baum; if (!b) return [];
  return (b.art === 'und' ? b.teile : [b]).map(x => ({ baum: x, text: schreibe(x, b.art === 'und') }));
}
function schreibe(x, in_und) {      // gleiche Regeln wie abfrage.schreibe im Programm; der Server prüft jede Abfrage erneut
  const a = x.art;
  if (a === 'und' || a === 'oder') { const s = x.teile.map(k => { const r = schreibe(k, false); return a === 'und' && k.art === 'oder' ? `(${r})` : r; }).join(a === 'und' ? ' ' : ' ODER '); return in_und && a === 'oder' ? `(${s})` : s; }
  if (a === 'nicht') { const r = schreibe(x.teil, false); return 'NICHT ' + (['und', 'oder'].includes(x.teil.art) ? `(${r})` : r); }
  if (a === 'nahe') return `${schreibe(x.a)} NAHE/${x.n} ${schreibe(x.b)}`;
  const f = x.feld ? x.feld + ':' : '';
  if (a === 'folge') return `${f}"${x.text}"`;
  if (a === 'wort') return f + { normal: x.text, genau: '=' + x.text, tolerant: x.text + '~', anfang: x.text + '*', teil: `*${x.text}*` }[x.modus];
  if (x.vergleich === '..') return `${f}${x.wert}..${x.bis}`;
  const w = (x.vergleich && x.vergleich !== '=' ? x.vergleich : '') + x.wert; return f + (/[\s()]/.test(w) ? `"${w}"` : w);
}
/** Eine Bedingung in Worten. */
export function inWorten(x) {
  if (x.art === 'und') return x.teile.map(inWorten).join(` ${t('und')} `);
  if (x.art === 'oder') return x.teile.map(inWorten).join(` ${t('oder')} `);
  if (x.art === 'nicht') return `${t('nicht')} ${['und', 'oder'].includes(x.teil.art) ? '(' + inWorten(x.teil) + ')' : inWorten(x.teil)}`;
  if (x.art === 'nahe') return `${inWorten(x.a)} ${t('nahe bei')} ${inWorten(x.b)}`;
  const f = x.feld ? t(FELDNAMEN[x.feld]) + ': ' : '';
  if (x.art === 'folge') return `${f}„${x.text}“`;
  if (x.art === 'wort') return f + x.text + (x.modus === 'normal' ? '' : ` (${t(MODI[x.modus])})`);
  if (x.feld === 'gespraech') return t('dieses Gespräch');
  if (x.feld === 'vorgang') return t('dieser Vorgang');
  if (x.feld === 'bezug') return `${t('verbunden mit Mail {0}', x.wert.split('/')[1])} (${t({ alle: 'jede Verbindung', nummer: 'gleiche Nummer', datei: 'dieselbe Datei', fassung: 'ähnliches Dokument', antwort: 'Antwort darauf', vorgang: 'gleicher Vorgang', hinweis: 'nur Hinweise' }[x.wert.split('/')[0]])})`;
  if (x.vergleich === '..') return `${f}${x.wert || '…'} – ${x.bis || '…'}`;
  return f + (x.vergleich && x.vergleich !== '=' ? { '>=': t('ab'), '<=': t('bis'), '>': t('über'), '<': t('unter') }[x.vergleich] + ' ' : '') + (WERTE[x.wert] && ['hat', 'ist', 'typ', 'beleg'].includes(x.feld) ? t(WERTE[x.wert]) : x.wert);
}

/* ---------- Abfragezeile */
export function suchfeld() {
  feld = el('input', { type: 'text', id: 'suche', placeholder: t('Suchen, zum Beispiel: vertrag von:lind datum:2024'), 'aria-label': t('Suchen'), autocomplete: 'off', spellcheck: false, role: 'combobox', 'aria-expanded': 'false', 'aria-controls': 'vorschlag', wert: S.text,
    oninput: () => { clearTimeout(uhr); uhr = setTimeout(() => suche(feld.value), 260); vervollstaendige(); }, onfocus: () => vervollstaendige(), onblur: () => setTimeout(() => zeigeVorschlag([]), 180), onkeydown: tasten });
  vorschlagKasten = el('div', { klasse: 'vorschlag', id: 'vorschlag', role: 'listbox', hidden: true });
  return el('div', { klasse: 'suchfeld', role: 'search' }, feld,
    knopf('✕', () => { suche(''); feld.focus(); }, 'still', { 'aria-label': t('Suche leeren'), title: t('Suche leeren') }),
    knopf(t('Grafisch'), e => { bauOffen = !bauOffen; e.target.classList.toggle('an', bauOffen); e.target.setAttribute('aria-expanded', bauOffen); zeigeBau(); }, 'still' + (bauOffen ? ' an' : ''), { 'aria-expanded': String(bauOffen), title: t('Suche aus Bausteinen zusammensetzen') }),
    knopf(t('Hilfe'), hilfe, 'still'), vorschlagKasten);
}
function tasten(e) {
  const k = [...vorschlagKasten.querySelectorAll('button')];
  if (e.key === 'Enter') { e.preventDefault(); if (wahl >= 0 && k[wahl]) return k[wahl].click(); clearTimeout(uhr); zeigeVorschlag([]); suche(feld.value, { merken: true }); }
  else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && k.length) { e.preventDefault(); wahl = (wahl + (e.key === 'ArrowDown' ? 1 : -1) + k.length) % k.length; k.forEach((x, i) => x.classList.toggle('an', i === wahl)); k[wahl].scrollIntoView({ block: 'nearest' }); }
  else if (e.key === 'Escape') { if (!vorschlagKasten.hidden) { e.stopPropagation(); zeigeVorschlag([]); } }
}
async function vervollstaendige() {
  const bis = feld.value.slice(0, feld.selectionStart), m = bis.match(/(?:^|[\s(-])([\p{L}]+):("?)([^\s":]*)$/u);
  if (!m) {
    if (feld.value.trim()) return zeigeVorschlag([]);
    const n = S.nav; return zeigeVorschlag([...(n?.verlauf.length ? [[t('Zuletzt gesucht'), n.verlauf.slice(0, 8).map(v => ({ text: v.abfrage, anzahl: v.anzahl, tun: () => suche(v.abfrage, { merken: true }) }))]] : []),
      [t('Zum Ausprobieren'), ['ist:gesendet hat:frage ist:unbeantwortet', 'typ:pdf datum:letzte-365', 'betrag:>=500', 'hat:frist datum:' + new Date().getFullYear()].map(x => ({ text: x, tun: () => suche(x, { merken: true }) }))]]);
  }
  const stelle = feld.value;
  const v = await ruf('vorschlaege', { feld: m[1], wert: m[3] }, true).catch(() => []);
  if (feld.value !== stelle || document.activeElement !== feld) return;
  zeigeVorschlag(v.length ? [[t(FELDNAMEN[m[1].toLowerCase()] || m[1]), v.map(x => ({ text: WERTE[x.text] ? `${t(WERTE[x.text])}  (${x.text})` : x.text, anzahl: x.anzahl, tun: () => {
    const w = /[\s()]/.test(x.wert) ? `"${x.wert}"` : x.wert, vor = bis.slice(0, bis.length - m[3].length - m[2].length) + w; feld.value = vor + ' ' + feld.value.slice(bis.length).trimStart(); feld.focus(); feld.setSelectionRange(vor.length + 1, vor.length + 1); suche(feld.value, { merken: true });
  } }))]] : []);
}
function zeigeVorschlag(gruppen) {
  wahl = -1; vorschlagKasten.replaceChildren(...gruppen.flatMap(([titel, l]) => [el('h3', {}, titel), ...l.map(x => el('button', { type: 'button', role: 'option', tabindex: '-1', onmousedown: e => e.preventDefault(), onclick: () => { zeigeVorschlag([]); x.tun(); } }, el('span', {}, x.text), x.anzahl != null && el('span', { klasse: 'leise rechts' }, zahl(x.anzahl))))]));
  vorschlagKasten.hidden = !gruppen.length; feld.setAttribute('aria-expanded', String(!!gruppen.length));
}
function fehler(f) {
  const k = feld?.closest('.suchfeld'); if (!k) return; k.classList.toggle('falsch', !!f); feld.setAttribute('aria-invalid', String(!!f));
  document.getElementById('suchfehler')?.remove();
  if (f) marken.prepend(el('div', { klasse: 'hinweis', id: 'suchfehler', role: 'alert' }, f.message, f.stelle != null && feld.value.length > f.stelle && el('button', { type: 'button', klasse: 'verweis', onclick: () => { feld.focus(); feld.setSelectionRange(f.stelle, f.stelle + (f.laenge || 1)); } }, t('Stelle zeigen'))));
}

/* ---------- Bedingungen, Erklärung, Hinweise */
export function suchleiste() { marken = el('div', { klasse: 'suchleiste' }); bauKasten = el('div', { klasse: 'bau', hidden: true }); return [bauKasten, marken]; }
function zeigeMarken() {
  const r = S.erg, teile = oben(), k = [];
  for (const [i, x] of teile.entries()) {
    const w = inWorten(x.baum);
    k.push(el('span', { klasse: 'chip', title: x.text }, el('span', {}, w), el('button', { type: 'button', 'aria-label': t('Bedingung entfernen: {0}', w), onclick: () => suche(teile.filter((_, j) => j !== i).map(y => y.text).join(' '), { merken: true }) }, '✕')));
  }
  if (teile.length) k.push(knopf(t('Suche speichern'), speichern, 'still klein'), knopf(t('Als Tabelle ausgeben'), async () => (await import('/ui/ausgabe.js')).ausgeben(t('Trefferliste ausgeben'), 'ausgabe_csv', { text: S.text, ungewisse: S.ungewisse }), 'still klein'),
    knopf(t('Vergleichen'), () => { gegen = r.abfrage; zeigeMarken(); feld.focus(); feld.select(); }, 'still klein', { title: t('Diese Suche merken und mit der nächsten vergleichen') }), knopf(t('Treffer entfernen'), async () => (await import('/ui/ausgabe.js')).entfernen({ abfrage: S.text }, r.abfrage, () => document.dispatchEvent(new Event('lauf-da'))), 'still klein'));
  if (gegen) k.push(gegenueber(r));
  for (const m of r.mitgesucht) {
    if (m.auch.length || !m.selbst || m.verwandt) k.push(el('span', { klasse: 'hinweis ruhig' },
      m.anzahl ? (m.auch.length ? t('Bei „{0}“ auch gesucht: {1}', m.wort, m.auch.slice(0, 6).join(', ') + (m.auch.length > 6 ? t(' und {0} weitere', m.anzahl - 6 - (m.selbst ? 1 : 0)) : '')) : '') : t('„{0}“ kommt in keiner Mail vor.', m.wort),
      m.verwandt > 0 && el('button', { type: 'button', klasse: 'verweis', title: t('Findet das Wort auch mitten in längeren Wörtern, etwa Mietvertrag bei vertrag'), onclick: () => ersetze(m, 'teil') }, t('Auch in {0} zusammengesetzten Wörtern suchen', m.verwandt)),
      !m.anzahl && !m.verwandt && el('button', { type: 'button', klasse: 'verweis', onclick: () => ersetze(m, 'tolerant') }, t('Ähnliche Schreibweisen suchen'))));
  }
  for (const h of r.hinweise) k.push(el('span', { klasse: 'hinweis ruhig' }, t(HINWEISE[h] || h)));
  if (S.ungewisse) k.push(el('span', { klasse: 'hinweis' }, t('Angezeigt werden nur Mails, bei denen sich die Bedingung nicht prüfen lässt.'), el('button', { type: 'button', klasse: 'verweis', onclick: () => suche(null) }, t('Zurück zu den sicheren Treffern'))));
  else if (r.ungewiss) k.push(el('span', { klasse: 'hinweis' }, t(r.ungewiss === 1 ? 'Bei 1 weiteren Mail lässt es sich nicht sagen, weil die Angabe fehlt oder ein Anhang nicht lesbar ist.' : 'Bei {0} weiteren Mails lässt es sich nicht sagen, weil die Angabe fehlt oder ein Anhang nicht lesbar ist.', zahl(r.ungewiss)), el('button', { type: 'button', klasse: 'verweis', onclick: () => suche(null, { ungewisse: true }) }, t('Ansehen'))));
  else if (teile.length && r.ohne_anhangtext) k.push(el('span', { klasse: 'hinweis ruhig' }, t('Anhänge ohne lesbaren Text, die nicht durchsucht wurden: in {0}.', mal(r.ohne_anhangtext, 'weiteren Mail', 'weiteren Mails'))));
  marken.replaceChildren(...k); marken.hidden = !k.length;
}
/* Vergleich zweier Suchen: neu, weggefallen, anders gruppiert. Jede Zahl ist wieder eine Suche. */
function gegenueber(r) {
  const k = el('span', { klasse: 'hinweis' }), weg = el('button', { type: 'button', klasse: 'verweis', onclick: () => { gegen = ''; zeigeMarken(); } }, t('Vergleich beenden'));
  if (!r.abfrage || r.abfrage === gegen) { k.append(t('Gemerkt: {0}. Ändere jetzt die Suche, dann siehst du den Unterschied.', gegen), ' ', weg); return k; }
  ruf('vergleich', { a: gegen, b: r.abfrage }, true).then(v => { const z = (n, text, abfrage) => n > 0 ? el('button', { type: 'button', klasse: 'verweis', onclick: () => suche(abfrage) }, t(text, zahl(n))) : t(text, 0);
    k.append(t('Gegenüber „{0}“:', gegen), ' ', z(v.neu, '{0} neu', v.neu_abfrage), ', ', z(v.weg, '{0} weggefallen', v.weg_abfrage), ', ', t('{0} gleich', zahl(v.gleich)), '. ', t('Gespräche: {0} neu, {1} weg, {2} mit anderer Trefferzahl.', zahl(v.gespraeche_neu), zahl(v.gespraeche_weg), zahl(v.gespraeche_anders)), ' ', weg); }).catch(f => k.append(f.message, ' ', weg));
  return k;
}
function ersetze(m, modus) { const um = x => x.art === 'wort' && x.modus === 'normal' && x.text === m.text && (x.feld || null) === (m.feld || null) ? { ...x, modus } : x.teile ? { ...x, teile: x.teile.map(um) } : x.teil ? { ...x, teil: um(x.teil) } : x; suche(schreibe(um(S.baum)), { merken: true }); }
function speichern() {
  import('/ui/kern.js').then(({ dialog }) => {
    const n = el('input', { type: 'text', wert: inWorten(S.baum).slice(0, 80), 'aria-label': t('Name') });
    const los = async () => { await ruf('suche_speichern', { name: n.value, abfrage: S.erg.abfrage }); d.close(); melde(t('Gespeichert. Die Suche steht links unter „Meine Suchen“ und ist immer aktuell.')); document.dispatchEvent(new Event('navigation')); };
    const d = dialog(t('Suche speichern'), el('div', { klasse: 'stapel' }, el('p', {}, t('Die gespeicherte Suche verhält sich wie ein Ordner, der sich selbst füllt. Mails werden dabei nicht verschoben.')), el('label', { klasse: 'feldzeile' }, el('span', {}, t('Name')), n), el('div', {}, knopf(t('Speichern'), los, 'haupt'))));
    n.addEventListener('keydown', e => e.key === 'Enter' && los()); n.select();
  });
}

/* ---------- Grafische Suche: arbeitet auf demselben Baum wie die Abfragezeile */
const kopie = x => JSON.parse(JSON.stringify(x));
let bau;
function zeigeBau() {
  bauKasten.hidden = !bauOffen; if (!bauOffen) return;
  if (bauKasten.contains(document.activeElement) && bau) return;    // wer gerade tippt, behält sein Feld
  bau = S.baum ? kopie(S.baum) : { art: 'und', teile: [] };
  if (!['und', 'oder'].includes(bau.art)) bau = { art: 'und', teile: [bau] };
  zeichneBau();
}
function zeichneBau() { bauKasten.replaceChildren(el('p', { klasse: 'leise klein', style: 'margin-bottom:.5rem' }, t('Jede Zeile ist eine Bedingung. Die Abfragezeile oben zeigt dieselbe Suche als Text.')), gruppe(bau, null)); }
let bauuhr, baureihe = 0;
function gebaut(zeichnen) {
  if (zeichnen) zeichneBau();
  clearTimeout(bauuhr); bauuhr = setTimeout(async () => { const nr = ++baureihe; try { const r = await ruf('uebersetzen', { baum: rein(bau) || undefined, text: '' }, true); if (nr === baureihe) suche(r.abfrage, { merken: true }); } catch (f) { if (nr === baureihe) fehler(f); } }, zeichnen ? 0 : 450);
}
function rein(x) {          // unvollständige Zeilen zählen noch nicht mit
  if (x.art === 'und' || x.art === 'oder') { const k = x.teile.map(rein).filter(Boolean); return k.length ? { art: x.art, teile: k } : null; }
  if (x.art === 'nicht') { const k = rein(x.teil); return k && { art: 'nicht', teil: k }; }
  if (x.art === 'nahe') return x.a.text?.trim() && x.b.text?.trim() ? x : null;
  if (x.art === 'wort' || x.art === 'folge') return x.text?.trim() ? (x.art === 'wort' && /\s/.test(x.text.trim()) ? { art: 'folge', text: x.text.trim(), ...(x.feld && { feld: x.feld }) } : x) : null;
  return x.wert || x.bis ? x : null;
}
function gruppe(g, eltern) {
  const wechsel = el('select', { 'aria-label': t('Verknüpfung'), onchange: e => { g.art = e.target.value; gebaut(true); } }, el('option', { value: 'und' }, t('Alle Bedingungen treffen zu')), el('option', { value: 'oder' }, t('Mindestens eine trifft zu'))); wechsel.value = g.art;
  const plus = x => () => { g.teile.push(x()); zeichneBau(); [...bauKasten.querySelectorAll('input[type=text]')].pop()?.focus(); };
  return el('div', { klasse: 'bg ' + g.art }, el('div', { klasse: 'bz' }, wechsel, eltern && knopf(t('Gruppe entfernen'), () => { eltern.teile.splice(eltern.teile.findIndex(x => x === g || x.teil === g), 1); gebaut(true); }, 'still klein')),
    g.teile.map((x, i) => zeile(g, x, i)), el('div', { klasse: 'bz' }, knopf(t('Bedingung hinzufügen'), plus(() => ({ art: 'wort', modus: 'normal', text: '' }))), knopf(t('Gruppe hinzufügen'), plus(() => ({ art: g.art === 'und' ? 'oder' : 'und', teile: [{ art: 'wort', modus: 'normal', text: '' }] })), 'still')));
}
const SORTEN = { text: ['betreff', 'text', 'zitat', 'signatur', 'anhang', 'datei', 'von', 'an', 'cc', 'bcc', 'beteiligt'], zeit: ['datum', 'empfangen', 'ereignis', 'frist'], wert: ['betrag', 'groesse', 'nummer', 'domain', 'konto', 'ordner', 'label', 'thema'], wahl: ['typ', 'hat', 'ist', 'beleg'] };
const AUSWAHL = { typ: ['pdf', 'word', 'excel', 'powerpoint', 'bild', 'archiv', 'nachricht', 'kalender', 'text'], hat: ['anhang', 'frage', 'frist', 'betrag', 'nummer', 'zusage', 'bitte', 'entscheidung', 'widerruf', 'erledigt', 'offenes', 'widerspruch', 'vorgang', 'cc', 'bcc', 'label'], beleg: ['belegt', 'hinweis', 'bestaetigt'], ist: ['gelesen', 'ungelesen', 'markiert', 'gesendet', 'empfangen', 'rundmail', 'beantwortet', 'unbeantwortet', 'mehrfach', 'verschwunden', 'unlesbar', 'mangelhaft'] };
function zeile(g, roh, i) {
  const verneint = roh.art === 'nicht', x = verneint ? roh.teil : roh;
  const setze = y => { g.teile[i] = verneint ? { art: 'nicht', teil: y } : y; };
  const nicht = el('select', { 'aria-label': t('trifft zu oder nicht'), onchange: e => { g.teile[i] = e.target.value === 'n' ? { art: 'nicht', teil: x } : x; gebaut(true); } }, el('option', { value: 'j' }, t('ist')), el('option', { value: 'n' }, t('ist nicht'))); nicht.value = verneint ? 'n' : 'j';
  const weg = knopf('✕', () => { g.teile.splice(i, 1); gebaut(true); }, 'still', { 'aria-label': t('Bedingung entfernen') });
  if (x.art === 'und' || x.art === 'oder' || x.art === 'nicht') return el('div', {}, el('div', { klasse: 'bz' }, nicht), x.art === 'nicht' ? el('div', { klasse: 'bz' }, inWorten(x), weg) : gruppe(x, g));
  const f = el('select', { 'aria-label': t('Wo gesucht wird'), onchange: e => { const n = e.target.value, s = Object.keys(SORTEN).find(k => SORTEN[k].includes(n));
    setze(n === 'nahe' ? { art: 'nahe', n: 10, a: { art: 'wort', modus: 'normal', text: x.text || '' }, b: { art: 'wort', modus: 'normal', text: '' } } : !n || s === 'text' ? { art: 'wort', modus: 'normal', text: x.text || '', ...(n && { feld: n }) } : s === 'zeit' ? { art: 'feld', feld: n, vergleich: '..', wert: '', bis: '' } : s === 'wahl' ? { art: 'feld', feld: n, wert: AUSWAHL[n][0] } : { art: 'feld', feld: n, wert: '', ...(['betrag', 'groesse'].includes(n) && { vergleich: '=' }) }); gebaut(true); } },
  el('option', { value: '' }, t('Überall')), Object.values(SORTEN).flat().map(k => el('option', { value: k }, t(FELDNAMEN[k]))), el('option', { value: 'nahe' }, t('Zwei Wörter nah beieinander'))); f.value = x.art === 'nahe' ? 'nahe' : x.feld || '';
  const ein = (o, k, mehr) => el('input', { type: 'text', wert: o[k] || '', oninput: e => { o[k] = e.target.value; gebaut(); }, 'aria-label': t('Wert'), ...mehr });
  let w;
  if (x.art === 'nahe') w = [ein(x.a, 'text'), t('höchstens'), ein(x, 'n', { type: 'number', min: 0, max: 200, klasse: 'zahl', oninput: e => { x.n = Math.max(0, Math.min(200, +e.target.value || 0)); gebaut(); } }), t('Wörter entfernt von'), ein(x.b, 'text')];
  else if (x.art === 'wort' || x.art === 'folge') {
    const m = el('select', { 'aria-label': t('Wie genau'), onchange: e => { const v = e.target.value; setze(v === 'folge' ? { art: 'folge', text: x.text, ...(x.feld && { feld: x.feld }) } : { art: 'wort', modus: v, text: x.text, ...(x.feld && { feld: x.feld }) }); gebaut(true); } }, Object.entries(MODI).map(([k, v]) => el('option', { value: k }, t(v)))); m.value = x.art === 'folge' ? 'folge' : x.modus; w = [ein(x, 'text', { placeholder: t('Wort oder Name') }), m];
  } else if (AUSWAHL[x.feld]) { const s = el('select', { 'aria-label': t('Wert'), onchange: e => { x.wert = e.target.value; gebaut(); } }, [...new Set([x.wert, ...AUSWAHL[x.feld]])].map(k => el('option', { value: k }, t(WERTE[k] || k)))); s.value = x.wert; w = s; }
  else if (SORTEN.zeit.includes(x.feld)) {
    const iso = /^\d{4}-\d\d-\d\d$/; if (x.vergleich === '..' && (!x.wert || iso.test(x.wert)) && (!x.bis || iso.test(x.bis))) w = [t('von'), ein(x, 'wert', { type: 'date' }), t('bis'), ein(x, 'bis', { type: 'date' })]; else w = [ein(x, 'wert'), x.vergleich === '..' && ['–', ein(x, 'bis')], knopf(t('Zeitraum wählen'), () => { setze({ art: 'feld', feld: x.feld, vergleich: '..', wert: '', bis: '' }); gebaut(true); }, 'still klein')];
  } else if (x.vergleich) {
    const v = el('select', { 'aria-label': t('Vergleich'), onchange: e => { x.vergleich = e.target.value; if (x.vergleich === '..') x.bis ??= ''; else delete x.bis; gebaut(true); } }, [['=', 'genau'], ['>=', 'mindestens'], ['<=', 'höchstens'], ['>', 'über'], ['<', 'unter'], ['..', 'zwischen']].map(([k, n]) => el('option', { value: k }, t(n)))); v.value = x.vergleich;
    w = [v, ein(x, 'wert', { placeholder: x.feld === 'betrag' ? '1250,00' : '5mb', style: 'width:8rem' }), x.vergleich === '..' && [t('und'), ein(x, 'bis', { style: 'width:8rem' })]];
  } else { const id = 'dl' + Math.random().toString(36).slice(2), l = el('datalist', { id }); w = [ein(x, 'wert', { list: id, onfocus: laden, onkeyup: laden }), l]; async function laden(e) { const v = await ruf('vorschlaege', { feld: x.feld, wert: e.target.value }, true).catch(() => []); l.replaceChildren(...v.map(k => el('option', { value: k.wert }))); } }
  return el('div', { klasse: 'bz' }, f, nicht, w, weg);
}

/* ---------- Filter mit Trefferzahlen */
export function filterliste() {
  const da = new Set(oben().map(x => x.text)), r = S.erg; if (!r) return el('div');
  return el('div', { klasse: 'nav' }, r.facetten.length ? '' : el('p', { klasse: 'leise', style: 'padding:.6rem' }, t('Keine Treffer, also auch nichts zu filtern.')), r.facetten.map(f => { const max = Math.max(...f.werte.map(w => w.anzahl)); return [el('h3', {}, t(FELDNAMEN[f.feld])), f.werte.map(w => {
    const text = f.feld === 'status' ? t(WERTE[w.text.split(':')[1]]) : f.feld === 'typ' ? t(WERTE[w.text] || w.text) : w.text;
    return el('button', { type: 'button', klasse: 'zeile balken' + (da.has(w.abfrage) ? ' an' : ''), 'aria-pressed': String(da.has(w.abfrage)), title: w.abfrage, onclick: () => umschalten(w.abfrage) }, el('span', {}, text), el('span', { klasse: 'zahl' }, zahl(w.anzahl)), el('i', { style: `width:${Math.round(100 * w.anzahl / max)}%` })); }),
  f.gesamt > f.werte.length && el('p', { klasse: 'leise klein', style: 'padding:.1rem .5rem' }, t('und {0} weitere; mit {1}: in der Suche erreichbar', zahl(f.gesamt - f.werte.length), f.feld))]; }));
}

/* ---------- Hilfe */
export async function hilfe() {
  const { dialog } = await import('/ui/kern.js');
  const z = [['vertrag', 'Findet auch Verträge und Vertrages; ü und ue gelten als gleich'], ['=vertrag', 'Nur genau dieses Wort'], ['vertrag~', 'Verzeiht Tippfehler'], ['vertrag*', 'Wortanfang'], ['*vertrag*', 'Auch mitten im Wort, etwa Mietvertragsentwurf'], ['"zum ersten juli"', 'Genau diese Wortfolge'], ['kündigung NAHE/5 frist', 'Höchstens fünf Wörter dazwischen'],
    ['vertrag lind', 'Beides muss vorkommen'], ['vertrag ODER police', 'Eines von beiden'], ['vertrag NICHT entwurf', 'Ausschließen, kurz: -entwurf'], ['(a ODER b) c', 'Klammern gruppieren'], ['von:lind an:krause', 'Name oder Adresse; auch cc, bcc, beteiligt, domain'], ['datum:2024-01..2024-06', 'Zeitraum; auch datum:2024, datum:heute, datum:letzte-30'],
    ['betrag:1250 betrag:500..900', 'Beträge im Text und in Anhängen, in jeder Schreibweise'], ['nummer:VN20241187', 'Findet auch VN-2024/1187'], ['frist:2025-05', 'Fristen, die im Text genannt sind'], ['typ:pdf anhang:gutachten', 'Art und Inhalt von Anhängen; datei: sucht im Dateinamen'], ['ist:gesendet hat:frage ist:unbeantwortet', 'Eigene Fragen ohne erkennbare Antwort'], ['hat:zusage hat:offenes', 'Zusagen ohne erkennbaren Vollzug; auch hat:bitte, hat:entscheidung, hat:widerruf, hat:widerspruch'], ['thema:Heizung', 'Gespräche, in denen dieses Wort auffällig oft steht'], ['beleg:hinweis', 'Mails, deren Zuordnung zu einem Vorgang nicht belegt ist'], ['ordner:Archiv label:Wichtig konto:Privat', 'Ablageort'], ['betreff: text: zitat: signatur:', 'Nur in diesem Teil der Mail']];
  const d = dialog(t('So suchst du'), el('div', { klasse: 'stapel hilfe' }, el('p', {}, t('Einfach Wörter eintippen genügt. Alles andere ist zum Verfeinern. Ein Klick auf ein Beispiel probiert es aus.')), el('table', { klasse: 'hilfe' }, el('tbody', {}, z.map(([a, b]) => el('tr', {}, el('td', {}, a.endsWith('signatur:') ? el('code', {}, a) : el('button', { type: 'button', klasse: 'verweis', onclick: () => { d.close(); suche(a); } }, el('code', {}, a))), el('td', {}, t(b)))))),
    el('p', { klasse: 'leise klein' }, t('UND, ODER, NICHT und NAHE müssen groß geschrieben sein. AND, OR, NOT, NEAR und englische oder spanische Feldnamen gehen auch.'))));
}
export { MODI, sprache, mal };
