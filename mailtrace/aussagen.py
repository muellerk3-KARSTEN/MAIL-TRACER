"""Aussagen im eigenen Text einer Mail: Zusage, Bitte, Entscheidung, Widerruf, Vollzug. Regeln für Deutsch, Englisch, Spanisch.

Erkannt wird, was jemand schreibt, nicht was stimmt. Jeder Fund nennt Satz, Stelle und Regel und gilt als Hinweis,
bis ein Mensch ihn bestätigt. Berichtetes („man sagt“), Bedingtes („würde“) und Floskeln zählen nicht.
"""
from __future__ import annotations

import datetime as dt
import re

from . import erkennung
from .woerter import norm, stamm, zerlege

_ABK = re.compile(r"(?:\b(?:nr|no|nos|z\. ?b|ca|dr|prof|bzw|usw|etc|str|abs|art|inkl|zzgl|ggf|evtl|mr|mrs|ms|sr|sra|srta|st|vgl|tel|lfd|núm|num|d\. ?h|u\. ?a|i\. ?d\. ?r|fa|max|min|approx|dept|inc|ltd|co)|\b\d{1,2}|\b[A-Za-z])\.$", re.I)
_GRENZE = re.compile(r"(?<=[.!?…])[\"”“»)]*\s+(?=[A-ZÄÖÜÁÉÍÓÚÑ¿¡„\"«(0-9])|\n\s*\n|\n(?=\s*(?:[-•*–]|\d{1,2}[.)])\s)|(?<=[:;])\s*\n")


def saetze(text: str) -> list[tuple[int, int]]:
    aus, a = [], 0
    for m in _GRENZE.finditer(text):
        davor = text[max(0, m.start() - 12):m.start()]
        if "\n\n" not in m[0].replace(" ", "") and _ABK.search(davor):
            continue
        aus.append((a, m.start()))
        a = m.end()
    aus.append((a, len(text)))
    fertig = []
    for v, b in aus:
        while v < b and text[v].isspace():
            v += 1
        while b > v and text[b - 1].isspace():
            b -= 1
        if b - v >= 6:
            fertig.append((v, b))
    return fertig


def _r(*teile):
    return re.compile("|".join(f"(?:{t})" for t in teile), re.I | re.S)


BERICHTET = _r(r"\b(?:hie(?:ß|ss) es|angeblich|laut (?:de[rmn]|ihre[rm]|einer|\w+ung)|man sagt|sagten?|meinten?|früher|damals|soll(?:en)? (?:angeblich|wohl))\b", r"\b(?:they|he|she|people) (?:said|say|says|told|claims?|claimed)\b|\b(?:allegedly|supposedly|used to|reportedly)\b",
               r"\b(?:dijeron|dijo|dicen|decían|según|supuestamente|antes se)\b")
BEDINGT = _r(r"\b(?:würden?|könnten?|hätten?|falls|wenn|sofern|sollten? (?:sie|es|die|der|das))\b", r"\b(?:would|could|might|if|unless|in case)\b", r"\b(?:podría\w*|si (?:usted|no|lo|la|el)|en caso de)\b")
FLOSKEL = _r(r"\bbitte (?:beachten|denken sie|antworten sie nicht|nicht antworten|entschuldigen|haben sie verständnis|wenden sie sich|zögern sie nicht|finden sie|prüfen sie, ob (?:sie )?diese|drucken)|\bbevor sie (?:diese|die) (?:e-?)?mail|\bfür rückfragen stehe",
             r"\bplease (?:find|note|do not (?:hesitate|reply)|don't (?:hesitate|reply)|consider the environment|feel free|accept|see (?:the )?attach|be advised|disregard|ignore)|\bwill be (?:happy|glad|pleased) to\b|\blook(?:ing)? forward\b",
             r"\bno dude[ns]? en\b|\bpor favor,? no responda|\bquedamos a su disposición|\besperamos que\b")
# Etwas liegt dieser Mail bei. Das ist erst dann ein Vollzug, wenn es vorher zugesagt oder erbeten war.
BEILAGE = _r(r"\b(?:anbei|im anhang|in der anlage|als anlage|beigefügt\w*|beiliegend\w*|lieg(?:t|en) (?:dieser mail |diesem schreiben )?bei|hier (?:ist|sind|kommt|kommen) (?:der|die|das|ihr\w*|unser\w*|mein\w*))\b",
             r"\b(?:attached|enclosed|please find|here (?:is|are) (?:the|your|our|my)|i'?m sending you|i am sending you)\b", r"\b(?:adjunt[oa]s?|adjuntamos|en el adjunto|aquí (?:tiene|está|van?|le))\b")
