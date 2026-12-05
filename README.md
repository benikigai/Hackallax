# Hackallax 2026: team build

> **Judges, start here.** One-line pitch, demo video and results go at the top of this file once the build works.

**Event:** Hackallax, presented by Parallax and Anthropic. Dec 5-6, 2026, Parallax factory.
**Team:** Ben Shyong, Claire Traweek, Jascha Wilcox, Fan Wang.
**Idea:** to be locked Saturday 11:30 AM.

## What we built

_TBD_

## Results

_Numbers from `data/`, with units. A plot beats a paragraph._

## How the team works

![Notion is what we see, GitHub is what we build](docs/notion-vs-github.svg)

- **GitHub (this repo):** code, CAD, and every measured number. The Issues tab is the task board.
- **Notion (team hub):** inventory with photos, ideas, build log, demo script. Ask Ben for the link.
- **Rule:** if it's a number, it goes here. If it's a picture or a decision, it goes in Notion.

### Workflow

1. Pick an issue. Assign yourself. If nobody owns it, it doesn't exist.
2. Branch: `<your-name>/<short-task>`.
3. Commit early. Open a PR that says `Closes #N`. Merge when it works.
4. Never commit secrets or API keys. Use a local `.env` (already ignored).

## Layout

| Folder | What goes there |
| --- | --- |
| `firmware/` | Microcontroller code |
| `software/` | Analysis, dashboards, the Claude loop |
| `cad/` | CAD sources and STEP/STL/3MF exports |
| `data/` | Run logs as CSV, one file per run |
| `docs/` | Wiring, test procedures, pitch notes |
| `media/` | Photos and video, including `media/inventory/` from the bench walk |

## Safety

No compressed air on anything that spins without a metal containment ring or shield and eye protection on everyone nearby.
