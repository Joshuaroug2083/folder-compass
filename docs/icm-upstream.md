# ICM Architect upstream

Folder Compass bundles [RinDig/icm-architect](https://github.com/RinDig/icm-architect)
at commit [8bc2f5610d3843b3ffa31a142effe6b6337fef3c](https://github.com/RinDig/icm-architect/tree/8bc2f5610d3843b3ffa31a142effe6b6337fef3c).
Its [MIT license and copyright notice](../skills/folder-compass/assets/icm-architect/LICENSE)
are included with the original method, forms, templates, and utilities.

The bundled method is based on Interpretable Context Methodology by Jake Van
Clief and David McDermott. [ICM paper](https://arxiv.org/abs/2603.16021)

## What ships

| Capability | Implementation |
| --- | --- |
| Build and restructure modes | The bundled ICM method and its templates |
| Pipeline, record library, knowledge bundle, context map, and system map | The bundled ICM forms |
| Stage inputs, outputs, reviews, and workspace handoffs | The bundled ICM contracts and walk test |
| Link checks, indexes, diagrams, and quote checks | The bundled ICM utilities |
| Small-workspace inventory and guide check | Folder Compass's read-only checker |
| Approved migration receipts and undo | Folder Compass's migration tool |
| Real codebase and everyday examples, with local checker tests | Folder Compass examples and tests |

Folder Compass patches the bundled graph renderer to sanitize Markdown before
showing it, validate external resource links, and verify downloaded script
integrity. Opening a generated graph uses browser scripts from a CDN. The
generated HTML contains note text, so review the contents before sharing it.
The bundled link and quote tools also report an error for a missing workspace.

The bundled ICM tools behave like their upstream counterparts. Place or invoke
them as described by the chosen form and keep any resulting files within the
workspace and scope the user approved.
