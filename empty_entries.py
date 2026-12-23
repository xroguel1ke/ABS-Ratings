"""F1130 (2026-12-23, user: 'du darfst leere Einträge selbst entfernen'): the entry of a book whose folder was moved or set aside stays in ABS - ABS does not notice it by itself (11 entries,
isMissing = 0 a quarter of an hour later). run() removes such entries of the configured libraries, never one of Manga / Graphic Audio.

Candidates without a scan or a walk (candidates()): marked missing in the listing, two entries of one book, an e-book ABS did not deliver to ebook_content.py, 'path not found' in the chain's
redownload_status.json, books of the last 48 h (cache disk). Each is ONE question to ABS: is this folder there (POST /api/filesystem/pathexists)? NOT the item scan: that one empties the entry's
file list at once, also when only the disk is away - it comes last, as ABS's own word before the deletion.
What has to hold for a deletion: the folder is gone at two checks at least WAIT_H apart and once more right before the DELETE; no folder of the same name in other letters (case, Unicode form) without an entry of its own; the chain is not at work on the book; other books of the library are there (near ones and a sample, all of them); not more than MASS books missing
without another place; at most PER_RUN / PER_DAY; no progress or bookmark of any user, no collection or playlist (or the other copy of the book has the same); your own values are on the moved
book; the entry is kept (empty_entries/<item>.json) and journaled. An answer that failed ends the step, nothing is deleted. What the tool may not decide goes on the review list (kind 'empty_entry')."""
import json, logging, os, random, re, time, unicodedata
from collections import Counter

FILE, FOLDER, KIND, SOURCE = 'empty_entries.json', 'empty_entries', 'empty_entry', 'empty_entry1130'
CARRY = 'manual_moved1130'   # 'manual': your own values stay yours on the new entry
ON = os.getenv('EMPTY_ENTRIES', 'true').strip().lower() == 'true'
WAIT_H = max(1.0, float(os.getenv('EMPTY_ENTRIES_WAIT_HOURS', '6') or 6))   # between the two checks; also how often an entry on the review list is looked at again
PER_RUN, PER_DAY = int(os.getenv('EMPTY_ENTRIES_PER_RUN', '5') or 5), int(os.getenv('EMPTY_ENTRIES_PER_DAY', '15') or 15)
MASS = int(os.getenv('EMPTY_ENTRIES_MASS', '25') or 25)   # more books of a library without a folder and without another place: a disk is away, you decide
PROBES, NEAR, SAMPLE, NEW_H, LATE_DAYS = 40, 2, 40, 48, 90   # SAMPLE: one of eight disks away stays unseen by 8 books in 34 of 100 cases, by 40 in less than 1
RE_NEVER = re.compile(r'(?i)manga|graphic\s*audio|comic')
RE_NEVER_PATH = re.compile(r'(?i)graphic\s*audio')   # such a book in another library
RE_NO_PATH = re.compile(r'(?i)nicht gefunden|not found')
RE_MINE = re.compile(r'(?:applied:)?(?:manual|book-|book_page|review|series_page|user_decision)')   # journal sources of your own choice
FIELDS = ('title', 'subtitle', 'authors', 'narrators', 'series', 'genres', 'publishedYear', 'publisher', 'language', 'isbn', 'asin', 'description')
LOCK_OF = {'publishedYear': ('lock_year', 'lock_publishedYear')}


class Stop(Exception): """An answer that failed or that nobody can trust: the step ends here, nothing (more) is deleted."""


def md(it): return (it.get('media') or {}).get('metadata') or {}
def core(x): return fold(re.sub(r'^\s*\d+(?:\.\d+)?\s*[-–]\s*|\s*[({\[][^(){}\[\]]*[)}\]]\s*$', '', str(x or ''))) or fold(x)   # '03 - Title {Narrator}' = 'Title'
def fold(x): return re.sub(r'[\W_]+', '', unicodedata.normalize('NFC', str(x or '')).casefold())


def last_writes(A, key):
    """{field: [journal entries, oldest first]} of one book: real writes that were not undone. Reads the journal once (0.1 - 0.4 s): for single books only."""
    out, gone = {}, A._undone_ids()
    try:
        for line in A.journal_lines(A.CHANGES_FILE, f'"{key}"'):
            try: e = json.loads(line)
            except ValueError: continue
            if isinstance(e, dict) and e.get('key') == key and not e.get('dry_run') and f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}" not in gone: out.setdefault(e.get('field'), []).append(e)
    except FileNotFoundError: pass
    return out


