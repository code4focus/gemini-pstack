#!/usr/bin/env python3
"""Deterministic validator for the gemini-pstack multi-file skill."""

from __future__ import annotations

import argparse
import ast
from collections import Counter, deque
import os
import re
import sys
from pathlib import Path

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOOL_PREFIX_RE = re.compile(r"^[a-z0-9_]+$")
YAML_BLOCK_SCALAR_RE = re.compile(r"^[|>](?:[+-]?[1-9]?|[1-9][+-]?)(?:\s*(?:#.*)?)?$")
FENCE_OPEN_RE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
THEMATIC_BREAK_RE = re.compile(
    r"^ {0,3}(?:-[ \t]*){3,}$|^ {0,3}(?:\*[ \t]*){3,}$|^ {0,3}(?:_[ \t]*){3,}$"
)
LIST_ITEM_RE = re.compile(r"^(?:[-*+]|\d+\.)\s+")
IND_LIST_ITEM_RE = re.compile(r"^\s+(?:[-*+]|\d+\.)\s+")
REF_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])((?:skills/pstack/|\./)?references/[A-Za-z0-9_./-]+)"
)
PARENT_REL_PATH_RE = re.compile(r"(?<![A-Za-z0-9_./-])(\.\./[A-Za-z0-9_./-]+)")
BACKSLASH_REF_RE = re.compile(r"(?<![A-Za-z0-9_])((?:[A-Za-z0-9_.-]+\\)*(?:references|playbooks|workflows)\\[A-Za-z0-9_.\\-]+)")
BARE_SUBDIR_REF_RE = re.compile(r"(?<!references/)(?<![A-Za-z0-9_-])((?:playbooks|workflows)/[A-Za-z0-9_./-]+)")
TEMPLATE_PLACEHOLDER_RE = re.compile(r"references/(?:playbooks|workflows)/<name>\.md")
INLINE_CODE_RE = re.compile(r"(`+)([^`]|(?<!`)\1(?!`))*?\1")
MD_LINK_DEST_RE = re.compile(r"\]\([^)]*\)")
EXTERNAL_URL_RE = re.compile(r"https?://\S+")
UNESCAPED_DQ_RE = re.compile(r'(?<!\\)(?:\\\\)*"')
HEADING_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
HEADING_H3_RE = re.compile(r"^###\s+(.+?)\s*$")

ALLOWED_FRONTMATTER_KEYS = {"name", "description", "allowed-tools"}
NOTICE_ALLOWED_DESLOP_URL = "https://github.com/cursor/plugins/tree/main/cursor-team-kit/skills/deslop"
GEMINI_TOOLS_GMAIL_TAINT_MARKER = "Gmail-to-network taint"
GMAIL_RE = re.compile(r"\bgmail\b", re.I)

FORBIDDEN_DANGLING_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("~/.cursor path", re.compile(r"~/\.cursor")),
    ("/deslop command", re.compile(r"(?<![A-Za-z0-9_-])/deslop\b")),
    ("control-ui/cli skill", re.compile(r"\bcontrol-(?:ui|cli)\b")),
    ("watch-pr script", re.compile(r"\bwatch-pr\b")),
    ("bugbot-triage.md path", re.compile(r"\bbugbot-triage\.md\b")),
    ("scripts/log.sh path", re.compile(r"\bscripts/log\.sh\b")),
    ("agent-transcripts path", re.compile(r"\bagent-transcripts\b")),
    ("poteto-agent type", re.compile(r"\bpoteto-agent\b")),
    ("comment-sicko type", re.compile(r"\bcomment-sicko\b")),
    ("origin pr CLI", re.compile(r"\borigin pr\b")),
    ("Claude model slug", re.compile(r"\bclaude-(?:opus|fable)-")),
    ("pstack-models sheet", re.compile(r"\bpstack-models\b")),
    ("gmail tool", re.compile(r"\bgmail:[a-z0-9_]+\b", re.I)),
    (
        "email-based schedule",
        re.compile(r"\b(?:schedules:)?(?:create|update)_email_based\b|\bemail[-_]based\b|\bemail_query_filter\b", re.I),
    ),
    ("GitHub notification email filter", re.compile(r"notifications@github\.com", re.I)),
)

