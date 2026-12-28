/* Alles, was den Bestand verlässt oder daraus entfernt wird, geht durch diese beiden Dialoge. */
import { Z, el, knopf, t, zahl, mal, ruf, melde, dialog, speichere, sprache } from '/ui/kern.js';

const FORMATE = [['pdf', 'PDF'], ['html', 'HTML'], ['md', 'Markdown'], ['csv', 'Tabelle (CSV)'], ['json', 'Daten (JSON)']];

/** Ausgeben mit Hinweis und wahlweise Passwort. bericht: zusätzliche Einstellungen für Vorgangsakten. */
export function ausgeben(titel, name, daten, bericht) {
  const w = { format: 'pdf', pseudonym: false, volltext: false }, a = el('input', { type: 'password', autocomplete: 'new-password' }), b = el('input', { type: 'password', autocomplete: 'new-password' }), m = el('p', { klasse: 'warn', role: 'alert' });
  const schutz = el('div', { klasse: 'stapel', hidden: true }, el('label', { klasse: 'feldzeile' }, el('span', {}, t('Passwort, mindestens 8 Zeichen')), a), el('label', { klasse: 'feldzeile' }, el('span', {}, t('Passwort wiederholen')), b), el('p', { klasse: 'leise klein' }, t('Es entsteht eine HTML-Datei. Sie öffnet sich in jedem Browser, auch ohne MailTrace, und fragt nach dem Passwort. Teile es dem Empfänger auf einem anderen Weg mit.')));
  const offen = el('p', { klasse: 'hinweis' }, t('Die Datei wird unverschlüsselt gespeichert. Sie liegt dann außerhalb des geschützten Bestands und ist für jeden lesbar, der sie bekommt.'));
  let mit = false; const stellen = v => { mit = v; schutz.hidden = !v; offen.hidden = v; male(); if (v) a.focus(); };
  const art = el('div', { klasse: 'gruppe' }), male = () => art.replaceChildren(...[[false, 'Ohne Schutz'], [true, 'Mit Passwort']].map(([v, n]) => el('button', { type: 'button', klasse: 'k' + (mit === v ? ' an' : ''), 'aria-pressed': String(mit === v), onclick: () => stellen(v) }, t(n)))); male();
  const form = el('div', { klasse: 'gruppe' }), malef = () => form.replaceChildren(...FORMATE.map(([k, n]) => el('button', { type: 'button', klasse: 'k' + (w.format === k ? ' an' : ''), 'aria-pressed': String(w.format === k), onclick: () => { w.format = k; malef(); } }, t(n)))); malef();
  const haken = (k, n, info) => el('label', { klasse: 'reihe', style: 'flex-wrap:nowrap;align-items:flex-start' }, el('input', { type: 'checkbox', style: 'margin-top:.3rem', onchange: e => { w[k] = e.target.checked; } }), el('span', {}, t(n), el('br'), el('span', { klasse: 'leise klein' }, t(info))));
  const los = async e => { e.preventDefault(); m.textContent = ''; if (mit && a.value !== b.value) { m.textContent = t('Die beiden Passwörter sind verschieden.'); return b.focus(); } if (mit && a.value.length < 8) { m.textContent = t('Das Passwort braucht mindestens 8 Zeichen.'); return a.focus(); }
    try { speichere(await ruf(name, { ...daten, ...(bericht ? w : {}), sprache: sprache(), ...(mit ? { passwort: a.value } : {}) }, true)); d.close(); } catch (f) { m.textContent = f.message; } };
  const d = dialog(titel, el('form', { klasse: 'stapel', onsubmit: los }, bericht && [el('div', { klasse: 'feldzeile' }, el('span', {}, t('Format')), form), haken('pseudonym', 'Namen und Nummern ersetzen', 'Aus Jonas Krause wird Person 2, überall gleich. Straßen, Orte, Tage und Beträge bleiben stehen. Bitte vor der Weitergabe durchlesen.'), haken('volltext', 'Volltext der Mails anhängen', 'Sonst stehen nur die Fundstellen im Bericht. Gilt für PDF, HTML und Markdown.')],
    el('div', { klasse: 'feldzeile' }, el('span', {}, t('Schutz')), art), offen, schutz, m, el('div', {}, el('button', { klasse: 'k haupt', type: 'submit' }, t('Speichern')))));
}

/** Entfernen aus dem Bestand: zeigt vorher, was verschwindet. was: {mails:[…]} | {quelle} | {abfrage} */
export async function entfernen(was, titel, danach) {
  const v = await ruf('entfernen_vorschau', was); if (!v.mails && !was.quelle) return melde(t('Hier gibt es nichts zu entfernen.'));
  const viele = v.mails > 20, ok = el('input', { type: 'checkbox' }), knopfweg = knopf(v.mails ? t('{0} entfernen', mal(v.mails, 'Mail', 'Mails')) : t('Quelle entfernen'), async () => { await ruf('entfernen', { ...was, anzahl: v.mails }); d.close(); danach(); }, 'haupt', { disabled: viele });
  ok.addEventListener('change', () => { knopfweg.disabled = !ok.checked; });
  const d = dialog(t('Aus dem Bestand entfernen'), el('div', { klasse: 'stapel' }, titel && el('p', {}, el('b', {}, titel)),
    el('ul', { klasse: 'stapel punkte', style: 'gap:.4rem' }, el('li', {}, t('{0} verschwinden aus MailTrace, mit Anhängen, Suchwörtern und erkannten Angaben.', mal(v.mails, 'Mail', 'Mails'))), v.bleiben > 0 && el('li', {}, t('{0} bleiben, weil sie auch in einer anderen Quelle liegen.', mal(v.bleiben, 'Mail', 'Mails'))), v.notizen > 0 && el('li', { klasse: 'warn' }, t('{0} von dir gehen mit verloren.', mal(v.notizen, 'Notiz', 'Notizen'))),
      el('li', {}, t('In Thunderbird und in deinen Dateien ändert sich nichts.')), el('li', {}, t(was.quelle ? 'Liest du die Quelle später wieder ein, kommen die Mails zurück.' : 'Beim nächsten Einlesen kommen diese Mails nicht wieder. In den Einstellungen lässt sich das aufheben.')), el('li', {}, t('Frühere Sicherungen enthalten die Mails weiterhin.'))),
    viele && el('label', { klasse: 'reihe' }, ok, t('Ja, {0} entfernen', mal(v.mails, 'Mail', 'Mails'))), el('div', { klasse: 'reihe' }, knopfweg, knopf(t('Abbrechen'), () => d.close()))));
}
export { Z, zahl };
