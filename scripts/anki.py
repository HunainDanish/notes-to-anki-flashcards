"""Study material -> Anki flashcards.

  extract  lecture.pdf|slides.pptx|notes.docx|notes.md --out source.md   text with page/slide markers
  check    cards.json                                                    quality checks before building
  build    cards.json --deck "Biology::Cell structure" --out cells.apkg  Anki package (+ .tsv fallback)

cards.json: [{"type": "basic"|"reverse"|"cloze", "front": "...", "back": "...", "text": "{{c1::...}}",
              "extra": "optional note", "tags": ["week1"], "source": "p. 4"}]
build needs: pip install genanki   (without it you get a .tsv to import via File > Import)
extract needs: pymupdf (PDF), python-pptx (PPTX), python-docx (DOCX)
"""
import argparse
import csv
import hashlib
import html
import json
import re
import sys
from pathlib import Path


def stable_id(s, lo=1 << 30, hi=1 << 31):
    return lo + int(hashlib.sha1(s.encode("utf-8")).hexdigest(), 16) % (hi - lo)


def cmd_extract(a):
    p = Path(a.file)
    ext = p.suffix.lower()
    parts = []
    if ext == ".pdf":
        try:
            import pymupdf
        except ImportError:
            import fitz as pymupdf
        doc = pymupdf.open(p)
        empty = 0
        for i, pg in enumerate(doc, 1):
            t = pg.get_text("text", sort=True).strip()
            if not t:
                empty += 1
            parts.append(f"## Page {i}\n\n{t}")
        if empty:
            print(f"NOTE: {empty} page(s) have no text (scanned/images) - OCR them or describe the diagrams")
    elif ext == ".pptx":
        try:
            from pptx import Presentation
        except ImportError:
            sys.exit("pip install python-pptx")
        for i, s in enumerate(Presentation(p).slides, 1):
            texts = []
            for sh in s.shapes:
                if sh.has_text_frame:
                    texts += [para.text for para in sh.text_frame.paragraphs if para.text.strip()]
                if getattr(sh, "has_table", False) and sh.has_table:
                    for row in sh.table.rows:
                        texts.append(" | ".join(c.text for c in row.cells))
            notes = ""
            if s.has_notes_slide and s.notes_slide.notes_text_frame:
                notes = s.notes_slide.notes_text_frame.text.strip()
            parts.append(f"## Slide {i}\n\n" + "\n".join(texts) + (f"\n\nSpeaker notes: {notes}" if notes else ""))
    elif ext == ".docx":
        try:
            import docx
        except ImportError:
            sys.exit("pip install python-docx")
        d = docx.Document(p)
        cur = []
        for para in d.paragraphs:
            if para.style.name.lower().startswith("heading") and para.text.strip():
                cur.append(f"\n## {para.text.strip()}\n")
            elif para.text.strip():
                cur.append(para.text.strip())
        parts.append("\n".join(cur))
    else:
        parts.append(p.read_text(encoding="utf-8", errors="replace"))
    out = Path(a.out or p.with_suffix(".source.md"))
    text = f"# Source: {p.name}\n\n" + "\n\n".join(parts) + "\n"
    out.write_text(text, encoding="utf-8")
    words = len(text.split())
    print(f"wrote {out} ({words:,} words). Rough guide: ~1 card per 40-80 words of dense notes -> ~{max(5, words // 60)} cards")


CLOZE = re.compile(r"\{\{c(\d+)::(.+?)(?:::(.+?))?\}\}")


def load_cards(path):
    cards = json.loads(Path(path).read_text(encoding="utf-8"))
    for i, c in enumerate(cards, 1):
        c["_n"] = i
        c["type"] = (c.get("type") or ("cloze" if c.get("text") else "basic")).lower()
        c["tags"] = [re.sub(r"\s+", "_", t.strip()) for t in (c.get("tags") or []) if t.strip()]
    return cards


