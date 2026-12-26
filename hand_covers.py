"""F2620 (owner 2026-12-26): a cover YOU put into Audiobookshelf itself (upload, or picked in its cover search) stays, like one chosen in the web UI.

Our journal does not know it. The proof is the time of the cover's file, which ABS tells ('Last-Modified'): ABS writes it when somebody sets a cover, never when it reads the library again. Yours is a file that
 - no write of ours fits (WITHIN seconds, moved copies and failed uploads count as ours), and
 - is younger than our last write, or, when we never wrote one, than the import by more than an hour (the import takes the picture out of the file itself), and
 - is not younger than ABS's own entry of the book (`updatedAt`): ABS writes the file first and the entry after it, always (10,904 of 10,904 covers); a younger file came past ABS - a metadata folder restored from a backup, and
 - ABS did not write in a scan of that book (`lastScan`), and is not the picture inside the e-book file (ABS takes that one when a cover got lost), and
 - is younger than the first cover write in our journal (what was before it cannot be told), and
 - did not come with more than MASS others within MASS_S seconds (moving house, a restored folder: 275 on 2026-11-19, 30 on 2026-12-20), nor with files of that time at books ABS has not touched since (PROBE of them are asked: after a restore every value write makes one more file look like a single choice).
A replaced file (the chain) leaves the cover and its time alone; a new entry has a new id. Measured against ABS's own log of eight days, 3,613 covers set: every one is told apart by its time, ours lie within 2 seconds.

State `hand_covers.json`: {'seen': newest updatedAt looked at, 'yours': {item: {'t', 'title', 'lib'}}, 'not': {item: [time, why]}, 'tries': {item: [times of our uploads that are not in the journal: no answer, or the run ended between the upload and its line]}}.
`look()` at the start of a run asks only for books ABS changed since; `refuses()` stands in front of every replacement."""
import json, logging, os, time
from email.utils import parsedate_to_datetime

FILE = 'hand_covers.json'
WITHIN, HOUR = 300, 3600
MASS, MASS_S = 25, 1200
PROBE, LATE = 40, 5   # books asked beside the new ones; seconds a file may be younger than ABS's entry
SECONDS = 600      # for one look (about 90 seconds the first time, 10,900 books); a look that did not come to its end judges nothing: half of a move would look like single choices
_C = {'run': None, 'st': None, 'w': None, 'first': float('inf')}
_NOW = {}          # item -> times this run wrote its cover


def state(A):
    if _C['run'] != (A.RUN_ID, A.SCRIPT_DIR):
        d = A.rw_json(os.path.join(A.SCRIPT_DIR, FILE), track=False); d = d if isinstance(d, dict) else {}
        _C.update(run=(A.RUN_ID, A.SCRIPT_DIR), st={'seen': d.get('seen') or 0, **{k: d[k] if isinstance(d.get(k), dict) else {} for k in ('yours', 'not', 'tries')}}, w=None); _NOW.clear()
    return _C['st']


def save(A):
    if not A.DRY_RUN: A.rw_json(os.path.join(A.SCRIPT_DIR, FILE), state(A))


def note(iid):
    """journal_change: we have just written this cover, and the line stands."""
    _NOW.setdefault(iid, []).append(time.time()); t = (_C['st'] or {}).get('tries') or {}
    if t.get(iid): t[iid].pop()   # begin() of this very upload
    if iid in t and not t[iid]: del t[iid]


def begin(A, iid):
    """In front of every upload of ours: a run that is stopped (or crashes) before the journal line would leave a picture of ours that looks like yours - for ever."""
    if A.DRY_RUN: return
    with A.IO_LOCK: state(A)['tries'].setdefault(iid, []).append(int(time.time())); save(A)


def failed(A, iid):
    """An upload of ours without a good answer: ABS may have finished it all the same."""
    if A.DRY_RUN: return
    _NOW.setdefault(iid, []).append(time.time())
    with A.IO_LOCK: state(A)['tries'].setdefault(iid, []).append(int(time.time())); save(A)


