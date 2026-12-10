"""Lexicon, UK/US spelling normalization, inflection mapping, and Zipf frequency helpers
for D:\\English\\reading-site.

Reads directly from:
  - D:\\English\\typing-app\\exports\\dictionary\\site\\data.js  (9,142 headwords + z band)
  - D:\\English\\stories\\words.tsv                              (status: new/known)
Computes Zipf frequencies for non-dictionary words via `wordfreq`.
"""
import csv
import json
import re
from pathlib import Path

try:
    from wordfreq import zipf_frequency as _wf_zipf
except ImportError:
    _wf_zipf = None

ROOT = Path(__file__).resolve().parent.parent
DICT_JS = ROOT.parent / "typing-app" / "exports" / "dictionary" / "site" / "data.js"
WORDS_TSV = ROOT.parent / "stories" / "words.tsv"

# Common function/number tokens excluded from "missing" reports.
FREE = set("""a an i one two three four five six seven eight nine ten tens eleven twelve thirteen fourteen fifteen sixteen
seventeen eighteen nineteen twenty twenties thirty thirties forty forties fifty fifties sixty sixties seventy seventies
eighty eighties ninety nineties hundred hundreds thousand thousands million millions billion billions trillion
first second third fourth fifth sixth seventh eighth ninth tenth
a.m p.m am pm ok okay etc e.g i.e vs per via non pre post re co sub semi mid ex pro anti
mr mrs ms dr prof sr jr st
jan feb mar apr jun jul aug sep sept oct nov dec
st nd rd th""".split())

HYPHEN_PREFIXES = set("""non pre post anti co re sub inter intra multi over under out mis un self semi micro macro
bio eco geo neuro socio pseudo quasi meta hyper ultra super mid ex pro trans counter extra cross neo proto pan
mono bi tri poly omni auto tele cyber hydro thermo electro photo aero agro astro de""".split())