# Check distributable instructions, including examples and fenced templates.
# The update workflow needs the upstream slug for source resolution.
PROJECT_SOURCE = "code4focus/gemini-pstack"
NONPORTABLE_EXAMPLES = (
    ("fixed repository connector", re.compile(
        r"(?:@|\[)GitHub MCP Server\b|^\s*@[\w.-]+(?: [\w.-]+)* +@pstack\b", re.I
    )),
    ("project-specific reviewer", re.compile(r"\b(?:margo|ds[-_ ]?bot)\b", re.I)),
    ("maintainer account", re.compile(r"\b(?:klarkxy|code4focus)\b", re.I)),
    ("personal delegation shortcut", re.compile(r"交给你了|盯到底|全程跟进|过审自动合入")),
    ("concrete GitHub ticket", re.compile(
        r"github\.com/[\w.-]+/[\w.-]+/(?:pull|issues)/[0-9]+\b", re.I
    )),
)


EXPECTED_PRINCIPLES: tuple[str, ...] = (
    "Laziness Protocol",
    "Foundational Thinking",
    "Redesign from First Principles",
    "Attack the Premise",
    "Subtract Before You Add",
    "Minimize Reader Load",
    "Outcome-Oriented Execution",
    "Experience First",
    "Exhaust the Design Space",
    "Build the Lever",
    "Model the Domain",
    "Boundary Discipline",
    "Type System Discipline",
    "Make Operations Idempotent",
    "Migrate Callers Then Delete Legacy APIs",
    "Separate Before Serializing Shared State",
    "Prove It Works",
    "Fix Root Causes",
    "Sequence Work into Verifiable Units",
    "Test Behavior, Not Implementation",
    "Explain the Number",
    "Guard the Context Window",
    "Never Block on the Human",
    "Encode Lessons in Structure",
)


def parse_frontmatter(text: str) -> tuple[dict[str, str], list[str], int, list[str]]:
    """Parse single-line YAML frontmatter and return (fields, body_lines, body_start_line, errors)."""
    errors: list[str] = []
    if text.startswith("\ufeff"):
        errors.append("SKILL.md:1: UTF-8 BOM is not allowed before YAML frontmatter")
        text = text.lstrip("\ufeff")

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, lines, 1, errors + ["SKILL.md:1: must begin with YAML frontmatter delimiter '---'"]

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, lines, 1, errors + ["SKILL.md: YAML frontmatter is missing closing '---'"]

    fields: dict[str, str] = {}
    for line_no, raw in enumerate(lines[1:end_idx], start=2):
        if "\u2014" in raw or "\u2013" in raw:
            errors.append(f"SKILL.md:{line_no}: forbidden em-dash or en-dash character in frontmatter")
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw[0].isspace():
            errors.append(f"SKILL.md:{line_no}: nested or multiline YAML frontmatter is not supported")
            continue
        if ":" not in raw:
            errors.append(f"SKILL.md:{line_no}: invalid frontmatter line: {raw!r}")
            continue
        key, val = raw.split(":", 1)
        key = key.strip()
        val = val.strip()
        if YAML_BLOCK_SCALAR_RE.match(val):
            errors.append(f"SKILL.md:{line_no}: YAML block scalar {val!r} is not supported in frontmatter")
            continue
        if val.startswith('"'):
            if len(val) < 2 or not val.endswith('"'):
                errors.append(f"SKILL.md:{line_no}: unclosed double-quoted scalar {val!r}")
                continue
            inner = val[1:-1]
            trailing_bs = len(inner) - len(inner.rstrip("\\"))
            if trailing_bs % 2 == 1 or UNESCAPED_DQ_RE.search(inner):
                errors.append(f"SKILL.md:{line_no}: unescaped quote inside double-quoted scalar {val!r}")
                continue
            val = inner.replace('\\"', '"').replace("\\\\", "\\")
        elif val.startswith("'"):
            if len(val) < 2 or not val.endswith("'"):
                errors.append(f"SKILL.md:{line_no}: unclosed single-quoted scalar {val!r}")
                continue
            inner = val[1:-1]
            if "'" in inner.replace("''", ""):
                errors.append(f"SKILL.md:{line_no}: unescaped quote inside single-quoted scalar {val!r}")
                continue
            val = inner.replace("''", "'")
        elif val:
            if val[0] in ("@", "`", "[", "{", "!", "&", "*", "%"):
                errors.append(
                    f"SKILL.md:{line_no}: unquoted YAML indicator at start of scalar {val!r}; wrap value in quotes"
                )
                continue
            if ": " in val or val.endswith(":") or " #" in val or "\t#" in val:
                errors.append(
                    f"SKILL.md:{line_no}: unquoted ': ' or ' #' in scalar {val!r}; wrap value in quotes"
                )
                continue
        if key in fields:
            errors.append(f"SKILL.md:{line_no}: duplicate frontmatter key {key!r}")
        fields[key] = val

    return fields, lines[end_idx + 1 :], end_idx + 2, errors


