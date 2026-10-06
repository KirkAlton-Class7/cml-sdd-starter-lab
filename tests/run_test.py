#!/usr/bin/env python3
"""Run one acceptance test from spec/intent.md and record the result.

  run_test.py T1        baseline: adjacencies, preferred path, reachability
  run_test.py T2        fail the direct link (link 1): R1 reroutes through R2
  run_test.py T3        restore link 1: R1 returns to the direct path
  run_test.py all       T1, T2, T3 in order
  run_test.py restore   put the lab back to baseline (link 1 started) and exit

Each test follows the same steps: put the lab in its Given state, apply the
When, poll until the Then holds or the time limit passes, save
results/<ID>/<timestamp>.json, and print PASS or FAIL. Thresholds live in
spec/design.md section 6; they are copied into LIMITS below.
"""
import json, os, re, sys, time
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'scripts'))
import lablib as L, console as C

IDS = L.load_state('ids.json'); LAB = IDS['lab_id']
TARGET = '10.255.0.3'                                  # R3 Loopback0 (the HQ)
DIRECT_NH, VIA_R2_NH = '10.0.13.2', '10.0.12.2'        # R1's next hop on each path
DIRECT_LINK = 1
LIMITS = {'reroute_s': 10, 'return_s': 30}             # spec/design.md section 6

LOG = []
def log(*a):
    line = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    print(line, flush=True); LOG.append(line)


# ---------------------------------------------------------------- lab actions (CML REST)
def link(num, op):
    lid = IDS['links'][str(num)]['id']
    st, h, b = L.cml('PUT', f'/api/v0/labs/{LAB}/links/{lid}/state/{op}')
    log(f'link {num} {op}: HTTP {st}')

def link_state(num):
    st, h, l = L.cml('GET', f'/api/v0/labs/{LAB}/links/{IDS["links"][str(num)]["id"]}')
    return l.get('state')


# ---------------------------------------------------------------- observations (router console)
def next_hop(s):
    """R1's next hop toward the target, read from the routing table."""
    out = s.run(f'show ip route {TARGET}')
    m = re.search(r'\*\s+(\d+\.\d+\.\d+\.\d+), from', out)
    return m.group(1) if m else None

def ping_ok(s):
    out = s.run(f'ping {TARGET} source Loopback0 repeat 5', timeout=30)
    m = re.search(r'Success rate is (\d+) percent', out)
    return int(m.group(1)) if m else 0

def full_neighbors(label):
    with C.Session(label) as s:
        return len(re.findall(r'\bFULL/', s.run('show ip ospf neighbor')))


def wait_for(s, want, limit):
    """Poll R1 once a second until its next hop is `want`. Returns seconds taken, or None."""
    t0 = time.time()
    while time.time() - t0 < limit:
        nh = next_hop(s)
        log(f'  R1 next hop to {TARGET}: {nh}')
        if nh == want: return round(time.time() - t0, 1)
        time.sleep(1)
    return None


# ---------------------------------------------------------------- the tests
def t1():
    checks = {f'{r} FULL adjacencies = 2': full_neighbors(r) == 2 for r in ('R1', 'R2', 'R3')}
    with C.Session('R1') as s:
        nh = next_hop(s); ok = ping_ok(s)
    checks[f'R1 prefers the direct path (next hop {DIRECT_NH})'] = nh == DIRECT_NH
    checks['R1 Loopback0 reaches R3 Loopback0 (ping >= 80%)'] = ok >= 80
    return checks, {'next_hop': nh, 'ping_success_pct': ok}

def t2():
    if link_state(DIRECT_LINK) != 'STARTED': link(DIRECT_LINK, 'start'); time.sleep(10)
    with C.Session('R1') as s:
        link(DIRECT_LINK, 'stop')
        took = wait_for(s, VIA_R2_NH, LIMITS['reroute_s'] + 20)
        ok = ping_ok(s)
    checks = {f'R1 reroutes through R2 within {LIMITS["reroute_s"]} s': took is not None and took <= LIMITS['reroute_s'],
              'R1 Loopback0 still reaches R3 Loopback0 (ping >= 80%)': ok >= 80}
    return checks, {'reroute_s': took, 'ping_success_pct': ok}

def t3():
    if link_state(DIRECT_LINK) == 'STARTED':
        log('T3 needs link 1 down first: stopping it'); link(DIRECT_LINK, 'stop'); time.sleep(10)
    with C.Session('R1') as s:
        link(DIRECT_LINK, 'start')
        took = wait_for(s, DIRECT_NH, LIMITS['return_s'] + 30)
        ok = ping_ok(s)
    checks = {f'R1 returns to the direct path within {LIMITS["return_s"]} s': took is not None and took <= LIMITS['return_s'],
              'R1 Loopback0 reaches R3 Loopback0 (ping >= 80%)': ok >= 80}
    return checks, {'return_s': took, 'ping_success_pct': ok}

TESTS = {'T1': t1, 'T2': t2, 'T3': t3}


def run(tid):
    LOG.clear(); log(f'===== {tid}')
    started = time.strftime('%Y-%m-%dT%H:%M:%S')
    checks, measured = TESTS[tid]()
    passed = all(checks.values())
    for name, ok in checks.items(): log(f'  {"PASS" if ok else "FAIL"}  {name}')
    log(f'{tid}: {"PASS" if passed else "FAIL"}  {measured}')
    out = os.path.join(REPO, 'results', tid); os.makedirs(out, exist_ok=True)
    path = os.path.join(out, time.strftime('%Y%m%d-%H%M%S') + '.json')
    with open(path, 'w') as f:
        json.dump({'test': tid, 'started': started, 'passed': passed, 'checks': checks,
                   'measured': measured, 'limits': LIMITS, 'log': LOG}, f, indent=1)
    log('saved', os.path.relpath(path, REPO))
    return passed


def main():
    arg = (sys.argv[1:] or ['all'])[0]
    if arg == 'restore':
        if link_state(DIRECT_LINK) != 'STARTED': link(DIRECT_LINK, 'start')
        return
    ids = ['T1', 'T2', 'T3'] if arg == 'all' else [arg]
    results = {t: run(t) for t in ids}
    if arg == 'all' and link_state(DIRECT_LINK) != 'STARTED': link(DIRECT_LINK, 'start')
    sys.exit(0 if all(results.values()) else 1)


if __name__ == '__main__':
    main()
