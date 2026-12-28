/* Trefferliste. Es steht immer nur der sichtbare Ausschnitt auf der Seite, auch bei 100.000 Mails. */
import { Z, el, t, zahl, mal, wann, groesse } from '/ui/kern.js';
import { S, suche, nachladen, oben } from '/ui/suche.js';

const FELD = { zitat: 'im Zitat', signatur: 'in der Signatur', personen: 'bei den Beteiligten', dateiname: 'im Dateinamen', anhang: 'im Anhang' };
/** Spalten der Tabellenansicht: Überschrift, Breite, Inhalt. */
export const SPALTEN = { wer: ['Von oder an', 'minmax(7rem,1.2fr)', z => z.richtung === 'gesendet' ? t('An {0}', z.an || '?') : z.von_name || z.von], an: ['An', 'minmax(6rem,1fr)', z => z.an], betreff: ['Betreff', 'minmax(8rem,2.4fr)', z => z.betreff || t('(ohne Betreff)')], vorschau: ['Textanfang', 'minmax(8rem,2.4fr)', z => z.vorschau], anhaenge: ['Anhänge', '4.5rem', z => z.anhaenge ? zahl(z.anhaenge) : ''], groesse: ['Größe', '5rem', z => groesse(z.groesse)], datum: ['Datum', '6.5rem', z => wann(z.gesendet)], status: ['Status', '7rem', z => [z.gelesen === 0 && t('ungelesen'), z.markiert && '★', z.frage && !z.beantwortet && t('offene Frage')].filter(Boolean).join(', ')] };
const tabelle = () => Z.ansicht.dichte === 'tabelle' && S.einheit !== 'dokumente';
let rolle, innen, zeilen = [], hoehe = 60, holt = new Set(), aktiv = -1, waehle = () => {}, kopf, spaltenkopf;
export const beiWahl = f => { waehle = f; };

