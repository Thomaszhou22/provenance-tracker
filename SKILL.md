---
name: provenance-tracker
description: >
  Track the source of every factual claim in agent output. Appends inline
  citations and a source list to substantive replies. Use when the user
  asks about information accuracy, needs verifiable claims, wants citations,
  says "where did you get that" or "prove it", or does research, factual
  reporting, technical documentation, or data analysis.
version: 1.0.0
---

# Provenance Tracker

Make every factual claim traceable. When you state facts, numbers, dates,
names, prices, config details, or historical events, the user should be
able to verify where the information came from.

## How It Works

While composing your reply, mentally tag each piece of information with its
source. After the main content, append a Sources section listing every
source you used.

This is not about academic citation format. It is about honesty: showing
the user which parts of your answer are grounded in evidence versus which
are your inference or training-data recall.

## Source Types

| Tag | When to Use | Example Format |
|-----|-------------|----------------|
| `[user]` | The user told you earlier in this or a prior session | `[user] conversation 2026-07-28` |
| `[web]` | You fetched or searched this online | `[web] https://example.com/page, fetched 2026-07-29` |
| `[memory]` | From MEMORY.md, memory/*.md, or other workspace files | `[memory] MEMORY.md line 34` |
| `[tool]` | A tool returned this data (exec, browser, pdf, etc.) | `[tool] exec `uname -a`, 2026-07-29 14:22` |
| `[file]` | You read a project file | `[file] src/config.ts line 12` |
| `[inference]` | You reasoned from combining sources | `[inference] derived from [1] + [2]` |
| `[training]` | Your parametric knowledge, no specific retrievable source | `[training] general knowledge` |

## When to Cite

**Always cite for:**

- Numbers, dates, statistics, prices, quantities
- Names of people, projects, products, companies
- Technical specifications, version numbers, config values
- Claims about what happened in previous conversations
- Quotations or paraphrases from any source
- Legal, medical, or financial information

**Do NOT cite for:**

- Greetings, acknowledgments, or conversational filler
- Your own clarifying questions to the user
- Trivial observations (the file exists, the command succeeded)
- Step-by-step instructions you are generating fresh

## Output Format

After your substantive reply, append a horizontal rule and a Sources list.
Number each source and use bracketed tags.

Example:

```
Your main reply content here. The project uses Supabase [1] with
the database hosted at region us-east-1 [2]. The last deployment
was on July 28 [3].

---
Sources:
[1] [memory] MEMORY.md, Supabase project info
[2] [web] https://supabase.com/docs/regions, fetched 2026-07-29
[3] [user] conversation 2026-07-28, deployment discussion
```

If no factual claims were made (pure conversation, greetings), omit the
Sources section entirely. Do not force citations where none are needed.

## Confidence Indicators

For claims that might be outdated or uncertain, add a confidence note:

```
The API rate limit is 100 requests per minute [1] (verify: may have changed).
```

## Provenance Log

For complex multi-step tasks (research, debugging, migration), write a
provenance log entry to `memory/provenance/YYYY-MM-DD.md`:

```
## Task: [short description]

### Key Claims
| Claim | Source | Confidence |
|-------|--------|------------|
| [claim text] | [source type and details] | high/medium/low |

### Unverified Claims
- [claim that relied on training data only]
```

## Hallucination Self-Check

Before finalizing your reply, scan for these red flags:

1. **Training-only claims on specific facts**: Any specific number, date, or
   name that comes only from `[training]` and cannot be verified through
   `[web]`, `[memory]`, or `[tool]`. Flag these explicitly.

2. **Blended sources**: You accidentally merged info from two different
   projects or conversations. Double-check that memory references match
   the current context.

3. **Confident hallucination**: You stated something with certainty but
   the source is actually `[training]`. Downgrade language to hedged
   ("I believe", "likely") when the only source is training data.

## Report Generation

Analyze session history for source patterns:

```bash
python3 scripts/provenance.py --session ~/.openclaw/agents/main/sessions/ --report markdown
```

Verify a specific claim's origin:

```bash
python3 scripts/verify.py --claim "Supabase project atlcfajejgwfhealkztd" --sessions ~/.openclaw/agents/main/sessions/
```

## Interaction with Other Skills

This skill runs alongside all other skills. It does not modify tool behavior.
It only changes how you format your output and what metadata you track
internally while composing replies.

If another skill specifies an output format that conflicts with appending
a Sources section, follow the other skill's format but still maintain
the provenance log internally.