def check(cards):
    issues = []
    seen = {}
    for c in cards:
        n, t = c["_n"], c["type"]
        if t == "cloze":
            text = c.get("text", "")
            if not CLOZE.search(text):
                issues.append(("ERROR", n, "cloze card has no {{c1::...}} deletion"))
            dels = CLOZE.findall(text)
            if len(dels) > 3:
                issues.append(("WARN", n, f"{len(dels)} deletions in one card - split it"))
            for _, ans, _ in dels:
                if len(ans.split()) > 6:
                    issues.append(("WARN", n, f"long cloze answer ('{ans[:40]}...') - hide a key term, not a sentence"))
            key = CLOZE.sub(lambda m: m.group(2), text).lower()
        else:
            f, b = c.get("front", "").strip(), c.get("back", "").strip()
            if not f or not b:
                issues.append(("ERROR", n, "front and back are both required"))
                continue
            if len(re.sub(r"<[^>]+>", "", b).split()) > 40:
                issues.append(("WARN", n, "back is over 40 words - one fact per card is easier to remember"))
            if re.search(r"\b(list|name) all\b|\bwhat are the \d+\b", f, re.I) and len(b.split(",")) > 4:
                issues.append(("WARN", n, "long list to recall - split into smaller cards or use cloze"))
            if f.lower().rstrip("?") in b.lower():
                issues.append(("WARN", n, "the answer repeats the question"))
            if re.fullmatch(r"(true|false|yes|no)\.?", b, re.I):
                issues.append(("WARN", n, "yes/no card - ask for the fact itself instead"))
            key = f.lower()
        key = re.sub(r"\W+", " ", key).strip()
        if key in seen:
            issues.append(("WARN", n, f"duplicate of card {seen[key]}"))
        seen[key] = n
        if not c.get("source"):
            issues.append(("INFO", n, "no source (page/slide) - add one so the user can check the card"))
    return issues


def cmd_check(a):
    cards = load_cards(a.cards)
    issues = check(cards)
    for lvl, n, msg in issues:
        if lvl != "INFO" or a.verbose:
            print(f"{lvl:5s} card {n}: {msg}")
    types = {}
    for c in cards:
        types[c["type"]] = types.get(c["type"], 0) + 1
    errs = sum(1 for l, *_ in issues if l == "ERROR")
    warns = sum(1 for l, *_ in issues if l == "WARN")
    nosrc = sum(1 for l, *_ in issues if l == "INFO")
    print(f"\n{len(cards)} cards ({', '.join(f'{v} {k}' for k, v in types.items())}): {errs} errors, {warns} warnings"
          + (f", {nosrc} without source" if nosrc else ""))


def fmt(s):
    s = str(s or "")
    if "<" in s and ">" in s:
        return s  # already HTML
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s.replace("\n", "<br>")


