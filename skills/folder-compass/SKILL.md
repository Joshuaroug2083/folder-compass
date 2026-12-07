---
name: folder-compass
description: >-
  Prepare an existing codebase or everyday project folder for work with an AI
  agent. Use when a user wants a workspace map, a concise project guide, a
  proposed folder layout, or help organizing the inputs and outputs of a
  recurring workflow. Also use to build or restructure ICM pipelines, record
  libraries, knowledge bundles, context maps, and system maps.
license: MIT
---

# Folder Compass

Prepare the selected workspace so a fresh session can find the right material,
do one useful task, and leave its result where the user expects it.

## Choose the workflow

For a lightweight orientation map, use the steps below. For a repeatable
pipeline, indexed library, research bundle, context map, or software system map,
read the bundled [ICM Architect method](assets/icm-architect/SKILL.md), then the
reference for the relevant form. Use its stage checks, templates, and tools.
Advanced mode uses the same proposal and approval boundary for file changes.

## Discover

1. Identify the workspace root and the first task it should support. If either
   is unclear, ask for that detail. Use the open project when the user has
   already identified it.
2. Inventory the relevant part of the workspace. Look for existing project
   instructions, current files, source-of-truth documents, and actual inputs and
   outputs. Inspect repository status for an existing codebase. Keep inspection
   to the chosen workspace and the work at hand.
3. Use [Workspace patterns](references/workspace-patterns.md) for either a
   developer or everyday workspace. Use both patterns if the chosen project
   contains both kinds of work. Group by the real work people do. Use numbered
   stages only where one stage's output is needed by the next.

The optional [workspace checker](references/checker.md) can list paths without
reading file contents. Use ordinary file tools if Python is unavailable.

## Propose

Show a short plan before applying it. Include the guide path, the existing files
it will point to, new directories or files, and any exact source and destination
paths for moves. Explain why each proposed move helps. Identify links, imports,
build paths, or shared ownership that may be affected. When a guide can describe
the existing structure clearly, propose that first.

Use a concise starting guide with verified links. Explain the workspace's
purpose, where to go for common work, how to check a result, and where finished
work belongs. Keep distinct instructions the project already depends on. Mark
a guess or missing source of truth for the user to confirm.

## Reviewed file moves

For a proposal that moves regular files, read the [migration guide](references/migration.md)
and run its preview. Show the mapping before applying it. On a supported
filesystem, use the receipt-based tool for the approved moves in both workflows,
including advanced ICM restructure. It takes the place of the bundled method's
manual move step for those files. Review link updates and other plan edits
separately. Use the receipt to undo file moves when the user asks.

## Apply and check

- Apply the changes covered by the user's approval. A review or proposal
  request calls for a plan. Recheck destinations and references before applying
  an approved move. Pause that move if the source or destination changes.
- Keep the starting guide near the workspace root or update the project's
  existing entry file. Link to active source material instead of duplicating
  project rules or document content.
- Verify the guide's links and any input or output paths needed for the first
  task. Use the optional checker or follow the links directly. For code projects,
  use the relevant existing test or validation command when available.
- Try one small task in a fresh session when the client supports it. Give the
  session the task and workspace without the planning chat. Check that it finds
  the right input, follows the project instructions, and locates or produces the
  expected output. Report what was verified and any part still pending.
