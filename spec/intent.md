# Intent: starter lab

This is the **what and why** half of the spec. The **how** (nodes, links,
addressing, routing, test mechanics) is in [`design.md`](design.md). If the two
disagree, fix the disagreement before building; do not guess.

Every statement in the spec carries one of three tags: **CONFIRMED** (a fact
with a source), **DECIDED** (settled; treat as a requirement), or **PROPOSED**
(a starting value that is safe to change).

## Why this lab exists

To learn the spec-to-lab-to-test loop on something small enough to finish in
one sitting: write down what a network must do, have Claude Code build it in
Cisco Modeling Labs, and prove it with tests that anyone can re-run.

## What the network must do

![Starter lab topology](assets/starter-topology.png)

A branch router (**R1**) must reach the HQ router's loopback (**R3**,
`10.255.0.3`).

1. **Prefer the direct path.** When everything is up, R1 reaches HQ over the
   direct R1 to R3 link (DECIDED).
2. **Survive the loss of the direct path.** If that link fails, R1 reaches HQ
   through the transit router **R2**, quickly (DECIDED; the time limit is in
   `design.md` section 6 and is PROPOSED).
3. **Return to the direct path.** When the direct link comes back, R1 goes back
   to it without anyone touching a router (DECIDED).

## Out of scope

Security, NAT, BGP, IPv6, and anything outside the three routers. The lab
stays at three nodes so it fits CML-Free (CONFIRMED: CML-Free starts up to 5
nodes without a license, per Cisco's CML software version history for 2.8.0).

## Acceptance tests

How each test is triggered and measured is in `design.md` section 6. Run them
with `tests/run_test.py <ID>` or `tests/run_test.py all`.

| ID | Given | When | Then |
| --- | --- | --- | --- |
| T1 | All three routers booted and all links up | Nothing changes | Each router has 2 FULL OSPF neighbors; R1's next hop to `10.255.0.3` is R3 (direct); a ping from R1 Loopback0 to R3 Loopback0 succeeds |
| T2 | T1 holds | The direct link (link 1) fails | Within the reroute limit, R1's next hop to `10.255.0.3` is R2, and the ping still succeeds |
| T3 | Link 1 is down and R1 routes through R2 | Link 1 comes back | Within the return limit, R1's next hop is R3 again, and the ping succeeds |

## Findings

None yet. When a test result contradicts an expectation above, record what
happened here, with the date, and fix the spec before changing a config.
