"""F900 (user 2026-12-22: 'new books must be right directly after the import, without anybody watching'): the self-check of new books.
The result of a new book's FIRST complete processing is kept (new_books.json) and compared with what Audiobookshelf holds in later runs:
'corrected later' = the tool itself had to change title, authors, series / number or narrators afterwards. Fields that are still empty after
24 hours go to the review lists that exist already. Only reads the listings a run loads anyway (note) and the tool's own writes (wrote);
never asks anybody, never changes metadata. main() calls begin() and finish(); the web UI reads summary()."""
import difflib, html, json, logging, os, re, sys, threading, time, unicodedata
from datetime import datetime, timezone

FILE = 'new_books.json'
KEEP_DAYS, WAIT_HOURS = 90, 24
MAIN = ('title', 'authors', 'series', 'narrators')  # the figure; subtitle, year and publisher are counted on their own
SIDE = ('subtitle', 'year', 'publisher')  # F974: the subtitle too; an empty one is no gap (most books have none)
GAPS = ('title', 'authors', 'narrators', 'cover', 'language', 'description', 'genres', 'year', 'publisher')
IMPORTANT = GAPS[:5]  # these go to the review list
GAP_NAMES = {'title': 'title', 'authors': 'author', 'narrators': 'narrator', 'cover': 'cover', 'language': 'language'}
REASON = f'still missing {WAIT_HOURS} hours after the import: '
KIND, CANDIDATE = 'missing', 'new_book'
RE_YOURS = re.compile(r'applied:(?!\d{8}-)|manual|review|series_page|book_page')  # journal sources of your own decisions in the web UI ('applied:<date>-...' = the tool's own test run, released by you)
MERGES = ('series_merge', 'duplicate_series', 'series_spelling', 'user_alias870')  # journal sources that only join / rename series
# the steps that judge one book; the first run they appear in is the one that processed it (_earlier)
BOOK_STEPS = ('ratings', 'audible_meta', 'hardcover_meta', 'audible_authors698', 'ebook_twin725', 'ebook_fields733', 'ebook_series732', 'ebook_hc725')
JOURNAL = {'publishedYear': 'year', 'authors': 'authors', 'narrators': 'narrators', 'series': 'series', 'title': 'title', 'subtitle': 'subtitle', 'publisher': 'publisher', 'language': 'language',
           'asin': 'asin', 'cover': 'cover', 'description': 'description', 'genres': 'genres'}
LATER_STEPS = ('series task failed', 'e-book series task failed', 'e-book task failed', 'years of the originals failed')  # these may still change the book
LOCK = threading.RLock()


class _Run:
    """What this run has seen (run-wide, guarded by LOCK; the book workers write through wrote())."""
    def __init__(self): self.reset()

    def reset(self, A=None, state=None, want=(), now=None):
        self.now = now or time.time()
        self.A, self.on, self.state = A, state is not None, state or {}
        self.want, self.view, self.seen, self.libs = set(want), {}, {}, set()


RUN = _Run()


# ---------------------------------------------------------------- comparing
def _names(v): return [x.strip() for x in str(v or '').split(',') if x.strip()]


def _words(s, translit):
    s = html.unescape(str(s or ''))
    if translit: s = unicodedata.normalize('NFC', s).translate(str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'ae', 'Ö': 'oe', 'Ü': 'ue'}))
    s = ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).casefold().replace('ø', 'o').replace('ł', 'l')
    s = re.sub(r"(?<=\w)['’`](?=\w)", '', s)
    return [w for w in re.findall(r'[^\W_]+', s) if w not in ('and', 'und')]


def _same(a, b): return any(''.join(_words(a, t)) == ''.join(_words(b, t)) for t in (False, True))


def _near(a, b):
    """Only spelled differently: every word the same or a long word with a slip ('Poter' / 'Potter'). A number, a short word or a plural is content."""
    wa, wb = _words(a, True), _words(b, True)
    if len(wa) != len(wb) or not wa: return _same(a, b)
    return all(x == y or (x.isalpha() and y.isalpha() and min(len(x), len(y)) >= 5 and x + 's' != y and y + 's' != x
                          and difflib.SequenceMatcher(None, x, y).ratio() >= 0.85) for x, y in zip(wa, wb))


