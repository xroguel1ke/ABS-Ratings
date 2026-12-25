"""F1250 (2026-12-24, 'Daja's Book': no ASIN, the narrator 'Trini Alvarado' came from a wrong file tag, so the search refused the right product every time): the import chain
can prove that an audio file IS a certain Audible edition (Audible's public sample found inside the file). It writes proven_editions.json into the config folder:
  {ABS item id: {abs_id, path, asin, similarity, position, runtime_diff, complete, duration, audio_bytes, date}}   (all needed; more fields do no harm)
take() is the first thing the book step does with such a book: is the entry sound, still about this folder and this very file, and does Audible's record (the tool's normal
lookup) carry the book's title and author? Then the ASIN is written, and the narrators when the present ones share nobody with the record; the normal path does the rest
(publisher, year, cover ...). From then on the ASIN counts as locked and the folder's '{Narrator}' says nothing while the file is the same. Anything doubtful: nothing.
State proven1250.json {library_item: {'e': the entry, 'v': 'taken' / 'refused' / 'open', 'asin', 'm': seconds, 'n': narrators, 'why', 'ts'}}: an entry is decided once, a new one
of the chain (other ASIN, date or file) again; 'open' = Audible gave no answer, asked again after a day. What you undo or lock stays. Journal source: SOURCE."""
import json, logging, os, re, time, unicodedata

FILE, STATE_FILE, SOURCE = 'proven_editions.json', 'proven1250.json', 'proven_edition1250'
MIN_SIMILARITY, MIN_TITLE, MAX_DIFF, SAME_S, AGAIN = 0.90, 0.7, 0.08, 1.0, 86400  # F1281: 44 pairs of different recordings 0.16 - 0.28, the same recording 0.948 / 0.96, nothing between
WAIT = 14 * 86400  # an entry about another file / an ASIN another book has: ABS may not have scanned the new file yet, the chain may not have cleared the double yet
MAX_TAGS = 16_000_000  # bytes our own embed may add or take away (cover, tags, chapter marks)
STATE = {}


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e12


def _norm(p): return unicodedata.normalize('NFC', re.sub(r'/+', '/', p.replace('\\', '/')).strip('/'))


def flaw(i, e):
    """What an entry lacks to be a proof; '' = nothing."""
    if not isinstance(e, dict) or e.get('abs_id') != i or not isinstance(e.get('path'), str) or not _norm(e['path']) or not re.fullmatch(r'[A-Z0-9]{10}', str(e.get('asin') or '')) or not isinstance(e.get('date'), str): return 'not the agreed form'
    if not all(_num(e.get(f)) for f in ('similarity', 'position', 'runtime_diff', 'duration', 'audio_bytes')) or e['duration'] <= 0 or e['audio_bytes'] <= 0: return 'a number is missing'
    if e.get('complete') is not True: return 'the text of the file is not known to be complete'
    if not MIN_SIMILARITY <= e['similarity'] <= 1 or not 0 <= e['position'] < e['duration'] or abs(e['runtime_diff']) > MAX_DIFF: return 'the proof is too weak'
    return ''


def read(A):
    """The chain's file; missing, half written or odd = simply not there."""
    try:
        with open(os.path.join(A.SCRIPT_DIR, FILE), encoding='utf-8') as f: d = json.load(f)
    except (OSError, ValueError, RecursionError): return {}
    return {i: e for i, e in d.items() if not flaw(i, e)} if isinstance(d, dict) else {}


def load(A):
    STATE.clear(); d = A.rw_json(os.path.join(A.SCRIPT_DIR, STATE_FILE), track=False)
    STATE.update({k: e for k, e in d.items() if isinstance(e, dict)} if isinstance(d, dict) else {})


def mark(e): return f"{e['asin']}|{e['date']}|{e['audio_bytes']}|{round(e['duration'])}"


def decided(key, e):
    s = STATE.get(key) or {}
    return s.get('e') == mark(e) and (s.get('v') in ('taken', 'refused') or s.get('v') == 'open' and _num(s.get('ts')) and 0 <= time.time() - s['ts'] < AGAIN)


def due(A, keys):
    """The books of a full run with a proof that is not decided yet: the book step looks at them now, not at their next refresh."""
    todo = read(A)
    return [k for k in keys if (e := todo.get(k.partition('_')[2])) and k.partition('_')[0] in A.LIBRARY_IDS and not decided(k, e)] if todo else []