_GESENDET_JETZT = re.compile(r"\b(?:sende|senden|schicke|schicken|übersende|übersenden|übermittle|übermitteln|reiche|reichen) (?:ich|wir)\b|\b(?:ich|wir) (?:sende|senden|schicke|schicken|übersende|übersenden|übermittle|übermitteln|reiche|reichen)\b|\b(?:i am|we are|i'm|we're) sending\b|\ble (?:envío|enviamos|mando|mandamos)\b", re.I)
SPAETER = re.compile(r"\b(?:bis|morgen|übermorgen|nächste\w*|kommende\w*|sobald|später|demnächst|in kürze|noch|am \d|ende (?:der|des)|innerhalb|spätestens|heute abend|by|tomorrow|next|later|soon|shortly|within|until|as soon as|mañana|próxim\w*|pronto|antes de|en breve|hasta|el \d)\b", re.I)
_VERB_DE = r"(?:schick|send|übersend|übermittl|liefer|überweis|zahl|bezahl|erstatt|übernehm|übernimm|kümmer|erledig|prüf|klär|bring|bestell|repariere?|erstell|bereite?|veranlass|organisier|hol|komm|ruf|mach|geb|gib|reich|besorg|bearbeit|korrigier|ersetz|unterschreib|unterzeichn|kündig|informier|reserv|halt|stell|verlänger)\w*"

REGELN: list[tuple[str, str, re.Pattern]] = []


def _regel(art, name, muster):
    REGELN.append((art, name, re.compile(muster, re.I | re.S)))