def analyze_fences(
    lines: list[str], start_line_no: int = 1
) -> tuple[list[tuple[int, str, bool]], list[tuple[int, str, list[str]]], int | None]:
    """Parse CommonMark code fences.

    Returns (unfenced_rows, code_blocks, unclosed_fence_line_no).
    code_blocks entries are (open_line_no, info_lang, dedented_block_lines).
    """
    out: list[tuple[int, str, bool]] = []
    blocks: list[tuple[int, str, list[str]]] = []
    fence_char: str | None = None
    fence_len = 0
    fence_indent = 0
    fence_open_line: int | None = None
    fence_lang = ""
    cur_block: list[str] = []

    for offset, line in enumerate(lines):
        line_no = start_line_no + offset
        if fence_char is None:
            m = FENCE_OPEN_RE.match(line)
            if m:
                indent_str, marker, info = m.group(1), m.group(2), m.group(3)
                if marker[0] == "`" and "`" in info:
                    out.append((line_no, line, False))
                    continue
                fence_char = marker[0]
                fence_len = len(marker)
                fence_indent = len(indent_str)
                fence_open_line = line_no
                fence_lang = info.strip().split()[0].lower() if info.strip() else ""
                cur_block = []
                out.append((line_no, "", True))
                continue
            out.append((line_no, line, False))
        else:
            stripped = line.lstrip(" ")
            if (len(line) - len(stripped)) <= 3 and stripped.startswith(fence_char * fence_len):
                rest = stripped.lstrip(fence_char)
                if rest.strip() == "":
                    assert fence_open_line is not None
                    blocks.append((fence_open_line, fence_lang, cur_block))
                    fence_char = None
                    fence_len = 0
                    fence_indent = 0
                    fence_open_line = None
                    fence_lang = ""
                    cur_block = []
                    out.append((line_no, "", True))
                    continue
            # Strip up to fence_indent leading spaces per CommonMark spec
            dedented = line
            if fence_indent > 0:
                lead = min(fence_indent, len(line) - len(line.lstrip(" ")))
                dedented = line[lead:]
            cur_block.append(dedented)
            out.append((line_no, "", True))

    return out, blocks, fence_open_line


def iter_unfenced_lines(lines: list[str], start_line_no: int = 1) -> list[tuple[int, str, bool]]:
    """Return (line_no, text, is_fence_line) for lines outside CommonMark code fences."""
    out, _, _ = analyze_fences(lines, start_line_no=start_line_no)
    return out


def strip_prose_exemptions(line: str) -> str:
    """Strip inline code spans and Markdown link destinations before prose dash checks."""
    no_code = INLINE_CODE_RE.sub("", line)
    return MD_LINK_DEST_RE.sub("]()", no_code)