def wrote(A, iid):
    """The times of our writes of this cover."""
    st = state(A)
    if _C['w'] is None:
        from datetime import datetime
        w = {}
        try:
            for l in A.journal_lines(A.CHANGES_FILE, '"cover"'):
                try: e = json.loads(l); t = datetime.fromisoformat(str(e.get('ts'))).timestamp()
                except (ValueError, AttributeError, TypeError): continue
                if e.get('field') == 'cover' and not e.get('dry_run'): w.setdefault(e.get('item'), []).append(t)
        except OSError: pass
        _C.update(w=w, first=min((min(v) for v in w.values()), default=float('inf')))
    return [*_C['w'].get(iid, ()), *_NOW.get(iid, ()), *st['tries'].get(iid, ())]


def when(headers):
    try: return parsedate_to_datetime((headers or {}).get('Last-Modified')).timestamp()
    except (TypeError, ValueError, AttributeError): return None


def foreign(A, iid, added, t):
    """The file is of a time at which neither we nor the import wrote it."""
    w = wrote(A, iid)
    if not t or t < _C['first'] or not added and not w or any(abs(t - x) <= WITHIN for x in w): return False
    return t > max(w) if w else t > added + HOUR


def judge(A, it, t):
    """'' = yours, else why it is not (for a file that is `foreign`). it: the full item"""
    if it.get('updatedAt') and t > float(it['updatedAt']) / 1000 + LATE: return 'past ABS'
    if abs(float(it.get('lastScan') or 0) / 1000 - t) <= WITHIN: return 'scan'
    if it.get('mediaType') == 'book' and (it.get('media') or {}).get('ebookFile') and not (it['media'].get('audioFiles') or it['media'].get('numAudioFiles')):
        import ebook_meta as E
        E.A = E.A or A
        d, cur = E._file_cover763(it['id']), E._abs_cover763(it['id'])   # no answer: an exception, looked at again in the next run
        if d and cur and (d == cur or E.same_picture763(d, cur)): return 'file'
    return ''


def _full(A, iid):
    r = A.abs_session.get(f'{A.ABS_URL}/api/items/{iid}', params={'expanded': 1}, timeout=60)
    if r.status_code != 200: raise OSError(f'HTTP {r.status_code}')
    return r.json()


def _time(A, iid):
    """The time of the cover's file; None = ABS has none. No answer (also an error page) = OSError."""
    r = A.abs_session.head(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=30)
    if r.status_code not in (200, 404): raise OSError(f'HTTP {r.status_code}')
    return when(r.headers) if r.status_code == 200 else None


