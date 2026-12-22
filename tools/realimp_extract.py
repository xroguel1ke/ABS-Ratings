"""Real-import replay, step 1 (READ ONLY, runs INSIDE the live absRatings container):
  busy gate (tests/private/import_check/busy.py -> 0 three times, 10 s apart; never 02:30-05:30), then
  docker exec -i absRatings python - < tools/realimp_extract.py
  docker cp absRatings:/config/_realimp_tmp/snapshot.json /mnt/dl_cache/claude_work/abs_ratings/abs_corpus/realimp/snapshot_live.json   (same for journal.json)
  docker exec absRatings rm -rf /config/_realimp_tmp
Reads the Audiobooks + Non-Fiction Audiobooks libraries (GET + POST items/batch/get, nothing is written to ABS) and every journal entry of
their books (changes.jsonl + changes_manual_*.jsonl, undone flag from undone.jsonl, no cover/chapter bodies), embedded.json and
manual_fields.json. Credentials come from webui.core.script_env and are never printed or stored."""
import os, sys, json, glob
os.environ.update(CONFIG_DIR='/config', DATA_DIR='/config', NOTIFY='0')
sys.path.insert(0, '/app')
from webui import core
env = core.script_env(core.load_settings(), {})
import requests
url, tok = env['ABS_URL'].rstrip('/'), env['API_TOKEN']
s = requests.Session(); s.headers['Authorization'] = 'Bearer ' + tok
del tok
OUT = '/config/_realimp_tmp'; os.makedirs(OUT, exist_ok=True)
libs = s.get(url + '/api/libraries', timeout=60).json()
L = libs['libraries'] if isinstance(libs, dict) else libs
want = [l['id'] for l in L if l['name'] in ('Audiobooks', 'Non-Fiction Audiobooks')]
snap = {'libraries': libs, 'lists': {}, 'items': {}}
for lib in want:
    res = s.get(f'{url}/api/libraries/{lib}/items', timeout=300).json()
    snap['lists'][lib] = res
    ids = [x['id'] for x in res['results']]
    for i in range(0, len(ids), 50):
        r = s.post(f'{url}/api/items/batch/get', json={'libraryItemIds': ids[i:i + 50]}, timeout=120)
        r.raise_for_status()
        for it in r.json()['libraryItems']: snap['items'][it['id']] = it
print('libs', [(l['name'], len(snap['lists'][l['id']]['results'])) for l in L if l['id'] in want], 'items', len(snap['items']))
json.dump(snap, open(OUT + '/snapshot.json', 'w', encoding='utf-8'), ensure_ascii=False)
# journals: all entries of items in these libraries (no description/cover/chapters bodies kept except description old/new)
undone = set()
try:
    for l in open('/config/undone.jsonl', encoding='utf-8', errors='replace'):
        try: undone.add(json.loads(l)['id'])
        except Exception: pass
except OSError: pass
J = {}
for p in ['/config/changes.jsonl'] + sorted(glob.glob('/config/changes_manual_*.jsonl')):
    man = 'manual' in os.path.basename(p)
    for l in open(p, encoding='utf-8', errors='replace'):
        try: e = json.loads(l)
        except ValueError: continue
        if not isinstance(e, dict) or e.get('dry_run') or e.get('item') not in snap['items']: continue
        if e.get('field') in ('cover', 'chapters'): continue
        eid = f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}"
        J.setdefault(e['item'], []).append({'run': e.get('run'), 'ts': e.get('ts'), 'field': e.get('field'), 'old': e.get('old'), 'new': e.get('new'),
                                            'source': e.get('source'), 'file': os.path.basename(p), 'manual': man, 'undone': eid in undone})
emb = {}
try:
    import embed_new as EN
    emb = EN.load(EN.embedded_file('/config')) or {}
except Exception as ex:
    try: emb = json.load(open('/config/embedded.json'))
    except Exception: print('embedded: none', type(ex).__name__)
mf = {}
try: mf = json.load(open('/config/manual_fields.json'))
except Exception: pass
json.dump({'journal': J, 'embedded': emb if isinstance(emb, dict) else {}, 'manual_fields': mf if isinstance(mf, dict) else {}},
          open(OUT + '/journal.json', 'w', encoding='utf-8'), ensure_ascii=False, default=str)
print('journal items', len(J), 'entries', sum(len(v) for v in J.values()), 'embedded', len(emb), 'manual_fields', len(mf))
