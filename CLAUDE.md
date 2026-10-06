# Rules for Claude Code in this repository

Read `spec/intent.md`, then `spec/design.md`, before changing anything.

## The three rules
1. **The repository is the lab.** Configs, topology, and tests live in files.
   If a value is not in the repository, it is not part of the lab. Never type
   configuration into a router console by hand.
2. **Scripts are idempotent and talk to APIs.** Build with `scripts/`, test with
   `tests/`. Extend the scripts rather than working around them.
3. **Every test run is recorded.** Results come from `results/T*/*.json` through
   `tests/summarize.py`, never typed.

## Evidence
- Facts in the spec are CONFIRMED, DECIDED, or PROPOSED (`spec/design.md` section 0).
  Ask before changing CONFIRMED or DECIDED items. PROPOSED items are yours to
  change; say what you changed and why.
- Before the first build, verify the PROPOSED platform items in `spec/design.md`
  section 1 on the live CML instance, and write the results back with the date.
- When a test contradicts the intent, record the finding in `spec/intent.md`
  and fix the spec, then the config.

## Tools
- The CML 2.10 built-in MCP server is registered in `.mcp.json` as `cml`. Use it
  to inspect the lab and run show commands (`send_cli_command`). Build and test
  through the scripts so anyone can repeat the run without an agent.
- Credentials live in `.lab-creds.env` (git-ignored). Never print or commit them.

## Housekeeping
- Track work in `TODO.md`, with the evidence next to each checked item.
- After changing a config: `scripts/render_lab.py`, push it, then `tests/check_drift.py`.
