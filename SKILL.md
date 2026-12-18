---
name: notes-to-anki-flashcards
description: Turn lecture slides, PDFs, notes, textbook chapters or Word documents into high-quality Anki flashcards - one fact per card, basic, two-way and cloze cards, each traced back to its page or slide - checked for duplicates, overloaded answers and yes/no cards, and packaged as a ready-to-open .apkg deck (or a TSV for Anki's importer). Use when a student or learner wants flashcards, spaced-repetition cards, an Anki deck, or exam revision cards from their study material, for any subject (medicine, law, languages, CS, school exams).
---

# Notes -> Anki flashcards

Good cards follow the *minimum information principle*: one small fact per card, phrased so there is
exactly one right answer. That is what makes spaced repetition work - and what you're doing here.

Script: `scripts/anki.py` (Python 3.9+; `pip install genanki` to make .apkg; `pymupdf`,
`python-pptx`, `python-docx` to read PDF/PPTX/DOCX).

## 1. Extract the material

```
python scripts/anki.py extract lecture.pdf --out source.md      # also .pptx (incl. speaker notes), .docx, .md, .txt
```
Each page/slide is marked (`## Page 4`, `## Slide 12`) so every card can cite where it came from.
Scanned pages come out empty - say so and ask for a text version or OCR. Ask what the exam focuses
on (definitions? mechanisms? dates? cases?) and how many cards they want; the script prints a rough
estimate from the word count.

## 2. Write the cards

Read the source and write `cards.json`:

```json
[{"type": "basic",   "front": "What do mitochondria produce?", "back": "ATP", "source": "p. 4", "tags": ["week1"]},
 {"type": "reverse", "front": "Mitosis", "back": "Cell division producing two identical daughter cells", "source": "slide 7"},
 {"type": "cloze",   "text": "The {{c1::nucleus}} stores the cell's {{c2::DNA}}.", "extra": "optional hint/context", "source": "p. 5"}]
```

Rules:
- **One fact per card.** Split lists ("the 4 stages of mitosis") into a cloze per item or an
  ordered set of small cards. Answers under ~15 words.
- **basic** for questions (why/how/what-happens), **reverse** only for true two-way pairs
  (term <-> definition, word <-> translation), **cloze** for key terms in a sentence (1-2 deletions).
- Ask about the *meaning*, not the wording of the slide; no yes/no cards; no "what is on slide 7".
- Use only facts in the user's material. If the material looks wrong or is ambiguous, flag it, don't fix it silently.
- Add `source` to every card and topic `tags`. Bold key terms with `**...**` if useful.
- For formulas, use plain text or Anki's MathJax `\\( ... \\)`.
- For languages: include an example sentence in `extra`; for medicine/law: put the mechanism or case
  name in `extra`, not in the answer.

## 3. Check

```
python scripts/anki.py check cards.json -v
```
Catches missing fields, broken cloze syntax, too many deletions, long answers, list cards, answers that
repeat the question, yes/no cards, duplicates and missing sources. Fix and re-run until no ERRORs and
few WARNs.

## 4. Build

```
python scripts/anki.py build cards.json --deck "Biology::Cell structure" --out cells.apkg
```
Makes a clean, mobile-friendly .apkg (works in Anki desktop, AnkiDroid, AnkiMobile; double-click or
File > Import) plus a `.tsv` fallback. Use `Subject::Topic` deck names for sub-decks, or a `deck` field
per card. Card IDs are stable: re-importing an improved file updates the same notes instead of adding
duplicates, so the user's review history is kept.

## 5. Deliver

Show 5 sample cards in chat, the card count per type, and the .apkg. Suggest 20 new cards a day in
Anki's deck options and finishing new cards at least a week before the exam.
