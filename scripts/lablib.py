#!/usr/bin/env python3
"""Shared helpers for the lab scripts: credentials, CML REST, repository paths.

Credentials come from <repo>/.lab-creds.env (CML_HOST, CML_USER, CML_PASS).
The CML session token is cached under <repo>/.cache/ for 25 minutes.
"""
import json, os, ssl, time, urllib.error, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOPOLOGY = os.path.join(REPO, 'lab', 'topology.yaml')
CREDS = os.path.join(REPO, '.lab-creds.env')
CACHE = os.path.join(REPO, '.cache')
# CML ships with a self-signed certificate; this lab does not verify it.
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE


def creds():
    kv = {}
    with open(CREDS) as f:
        for line in f:
            line = line.rstrip('\r\n')
            if '=' in line and not line.startswith('#'):
                k, v = line.split('=', 1); kv[k.strip()] = v.strip()
    return kv


def request(url, method='GET', data=None, headers=None, raw=False, timeout=120):
    body = None
    if data is not None:
        body = data if isinstance(data, (bytes, str)) else json.dumps(data)
        if isinstance(body, str): body = body.encode()
    req = urllib.request.Request(url, method=method, data=body)
    if not (headers and 'Content-Type' in headers): req.add_header('Content-Type', 'application/json')
    for k, v in (headers or {}).items(): req.add_header(k, v)
    try:
        r = urllib.request.urlopen(req, context=CTX, timeout=timeout)
        txt = r.read()
        if raw: return r.status, dict(r.headers), txt
        return r.status, dict(r.headers), (json.loads(txt) if txt.strip() else None)
    except urllib.error.HTTPError as e:
        txt = e.read()
        try: j = json.loads(txt)
        except Exception: j = txt.decode(errors='replace')
        return e.code, dict(e.headers), j


def cml_session(force=False):
    p = os.path.join(CACHE, 'cml_session.json')
    if not force and os.path.exists(p) and time.time() - os.path.getmtime(p) < 25 * 60:
        with open(p) as f: return json.load(f)
    k = creds()
    st, h, tok = request(k['CML_HOST'].rstrip('/') + '/api/v0/authenticate', 'POST',
                         {'username': k['CML_USER'], 'password': k['CML_PASS']})
    if st != 200: raise SystemExit(f'CML auth failed: {st} {tok}')
    s = {'host': k['CML_HOST'].rstrip('/'), 'token': tok}
    os.makedirs(CACHE, exist_ok=True)
    with open(p, 'w') as f: json.dump(s, f)
    os.chmod(p, 0o600)
    return s


def cml(method, path, data=None, raw=False, content_type=None, timeout=120):
    """Call the CML REST API; re-authenticates once on 401/403."""
    s = cml_session()
    hdr = {'Authorization': 'Bearer ' + s['token']}
    if content_type: hdr['Content-Type'] = content_type
    st, h, body = request(s['host'] + path, method, data, headers=hdr, raw=raw, timeout=timeout)
    if st in (401, 403):
        s = cml_session(force=True); hdr['Authorization'] = 'Bearer ' + s['token']
        st, h, body = request(s['host'] + path, method, data, headers=hdr, raw=raw, timeout=timeout)
    return st, h, body


def cml_find_lab(title):
    st, h, ids = cml('GET', '/api/v0/labs')
    for lid in ids or []:
        st, h, d = cml('GET', f'/api/v0/labs/{lid}')
        if st == 200 and d.get('lab_title') == title: return lid, d
    return None, None


def rendered_path():
    """lab/<title>.cml.yaml, named after the lab title in lab/topology.yaml."""
    import yaml
    with open(TOPOLOGY) as f: title = yaml.safe_load(f)['lab']['title']
    return os.path.join(REPO, 'lab', f'{title}.cml.yaml')


def state_path(name):
    d = os.path.join(REPO, 'lab', 'state'); os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def load_state(name):
    with open(state_path(name)) as f: return json.load(f)


def save_state(name, obj):
    with open(state_path(name), 'w') as f: json.dump(obj, f, indent=1)