def _decide(A, key, e, v, why, **more):
    if A.DRY_RUN: return
    with A.IO_LOCK:
        if v == 'wait':  # 'open' for WAIT seconds, then refused for good
            s = STATE.get(key) or {}; since = s['since'] if s.get('e') == mark(e) and _num(s.get('since')) else int(time.time())
            v, more['since'] = 'open' if 0 <= time.time() - since < WAIT else 'refused', since
        d = A.rw_json(os.path.join(A.SCRIPT_DIR, STATE_FILE), track=False)
        if isinstance(d, dict): STATE.update({k: x for k, x in d.items() if isinstance(x, dict) and k != key})  # another run's decisions stay
        STATE[key] = {'e': mark(e), 'v': v, 'why': why, 'ts': int(time.time()), **more}
        A.rw_json(os.path.join(A.SCRIPT_DIR, STATE_FILE), dict(STATE))


def proven(item):
    """The state of a taken proof while the book still has this file (its length; an embed changes only the size). By the item id: a listing item will do."""
    s = next((x for k, x in list(STATE.items()) if k.partition('_')[2] == (item or {}).get('id')), None) if STATE else None
    m = (item or {}).get('media') or {}; d = m.get('duration'); md = m.get('metadata') or {}
    if 'asin' in md and str(md['asin'] or '').strip().upper() != (s or {}).get('asin'): return None  # you undid / replaced the ASIN: the proof speaks no more
    return s if s and s.get('v') == 'taken' and _num(s.get('m')) and _num(d) and abs(d - s['m']) <= SAME_S else None


def same_file(A, key, item, e):
    """'' or what is different: the folder, the length (1 s) or the size - the size may be another one only when abs_ratings embedded the metadata since."""
    import embed_new as EN
    p, q = _norm(item.get('path') or ''), _norm(e['path']); m = item.get('media') or {}
    if not p or p != q and not (q.count('/') >= 1 and p.endswith('/' + q)): return 'another folder'
    if not _num(m.get('duration')) or abs(m['duration'] - e['duration']) > SAME_S: return 'another audio file (length)'
    afs = [a for a in m.get('audioFiles') or [] if isinstance(a, dict) and not a.get('exclude')]
    try: size = sum(int(a['metadata']['size']) for a in afs)
    except (KeyError, TypeError, ValueError): return 'the size of the audio file is unknown'
    if size == int(e['audio_bytes']): return ''
    if abs(size - e['audio_bytes']) > max(MAX_TAGS, 0.02 * e['audio_bytes']): return 'another audio file (size)'  # tags, cover and marks are no more than that: another encoding
    ts = str(EN.load(EN.embedded_file(A.SCRIPT_DIR)).get(key) or '')
    try: own = len(afs) == 1 and ts[:10] >= e['date'][:10] and EN.embed_time1140(f"0|0|{int(float(afs[0]['metadata']['mtimeMs']) // 1000)}", ts)
    except (KeyError, TypeError, ValueError): own = False
    return '' if own else 'another audio file (size)'


def names(A, aud):
    """The narrators of Audible's record as the book step would write them."""
    from abs_series import is_role_credit, narr_label651, narr_role650, role_base
    p = (aud.get('meta_raw') or {}).get('publisher'); p = p.get('name') if isinstance(p, dict) else p
    ns = [A.narr_degree665(narr_role650(role_base(n) if is_role_credit(n) else n)) for n in __import__('abs_series').heard1825(aud.get('narrators_raw'))]
    return list(dict.fromkeys(n for n in ns if n.strip() and A.name_key(n) not in A.NARR_NONPERSON647 and not (p and narr_label651(n, p))))


def doubt(A, key, md, tags, e, aud, dur):
    """'' or why Audible's record may be another book than this one."""
    title, sub, authors = aud.get('title_raw') or '', aud.get('subtitle_raw') or '', [a.get('name') if isinstance(a, dict) else a for a in md.get('authors') or []]; lang = (aud.get('meta_raw') or {}).get('language')
    v, why = A.asin_plausibility(md.get('title') or '', authors, title, sub, aud.get('authors_raw'), md.get('narrators') or [], aud.get('narrators_raw'), dur, aud.get('runtime_sec'))
    if v != 'ok' or float(why[0].split()[1]) < MIN_TITLE or not authors or not A.match_author(authors, ', '.join(aud.get('authors_raw') or [])): return f"Audible's '{title}' by {', '.join(aud.get('authors_raw') or []) or '?'} does not fit title and author ({', '.join(why)})"
    if A.volume_conflict(md.get('title'), title, sub) or A.title_number_conflict(md.get('title'), md.get('series'), title) or A.own_volume_conflict(md.get('title'), title, md.get('series'), (aud.get('meta_raw') or {}).get('series')): return f"Audible's '{title}' is another volume"
    if not lang or not A.book_lang_allowed(A.map_language(lang)) or md.get('language') and A.map_language(md['language']) != A.map_language(lang): return f"Audible's record is {lang or 'without a language'}, the book {md.get('language')}"
    rt = aud.get('runtime_sec')
    if not rt or abs(dur - rt) > MAX_DIFF * rt: return f"Audible's edition is {round((rt or 0) / 60)} min long, the file {round(dur / 60)}"
    if isinstance(md.get('narrators'), A.SN.Heard) and not A.narr_keys(md['narrators']) & A.narr_keys(aud.get('narrators_raw')): return f"the recording itself names {', '.join(md['narrators'])}"
    return ''