_regel("widerruf", "doch nicht", r"\b(?:nun|jetzt|leider)? ?doch (?:nicht|kein\w*)\b|\bnicht länger\b|\bnicht mehr (?:\w+ ){0,5}(?:möglich|liefern|leisten|anbieten|übernehmen|einhalten|halten|gelten|gültig)\b")
_regel("widerruf", "leider nicht", r"\bleider\b(?:\W+\w+){0,14}?\W+(?:nicht|kein\w*)\b(?:\W+\w+){0,8}?\W+(?:möglich|können|liefern|einhalten|übernehmen|erfüllen|halten|zusagen|genehmig\w+)\b|\bkönn(?:en|te)n? (?:wir|ich) leider (?:nicht|kein\w*)\b")
_regel("widerruf", "Einschränkung", r"\bkönnen?\b[^?]*\b(?:nur|lediglich)\b[^?]*\b(?:übernehmen|erstatten|zahlen|liefern|leisten|anbieten|tragen)\b|\bnicht (?:vollständig|in voller höhe)\b|\bcan only (?:cover|pay|refund|deliver|offer|accept)\b|\bsolo podemos (?:cubrir|pagar|entregar|ofrecer|abonar)\b")
_regel("widerruf", "Absage", r"\b(?:widerrufe|widerrufen|ziehen? (?:\w+ ){0,6}zurück|zurückgezogen|zurückziehen|storniere[nt]?|storniert|abgesagt|absagen|sagen? (?:\w+ ){1,6}ab\b|entfällt|entfallen|fällt (?:leider )?aus|hinfällig|gegenstandslos)\b")
_regel("widerruf", "Verschiebung", r"\b(?:verschieb(?:en|t|e)|verschoben|verzögert sich|verzögern sich|vertagt)\b")
_regel("widerruf", "withdrawal", r"\b(?:have to|has to|must|need to|had to|are|am|will|we|i) (?:\w+ )?(?:cancel|withdraw|revok|retract)\w*|\bno longer (?:able|possible|available|valid|offer|accept)\w*|\b(?:is|are|was|has been|have been) (?:cancel|withdraw|revok)\w*|\bunfortunately\b[^?]*\b(?:cannot|can't|unable|not able|won't|will not|not possible)\b|\bafter all\b[^?]*\bnot\b|\bnot\b[^?]*\bafter all\b")
_regel("widerruf", "postponement", r"\b(?:have to|has to|must|need to|had to|are|am|will|is|was|been) (?:\w+ )?(?:postpon|delay|reschedul)\w*")
_regel("widerruf", "retirada", r"\b(?:tenemos que|tengo que|debemos|debo|vamos a|voy a|hemos|he|queda|quedan|ha sido) (?:\w+ )?(?:retir|cancel|anul|suspend)\w+|\blamentablemente\b[^?]*\bno (?:podemos|puedo|es posible)\b|\bya no (?:podemos|puedo|es posible|ofrecemos|es válid\w)")
_regel("widerruf", "aplazamiento", r"\b(?:tenemos que|tengo que|debemos|debo|vamos a|voy a|hemos|he|queda|ha sido) (?:\w+ )?(?:aplaz|retras|pospon|pospuest)\w*|\bse (?:retrasa|aplaza)\b")
_regel("erledigt", "Vollzug", r"\b(?:habe|haben|hab|wurden?|ist|sind)\b[^?!]*\b(?:überwiesen|bezahlt|gezahlt|erledigt|verschickt|versandt|abgeschickt|gesendet|geliefert|zugestellt|abgeschlossen|unterschrieben|unterzeichnet|eingereicht|erstattet|behoben|repariert|übergeben|gekündigt|beantragt)\b|\b(?:zahlung|betrag|überweisung|geld)\b[^?!]*\beingegangen\b")
_regel("erledigt", "completion", r"\b(?:i|we|i've|we've|has|have|was|were)\b[^?!]*\b(?:paid|sent|shipped|delivered|completed|signed|transferred|submitted|resolved|fixed|refunded|repaired)\b")
_regel("erledigt", "cumplimiento", r"\b(?:he|hemos|ha|han)\s+(?:\w+\s){0,2}?(?:pagado|enviado|transferido|firmado|entregado|terminado|completado|abonado|devuelto|reparado|presentado)\b|\bya (?:está|están) (?:pagad|enviad|firmad|entregad)\w+")
_regel("bitte", "Bitte", r"\bbitte\b(?=(?:\W+\w+){2})|\b(?:ich|wir) bitten? (?:sie|dich|euch|um)\b|\b(?:könnten|können|würden) sie\b[^?]*\?|\b(?:könntest|kannst|würdest) du\b[^?]*\?|^(?:reichen|senden|schicken|melden|nennen|überweisen|bestätigen|prüfen|teilen|geben|unterschreiben|füllen|zahlen) sie\b")
_regel("bitte", "request", r"\bplease\s+\w+|\b(?:could|can|would) you\b[^?]*\?|\blet (?:me|us) know\b|\byou are (?:kindly )?(?:requested|asked) to\b|\bi need you to\b|\bwe need you to\b")
_regel("bitte", "petición", r"\bpor favor\b|\b(?:le|les|te|os) (?:rogamos|ruego|pedimos|pido|agradecería\w*|solicitamos)\b|¿(?:podría|puede|podrías|puedes)\w*\b")
_regel("entscheidung", "Entscheidung", r"\b(?:habe|haben|hat|wurden?|wird|werden|ist|sind)\b[^?!]*\b(?:entschieden|beschlossen|genehmigt|bewilligt|abgelehnt|freigegeben|zugestimmt|gebilligt)\b|\bstimmen? (?:ich |wir )?(?:\w+ ){0,5}zu\b(?! ?\d)|\b(?:bin|sind) (?:damit |mit \w+ \w+ )?einverstanden\b|\bbestätigen wir\b|\bwir bestätigen\b|\bbestätige ich\b|\bich bestätige\b")
_regel("entscheidung", "decision", r"\b(?:have|has|was|is|are|been) (?:\w+ )?(?:decided|approved|rejected|declined|granted)\b|(?:^|,\s*)approved\b|\b(?:i|we) (?:agree|approve|confirm|accept)\b|\bgo ahead\b")
_regel("entscheidung", "decisión", r"\bconfirm(?:amos|o)\b|\b(?:hemos|he|ha|han) (?:\w+ )?(?:decidido|aprobado|rechazado|concedido)\b|\bqueda (?:aprobad|confirmad|autorizad)\w\b|\b(?:estoy|estamos) de acuerdo\b|\baceptamos\b")
_regel("zusage", "werden", r"\b(?:ich werde|wir werden|werde ich|werden wir)\b(?!\W+(?:\w+\W+){0,3}(?:nicht|kein\w*|nie)\b)(?!\W+(?:\w+\W+){0,4}(?:gebeten|informiert,|gezwungen))")
_regel("zusage", "Gegenwart", rf"\b(?:ich|wir)\s+{_VERB_DE}\b(?!\W+(?:\w+\W+){{0,3}}(?:nicht|kein\w*)\b)|\b{_VERB_DE}\s+(?:ich|wir)\b(?!\W+(?:\w+\W+){{0,3}}(?:nicht|kein\w*)\b)|\b(?:melden?) (?:ich |wir )?(?:mich|uns)\b|\b(?:ich|wir) melden? (?:mich|uns)\b")
_regel("zusage", "Sie erhalten", r"\b(?:sie|du|ihr)\s+(?:erhalten|erhältst|erhaltet|bekommen|bekommst|bekommt|hören|hörst)\b|\b(?:erhalten|bekommen|hören) sie\b")
_regel("zusage", "Zusicherung", r"\b(?:ich|wir) (?:versprechen?|garantieren?|sichern? (?:\w+ ){1,4}zu|sagen? (?:\w+ ){1,5}(?:verbindlich )?zu\b)")
_regel("zusage", "will", r"\b(?:i|we)(?:'ll| will| shall)\b(?! (?:not|never|be (?:happy|glad|closed|away|out)))|\b(?:i'm|i am|we're|we are) going to\b|\byou(?:'ll| will) (?:receive|get|have|hear)\b|\b(?:i|we) (?:promise|guarantee|undertake)\b")
_regel("zusage", "futuro", r"\b(?!(?:pare|quer)\w)\w{2,}(?:aré|eré|iré|aremos|eremos|iremos|dré|dremos)\b|\b(?:voy|vamos) a \w+[aei]r(?:le|les|lo|la|te)?\b|\brecibirá[sn]?\b|\b(?:mantenemos|garantizamos|prometemos|nos comprometemos)\b")

