"""Build BOTH:
  - index.html  (Public build for GitHub Pages: text/*.md — NO copyrighted Cambridge text)
  - local.html  (Local-only build, gitignored: text/*.md + 60 Cambridge 16-20 passages)

Run from D:\\English\\reading-site:
  python _tools/build.py
"""
import glob
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lexicon as lx

ROOT = Path(__file__).resolve().parent.parent
TEXT_DIR = ROOT / "text"
CAM_DIR = ROOT.parent / "reading-by-anti" / "cambridge-ielts-books"
TEMPLATE = ROOT / "_tools" / "reader.html"
GLOSSARY_PATH = ROOT / "_tools" / "extra_glossary.json"

sys.stdout.reconfigure(encoding="utf-8")


def load_extra_glossary():
    """Optional master glossary {word_lower: {ipa, p, vi}} used as fallback (especially for local Cambridge passages)."""
    if not GLOSSARY_PATH.exists():
        return {}
    try:
        return json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def split_sentences(text: str):
    """Split a paragraph into sentences (preserving trailing spaces), avoiding abbreviations like Mr./Dr./e.g."""
    parts = re.findall(r"[^.!?]+(?:[.!?]+[\"'’”)\]]*\s*|$)", text) or [text]
    out = []
    for p in parts:
        if not p:
            continue
        if out and re.search(r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|St|vs|etc|Fig|No|Vol|approx|e\.g|i\.e)\.|(?:\([A-Z]\)|^[A-Z])\.)$", out[-1].rstrip()):
            out[-1] += p
        else:
            out.append(p)
    return out


def parse_passage_md(path: Path):
    """Parse a reading passage markdown file in text/:
        # Title
        <!-- group: ... | level: ... | lesson: ... | source: ... -->

        English paragraph...
        = Vietnamese translation of paragraph (optional)

        ## Extra words
        word | pos | vietnamese meaning
    """
    raw = path.read_text(encoding="utf-8")
    lines = raw.strip().splitlines()
    title = lines[0].lstrip("# ").strip() if lines else path.stem
    meta = {}
    start_idx = 1
    while start_idx < len(lines) and not lines[start_idx].strip():
        start_idx += 1
    if start_idx < len(lines):
        mm = re.match(r"^<!--\s*(.*?)\s*-->$", lines[start_idx].strip())
        if mm:
            for part in mm.group(1).split("|"):
                if ":" in part:
                    k, v = part.split(":", 1)
                    meta[k.strip().lower()] = v.strip()
            start_idx += 1

    section = "body"
    blocks = []
    extra = []
    en_lines, vi_lines = [], []

    def flush():
        if en_lines:
            blocks.append(("\n".join(en_lines), "\n".join(vi_lines)))
        en_lines.clear()
        vi_lines.clear()

    for line in lines[start_idx:] + [""]:
        s = line.strip()
        if s.startswith("## "):
            flush()
            name = s[3:].strip().lower()
            section = "extra" if name.startswith("extra") else name
            continue
        if section == "body":
            if not s:
                flush()
            elif s.startswith("="):
                vi_lines.append(s[1:].strip())
            else:
                en_lines.append(line.rstrip())
        elif section == "extra" and s:
            parts = [x.strip() for x in s.split("|")]
            if len(parts) >= 4:
                extra.append({"w": parts[0], "i": parts[1].strip("/"), "p": parts[2], "vi": parts[3]})
            elif len(parts) == 3:
                extra.append({"w": parts[0], "i": "", "p": parts[1], "vi": parts[2]})
    flush()

    pid = path.stem
    series = "reading" if re.match(r"^R\d{2}-\d+$", pid) else "custom"
    group = meta.get("group", "Bài tự nạp" if series == "custom" else "Reading")
    return {
        "id": pid,
        "series": series,
        "group": group,
        "title": title,
        "level": meta.get("level", ""),
        "lesson": meta.get("lesson", ""),
        "warn": False,
        "blocks": blocks,
        "extra": extra,
    }


