# Concord — Frontend

**Concord** (by everyone.AI) is an objective tool for finding common ground. It takes a
conversation (audio, text, or image), then maps where parties agree, where they disagree, and
the questions that move things forward.

This folder is the deployable frontend. The reasoning is meant to be supplied by your own
Claude API calls (built separately, e.g. with Claude Code) — the UI here renders the structure
and ships with **sample data** so you can see the finished shape before wiring the model in.

## Files

| File | What it is |
|------|------------|
| `index.html` | Self-contained, deployable build. No dependencies, no build step — open it or host it anywhere (static host, S3, Vercel, GitHub Pages). |
| `README.md` | This file. |

> The editable source lives one level up at `../Concord Landing.dc.html`. Edit that and
> re-bundle to regenerate `index.html`. Don't hand-edit `index.html` — it's compiled.

## The flow

1. **Landing** — hero with the input affordance (Record / Paste text / Upload image) + the
   "Analyze conversation" button.
2. **Context chooser** (modal) — *"What kind of analysis is this?"*
   - **General debate** → casual / academic / workplace
   - **Legal / civil context** → reasons against California & U.S. federal code
3. **Results** — one of two screens depending on the choice:

### General debate screen
- Summary stats (speakers, length, claims, common ground, contradictions)
- **Position-map Venn** — each side's points + the overlap (where they connect)
- Three-column breakdown (their points / common ground / their points)
- **Where they repel** — paired, directly-contradicting claims
- **Flags & logical fallacies** — objective structural observations (not verdicts)

### Legal / civil screen
- **Objective read** — a measured, counsel-style summary
- **Controlling law considered** — the statutes/authorities in scope
- **Fact check** — each factual premise tested, with a verdict badge + citation
- **Legal-theory positions** for each side + common legal ground
- **Additional research & evidence** — authorities neither party raised

## Wiring in the Claude API

Every number, claim, verdict, and citation in `index.html` is **placeholder sample data**.
Replace it with your model output. The data your call should return, per screen:

```jsonc
// General debate
{
  "topic": "AI & youth safety",
  "stats": { "speakers": 2, "lengthMin": 11, "claims": 16, "commonGround": 7, "contradictions": 3 },
  "sideA": { "label": "Youth advocates", "points": ["…"] },
  "sideB": { "label": "AI developers",   "points": ["…"] },
  "commonGround": ["…"],
  "friction": [ { "a": "…", "b": "…" } ],
  "flags": [ { "type": "Slippery slope", "speaker": "AI developers", "quote": "…", "why": "…" } ]
}

// Legal / civil
{
  "objectiveRead": "On the record provided, …",
  "controllingLaw": [ { "short": "COPPA", "desc": "15 U.S.C. §6501 — …" } ],
  "factCheck": [ { "verdict": "Inaccurate", "claim": "…", "explanation": "…" } ],
  "sideA": { "label": "Youth advocates", "theory": ["…"] },
  "sideB": { "label": "AI developers",   "theory": ["…"] },
  "commonLegalGround": ["…"],
  "research": [ { "tag": "Supports advocates", "title": "…", "note": "…" } ]
}
```

Verdict badge vocabulary used by the UI: `Inaccurate`, `Supported`, `Accurate`,
`Contested`, `Needs context`. Research tags: `Supports advocates`, `Supports developers`,
`New evidence`, `Relevant`.

## Notes
- **Legal accuracy is time-sensitive.** The sample legal screen references real authorities
  (COPPA, FTC Act §5, CCPA/CPRA, CA AB 2273 / Age-Appropriate Design Code, SB 1001) and notes
  that AB 2273 enforcement was contested in *NetChoice v. Bonta*. Re-verify case status before
  any live demo — it moves.
- The legal screen is **not legal advice** and should keep that disclaimer in production.
