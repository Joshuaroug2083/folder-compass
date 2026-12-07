# Workspace patterns

## Existing codebase

Map the repository as it actually works. Start with the build or runtime entry
point, test commands, and the docs or config that govern changes. Route common
tasks to files or directories a new session can reach in one or two steps.

| Question from a new session | Where to point |
| --- | --- |
| Where do I start editing? | The actual entry point and the component that owns the behavior. |
| How do I verify a change? | The project's current install, test, and lint instructions. State the directory to run from. |
| Where does the project explain its decisions? | Existing architecture notes, examples, or the closest local instructions. |
| Where do docs or generated files belong? | The project's existing destinations and, where applicable, their source or generator. |

Use existing agent instructions where possible. If the repository needs new
project instructions for Codex, `AGENTS.md` is the entry file. In Claude Code,
follow the project's existing instruction settings. When a Claude-specific
entry file is needed, a short `CLAUDE.md` can import the same `AGENTS.md` with
`@AGENTS.md`. Verify the import and preserve existing Claude instructions.
[Codex project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
[Claude Code project instructions](https://code.claude.com/docs/en/memory)

**Slop example.** The codebase already has distinct locations for the Python
checker, skill instructions, example configurations, and tests. A guide can
point a new session to those paths and give the exact test command. Changes to
where source or tests live would create unnecessary work for this first task.

## Everyday project

Show the user where to find the brief, current working files, approved
reference material, and final deliverables. Use names a person would recognize.
If the work has one straightforward flow, a short guide and the existing
folders may be enough.

For a recurring task with several steps, write down the handoff where it
matters. Identify the source file, what counts as finished, and where that
output goes. For example, vendor selection starts after a budget is approved.
Memos or drafts can stay in the working area until a person selects the version
that is ready to share.

**Event example.** A new session finds the event brief, reads the approved
budget, and locates the current vendor shortlist. It puts a review-ready
recommendation with the project's other deliverables.

## Preview format

Use the smallest plan that makes the work clear.

- The workspace and the first task it should support.
- The proposed starting guide and existing instructions it would update.
- New folders and files, and the existing material each one points to.
- Any moves with exact source and destination, plus references to update.
- A small first task and a way to confirm it worked.

Keep the plan as a work proposal until the user approves the changes.
