"""F2470 - F2476 (2026-12-26, after the owner saw 'World of Warcraft' #2 twice and the audit of all numbers): the standing watch over the numbers of the series. It never writes to Audiobookshelf. What the rules can settle with proof (F2383, F2384,
F2411) they have settled before; what is left goes to the log and to weekly_check.json ('series'), never to the review list. Asked at two places: the weekly check (whole stock) and the first run of a new book (series_proofs.run, that book only).
F2470 two different works on one number. F2471 a number no source gives where the year steps back. F2472 a number no source gives beyond the known volumes. F2473 the number of a sub-series on its umbrella.
F2474 looked at and right (ACCEPTED). F2475 Very Short Introductions: the number on the spine from a fixed list. F2476 numbers that only the folder carries: asked again when it is their turn. Pure functions; callers: series_proofs, weekly_check."""
import collections, hashlib, json, logging, os, re, time
from franchise_place import inside, number
from series_places import _OMNI, RE_INT, alike, labels, last, span

_KEY = lambda x: ' '.join(re.findall(r'[^\W_]+', re.sub(r"['’`]", '', str(x or '')).lower()))
MIN2470, COUNTED2473 = 3, 5  # so many volumes with a number of a source: the count of the series is known
# F2474: (kind, series, number) -> why it is right. Read one by one on 2026-12-26; another book on the place, or another number, is shown again (the titles stand in the key)
ACCEPTED = {('two works', 'harry potter', '1'): (('Harry Potter and the Philosopher’s Stone', 'Harry Potter and the Sorcerer’s Stone'), 'one book, British and American title')}


def said2470(r):
    """Every number a source gives this edition -> {(series, number)}: Hardcover's record, its whole list of the book, Audible's series and Audible's label in title and subtitle."""
    out = {(str(n), number(q)) for n, q in [*r['hc'], *(r.get('l') or ())] if n}
    if r['a']: out |= {(str(n), number(q)) for n, q in [*r['a']['ser'], *labels(r)] if n}
    return {(n, q) for n, q in out if q}


def _year(y):
    m = re.match(r'[12]\d{3}', str(y or '')); return int(m[0]) if m else 0


