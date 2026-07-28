#!/usr/bin/env python3
"""
Provenance Tracker - Session log analyzer for OpenClaw agents.

Parses session JSONL files to extract and report information sources used
by the agent during conversations. Generates a markdown or JSON report
showing source types, diversity, and potential hallucination flags.

Usage:
    python3 provenance.py --session ~/.openclaw/agents/main/sessions/
    python3 provenance.py --session specific-session.jsonl --report json -o report.json
"""

import argparse
import json
import sys
import os
from pathlib import Path
from datetime import datetime
from collections import defaultdict


TOOL_SOURCE_MAP = {
    "web_fetch": "web",
    "web_search": "web",
    "memory_search": "memory",
    "memory_get": "memory",
    "read": "file",
    "exec": "exec",
    "browser": "browser",
    "pdf": "observation",
    "image": "observation",
    "image_generate": "observation",
    "video_generate": "observation",
    "nodes": "observation",
    "message": "external",
    "feishu_doc": "external",
    "feishu_wiki": "external",
    "feishu_drive": "external",
    "feishu_chat": "external",
    "feishu_bitable_list_records": "api",
    "feishu_bitable_get_record": "api",
    "feishu_bitable_create_record": "api",
    "feishu_bitable_update_record": "api",
    "feishu_bitable_create_field": "api",
    "gateway": "config",
    "cron": "config",
    "sessions_history": "memory",
    "sessions_list": "memory",
    "sessions_send": "external",
    "sessions_spawn": "external",
    "tts": "observation",
}


def parse_jsonl(jsonl_path):
    """Parse a JSONL file and return a list of events."""
    events = []
    try:
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                    event["_line_num"] = line_num
                    events.append(event)
                except json.JSONDecodeError:
                    continue
    except (IOError, PermissionError) as e:
        print(f"Warning: Cannot read {jsonl_path}: {e}", file=sys.stderr)
    return events


def extract_args(tool_call):
    """Safely extract tool name and arguments from a tool call object."""
    func = tool_call.get("function", tool_call)
    name = func.get("name", tool_call.get("name", "unknown"))
    raw_args = func.get("arguments", tool_call.get("arguments", {}))
    if isinstance(raw_args, str):
        try:
            args = json.loads(raw_args)
        except json.JSONDecodeError:
            args = {"raw": raw_args}
    else:
        args = raw_args or {}
    return name, args


def classify_source(tool_name, args, event):
    """Classify a tool call into a source type with metadata."""
    name_lower = tool_name.lower()
    source_type = TOOL_SOURCE_MAP.get(name_lower, "tool")
    target = ""

    if source_type == "web":
        target = args.get("url") or args.get("query", "")
    elif source_type == "memory":
        target = args.get("query") or args.get("path", "")
    elif source_type == "file":
        target = args.get("path") or args.get("pdf", "") or args.get("image", "")
    elif source_type == "exec":
        target = args.get("command", "")[:200]
    elif source_type == "browser":
        target = f"{args.get('action', '?')}: {args.get('url', '')}"
    elif source_type == "api":
        target = args.get("url") or args.get("app_token", "")[:60] or str(args)[:150]
    elif source_type == "observation":
        target = args.get("prompt", "")[:120] or args.get("path", "") or str(args)[:120]
    elif source_type == "external":
        target = args.get("message", "")[:120] or args.get("content", "")[:120] or str(args)[:120]
    elif source_type == "config":
        target = args.get("action", "") + ": " + args.get("path", "")
    else:
        target = str(args)[:200]

    return {
        "type": source_type,
        "tool": tool_name,
        "target": target,
        "timestamp": event.get("timestamp", event.get("ts", "")),
        "line": event.get("_line_num", 0),
    }


def extract_sources(events):
    """Extract all information sources from a list of parsed events."""
    sources = []

    for event in events:
        role = event.get("role", "")

        # Tool calls from assistant messages
        if role == "assistant":
            tool_calls = event.get("tool_calls", [])
            # Also check content blocks for tool_use
            content = event.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tool_calls.append({
                            "function": {
                                "name": block.get("name", ""),
                                "arguments": json.dumps(block.get("input", {})),
                            }
                        })

            for tc in tool_calls:
                name, args = extract_args(tc)
                if name and name != "unknown":
                    source = classify_source(name, args, event)
                    sources.append(source)

        # Tool result messages
        if role == "tool":
            tool_name = event.get("name", event.get("tool_name", "unknown"))
            content = str(event.get("content", ""))
            sources.append({
                "type": "tool_output",
                "tool": tool_name,
                "target": content[:200],
                "timestamp": event.get("timestamp", ""),
                "line": event.get("_line_num", 0),
            })

        # User statements as potential sources
        if role == "user":
            content = event.get("content", "")
            if isinstance(content, list):
                content = " ".join(
                    block.get("text", "") if isinstance(block, dict) else str(block)
                    for block in content
                )
            if isinstance(content, str) and len(content.strip()) > 20:
                sources.append({
                    "type": "user_statement",
                    "tool": "user_input",
                    "target": content.strip()[:200],
                    "timestamp": event.get("timestamp", ""),
                    "line": event.get("_line_num", 0),
                })

    return sources


