# Approved file migration

Folder Compass can apply and undo a list of file moves inside a workspace. Use
this for a reviewed migration in either the basic or advanced workspace mode.

## Before approval

Record the old and new paths. Inspect references such as Markdown links, source
imports, build settings, task shortcuts, and shared ownership. Include any
proposed reference edits in the plan shown to the user. Keep file moves and
reference edits distinguishable so their verification and reversal are clear.

Store the move list as a JSON file. Use paths relative to the workspace root
with forward slashes.

```json
{
  "moves": [
    {
      "source": "old-brief.md",
      "destination": "reference/brief.md"
    }
  ]
}
```

Generate the preview from the workspace root. It includes each planned move,
the source file's content hash, and an approval identifier.

```sh
python path/to/folder-compass/scripts/migration.py preview --root . --plan moves.json
```

Show the actual path mapping to the user. After they approve that proposal, use
the identifier from that preview. Save the receipt somewhere you can find it
again. Choose a distinct file that does not already exist. The parent directory
must exist.

```sh
python path/to/folder-compass/scripts/migration.py apply --root . --plan moves.json --approve APPROVAL --receipt ../migration-receipt.json
```

Apply rechecks paths and source hashes, rejects changed approvals and existing
destinations, and writes the receipt before the first file moves. For supported
files the script creates a verified hard link without overwriting a
destination, then removes the source name. This preserves file data and
metadata. It requires one filesystem that supports hard links. Keep the
original workspace backed up or tracked when moving important files.

The tool handles regular files. List the files individually if a directory
needs moving. Directory links, case-only renames, chains, and moves into
occupied destinations are rejected. Discuss those cases separately before using
a platform-specific operation. Tools outside Folder Compass do not share its
lock, so schedule important migrations when you have exclusive workspace access.

## Restore and verify

Undo checks the whole receipt before reversing file paths. It will stop for
paths that have changed or become occupied. It preserves the receipt, and may
leave new directories in place. Edit reversals from outside the receipt, such
as link rewrites or project config changes, still need separate review.

```sh
python path/to/folder-compass/scripts/migration.py undo --root . --receipt ../migration-receipt.json
```

Run the workspace's link checks and relevant tests after a migration or undo.
Report the current file state rather than assuming the operation finished. If a
forced shutdown leaves a workspace lock, confirm the process shown in it has
exited before clearing it and checking the receipt.