def load_cambridge_passages():
    """Extract all 60 Cambridge 16-20 passages directly from reading-by-anti/cambridge-ielts-books/ (LOCAL ONLY)."""
    items = []
    if not CAM_DIR.exists():
        print(f"!! Cambridge folder not found: {CAM_DIR}")
        return items
    for f in sorted(glob.glob(str(CAM_DIR / "cambridge-*" / "reading-test-*.md"))):
        p = Path(f)
        bm = re.search(r"cambridge-(\d+)", p.parent.name)
        tm = re.search(r"reading-test-(\d+)", p.stem)
        if not bm or not tm:
            continue
        book = int(bm.group(1))
        test = int(tm.group(1))
        raw = p.read_text(encoding="utf-8")
        parts = re.split(r"^##\s+READING PASSAGE\s+(\d+)\s*$", raw, flags=re.M)
        for k in range(1, len(parts), 2):
            pnum = int(parts[k])
            chunk = parts[k + 1]
            body = re.split(
                r"\n---\s*\n+###\s+Questions|\n###\s+Questions|\n####\s+Questions",
                chunk,
                maxsplit=1,
            )[0].strip()
            lines = [l for l in body.splitlines()]
            title = f"Cam {book} Test {test} · Passage {pnum}"
            body_lines = []
            got_title = False
            for l in lines:
                s = l.strip()
                if not got_title and s.startswith("### "):
                    title = s[4:].strip()
                    got_title = True
                    continue
                body_lines.append(l)
            clean = "\n".join(body_lines).strip()
            clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", clean)
            clean = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", clean)
            blocks = [(re.sub(r"\s*\n\s*", " ", blk.strip()), "") for blk in re.split(r"\n\s*\n", clean) if blk.strip()]
            is_mock = book >= 19
            items.append({
                "id": f"C{book}T{test}P{pnum}",
                "series": "cam_mock" if is_mock else "cam_train",
                "group": f"Cambridge {book}" + (" (Thi thử)" if is_mock else ""),
                "title": title,
                "level": f"T{test} · Passage {pnum}",
                "lesson": f"Cambridge IELTS {book} · Test {test}",
                "warn": is_mock,
                "blocks": blocks,
                "extra": [],
            })
    return items


def analyze_passage(item, lex, dict_meta, tsv_meta, glossary=None):
    """Build passage payload + word lists (new & missing with Zipf + IPA + POS + VI)."""
    blocks = item["blocks"]
    extra = item["extra"]
    extra_map = {e["w"].lower(): e for e in extra}
    glossary = glossary or {}

    paras = []
    en_all_parts = []
    for en, vi in blocks:
        quote = en.startswith(">")
        raw_en = re.sub(r"^> ?", "", en, flags=re.M)
        sents = split_sentences(raw_en)
        en_all_parts.append(raw_en)
        paras.append([1 if quote else 0, sents, vi] if vi else [1 if quote else 0, sents])

    english = "\n\n".join(en_all_parts)
    toks = lx.tokens_of(english)
    names = {m.group(0).lower().replace("’", "'") for m in lx.TOKEN.finditer(english) if lx.is_name(english, m)}
    lower_seen = {t.lower().replace("’", "'") for t in toks if not t[0].isupper()}

    new_list, new_seen = [], set()
    miss_list, miss_seen = [], set()

    for t in toks:
        k = t.lower().replace("’", "'")
        if len(k) <= 1 or k in lx.FREE or "'" in k:
            continue
        is_cap_only = t[0].isupper() and k not in lower_seen
        if is_cap_only or any(ch.isupper() for ch in t[1:]):
            continue
        cs = lex.candidates(k)
        if cs:
            if lex.is_unknown(k):
                head = cs[0]
                if head not in new_seen:
                    new_seen.add(head)
                    dm = dict_meta.get(head, {})
                    tm = tsv_meta.get(head, {})
                    zf = float(tm.get("zipf") or 0.0) if tm.get("zipf") else lx.word_zipf(head)[0]
                    zb = dm.get("z") or lx.zipf_band(zf)
                    new_list.append({
                        "w": dm.get("w") or tm.get("word") or head,
                        "p": dm.get("p") or tm.get("pos") or "",
                        "vi": dm.get("vi") or tm.get("vi") or "",
                        "z": zb,
                        "zf": round(zf, 2),
                    })
        elif not lex.is_covered_hyphen(k):
            if k not in miss_seen:
                miss_seen.add(k)
                zf, zb = lx.word_zipf(k)
                ex = extra_map.get(k)
                gl = glossary.get(k)
                entry = {"w": k, "z": zb, "zf": zf}
                ipa = (ex.get("i") if ex else "") or (gl.get("ipa") if gl else "")
                pos = (ex.get("p") if ex else "") or (gl.get("p") if gl else "")
                vi = (ex.get("vi") if ex else "") or (gl.get("vi") if gl else "")
                if ipa:
                    entry["i"] = ipa
                if pos:
                    entry["p"] = pos
                if vi:
                    entry["vi"] = vi
                miss_list.append(entry)

    # Sort missing words by Zipf frequency descending (most useful IELTS words first!)
    miss_list.sort(key=lambda x: (-x["zf"], x["w"]))

    extra_only = [e for e in extra if e["w"].lower() not in miss_seen]

    return {
        "id": item["id"],
        "series": item["series"],
        "group": item["group"],
        "title": item["title"],
        "level": item["level"],
        "lesson": item["lesson"],
        "hasVi": any(bool(vi) for _, vi in blocks),
        "warn": item["warn"],
        "words": len(toks),
        "p": paras,
        "new": new_list,
        "miss": miss_list,
        "extra": extra_only,
    }