def deduplicate(sources):
    """Remove near-duplicate sources."""
    seen = set()
    unique = []
    for s in sources:
        key = f"{s['type']}:{s.get('target', '')[:60]}"
        if key not in seen:
            seen.add(key)
            unique.append(s)
    return unique


def generate_markdown_report(sources, session_name=""):
    """Generate a markdown provenance report."""
    if not sources:
        return "# Provenance Report\n\nNo information sources found.\n"

    lines = []
    lines.append("# Provenance Report\n")
    if session_name:
        lines.append(f"**Session:** {session_name}\n")
    lines.append(f"**Generated:** {datetime.now().isoformat()}\n")
    lines.append(f"**Total sources identified:** {len(sources)}\n")

    # Group by type
    by_type = defaultdict(list)
    for s in sources:
        by_type[s["type"]].append(s)

    lines.append("\n## Source Summary\n")
    lines.append("| Type | Count |")
    lines.append("|------|-------|")
    for source_type, items in sorted(by_type.items(), key=lambda x: -len(x[1])):
        lines.append(f"| {source_type} | {len(items)} |")

    # Source diversity
    total = len(sources)
    external = sum(
        1 for s in sources if s["type"] in ("web", "file", "exec", "browser", "api", "observation")
    )
    user_provided = sum(1 for s in sources if s["type"] == "user_statement")
    memory_based = sum(1 for s in sources if s["type"] == "memory")
    tool_output = sum(1 for s in sources if s["type"] == "tool_output")

    lines.append("\n## Source Diversity\n")
    lines.append(f"- External (web/file/exec/browser): **{external}**")
    lines.append(f"- User-provided: **{user_provided}**")
    lines.append(f"- Memory/archive: **{memory_based}**")
    lines.append(f"- Tool output: **{tool_output}**")
    lines.append(
        f"- Diversity score: **{len(by_type)}/12** possible source types used"
    )

    # Grounding ratio
    grounded = external + user_provided + memory_based + tool_output
    ratio = (grounded / total * 100) if total > 0 else 0
    lines.append(f"- Grounding ratio: **{ratio:.0f}%** of sources are externally verifiable")

    # Details by type
    lines.append("\n## Source Details\n")
    for source_type, items in sorted(by_type.items(), key=lambda x: -len(x[1])):
        lines.append(f"### {source_type} ({len(items)})\n")
        for i, s in enumerate(items, 1):
            target = s.get("target", "N/A")
            ts = s.get("timestamp", "N/A")
            tool = s.get("tool", "N/A")
            lines.append(f"- **[{i}]** `{tool}` | {target} | {ts}")

    # Flags
    lines.append("\n## Quality Flags\n")
    flags = []

    if ratio < 30:
        flags.append(
            "- **Low grounding ratio**: Most sources are not externally verifiable. "
            "Agent may be relying too heavily on inference or training data."
        )

    web_sources = by_type.get("web", [])
    if len(web_sources) == 0 and total > 10:
        flags.append(
            "- **No web verification**: Agent did not use web_fetch or web_search "
            "to verify any claims in this session."
        )

    memory_sources = by_type.get("memory", [])
    if len(memory_sources) > total * 0.7:
        flags.append(
            "- **Memory-heavy**: Over 70% of sources come from memory files. "
            "Information may be outdated."
        )

    if not flags:
        flags.append("- No issues detected. Source distribution looks healthy.")

    lines.extend(flags)

    return "\n".join(lines) + "\n"


def generate_json_report(sources, session_name=""):
    """Generate a JSON provenance report."""
    by_type = defaultdict(list)
    for s in sources:
        by_type[s["type"]].append(s)

    total = len(sources)
    grounded = sum(
        1
        for s in sources
        if s["type"] in ("web", "file_read", "exec", "browser", "user_statement", "memory", "tool_output")
    )

    return json.dumps(
        {
            "session": session_name,
            "generated": datetime.now().isoformat(),
            "total_sources": total,
            "source_types": {k: len(v) for k, v in by_type.items()},
            "grounding_ratio": round(grounded / total, 2) if total > 0 else 0,
            "diversity_score": len(by_type),
            "sources": sources,
        },
        indent=2,
        ensure_ascii=False,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Analyze OpenClaw session logs for information provenance."
    )
    parser.add_argument(
        "--session",
        required=True,
        help="Path to session JSONL file or directory of JSONL files",
    )
    parser.add_argument(
        "--report",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file path (default: stdout)",
    )

    args = parser.parse_args()

    session_path = Path(args.session)
    if session_path.is_dir():
        jsonl_files = sorted(session_path.glob("*.jsonl"))
    elif session_path.is_file():
        jsonl_files = [session_path]
    else:
        print(f"Error: {args.session} does not exist.", file=sys.stderr)
        sys.exit(1)

    if not jsonl_files:
        print(f"No JSONL files found at {args.session}", file=sys.stderr)
        sys.exit(1)

    all_sources = []
    for jf in jsonl_files:
        events = parse_jsonl(jf)
        sources = extract_sources(events)
        all_sources.extend(sources)

    all_sources = deduplicate(all_sources)

    session_name = str(session_path)

    if args.report == "json":
        report = generate_json_report(all_sources, session_name)
    else:
        report = generate_markdown_report(all_sources, session_name)

    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