def take(A, key, item, tags, own_asin=None):
    """The book step, before anything else. Writes and updates the item's metadata in place. own_asin: the ASIN you gave in the web UI. -> True: the book's ASIN is proven for this file."""
    md = (item.get('media') or {}).get('metadata') or {}; asin = str(md.get('asin') or '').strip().upper(); dur = (item.get('media') or {}).get('duration') or 0
    e = read(A).get(item.get('id')); held = {f[5:] for f in tags if f.startswith('lock_')} | set(A.MANUAL_FIELDS.get(key) or {})
    if e and not decided(key, e) and not own_asin:
        def no(why, v='refused'): logging.info(f"      -> 🔬 The chain's proof for {e['asin']} is not used: {why}"); _decide(A, key, e, v, why); return False
        if (why := same_file(A, key, item, e)): return no(why, 'wait')
        if asin and asin != e['asin']: return no(f'the book has the ASIN {asin}')
        if not asin and 'asin' in held: return no('its ASIN is locked')
        if A.ASIN_OWNERS.get(e['asin'], set()) - {key}: return no('another book of the library has this ASIN', 'wait')
        A.journal_last(key, 'asin')
        if A.listing_value('asin', e['asin']) in A._UNDONE_VAL.get((key, 'asin'), ()): return no('you undid this ASIN before')
        if not A.USE_AUDIBLE_API or 'audible' in A.SOURCE_DOWN: return False
        aud = A.get_audible_data(e['asin'], md.get('language'))
        if not isinstance(aud, dict) or not aud.get('title_raw') or str(aud.get('asin') or e['asin']).upper() != e['asin']: return no('Audible gave no record of it, asked again later', 'open')
        back = e['asin'] in A.SN.refuted(key)  # F1280 had taken this ASIN off, somebody else is heard: Audible's own sample in the file says it is this recording all the same (one reader under two names) - the ASIN comes back, the heard name stays
        if (why := doubt(A, key, {**md, 'narrators': []} if back else md, tags, e, aud, dur)): return no(why)
        ns = [] if back else names(A, aud); up = {} if asin else {'asin': e['asin']}; wr = {}
        if ns and 'narrators' not in held and not A.narr_keys(md.get('narrators')) & A.narr_keys(ns): up['narrators'] = ns
        if back and not A.DRY_RUN: A.SN.SET[key] = {f: v for f, v in A.SN.SET[key].items() if f != 'x'}; A.SN.save(A)
        if up and not A.abs_update(item['id'], key, md.get('title'), up, dict(md), SOURCE, written=wr): return no('nothing was written', 'open')
        if 'asin' in up and not wr.get('asin'): return no('the ASIN was not written', 'open')
        wr = {f: v for f, v in wr.items() if f in up}; was = {f: md.get(f) for f in wr}; md.update(wr)
        if wr.get('asin'):
            with A.IO_LOCK: A.ASIN_OWNERS.setdefault(e['asin'], set()).add(key)
        logging.info(f"      -> 🔬 Proven edition {e['asin']} '{aud['title_raw']}' (Audible's sample at {A.format_time(e['position'])} of the file, similarity {e['similarity']:.2f})"
                     + ''.join(f"; {f}: {was[f] or '-'} -> {wr[f]}" for f in wr) + (' (DRY_RUN, not saved)' if A.DRY_RUN else ''))
        _decide(A, key, e, 'taken', f"{', '.join(wr) or 'nothing to change'}", asin=e['asin'], m=dur, n=ns)
        return True
    s = STATE.get(key) or {}
    return bool(asin) and asin == s.get('asin') and bool(proven(item))
