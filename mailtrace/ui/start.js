/* Zusammenbau: Einstieg, Arbeitsfläche mit Layouts, Ordner, Einlesen, Einstellungen. */
import { Z, el, knopf, t, zahl, mal, ruf, antwort, melde, dialog, ansichtLaden, ansichtAendern, groesse, wann } from '/ui/kern.js';
import { S, suche, suchfeld, suchleiste, beiTreffern, filterliste, oben, umschalten } from '/ui/suche.js';
import { liste, zeige, beiWahl, male, masse, weiter } from '/ui/liste.js';
import { bereiche, oeffne, leeren, nochmal } from '/ui/lesen.js';

const app = document.getElementById('app');
/* Drei Vorgaben; jede merkt sich, was man an ihr verschiebt. */
const LAYOUTS = {
  klassisch: { name: 'Klassisch', info: 'Ordner, Liste und Mail nebeneinander', links: 'ordner', lage: 'neben', b: [15, 26, 0, 19], zeig: { links: true, kontext: false } },
  recherche: { name: 'Recherche', info: 'Filter mit Trefferzahlen, Fundstellen und Zusammenhang', links: 'filter', lage: 'neben', b: [16, 28, 0, 19], zeig: { links: true, kontext: true } },
  breit: { name: 'Breit', info: 'Liste oben, Mail darunter in voller Breite', links: 'ordner', lage: 'unter', b: [15, 40, 0, 19], zeig: { links: true, kontext: false } },
};
const L = () => { const a = Z.ansicht, v = LAYOUTS[a.layout] || LAYOUTS.klassisch, e = a.layouts[a.layout] || {}; return { ...v, ...e, b: [...(e.b || v.b)], zeig: { ...v.zeig, ...e.zeig } }; };
const setzeL = w => ansichtAendern({ layouts: { ...Z.ansicht.layouts, [Z.ansicht.layout]: { ...Z.ansicht.layouts[Z.ansicht.layout], ...w } } });
let flaeche, links, listenplatz, lesen, kontext, schmal;

async function los() {
  Z.stand = await ruf('stand'); if (!Z.geladen) { Z.geladen = true; ansichtLaden(Z.stand.ansicht); } laufZeigen(Z.stand.lauf);
  if (Z.stand.offen) { await arbeitsplatz(); if (!Z.stand.adressen_gefragt && Z.stand.mails) adressfrage(); }
  else if (Z.stand.gesperrt) entsperren(Z.stand.gesperrt); else einstieg();
}