TOKEN = re.compile(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*")
NOT_FORMS = {"bit"}

IRREG = {
    "tear": ["tore", "torn"], "die": ["died", "dying"], "shake": ["shook", "shaken"], "bleed": ["bled"],
    "hang": ["hung"], "sweep": ["swept"], "breathe": ["breathing"], "wear": ["wore"], "lie": ["lay", "lying"],
    "children": ["children"], "mister": ["mr"], "fly": ["flew", "flies"], "ring": ["rang", "rung"],
    "sink": ["sank", "sunk"], "lead": ["led"], "feel": ["felt"], "lose": ["lost"], "hold": ["held"],
    "hurt": ["hurt"], "marry": ["married"], "bear": ["born", "borne"], "grandchild": ["grandchildren"], "fall": ["fell"],
}

_IRR = """be was were been being am is are|become became|go went gone goes|come came|take took taken|give gave given|do did does done|
have had has|drink drank drunk|bring brought|meet met|make made|get got gotten|see saw seen|say said|tell told|
think thought|know knew known|find found|leave left|eat ate eaten|buy bought|sell sold|teach taught|catch caught|
fight fought|run ran|swim swam swum|sing sang sung|begin began begun|write wrote written|ride rode ridden|
drive drove driven|speak spoke spoken|break broke broken|choose chose chosen|forget forgot forgotten|
freeze froze frozen|steal stole stolen|wake woke woken|hide hid hidden|bite bit bitten|fall fell fallen|
feel felt|keep kept|sleep slept|sweep swept|weep wept|lend lent|send sent|spend spent|build built|
lose lost|hold held|stand stood|understand understood|sit sat|win won|hang hung|dig dug|stick stuck|
strike struck|sting stung|swing swung|light lit|lead led|feed fed|bleed bled|flee fled|shoot shot|
pay paid|lay laid|lie lay lain lying|hear heard|mean meant|draw drew drawn|grow grew grown|throw threw thrown|
blow blew blown|fly flew flown flies|show showed shown|wear wore worn|tear tore torn|bear bore born borne|
shake shook shaken|rise rose risen|arise arose arisen|seek sought|bind bound|grind ground|
deal dealt|dream dreamt dreamed|burn burnt|learn learnt|spell spelt|spill spilt|smell smelt|
dwell dwelt|kneel knelt|lean leant|leap leapt|spoil spoilt|forbid forbade forbidden|forgive forgave forgiven|
foresee foresaw foreseen|overcome overcame|overtake overtook overtaken|undergo underwent undergone|
undertake undertook undertaken|withdraw withdrew withdrawn|withstand withstood|uphold upheld|
prove proven|sew sewn|sow sown|mow mown|swell swollen|strive strove striven|thrive throve thriven|
weave wove woven|tread trod trodden|wring wrung|slay slew slain|shrink shrank shrunk|stink stank stunk|
cling clung|fling flung|sling slung|slink slunk|
child children|man men|woman women|tooth teeth|foot feet|mouse mice|person people|wife wives|knife knives|
life lives|leaf leaves|thief thieves|half halves|shelf shelves|ox oxen|goose geese|crisis crises|
analysis analyses|phenomenon phenomena|criterion criteria|medium media|datum data|stimulus stimuli|
fungus fungi|cactus cacti|nucleus nuclei|thesis theses|hypothesis hypotheses|index indices indexes|
bacterium bacteria|stratum strata|spectrum spectra|larva larvae|alga algae|formula formulae|
matrix matrices|axis axes|diagnosis diagnoses|emphasis emphases|synthesis syntheses|basis bases|
oasis oases|appendix appendices|curriculum curricula|memorandum memoranda|millennium millennia|
good better best|bad worse worst|far further farther|little less least|many more most"""

IRREG_ALL = {}
for _grp in _IRR.replace("\n", "").split("|"):
    _ws = _grp.split()
    if _ws:
        IRREG_ALL.setdefault(_ws[0], set()).update(_ws[1:])

# Explicit UK -> US spelling table (plus systematic suffix rules below).
UK_TO_US_EXACT = {
    "sceptic": "skeptic", "sceptical": "skeptical", "scepticism": "skepticism",
    "programme": "program", "programmes": "programs", "programmed": "programmed", "programming": "programming",
    "defence": "defense", "defences": "defenses", "offence": "offense", "offences": "offenses",
    "licence": "license", "licences": "licenses", "practise": "practice", "practised": "practiced", "practising": "practicing",
    "pretence": "pretense", "grey": "gray", "greys": "grays", "greyish": "grayish",
    "ageing": "aging", "artefact": "artifact", "artefacts": "artifacts",
    "archaeology": "archeology", "archaeological": "archeological", "archaeologist": "archeologist", "archaeologists": "archeologists",
    "aluminium": "aluminum", "tyre": "tire", "tyres": "tires", "kerb": "curb", "kerbs": "curbs",
    "cheque": "check", "cheques": "checks", "pyjamas": "pajamas", "storey": "story", "storeys": "stories",
    "plough": "plow", "ploughs": "plows", "ploughed": "plowed", "ploughing": "plowing",
    "mould": "mold", "moulds": "molds", "moulded": "molded", "moulding": "molding",
    "moult": "molt", "moulting": "molting", "smoulder": "smolder", "smouldering": "smoldering",
    "jewellery": "jewelry", "woollen": "woolen", "marvellous": "marvelous",
    "fulfil": "fulfill", "fulfils": "fulfills", "fulfilment": "fulfillment",
    "enrol": "enroll", "enrols": "enrolls", "enrolment": "enrollment",
    "skilful": "skillful", "skilfully": "skillfully", "wilful": "willful", "instil": "instill", "distil": "distill",
    "manoeuvre": "maneuver", "manoeuvres": "maneuvers", "manoeuvring": "maneuvering",
    "foetus": "fetus", "foetal": "fetal", "paediatric": "pediatric", "paediatrics": "pediatrics",
    "anaemia": "anemia", "anaemic": "anemic", "anaesthetic": "anesthetic", "haemorrhage": "hemorrhage",
    "leukaemia": "leukemia", "diarrhoea": "diarrhea", "oestrogen": "estrogen", "oesophagus": "esophagus",
    "storeyed": "storied", "judgement": "judgment", "judgements": "judgments",
    "acknowledgement": "acknowledgment", "acknowledgements": "acknowledgments",
    "focussed": "focused", "focussing": "focusing", "benefitted": "benefited", "benefitting": "benefiting",
    "biassed": "biased", "unbiassed": "unbiased", "worshipped": "worshiped", "worshipping": "worshiping",
    "counselled": "counseled", "counselling": "counseling", "counsellor": "counselor", "counsellors": "counselors",
    "travelled": "traveled", "travelling": "traveling", "traveller": "traveler", "travellers": "travelers",
    "cancelled": "canceled", "cancelling": "canceling", "labelled": "labeled", "labelling": "labeling",
    "modelled": "modeled", "modelling": "modeling", "remodelled": "remodeled", "remodelling": "remodeling",
    "signalled": "signaled", "signalling": "signaling", "levelled": "leveled", "levelling": "leveling",
    "fuelled": "fueled", "fuelling": "fueling", "rivalled": "rivaled", "rivalling": "rivaling",
    "channelled": "channeled", "channelling": "channeling", "tunnelled": "tunneled", "tunnelling": "tunneling",
    "equalled": "equaled", "equalling": "equaling", "dialled": "dialed", "dialling": "dialing",
    "quarrelled": "quarreled", "quarrelling": "quarreling", "marvelling": "marveling", "marvelled": "marveled",
    "totalled": "totaled", "totalling": "totaling", "spiral": "spiral", "spiralled": "spiraled", "spiralling": "spiraling",
    "catalogue": "catalog", "catalogues": "catalogs", "catalogued": "cataloged",
    "dialogue": "dialog", "dialogues": "dialogs", "analogue": "analog", "analogues": "analogs",
    "monologue": "monolog", "prologue": "prolog", "epilogue": "epilog",
    "analyse": "analyze", "analysed": "analyzed", "analysing": "analyzing", "analyses": "analyzes",
    "paralyse": "paralyze", "paralysed": "paralyzed", "paralysing": "paralyzing",
    "catalyse": "catalyze", "catalysed": "catalyzed", "catalysing": "catalyzing",
}


def uk_variants(tok: str):
    """Generate likely US equivalents of a British spelling token."""
    out = []
    if tok in UK_TO_US_EXACT:
        out.append(UK_TO_US_EXACT[tok])
    # -our -> -or (colour, behaviour, favour, labour, neighbour, harbour, humour, honour, vigour, flavour...)
    if "our" in tok and len(tok) >= 5:
        v = re.sub(r"our(?=$|s$|ed$|ing$|ful$|less$|able$|ite$|ites$|hood$)", "or", tok)
        if v != tok:
            out.append(v)
    # -ise / -ised / -ising / -iser / -isation -> -ize...
    for suf_uk, suf_us in [
        ("isation", "ization"), ("isations", "izations"),
        ("ised", "ized"), ("ising", "izing"), ("iser", "izer"), ("isers", "izers"),
        ("ises", "izes"), ("ise", "ize"),
    ]:
        if tok.endswith(suf_uk) and len(tok) > len(suf_uk) + 2:
            out.append(tok[:-len(suf_uk)] + suf_us)
            break
    # -re -> -er (centre, metre, kilometre, centimetre, millimetre, litre, theatre, fibre, sombre, spectre, calibre)
    for suf_uk, suf_us in [("res", "ers"), ("red", "ered"), ("ring", "ering"), ("re", "er")]:
        if tok.endswith(suf_uk) and len(tok) >= 5:
            stem = tok[:-len(suf_uk)]
            if stem and stem[-1] in "tbcdfgpv":
                out.append(stem + suf_us)
            break
    # -lled / -lling / -ller -> -led / -ling / -ler
    for suf_uk, suf_us in [("lled", "led"), ("lling", "ling"), ("ller", "ler"), ("llers", "lers")]:
        if tok.endswith(suf_uk) and len(tok) > len(suf_uk) + 2:
            out.append(tok[:-len(suf_uk)] + suf_us)
            break
    # -ogue -> -og
    if tok.endswith("ogue") and len(tok) >= 6:
        out.append(tok[:-2])
    return out


def forms(w: str):
    """Inflected forms a dictionary headword can take."""
    w = w.lower()
    out = {w, w + "s", w + "es", w + "ed", w + "d", w + "ing", w + "ings", w + "'s", w + "er", w + "est", w + "r", w + "st", w + "ly"}
    if w.endswith("y") and len(w) > 2:
        out |= {w[:-1] + "ies", w[:-1] + "ied", w[:-1] + "ier", w[:-1] + "iest", w[:-1] + "ily"}
    if w.endswith("e") and len(w) > 2:
        out |= {w[:-1] + "ing", w[:-1] + "ings", w[:-1] + "y"}
    if w.endswith("ic"):
        out.add(w + "ally")
    if re.search(r"[^aeiou][aeiou][bdgklmnprtz]$", w) and len(w) >= 3:
        c = w[-1]
        out |= {w + c + "ed", w + c + "ing", w + c + "ings", w + c + "er", w + c + "est"}
    if w.endswith("f"):
        out.add(w[:-1] + "ves")
    if w.endswith("fe"):
        out.add(w[:-2] + "ves")
    out |= set(IRREG.get(w, []))
    out |= IRREG_ALL.get(w, set())
    return out


def load_dictionary():
    """Return (heads_set, meta_dict) from data.js."""
    if not DICT_JS.exists():
        print(f"!! dictionary data not found: {DICT_JS}")
        return set(), {}
    s = DICT_JS.read_text(encoding="utf-8")
    data = json.loads(s[s.index("=") + 1:].strip().rstrip(";"))
    heads = set()
    meta = {}
    for e in data["e"]:
        k = e["w"].lower()
        heads.add(k)
        if k not in meta:
            meta[k] = {
                "w": e["w"],
                "p": e.get("p", ""),
                "vi": e.get("vi", ""),
                "z": e.get("z", ""),
                "u": e.get("u", ""),
                "own": e.get("own", True),
            }
    return heads, meta


def load_unknown():
    """Return (unknown_set, tsv_meta) from stories/words.tsv."""
    if not WORDS_TSV.exists():
        print(f"!! words.tsv not found: {WORDS_TSV}")
        return set(), {}
    unk = set()
    tsv = {}
    with WORDS_TSV.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            k = r["word"].lower()
            tsv[k] = r
            if r.get("status") == "new":
                unk.add(k)
    return unk, tsv


def zipf_band(z: float):
    if z >= 4.0:
        return "c"
    if z >= 3.0:
        return "m"
    return "r"


def word_zipf(tok: str):
    """Return (zipf_float_2dp, band) using wordfreq; checks UK->US & singular fallbacks for accuracy."""
    if _wf_zipf is None:
        return 0.0, "r"
    k = tok.lower().replace("’", "'")
    cands = [k] + uk_variants(k)
    if k.endswith("ies") and len(k) > 4:
        cands.append(k[:-3] + "y")
    elif k.endswith("es") and len(k) > 4:
        cands.append(k[:-2])
    elif k.endswith("s") and len(k) > 3 and not k.endswith("ss"):
        cands.append(k[:-1])
    if k.endswith("ed") and len(k) > 4:
        cands.extend([k[:-2], k[:-1]])
    if k.endswith("ing") and len(k) > 5:
        cands.extend([k[:-3], k[:-3] + "e"])
    best = max(_wf_zipf(c, "en") for c in cands)
    z = round(float(best), 2)
    return z, zipf_band(z)


class Lexicon:
    def __init__(self, heads, unknown):
        self.heads = heads
        self.unknown = unknown
        self.by_form = {}
        for h in heads:
            if " " in h:
                continue
            for f in forms(h):
                if f != h:
                    self.by_form.setdefault(f, set()).add(h)
        self.irr = {}
        for base, fs in IRREG_ALL.items():
            for f in fs:
                self.irr.setdefault(f, set()).add(base)
        self._cache = {}

    def _direct(self, tok: str):
        if tok in NOT_FORMS and tok not in self.heads:
            return []
        if tok in self.heads:
            more = sorted(b for b in self.irr.get(tok, ()) if b in self.heads and b != tok)
            return [tok] + more
        cs = [h for h in self.by_form.get(tok, ()) if h in self.heads]
        if len(cs) > 1:
            cs = [h for h in cs if len(h) > 2] or cs
        return sorted(cs, key=lambda h: (len(tok) - len(h), h))[:3]

    def candidates(self, tok: str):
        tok = tok.lower().replace("’", "'")
        if tok in self._cache:
            return self._cache[tok]
        out = self._direct(tok)
        if not out and tok.endswith("'s") and len(tok) > 2:
            out = self._direct(tok[:-2])
        if not out:
            for v in uk_variants(tok):
                out = self._direct(v)
                if out:
                    break
        self._cache[tok] = out
        return out

    def is_unknown(self, tok: str):
        cs = self.candidates(tok)
        return bool(cs) and all(c in self.unknown for c in cs)

    def is_covered_hyphen(self, tok: str):
        """True if a hyphenated token is made of dictionary words / common prefixes (so not truly missing)."""
        if "-" not in tok:
            return False
        parts = [p for p in tok.lower().split("-") if p]
        if len(parts) < 2:
            return False
        return all(p in FREE or p in HYPHEN_PREFIXES or bool(self.candidates(p)) for p in parts)


def tokens_of(text: str):
    return [m.group(0) for m in TOKEN.finditer(text) if not _touches_non_ascii(text, m)]


def _touches_non_ascii(text: str, m):
    a, b = m.start(), m.end()
    return (a > 0 and text[a - 1].isalpha() and not text[a - 1].isascii()) or \
           (b < len(text) and text[b].isalpha() and not text[b].isascii())


def is_name(text: str, m):
    w = m.group(0)
    # Mixed-case brand/acronym tokens like e-NABLE, iPhone, non-REM
    if any(ch.isupper() for ch in w[1:]):
        return True
    if not w[0].isupper() or w == "I" or w.startswith("I'") or w.startswith("I’"):
        return False
    # All-caps acronym like DNA, UNESCO, NREM, REM, LDL, GDP
    if len(w) >= 2 and w.isupper():
        return True
    before = text[:m.start()].rstrip(" \t\"'“‘(")
    return bool(before) and before[-1] not in ".!?:\n"
