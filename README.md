# Folder Compass

Folder Compass helps people prepare a project so an AI can find the right
files, work with existing instructions, and put results where people expect.

## Install locally

Copy the full [`skills/folder-compass`](skills/folder-compass) folder
into the project you want to work on. Keep the instructions, references, and
script together. Start a new session in that project.

| Client | Project path | Invoke |
| --- | --- | --- |
| Codex | `.agents/skills/folder-compass/` | Select or mention `$folder-compass`. [Codex skills](https://learn.chatgpt.com/docs/build-skills) |
| Claude Code | `.claude/skills/folder-compass/` | Type `/folder-compass`. [Claude Code skills](https://code.claude.com/docs/en/skills) |

The [Agent Skills format](https://agentskills.io/specification) describes how
to use the same folder with other compatible tools. The included read-only
workspace checker is optional and needs Python 3.10 or newer.

## Choose a project

For a codebase, ask for a map of the existing repository and a proposed guide
to its entry points, test commands, and project rules. Slop is the first worked
example in the [project outline](<Folder Compass Outline.md>).

For everyday work, ask for a plan that shows where the brief, current work,
approved references, and deliverables belong. The
[event-planning example](examples/event-planning/AGENTS.md) gives you a small
workspace to try.

Use the preview to review proposed guide changes and any file moves. After
approving the plan, test the guide by giving a fresh session one small task.

## Advanced workspaces

Folder Compass includes the ICM Architect build and restructure methods.
Use them for a staged pipeline, record library, knowledge bundle, context map,
or system map. Their tools generate indexes and diagrams, validate workspace links,
and verify quotes against sources. [Bundled features and attribution](docs/icm-upstream.md)

For a migration, review the source and destination paths first. The
[migration tool](skills/folder-compass/references/migration.md) binds approval to
the exact plan and source content, then records moves in a receipt that supports
undo. Guide changes and reference edits remain part of the reviewed workspace plan.

## Verify the checker

Run `python -B -m unittest discover -s tests -v` from this project folder.
The suite covers the workspace examples, link checks, migration receipts and undo,
and the bundled ICM tools for indexes, diagrams, and quote validation.

## Acknowledgment

The workspace routing and fresh-session test draw on Van Clief and McDermott’s
Interpretable Context Methodology. [ICM Architect](https://github.com/RinDig/icm-architect)

## License

[MIT](LICENSE)