def _person(a, b):
    """The same person written shorter or longer: 'Richard Feynman' / 'Richard P. Feynman', 'Dr. Sarah Malik' / 'S. Malik'."""
    wa, wb = ([w for w in _words(x, True) if w not in ('dr', 'prof')] for x in (a, b))
    if _near(a, b) or wa and wa == wb: return True
    if min(len(wa), len(wb)) < 2 or wa[-1] != wb[-1]: return False
    eq = lambda x, y: x == y or x[0] == y[0] and 1 in (len(x), len(y))
    short, long_ = sorted((wa[1:-1], wb[1:-1]), key=len)
    return eq(wa[0], wb[0]) and all(any(eq(x, y) for y in long_) for x in short)


def _parts(s): return [(m.group(1), m.group(2) or '') for p in str(s or '').split(', ') if p.strip() and (m := re.match(r'(.*?)(?: #(\S+))?$', p.strip()))]


def _part(x, y): return _num(x[1]) == _num(y[1]) and _near(x[0], y[0])


def _sets(a, b, eq):
    """Both lists hold the same entries (the order does not count)."""
    left = list(b)
    for x in a:
        hit = next((y for y in left if eq(x, y)), None)
        if hit is None: return False
        left.remove(hit)
    return all(any(eq(x, y) for x in a) for y in left)  # an entry twice is no other content


def _num(q):
    q = str(q or '').strip().replace(',', '.')
    return re.sub(r'^0+(?=\d)', '', re.sub(r'\.0+$', '', q)).casefold()


def level(field, a, b, split=None):
    """'' = the same, 'spelling' = only spelling / punctuation / capitals / order, 'content' = another value. split: 'A #1, B' -> [(name, number)]."""
    a, b = re.sub(r'\s+', ' ', str(a or '')).strip(), re.sub(r'\s+', ' ', str(b or '')).strip()
    if a == b: return ''
    if not a or not b: return 'content'
    if field == 'year': return '' if a[:4] == b[:4] else 'content'
    if field == 'publisher':  # F980: the other name of the same house ('HarperCollins Publishers', 'Yen On' on a recording) is no correction
        from abs_series import house980, spell_key790
        if spell_key790(house980(a, True)) == spell_key790(house980(b, True)): return 'spelling'
    if field in ('authors', 'narrators'): ok = _sets(_names(a), _names(b), _person)
    elif field == 'series':
        ok = _sets(_parts(a), _parts(b), _part) or bool(split) and _sets(split(a), split(b), _part)  # parts: several series without a number cannot be told apart by split
    else: ok = _near(a, b)
    return 'spelling' if ok else 'content'


# ---------------------------------------------------------------- what the run sees
def _joined(field, v):
    """A written value in the form of the listing ('Name, Name' / 'Series #1, Other')."""
    if field == 'series' and isinstance(v, (list, tuple)):
        return ', '.join(f"{x.get('name')} #{x['sequence']}" if str(x.get('sequence') or '').strip() else str(x.get('name')) for x in v if isinstance(x, dict) and x.get('name'))
    if isinstance(v, (list, tuple)): return ', '.join(str((x.get('name') if isinstance(x, dict) else x) or '') for x in v if x)
    return str(v if v is not None else '').strip()


def _text(v):
    """A description of its own: more than the tool's rating block."""
    v = str(v or '')
    try: v = RUN.A.strip_rating_block(v)
    except Exception: pass
    return bool(re.sub(r'<[^>]*>|&nbsp;|\s', '', str(v or '')))


def _lost(iid):
    """F1174: ABS names a cover file that does not exist."""
    E = sys.modules.get('ebook_meta')
    return bool(E and E.no_cover1174(iid, {'coverPath': 'x.jpg'}))


def look(it):
    """The fields of a listing item that count here."""
    media = it.get('media') or {}; m = media.get('metadata') or {}
    return {'title': _joined('title', m.get('title')), 'subtitle': _joined('subtitle', m.get('subtitle')), 'authors': _joined('authors', m.get('authorName') or m.get('authors')),
            'series': _joined('series', m.get('seriesName') or m.get('series')), 'narrators': _joined('narrators', m.get('narratorName') or m.get('narrators')),
            'year': _joined('year', m.get('publishedYear')), 'publisher': _joined('publisher', m.get('publisher')), 'language': _joined('language', m.get('language')),
            'cover': bool(media.get('coverPath')) and not _lost(it.get('id')), 'description': _text(m.get('description')), 'genres': bool(m.get('genres')),
            'asin': _joined('asin', m.get('asin')).upper(), 'dur': round(float(media.get('duration') or 0)), 'added': _ms(it.get('addedAt'))}