def _restored(A, new, rows):
    """Times at which files came past ABS: of a few books whose entry is older than a new file, the times of their files that lie near it."""
    ts = [t for t, _, _ in new.values()]
    old = [i['id'] for up, _, i in rows if i['id'] not in new and any(up / 1000 + LATE < t for t in ts)]
    got = [(_time(A, x), up) for x in old[::max(1, len(old) // PROBE)][:PROBE] for up in [next(u for u, _, i in rows if i['id'] == x) / 1000]]
    return [t for t, up in got if t and t > up + LATE]


def look(A, libs):
    """The covers ABS changed since the last look. -> number of new ones of yours"""
    import pulse as PU
    st = state(A); t0, new, rows, empty = time.monotonic(), {}, [], False; seen = st['seen']
    for l in dict.fromkeys(libs):
        r = A.abs_session.get(f'{A.ABS_URL}/api/libraries/{l}/items', params={'limit': 0}, timeout=600)   # the same request as ebook_meta.items: the session keeps the answer (F951)
        if r.status_code != 200: logging.debug(f'covers set by hand: library {l} not listed (HTTP {r.status_code})'); return 0   # not half a look: 'seen' would run past its books
        rows += [(float(i.get('updatedAt') or 0), l, i) for i in r.json().get('results') or []]
        if not r.json().get('results'): empty = True   # ABS just starting, or a new library: nobody is forgotten for it
    here = {i['id'] for _, _, i in rows}
    if not empty:
        for k in ('yours', 'not', 'tries'): st[k] = {i: v for i, v in st[k].items() if i in here}
    all_ = rows = [x for x in rows if str((x[2].get('media') or {}).get('coverPath') or '').startswith('/metadata/')]; rows = [x for x in rows if x[0] > seen]; top = max((x[0] for x in rows), default=seen)
    for up, l, i in PU.each(rows, 'Covers set by hand', 'books'):
        if time.monotonic() - t0 > SECONDS: logging.info('   🖼️ Covers set by hand: the look took too long - once more in the next run'); return 0
        try: t = _time(A, i['id'])
        except Exception as e: logging.info(f'   🖼️ Covers set by hand: ABS did not answer ({type(e).__name__}) - once more in the next run'); return 0
        if t and foreign(A, i['id'], float(i.get('addedAt') or 0) / 1000, t) and int(t) != (st['yours'].get(i['id']) or {}).get('t') and int(t) != (st['not'].get(i['id']) or [0])[0]: new[i['id']] = (t, l, i)
    try: past = _restored(A, new, all_) if new else []
    except Exception as e: logging.info(f'   🖼️ Covers set by hand: ABS did not answer ({type(e).__name__}) - once more in the next run'); return 0
    ts = sorted(t for t, _, _ in new.values()); got = []; st['seen'] = top
    for iid, (t, l, i) in new.items():
        why = 'many at once' if sum(abs(t - x) <= MASS_S for x in ts) > MASS or any(abs(t - x) <= MASS_S for x in past) else None
        try: why = judge(A, _full(A, iid), t) if why is None else why
        except Exception as e: logging.debug(f'covers set by hand: {iid}: {type(e).__name__}'); st['seen'] = min(st['seen'], i['updatedAt'] - 1); continue   # no answer: once more in the next run
        title = ((i.get('media') or {}).get('metadata') or {}).get('title') or iid
        if why: st['not'][iid] = [int(t), why]; st['yours'].pop(iid, None)
        else: st['yours'][iid] = {'t': int(t), 'title': title, 'lib': l}; st['not'].pop(iid, None); got.append(title)
    if got: logging.info(f"   🖼️ {len(got)} cover(s) you set in Audiobookshelf stay: " + '; '.join(sorted(got)[:15]) + (' ...' if len(got) > 15 else ''))
    if rows: save(A)
    return len(got)


def complaint(ent, t):
    """An entry of the cover list written by hand after you set the picture is about this very picture."""
    if not isinstance(ent, dict) or ent.get('by') or not ent.get('ts'): return False
    from datetime import datetime, timezone
    try: d = datetime.fromisoformat(str(ent['ts']).replace('Z', '+00:00'))
    except ValueError: return False
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp() > t


def yours(A, iid, ent=None):
    """The cover of this book is one you set in ABS, as the last look saw it (no request)."""
    e = state(A)['yours'].get(iid)
    return bool(e) and not any(x > e['t'] + WITHIN for x in wrote(A, iid)) and not complaint(ent, e['t'])


def chosen(A, key, ent=None):
    """The ONE question of every step before it replaces a cover (audiobooks, e-books, Graphic Audio, manga): is the present one yours? Set in ABS itself (`yours`), or our last write of it was your choice in the web UI or the review list (F2568).
    ent: the entry of the cover list; only a complaint by hand that is younger than your choice is about it."""
    if yours(A, key.split('_', 1)[-1], ent): return True
    j = A.journal_last(key, 'cover') or {}
    return str(j.get('source') or '').startswith(('applied:', 'manual', 'review', 'book_page')) and not (ent and not ent.get('by') and str(ent.get('ts') or '') > str(j.get('ts') or ''))


def refuses(A, iid, title, headers, source):
    """Before a replacement, with the answer that brought the present picture: True = it is yours and stays. You yourself (web UI, review list, your values on a new entry) may always."""
    if str(source).startswith(('applied:', 'manual', 'review', 'book_page')): return False
    st, t = state(A), when(headers); e = st['yours'].get(iid)
    import ebook_meta as E
    ent = next((v for k, v in ((E._COVERLIST763 or {}).get('d') or {}).items() if k.endswith('_' + iid)), None)
    if not t or complaint(ent, t) or int(t) == (st['not'].get(iid) or [0])[0]: return False
    if not (e and int(t) == e['t']):
        w = wrote(A, iid)
        if w and (any(abs(t - x) <= WITHIN for x in w) or t <= max(w)): return False   # the usual case: ours, no further request
        try:
            it = _full(A, iid)
            if not foreign(A, iid, float(it.get('addedAt') or 0) / 1000, t): return False
            why = judge(A, it, t)
        except Exception as x: logging.info(f"        🖼️ '{title}': who set the present cover could not be told ({type(x).__name__}) - not replaced in this run"); return True
        if why: st['not'][iid] = [int(t), why]; save(A); return False
        # not noted: only the look at the start of the next run sees whether it came with many others
    logging.info(f"        🖼️ '{title}': the cover was set by you in Audiobookshelf - it stays"); return True
