# Folder Compass skill outline

Folder Compass helps people prepare a workspace for the AI they already use.
It creates a short starting guide that explains the project, where to find the
right material, and where completed work belongs.

## Two starting points

| Workspace | First result |
| --- | --- |
| Developer | A map of the existing repository that points to the main code, tests, setup, examples, and project rules. Slop is the first worked example. |
| Everyday work | A guide to the brief, current drafts, approved reference material, and deliverables. An event-planning folder is the first worked example. |

## Main steps

1. **Choose the workspace and outcome.** Ask what the AI should be able to do
   first and which folder it should work in.
2. **Inventory what is there.** Identify current files, existing instructions,
   and the files the first task actually needs. Keep a useful layout in place.
3. **Show a proposed layout and guide.** List new folders and files, existing
   material the guide will link to, and any proposed file moves.
4. **Apply the approved plan.** Create or update the agreed guide. Carry out
   only the file changes the user approved. Keep useful instructions already
   present in the workspace.
5. **Try it in a fresh session.** See if the AI can locate the needed files,
   complete a small task, and report where it put the result. Fix missing or
   confusing directions in the guide.

## Developer example using Slop

The prototype adds a short `AGENTS.md` at the root of a disposable Slop copy.
It points to the Python checker, diagnostics parser, skill instructions, example
configurations, and the test command. The guide maps the existing repository
layout so a new session knows where to begin. [Slop release used for the example](https://github.com/Joshuaroug2083/slop/releases/tag/v0.2.0)

In a fresh Codex session, the guide was enough to identify the main checker,
the JavaScript example, and the exact test command. The test command ran
separately on the disposable copy and all eight tests passed.

## Everyday example for event planning

Start with the event brief, a place for working drafts, an area for approved
reference material, and a destination for deliverables. For a recurring event,
write down the inputs and the completion check for stages that depend on each
other. For example, use the approved budget as an input to vendor selection.
This example is outlined for the first draft.

## References

- [ICM Architect’s approach to routing, handoffs, and fresh-session validation](https://github.com/RinDig/icm-architect)
- [Codex project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Claude Code project instructions](https://code.claude.com/docs/en/memory)