def check_markdown_hygiene(rel_path: str, lines: list[str], start_line_no: int = 1) -> list[str]:
    """Validate dash bans, horizontal-rule bans, code fences, Python snippets, and list spacing."""
    errors: list[str] = []

    unfenced, blocks, unclosed_line = analyze_fences(lines, start_line_no=start_line_no)
    if unclosed_line is not None:
        errors.append(f"{rel_path}:{unclosed_line}: unclosed fenced code block")

    for block_line, lang, block_lines in blocks:
        if lang in ("python", "py", "python3"):
            try:
                ast.parse("\n".join(block_lines), filename=f"{rel_path}:{block_line}")
            except (SyntaxError, ValueError) as exc:
                msg = getattr(exc, "msg", str(exc))
                err_line = getattr(exc, "lineno", None)
                loc = f" (line {err_line})" if err_line is not None else ""
                errors.append(f"{rel_path}:{block_line}: invalid Python snippet: {msg}{loc}")

    in_list = False
    for idx, (line_no, line, is_fence) in enumerate(unfenced):
        if is_fence:
            in_list = False
            continue

        prose = strip_prose_exemptions(line)
        if "\u2014" in prose or "\u2013" in prose:
            errors.append(f"{rel_path}:{line_no}: forbidden em-dash or en-dash character found")

        stripped = line.strip()
        if stripped == "":
            in_list = False
            continue

        if THEMATIC_BREAK_RE.match(line):
            errors.append(f"{rel_path}:{line_no}: forbidden horizontal rule {stripped!r}")
            in_list = False
            continue

        is_top_item = bool(LIST_ITEM_RE.match(line))
        is_indented_item = bool(IND_LIST_ITEM_RE.match(line))

        if is_top_item:
            if idx > 0 and not in_list:
                prev_line = unfenced[idx - 1][1]
                prev_is_fence = unfenced[idx - 1][2]
                if prev_is_fence or prev_line.strip() != "":
                    errors.append(f"{rel_path}:{line_no}: missing blank line before list item")
            in_list = True
        elif is_indented_item:
            if not in_list:
                prev_line = unfenced[idx - 1][1] if idx > 0 else ""
                prev_is_fence = unfenced[idx - 1][2] if idx > 0 else False
                if idx > 0 and (prev_is_fence or prev_line.strip() != ""):
                    errors.append(f"{rel_path}:{line_no}: missing blank line before indented list")
            in_list = True
        elif in_list and line.startswith(("  ", "\t")):
            in_list = True
        else:
            in_list = False

    return errors


def strip_sentence_period(ref_str: str) -> str:
    """Strip a single trailing sentence-ending period without truncating '..' or '/.' segments."""
    if ref_str.endswith(".") and not ref_str.endswith("..") and not ref_str.endswith("/."):
        return ref_str[:-1]
    return ref_str


def has_symlink_ancestor(path: Path, root: Path) -> bool:
    """Return True if path or any ancestor strictly below root is a symlink."""
    cur = path
    while True:
        if cur.is_symlink():
            return True
        if cur == root or cur.parent == cur:
            return False
        cur = cur.parent


def extract_principles_index_text(body_lines: list[str], body_start_line: int) -> str:
    """Return unfenced text strictly inside SKILL.md's '## Principles Index' section."""
    in_section = False
    collected: list[str] = []
    for _, line, is_fence in iter_unfenced_lines(body_lines, start_line_no=body_start_line):
        if is_fence:
            continue
        m = HEADING_H2_RE.match(line)
        if m:
            heading = m.group(1).strip()
            if heading == "Principles Index":
                in_section = True
                continue
            if in_section:
                break
        if in_section:
            collected.append(line)
    return "\n".join(collected)


