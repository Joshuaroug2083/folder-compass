#!/usr/bin/env python3
"""Preview, apply, and undo a reviewed set of workspace file moves."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

LOCK_NAME = ".folder-compass.lock"
SCHEMA = 1
BAD_COMPONENT = re.compile(r'[\x00-\x1f<>:"\\|?*]')
RESERVED = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}


def normalize_path(value):
    if not isinstance(value, str) or not value:
        raise ValueError("move paths must be nonempty workspace-relative strings")
    parts = value.split("/")
    for part in parts:
        if (
            part in ("", ".", "..")
            or part.endswith((" ", "."))
            or BAD_COMPONENT.search(part)
            or part.casefold() in {".git", LOCK_NAME}
            or part.split(".", 1)[0].casefold() in RESERVED
        ):
            raise ValueError(f"unsupported workspace path {value!r}")
    return PurePosixPath(*parts).as_posix()


def path_info(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def same_entry(first, second):
    return first is not None and second is not None and os.path.samestat(first, second)


def same_path_name(parent, requested):
    for child in parent.iterdir():
        if child.name != requested and child.name.casefold() == requested.casefold():
            raise ValueError(
                f"case-insensitive collision between {requested!r} and {child.name!r}"
            )


def inspect(root, relative):
    """Walk every segment so a linked directory cannot redirect a move."""
    path = root
    parts = relative.split("/")
    for index, part in enumerate(parts):
        if path.is_dir():
            same_path_name(path, part)
        path = path / part
        info = path_info(path)
        if info is None:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(
            info, "st_reparse_tag", None
        ) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003):
            raise ValueError(f"linked move path {relative!r}")
        if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"an ancestor of {relative!r} is not a directory")
    return path, info


def file_hash(path, info):
    if info is None or not stat.S_ISREG(info.st_mode):
        raise ValueError(f"expected a regular file at {path.name!r}")
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        first = os.fstat(handle.fileno())
        if not os.path.samestat(info, first):
            raise ValueError(f"file changed while opening {path.name!r}")
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(block)
        last = os.fstat(handle.fileno())
    if (first.st_size, first.st_mtime_ns) != (last.st_size, last.st_mtime_ns):
        raise ValueError(f"file changed while reading {path.name!r}")
    return hasher.hexdigest()


def checked_pairs(plan):
    if (
        not isinstance(plan, dict)
        or not isinstance(plan.get("moves"), list)
        or not plan["moves"]
    ):
        raise ValueError("the plan needs a nonempty moves array")
    seen = set()
    pairs = []
    directory_spelling = {}
    for row in plan["moves"]:
        if not isinstance(row, dict):
            raise TypeError("each move needs a source and destination")
        source = normalize_path(row.get("source"))
        destination = normalize_path(row.get("destination"))
        for relative in (source, destination):
            parts = relative.split("/")
            for index in range(1, len(parts)):
                prefix = "/".join(parts[:index])
                previous = directory_spelling.setdefault(prefix.casefold(), prefix)
                if previous != prefix:
                    raise ValueError(
                        f"case-insensitive directory collision: {previous!r} and {prefix!r}"
                    )
        keys = [source.casefold(), destination.casefold()]
        if keys[0] == keys[1] or any(key in seen for key in keys):
            raise ValueError(
                f"duplicate or overlapping move path in {source!r} → {destination!r}"
            )
        seen.update(keys)
        pairs.append((source, destination))
    for key in seen:
        parts = key.split("/")
        if any("/".join(parts[:i]) in seen for i in range(1, len(parts))):
            raise ValueError(f"file is also a parent path in the plan: {key!r}")
    return pairs


def approved_payload(root, moves):
    return {"version": SCHEMA, "root": str(root), "moves": moves}


def approval_id(payload):
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def preview(root, plan):
    moves = []
    for source, destination in checked_pairs(plan):
        source_path, info = inspect(root, source)
        _, destination_info = inspect(root, destination)
        if destination_info is not None:
            raise ValueError(f"destination already exists: {destination!r}")
        moves.append(
            {
                "source": source,
                "destination": destination,
                "sha256": file_hash(source_path, info),
            }
        )
    payload = approved_payload(root, moves)
    return {**payload, "approval": approval_id(payload)}


def receipt_moves(root, receipt):
    if (
        not isinstance(receipt, dict)
        or receipt.get("root") != str(root)
        or receipt.get("version") != SCHEMA
    ):
        raise ValueError("the receipt belongs to a different workspace or version")
    pairs = checked_pairs(receipt)
    rows = receipt["moves"]
    for pair, row in zip(pairs, rows):
        expected = row.get("sha256")
        if (
            pair != (row.get("source"), row.get("destination"))
            or not isinstance(expected, str)
            or not re.fullmatch("[a-f0-9]{64}", expected)
        ):
            raise ValueError("invalid move in the receipt")
    if receipt.get("approval") != approval_id(approved_payload(root, rows)):
        raise ValueError("the receipt contents do not match its approval")
    return rows


@contextmanager
def workspace_lock(root):
    path = root / LOCK_NAME
    with path.open("x", encoding="utf-8") as handle:
        info = os.fstat(handle.fileno())
        try:
            handle.write(f"{os.getpid()}\n")
            handle.flush()
            yield
        finally:
            handle.close()
            current = path_info(path)
            if current is not None and os.path.samestat(info, current):
                path.unlink()


def validate_receipt_path(root, receipt_path, moves):
    path = receipt_path.absolute()
    resolved = path.resolve()
    occupied = {
        str((root / row[key]).resolve()).casefold()
        for row in moves
        for key in ("source", "destination")
    }
    if str(resolved).casefold() in occupied | {str(root / LOCK_NAME).casefold()}:
        raise ValueError(
            "choose a receipt path separate from the planned files and the workspace lock"
        )
    return path


def move_one(root, source, destination, expected):
    old_path, old_info = inspect(root, source)
    if file_hash(old_path, old_info) != expected:
        raise ValueError(f"source contents changed: {source!r}")
    new_path, new_info = inspect(root, destination)
    if new_info is not None:
        raise ValueError(f"destination already exists: {destination!r}")
    new_path.parent.mkdir(parents=True, exist_ok=True)
    new_path, new_info = inspect(root, destination)
    if new_info is not None:
        raise ValueError(f"destination already exists: {destination!r}")

    # Linking publishes the name without clobbering it. Unlink only after verification.
    os.link(old_path, new_path, follow_symlinks=False)
    try:
        old_path, old_info = inspect(root, source)
        new_path, new_info = inspect(root, destination)
        if (
            not same_entry(old_info, new_info)
            or file_hash(old_path, old_info) != expected
        ):
            raise ValueError(f"file changed before completing move: {source!r}")
        old_path.unlink()
    except (OSError, ValueError, KeyboardInterrupt):
        original_info = path_info(old_path)
        linked_info = path_info(new_path)
        if (
            original_info is not None
            and linked_info is not None
            and same_entry(original_info, linked_info)
        ):
            new_path.unlink()
        raise


def reversal_plan(root, rows):
    """Check the entire receipt before attempting the first reversal."""
    actions = []
    for row in reversed(rows):
        source, destination, expected = row["source"], row["destination"], row["sha256"]
        source_path, old_info = inspect(root, source)
        dest_path, new_info = inspect(root, destination)
        if old_info is not None:
            if file_hash(source_path, old_info) != expected:
                raise ValueError(f"original path was modified: {source!r}")
            if new_info is None:
                continue
            if not same_entry(old_info, new_info):
                raise ValueError(
                    f"both paths exist and contain different files: {source!r}"
                )
            actions.append(("unlink", destination, source, expected))
        elif new_info is None or file_hash(dest_path, new_info) != expected:
            raise ValueError(f"moved file is missing or changed: {destination!r}")
        else:
            actions.append(("move", destination, source, expected))
    return actions


def reverse(root, rows):
    actions = reversal_plan(root, rows)
    for action, source, destination, expected in actions:
        if action == "move":
            move_one(root, source, destination, expected)
            continue
        link, link_info = inspect(root, source)
        original, original_info = inspect(root, destination)
        if (
            not same_entry(link_info, original_info)
            or file_hash(original, original_info) != expected
        ):
            raise ValueError(f"link changed before undo: {source!r}")
        link.unlink()
    return len(actions)


def read_json(path):
    with path.open(encoding="utf-8-sig") as stream:
        return json.load(stream)


def apply(root, plan, approval, receipt_path):
    with workspace_lock(root):
        proposed = preview(root, plan)
        if approval != proposed["approval"]:
            raise ValueError(
                "the workspace or plan changed since approval; preview again"
            )
        receipt_path = validate_receipt_path(root, receipt_path, proposed["moves"])
        with receipt_path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(proposed, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        completed = []
        try:
            for row in proposed["moves"]:
                move_one(root, row["source"], row["destination"], row["sha256"])
                completed.append(row)
        except (OSError, ValueError, KeyboardInterrupt) as error:
            try:
                reversed_count = reverse(root, completed)
            except (OSError, ValueError) as undo_error:
                raise ValueError(
                    f"move stopped: {error}; reversal needs review: {undo_error}; receipt: {receipt_path}"
                ) from error
            raise ValueError(
                f"move stopped: {error}; restored {reversed_count} completed moves; receipt: {receipt_path}"
            ) from error
        return len(completed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    preflight = actions.add_parser("preview")
    run = actions.add_parser("apply")
    undo = actions.add_parser("undo")
    for action in (preflight, run, undo):
        action.add_argument("--root", type=Path, default=Path.cwd())
    for action in (preflight, run):
        action.add_argument("--plan", required=True, type=Path)
    for action in (run, undo):
        action.add_argument("--receipt", required=True, type=Path)
    run.add_argument("--approve", required=True)
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--root must point to a directory")
        if args.action == "preview":
            print(json.dumps(preview(root, read_json(args.plan)), indent=2))
        elif args.action == "apply":
            count = apply(root, read_json(args.plan), args.approve, args.receipt)
            print(f"Moved {count} file(s). Receipt: {args.receipt}")
        else:
            rows = receipt_moves(root, read_json(args.receipt))
            with workspace_lock(root):
                count = reverse(root, rows)
            print(f"Restored {count} file path(s).")
        return 0
    except KeyboardInterrupt:
        print("Folder Compass: interrupted", file=sys.stderr)
        return 130
    except FileExistsError as error:
        print(
            f"Folder Compass: a destination, receipt, or workspace lock already exists: {error.filename}",
            file=sys.stderr,
        )
        return 2
    except (OSError, RuntimeError, ValueError, TypeError) as error:
        print(f"Folder Compass: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