/* ---------- Einstieg */
const kopfleer = () => el('header', { klasse: 'kopf' }, el('div', { klasse: 'marke' }, el('img', { src: '/ui/zeichen.svg', alt: '' }), el('span', {}, 'MailTrace')), knopf(t('Einstellungen'), einstellungen, 'rechts'));
const buehne = (...k) => { document.title = 'MailTrace'; app.replaceChildren(kopfleer(), el('main', { klasse: 'einstieg' }, el('div', {}, k))); };
function einstieg() {
  const s = Z.stand, w = (titel, text, tun) => el('button', { type: 'button', onclick: tun }, el('span', { klasse: 'nr' }), el('b', {}, t(titel)), el('p', {}, t(text)));
  buehne(s.meldung && el('p', { klasse: 'hinweis' }, s.meldung), el('h1', {}, t('Deine Mails, durchsuchbar bis in die Anhänge')), el('p', { klasse: 'leise' }, t('MailTrace liest Mails von diesem Rechner ein und ändert an ihnen nichts. Es sendet nichts und verbindet sich mit keinem Server.')),
    el('div', { klasse: 'wahl' }, s.bekannt.map(b => el('button', { type: 'button', onclick: () => oeffnen(b.pfad) }, el('span', { klasse: 'nr' }), el('b', {}, t('„{0}“ öffnen', b.name)), el('p', {}, b.pfad))),
      w('Mails einlesen', 'Aus Thunderbird oder aus einem Ordner mit MBOX- oder EML-Dateien. Legt dafür einen neuen Bestand an.', neuerBestand), w('Mit Beispielmails ausprobieren', '16 erfundene Mails in zwei Konten. Gut zum Kennenlernen der Suche.', async () => { melde(t('Beispiel wird angelegt …')); await ruf('beispiel'); melde(''); ansichtAendern({ layout: 'recherche' }); los(); })),
    el('details', {}, el('summary', {}, t('Einen vorhandenen Bestand oder eine Sicherung öffnen')), el('div', { style: 'margin-top:.7rem' }, ordnerwaehler(p => oeffnen(p), t('Diesen Ordner öffnen')))));
}
async function oeffnen(pfad) { await ruf('oeffnen', { pfad }); los(); }
function entsperren(pfad) {
  const f = el('input', { type: 'password', autocomplete: 'off', 'aria-describedby': 'pwf' }), m = el('p', { klasse: 'warn', id: 'pwf', role: 'alert' });
  const auf = async e => { e.preventDefault(); try { await ruf('oeffnen', { pfad, passwort: f.value }, true); los(); } catch (x) { m.textContent = x.message; f.select(); } };
  buehne(el('h1', {}, t('Bestand entsperren')), el('p', { klasse: 'leise' }, pfad), el('form', { klasse: 'stapel', onsubmit: auf }, el('label', { klasse: 'feldzeile' }, el('span', {}, t('Passwort')), f), m, el('div', { klasse: 'reihe' }, el('button', { klasse: 'k haupt', type: 'submit' }, t('Öffnen')), knopf(t('Anderen Bestand wählen'), async () => { await ruf('schliessen'); Z.stand.gesperrt = ''; einstieg(); }, 'still')))); f.focus();
}
/* Erst die Quelle, dann der Ort. Mit gefundenem Thunderbird sind das zwei Klicks. */
async function neuerBestand() {
  buehne(el('p', {}, t('Suche nach Thunderbird …'))); const q = await quellenwahl(false);
  buehne(knopf(t('Zurück'), einstieg, 'still'), el('h1', {}, t('Welche Mails sollen hinein?')), q.teil, el('div', {}, q.weiter(ort)));
  function ort(auswahl) {
    const name = el('input', { type: 'text', wert: t('Meine Mails') }), pfad = el('input', { type: 'text', wert: Z.stand.vorschlag }), a = el('input', { type: 'password', autocomplete: 'new-password' }), b = el('input', { type: 'password', autocomplete: 'new-password' }), m = el('p', { klasse: 'warn', role: 'alert' });
    const auf = async e => { e.preventDefault(); m.textContent = ''; if (a.value !== b.value) { m.textContent = t('Die beiden Passwörter sind verschieden.'); return b.focus(); } if (!a.value && !e.submitter?.dataset.ohne) { m.textContent = t('Bitte ein Passwort eingeben oder „Ohne Passwort anlegen“ wählen.'); return a.focus(); }
      try { await ruf('anlegen', { name: name.value, pfad: pfad.value, passwort: a.value }, true); await ruf('einlesen_starten', auswahl, true); } catch (x) { m.textContent = x.message; return; } ansichtAendern({ layout: Z.ansicht.layout }); los(); };
    buehne(knopf(t('Zurück'), neuerBestand, 'still'), el('h1', {}, t('Wo soll der Bestand liegen?')), el('p', {}, t('Das Passwort verschlüsselt alles, auch das Suchverzeichnis. Es lässt sich nicht zurücksetzen: Wer es vergisst, kommt nicht mehr an diesen Bestand. Die Mails in Thunderbird bleiben davon unberührt.')),
      el('form', { klasse: 'stapel', onsubmit: auf }, el('label', { klasse: 'feldzeile' }, el('span', {}, t('Passwort, mindestens 8 Zeichen')), a), el('label', { klasse: 'feldzeile' }, el('span', {}, t('Passwort wiederholen')), b), m,
        el('details', {}, el('summary', {}, t('Name und Ordner ändern')), el('div', { klasse: 'stapel', style: 'margin-top:.7rem' }, el('label', { klasse: 'feldzeile' }, el('span', {}, t('Name')), name), el('label', { klasse: 'feldzeile' }, el('span', {}, t('Ordner auf diesem Rechner')), pfad))),
        el('div', { klasse: 'reihe' }, el('button', { klasse: 'k haupt', type: 'submit' }, t('Anlegen und einlesen')), el('button', { klasse: 'k', type: 'submit', 'data-ohne': '1' }, t('Ohne Passwort anlegen'))))); a.focus();
  }
}
async function quellenwahl(da) {
  const tb = (await ruf('quellenwahl')).thunderbird, an = new Set(tb.map(k => k.pfad)); let eigener = '';
  const zeig = el('p', {}), waehler = ordnerwaehler(p => { eigener = p; zeig.textContent = t('Gewählt: {0}', p); gewaehlt?.(); }, t('Diesen Ordner nehmen'), true); let gewaehlt;
  const teil = el('div', { klasse: 'stapel' }, tb.length > 0 && el('div', { klasse: 'wahl' }, tb.map(k => el('label', {}, el('input', { type: 'checkbox', checked: true, onchange: e => { e.target.checked ? an.add(k.pfad) : an.delete(k.pfad); } }), el('b', {}, k.name), el('span', { klasse: 'leise' }, groesse(k.groesse)), el('p', {}, t('Thunderbird'))))),
    tb.length > 0 && el('p', { klasse: 'leise klein' }, t('Thunderbird hält nur die Mails auf dem Rechner, die dort für „Offline-Nutzung“ geladen sind. Fehlen später Texte, dort zuerst alle Ordner herunterladen.')),
    el('details', { open: !tb.length }, el('summary', {}, t(tb.length ? 'Stattdessen oder zusätzlich einen anderen Ordner nehmen' : 'Thunderbird wurde nicht gefunden. Ordner oder Datei wählen:')), el('div', { klasse: 'stapel', style: 'margin-top:.7rem' }, waehler, zeig)));
  return { teil, weiter: tun => { const m = el('span', { klasse: 'warn', role: 'alert' }); return el('div', { klasse: 'reihe' }, knopf(t(da ? 'Einlesen' : 'Weiter'), () => { const q = [...tb.filter(k => an.has(k.pfad)).map(k => ({ pfad: k.pfad, name: k.name })), ...(eigener ? [{ pfad: eigener }] : [])]; if (!q.length) { m.textContent = t('Bitte zuerst eine Quelle wählen.'); return; } tun({ quellen: q, adressen: tb.filter(k => an.has(k.pfad)).flatMap(k => k.adressen) }); }, 'haupt'), m); } };
}
function ordnerwaehler(fertig, beschriftung, dateien) {
  const k = el('div', { klasse: 'stapel', style: 'gap:.5rem' }); const geh = async p => {
    const r = await ruf('ordnerwahl', { pfad: p }).catch(() => null); if (!r) return;
    k.replaceChildren(el('div', { klasse: 'reihe' }, r.eltern != null && knopf(t('Eine Ebene höher'), () => geh(r.eltern)), el('span', { klasse: 'leise klein', style: 'overflow-wrap:anywhere;flex:1' }, r.pfad), r.pfad && knopf(beschriftung, () => fertig(r.pfad), 'an')),
      el('div', { klasse: 'ordnerliste' }, r.eintraege.filter(e => e.ordner || dateien).map(e => el('button', { type: 'button', disabled: e.fremd, onclick: () => e.ordner ? geh(e.pfad) : fertig(e.pfad) }, el('span', {}, e.name + (e.ordner ? ' /' : '')), !e.ordner && el('span', { klasse: 'leise rechts' }, e.fremd ? t('noch nicht lesbar') : groesse(e.groesse)))), !r.eintraege.length && el('p', { klasse: 'leise', style: 'padding:.6rem' }, t('Hier ist nichts Passendes.'))));
  }; geh(''); return k;
}