STOPP = set("""der die das den dem des ein eine einen einem einer eines und oder aber mit von zum zur für auf aus bei bis nach über unter ihre ihren ihrem ihr ihnen sie ich wir uns mir mich mein meine meinen unser unsere unseren sich auch noch nur nicht kein keine wird werden wurde habe haben hat ist sind war bitte gern gerne heute morgen woche ende
the and for with from your you our this that will have has are not please been was were they their them its his her able know next week tomorrow today
geehrte geehrter geehrten freundlichen freundliche freundlichem grüße grüßen gruß hallo liebe lieber herzliche herzlichen viele vielen dank danke damen herren herr frau dear best regards kind sincerely thanks thank hello estimado estimada hola saludo saludos cordiales gracias atentamente
januar februar märz april juni juli august september oktober november dezember january february march june july october december enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre
los las una uno con por para del que sus les nos este esta favor hoy mañana semana han hemos usted ustedes""".split())
_ALLGEMEIN = {stamm(w) for w in "schicken senden übersenden bekommen erhalten geben machen werden können müssen send receive give make have need get enviar recibir dar hacer tener vollständig neu neue sache information anhang anlage attached mail email".split()}
SENDEN = re.compile(r"\b(?:schick|send|übersend|übermittl|reich|erhalten|bekomm|liefer|send|receive|deliver|provide|envi|mand|recib|entreg)\w*", re.I)
ZAHLEN = re.compile(r"\b(?:überweis|zahl|bezahl|begleich|erstatt|pay|paid|settle|transfer|refund|pag|abon|transfer)\w*", re.I)
AUSKUNFT = re.compile(r"\b(?:bestätig\w*|mitteil\w*|teilen sie|teil mir|rückmeld\w*|antwort\w*|bescheid|stellung|äußer\w*|nennen|sagen|confirm\w*|let (?:me|us) know|reply|respond|answer|tell|advise|comment|confirm\w+|respond\w+|contest\w+|dec\w+|inform\w+)\b", re.I)


def sachwoerter(satz: str) -> set[str]:
    return {s for w in zerlege(satz) if len(w) >= 4 and w not in ("mache", "machen", "übernehme", "übernehmen", "erledige", "erledigen", "kümmere", "kümmern") and not w.isdigit() and w not in STOPP and (s := stamm(w)) not in _ALLGEMEIN and len(s) >= 4}


def gemeinsam(a: set[str], b: set[str]) -> set[str]:
    """Gemeinsame Sache, auch als Teil eines zusammengesetzten Worts: Schaden und Sturmschaden, sign und signature."""
    return {x for x in a for y in b if x == y or (len(x) >= 4 and y.startswith(x)) or (len(y) >= 4 and x.startswith(y)) or (len(x) >= 5 and x in y) or (len(y) >= 5 and y in x)}


