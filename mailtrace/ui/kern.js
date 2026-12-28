/* Grundlagen: Elemente bauen, Server rufen, Sprache, Ansicht. Fremder Text kommt nur als Text auf die Seite, nie als HTML. */
import { WOERTER } from '/ui/sprachen.js';

export const Z = { stand: null, ansicht: {} };
const STANDARD = { sprache: '', farbe: 'system', schrift: 16, dichte: 'normal', layout: 'klassisch', layouts: {}, spalten: ['wer', 'betreff', 'anhaenge', 'datum'], eigene: {} };

export function el(marke, werte, ...kinder) {
  const e = document.createElement(marke);
  for (const [k, v] of Object.entries(werte || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'klasse') e.className = v;
    else if (k === 'wert') e.value = v;
    else if (k in e && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kinder.flat(9).filter(x => x != null && x !== false && x !== ''));
  return e;
}
export const knopf = (text, tun, klasse = '', mehr) => el('button', { type: 'button', klasse: 'k ' + klasse, onclick: tun, ...mehr }, text);

export function t(text, ...werte) {
  if (typeof text === 'string' && text.includes('\x1f')) [text, ...werte] = text.split('\x1f');      // Meldung des Programms: Vorlage und Werte
  const w = WOERTER[text], s = sprache();
  let r = s === 'de' ? text : (w && w[s === 'en' ? 0 : 1]) || text;
  werte.forEach((v, i) => { r = r.replaceAll('{' + i + '}', v); });
  return r;
}
export const sprache = () => Z.ansicht.sprache || (/^en/.test(navigator.language) ? 'en' : /^es/.test(navigator.language) ? 'es' : 'de');
export const zahl = n => Number(n || 0).toLocaleString(sprache());
export const mal = (n, eins, viele) => `${zahl(n)} ${t(n === 1 ? eins : viele)}`;
export function groesse(b) { const e = ['B', 'KB', 'MB', 'GB']; let i = 0; while (b >= 1024 && i < 3) { b /= 1024; i++; } return b.toLocaleString(sprache(), { maximumFractionDigits: i ? 1 : 0 }) + ' ' + e[i]; }
export function wann(iso, lang) {
  if (!iso) return t('ohne Datum');
  const d = new Date(iso), h = new Date();
  if (lang) return d.toLocaleString(sprache(), { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  if (d.toDateString() === h.toDateString()) return d.toLocaleTimeString(sprache(), { hour: '2-digit', minute: '2-digit' });
  return d.toLocaleDateString(sprache(), { day: '2-digit', month: '2-digit', year: 'numeric' });
}
export const tag = iso => { const [j, m, d] = iso.split('-').map(Number); return new Date(j, m - 1, d).toLocaleDateString(sprache(), { day: '2-digit', month: '2-digit', year: 'numeric' }); };

export async function ruf(name, daten, still) {
  let a;
  try { a = await fetch('/api/' + name, { method: 'POST', headers: { 'X-MailTrace': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(daten || {}) }); }
  catch { if (!still) melde(t('MailTrace antwortet nicht mehr. Bitte das Programm neu starten.'), true); throw new Error('weg'); }
  return antwort(a, still);
}
export async function antwort(a, still) {
  if (a.headers.get('Content-Disposition')) return a;
  const d = await a.json();
  if (!a.ok) { const f = Object.assign(new Error(t(d.fehler)), d); if (!still) melde(f.message, true); throw f; }
  return d;
}
export async function speichere(a) {
  const n = decodeURIComponent((a.headers.get('Content-Disposition') || '').split("''")[1] || 'Datei'), u = URL.createObjectURL(await a.blob());
  el('a', { href: u, download: n }).click(); setTimeout(() => URL.revokeObjectURL(u), 20000);
  melde(t(/\(Passwort\)\.html$/.test(n) ? 'Gespeichert im Ordner Downloads: {0}' : 'Gespeichert im Ordner Downloads, unverschlüsselt: {0}', n));
}
let uhr;
export function melde(text, fehler) { const m = document.getElementById('meldung'); m.textContent = text; m.className = fehler ? 'fehler' : ''; clearTimeout(uhr); uhr = setTimeout(() => { m.textContent = ''; }, fehler ? 9000 : 4500); }

export function ansichtLaden(a) { Z.ansicht = { ...STANDARD, ...a, layouts: a?.layouts || {}, eigene: a?.eigene || {} }; ansichtZeigen(); }
let speicheruhr;
export function ansichtAendern(w) { Object.assign(Z.ansicht, w); ansichtZeigen(); clearTimeout(speicheruhr); speicheruhr = setTimeout(() => ruf('ansicht', { werte: Z.ansicht }, true).catch(() => {}), 250); }
const dunkel = matchMedia('(prefers-color-scheme: dark)');
function ansichtZeigen() {
  const a = Z.ansicht, d = document.documentElement;
  d.dataset.farbe = a.farbe === 'dunkel' || (a.farbe === 'system' && dunkel.matches) ? 'dunkel' : 'hell';
  d.style.fontSize = a.schrift + 'px'; d.lang = sprache();
}
dunkel.addEventListener('change', ansichtZeigen);

export function dialog(titel, inhalt, fertig) {
  const d = el('dialog', { 'aria-label': titel, onclose: () => { d.remove(); fertig && fertig(); } });
  d.append(el('div', { klasse: 'dlg' }, el('div', { klasse: 'reihe' }, el('h2', {}, titel), knopf(t('Schließen'), () => d.close(), 'still rechts')), inhalt));
  document.body.append(d); d.showModal(); return d;
}
/** Text mit hervorgehobenen Fundwörtern. folgen: [[wort, …], …], schon klein geschrieben. */
export function hervorgehoben(text, folgen) {
  if (!folgen?.length) return [text];
  const f = folgen.filter(x => x.length).sort((a, b) => b.join(' ').length - a.join(' ').length).slice(0, 400).map(x => x.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('[^\\p{L}\\p{N}]+'));
  if (!f.length) return [text];
  const re = new RegExp(`(?<![\\p{L}\\p{N}])(?:${f.join('|')})(?![\\p{L}\\p{N}])`, 'giu'), aus = []; let i = 0, m;
  while ((m = re.exec(text))) { if (!m[0]) break; aus.push(text.slice(i, m.index), el('mark', {}, m[0])); i = m.index + m[0].length; }
  aus.push(text.slice(i)); return aus;
}