def watch2470(rows, same, fixed):
    """rows: series_proofs.rows_of() (both editions of a work have one 'w'), 'ser' as it stands now. same(a, b): one series under two names; fixed(name): a franchise with a list of its own ('Star Wars').
    -> [{'kind', 'series', 'number', 'books': [k], 'titles', 'text'}]"""
    works = collections.defaultdict(list)
    for r in rows: works[r['w']].append(r)
    said = {w: {x for r in v for x in said2470(r)} for w, v in works.items()}; like = lambda a, b: _KEY(a) == _KEY(b) or same(a, b) or alike(a, b); out = []
    for w, v in works.items():  # F2475: the fixed list is a source as well
        for r in v:
            for n, _ in r['ser']:
                if _KEY(n) in _VSI and (q := vsi2475(r['t'], r['au'], _KEY)): said[w].add((n, q))
    omni = {w for w, v in works.items() if any(_OMNI.search(re.sub(r'<[^>]+>', ' ', r.get('d') or '')) or any(span(q) for _, q in (r['a'] or {}).get('ser', ())) for r in v)}  # F2413: the volume number of an omnibus is no place of a novel ('Stormbringer', volume 2 of the new Elric editions, beside 'The Sailor on the Seas of Fate' #2)
    held, name = collections.defaultdict(lambda: collections.defaultdict(set)), {}
    for w, v in works.items():
        for r in v:
            for n, q in r['ser']: name.setdefault(_KEY(n), n); held[_KEY(n)][number(q)].add(w)
    title = lambda w: works[w][0]['t']; keys = lambda ws: sorted(r['k'] for w in ws for r in works[w]); year = lambda w: min((y for r in works[w] if (y := _year(r['y']))), default=0)
    add = lambda kind, n, q, ws, text: out.append({'kind': kind, 'series': n, 'number': q, 'books': keys(ws), 'titles': sorted(map(title, ws)), 'text': text})
    for s, nums in sorted(held.items()):
        n = name[s]
        if fixed(n): continue
        strict = lambda w, q: any(p == q and like(a, n) for a, p in said[w]); loose = lambda w, q: any(p == q for _, p in said[w])
        whole = {q: ws for q, ws in nums.items() if RE_INT.fullmatch(q)}; proven = {q for q, ws in whole.items() if any(strict(w, q) for w in ws)}
        for q, ws in sorted(nums.items()):  # F2470
            ws = ws - omni
            if not q or span(q) or len(ws) < 2: continue
            for la in sorted({w[2] for w in ws}):  # a translation shares the number, an edition with an addition in brackets, too ('The Wandering Inn (Rewrite)')
                one_ = {}
                for w in sorted(x for x in ws if x[2] == la): one_.setdefault(_KEY(re.sub(r'\([^)]*\)', '', title(w))), w)
                if len(one_) > 1: add('two works', n, q, set(one_.values()), f"'{n}' #{q} stands on {len(one_)} different books: " + ', '.join(f"'{title(w)}'" for w in one_.values()))
        if len(proven) >= COUNTED2473:  # F2473: a series that is counted itself; in 'Shannara' or 'The Spellsinger Adventures' the other name counts the same volumes
            for q, ws in sorted(whole.items(), key=lambda x: int(x[0])):
                for w in ws:
                    if strict(w, q) or not (sub := next((a for a, p in sorted(said[w]) if p == q and not like(a, n) and (inside(a, n) or last(a)[0] and like(last(a)[0], n))), None)): continue
                    if sum(any(p == x and like(a, sub) for a, p in said[y]) for x, v in whole.items() for y in v) < MIN2470: add('sub-series', n, q, {w}, f"'{title(w)}' is '{n}' #{q}, but the sources count #{q} in '{sub}'")
        if len(proven) < MIN2470: continue
        one = {int(q): next(iter(ws)) for q, ws in whole.items() if len(ws) == 1 and not ws & omni and year(next(iter(ws)))}; sure = [k for k in sorted(one) if loose(one[k], str(k))]
        steps = lambda ks: [(a, b) for a, b in zip(ks, ks[1:]) if year(one[b]) < year(one[a]) - 1]
        if len(steps(sure)) < 2:  # F2471; two steps between proven numbers: the series counts in the order of the story
            for k in sorted(set(one) - set(sure)):
                near = sorted({*sure, k}); i = near.index(k); mine = [x for x in steps(near) if k in x]
                if mine and i and not (i + 1 < len(near) and steps([near[i - 1], near[i + 1]])): add('year', n, str(k), {one[k]}, f"'{title(one[k])}' ({year(one[k])}) is '{n}' #{k}, no source gives the number and the volumes beside it are from " + ' and '.join(str(year(one[x])) for x in near[max(0, i - 1):i + 2] if x != k))
        known = max([int(q) for q in proven] + [int(p) for q, ws in nums.items() for w in ws for a, p in said[w] if like(a, n) and RE_INT.fullmatch(p)] + [int(p) for ws in nums.values() for w in ws for r in works[w] for m, d in (r.get('mem') or {}).items() if like(m, n) for p in d.values() if RE_INT.fullmatch(p)])
        for q, ws in whole.items():  # F2472; 'Lost Fleet' 8 - 14 behind the known 7: a row without a hole goes on, that is no fault
            ws = {w for w in ws if not re.search(rf'(?i)\b(?:volume|vol\.?|book|part|band|teil)\s*0*{q}\b', title(w))}  # review: 'Hell Mode: Volume 9' says it itself
            if ws and int(q) > known + 1 and str(int(q) - 1) not in whole: add('beyond', n, q, ws, f"{', '.join(map(repr, sorted(map(title, ws))))} is '{n}' #{q}, the sources know the volumes up to #{known}")
    return out


def point_id(p): return '|'.join([p['kind'], _KEY(p['series']), p['number'], *sorted(map(_KEY, p['titles']))])


def accepted(p):
    """F2474: the very same books on the very same number."""
    a = ACCEPTED.get((p['kind'], _KEY(p['series']), p['number'])); return a[1] if a and sorted(map(_KEY, a[0])) == sorted(map(_KEY, p['titles'])) else ''


# ---- F2475
_VSI = {'very short introductions', 'a very short introduction', 'very short introduction'}


def vsi2475(title, authors, key):
    """The number on the spine: the title (without 'A Very Short Introduction') and an author (first letter and surname: 'David W. Macdonald') have to fit. authors: the program's name keys ('sidneyperkowitz'). -> '606' or ''"""
    from vsi_numbers import BOOKS
    t = re.sub(r'(?i)\s*[:,(–-]*\s*\ba very short introduction\b.*$', '', str(title or '')); forms = {key(t), key(re.sub(r'\([^)]*\)', '', t))} - {''}; mine = [str(a) for a in authors if a]
    # review: the program's key drops an initial 'A' ('A. J. Ayer' -> 'j ayer'), hence both first letters; what follows the subtitle is no part of the title ('... (Very Short Introductions)', ', 2nd Edition')
    got = {n for n, b, au in BOOKS if {key(b), key(re.sub(r'\([^)]*\)', '', b))} & forms and any(a[:1] in (key(x)[:1], _KEY(x)[:1]) and a.endswith(key(x).split()[-1]) for x in re.split(r',\s*|\s+and\s+|\s*&\s*', au) if key(x) for a in mine)}
    return next(iter(got)) if len(got) == 1 else ''