/* ---------- Arbeitsplatz */
async function arbeitsplatz() {
  document.title = `${Z.stand.name} – MailTrace`;
  const kopf = el('header', { klasse: 'kopf' }, el('div', { klasse: 'marke' }, el('img', { src: '/ui/zeichen.svg', alt: 'MailTrace' }), el('span', {}, Z.stand.name)), suchfeld(), el('div', { klasse: 'reihe', role: 'group', 'aria-label': t('Layout') }, Object.entries(LAYOUTS).map(([k, v]) => knopf(t(v.name), () => { ansichtAendern({ layout: k }); ordne(); }, 'lay', { 'data-l': k, title: t(v.info) }))), knopf(t('Mails einlesen'), einlesen), knopf(t('Einstellungen'), einstellungen));
  links = el('nav', { klasse: 'bereich links', 'aria-label': t('Ordner und Filter') }); listenplatz = el('section', { klasse: 'bereich liste', 'aria-label': t('Liste') }, liste()); lesen = el('main', { klasse: 'bereich lesen', tabindex: '-1' }); kontext = el('aside', { klasse: 'bereich kontextrand', 'aria-label': t('Zusammenhang') });
  schmal = el('div', { klasse: 'schmal' }, [['links', 'Ordner und Filter'], ['liste', 'Liste']].map(([k, n]) => knopf(t(n), () => zeigeBereich(k)))); flaeche = el('div', { klasse: 'flaeche', 'data-zeige': 'liste' });
  app.replaceChildren(kopf, ...suchleiste(), schmal, flaeche); bereiche(lesen, kontext, zeigeBereich); leeren();
  beiTreffern(r => { zeige(r); linksZeigen(); if (matchMedia('(max-width:860px)').matches && flaeche.dataset.zeige === 'lesen') zeigeBereich('liste'); }); beiWahl((z, hin) => { oeffne(z.mail || z.id); zeigeBereich('lesen'); if (hin) lesen.focus(); });
  ordne(); S.nav = await ruf('navigation'); await suche(S.text || '');
}
function zeigeBereich(k) { flaeche.dataset.zeige = k; if (k === 'kontext' && !matchMedia('(max-width:860px)').matches) { setzeL({ zeig: { ...L().zeig, kontext: true } }); ordne(); } }
function ordne() {
  const l = L(), rem = Z.ansicht.schrift; for (const k of app.querySelectorAll('.lay')) { const an = k.dataset.l === Z.ansicht.layout; k.classList.toggle('an', an); k.setAttribute('aria-pressed', String(an)); }
  const teile = [], sp = [], teiler = (i, quer, umgekehrt) => { const e = el('div', { klasse: 'teiler' + (quer ? ' quer' : ''), role: 'separator', tabindex: '0', 'aria-orientation': quer ? 'horizontal' : 'vertical', 'aria-label': t('Breite ändern: ziehen oder Pfeiltasten') });
    const setze = v => { const b = L().b; b[i] = Math.max(quer ? 15 : 10, Math.min(quer ? 80 : 55, v)); setzeL({ b }); gitter(); };
    e.addEventListener('pointerdown', a => { e.setPointerCapture(a.pointerId); e.classList.add('zieht'); const s = quer ? a.clientY : a.clientX, b0 = L().b[i], h = flaeche.clientHeight; const z = m => setze(b0 + (quer ? (m.clientY - s) / h * 100 : (m.clientX - s) / rem) * (umgekehrt ? -1 : 1)); e.addEventListener('pointermove', z); e.addEventListener('pointerup', () => { e.removeEventListener('pointermove', z); e.classList.remove('zieht'); }, { once: true }); });
    e.addEventListener('keydown', a => { const d = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[a.key]; if (d) { a.preventDefault(); setze(L().b[i] + d * (umgekehrt ? -1 : 1)); } }); return e; };
  if (l.zeig.links) teile.push(links, teiler(0)); 
  if (l.lage === 'unter') teile.push(listenplatz, teiler(1, true), lesen); else teile.push(listenplatz, teiler(1), lesen);
  if (l.zeig.kontext) teile.push(teiler(3, false, true), kontext); else if (matchMedia('(max-width:860px)').matches) teile.push(kontext);
  flaeche.replaceChildren(...teile);
  function gitter() {
    const { b, zeig, lage } = L(), a = zeig.links ? `${b[0]}rem 1px ` : '', z = zeig.kontext ? ` 1px ${b[3]}rem` : '', n = zeig.links ? 2 : 0;
    if (lage === 'unter') { flaeche.style.gridTemplate = `${b[1]}% 1px minmax(0,1fr) / ${a}minmax(0,1fr)${z}`; for (const e of flaeche.children) e.style.gridArea = ''; if (zeig.links) { links.style.gridArea = '1/1/4/2'; links.nextSibling.style.gridArea = '1/2/4/3'; } listenplatz.style.gridArea = `1/${n + 1}`; listenplatz.nextSibling.style.gridArea = `2/${n + 1}`; lesen.style.gridArea = `3/${n + 1}`; if (zeig.kontext) { kontext.previousSibling.style.gridArea = `1/${n + 2}/4/${n + 3}`; kontext.style.gridArea = `1/${n + 3}/4/${n + 4}`; } }
    else { for (const e of flaeche.children) e.style.gridArea = ''; flaeche.style.gridTemplate = `minmax(0,1fr) / ${a}minmax(12rem,${b[1]}rem) 1px minmax(16rem,1fr)${z}`; }
    male();
  } gitter(); linksZeigen(); masse(); male(true);
}
function linksZeigen() {
  const l = L(), r = el('div', { klasse: 'reiter' }, el('div', { klasse: 'gruppe' }, [['ordner', 'Ordner'], ['filter', 'Filter']].map(([k, n]) => el('button', { type: 'button', klasse: 'k' + (l.links === k ? ' an' : ''), 'aria-pressed': String(l.links === k), onclick: () => { setzeL({ links: k }); linksZeigen(); } }, t(n))))), oberkante = links.scrollTop;
  links.replaceChildren(r, l.links === 'filter' ? filterliste() : ordnerliste()); links.scrollTop = oberkante;
}
const ROLLE = { eingang: 'Posteingang', gesendet: 'Gesendet', entwurf: 'Entwürfe', papierkorb: 'Papierkorb', spam: 'Spam', archiv: 'Archiv' };
function ordnerliste() {
  const n = S.nav; if (!n) return el('div'); const zit = x => /[\s()"]/.test(x) ? `"${x}"` : x, da = S.text.trim(), konten = [...new Set(n.ordner.map(o => o.konto))];
  const zeile = (text, abfrage, anzahl, neu, titel) => el('button', { type: 'button', klasse: 'zeile' + (da === abfrage ? ' an' : ''), 'aria-current': da === abfrage ? 'true' : null, title: titel, onclick: () => { suche(abfrage); zeigeBereich('liste'); } }, el('span', {}, text), el('span', { klasse: 'zahl' }, neu > 0 && el('b', {}, t('{0} neu', zahl(neu))), neu > 0 && ' ', anzahl != null && zahl(anzahl)));
  return el('div', { klasse: 'nav' }, zeile(t('Alle Mails'), '', Z.stand.mails), zeile(t('Alle Posteingänge'), n.ordner.filter(o => o.rolle === 'eingang').map(o => `ordner:${zit(o.pfad)}`).filter((x, i, a) => a.indexOf(x) === i).join(' ODER '), null), zeile(t('Ungelesen'), 'ist:ungelesen'), zeile(t('Offene Fragen von mir'), 'ist:gesendet hat:frage ist:unbeantwortet', null, 0, t('Gesendete Mails mit einer Frage, auf die im Bestand keine Antwort liegt')),
    n.gespeichert.length > 0 && [el('h3', {}, t('Meine Suchen')), n.gespeichert.map(s => el('div', { klasse: 'paar' }, zeile(s.name, s.abfrage, null, 0, s.abfrage), el('button', { type: 'button', klasse: 'weg', 'aria-label': t('Gespeicherte Suche „{0}“ löschen', s.name), onclick: async () => { await ruf('suche_loeschen', { id: s.id }); await navigation(); melde(t('Suche entfernt. Mails sind davon nicht betroffen.')); } }, '✕')))],
    konten.map(k => [el('h3', {}, k), n.ordner.filter(o => o.konto === k).map(o => zeile(ROLLE[o.rolle] && !o.pfad.includes('/') ? t(ROLLE[o.rolle]) : o.pfad, konten.length > 1 ? `konto:${zit(k)} ordner:${zit(o.pfad)}` : `ordner:${zit(o.pfad)}`, o.anzahl, o.ungelesen, o.pfad))]), n.labels.length > 0 && [el('h3', {}, t('Labels')), n.labels.map(([l, z]) => zeile(l, `label:${zit(l)}`, z))]);
}
async function navigation() { S.nav = await ruf('navigation'); Z.stand = await ruf('stand'); linksZeigen(); }
document.addEventListener('navigation', navigation);

/* ---------- Einlesen */
async function einlesen() {
  const q = await quellenwahl(true), p = await ruf('probleme');
  const d = dialog(t('Mails einlesen'), el('div', { klasse: 'stapel' }, p.quellen.some(x => x.pfad !== 'ablage:') && el('div', { klasse: 'hinweis ruhig' }, knopf(t('Nach neuen Mails sehen'), async () => { await ruf('auffrischen'); d.close(); verfolge(); }, 'haupt'), t('Liest aus den bekannten Quellen nach. Schon Eingelesenes wird übersprungen.')), el('h3', {}, t('Weitere Quelle')), q.teil, q.weiter(async a => { await ruf('einlesen_starten', a); d.close(); verfolge(); }), el('p', { klasse: 'leise klein' }, t('Einzelne EML- oder MBOX-Dateien lassen sich auch einfach ins Fenster ziehen.')), lage(p)));
}
const ZUSTAND = { gelesen: 'durchsuchbar', teilweise: 'nur teilweise lesbar', ohne_text: 'Bild oder Scan ohne Text', verschluesselt: 'mit Passwort geschützt', fehler: 'beschädigt', nicht_unterstuetzt: 'Format nicht lesbar', zu_gross: 'zu groß', offen: 'noch nicht gelesen' };
const lage = p => el('details', {}, el('summary', {}, t('Was eingelesen ist')), el('div', { klasse: 'stapel', style: 'margin-top:.7rem' }, el('table', { klasse: 'hilfe' }, el('tbody', {}, p.quellen.map(q => el('tr', {}, el('td', {}, q.name), el('td', {}, mal(q.mails, 'Mail', 'Mails'), q.offen > 0 && ', ' + t('{0} Dateien noch nicht fertig', q.offen), el('div', { klasse: 'leise klein' }, q.pfad === 'ablage:' ? '' : q.pfad, ' ', wann(q.zuletzt)))))))
  , p.anhaenge.length > 0 && el('p', {}, t('Anhänge') + ': ' + p.anhaenge.map(a => `${zahl(a.anzahl)} ${t(ZUSTAND[a.zustand] || a.zustand)}`).join(', ')), p.probleme.length > 0 && [el('h3', {}, mal(p.probleme.length, 'Auffälligkeit beim Einlesen', 'Auffälligkeiten beim Einlesen')), el('ul', { klasse: 'klein stapel', style: 'gap:.4rem;max-height:14rem;overflow:auto' }, p.probleme.map(x => el('li', {}, x.text, el('div', { klasse: 'leise', style: 'overflow-wrap:anywhere' }, x.datei))))]));
let verfolgt = false;
async function verfolge() { if (verfolgt) return; verfolgt = true; let zuletzt = 0; try { for (;;) { const l = await ruf('lauf', {}, true); laufZeigen(l); if (!l?.aktiv) { verfolgt = false; await fertig(l); return; } if (l.zahl.neu - zuletzt > (zuletzt ? 5000 : 200) && flaeche) { zuletzt = l.zahl.neu; await navigation(); if (!S.text && S.erg?.mails < 200) await suche(null); } await new Promise(r => setTimeout(r, 700)); } } catch { verfolgt = false; } }
async function fertig(l) {
  if (!l) return; await navigation(); await suche(null); const e = l.ergebnis; if (!e) return;
  laufZeigen(null); melde(t(e.abgebrochen ? 'Angehalten. {0} neue Mails sind da, der Rest kommt beim nächsten Einlesen.' : 'Fertig: {0} neue Mails, {1} waren schon da.', zahl(e.neu), zahl(e.doppelt)) + (e.fremd_anzahl ? ' ' + t('{0} Dateien haben ein Format, das noch nicht lesbar ist (zum Beispiel Outlook PST).', e.fremd_anzahl) : '') + (e.nicht_erreichbar?.length ? ' ' + t('Nicht erreichbar: {0}.', e.nicht_erreichbar.join(', ')) : ''));
  if (!Z.stand.adressen_gefragt) adressfrage();
}
function laufZeigen(l) {
  const k = document.getElementById('lauf'); k.hidden = !l || (!l.aktiv && !l.fehler); if (k.hidden) return; if (l.aktiv && !verfolgt) verfolge();
  if (l.fehler) return k.replaceChildren(el('b', {}, t('Das Einlesen wurde abgebrochen')), el('p', {}, t(l.fehler)), knopf(t('Verstanden'), () => { k.hidden = true; }));
  const p = { sucht: 'Suche nach Mails …', liest: 'Mails werden eingelesen', ordnet: 'Gespräche werden geordnet', anhaenge: 'Anhänge werden gelesen', fertig: 'Fertig' }[l.phase];
  k.replaceChildren(el('div', { klasse: 'reihe' }, el('b', {}, t(p)), knopf(t(l.haelt ? 'Hält an …' : 'Anhalten'), () => ruf('anhalten'), 'rechts klein', { disabled: l.haelt })), l.von > 0 ? el('progress', { max: l.von, value: Math.min(l.menge, l.von), 'aria-label': t(p) }) : el('progress', { 'aria-label': t(p) }),
    el('div', { klasse: 'jetzt' }, l.phase === 'anhaenge' ? t('{0} von {1}', zahl(l.menge), zahl(l.von)) : t('{0} neue Mails', zahl(l.zahl.neu)), l.jetzt && ' · ' + l.jetzt), el('div', { klasse: 'jetzt' }, t('Lesen und Suchen geht schon währenddessen.')));
}
async function adressfrage() {
  const a = await ruf('adressen'); if (!a.vorschlag.length && !a.eigene.length) return;
  const an = new Set(a.eigene), mehr = el('input', { type: 'text', placeholder: 'name@anbieter.de' });
  const d = dialog(t('Welche Adressen gehören dir?'), el('div', { klasse: 'stapel' }, el('p', {}, t('Daran erkennt MailTrace, welche Mails du gesendet hast und welche deiner Fragen noch offen sind.')), el('div', {}, [...new Set([...a.eigene, ...a.vorschlag.map(v => v.adresse)])].map(x => el('label', { klasse: 'reihe', style: 'padding:.25rem 0' }, el('input', { type: 'checkbox', checked: an.has(x), onchange: e => { e.target.checked ? an.add(x) : an.delete(x); } }), x))), el('label', { klasse: 'feldzeile' }, el('span', {}, t('Weitere Adresse')), mehr), el('div', {}, knopf(t('Übernehmen'), async () => { await ruf('adressen', { setze: [...an, mehr.value] }); d.close(); await navigation(); suche(null); }, 'haupt'))));
}

/* ---------- Einstellungen */
function einstellungen() {
  const a = Z.ansicht, s = Z.stand, wahl = (k, l) => el('div', { klasse: 'gruppe' }, l.map(([v, n]) => el('button', { type: 'button', klasse: 'k' + (a[k] === v ? ' an' : ''), 'aria-pressed': String(a[k] === v), onclick: () => { ansichtAendern({ [k]: v }); d.close(); neuZeichnen(); einstellungen(); } }, n)));
  const l = L(), schalter = (k, n) => el('label', { klasse: 'reihe' }, el('input', { type: 'checkbox', checked: l.zeig[k], onchange: e => { setzeL({ zeig: { ...L().zeig, [k]: e.target.checked } }); ordne(); } }), t(n)), z = (n, ...k) => el('div', { klasse: 'feldzeile' }, el('span', {}, t(n)), k);
  const spr = a.sprache || document.documentElement.lang;
  const d = dialog(t('Einstellungen'), el('div', { klasse: 'stapel' }, z('Sprache', el('div', { klasse: 'gruppe' }, [['de', 'Deutsch'], ['en', 'English'], ['es', 'Español']].map(([v, n]) => el('button', { type: 'button', klasse: 'k' + (spr === v ? ' an' : ''), lang: v, onclick: () => { ansichtAendern({ sprache: v }); d.close(); neuZeichnen(); einstellungen(); } }, n)))),
    z('Farben', wahl('farbe', [['system', t('Wie der Rechner')], ['hell', t('Hell')], ['dunkel', t('Dunkel')]])), z('Zeilen in der Liste', wahl('dichte', [['kompakt', t('Kompakt')], ['normal', t('Normal')], ['luftig', t('Großzügig')]])),
    z('Schriftgröße', el('input', { type: 'range', min: 13, max: 24, step: 1, wert: a.schrift, 'aria-label': t('Schriftgröße'), oninput: e => { ansichtAendern({ schrift: +e.target.value }); if (flaeche) { ordne(); } } })),
    s?.offen && [z(t('Layout „{0}“', t(l.name)), schalter('links', 'Ordner und Filter zeigen'), schalter('kontext', 'Zusammenhang zeigen'), el('div', {}, knopf(t('Layout zurücksetzen'), () => { const x = { ...a.layouts }; delete x[a.layout]; ansichtAendern({ layouts: x }); d.close(); ordne(); }, 'still'))),
      z('Meine Adressen', el('div', { klasse: 'reihe' }, s.eigene.join(', ') || t('keine angegeben'), knopf(t('Ändern'), () => { d.close(); adressfrage(); }))),
      z('Bestand', el('p', { klasse: 'fundtext' }, `${s.pfad} (${mal(s.mails, 'Mail', 'Mails')}, ${groesse(s.groesse)}, ${t(s.verschluesselt ? 'verschlüsselt' : 'nicht verschlüsselt')})`), el('div', { klasse: 'reihe' }, knopf(t('Sicherung anlegen'), () => { d.close(); sichern(); }), knopf(t('Anderen Bestand öffnen'), async () => { await ruf('schliessen'); d.close(); S.text = ''; flaeche = null; Z.stand = await ruf('stand'); einstieg(); })))],
    el('p', { klasse: 'leise klein' }, `MailTrace ${s?.version}`)));
}
function neuZeichnen() { if (Z.stand?.offen) arbeitsplatz().then(nochmal); else if (Z.stand?.gesperrt) entsperren(Z.stand.gesperrt); else einstieg(); }
function sichern() { const d = dialog(t('Sicherung anlegen'), el('div', { klasse: 'stapel' }, el('p', {}, t('Am besten auf einen anderen Datenträger. Die Sicherung ist ein vollständiger Bestand mit demselben Passwort.')), !Z.stand.verschluesselt && el('p', { klasse: 'hinweis' }, t('Dieser Bestand hat kein Passwort. Auch die Sicherung ist dann für jeden lesbar.')), ordnerwaehler(async p => { melde(t('Sicherung läuft …')); const r = await ruf('sichern', { pfad: p }); d.close(); melde(t('Gesichert und geprüft: {0}', r.pfad)); }, t('Hierhin sichern')))); }

/* ---------- Tastatur, Hineinziehen */
document.addEventListener('keydown', e => {
  if (!flaeche || document.querySelector('dialog[open]')) return; const tippt = e.target.matches?.('input,select,textarea');
  if ((e.key === '/' && !tippt) || (e.key === 'f' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); const f = document.getElementById('suche'); f.focus(); f.select(); }
  else if (!tippt && !e.ctrlKey && !e.altKey && !e.metaKey && (e.key === 'j' || e.key === 'k')) weiter(e.key === 'j' ? 1 : -1);
});
const hatDatei = e => [...(e.dataTransfer?.types || [])].includes('Files'); let tiefe = 0;
document.addEventListener('dragenter', e => { if (hatDatei(e) && Z.stand?.offen) { tiefe++; document.body.dataset.ziehen = t('Hier loslassen: EML oder MBOX einlesen'); document.body.classList.add('zieht-datei'); } });
document.addEventListener('dragleave', e => { if (hatDatei(e) && --tiefe <= 0) { tiefe = 0; document.body.classList.remove('zieht-datei'); } });
document.addEventListener('dragover', e => e.preventDefault());
document.addEventListener('drop', async e => {
  e.preventDefault(); tiefe = 0; document.body.classList.remove('zieht-datei'); if (!Z.stand?.offen) return; let neu = 0, alt = 0, schlecht = 0;
  for (const f of e.dataTransfer.files) { try { const r = await antwort(await fetch('/api/ablegen?name=' + encodeURIComponent(f.name), { method: 'POST', headers: { 'X-MailTrace': '1' }, body: f })); neu += r.neu; alt += r.doppelt; schlecht += r.fehler; } catch { return; } }
  await navigation(); await suche(null); melde(t('Fertig: {0} neue Mails, {1} waren schon da.', zahl(neu), zahl(alt)) + (schlecht ? ' ' + t('{0} Dateien waren keine lesbaren Mails.', schlecht) : ''));
});
setInterval(() => { if (Z.stand && !verfolgt) ruf('lauf', {}, true).catch(() => {}); }, 40000);   // hält das Programm wach, solange das Fenster offen ist
los();
export { oben, umschalten };
