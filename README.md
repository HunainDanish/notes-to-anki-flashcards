# Notes to Anki flashcards

![cover](assets/cover.png)

Turn lecture slides, PDFs, notes, textbook chapters or Word documents into high-quality Anki flashcards - one fact per card, basic, two-way and cloze cards, each traced back to its page or slide - checked for duplicates, overloaded answers and yes/no cards, and packaged as a ready-to-open .apkg deck (or a TSV for Anki's importer). Use when a student or learner wants flashcards, spaced-repetition cards, an Anki deck, or exam revision cards from their study material, for any subject (medicine, law, languages, CS, school exams).

An agent skill in the open **SKILL.md** format. It works with Claude Code, Codex CLI, Cursor, Gemini CLI, VS Code Copilot and other agents that load skills.

## Install

**Claude Code** (personal skills folder):

```bash
git clone https://github.com/HunainDanish/notes-to-anki-flashcards.git ~/.claude/skills/notes-to-anki-flashcards
```

Windows (PowerShell):

```powershell
git clone https://github.com/HunainDanish/notes-to-anki-flashcards.git "$env:USERPROFILE\.claude\skills\notes-to-anki-flashcards"
```

Other agents: copy this folder into the agent's skills directory. Then just ask your agent for the task; it loads the skill when it fits.

Also on the Agensi marketplace: https://www.agensi.io/creators/hunain-danish

## What's inside

- `SKILL.md` - the instructions your agent follows
- `scripts/anki.py` - extract text from PDF/PPTX/DOCX, check card quality, build an .apkg deck (genanki) or TSV

## Author

Hunain Danish - Full-stack & AI engineer. [LinkedIn](https://www.linkedin.com/in/hunaindanish) · [Portfolio](https://hunain-danish.vercel.app)

## License

MIT