def same_book(a, b, audio):
    """Two entries of one book (listing or single form). Audiobooks: the same recording."""
    x, y = md(a), md(b)
    if audio and x.get('asin') and y.get('asin'): return str(x['asin']).upper() == str(y['asin']).upper()
    sig = lambda m: (fold(m.get('title')), fold(str(m.get('authorName') or '').split(',')[0]), fold(m.get('language')), tuple(sorted(re.findall(r'#([\d.]+)', str(m.get('seriesName') or '')))))
    if sig(x) != sig(y) or not all(sig(x)[:2]): return False
    if not audio: return True
    n = lambda m: {fold(p) for p in str(m.get('narratorName') or '').split(',')} - {''}
    d, e = (float((i.get('media') or {}).get('duration') or 0) for i in (a, b))
    return bool(n(x)) and n(x) == n(y) and bool(d and e) and abs(d - e) <= 120


class Run:
    def __init__(self, A):
        self.A, self.now, self.path = A, time.time(), os.path.join(A.SCRIPT_DIR, FILE)
        st = A.rw_json(self.path, track=False) or {}
        if not isinstance(st, dict) or not st and os.path.exists(self.path) and os.path.getsize(self.path) > 2: raise Stop(f'{FILE} cannot be read')   # else the day's count would start anew
        self.st = {'open': {}, 'seen': {}, 'days': {}, 'done': {}, 'there': {}, 'hint': [], 'bad': {}, **st}
        if not 0 <= self.now - self.st.get('at', self.now) < 30 * 86400:   # the clock was or is wrong (or a long break): the waiting begins anew
            for e in self.st['open'].values(): e.update(first=self.now, last=self.now, n=1)
        self.st['at'] = self.now; self.proved = {}; self.users = self.held = None; self.asked = {}; self.probes = 0; self.deleted = 0

    # ---- ABS
    def call(self, method, path, want=(200,), **kw):
        try: r = self.A.abs_session.request(method, f'{self.A.ABS_URL}{path}', **{'timeout': 60, **kw})
        except Exception as e: raise Stop(f'ABS did not answer ({type(e).__name__})')
        if r.status_code not in want: raise Stop(f"ABS answered {method} {path.split('?')[0]} with HTTP {r.status_code}" + (' (the ABS access of the tool needs an administrator with the rights to upload and delete)' if r.status_code in (401, 403) else ''))
        return r

    def data(self, method, path, **kw):
        r = self.call(method, path, **kw)
        try: d = r.json()
        except Exception: raise Stop(f'ABS sent no data for {path}')
        if not isinstance(d, dict): raise Stop(f'ABS sent no data for {path}')
        return d

    def item(self, iid):
        d = self.data('GET', f'/api/items/{iid}', params={'expanded': 1})
        if d.get('id') != iid or not isinstance(d.get('media'), dict) or not isinstance(d['media'].get('metadata'), dict): raise Stop(f'ABS sent no data for the entry {iid}')
        return d

    def load(self):
        A = self.A; self.libs, self.items = {}, {}
        for l in self.data('GET', '/api/libraries').get('libraries') or []:
            if l.get('id') not in {*A.LIBRARY_IDS, *A.EBOOK_LIBRARY_IDS} or l.get('mediaType') != 'book' or RE_NEVER.search(str(l.get('name') or 'manga')): continue
            self.libs[l['id']] = [p for f in l.get('folders') or [] if (p := str(f.get('fullPath') or '').rstrip('/')) and not RE_NEVER.search(p)]
        if not self.libs: raise Stop('ABS did not list the libraries')
        for lid in self.libs:
            d = self.data('GET', f'/api/libraries/{lid}/items', params={'limit': 0}, timeout=600); its = d.get('results')
            if not isinstance(its, list) or not its or d.get('total') not in (None, len(its)): raise Stop(f'the listing of library {lid} is empty or not complete')
            for it in its:
                if it.get('id') and it.get('mediaType') in (None, 'book') and self.root(lid, it.get('path')) and not RE_NEVER_PATH.search(it['path']): self.items[f"{lid}_{it['id']}"] = it
        self.index = {}
        for k, it in self.items.items():
            for x in self.marks(it): self.index.setdefault((self.audio(k), x), []).append(k)

    def root(self, lid, path): return next((f for f in self.libs[lid] if str(path or '').startswith(f + '/')), None)

    @staticmethod
    def marks(it): m = md(it); return {x for x in (str(m.get('asin') or '').upper(), 't ' + fold(m.get('title'))) if len(x) > 2}

    def there(self, key, it):
        """Is the folder of this entry on the disk? True / False / 'hidden' (it lies in the folder of another entry). Anything else ends the step."""
        lid, p = key.split('_', 1)[0], str(it['path']).rstrip('/')
        if p in self.asked: return self.asked[p]
        root = self.root(lid, p); d = self.data('POST', '/api/filesystem/pathexists', json={'directory': p[len(root) + 1:], 'folderPath': root}); self.probes += 1
        if not isinstance(d.get('exists'), bool): raise Stop('ABS did not say whether a folder is there')
        up, hosts = p, {str(i['path']).rstrip('/') for k, i in self.items.items() if k.startswith(lid + '_') and not i.get('isMissing')}
        inside = False
        while not inside and '/' in up.strip('/'): up = up.rsplit('/', 1)[0]; inside = up in hosts   # F1060: such a book is there, ABS only hides it
        x = self.asked[p] = 'hidden' if inside or 'libraryItemTitle' in d else d['exists']
        return x

    def again(self, k): self.asked.pop(str(self.items[k]['path']).rstrip('/'), None); return self.there(k, self.items[k])

    def other_spelling(self, k):
        """A folder without an entry of its own whose name differs only in case, Unicode form, signs, number or '{Narrator}' from the one that is gone: renamed, and ABS has not noticed. -> path or ''. Lists only the lowest folder that is there."""
        lid, p = k.split('_', 1)[0], str(self.items[k]['path']).rstrip('/'); root = self.root(lid, p); base = p; taken = {str(i['path']).rstrip('/') for o, i in self.items.items() if o != k}
        while base != root:
            base = base.rsplit('/', 1)[0]
            if base == root or self.data('POST', '/api/filesystem/pathexists', json={'directory': base[len(root) + 1:], 'folderPath': root}).get('exists') is True: break
        def find(at, rest):
            L = self.data('GET', '/api/filesystem', params={'path': at, 'level': 0}).get('directories')
            if not isinstance(L, list) or not L and at == root: raise Stop('ABS did not list a folder of the library')
            for n in sorted((str(x.get('dirname') or '') for x in L), key=lambda n: n != rest[0]):
                if n != rest[0] and (not core(n) or core(n) != core(rest[0])): continue
                x = f'{at}/{n}' if len(rest) == 1 else find(f'{at}/{n}', rest[1:])
                if x and x not in taken: return x
            return ''
        return find(base, p[len(base) + 1:].split('/'))

    def chain_busy(self):
        """Books the chain has an order for and has not given up: the folder may be gone because it is being replaced."""
        A = self.A; r = lambda p: (lambda d: d if isinstance(d, dict) else {})(A.rw_json(p, track=False)); s = r(A.REDOWNLOAD_STATUS_FILE)
        return {k for p in (A.REDOWNLOAD_FILE, A.EBOOK_FAULTS_FILE, os.path.join(A.SCRIPT_DIR, 'ebook_fan.json')) for k in r(p) if str((s.get(k) or {}).get('status') or '') not in ('skipped', 'failed', 'no_asin')}

    # ---- who
    def audio(self, key): return key.split('_', 1)[0] in self.A.LIBRARY_IDS

    def candidates(self):
        """{key: why}, the surest first."""
        A, out = self.A, {}; r = lambda n: (lambda d: d if isinstance(d, dict) else {})(A.rw_json(os.path.join(A.SCRIPT_DIR, n), track=False))
        for k, it in self.items.items():
            if it.get('isMissing'): out[k] = 'marked missing by ABS'
        for k, v in r('redownload_status.json').items():
            if k in self.items and isinstance(v, dict) and RE_NO_PATH.search(str(v.get('note') or '')): out.setdefault(k, 'the chain did not find its folder')
        for k, e in (r('ebook_content.json').get('books') or {}).items():
            if k in self.items and isinstance(e, dict) and e.get('f') and 'v' not in e: out.setdefault(k, 'ABS did not deliver its file')
        for k in self.st['hint']:
            if k in self.items: out.setdefault(k, 'a book beside it is gone')
        twice = {}
        for k, it in self.items.items():
            m, l = md(it), k.split('_', 1)[0]
            if m.get('asin'): twice.setdefault((l, 'asin', str(m['asin']).upper()), []).append(k)
            twice.setdefault((l, fold(m.get('title')), fold(str(m.get('authorName') or '').split(',')[0])), []).append(k)
        for g in twice.values():
            for k in g if len(g) > 1 else ():
                if any(o != k and same_book(self.items[k], self.items[o], self.audio(k)) for o in g): out.setdefault(k, 'two entries of this book')
        for k, it in sorted(self.items.items(), key=lambda x: -(x[1].get('addedAt') or 0)):
            if max(it.get('addedAt') or 0, it.get('mtimeMs') or 0) > (self.now - NEW_H * 3600) * 1000: out.setdefault(k, 'new')
        return out

    def look(self):
        """First and second checks. -> keys that are gone long enough."""
        A, op, seen, ready = self.A, self.st['open'], self.st['seen'], []
        for k in [k for k in op if k not in self.items and os.path.exists(self.file(k))]:   # a run that was killed between the DELETE and its notes
            if not A.DRY_RUN and (d := self.kept(k)).get('deleted'): self.note(k, d)
        for k in [k for k, e in op.items() if k not in self.items or str(self.items[k]['path']) != e['it']['path']]: self.forget(k)   # gone from ABS, or ABS found the folder at its new place
        self.st['there'] = {k: v for k, v in self.st['there'].items() if k in self.items and self.items[k].get('isMissing')}
        for k, e in list(op.items()):
            if e['first'] > self.now or e['last'] > self.now: e.update(first=self.now, last=self.now, n=1)   # the clock was wrong
            if self.now - e['last'] < WAIT_H * 3600: continue
            x = self.there(k, self.items[k])
            if x is not False: logging.info(f"   🗂️ '{e['t']}': the folder is there again"); self.forget(k); seen[k] = [self.now, self.items[k]['path']]; continue
            e.update(last=self.now, n=e['n'] + 1); ready.append(k)
        self.st['seen'] = seen = {k: v for k, v in seen.items() if k in self.items and v[1] == self.items[k]['path'] and 0 <= self.now - v[0] < 7 * 86400}
        for k, why in self.candidates().items():
            it = self.items[k]
            if k in op or k in seen and self.now - seen[k][0] < (WAIT_H if it.get('isMissing') else 24 if why == 'new' else 168) * 3600: continue
            if self.probes >= PROBES: break
            x = self.there(k, it); t = md(it).get('title') or it['path']
            if x is False:
                if A.DRY_RUN: logging.info(f"   🗂️ '{t}': its folder is gone ({why}) - a real run would look again after {WAIT_H:g} h: {it['path']}"); continue
                self.keep(k); m = md(it)
                op[k] = {'first': self.now, 'last': self.now, 'n': 1, 'why': why, 't': t, 'it': {f: it.get(f) for f in ('id', 'path', 'size', 'addedAt')} | {'media': {'duration': (it.get('media') or {}).get('duration'),
                         'metadata': {f: m.get(f) for f in ('title', 'authorName', 'narratorName', 'seriesName', 'language', 'asin', 'isbn')}}}}
                logging.info(f"   🗂️ '{t}': its folder is gone ({why}) - looked at again after {WAIT_H:g} h: {it['path']}"); continue
            seen[k] = [self.now, it['path']]; self.st['hint'] = [h for h in self.st['hint'] if h != k]
            if not it.get('isMissing') or A.DRY_RUN: continue
            if x is True and not it.get('isFile'): self.call('POST', f"/api/items/{it['id']}/scan", timeout=300); x = self.item(it['id']).get('isMissing')   # the folder is there: ABS only has to look
            if x: self.st['there'][k] = ['hidden' if x == 'hidden' else 'folder', t, it['path']]
        return [k for k in ready if self.now - op[k]['first'] >= WAIT_H * 3600 and op[k]['n'] >= 2]

    # ---- the entry as it was
    def file(self, k): return os.path.join(self.A.SCRIPT_DIR, FOLDER, k.split('_', 1)[1] + '.json')

    def keep(self, k):
        """The whole entry, before anything touches it (the item scan empties its file list, length and chapters)."""
        A, p = self.A, self.file(k); it = self.item(k.split('_', 1)[1]); own = own_values(A, k, it)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if (it.get('media') or {}).get('coverPath'):   # DELETE removes ABS's own copy of the picture, too
            r = self.call('GET', f"/api/items/{it['id']}/cover", want=(200, 404, 500), params={'raw': 1})
            if r.status_code == 200 and r.content:
                with open(p[:-5] + '.cover', 'wb') as f: f.write(r.content)
        A.rw_json(p, {'key': k, 'kept': time.strftime('%Y-%m-%d %H:%M'), 'own': own, 'item': it}); self.kept(k)

    def kept(self, k):
        d = self.A.rw_json(self.file(k), track=False)
        if not isinstance(d, dict) or d.get('key') != k or not (d.get('item') or {}).get('media'): raise Stop(f"the kept entry {FOLDER}/{os.path.basename(self.file(k))} cannot be read")
        return d

    def forget(self, k):
        e = self.st['open'].pop(k, None)
        if e and k in self.items and not self.A.DRY_RUN:   # nothing was deleted: the copy is not needed
            for x in (self.file(k), self.file(k)[:-5] + '.cover'):
                if os.path.exists(x): os.remove(x)

    # ---- guards
    def moved_to(self, k, it=None, alive=True):
        """The entries of the same book whose folder is there."""
        it = it or self.st['open'][k]['it']; a = self.audio(k)
        out = sorted({o for x in self.marks(it) for o in self.index.get((a, x), ()) if o != k and o in self.items and o not in self.st['open'] and not self.items[o].get('isMissing') and same_book(it, self.items[o], a)})
        return [o for o in out if self.there(o, self.items[o]) is True] if alive else out

    def storage(self, lid, keys):
        """The proof that the disks are there: the nearest books of each candidate and a sample of the library, every one of them. One that is missing: no deletion here for WAIT_H, it is a candidate itself."""
        if 0 <= self.now - self.st['bad'].get(lid, 0) < WAIT_H * 3600: return 'other books of this library were not there a short time ago'
        live = [k for k in self.items if k.startswith(lid + '_') and k not in self.st['open'] and not self.items[k].get('isMissing')]
        if len(live) < max(NEAR, 5): return 'too few other books in this library to prove that the disk is there'
        ask = set(random.Random(int(self.now)).sample(live, min(SAMPLE, len(live))))
        for k in keys: p = self.items[k]['path']; ask |= set(sorted(live, key=lambda o: (-len(os.path.commonprefix([p, self.items[o]['path']])), o))[:NEAR])
        for o in sorted(ask):
            if self.there(o, self.items[o]) is True: continue
            self.st['seen'].pop(o, None); self.st['hint'] = [*self.st['hint'], o][-50:]; self.st['bad'][lid] = self.now; return f"'{md(self.items[o]).get('title')}' is not there either"
        return ''

    def progress(self, media_id, iid, others=()):
        """Names of the users with progress or a bookmark in this entry that none of the others (entries of the same book) has as well."""
        if self.users is None:
            us = self.data('GET', '/api/users').get('users')
            if not isinstance(us, list) or not any(u.get('type') == 'root' for u in us if isinstance(u, dict)): raise Stop('ABS did not list all users')
            got = []
            for u in us:
                d = self.data('GET', f"/api/users/{u['id']}")
                if d.get('id') != u['id'] or not isinstance(d.get('mediaProgress'), list) or not isinstance(d.get('bookmarks'), list): raise Stop('the progress of a user cannot be read')
                got.append(d)
            self.users = got
        if not media_id: raise Stop(f'ABS does not name the book of the entry {iid}')
        out = []
        for u in self.users:
            mine = lambda i, m: [p for p in u['mediaProgress'] if p.get('mediaItemId') == m or p.get('libraryItemId') == i]
            far = lambda p: (bool(p.get('isFinished')), max(p.get('progress') or 0, p.get('ebookProgress') or 0))
            there = [far(p) for i, m in others for p in mine(i, m)]
            if any(not there or far(p) > max(there) for p in mine(iid, media_id)) or any(b.get('libraryItemId') == iid for b in u['bookmarks']): out.append(str(u.get('username')))
        return out

    def lists(self, iid, others=()):
        """Names of the collections and playlists (only those the tool's own user sees) with this entry and none of the others."""
        if self.held is None:
            self.held = []
            for what in ('collections', 'playlists'):
                L = self.data('GET', f'/api/{what}').get(what)
                if not isinstance(L, list): raise Stop(f'ABS did not list the {what}')
                self.held += [(c.get('name'), {i for b in c.get('books') or c.get('items') or [] for i in (b.get('id'), b.get('libraryItemId')) if i}) for c in L]
        return [str(n) for n, ids in self.held if iid in ids and not ids & set(others)]

    # ---- the end
    def settle(self, k):
        """One entry whose folder is surely gone. -> '' = deleted, else [code, detail] for the review list."""
        A, e, iid = self.A, self.st['open'][k], k.split('_', 1)[1]
        if self.now - e.get('refused', 0) < 86400: return ['refused']   # asked again once a day: you may have given the right
        to = self.moved_to(k); k_ = self.kept(k); own = k_['own']; ids = [(o.split('_', 1)[1], (self.items[o].get('media') or {}).get('id')) for o in to]; at = '; '.join(self.items[o]['path'] for o in to)
        now = self.item(iid)
        if str(now.get('path')) != e['it']['path'] or now.get('libraryId') not in (None, k.split('_', 1)[0]) or now.get('mediaType') not in (None, 'book'): raise Stop(f"the entry of '{e['t']}' has changed meanwhile")
        if now.get('isFile'): return ['file', at]
        try: u = self.progress((now.get('media') or {}).get('id'), iid, ids); e.pop('blind', None)
        except Stop as x:
            e['blind'] = e.get('blind', 0) + 1
            if e['blind'] >= 3: e['review'] = ['users', str(x)]
            raise
        if u: return ['progress', ', '.join(u), at]
        if c := self.lists(iid, [i for i, _ in ids]): return ['collection', ', '.join(c), at]
        if not to and k in self.chain_busy(): return self.wait(e, 'the chain is at work on this book')
        if (o_ := own_values(A, k, now)) != own: own = {**own, 'locks': sorted({*own['locks'], *o_['locks']}), 'cover': own['cover'] or o_['cover'], **{f: {**own[f], **o_[f]} for f in ('fields', 'files')}}   # set by you since the first check
        if has_own(own) and len(to) > 1: return ['several', at]
        lid = k.split('_', 1)[0]
        if lid not in self.proved: self.proved[lid] = self.storage(lid, self.ready[lid])
        if self.proved[lid]: return self.wait(e, self.proved[lid])
        if x := self.other_spelling(k): return ['folder', x]
        if has_own(own) and to and not carry(self, k, own, to[0]): return ['values', at]
        self.call('POST', f'/api/items/{iid}/scan', timeout=300); now = self.item(iid)   # ABS's own word
        if now.get('isMissing') is not True or now.get('libraryFiles'): return ['folder', now.get('path')]
        if self.again(k) is not False: return self.wait(e, 'its folder is there again')   # an empty folder is 'missing' for ABS as well: a book just being replaced
        d = time.strftime('%Y-%m-%d'); self.st['days'] = {d: self.st['days'].get(d, 0) + 1}
        A.rw_json(self.file(k), {**k_, 'own': own, 'title': e['t'], 'it': e['it'], 'deleted': time.strftime('%Y-%m-%d %H:%M'), 'moved_to': to, 'result': A.RESULTS.get(k), 'override': A.OVERRIDES.get(k)})
        if not self.kept(k).get('deleted'): raise Stop('the kept entry was not written')
        self.save()   # counted before: a run killed here does not begin anew
        r = self.call('DELETE', f'/api/items/{iid}', want=(200, 403))   # never ?hard=1: that would delete files
        if r.status_code == 403: e['refused'] = self.now; A.rw_json(self.file(k), {**k_, 'own': own}); return ['refused']
        self.deleted += 1; self.items.pop(k); self.note(k, self.kept(k))
        logging.info(f"   🗂️ '{e['t']}': empty entry removed" + (f", the book stands at {at}" if at else '') + f" (kept: {FOLDER}/{iid}.json)")
        return ''

    def wait(self, e, why): logging.info(f"   🗂️ '{e['t']}': the empty entry stays for now: {why}"); return ''   # nothing for the review list

    def note(self, k, d):
        """What belongs to a deletion: journal, your values for a book that comes back, review list."""
        A, iid = self.A, k.split('_', 1)[1]
        if not d.get('noted'):
            A.journal_change(iid, k, d.get('title'), 'entry', {'path': d['it']['path'], 'asin': md(d['item']).get('asin'), 'kept': f'{FOLDER}/{iid}.json'}, None, SOURCE); A.rw_json(self.file(k), {**d, 'noted': True})
        if has_own(d['own']) and not d.get('moved_to'): self.st['done'][k] = {'at': self.now, 'it': d['it'], 't': d.get('title')}   # the book may come back as a new entry
        self.st['open'].pop(k, None); self.save(); A.review_drop_missing([k], 'its folder is gone, the empty entry was removed')

    def late(self):
        """A book you had given values comes back after its entry was removed."""
        for k, e in list(self.st['done'].items()):
            if self.now - e['at'] > LATE_DAYS * 86400 or not os.path.exists(self.file(k)): self.st['done'].pop(k); continue
            to = self.moved_to(k, e['it'], alive=False)
            if len(to) == 1 and carry(self, k, self.kept(k)['own'], to[0]): self.st['done'].pop(k)

    def finish(self, ready):
        for lid in self.libs:
            keys = [k for k in ready if k.startswith(lid + '_')]
            if not keys: continue
            lost = [k for k, i in self.items.items() if k.startswith(lid + '_') and (k in self.st['open'] or i.get('isMissing')) and k not in self.st['there'] and not self.moved_to(k, i if k not in self.st['open'] else None, alive=False)]
            if len(lost) > MASS:
                for k in self.st['open']:
                    if (self.st['open'][k].get('review') or [''])[0] == 'mass': self.st['open'][k].pop('review')
                logging.warning(f"   🗂️ {len(lost)} books of one library have no folder and stand nowhere else: perhaps a disk is away - no entry removed"); self.st['open'][keys[0]]['review'] = ['mass', len(lost)]; continue
            for e in (self.st['open'][k] for k in self.st['open'] if k.startswith(lid + '_')):
                if (e.get('review') or [''])[0] == 'mass': e.pop('review')
            left = lambda: min(PER_RUN - self.deleted, PER_DAY - self.st['days'].get(time.strftime('%Y-%m-%d'), 0))
            keys = sorted(keys, key=lambda k: (bool(self.st['open'][k].get('review')), self.st['open'][k]['first']))[:20]   # what waits for you never takes the place of the others
            if left() <= 0: continue
            self.ready = {lid: keys}
            for k in keys:
                if left() <= 0: break
                x = self.settle(k)
                if not x and k in self.st['open']: self.st['open'][k].pop('review', None)
                if x: self.st['open'][k]['review'] = x; logging.info(f"   🗂️ '{self.st['open'][k]['t']}': the empty entry stays, it is on the review list ({': '.join(map(str, x))})")

    def save(self):
        if not self.A.DRY_RUN: self.A.rw_json(self.path, self.st)

    def reviews(self):
        """The review list says what the state says; the rest of this kind goes."""
        A = self.A; want = {(k, x[0]): (e['t'], x) for k, e in self.st['open'].items() if (x := e.get('review'))} | {(k, x[0]): (x[1], [x[0], x[2]]) for k, x in self.st['there'].items()}
        for (k, code), (t, x) in want.items(): A.add_review(k, t, KIND, code, text(x), None, {'x': x[1:]})
        with A.IO_LOCK:
            q = A.rw_json(A.REVIEW_FILE) or []; n = 0
            for x in q if isinstance(q, list) else []:
                if not isinstance(x, dict) or x.get('kind') != KIND or x.get('status', 'open') != 'open': continue
                w = want.get((x.get('key'), x.get('candidate')))
                if not w: A._close698(x, 'resolved', 'settled'); n += 1
                elif x.get('reason') != (why := text(w[1])): x.update(reason=why, ctx={'x': w[1][1:]}); n += 1
            if n: A.rw_json(A.REVIEW_FILE, q)