def cmd_build(a):
    cards = load_cards(a.cards)
    errs = [i for i in check(cards) if i[0] == "ERROR"]
    if errs:
        for lvl, n, msg in errs:
            print(f"ERROR card {n}: {msg}")
        sys.exit("fix the errors first (python anki.py check cards.json)")
    out = Path(a.out)
    tsv = out.with_suffix(".tsv")
    with open(tsv, "w", newline="", encoding="utf-8") as f:
        f.write("#separator:tab\n#html:true\n#columns:Front\tBack\tTags\n")
        w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_MINIMAL)
        for c in cards:
            extra = (f"<br><br><i>{fmt(c['extra'])}</i>" if c.get("extra") else "") + (f"<br><small>{fmt(c['source'])}</small>" if c.get("source") else "")
            if c["type"] == "cloze":
                w.writerow([fmt(c["text"]), extra.removeprefix("<br><br>").removeprefix("<br>"), " ".join(c["tags"])])
            else:
                w.writerow([fmt(c["front"]), fmt(c["back"]) + extra, " ".join(c["tags"])])
    try:
        import genanki
    except ImportError:
        print(f"genanki not installed -> wrote {tsv} only. In Anki: File > Import > {tsv.name} "
              "(choose note type Basic; cloze cards need the Cloze type). Or: pip install genanki and re-run.")
        return
    css = (".card{font-family:-apple-system,Segoe UI,Roboto,sans-serif;font-size:21px;text-align:center;color:#111;background:#fff;line-height:1.45}"
           ".extra{font-size:16px;color:#555;margin-top:14px}.src{font-size:12px;color:#999;margin-top:10px}"
           ".cloze{font-weight:bold;color:#2563eb}.nightMode .card{color:#eee;background:#1e1e1e}.nightMode .cloze{color:#7aa2ff}")
    fields = [{"name": "Front"}, {"name": "Back"}, {"name": "Extra"}, {"name": "Source"}]
    after = '<div class="extra">{{Extra}}</div><div class="src">{{Source}}</div>'
    basic = genanki.Model(stable_id("skill-basic-v1"), "Basic (flashcard skill)", fields=fields, css=css,
                          templates=[{"name": "Card 1", "qfmt": "{{Front}}", "afmt": '{{FrontSide}}<hr id="answer">{{Back}}' + after}])
    reverse = genanki.Model(stable_id("skill-reverse-v1"), "Basic + reverse (flashcard skill)", fields=fields, css=css,
                            templates=[{"name": "Card 1", "qfmt": "{{Front}}", "afmt": '{{FrontSide}}<hr id="answer">{{Back}}' + after},
                                       {"name": "Card 2", "qfmt": "{{Back}}", "afmt": '{{FrontSide}}<hr id="answer">{{Front}}' + after}])
    cloze = genanki.Model(stable_id("skill-cloze-v1"), "Cloze (flashcard skill)", model_type=genanki.Model.CLOZE,
                          fields=[{"name": "Text"}, {"name": "Extra"}, {"name": "Source"}], css=css,
                          templates=[{"name": "Cloze", "qfmt": "{{cloze:Text}}", "afmt": '{{cloze:Text}}<div class="extra">{{Extra}}</div><div class="src">{{Source}}</div>'}])
    decks = {}
    for c in cards:
        name = c.get("deck") or a.deck
        if name not in decks:
            decks[name] = genanki.Deck(stable_id("deck:" + name), name)
        if c["type"] == "cloze":
            note = genanki.Note(model=cloze, fields=[fmt(c["text"]), fmt(c.get("extra")), fmt(c.get("source"))], tags=c["tags"],
                                guid=genanki.guid_for(name, c["text"]))
        else:
            model = reverse if c["type"] == "reverse" else basic
            note = genanki.Note(model=model, fields=[fmt(c["front"]), fmt(c["back"]), fmt(c.get("extra")), fmt(c.get("source"))],
                                tags=c["tags"], guid=genanki.guid_for(name, c["front"]))
        decks[name].add_note(note)
    genanki.Package(list(decks.values())).write_to_file(str(out))
    n_cards = sum(2 if c["type"] == "reverse" else len(set(m[0] for m in CLOZE.findall(c.get("text", "")))) if c["type"] == "cloze" else 1 for c in cards)
    print(f"{len(cards)} notes -> {n_cards} cards in {len(decks)} deck(s) -> {out}  (also {tsv.name})")
    print("Open the .apkg with Anki (desktop, AnkiDroid or AnkiMobile). Re-importing an updated file updates the same notes.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("extract"); p.add_argument("file"); p.add_argument("--out"); p.set_defaults(fn=cmd_extract)
    p = sub.add_parser("check"); p.add_argument("cards"); p.add_argument("-v", "--verbose", action="store_true"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("build"); p.add_argument("cards"); p.add_argument("--deck", default="Study deck")
    p.add_argument("--out", default="deck.apkg"); p.set_defaults(fn=cmd_build)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
