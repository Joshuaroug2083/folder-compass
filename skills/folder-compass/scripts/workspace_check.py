#!/usr/bin/env python3
"""List workspace paths and check links in a project guide."""

from __future__ import annotations

import argparse
import json
import re
import stat
import sys
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit

IGNORED_DIRS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
}
MARKDOWN_LINK = re.compile(
    r"(?<!!)\[[^\]\n]+\]\(\s*(?:<([^>\n]+)>|([^\s)]+))"
    r"""(?:\s+["'][^"'\n]*["'])?\s*\)"""
)
MARKDOWN_IMPORT = re.compile(r"^\s*@(<?[^<>\s]+\.md>?)\s*$", re.IGNORECASE)
FENCE = re.compile(r"^\s*([~]{3,}|[\x60]{3,})")


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or getattr(
        info, "st_reparse_tag", None
    ) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def inventory(root, depth, limit):
    entries = []
    truncated = False

    def walk(directory, remaining):
        nonlocal truncated
        for path in sorted(
            directory.iterdir(), key=lambda entry: entry.name.casefold()
        ):
            if path.name.casefold() in IGNORED_DIRS or (
                path.name.casefold() == ".env"
                or path.name.casefold().startswith(".env.")
            ):
                continue
            if len(entries) == limit:
                truncated = True
                return

            relative = path.relative_to(root).as_posix()
            try:
                info = path.lstat()
                if is_link(info):
                    kind = "link"
                elif stat.S_ISDIR(info.st_mode):
                    kind = "directory"
                elif stat.S_ISREG(info.st_mode):
                    kind = "file"
                else:
                    kind = "other"
            except OSError:
                kind = "unreadable"
            entries.append({"path": relative, "type": kind})
            if kind == "directory" and remaining > 1:
                try:
                    walk(path, remaining - 1)
                except OSError:
                    entries[-1]["type"] = "unreadable"
                if truncated:
                    return

    walk(root, depth)
    return {"entries": entries, "truncated": truncated}


def guide_targets(content):
    fence = None
    for number, line in enumerate(content.splitlines(), 1):
        match = FENCE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        for match in MARKDOWN_LINK.finditer(line):
            yield number, match.group(1) or match.group(2)
        if match := MARKDOWN_IMPORT.fullmatch(line):
            yield number, match.group(1).strip("<>")


def link_status(root, guide, value):
    if value.startswith("#"):
        return "ignored"
    try:
        if PureWindowsPath(value).is_absolute():
            return "outside"
        url = urlsplit(value)
        if url.scheme == "file":
            return "outside"
        if url.scheme or url.netloc:
            return "ignored"
        decoded = unquote(url.path)
        if not decoded:
            return "ignored"
        if decoded.startswith(("/", "\\", "~")) or PureWindowsPath(decoded).drive:
            return "outside"
        target = (guide.parent / decoded).resolve()
        if not target.is_relative_to(root):
            return "outside"
        return "ok" if target.exists() else "missing"
    except (OSError, RuntimeError, ValueError):
        return "invalid"


def verify(root, guide_path):
    guide = (root / guide_path).resolve(strict=True)
    if not guide.is_relative_to(root) or not guide.is_file():
        raise ValueError("--guide must point to a file inside the workspace")
    if guide.stat().st_size > 1024 * 1024:
        raise ValueError("guide is larger than 1 MiB")
    content = guide.read_text(encoding="utf-8-sig")
    checked = 0
    problems = []
    for line, target in guide_targets(content):
        status = link_status(root, guide, target)
        if status == "ignored":
            continue
        checked += 1
        if status != "ok":
            problems.append({"line": line, "target": target, "status": status})
    return {
        "guide": guide.relative_to(root).as_posix(),
        "checked": checked,
        "problems": problems,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    list_paths = actions.add_parser("inventory")
    list_paths.add_argument("--depth", type=int, default=2)
    list_paths.add_argument("--limit", type=int, default=200)
    check = actions.add_parser("verify")
    check.add_argument("--guide", type=Path, default=Path("AGENTS.md"))
    for action in (list_paths, check):
        action.add_argument("--root", type=Path, default=Path.cwd())
        action.add_argument("--json", action="store_true")

    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--root must point to a directory")
        if args.action == "inventory":
            if not 1 <= args.depth <= 8 or not 1 <= args.limit <= 2000:
                raise ValueError("inventory depth must be 1–8 and limit must be 1–2000")
            result = inventory(root, args.depth, args.limit)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for entry in result["entries"]:
                    print(f"{entry['type']}\t{entry['path']}")
                if result["truncated"]:
                    print("Inventory reached the requested limit.")
            return 0

        result = verify(root, args.guide)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(
                f"Checked {result['checked']} workspace references in {result['guide']}."
            )
            for problem in result["problems"]:
                print(f"{problem['line']}: {problem['status']}: {problem['target']}")
        return 1 if result["problems"] else 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Folder Compass: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