def _ms(v):
    try: return float(v or 0)
    except (TypeError, ValueError): return 0.0


def note(lib, its):
    """A library listing the run has just loaded: the new books' values as they stand now."""
    if not RUN.on: return
    try:
        with LOCK:
            RUN.libs.add(lib); from_ = max(RUN.state['since'], (RUN.now - (KEEP_DAYS + 1) * 86400) * 1000)
            if its: RUN.seen[lib] = {it.get('id') for it in its}  # an empty answer proves nothing
            for it in its or []:
                key = f"{lib}_{it.get('id')}"
                if it.get('mediaType') in (None, 'book') and (_ms(it.get('addedAt')) >= from_ or key in RUN.want or key in RUN.state['books']): RUN.view[key] = look(it)
    except Exception as e: logging.debug(f"New books: listing not read ({type(e).__name__}: {e})")


def wrote(key, field, new):
    """A write of the tool in this run (journal_change), after the listing was loaded."""
    if not RUN.on or field not in JOURNAL: return
    try:
        with LOCK:
            v = RUN.view.get(key)
            if v is None: return
            f = JOURNAL[field]
            v[f] = bool(new) if f in ('cover', 'genres') else _text(new) if f == 'description' else _joined(f, new).upper() if f == 'asin' else _joined(f, new)
    except Exception as e: logging.debug(f"New books: write not noted ({type(e).__name__}: {e})")  # never in the way of the journal line that follows


# ---------------------------------------------------------------- the state file
def clean(d):
    """The usable part of the state file; broken entries are left out."""
    d = d if isinstance(d, dict) else {}
    books = d.get('books') if isinstance(d.get('books'), dict) else {}
    num = lambda v: isinstance(v, (int, float)) and 0 <= v < 1e13  # (NaN is no number here)
    ok = lambda k, r: '_' in k and isinstance(r, dict) and isinstance(r.get('first'), dict) and num(r.get('t')) and num(r.get('added')) and num(r.get('pos') or 0) \
        and isinstance(r.get('fix', {}), dict) and all(isinstance(x, dict) and num(x.get('d') or 0) for x in r.get('fix', {}).values()) \
        and all(isinstance(r.get(f, []), list) and all(isinstance(g, str) for g in r.get(f, [])) for f in ('open', 'miss'))
    return {'since': d['since'] if num(d.get('since')) else 0, 'pos': int(d['pos']) if num(d.get('pos')) else 0, 'books': {k: r for k, r in books.items() if ok(k, r)}}


