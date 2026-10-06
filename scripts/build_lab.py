#!/usr/bin/env python3
"""Import the rendered lab into CML, record the ids, and optionally start it.

  build_lab.py                import; refuse if a lab with the same title exists
  build_lab.py --replace      stop, wipe, and delete the existing lab first
  build_lab.py --record-only  do not import; refresh lab/state/ids.json for the existing lab
  build_lab.py --start        after importing (or with --record-only), start every node
                              and wait until all of them report BOOTED

Writes lab/state/ids.json: the lab id, every node id by label, every link id by
link number (from lab/topology.yaml).
"""
import os, sys, time, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lablib as L


def main():
    replace, record_only, start = ('--replace' in sys.argv, '--record-only' in sys.argv, '--start' in sys.argv)
    with open(L.rendered_path()) as f: text = f.read()
    title = yaml.safe_load(text)['lab']['title']
    lid, d = L.cml_find_lab(title)
    if lid and record_only:
        print('recording ids for existing lab', lid)
    elif lid:
        if not replace: raise SystemExit(f'lab "{title}" already exists ({lid}); use --replace')
        print(f'replacing existing lab {lid}')
        L.cml('PUT', f'/api/v0/labs/{lid}/stop'); time.sleep(3)
        L.cml('PUT', f'/api/v0/labs/{lid}/wipe'); time.sleep(3)
        st, h, b = L.cml('DELETE', f'/api/v0/labs/{lid}')
        if st not in (200, 204): raise SystemExit(f'delete failed {st} {b}')
    if not (lid and record_only):
        st, h, res = L.cml('POST', '/api/v0/import', text, content_type='application/yaml')
        if st != 200: raise SystemExit(f'import failed {st} {res}')
        lid = res['id']; print('imported lab', lid, 'warnings:', res.get('warnings'))
    st, h, topo = L.cml('GET', f'/api/v0/labs/{lid}/topology')
    nodes = {n['label']: n['id'] for n in topo['nodes']}
    ifmap = {i['id']: (n['label'], i['label']) for n in topo['nodes'] for i in n.get('interfaces', [])}
    # CML regenerates link labels on import, so number links by matching endpoints to the source.
    with open(L.TOPOLOGY) as f: src = yaml.safe_load(f)
    wanted = {frozenset((l['a'], l['b'])): l['n'] for l in src['links']}
    links = {}
    for l in topo['links']:
        a, b = ifmap[l['interface_a']], ifmap[l['interface_b']]
        num = wanted.get(frozenset((f'{a[0]}:{a[1]}', f'{b[0]}:{b[1]}')))
        if num is None: print('WARNING: link not in source:', a, b); continue
        links[str(num)] = {'id': l['id'], 'a': f'{a[0]}:{a[1]}', 'b': f'{b[0]}:{b[1]}'}
    L.save_state('ids.json', {'lab_id': lid, 'title': title, 'nodes': nodes, 'links': links})
    print(f'{len(nodes)} nodes, {len(links)} links recorded in lab/state/ids.json')
    if start:
        L.cml('PUT', f'/api/v0/labs/{lid}/start')
        for _ in range(100):
            states = {lbl: L.cml('GET', f'/api/v0/labs/{lid}/nodes/{nid}')[2].get('state') for lbl, nid in nodes.items()}
            print('  ', states)
            if all(s == 'BOOTED' for s in states.values()): print('all nodes BOOTED'); break
            time.sleep(6)
        else:
            raise SystemExit('nodes did not all reach BOOTED within 10 minutes')


if __name__ == '__main__':
    main()
