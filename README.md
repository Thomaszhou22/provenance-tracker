# Provenance Tracker

Track the source of every factual claim in your AI agent's output.

## Why

AI agents confidently state facts every day. But when the user asks "where did you get that number?", the agent has no answer. Information comes from web pages, memory files, user conversations, tool output, or the model's training data, and the agent never tells you which is which.

Provenance Tracker fixes this. Every factual claim gets an inline citation. Every reply ends with a source list. The user can see exactly which parts of the answer are grounded in evidence versus which are the agent's inference or recall.

## What It Does

- Appends inline source citations `[1]`, `[2]` to factual claims in agent replies
- Generates a collapsible source list at the end of each substantive reply
- Tags each source by type: `[user]`, `[web]`, `[file]`, `[exec]`, `[api]`, `[browser]`, `[observation]`, `[memory]`, `[external]`, `[calculation]`, `[inference]`, `[training]`
- Flags unverified claims (training-data-only with no external confirmation)
- Includes Python scripts to analyze session history and verify specific claims

## Source Types

| Tag | Meaning | Verifiability |
|-----|---------|---------------|
| `[user]` | User stated it in conversation | Highest |
| `[web]` | Fetched live from a URL | High |
| `[file]` | Read from a file on disk | High |
| `[exec]` | Shell command output, reproducible | High |
| `[api]` | External API returned structured data | High |
| `[browser]` | Observed via browser snapshot/screenshot | Medium-high |
| `[observation]` | Media analysis (image, PDF, video) | Medium-high |
| `[memory]` | From workspace memory files | Medium (may be outdated) |
| `[external]` | Untrusted inbound content (email, chat) | Variable (needs verification) |
| `[calculation]` | Agent's own computation | Lower (may have errors) |
| `[inference]` | Agent derived it from other sources | Lower |
| `[training]` | Model parametric knowledge | Lowest (cannot verify) |

## Installation

### Option A: Clone to skills directory

```bash
git clone https://github.com/Thomaszhou22/provenance-tracker.git ~/.openclaw/skills/provenance-tracker
```

### Option B: Manual install

```bash
mkdir -p ~/.openclaw/skills/provenance-tracker
cd ~/.openclaw/skills/provenance-tracker
# Copy SKILL.md, scripts/, references/, templates/ into this directory
```

### Verify

Restart your gateway and check:

```bash
openclaw gateway restart
```

Ask your agent a factual question. It should append a Sources section.

## Usage

### Automatic (in-chat)

Once installed, the agent automatically appends source citations to substantive replies. No commands needed.

Example interaction:

```
User: What Supabase project does sub-tracker use?

Agent: sub-tracker uses the Supabase project with ref
atlcfajejgwfhealkztd [1], hosted in the default region [2].

---
Sources:
[1] [memory] MEMORY.md, sub-tracker project section
[2] [training] general knowledge about Supabase default regions
```

### Session analysis

Generate a provenance report from session logs:

```bash
python3 ~/.openclaw/skills/provenance-tracker/scripts/provenance.py \
  --session ~/.openclaw/agents/main/sessions/ \
  --report markdown
```

Output includes:
- Total sources identified
- Source type distribution
- Grounding ratio (% of claims with external backing)
- Quality flags (low grounding, no web verification, memory-heavy)

JSON format for programmatic use:

```bash
python3 scripts/provenance.py \
  --session session.jsonl \
  --report json \
  -o report.json
```

### Claim verification

Trace where a specific claim came from:

```bash
python3 scripts/verify.py \
  --claim "Supabase project atlcfajejgwfhealkztd" \
  --sessions ~/.openclaw/agents/main/sessions/
```

This finds every occurrence of the claim text in session history, shows the surrounding context, and lists tool calls that were executed near that point.

## Example Report

```
# Provenance Report

Generated: 2026-07-29T03:40:00
Total sources identified: 23

## Source Summary

| Type           | Count |
|----------------|-------|
| user_statement | 5     |
| web            | 8     |
| memory         | 3     |
| file_read      | 4     |
| exec           | 3     |

## Source Diversity

- External (web/file/exec/browser): 15
- User-provided: 5
- Memory/archive: 3
- Diversity score: 5/8 possible source types used
- Grounding ratio: 100% of sources are externally verifiable

## Quality Flags

- No issues detected. Source distribution looks healthy.
```

## Configuration

The skill works out of the box. Optional settings in your agent's workspace:

### Provenance log directory

By default, provenance logs are written to `memory/provenance/YYYY-MM-DD.md`.
Change this in SKILL.md if you prefer a different location.

### Selective citation

If full provenance tracking is too verbose for casual chat, edit the "When
to Cite" section in SKILL.md to narrow the trigger conditions.

## Compatibility

- OpenClaw 2026.x+
- Python 3.8+ (for analysis scripts)
- No external dependencies
- Works alongside all other skills

## File Structure

```
provenance-tracker/
├── SKILL.md                      # Skill instructions (loaded by agent)
├── README.md                     # This file
├── LICENSE                       # MIT
├── scripts/
│   ├── provenance.py             # Session log analyzer and report generator
│   └── verify.py                 # Claim verification tool
├── references/
│   └── source-types.md           # Source type specifications
└── templates/
    └── provenance-log.md         # Daily provenance log template
```

## Limitations

- Source tracking relies on the agent honestly self-reporting where information
  came from. The Python scripts verify tool call history but cannot detect
  claims the agent silently generated from training data.
- The analysis scripts parse OpenClaw session JSONL format. Other agent
  frameworks may need adapter code.
- Inline citations add ~100-200 tokens per reply. Disable for cost-sensitive
  deployments by removing the skill.

## License

MIT
