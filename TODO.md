# Starter lab: task tracker

Legend: `[ ]` not started, `[~]` in progress, `[x]` done, `[!]` blocked.
Check items off with the evidence next to them. Dates are absolute.

## Phase 0: prerequisites
- [ ] `virl2-mcp-server` enabled on the CML 2.10 controller (Cockpit, Services)
- [ ] `GET /api/v0/ai/mcp/configuration` compared with `.mcp.json`; `.mcp.json` fixed if they differ
- [ ] `/mcp` in Claude Code shows the `cml` server connected and `send_cli_command` listed
- [ ] `send_cli_command` runs `show version` on R1 (after the build); if login fails, set pyATS credentials for `iol-xe` in CML
- [ ] `.lab-creds.env` created from the example; CML login works (`scripts/lablib.py` authenticates)
- [ ] Verify spec/design.md section 1 items on this instance and record them there

## Phase 1: build
- [ ] `scripts/render_lab.py`
- [ ] `scripts/build_lab.py --start`; all three routers BOOTED
- [ ] Spot-check through the MCP server: `show ip ospf neighbor` on each router

## Phase 2: test
- [ ] `tests/run_test.py all`
- [ ] `tests/summarize.py`; results/RESULTS.md shows T1 to T3
- [ ] Any finding recorded in spec/intent.md

## Phase 3: wrap-up
- [ ] `tests/check_drift.py`: no drift
