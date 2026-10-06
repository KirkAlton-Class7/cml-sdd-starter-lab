#!/usr/bin/env python3
"""Render lab/topology.yaml plus the files under configs/ into CML's native
lab import format (schema 0.3.0) at lab/<title>.cml.yaml.

The rendered file is the portable artifact: it imports into any CML with the
same node definitions, with every device config embedded. Never edit it by
hand; edit the source and re-render.
"""
import os, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lablib as L

# Interface names and day-0 file name for the one node definition this lab uses.
# PROPOSED until verified on the target CML 2.10 instance (spec/design.md section 1).
PHYS = {'iol-xe': [f'Ethernet{s}/{p}' for s in range(8) for p in range(4)]}
CFG_FILE = {'iol-xe': 'ios_config.txt'}


def render():
    with open(L.TOPOLOGY) as f: src = yaml.safe_load(f)
    nodes, node_ids, iface_ids = [], {}, {}
    for idx, (label, n) in enumerate(src['nodes'].items()):
        nd = n['def']; nid = f'n{idx}'; node_ids[label] = nid
        ifaces = []
        for slot, name in enumerate(PHYS[nd][:n['ifaces']]):
            iid = f'i{slot}'; iface_ids[(label, name)] = iid
            ifaces.append({'id': iid, 'label': name, 'slot': slot, 'type': 'physical'})
        conf = []
        if n.get('config'):
            with open(os.path.join(L.REPO, n['config'])) as f:
                conf.append({'name': CFG_FILE[nd], 'content': f.read()})
        nodes.append({'id': nid, 'label': label, 'node_definition': nd, 'x': n['x'], 'y': n['y'],
                      'configuration': conf, 'tags': n.get('tags', []), 'parameters': {},
                      'ram': None, 'cpus': None, 'cpu_limit': None, 'boot_disk_size': None,
                      'data_volume': None, 'image_definition': None, 'hide_links': False,
                      'interfaces': ifaces})
    links = []
    for k, l in enumerate(src['links']):
        (na, ia), (nb, ib) = l['a'].split(':', 1), l['b'].split(':', 1)
        for lbl, name in ((na, ia), (nb, ib)):
            if (lbl, name) not in iface_ids:
                raise SystemExit(f'link {l["n"]}: unknown interface {lbl}:{name}')
        links.append({'id': f'l{k}', 'n1': node_ids[na], 'n2': node_ids[nb],
                      'i1': iface_ids[(na, ia)], 'i2': iface_ids[(nb, ib)],
                      'conditioning': dict(l.get('conditioning') or {}),
                      'label': f'{l["n"]:02d} {na}-{ia}<->{nb}-{ib}'})
    doc = {'lab': {'title': src['lab']['title'], 'description': src['lab']['description'],
                   'notes': '', 'version': '0.3.0'},
           'annotations': [], 'smart_annotations': [], 'nodes': nodes, 'links': links}
    out = L.rendered_path()
    with open(out, 'w') as f:
        f.write('# RENDERED FILE. Source: lab/topology.yaml + configs/. Regenerate with scripts/render_lab.py\n')
        yaml.safe_dump(doc, f, sort_keys=False, width=1000)
    print(f'rendered {len(nodes)} nodes, {len(links)} links -> {os.path.relpath(out, L.REPO)}')


if __name__ == '__main__':
    render()
