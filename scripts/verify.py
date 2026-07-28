#!/usr/bin/env python3
"""
Claim Verifier - Search session history for the origin of a specific claim.

Given a claim text and session files, this tool finds where the claim
was stated, what tools were called in that session, and traces the
source chain backward.

Usage:
    python3 verify.py --claim "Supabase project" --sessions ~/.openclaw/agents/main/sessions/
    python3 verify.py --claim "rate limit is 100" --sessions session.jsonl
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime


def find_claim_matches(claim_text, session_files):
    """Find all occurrences of claim text in session files."""
    matches = []

    for sf in session_files:
        try:
            with open(sf, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    content = extract_text(event.get("content", ""))
                    if not content:
                        continue

                    idx = content.lower().find(claim_text.lower())
                    if idx != -1:
                        start = max(0, idx - 60)
                        end = min(len(content), idx + len(claim_text) + 60)
                        matches.append(
                            {
                                "file": str(sf),
                                "line": line_num,
                                "role": event.get("role", ""),
                                "timestamp": event.get("timestamp", ""),
                                "context": content[start:end],
                            }
                        )
        except (IOError, PermissionError) as e:
            print(f"Warning: Cannot read {sf}: {e}", file=sys.stderr)

    return matches


def extract_text(content):
    """Extract plain text from various content formats."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(block.get("text", ""))
                elif "text" in block:
                    parts.append(str(block["text"]))
            else:
                parts.append(str(block))
        return " ".join(parts)
    return str(content)


def find_nearby_tool_calls(session_file, target_line, window=50):
    """Find tool calls near a specific line in a session file."""
    events = []
    try:
        with open(session_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except (IOError, PermissionError):
        return []

    tools = []
    line_start = max(0, target_line - window)

    for i, event in enumerate(events):
        if i < line_start or i >= target_line:
            continue
        if event.get("role") == "assistant":
            tool_calls = event.get("tool_calls", [])
            content = event.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tool_calls.append(
                            {
                                "function": {
                                    "name": block.get("name", ""),
                                    "arguments": json.dumps(block.get("input", {})),
                                }
                            }
                        )

            for tc in tool_calls:
                func = tc.get("function", tc)
                name = func.get("name", tc.get("name", ""))
                raw_args = func.get("arguments", tc.get("arguments", ""))
                if isinstance(raw_args, str):
                    try:
                        args = json.loads(raw_args)
                    except json.JSONDecodeError:
                        args = {"raw": raw_args[:100]}
                else:
                    args = raw_args or {}

                target = ""
                for key in ("url", "query", "path", "command", "pdf", "image"):
                    if key in args:
                        target = str(args[key])[:120]
                        break
                if not target:
                    target = str(args)[:120]

                tools.append(
                    {
                        "name": name,
                        "target": target,
                        "line": i + 1,
                    }
                )

    return tools


def main():
    parser = argparse.ArgumentParser(
        description="Verify the source of a claim in OpenClaw session history."
    )
    parser.add_argument(
        "--claim",
        required=True,
        help="The claim text to search for",
    )
    parser.add_argument(
        "--sessions",
        required=True,
        help="Path to session JSONL file or directory",
    )
    parser.add_argument(
        "--window",
        type=int,
        default=50,
        help="How many lines before the match to scan for tool calls (default: 50)",
    )

    args = parser.parse_args()

    session_path = Path(args.sessions)
    if session_path.is_dir():
        session_files = sorted(session_path.glob("*.jsonl"))
    elif session_path.is_file():
        session_files = [session_path]
    else:
        print(f"Error: {args.sessions} does not exist.", file=sys.stderr)
        sys.exit(1)

    if not session_files:
        print(f"No JSONL files found at {args.sessions}", file=sys.stderr)
        sys.exit(1)

    matches = find_claim_matches(args.claim, session_files)

    if not matches:
        print(f"No matches found for claim: '{args.claim}'")
        print("\nThis could mean:")
        print("  - The claim was never stated in these sessions")
        print("  - The claim came from agent training data (not retrieved from a tool)")
        print("  - The session files are in a different directory")
        sys.exit(0)

    print(f"Found {len(matches)} match(es) for claim: \"{args.claim}\"\n")
    print("=" * 70)

    for i, m in enumerate(matches, 1):
        print(f"\n### Match {i}")
        print(f"  File:      {m['file']}")
        print(f"  Line:      {m['line']}")
        print(f"  Role:      {m['role']}")
        print(f"  Timestamp: {m['timestamp']}")
        print(f"  Context:   ...{m['context']}...")

        tools = find_nearby_tool_calls(m["file"], m["line"], args.window)
        if tools:
            print(f"\n  Tool calls within {args.window} lines before this match:")
            for t in tools:
                print(f"    - {t['name']}: {t['target']}")
        else:
            print(f"\n  No tool calls found in the preceding {args.window} lines.")
            print("  This claim likely originated from:")
            print("    - Agent training data (parametric knowledge)")
            print("    - A previous session not included in the search")
            print("    - Information embedded in workspace files (MEMORY.md, etc.)")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
