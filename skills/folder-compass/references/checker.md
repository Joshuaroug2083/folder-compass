# Workspace checker

The optional checker uses Python 3.10 or newer and only reads the selected
workspace. From the target project, run it using the path to the installed
skill script.

```sh
python path/to/folder-compass/scripts/workspace_check.py inventory --root . --depth 2
python path/to/folder-compass/scripts/workspace_check.py verify --root . --guide AGENTS.md
```

`inventory` lists paths and types only. It omits common generated directories
and local environment files. It does not follow directory links. Use
`--limit` for larger workspaces and `--json` for structured output.

`verify` checks inline relative Markdown links and standalone Markdown file
imports in one guide. It skips web links and links inside fenced examples.
Use an angle-bracketed link target for a path with spaces. It reports missing
or outside-workspace targets and leaves the files alone. A link check covers
the chosen guide. A fresh-session test checks whether the guide makes sense
for an actual task.

Exit code 0 means the command ran successfully. A guide with invalid links
returns 1. A missing or unreadable guide or workspace returns 2.
