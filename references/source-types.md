# Source Types Reference

## Overview

Every piece of information in an agent reply should be traceable to a source.
This document defines the source types, when to use each, and how to format
the citation.

## Source Type Hierarchy

Sources are ranked by verifiability from most to least verifiable:

1. **[user]** - Highest trust. The user explicitly stated this.
2. **[web]** - High trust. Fetched live from a URL.
3. **[file]** - High trust. Read from a project file on disk.
4. **[tool]** - Medium-high trust. A tool produced this output.
5. **[memory]** - Medium trust. From workspace memory files (may be outdated).
6. **[inference]** - Lower trust. Agent reasoned from other sources.
7. **[training]** - Lowest trust. Parametric knowledge, cannot be verified.

## Detailed Specifications

### [user]

**When:** The user told you this information, either in the current session
or a previous one.

**Format:** `[user] conversation YYYY-MM-DD` or `[user] this session`

**Example:**
```
[1] [user] conversation 2026-07-28, user stated their Supabase project ref
```

### [web]

**When:** You used `web_fetch` or `web_search` to retrieve this information.

**Format:** `[web] URL, fetched YYYY-MM-DD`

**Example:**
```
[2] [web] https://supabase.com/docs/regions, fetched 2026-07-29
```

### [file]

**When:** You read a file from disk using the `read` tool.

**Format:** `[file] path/to/file.ext line N`

**Example:**
```
[3] [file] src/config.ts line 42
```

### [tool]

**When:** A tool other than web/read returned this data. Examples:
`exec` output, `browser` snapshot, `pdf` analysis, `image` analysis.

**Format:** `[tool] tool_name, description`

**Example:**
```
[4] [tool] exec `git log --oneline -5`, showed last commit hash
```

### [memory]

**When:** The information comes from `MEMORY.md`, `memory/*.md`,
`USER.md`, `AGENTS.md`, or other workspace context files.

**Format:** `[memory] filename` or `[memory] filename section "Title"`

**Example:**
```
[5] [memory] MEMORY.md, "Student Tools Hub Project" section
```

### [inference]

**When:** You combined two or more sources to derive new information.

**Format:** `[inference] based on [N] + [M]`

**Example:**
```
[6] [inference] combined [1] (project uses Supabase) + [2] (Supabase us-east-1 region)
```

### [training]

**When:** The information comes from your parametric knowledge (model
training data) and you have not verified it through any tool.

**Format:** `[training] general knowledge` or
`[training] general knowledge about [topic]`

**Example:**
```
[7] [training] general knowledge about TCP/IP three-way handshake
```

**Important:** Always flag `[training]` claims that involve specific numbers,
dates, or names. These are the most likely to be hallucinated.

## Multi-Source Claims

When a claim is supported by multiple sources, list all of them:

```
The project uses React with TypeScript [1][3] and is deployed on Vercel [1][2].
```

## Confidence Levels

Add a confidence modifier when appropriate:

| Modifier | When to Use |
|----------|-------------|
| `(verified)` | Confirmed by 2+ independent sources |
| `(single-source)` | Only one source for this claim |
| `(unverified)` | Source is [training] only |
| `(may be outdated)` | [memory] source that could have changed |

## Edge Cases

### Mixed provenance

If you fetched a webpage that confirmed something the user previously told you:

```
[1] [user] conversation 2026-07-28 (user stated X)
[2] [web] https://example.com, fetched 2026-07-29 (confirmed X)
```

### Indirect tool output

If `exec` ran a command whose output contained a URL you then fetched:

```
[1] [tool] exec `git remote -v` output contained origin URL
[2] [web] https://github.com/user/repo, fetched 2026-07-29
```

### Agent self-reference

If the agent is stating something it did earlier in the same session:

```
[1] [inference] agent's own earlier analysis in this session
```