def fill2475(r, ser, key):
    """The series rows of a book with its number, None when nothing changes: only an empty field is filled."""
    if not any(_KEY(n) in _VSI and not q for n, q in ser) or not (q_ := vsi2475(r['t'], r['au'], key)): return None
    return [(n, q_ if _KEY(n) in _VSI and not q else q) for n, q in ser]


def list2475(rows, key):
    """A number that says otherwise than the list is only reported."""
    out = {}
    for r in rows:
        for n, q in r['ser']:
            if _KEY(n) in _VSI and q and (p := vsi2475(r['t'], r['au'], key)) and p != q: out.setdefault((r['w'], q), {'kind': 'list', 'series': n, 'number': q, 'books': [], 'titles': [r['t']], 'text': f"'{r['t']}' is '{n}' #{q}, the list of the publisher's spine numbers says #{p}"})['books'].append(r['k'])
    return [out[k] for k in sorted(out)]


# ---- F2476
FILE, EVERY2476, MAX2476 = 'series_watch2476.json', 35, 30  # days until a book is asked again (the kept answers live 20 - 34 days, so Hardcover is really asked), books in one run


def folder_only2476(rows, same, fixed):
    """Whole or broken numbers that no source gives under any name and that only the folder carries -> {k: (series, number, [what the sources say about this series])}"""
    said = collections.defaultdict(set); out = {}; move = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in rows: said[r['w']] |= said2470(r)
    whole = lambda q: re.fullmatch(r'\d+(?:\.\d+)?', q or '')
    for r in rows:
        for n, q in r['ser']:
            for a, p in said[r['w']]:
                if whole(q) and whole(p): move[(_KEY(n), _KEY(a))][round(float(q) - float(p), 3)].add(r['w'])
    for r in rows:
        for n, q in r['ser']:
            q = number(q)
            if not whole(q) or fixed(n) or not r.get('fo') or number(r['fo'][1]) != q or any(p == q for _, p in said[r['w']]): continue
            if any(whole(p) and len(move[(_KEY(n), _KEY(a))][round(float(q) - float(p), 3)]) >= MIN2470 for a, p in said[r['w']]): continue  # 'Guardian' = Lost Fleet #9 = 'Beyond the Frontier' #3: the sub-series counts on
            out[r['k']] = (n, q, sorted({p for a, p in said[r['w']] if _KEY(a) == _KEY(n) or same(a, n)}))
    return out


def recheck2476(A, E, rows, same, fixed, dry):
    """With the weekly check, from the kept answers; the books whose turn it is are asked at Hardcover once more (one question for all of them). A source that says something NEW gives a line in the log and a point of the watch, no change: the rules with proof
    (F859, F2411) read the same answers. -> [points]"""
    p_ = os.path.join(A.SCRIPT_DIR, FILE); old = A.rw_json(p_, track=False) or {}; old = old if isinstance(old, dict) else {}; now = time.time(); new, out, ask = {}, [], {}; have = folder_only2476(rows, same, fixed); by = {r['k']: r for r in rows}
    for k, (n, q, says) in have.items():
        e = old.get(k) if isinstance(old.get(k), dict) and isinstance(old[k].get('due'), (int, float)) and isinstance(old[k].get('says'), list) else None  # review: a damaged entry is a new one
        if not e or [e.get('n'), e.get('q')] != [n, q]: e = {'n': n, 'q': q, 'says': says, 'due': int(now + 86400 * (int(hashlib.sha1(k.encode()).hexdigest(), 16) % EVERY2476))}  # spread over the weeks; what a source says today is known
        e = new[k] = dict(e)
        if e['says'] != says and says: out.append({'kind': 'folder', 'series': n, 'number': q, 'books': [k], 'titles': [by[k]['t']], 'text': f"'{by[k]['t']}' is '{n}' #{q} after its folder alone, a source says now: #{', #'.join(says)}"})
        if float(e.get('due') or 0) <= now: ask[k] = e
    for k in [k for k, e in old.items() if k in by and k not in have]: logging.info(f"   🔢 '{by[k]['t']}': the number is no longer the folder's alone, off the list")
    ask = dict(sorted(ask.items(), key=lambda x: x[1]['due'])[:MAX2476]); ids = {k: int(h) for k in ask if str(h := A.hc_facts(k).get('id') or '').isdigit()}
    if not dry and not A.DRY_RUN:
        try: got = E.hc_lists1161(sorted(set(ids.values()))) if ids and A.HARDCOVER_ENABLED and not A.HC_STATE.get('disabled') else {}
        except Exception as x: got = {}; logging.warning(f"🔢 Series watch: Hardcover was not asked ({type(x).__name__}: {x})")  # review: the points found without it are kept
        for k, e in ask.items():
            if k not in ids or ids[k] in got or not A.HARDCOVER_ENABLED: e['due'] = int(now + 86400 * EVERY2476)  # no answer: the next run asks again. Without a Hardcover book only its own kept answers count
            elif E.answer_get855(E.key1161(ids[k])) is not None: e['due'] = int(now + 86400 * EVERY2476)  # Hardcover does not know the book any more
        if new != old: A.rw_json(p_, new)
    return out