REASON = {'progress': 'its folder is gone, but these users have progress or bookmarks in the entry: {0}. The same book stands at: {1}',
          'collection': 'its folder is gone, but the entry is in: {0}. The same book stands at: {1}', 'several': 'its folder is gone and the book stands at several places, your own values fit only one: {0}',
          'values': 'its folder is gone, your own values could not be written to the book at {0}', 'file': 'a single file without a folder of its own is gone: ABS cannot check it. The same book stands at: {0}',
          'folder': "ABS calls the book missing, its folder is there: {0}", 'hidden': 'ABS calls the book missing, its folder lies in the folder of another book: {0}',
          'refused': 'its folder is gone, ABS does not let the tool delete entries', 'mass': '{0} books of this library have no folder and stand nowhere else: is a disk away?',
          'users': 'its folder is gone, but the tool cannot read the progress of all users ({0}): its ABS access needs the admin right'}


def text(x): return re.sub(r'\s*(?:The same book stands at|written to the book at): $', '', REASON[x[0]].format(*x[1:], '', ''))


def own_values(A, key, it):
    """What is YOURS on this entry: locks, the values under them, values you set (journal), overrides, manual_fields, user_drops. A value typed in ABS itself leaves no trace - only its lock does."""
    import abs_series as S
    m, media = md(it), it.get('media') or {}; raw = {t.strip() for t in media.get('tags') or [] if isinstance(t, str)}; locks = S.expand_locks(raw); last = last_writes(A, key)
    mine = lambda f: bool(last.get(f)) and bool(RE_MINE.match(str(last[f][-1].get('source') or '')))
    held = lambda f: f'lock_{f}' in locks or 'lock_all' in locks or any(x in locks for x in LOCK_OF.get(f, ()))
    eq = lambda f, v: (A.normalize_desc(v) == A.normalize_desc(m.get(f))) if f == 'description' else A.listing_value(f, v) == A.listing_value(f, m.get(f))
    strip = lambda f, v: [{'name': a.get('name')} for a in v or []] if f == 'authors' else [{'name': s.get('name'), 'sequence': s.get('sequence')} for s in v or []] if f == 'series' else v
    return {'locks': sorted(t for t in raw if t.startswith('lock_')), 'fields': {f: strip(f, m.get(f)) for f in FIELDS if held(f) or mine(f) and eq(f, last[f][-1].get('new'))},
            'cover': bool(media.get('coverPath')) and (held('cover') or mine('cover')), 'chapters': media.get('chapters') if media.get('chapters') and (held('chapters') or mine('chapters')) else None,
            'files': {n: d[key] for n, d in (('overrides', A.OVERRIDES), ('manual', A.MANUAL_FIELDS), ('drops', A.USER_DROPS)) if d.get(key)}}