def collect_skill_files(resolved_root: Path) -> tuple[list[Path], list[str]]:
    """Walk the skill tree without following symlinks and reject symlinks or non-markdown files."""
    files: list[Path] = []
    errors: list[str] = []

    if resolved_root.is_symlink():
        return [], [f"Skill root must not be a symlink: {resolved_root}"]

    for cur_root, dirnames, filenames in os.walk(resolved_root, followlinks=False):
        cur_path = Path(cur_root)
        dirnames.sort()
        filenames.sort()

        kept_dirs: list[str] = []
        for dname in dirnames:
            dpath = cur_path / dname
            rel = dpath.relative_to(resolved_root).as_posix()
            if dpath.is_symlink():
                errors.append(f"{rel}: symlinks are not allowed inside skill directory")
            elif dname.startswith(".") or dname == "__pycache__":
                errors.append(f"{rel}: hidden or cache directory not allowed inside skill directory")
            else:
                kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        for fname in filenames:
            fpath = cur_path / fname
            rel = fpath.relative_to(resolved_root).as_posix()
            if fpath.is_symlink():
                errors.append(f"{rel}: symlinks are not allowed inside skill directory")
                continue
            if fname.startswith("."):
                errors.append(f"{rel}: hidden file not allowed inside skill directory")
                continue
            if fpath.suffix != ".md":
                errors.append(f"{rel}: unexpected non-markdown file inside skill directory")
                continue
            files.append(fpath)

    return sorted(files), errors


