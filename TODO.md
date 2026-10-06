# Starter lab: task tracker

Legend: `[ ]` not started, `[~]` in progress, `[x]` done, `[!]` blocked.
Check items off with the evidence next to them. Dates are absolute.

## Phase 0: prerequisites
- [ ] `virl2-mcp-server` enabled on the CML 2.10 controller; `/mcp` shows the `cml` server connected in Claude Code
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