def has_own(o): return any(o.get(x) for x in ('locks', 'fields', 'cover', 'chapters', 'files'))


def carry(run, key, own, to):
    """Your values from the entry of the old folder to the one of the new folder; what is yours there already stays. -> True when all of it stands there."""
    A, iid = run.A, to.split('_', 1)[1]; it = run.item(iid); m, media = md(it), it['media']; there = own_values(A, to, it); tags = [t for t in media.get('tags') or []]
    same = lambda f, v, m_: (A.normalize_desc(v) == A.normalize_desc(m_.get(f))) if f == 'description' else sorted(A.listing_value(f, v).split(', ')) == sorted(A.listing_value(f, m_.get(f)).split(', '))
    up = {f: v if v is not None else ([] if f in ('authors', 'narrators', 'series', 'genres') else '') for f, v in own['fields'].items() if f not in there['fields']}
    up = {f: v for f, v in up.items() if not same(f, v, m) and not (f in ('title', 'authors') and not v)}; lock = [t for t in own['locks'] if t not in tags]; kept = run.file(key)[:-5] + '.cover'
    if A.DRY_RUN: return False
    if own['chapters'] and not there['chapters'] and own['chapters'] != media.get('chapters'):
        old = float((run.kept(key)['item'].get('media') or {}).get('duration') or 0)
        if abs(old - float(media.get('duration') or 0)) > 2 or not A.abs_set_chapters(iid, to, m.get('title'), own['chapters'], media.get('chapters') or [], CARRY): return False
    if own['cover'] and not there['cover']:
        import ebook_meta as E
        E.A = A
        if not os.path.exists(kept): return False
        with open(kept, 'rb') as f: pic = f.read()
        r = run.call('GET', f'/api/items/{iid}/cover', want=(200, 404, 500), params={'raw': 1})
        if r.content != pic and not E.set_cover_bytes750(iid, to, m.get('title'), pic, CARRY, r.status_code == 200): return False
    if up or lock:
        try: ok = A.abs_update(iid, to, m.get('title'), up, m, CARRY, tags=[*tags, *lock] if lock else None, old_tags=tags if lock else None)
        except Exception as e: logging.info(f"   🗂️ '{m.get('title')}': your values were not written ({type(e).__name__})"); return False
        x = run.item(iid)
        if not ok or not all(same(f, v, md(x)) for f, v in up.items()) or set(own['locks']) - set(x['media'].get('tags') or []): return False
    for name, mem, path in (('overrides', A.OVERRIDES, A.OVERRIDES_FILE), ('manual', A.MANUAL_FIELDS, A.MANUAL_FIELDS_FILE), ('drops', A.USER_DROPS, A.USER_DROPS_FILE)):
        mine = own['files'].get(name)
        if not mine: continue
        with A.IO_LOCK:
            d = A.rw_json(path)
            if not isinstance(d, dict) or not d and os.path.exists(path) and os.path.getsize(path) > 2: raise Stop(f'{os.path.basename(path)} cannot be read')
            new = {**mine, **(d.get(to) or {})}
            if d.get(to) != new: d[to] = new; A.rw_json(path, d)
            mem[to] = new
    logging.info(f"   🗂️ '{m.get('title')}': your own values are on the entry of the new folder ({', '.join([*up, *lock, *own['files']]) or 'they were there already'})")
    return True


def run(A):
    """One look per run. -> the number of removed entries."""
    if not ON or not A.LIBRARY_IDS + A.EBOOK_LIBRARY_IDS or A.recorder.RECORD_DIR or A.recorder.REPLAY_DIR: return 0
    r = None
    try:
        A.wait_for_abs_scan('the empty entries'); r = Run(A); r.load(); ready = r.look()
        if not A.DRY_RUN: r.save(); r.finish(ready); r.late()
        elif ready: logging.info(f'   🗂️ {len(ready)} entries without a folder would be checked for removal')
    except Stop as e: logging.warning(f'   🗂️ Empty entries: {e} - nothing (more) removed, again next run')
    if r is None: return 0
    if not A.DRY_RUN and hasattr(r, 'items'): r.save(); r.reviews()
    if r.st['open']: logging.info(f"🗂️ Entries without a folder: {r.deleted} removed, {len(r.st['open'])} open ({dict(Counter((e.get('review') or ['waiting'])[0] for e in r.st['open'].values()))})")
    return r.deleted