def validate_skill_dir(skill_dir: Path) -> list[str]:
    """Validate the complete multi-file skill directory and return any errors."""
    if skill_dir.is_symlink():
        return [f"Skill directory must not be a symlink: {skill_dir}"]

    resolved_root = skill_dir.resolve()
    if not resolved_root.is_dir():
        return [f"Skill directory does not exist: {skill_dir}"]

    md_files, walk_errors = collect_skill_files(resolved_root)
    errors: list[str] = list(walk_errors)

    def read_utf8_safe(target_path: Path, rel_label: str) -> str:
        try:
            return target_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{rel_label}: invalid UTF-8 encoding: {exc}")
            return target_path.read_text(encoding="utf-8", errors="replace")

    skill_md = resolved_root / "SKILL.md"
    if not skill_md.is_file() or skill_md.is_symlink():
        return errors + [f"Missing required SKILL.md in {skill_dir}"]

    decoded_texts: dict[Path, str] = {}
    raw_skill = read_utf8_safe(skill_md, "SKILL.md")
    decoded_texts[skill_md.resolve()] = raw_skill
    all_lines = raw_skill.splitlines()
    if len(all_lines) >= 500:
        errors.append(f"SKILL.md has {len(all_lines)} lines (must be < 500)")

    fields, body_lines, body_start_line, fm_errors = parse_frontmatter(raw_skill)
    errors.extend(fm_errors)

    name = fields.get("name", "")
    if not name:
        errors.append("SKILL.md frontmatter missing required 'name'")
    else:
        if not SKILL_NAME_RE.match(name) or len(name) > 64 or len(name.split("-")) > 5:
            errors.append(f"Invalid skill name {name!r}")
        if name != resolved_root.name:
            errors.append(f"Skill name {name!r} must match directory name {resolved_root.name!r}")

    desc = fields.get("description", "")
    if not desc:
        errors.append("SKILL.md frontmatter missing required 'description'")
    elif len(desc) >= 1024:
        errors.append(f"SKILL.md description length {len(desc)} must be < 1024 chars")

    unknown_keys = sorted(set(fields) - ALLOWED_FRONTMATTER_KEYS)
    for bad_key in unknown_keys:
        errors.append(f"SKILL.md frontmatter contains unsupported key {bad_key!r}")

    if "allowed-tools" in fields:
        tokens = fields["allowed-tools"].split()
        if not tokens:
            errors.append("SKILL.md 'allowed-tools' must be omitted when empty")
        for tok in tokens:
            if not TOOL_PREFIX_RE.match(tok):
                errors.append(
                    f"SKILL.md 'allowed-tools' entry {tok!r} must be a tool prefix without colons"
                )

    if not "".join(body_lines).strip():
        errors.append("SKILL.md body is empty")

    errors.extend(check_markdown_hygiene("SKILL.md", body_lines, start_line_no=body_start_line))

    edges: dict[Path, set[Path]] = {p.resolve(): set() for p in md_files}

    for md_file in md_files:
        resolved_md = md_file.resolve()
        rel = md_file.relative_to(resolved_root).as_posix()
        if resolved_md in decoded_texts:
            text = decoded_texts[resolved_md]
        else:
            text = read_utf8_safe(md_file, rel)
            decoded_texts[resolved_md] = text
        lines = text.splitlines()

        if rel != "SKILL.md":
            if text.startswith("\ufeff"):
                errors.append(f"{rel}:1: UTF-8 BOM is not allowed")
            errors.extend(check_markdown_hygiene(rel, lines, start_line_no=1))

        gmail_taint_exempt_lines = 0
        # Run forbidden dangling patterns on all files (exempting only the verified upstream URL in NOTICE.md)
        for line_no, line in enumerate(lines, start=1):
            check_line = line.replace(NOTICE_ALLOWED_DESLOP_URL, "") if rel == "references/NOTICE.md" else line
            portable_line = line
            if rel == "references/workflows/update.md" and "Canonical source" in line:
                portable_line = line.replace(f"`{PROJECT_SOURCE}`", "", 1)
            if rel == "references/NOTICE.md" and line_no == len(lines) and re.fullmatch(
                r"Installed baseline: owner `[A-Za-z0-9_.-]+` repo `[A-Za-z0-9_.-]+` commit `[0-9a-f]{40}`", line
            ):
                portable_line = ""
            for label, pattern in NONPORTABLE_EXAMPLES:
                if pattern.search(portable_line):
                    errors.append(f"{rel}:{line_no}: nonportable {label} in shared skill")
            for label, pattern in FORBIDDEN_DANGLING_PATTERNS:
                if pattern.search(check_line):
                    errors.append(f"{rel}:{line_no}: forbidden {label} reference")
            if GMAIL_RE.search(line):
                if (
                    rel == "references/gemini-tools.md"
                    and GEMINI_TOOLS_GMAIL_TAINT_MARKER in line
                    and gmail_taint_exempt_lines == 0
                ):
                    gmail_taint_exempt_lines += 1
                else:
                    errors.append(
                        f"{rel}:{line_no}: forbidden Gmail reference (only the passive taint note in references/gemini-tools.md is allowed)"
                    )

        # Track which lines are unfenced body lines (for BFS reachability edges)
        if rel == "SKILL.md":
            unfenced_line_nos = {
                ln for ln, _, is_fence in iter_unfenced_lines(body_lines, start_line_no=body_start_line) if not is_fence
            }
        else:
            unfenced_line_nos = {
                ln for ln, _, is_fence in iter_unfenced_lines(lines, start_line_no=1) if not is_fence
            }

        # Scan all lines (including frontmatter and code fences) for broken or non-normalized paths
        for line_no, raw_line in enumerate(lines, start=1):
            cleaned_line = TEMPLATE_PLACEHOLDER_RE.sub("", raw_line)

            for parent_match in PARENT_REL_PATH_RE.finditer(cleaned_line):
                bad_parent = strip_sentence_period(parent_match.group(1))
                errors.append(f"{rel}:{line_no}: forbidden parent-relative path {bad_parent!r}")

            for bs_match in BACKSLASH_REF_RE.finditer(cleaned_line):
                errors.append(f"{rel}:{line_no}: Windows backslash path not allowed {bs_match.group(1)!r}")

            no_url_line = EXTERNAL_URL_RE.sub("", MD_LINK_DEST_RE.sub("]()", cleaned_line))
            for bare_match in BARE_SUBDIR_REF_RE.finditer(no_url_line):
                errors.append(f"{rel}:{line_no}: missing 'references/' prefix on path {bare_match.group(1)!r}")

            for match in REF_PATH_RE.finditer(cleaned_line):
                ref_str = strip_sentence_period(match.group(1))
                if ref_str.startswith(("skills/pstack/", "./")):
                    errors.append(f"{rel}:{line_no}: non-normalized reference path {ref_str!r}")
                    continue
                raw_parts = ref_str.rstrip("/").split("/")
                if any(seg in ("", ".", "..") for seg in raw_parts):
                    errors.append(f"{rel}:{line_no}: non-normalized reference path {ref_str!r}")
                    continue
                candidate = resolved_root.joinpath(*raw_parts)
                if has_symlink_ancestor(candidate, resolved_root):
                    errors.append(f"{rel}:{line_no}: symlink target not allowed {ref_str!r}")
                    continue
                target = candidate.resolve()
                if not target.is_relative_to(resolved_root):
                    errors.append(f"{rel}:{line_no}: reference escapes skill root: {ref_str}")
                    continue
                if ref_str.endswith("/"):
                    if not target.is_dir():
                        errors.append(f"{rel}:{line_no}: broken directory reference {ref_str!r}")
                else:
                    if not target.is_file():
                        errors.append(f"{rel}:{line_no}: broken file reference {ref_str!r}")
                    elif line_no in unfenced_line_nos:
                        edges[md_file.resolve()].add(target)

    reachable: set[Path] = {skill_md.resolve()}
    queue: deque[Path] = deque([skill_md.resolve()])
    while queue:
        cur = queue.popleft()
        for nxt in edges.get(cur, ()):
            if nxt not in reachable:
                reachable.add(nxt)
                queue.append(nxt)

    all_skill_md = {p.resolve() for p in md_files}
    for orphan in sorted(p.relative_to(resolved_root).as_posix() for p in (all_skill_md - reachable)):
        errors.append(f"Unreachable file from SKILL.md: {orphan}")

    principles_path = resolved_root / "references" / "principles.md"
    if has_symlink_ancestor(principles_path, resolved_root):
        errors.append("references/principles.md: symlink path is not allowed")
    elif not principles_path.is_file():
        errors.append("Missing required references/principles.md")
    else:
        resolved_principles = principles_path.resolve()
        if not resolved_principles.is_relative_to(resolved_root):
            errors.append("references/principles.md: resolved path escapes skill root")
        else:
            p_text = decoded_texts.get(resolved_principles)
            if p_text is None:
                p_text = read_utf8_safe(resolved_principles, "references/principles.md")
            found_headings = [
                m.group(1)
                for _, line, is_fence in iter_unfenced_lines(p_text.splitlines())
                if not is_fence and (m := HEADING_H3_RE.match(line))
            ]
            if tuple(found_headings) != EXPECTED_PRINCIPLES:
                counts = Counter(found_headings)
                dupes = sorted(h for h, c in counts.items() if c > 1)
                missing = [p for p in EXPECTED_PRINCIPLES if p not in counts]
                extra = [p for p in found_headings if p not in EXPECTED_PRINCIPLES]
                if dupes:
                    errors.append(f"references/principles.md duplicate H3 headings: {dupes}")
                if missing:
                    errors.append(f"references/principles.md missing principles: {missing}")
                if extra:
                    errors.append(f"references/principles.md unexpected H3 headings: {extra}")
                if not dupes and not missing and not extra:
                    errors.append("references/principles.md principle order differs from EXPECTED_PRINCIPLES")

            index_text = extract_principles_index_text(body_lines, body_start_line)
            for principle in EXPECTED_PRINCIPLES:
                if f"`{principle}`" not in index_text:
                    errors.append(f"SKILL.md Principles Index missing backticked principle {principle!r}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the packaged pstack skill directory.")
    default_dir = Path(__file__).resolve().parent.parent / "skills" / "pstack"
    parser.add_argument(
        "skill_dir",
        nargs="?",
        type=Path,
        default=default_dir,
        help="Path to skills/pstack directory (defaults to repo skills/pstack)",
    )
    args = parser.parse_args(argv)

    errors = validate_skill_dir(args.skill_dir)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    md_count = sum(1 for p in args.skill_dir.resolve().rglob("*.md") if p.is_file())
    print(f"OK: {args.skill_dir} passed all checks ({md_count} markdown files verified).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
