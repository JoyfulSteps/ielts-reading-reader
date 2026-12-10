"""Import the 84 public passages from D:\\English\\reading-by-anti\\week-*\\exercises\\*.md
into D:\\English\\reading-site\\text\\RXX-Y.md.

Safe to re-run: if a target file already has Vietnamese translations ('= ...') or
'## Extra words', those sections are preserved unless --force is passed.
"""
import argparse
import glob
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_DIR = ROOT / "text"
READING_DIR = ROOT.parent / "reading-by-anti"

WEEK_LABELS = {
    "01": "Tuần 1 · Core Skills",
    "02": "Tuần 2 · Identification",
    "03": "Tuần 3 · Matching",
    "04": "Tuần 4 · Completion",
    "05": "Tuần 5 · Academic Vocab",
    "06": "Tuần 6 · Science & Nature",
    "07": "Tuần 7 · Society & Business",
    "08": "Tuần 8 · Exam Strategy",
}


def clean_title(raw_title):
    t = raw_title.strip().lstrip(":").strip()
    t = re.sub(r'^["“”\'‘’*#]+\s*', "", t)
    t = re.sub(r'\s*["“”\'‘’*]+$', "", t)
    t = re.sub(r"\s*\(~?\d+\s*words?\)\s*$", "", t, flags=re.I)
    return t.strip()


def extract_exercise(path: Path):
    raw = path.read_text(encoding="utf-8")
    week_dir = path.parent.parent.name
    wm = re.match(r"week-(\d+)", week_dir)
    week_num = wm.group(1) if wm else "00"

    em = re.match(r"ex-(\d+)-(\d+)", path.stem)
    pid = f"R{em.group(1)}-{em.group(2)}" if em else path.stem.upper()

    # Metadata from table if available
    diff_m = re.search(r"\|\s*Độ khó\s*\|\s*([^|]+)\|", raw)
    diff = diff_m.group(1).strip() if diff_m else ""
    lesson_m = re.search(r"\|\s*Bài học\s*\|\s*([^|]+)\|", raw)
    lesson = lesson_m.group(1).strip() if lesson_m else ""

    # Passage section
    pm = re.search(
        r"^##\s+Passage([^\n]*)\n(.*?)(?=\n---|\n##\s+(?:Questions|Exercise|Tasks?|Part|Câu hỏi)|\Z)",
        raw,
        flags=re.S | re.M,
    )
    if not pm:
        return None

    hdr_extra = pm.group(1).strip()
    body = pm.group(2).strip()
    lines = body.splitlines()

    title = ""
    if hdr_extra.startswith(":"):
        title = clean_title(hdr_extra)

    # Check if first non-empty line is a markdown title (### ... or **...** on its own line)
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines:
        first = lines[0].strip()
        if first.startswith("### "):
            if not title:
                title = clean_title(first[4:])
            lines.pop(0)
        elif re.match(r"^\*\*[^*]+\*\*$", first) and not re.match(r"^\*\*\([A-Z]\)\*\*", first) and not re.match(r"^\*\*Paragraph\s+[A-Z]", first, re.I):
            if not title:
                title = clean_title(first)
            lines.pop(0)

    if not title:
        h1 = re.search(r"^#\s+(.+)$", raw, flags=re.M)
        if h1:
            t = h1.group(1).strip()
            t = re.sub(r"^Bài tập\s+\d+-\d+\s*:\s*", "", t)
            t = re.sub(r"\s*\((?:Easy|Medium|Hard)\)\s*$", "", t, flags=re.I)
            title = clean_title(t)
        else:
            title = pid

    body_clean = "\n".join(lines).strip()
    # Normalize paragraph breaks & strip bold markers around paragraph labels like **(A)** -> (A)
    body_clean = re.sub(r"\*\*(\([A-Z]\))\*\*", r"\1", body_clean)
    body_clean = re.sub(r"\*\*(Paragraph\s+[A-Z]:?)\*\*", r"\1", body_clean)
    # Remove stray emphasis asterisks inside passage prose so they don't collide with **new** markup
    # Keep italics stripped to plain text (build.py handles highlighting cleanly)
    body_clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", body_clean)
    body_clean = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", body_clean)
    # Collapse >2 blank lines & strip trailing "(Word count: ...)" notes
    paras = [re.sub(r"\s*\n\s*", " ", p.strip()) for p in re.split(r"\n\s*\n", body_clean) if p.strip()]
    paras = [p for p in paras if not re.match(r"^\(?\s*word\s+count\s*:?.*\)?$", p, flags=re.I)]

    return {
        "id": pid,
        "title": title,
        "week": week_num,
        "group": WEEK_LABELS.get(week_num, f"Tuần {week_num}"),
        "lesson": lesson,
        "diff": diff,
        "source": f"reading-by-anti/{week_dir}/exercises/{path.name}",
        "paras": paras,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Overwrite existing files even if translated")
    args = ap.parse_args()

    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(glob.glob(str(READING_DIR / "week-*" / "exercises" / "*.md")))
    written, skipped = 0, 0
    for f in files:
        item = extract_exercise(Path(f))
        if not item:
            print(f"!! skipped (no passage): {f}")
            continue
        out_path = TEXT_DIR / f"{item['id']}.md"
        if out_path.exists() and not args.force:
            old = out_path.read_text(encoding="utf-8")
            if "\n= " in old or "## Extra words" in old:
                skipped += 1
                continue
        meta_parts = [f"group: {item['group']}"]
        if item["diff"]:
            meta_parts.append(f"level: {item['diff']}")
        if item["lesson"]:
            meta_parts.append(f"lesson: {item['lesson']}")
        meta_parts.append(f"source: {item['source']}")

        lines = [f"# {item['title']}", f"<!-- {' | '.join(meta_parts)} -->", ""]
        for p in item["paras"]:
            lines.append(p)
            lines.append("")
        out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        written += 1

    print(f"Imported {written} passages into {TEXT_DIR} (preserved {skipped} already-translated files).")


if __name__ == "__main__":
    main()