# ---- the two callers
def rows2470(A, E, books, near=None):
    """books: [(library id, item)] of audiobooks and e-books, as they are listed now. near: item ids - only what stands in one series or one folder with them (a new book does not read the whole library)."""
    SP = __import__('series_proofs'); md = lambda it: (it.get('media') or {}).get('metadata') or {}; A.journal_last('', 'series'); all_ = []
    for l_, it in books:
        if not it.get('isMissing') and md(it).get('seriesName'): all_.append((f"{l_}_{it['id']}", l_, it, md(it), [(n, SP.plain(E.num, q)) for n, q in A.split_series_name(md(it)['seriesName'], E.lib_series_names732(l_)) if n]))
    if near is not None:
        mine = [b for b in all_ if b[2]['id'] in near]; names = {_KEY(n) for b in mine for n, _ in b[4]}; dirs = {E.folder_key739(b[2].get('path')) for b in mine} - {None, ''}
        all_ = [b for b in all_ if any(_KEY(n) in names for n, _ in b[4]) or E.folder_key739(b[2].get('path')) in dirs]
    rows = SP.rows_of(A, E, all_, {b[0] for b in all_ if b[1] in A.LIBRARY_IDS}); now = {b[0]: b[4] for b in all_}
    for r in rows: r['ser'] = now[r['k']]  # as it stands there, not as it came
    return rows


def look2470(A, E, books, only=None, dry=False):
    """The watch itself. only: the item ids of the new books (first run), else the whole stock (weekly check). Every new point gives a line in the log, the open ones stand in weekly_check.json -> 'series' until they are gone. Never a write to Audiobookshelf,
    never the review list. -> [points]"""
    Q = __import__('abs_series'); fixed = lambda n: bool(Q.franchise_series692(n)); W = __import__('weekly_check')
    if not W.ON or only is not None and not only: return []
    rows = rows2470(A, E, books, only); pts = [p for p in [*watch2470(rows, E.same_series859, fixed), *list2475(rows, E.fold)] if not accepted(p)]
    path = os.path.join(A.SCRIPT_DIR, W.FILE); d = A.rw_json(path, track=False) or {}; d = d if isinstance(d, dict) else {}; was = [x for x in d.get('series') or [] if isinstance(x, dict) and x.get('id')]; seen = {x['id']: x for x in was}
    if only is None: pts += recheck2476(A, E, rows, E.same_series859, fixed, dry)
    else: ids = {r['k'] for r in rows if r['k'].partition('_')[2] in only}; pts = [p for p in pts if ids & set(p['books'])]
    one = {}
    for p in pts: q = one.setdefault(point_id(p), {**p, 'books': []}); q['books'] = sorted({*q['books'], *p['books']})  # both editions are one point
    pts = list(one.values())
    now = [{'id': point_id(p), **p, 'since': (seen.get(point_id(p)) or {}).get('since') or int(time.time())} for p in pts]; new = [x for x in now if x['id'] not in seen]
    for x in new[:40]: logging.info(f"🔢 Series watch: {x['text']}")
    if only is None and now: logging.info(f"🔢 Series watch: {len(now)} open points, {len(new)} of them new ({W.FILE})")
    keep = [] if only is None else [x for x in was if x['id'] not in {y['id'] for y in now} and not ids & set(x.get('books') or ())]
    if (now or was) and [*keep, *now] != was and not dry and not A.DRY_RUN: A.rw_json(path, {**d, 'series': [*keep, *now]})
    return now