def _frist(satz: str, gesendet: str) -> str:
    f = erkennung.finde(satz, gesendet)
    tag = next((x["norm"] for x in f if x["art"] == "frist"), "") or next((x["norm"] for x in f if x["art"] == "datum" and x["norm"] >= gesendet[:10]), "")
    if tag or not gesendet:
        return tag
    d, s = dt.date.fromisoformat(gesendet[:10]), satz.lower()
    if m := re.search(r"\b(?:innerhalb (?:von )?|binnen |within |in den nächsten |in |dentro de |en )(\d{1,3}) (?:tagen?|days?|días)\b", s):
        return (d + dt.timedelta(int(m[1]))).isoformat()
    if re.search(r"\bübermorgen\b|\bday after tomorrow\b|\bpasado mañana\b", s):
        return (d + dt.timedelta(2)).isoformat()
    if re.search(r"\bmorgen\b|\btomorrow\b|\bmañana\b", s) and not re.search(r"\bguten morgen\b|\bpor la mañana\b", s):
        return (d + dt.timedelta(1)).isoformat()
    if re.search(r"\b(?:nächste[rn]?|kommende[rn]?) woche\b|\bnext week\b|\bla (?:próxima semana|semana que viene)\b", s):
        return (d + dt.timedelta(11 - d.weekday())).isoformat()
    if re.search(r"\bende (?:der|dieser) woche\b|\bend of (?:the|this) week\b|\bdiese woche\b|\bthis week\b|\besta semana\b", s):
        return (d + dt.timedelta(max(0, 4 - d.weekday()))).isoformat()
    if re.search(r"\bende (?:des|dieses) monats\b|\bend of (?:the|this) month\b|\bfin(?:al)? de mes\b", s):
        return ((d.replace(day=28) + dt.timedelta(4)).replace(day=1) - dt.timedelta(1)).isoformat()
    return ""


def finde(text: str, gesendet: str = "", mit_anhang: bool = False) -> list[dict]:
    """Je Satz höchstens eine Aussage: {art, text, von, bis, regel, frist}. art „beilage“ zählt nur im Zusammenhang."""
    aus = []
    for v, b in saetze(text[:60_000]):
        roh = text[v:b]
        s = re.sub(r"\s+", " ", roh)
        if len(s) > 900 or BERICHTET.search(s):
            continue
        beilage = bool(BEILAGE.search(s)) or (mit_anhang and _GESENDET_JETZT.search(s) and not SPAETER.search(s))
        floskel = FLOSKEL.search(s)
        bedingt = BEDINGT.search(s)
        frage = s.endswith("?")
        fund = None
        for art, name, muster in REGELN:
            if art in ("zusage", "bitte") and floskel or art == "zusage" and (bedingt or frage or beilage) or art in ("erledigt", "entscheidung", "widerruf") and (frage or bedingt):
                continue
            m = muster.search(s)
            if not m or (art == "erledigt" and re.search(r"\b(?:nicht|noch kein\w*|not|n't|never|no (?:he|hemos|ha))\b", s, re.I)):
                continue
            if name == "Sie erhalten" and not SPAETER.search(s) and not re.search(r"\bvon (?:mir|uns)\b", s, re.I):
                continue
            if name == "Gegenwart" and not SPAETER.search(s) and not re.search(r"\b(?:übern[ei]hm|kümmer|erstatt|gern|melden? (?:ich |wir )?(?:mich|uns)|liefer|mach)\w*", s, re.I):
                continue          # „Ich schicke dir Grüße“ ist noch keine Zusage
            # „Bitte bestätigen Sie, dass wir liefern“: Es zählt, was der Satz verlangt.
            if art in ("entscheidung", "erledigt", "widerruf") and re.search(r"\bbitte\b|\bplease\b|\bpor favor\b", s, re.I) and not re.search(r"\bleider\b|\bunfortunately\b", s, re.I):
                continue
            fund = (art, name)
            break
        if not fund and beilage:
            fund = ("beilage", "Anlage")
        if fund:
            aus.append({"art": fund[0], "text": s, "von": v, "bis": b, "regel": fund[1], "frist": _frist(s, gesendet) if fund[0] in ("zusage", "bitte", "widerruf", "entscheidung") else ""})
    return aus


def verspricht_anhang(text: str) -> bool:
    return bool(BEILAGE.search(text))


__all__ = ["finde", "saetze", "sachwoerter", "gemeinsam", "norm"]