export function liste() {
  kopf = el('div', { klasse: 'listenkopf' }); spaltenkopf = el('div', { klasse: 'spaltenkopf', hidden: true }); innen = el('div', { style: 'position:relative' });
  rolle = el('div', { klasse: 'rolle', tabindex: '0', role: 'listbox', 'aria-label': t('Treffer'), onscroll: male, onkeydown: tasten }, innen);
  new ResizeObserver(() => male()).observe(rolle);
  return [kopf, spaltenkopf, rolle];
}
export function zeige(r) {
  zeilen = new Array(r.anzahl); r.zeilen.forEach((z, i) => { zeilen[i] = z; }); holt.clear(); aktiv = -1; rolle.scrollTop = 0; rolle.removeAttribute('aria-activedescendant');
  const wahl = el('select', { 'aria-label': t('Sortieren'), onchange: e => suche(null, { sortierung: e.target.value, ungewisse: S.ungewisse }) }, [['datum', 'Neueste zuerst'], ['datum_auf', 'Älteste zuerst'], ['treffer', 'Beste Treffer zuerst'], ['absender', 'Nach Absender'], ['betreff', 'Nach Betreff'], ['groesse', 'Größte zuerst']].map(([k, v]) => el('option', { value: k }, t(v)))); wahl.value = S.sortierung;
  const e = [['mails', 'Mails'], ['gespraeche', 'Gespräche'], ['dokumente', 'Dokumente']];
  kopf.replaceChildren(el('div', { klasse: 'gruppe', role: 'group', 'aria-label': t('Was die Liste zeigt') }, e.map(([k, v]) => el('button', { type: 'button', klasse: 'k' + (S.einheit === k ? ' an' : ''), 'aria-pressed': String(S.einheit === k), onclick: () => suche(null, { einheit: k, ungewisse: S.ungewisse }) }, t(v)))),
    el('span', { klasse: 'leise', id: 'anzahl' }, { mails: () => mal(r.anzahl, 'Mail', 'Mails'), gespraeche: () => mal(r.anzahl, 'Gespräch', 'Gespräche'), dokumente: () => mal(r.anzahl, 'Dokument', 'Dokumente') }[S.einheit]()), el('span', { klasse: 'rechts' }, wahl));
  masse(); male(true);
}
export function masse() {
  const p = Z.ansicht.schrift, kompakt = Z.ansicht.dichte === 'kompakt', fund = oben().length > 0;
  hoehe = Math.round(p * (S.einheit === 'dokumente' ? 5.1 : kompakt ? (fund ? 3.5 : 2.05) : tabelle() ? 2.05 : Z.ansicht.dichte === 'luftig' ? 6 : 5.1));
  if (innen) { innen.className = 'dichte-' + (S.einheit === 'dokumente' ? 'normal' : Z.ansicht.dichte); innen.style.height = zeilen.length * hoehe + 'px'; }
}
export function male(ganz) {
  if (!rolle) return; if (ganz === true) { innen.replaceChildren(); masse(); spaltenkopf.hidden = !tabelle(); spaltenkopf.style.gridTemplateColumns = raster(); spaltenkopf.replaceChildren(...Z.ansicht.spalten.filter(k => SPALTEN[k]).map(k => el('span', {}, t(SPALTEN[k][0])))); }
  if (!zeilen.length) { innen.replaceChildren(S.erg ? leer() : ''); innen.style.height = 'auto'; return; }
  const a = Math.max(0, Math.floor(rolle.scrollTop / hoehe) - 6), b = Math.min(zeilen.length, Math.ceil((rolle.scrollTop + rolle.clientHeight) / hoehe) + 6), da = new Map([...innen.children].map(k => [+k.dataset.i, k]));
  for (const [i, k] of da) if (i < a || i >= b) k.remove();
  for (let i = a; i < b; i++) { const k = da.get(i); if (k && !(k.dataset.leer && zeilen[i])) continue; k?.remove(); innen.append(eintrag(i)); }
  for (let s = Math.floor(a / 60); s <= Math.floor((b - 1) / 60); s++) if (!zeilen[s * 60 + (s === Math.floor(a / 60) ? a % 60 : 0)] && !holt.has(s)) hole(s);
}
async function hole(s) { holt.add(s); const e = S.erg; const r = await nachladen(s * 60, 60).catch(() => null); if (!r || e !== S.erg) return; r.zeilen.forEach((z, i) => { zeilen[s * 60 + i] = z; }); male(); }
function leer() {
  const o = oben(); if (!o.length) return el('div', { klasse: 'leer' }, el('h2', {}, t('Hier sind noch keine Mails')), el('p', {}, t('Über „Mails einlesen“ oben rechts kommen Mails in diesen Bestand.')));
  return el('div', { klasse: 'leer' }, el('h2', {}, t('Keine Treffer')), el('p', { klasse: 'leise' }, t('In diesem Bestand passt nichts zu allen Bedingungen zugleich.')), o.length > 1 && el('div', { klasse: 'stapel', style: 'gap:.4rem' }, el('p', {}, t('Eine Bedingung weglassen:')), o.map((x, i) => el('button', { type: 'button', klasse: 'k', onclick: () => suche(o.filter((_, j) => j !== i).map(y => y.text).join(' ')) }, t('ohne „{0}“', x.text)))));
}
const raster = () => Z.ansicht.spalten.filter(k => SPALTEN[k]).map(k => SPALTEN[k][1]).join(' ');
const stelle = f => f && [f.vor, f.teile.map(([x, m]) => m ? el('mark', {}, x) : x), f.nach];
function eintrag(i) {
  const z = zeilen[i], stil = `top:${i * hoehe}px;height:${hoehe}px`;
  if (!z) return el('div', { klasse: 'z', style: stil, 'data-i': i, 'data-leer': '1' }, el('span'), el('span', { klasse: 'leise' }, '…'));
  const w = { id: 'z' + i, style: stil, 'data-i': i, role: 'option', 'aria-selected': String(i === aktiv), 'aria-setsize': zeilen.length, 'aria-posinset': i + 1, onclick: () => nimm(i) };
  if (S.einheit === 'dokumente') return el('div', { ...w, klasse: 'z' + (i === aktiv ? ' an' : '') }, el('span', { klasse: 'punkt' }), el('span', { klasse: 'wer' }, z.name), el('span', { klasse: 'wann' }, wann(z.gesendet)), el('span', { klasse: 'was' }, el('span', { klasse: 'leise' }, `${z.von_name || z.von}: ${z.betreff}`), el('span', { klasse: 'merk' }, groesse(z.groesse), z.mal > 1 && ', ' + t('{0}-mal', z.mal))), el('span', { klasse: 'vor' + (z.stelle ? ' fund' : '') }, z.stelle?.feld === 'anhang' ? stelle(z.stelle) : z.hinweis ? t(z.hinweis) : ''));
  if (tabelle()) return el('div', { ...w, style: stil + ';grid-template-columns:' + raster(), klasse: 'z tab' + (i === aktiv ? ' an' : '') + (z.gelesen === 0 ? ' neu' : ''), title: z.betreff }, Z.ansicht.spalten.filter(k => SPALTEN[k]).map(k => el('span', {}, SPALTEN[k][2](z))));
  const raus = z.richtung === 'gesendet', f = (z.fundstellen || []).filter(x => x.feld !== 'betreff'), haupt = f[0], betreff = (z.fundstellen || []).find(x => x.feld === 'betreff');
  const wer = raus ? t('An {0}', z.an || '?') : z.von_name || z.von || t('ohne Absender');
  return el('div', { ...w, klasse: 'z' + (i === aktiv ? ' an' : '') + (z.gelesen === 0 ? ' neu' : '') + (raus ? ' raus' : ''), title: z.betreff }, el('span', { klasse: 'punkt', title: z.gelesen === 0 ? t('ungelesen') : raus ? t('von mir gesendet') : '' }), el('span', { klasse: 'wer' }, wer), el('span', { klasse: 'wann' }, wann(z.gesendet)),
    el('span', { klasse: 'was' }, el('span', {}, betreff && !betreff.vor && !betreff.nach ? stelle(betreff) : z.betreff || t('(ohne Betreff)')), el('span', { klasse: 'merk' }, [z.markiert && '★', z.im_gespraech > 1 && t('{0} im Gespräch', z.im_gespraech), z.anhaenge > 0 && mal(z.anhaenge, 'Anhang', 'Anhänge')].filter(Boolean).join(' · '))),
    el('span', { klasse: 'vor' + (haupt ? ' fund' : '') }, haupt ? [FELD[haupt.feld] && el('b', {}, t(FELD[haupt.feld]) + (haupt.datei ? ` ${haupt.datei}` : '') + ': '), stelle(haupt)] : z.vorschau));
}
export function nimm(i, still) {
  if (i < 0 || i >= zeilen.length || !zeilen[i]) return; const alt = innen.querySelector('.z.an'); alt?.classList.remove('an'); alt?.setAttribute('aria-selected', 'false'); aktiv = i;
  const o = i * hoehe; if (o < rolle.scrollTop) rolle.scrollTop = o; else if (o + hoehe > rolle.scrollTop + rolle.clientHeight) rolle.scrollTop = o + hoehe - rolle.clientHeight; male();
  const k = innen.querySelector(`[data-i="${i}"]`); k?.classList.add('an'); k?.setAttribute('aria-selected', 'true'); rolle.setAttribute('aria-activedescendant', 'z' + i); if (!still) waehle(zeilen[i]);
}
export const weiter = n => nimm(Math.max(0, Math.min(zeilen.length - 1, aktiv + n)));
export const erste = () => { if (zeilen.length && aktiv < 0) nimm(0); };
function tasten(e) { const n = { ArrowDown: 1, ArrowUp: -1, PageDown: 10, PageUp: -10, Home: -1e9, End: 1e9 }[e.key]; if (n) { e.preventDefault(); if (e.key === 'End' && !zeilen.at(-1)) { rolle.scrollTop = 1e9; return; } weiter(n); } else if (e.key === 'Enter' && aktiv >= 0) waehle(zeilen[aktiv], true); }
export { zahl };
