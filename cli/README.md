# Function-specific command-line tools

Keep independently installable CLI packages here, one directory per purpose.
This separates command-line workflows from the room editor's existing scripts in
`tools/`. Each package owns its entry points, dependencies, Semantic Version,
documentation and tests. Share implementation only when a real shared need arises.

| Package | Commands | Purpose |
| --- | --- | --- |
| [EFTA tools](efta/README.md) | `efta process`, `efta rename`, `efta split`, `efta undo` | Correct single-page PDF names and safely split multi-page PDFs using page stamps. |
| [Auction images](auction-images/README.md) | `auction-images download`, `auction-images organize`, `auction-images inspect`, `auction-images adapters` | Download known auction-lot galleries with verified resume and extensible site adapters. |

Run commands from any directory after `uv tool install --editable .\cli\efta`
from the repository root. Local development uses `uv run --project cli\efta efta`.
