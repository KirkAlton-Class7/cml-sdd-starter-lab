# Design: starter lab

The **how** half of the spec. Read [`intent.md`](intent.md) first. This is a
living document: edit it in place; git history keeps earlier versions.

## 0. How to read this document

- **CONFIRMED**: a fact with a source (Cisco documentation, or verified on the
  target CML instance with a date).
- **DECIDED**: settled; treat as a requirement for this build.
- **PROPOSED**: a starting value that is safe to change. Say what you changed.

The authoritative artifact for wiring is **section 3, the link table**.
**Portability rule:** every configuration artifact lives in this repository and
is pushed to the lab by script. Nothing is typed into a console by hand.

## 1. Platform

### CONFIRMED: CML 2.10 MCP server (Cisco, CML 2.10 docs, MCP Server Overview)

- CML 2.10 includes a built-in MCP server at the `/mcp` URI of the CML server.
- The `virl2-mcp-server` service is off by default; an administrator enables
  and starts it in Cockpit, on the Services tab.
- Clients connect through the `mcp-remote` bridge, which needs Node.js 18 or later.
- pyATS is bundled, so the `send_cli_command` tool can run show commands on routers.
- The server is based on the open-source `cml-mcp` project; Cisco points to that
  project's README for the current tool list.

### CONFIRMED: CML 2.10 release notes (Cisco, CML 2.10 Release Notes)

- New API `GET /ai/mcp/configuration` returns the MCP client configuration for AI tools.
- pyATS credentials can be set per image and per node definition instead of
  defaulting to cisco/cisco, and generated pyATS testbeds include a per-node
  enable password.

### PROPOSED: verify on the target CML 2.10 instance before the first build

| Item | Expected value | Verified |
| --- | --- | --- |
| Node definition | `iol-xe` exists and is usable | not yet |
| Interface names | `Ethernet0/0`, `Ethernet0/1`, ... | not yet |
| Day-0 file name | `ios_config.txt` | not yet |
| MCP client config | Matches what `GET /api/v0/ai/mcp/configuration` returns on this instance (new API in CML 2.10, per the 2.10 release notes). `.mcp.json` currently assumes `X-Authorization` (CML login) and `X-PyATS-Authorization` (router login), from the upstream `cml-mcp` client instructions; Cisco's docs do not name the headers | not yet |
| `send_cli_command` | Listed under the `cml` server in Claude Code's `/mcp`, and `show version` on R1 returns output | not yet |
| pyATS device login | `send_cli_command` logs in to the routers as `admin`. If it fails on credentials, set the pyATS credentials for the `iol-xe` node definition in CML (per-node-definition pyATS credentials are new in 2.10, per the release notes) | not yet |
| Link stop behavior | Stopping a link in CML breaks forwarding on it (OSPF detects the loss within the dead interval even if the interface stays up) | not yet |

Record each result here with the date, and fix `scripts/render_lab.py` or
`.mcp.json` if a value differs.

## 2. Inventory (DECIDED)

| Node | Node definition | Role |
| --- | --- | --- |
| R1 | `iol-xe` | Branch |
| R2 | `iol-xe` | Transit |
| R3 | `iol-xe` | HQ |

## 3. Link table (DECIDED topology; PROPOSED port choices)

| Link | A side | B side | Purpose |
| --- | --- | --- | --- |
| 1 | `R1` Ethernet0/0 | `R3` Ethernet0/0 | Direct branch to HQ path; the link T2 fails |
| 2 | `R1` Ethernet0/1 | `R2` Ethernet0/0 | Backup path, first hop |
| 3 | `R2` Ethernet0/1 | `R3` Ethernet0/1 | Backup path, second hop |

## 4. Addressing (PROPOSED)

| Interface | Address |
| --- | --- |
| R1 Loopback0 / R2 Loopback0 / R3 Loopback0 | `10.255.0.1/32` / `10.255.0.2/32` / `10.255.0.3/32` |
| Link 1: R1 Ethernet0/0, R3 Ethernet0/0 | `10.0.13.1/30`, `10.0.13.2/30` |
| Link 2: R1 Ethernet0/1, R2 Ethernet0/0 | `10.0.12.1/30`, `10.0.12.2/30` |
| Link 3: R2 Ethernet0/1, R3 Ethernet0/1 | `10.0.23.1/30`, `10.0.23.2/30` |

## 5. Routing

- **DECIDED:** OSPF process 1, everything in area 0, router ID = Loopback0.
- **DECIDED:** every link is `ip ospf network point-to-point`, with hello 1 s
  and dead 4 s. Why: OSPF then notices a failed link within about 4 s even if
  the interface itself stays up, so T2 does not depend on how CML signals a
  stopped link.
- **PROPOSED:** cost 10 on every link. The direct path costs 10 and the path
  through R2 costs 20, so R1 prefers the direct path (intent 1) without any
  extra configuration.
- **PROPOSED:** local user `admin`, privilege 15, on every router. Lab credential
  only; change it in `configs/routers/*.cfg` and `.lab-creds.env` together.

## 6. Test mechanics

Runner: `tests/run_test.py`. Each test logs in to R1 (and, for T1, R2 and R3)
through CML's SSH console server, reads the routing table and OSPF neighbors,
and pings from R1 Loopback0 to `10.255.0.3`. Links are stopped and started
through the CML REST API. Each run writes `results/<ID>/<timestamp>.json`;
`tests/summarize.py` builds `results/RESULTS.md` from those files.

| ID | Trigger | Measured | Limit |
| --- | --- | --- | --- |
| T1 | None | FULL neighbors per router, R1 next hop, ping success | 2 neighbors each; next hop `10.0.13.2`; ping at least 80% |
| T2 | Stop link 1 | Seconds until R1's next hop is `10.0.12.2`; ping | **10 s** (PROPOSED); ping at least 80% |
| T3 | Start link 1 (stops it first if needed) | Seconds until R1's next hop is `10.0.13.2`; ping | **30 s** (PROPOSED; includes adjacency formation); ping at least 80% |

R1 is polled once a second, so measured times are accurate to about 1 s.

## 7. Repository layout and commands

```
cml-sdd-starter-lab/
  CLAUDE.md          rules Claude Code loads every session
  spec/intent.md     what, why, acceptance tests
  spec/design.md     this file: the how
  lab/topology.yaml  the lab as code; rendered to lab/SDD-STARTER.cml.yaml
  configs/routers/   day-0 configs for R1, R2, R3
  tests/             run_test.py, summarize.py, check_drift.py
  results/           generated, never typed
  scripts/           build tooling: lablib, render_lab, build_lab, console
```

| Task | Command (`PY=.venv/bin/python`) |
| --- | --- |
| Render the lab file after editing a config | `$PY scripts/render_lab.py` |
| Import, start, and wait for boot | `$PY scripts/build_lab.py --start` |
| Replace an existing lab | `$PY scripts/build_lab.py --replace --start` |
| Run one test, or all | `$PY tests/run_test.py T2` / `$PY tests/run_test.py all` |
| Put link 1 back up | `$PY tests/run_test.py restore` |
| Rebuild the results table | `$PY tests/summarize.py` |
| Check the live lab still matches the repo | `$PY tests/check_drift.py` |

## 8. Constraints and open items

1. Section 1's PROPOSED platform items must be verified before the first build.
2. Times measured on a virtual lab show behavior, not production convergence.