def begin(A, now=None):
    """Start of a run. The first real run only notes the time: books that are there already are stock."""
    RUN.reset()
    if A.DRY_RUN: return
    try:
        p = os.path.join(A.SCRIPT_DIR, FILE); d = clean(A.rw_json(p))
        if not d['since']:
            d['since'], d['pos'] = (now or time.time()) * 1000, _size(A); A.rw_json(p, d)
            logging.info('🆕 New books: self-check is on, every book added from now on is watched')
        want = {k.split('|')[0] for k in (A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_review.json'), track=False) or {}) if k.endswith('|' + KIND)}
        want |= {x.get('key') for x in A.rw_json(A.REVIEW_FILE, track=False) or [] if isinstance(x, dict) and x.get('kind') == KIND and x.get('status', 'open') == 'open'}
        RUN.reset(A, d, want, now)
    except Exception as e: logging.warning(f"New books: self-check left out in this run ({type(e).__name__}: {e})")


def gaps(v, ebook): return [f for f in GAPS if not v.get(f) and not (ebook and f == 'narrators')]


def _size(A):
    try: return os.path.getsize(A.CHANGES_FILE)
    except OSError: return 0


def _lines(A, start, ids):
    """[(place, entry)] of the journal from start on: the real writes of these items that were not undone, and the renamed series."""
    out, und = [], A._undone_ids()
    try: f = open(A.CHANGES_FILE, 'rb')
    except OSError: return out
    with f:
        f.seek(start); pos = start
        for raw in f:
            at, pos = pos, pos + len(raw)
            if b'"series_name"' not in raw and not ((m := RE_ITEM.search(raw)) and m.group(1) in ids): continue
            try: e = json.loads(raw.decode('utf-8', 'replace'))
            except ValueError: continue
            if isinstance(e, dict) and not e.get('dry_run') and f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}" not in und: out.append((at, e))
    return out


RE_ITEM = re.compile(rb'"item":\s*"([^"]*)"')


def _ids(keys): return {k.split('_', 1)[-1].encode() for k in keys}


def _journal(A, recs):
    """{(key, field): [entries]} written after each book's first result, without the ones you undid, and the renamed series. The journal only grows: read from the
    oldest place needed (a shorter file is a new one: by time)."""
    out, names, size = {}, [], _size(A)
    start = min(r.get('pos') or 0 for r in recs.values())
    for at, e in _lines(A, start if start <= size else 0, _ids(recs)):
        if e.get('field') == 'series_name': names.append(e); continue
        r = recs.get(e.get('key'))
        if not r or e.get('field') not in JOURNAL or (at < (r.get('pos') or 0) if (r.get('pos') or 0) <= size else _ts(e.get('ts')) < r['t']): continue
        out.setdefault((e['key'], JOURNAL[e['field']]), []).append(e)
    return out, names


def _earlier(A, state, keys, view):
    """{key: (place, {field: value})} for books an EARLIER run had processed already without reaching its end (stopped, rate limit, network, one book only):
    what that run had left in the book, where the book's own steps or you changed it since. The library-wide steps (series, spellings ...) had not run
    then: what they write now still belongs to the first processing."""
    if not keys: return {}
    size, by, out = _size(A), {}, {}
    for at, e in _lines(A, state['pos'] if state['pos'] <= size else 0, _ids(keys)):
        if e.get('key') in keys and _ts(e.get('ts')) >= view[e['key']]['added'] / 1000 - 60: by.setdefault(e['key'], []).append((at, e))
    for k, es in by.items():
        run = next((e.get('run') for _, e in es if e.get('source') in BOOK_STEPS), None)
        if run in (None, A.RUN_ID): continue
        n = next(i for i, (_, e) in enumerate(es) if e.get('run') == run and e.get('source') in BOOK_STEPS); was = {}
        for at, e in es[n:]:
            f = JOURNAL.get(e.get('field'))
            if f in MAIN + SIDE and e.get('run') != run and f not in was and (e.get('source') in BOOK_STEPS or RE_YOURS.match(str(e.get('source') or ''))): was[f] = (at, _joined(f, e.get('old')))
        if was: out[k] = (min(at for at, _ in was.values()), {f: v for f, (_, v) in was.items()})
    return out


def _ts(s):
    try: return datetime.fromisoformat(str(s)).timestamp()
    except ValueError: return 0.0


def who(field, first, now_, entries, names=(), split=None):
    """Who gave the book its present value: 'tool' or 'you' (web UI, or changed in Audiobookshelf without the tool)."""
    same = lambda a, b: level(field, a, b, split) != 'content'
    cur, yours = first, None
    for e in entries:
        old = None if e.get('old') is None else _joined(field, e['old'])
        if old is not None and not same(old, cur): yours = old  # somebody else had changed it in between
        cur = _joined(field, e.get('new'))
        if RE_YOURS.match(str(e.get('source') or '')): yours = cur
    if field == 'series':  # a series renamed as a whole has no entry per book
        for e in names:
            if e.get('old') and not same(cur, now_): cur = _renamed(cur, e['old'], e.get('new'))
    return 'tool' if same(cur, now_) and not (yours is not None and same(yours, now_)) else 'you'


def _renamed(s, old, new): return re.sub(rf"(?:^|(?<=, )){re.escape(str(old))}(?= #|, |$)", lambda _: str(new or ''), str(s or ''))


def series_kept(first, now_, entries, names=()):
    """The book is still in the series of its first result under the same number: series were only renamed as a whole, joined, or another one came on top.
    A number the book did not have before is a correction."""
    cur = str(first or '')
    for e in sorted([*names, *(e for e in entries if e.get('source') in MERGES)], key=lambda e: _ts(e.get('ts'))):
        if e.get('field') == 'series_name': cur = _renamed(cur, e.get('old'), e.get('new')); continue
        old, new = ([(str(x['name']), str(x.get('sequence') or '')) for x in e.get(w) or [] if isinstance(x, dict) and x.get('name')] if isinstance(e.get(w) or [], list) else [] for w in ('old', 'new'))
        for n, q in old:
            if any(n == m for m, _ in new): continue
            to = [m for m, p in new if _num(p) == _num(q)] or ([m for m, _ in new] if not q else [])
            if len(to) == 1: cur = _renamed(cur, n, to[0])
    a, b = _parts(cur), _parts(now_)
    a = [x for x in a if x[1] or not any(y[1] and _near(x[0], y[0]) for y in a)]  # joined with the numbered one
    return bool(a) and all(any(_part(x, y) for y in b) for x in a) and (any(q for _, q in a) or not any(q for _, q in b))


def _splitter(A, lib):
    known = A.LIB_SERIES_NAMES.get(lib)
    return lambda v: A.split_series_name(v, known)


def _compare(A, books, view, faults, now):
    """The later changes of the books known already. -> keys with a new correction by the tool."""
    todo, late = {}, []
    for key, r in books.items():
        v = view.get(key)
        if not v or r.get('rep'): continue
        f = r['first']; fix = r.setdefault('fix', {})
        if key in faults or f.get('dur') and v['dur'] and abs(f['dur'] - v['dur']) > 60: r['rep'] = now; continue  # another file
        ask = ['asin'] if f.get('asin') and v['asin'] and v['asin'] not in (f['asin'], r.get('asin')) else []
        for x in MAIN + SIDE:
            if x == 'subtitle' and x not in f: continue  # first result noted before F974
            lv = level(x, f.get(x), v[x], _splitter(A, key.split('_', 1)[0]))
            if not lv: fix.pop(x, None)
            elif (fix.get(x) or {}).get('b') != v[x] or fix[x].get('lv') not in (lv, 'joined'): ask.append(x)
        if ask: todo[key] = ask
    if not todo: return late
    jr, names = _journal(A, {k: books[k] for k in todo})
    for key, ask in todo.items():
        r, v, sp = books[key], view[key], _splitter(A, key.split('_', 1)[0]); f = r['first']
        if 'asin' in ask:
            if who('asin', f['asin'], v['asin'], jr.get((key, 'asin')) or []) != 'tool': r['rep'] = now; continue  # another edition was put in place
            r['asin'] = v['asin']  # the tool corrected its own match: the book is still the same one
        for x in ask:
            if x == 'asin': continue
            es = jr.get((key, x)) or []; lv = level(x, f.get(x), v[x], sp)
            here = [e for e in names if e.get('lib') in (None, key.split('_', 1)[0])]
            by = who(x, f.get(x), v[x], es, here, sp)
            if x == 'series' and lv == 'content' and by == 'tool' and series_kept(f.get(x), v[x], es, here): lv = 'joined'
            r['fix'][x] = {'a': f.get(x) or '', 'b': v[x], 'lv': lv, 'by': by, 'd': (_ts(es[-1].get('ts')) if by == 'tool' and es else 0) or now}
            if lv == 'content' and by == 'tool' and x in MAIN: late.append((key, x))
    return late


def _review(A, books, view, now):
    """Fields still empty after WAIT_HOURS on the review lists (audiobooks: review_queue.json, e-books: ebook_review.json); filled = the entry goes.
    -> (new entries, closed entries)"""
    important = lambda k, v: [GAP_NAMES[g] for g in gaps(v, k.split('_', 1)[0] in A.EBOOK_LIBRARY_IDS) if g in IMPORTANT]
    due = {k: important(k, view[k]) for k, r in books.items() if k in view and now - r['added'] / 1000 >= WAIT_HOURS * 3600}
    due = {k: REASON + ', '.join(g) for k, g in due.items() if g}
    added = closed = 0
    title = lambda k: view[k]['title'] or books[k]['first'].get('title') or k.split('_', 1)[-1]
    with A.IO_LOCK:
        q, changed = A.rw_json(A.REVIEW_FILE) or [], False
        open_ = [x for x in q if isinstance(x, dict) and x.get('kind') == KIND and x.get('status', 'open') == 'open'] if isinstance(q, list) else []
        for x in open_:
            if x.get('key') not in view: continue
            g = important(x['key'], view[x['key']])
            if not g: A._close698(x, 'resolved', 'the missing fields are filled now'); closed += 1; changed = True
            elif x.get('reason') != REASON + ', '.join(g): x['reason'] = REASON + ', '.join(g); changed = True
        if changed: A.rw_json(A.REVIEW_FILE, q)
        have = {x.get('key') for x in open_}
        for k, why in due.items():
            if k.split('_', 1)[0] in A.EBOOK_LIBRARY_IDS or k in have: continue
            if f'{KIND}|{k}|{CANDIDATE}' in (A.rw_json(os.path.join(A.SCRIPT_DIR, 'review_decisions.json'), track=False) or {}): continue  # you discarded it
            A._add_review(k, title(k), KIND, CANDIDATE, why); added += 1
        p = os.path.join(A.SCRIPT_DIR, 'ebook_review.json'); rv = A.rw_json(p) or {}
        if not isinstance(rv, dict): return added, closed
        new = dict(rv)
        for k_ in rv:
            k = k_.split('|')[0]
            if k_.endswith('|' + KIND) and k in view and not important(k, view[k]): new.pop(k_); closed += 1
        for k, why in due.items():
            k_ = f'{k}|{KIND}'
            if k.split('_', 1)[0] not in A.EBOOK_LIBRARY_IDS or (rv.get(k_) or {}).get('reason') == why: continue
            added += k_ not in rv; new[k_] = {'title': title(k), 'kind': KIND, 'reason': why, 'since': (rv.get(k_) or {}).get('since') or time.strftime('%Y-%m-%d')}
        if new != rv: A.rw_json(p, new)
    return added, closed


def processed(A, history, failed):
    """The audiobooks whose book step has run: the history and the strikes, without a book that only crashed so far."""
    return set(history) | {k for k in failed if (A.RESULTS.get(k) or {}).get('status') != 'error'}


def finish(A, history=(), done=True, now=None):
    """End of a run, after its last step. done=False: a step that may still change books did not finish."""
    try: return _finish(A, history, done, now or time.time())
    except Exception as e: logging.warning(f"New books: self-check failed ({type(e).__name__}: {e}) - again next run")
    finally: RUN.reset()


def _finish(A, history, done, now):
    if not RUN.on or A.DRY_RUN: return
    if not done or A.stats['aborted_ratelimit'] or A.LISTING_FAILED or A.net_guard.GAVE_UP or A.SERIES_ONLY or (A.ONLY_ITEMS and not A.FOLLOW_UP_TASKS) \
            or set(LATER_STEPS) & set(A.TASK_FAILED):
        logging.debug('New books: this run was not complete - nothing noted'); return
    with LOCK: state, view, seen = RUN.state, dict(RUN.view), dict(RUN.seen)
    before, books = json.dumps(state, sort_keys=True), state['books']
    for k in list(books):
        lib, iid = k.split('_', 1)
        if now - books[k]['t'] > KEEP_DAYS * 86400 or lib in seen and iid not in seen[lib]: del books[k]
    faults = A.rw_json(A.EBOOK_FAULTS_FILE, track=False) or {}
    late = _compare(A, books, view, faults, now)
    ebooks = A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_state.json'), track=False) or {}
    pos, new = _size(A), []
    for k, v in view.items():
        lib, iid = k.split('_', 1); eb = lib in A.EBOOK_LIBRARY_IDS
        if k in books or v['added'] < state['since'] or now - v['added'] / 1000 > KEEP_DAYS * 86400: continue
        # an audiobook counts as processed when it is in the history or has a strike (a new release without ratings gets one per run: up to 5 runs would have
        # corrected it unseen), an e-book when its steps have run ('sv'; a skipped file has none)
        if not ((ebooks.get(iid) or {}).get('sv') and k not in faults if eb else k in history and not A.EBOOK_ONLY): continue
        books[k] = {'t': now, 'added': v['added'], 'v': os.getenv('CODE_VERSION') or '', 'eb': eb, 'pos': pos, 'miss': gaps(v, eb), 'fix': {},
                    'first': {f: x for f, x in v.items() if f != 'added'}}
        new.append(k)
    fresh, old = len(new), _earlier(A, state, set(new), view)
    for k, (at, was) in old.items(): books[k]['pos'] = at; books[k]['first'].update(was)
    if old: late += _compare(A, {k: books[k] for k in old}, view, faults, now)
    if not A.EBOOK_ONLY and set(A.LIBRARY_IDS) | set(A.EBOOK_LIBRARY_IDS) <= RUN.libs: state['pos'] = pos  # every book processed up to here is taken in
    for k, r in books.items():
        if k in view: r['open'] = gaps(view[k], r.get('eb'))
    added, closed = _review(A, books, view, now)
    if json.dumps(state, sort_keys=True) != before: A.rw_json(os.path.join(A.SCRIPT_DIR, FILE), state)
    if fresh or late or added or closed:
        w = summary(state, now)['week']
        logging.info(f"🆕 New books: {fresh} with their first result, {len({k for k, _ in late})} corrected later"
                     + (' (' + '; '.join(f"'{books[k]['first'].get('title')}': {f} '{books[k]['fix'][f]['a']}' -> '{books[k]['fix'][f]['b']}'" for k, f in late[:5]) + ')' if late else '')
                     + (f", {added} new on the review list (fields still empty)" if added else '') + (f", {closed} filled and off the review list" if closed else '')
                     + (f" | last 7 days: {w['ok']} of {w['n']} right at once ({w['pct']} %)" if w['n'] else ''))


# ---------------------------------------------------------------- the figures
def _late(r): return [f for f in MAIN if (x := (r.get('fix') or {}).get(f)) and x.get('lv') == 'content' and x.get('by') == 'tool']


def window(rows):
    """Counts of some books. A replaced file whose first result was right until then cannot be judged any more: left out."""
    n = [r for r in rows if not r.get('rep') or _late(r)]; ok = sum(1 for r in n if not _late(r))
    has = lambda r, fields, **kw: any(f in fields and all(x.get(a) == b for a, b in kw.items()) for f, x in (r.get('fix') or {}).items())
    return {'n': len(n), 'ok': ok, 'pct': 0 if not n else 100 if ok == len(n) else min(99, round(100 * ok / len(n))), 'replaced': len(rows) - len(n),
            'joined': sum(1 for r in n if has(r, ('series',), lv='joined')), 'you': sum(1 for r in n if has(r, MAIN, lv='content', by='you')), 'spelling': sum(1 for r in n if has(r, MAIN + SIDE, lv='spelling', by='tool')),
            'side': sum(1 for r in n if has(r, SIDE, lv='content', by='tool')), 'open': sum(1 for r in n if set(r.get('open') or []) & set(IMPORTANT))}


def summary(state, now=None):
    """{'week', 'last': counts of the last 7 days / 100 books, 'days': [(day, counts)], 'list': the corrected books of both, newest first}."""
    now = now or time.time(); rows = sorted(clean(state)['books'].items(), key=lambda x: -x[1]['added'])
    week, last, n = [x for x in rows if now - x[1]['added'] / 1000 <= 7 * 86400], [], 0
    for x in rows:  # the newest 100 that can be judged
        if n == 100: break
        last.append(x); n += not x[1].get('rep') or bool(_late(x[1]))
    days, day = {}, lambda ms: datetime.fromtimestamp(ms / 1000).strftime('%Y-%m-%d')
    for _, r in rows: days.setdefault(day(r['added']), []).append(r)
    out = [{'key': k, 'title': r['first'].get('title') or '', 'eb': bool(r.get('eb')), 'field': f, 'before': r['fix'][f].get('a') or '', 'after': r['fix'][f].get('b') or '',
            'ts': datetime.fromtimestamp(float(r['fix'][f].get('d') or 0), timezone.utc).isoformat(timespec='seconds')} for k, r in {**dict(week), **dict(last)}.items() for f in _late(r)]
    return {'week': window([r for _, r in week]), 'last': window([r for _, r in last]), 'days': [(d, window(v)) for d, v in days.items()][:30],
            'list': sorted(out, key=lambda x: x['ts'], reverse=True)}