def build_index(passages, lex, dict_meta, unk_set):
    """Compact lookup & highlight index for reader.html."""
    lexmap = {}
    unk_forms = {}
    miss_forms = {}
    seen = {}

    for ps in passages:
        text = " ".join(s for para in ps["p"] for s in para[1])
        toks = lx.tokens_of(text)
        names = {m.group(0).lower().replace("’", "'") for m in lx.TOKEN.finditer(text) if lx.is_name(text, m)}
        lower_seen = {t.lower().replace("’", "'") for t in toks if not t[0].isupper()}

        for t in toks:
            k = t.lower().replace("’", "'")
            if len(k) <= 1 or k in lx.FREE or "'" in k:
                continue
            if any(ch.isupper() for ch in t[1:]):
                continue
            cs = lex.candidates(k)
            if cs:
                if cs != [k]:
                    lexmap[k] = cs
                if lex.is_unknown(k):
                    head = cs[0]
                    dm = dict_meta.get(head, {})
                    unk_forms[k] = dm.get("z") or "m"
                    ids = seen.setdefault(head, [])
                    if ps["id"] not in ids:
                        ids.append(ps["id"])
            elif not lex.is_covered_hyphen(k):
                is_cap_only = t[0].isupper() and k not in lower_seen
                if not is_cap_only:
                    if k not in miss_forms:
                        zf, zb = lx.word_zipf(k)
                        miss_forms[k] = [zf, zb]
                    ids = seen.setdefault(k, [])
                    if ps["id"] not in ids:
                        ids.append(ps["id"])

    return {
        "lex": lexmap,
        "unk": unk_forms,
        "miss": miss_forms,
        "seen": seen,
        "unkHeads": sorted(unk_set),
    }


def write_bundle(out_path: Path, passages, series_list, is_local: bool, lex, dict_meta, unk_set):
    index = build_index(passages, lex, dict_meta, unk_set)
    tpl = TEMPLATE.read_text(encoding="utf-8")
    meta_cfg = {"isLocal": is_local}
    out = (
        tpl.replace("/*DATA*/null", json.dumps(passages, ensure_ascii=False, separators=(",", ":")))
           .replace("/*WORDS*/null", json.dumps(index, ensure_ascii=False, separators=(",", ":")))
           .replace("/*SERIES*/null", json.dumps(series_list, ensure_ascii=False, separators=(",", ":")))
           .replace("/*META*/null", json.dumps(meta_cfg, ensure_ascii=False, separators=(",", ":")))
    )
    out_path.write_text(out, encoding="utf-8")
    size_kb = out_path.stat().st_size / 1024
    print(
        f"OK wrote {out_path.name}: {len(passages)} passages ({size_kb:.1f} KB) | "
        f"lex={len(index['lex'])}, unkForms={len(index['unk'])}, missForms={len(index['miss'])}"
    )


def main():
    heads, dict_meta = lx.load_dictionary()
    unk_set, tsv_meta = lx.load_unknown()
    glossary = load_extra_glossary()
    lex = lx.Lexicon(heads, unk_set)
    print(f"Loaded dictionary: {len(heads)} headwords ({len(unk_set)} new in words.tsv), glossary: {len(glossary)} entries")

    public_raw = []
    for path in sorted(TEXT_DIR.glob("*.md")):
        public_raw.append(parse_passage_md(path))
    # Sort: reading (R01-1..R30-3) first, then custom
    public_raw.sort(key=lambda x: (0 if x["series"] == "reading" else 1, x["id"]))
    public_passages = [analyze_passage(it, lex, dict_meta, tsv_meta, glossary) for it in public_raw]

    public_series = [
        {"id": "reading", "name": "Reading"},
        {"id": "custom", "name": "Bài tự nạp"},
    ]
    write_bundle(ROOT / "index.html", public_passages, public_series, False, lex, dict_meta, unk_set)

    # Local-only bundle: public + 60 Cambridge 16-20 passages
    cam_raw = load_cambridge_passages()
    cam_passages = [analyze_passage(it, lex, dict_meta, tsv_meta, glossary) for it in cam_raw]
    local_passages = public_passages + cam_passages
    local_series = public_series + [
        {"id": "cam_train", "name": "Cam 16–18 (Luyện)"},
        {"id": "cam_mock", "name": "Cam 19–20 (Thi thử ⚠️)"},
    ]
    write_bundle(ROOT / "local.html", local_passages, local_series, True, lex, dict_meta, unk_set)


if __name__ == "__main__":
    main()
