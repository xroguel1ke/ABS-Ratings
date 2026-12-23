"""F796: the full field check of all libraries after every run (user 2026-12-21: 'später soll das natürlich abs_ratings alles automatisiert
können'). Pure measuring on the ABS listings: nothing is written to ABS, no request to a provider. Every check is a mistake found by hand on
2026-12-21; the rules that repair it run before. What is left goes to stock_check.json (counts, up to 25 examples, last counts for the
comparison) and as one line into the log; a kind that GROWS since the last run is named as a warning."""
import os, re, html, time, logging
from collections import defaultdict

FILE = 'stock_check.json'
EVERY_H = float(os.getenv('STOCK_CHECK_HOURS', '6'))  # F952: after an import at most this often; every full run
KINDS = {'title_junk': 'file junk in the title', 'title_caps': 'title in capitals / small letters', 'subtitle_series': 'subtitle only names the series',
         'subtitle_repeats': 'subtitle repeats the title', 'series_spelling': 'one series in two spellings', 'series_number': 'odd series number',
         'series_double': 'one number on two books of a series', 'author_empty': 'no author', 'author_double': 'one author in two spellings',
         'narrator_empty': 'audiobook without narrator', 'publisher_spelling': 'one publisher in two spellings', 'language': 'language is not English / German',
         'isbn_broken': 'ISBN with a wrong check digit', 'isbn_double': 'one ISBN on two books', 'asin_double': 'one ASIN on two books',
         'text_empty': 'no description', 'text_marks': 'markup / broken characters in the description', 'text_double': 'one description on two books',
         'text_language': 'description in another language', 'text_audio': 'e-book description speaks of the audiobook', 'genre_empty': 'no genre', 'year_empty': 'no year',
         'publisher_empty': 'no publisher', 'isbn_empty': 'no ISBN', 'cover_empty': 'no cover', 'pair_year': 'audiobook and e-book: other year', 'year_order': 'year does not fit between the neighbouring volumes',
         'pair_authors': 'audiobook and e-book: other authors', 'pair_series': 'audiobook and e-book: other series', 'book_double': 'one book twice in a library',
         'hidden': 'book inside the folder of another book (ABS shows it as missing, its files are there)', 'missing': 'entry without files'}


def isbn_ok(x):
    x = re.sub(r'[-\s]', '', str(x or '')).upper()
    if re.fullmatch(r'\d{13}', x): return x[:3] in ('978', '979') and sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(x)) % 10 == 0
    return bool(re.fullmatch(r'\d{9}[\dX]', x)) and sum((10 - i) * (10 if c == 'X' else int(c)) for i, c in enumerate(x)) % 11 == 0


def check(A, E, stock, audio_ids):
    """stock: [(library id, listed item)] -> {kind: [(library id, item id, title, what)]}."""
    import abs_series as S
    out = defaultdict(list); B = []
    k_ = lambda t: re.sub(r'[\W_]+', '', E.fold(t))
    for lid, it in stock:
        md = it.get('media') or {}; m = md.get('metadata') or {}
        ser = [(n, str(q or '')) for n, q in A.split_series_name(m.get('seriesName') or '', E.lib_series_names732(lid))]
        plain = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', A.strip_rating_block(m.get('description') or '')))).strip()
        B.append(dict(lid=lid, id=it['id'], path=str(it.get('path') or '').rstrip('/'), gone=bool(it.get('isMissing')), a=lid in audio_ids, t=m.get('title') or '', m=m, ser=ser, d=plain, cover=not E.no_cover1174(it['id'], md) and md.get('coverPath'),
                      au=[a for a in str(m.get('authorName') or '').split(', ') if a], nar=[a for a in str(m.get('narratorName') or '').split(', ') if a]))
    def add(kind, b, what=''): out[kind].append((b['lid'], b['id'], b['t'], str(what)[:160]))
    names, autho, pubs, isbns, asins, texts, nums, twice, aud = (defaultdict(lambda: defaultdict(list)) for _ in range(9))
    for b in B:
        t, m, st = b['t'], b['m'], str(b['m'].get('subtitle') or '')
        if re.search(r'(?i)\((?:retail|epub|mobi|azw3?)\)|\.(?:epub|mobi|azw3?)\b|\bunabridged\b|\bungekürzt|\s{2}|^\s|\s$|\[(?:complete|kindle)', t): add('title_junk', b)
        if len(re.findall(r'[^\W\d_]', t)) > 8 and (t.isupper() or t.islower()): add('title_caps', b)
        if st and E.sub_series761(st, [{'name': n} for n, _ in b['ser']]): add('subtitle_series', b, st)
        if st and k_(st) == k_(t): add('subtitle_repeats', b, st)
        for n, q in b['ser']:
            names[n.lower()][n].append(b)
            if q and E.clean_number787(q) != q: add('series_number', b, f'{n} #{q}')
            if q: nums[(b['lid'], n)][q].append(b)
        if not b['au']: add('author_empty', b)
        for a in b['au']: autho[S.author_key(a)][a].append(b)
        if b['a'] and not b['nar']: add('narrator_empty', b)
        if m.get('publisher'): pubs[S.spell_key790(S.house980(m['publisher'], b['a']))][m['publisher']].append(b)
        else: add('publisher_empty', b)
        if m.get('language') not in ('English', 'German'): add('language', b, m.get('language'))
        if m.get('isbn'):
            if not isbn_ok(m['isbn']): add('isbn_broken', b, m['isbn'])
            else: isbns[(b['lid'], E.isbn13_755(m['isbn']))][k_(t)].append(b)
        else: add('isbn_empty', b)
        if m.get('asin'): asins[(b['lid'], m['asin'])][k_(t)].append(b)
        if not b['d']: add('text_empty', b)
        else:
            if A.clean_marks793(A.strip_rating_block(m.get('description') or '')) != A.strip_rating_block(m.get('description') or ''): add('text_marks', b)
            if (tl := A.text_language(b['d'])) and tl != m.get('language') and m.get('language') in ('English', 'German'): add('text_language', b, tl)
            if not b['a'] and not E.audio_free755(m.get('description') or ''): add('text_audio', b)
            if x := E.text_key792(m.get('description')): texts[(b['lid'], x)][k_(t)].append(b)
        if not m.get('genres'): add('genre_empty', b)
        if not m.get('publishedYear'): add('year_empty', b)
        if not b['cover']: add('cover_empty', b)
        twice[(b['lid'], k_(t), S.author_key(b['au'][0]) if b['au'] else '', m.get('language'), tuple(sorted(b['nar'])), tuple(q for _, q in b['ser']))]['x'].append(b)
        if b['a']: aud[(k_(t), S.author_key(b['au'][0]) if b['au'] else '')]['x'].append(b)
    for kind, src in (('series_spelling', names), ('author_double', autho), ('publisher_spelling', pubs)):
        for k, v in src.items():
            if k and len(v) > 1: add(kind, next(iter(v.values()))[0], ' / '.join(f'{n} ({len(x)})' for n, x in v.items()))
    for kind, src in (('isbn_double', isbns), ('asin_double', asins), ('text_double', texts)):
        for k, v in src.items():
            if len(v) > 1: add(kind, next(iter(v.values()))[0], (k[1] + ': ' if kind != 'text_double' else '') + ' / '.join(x[0]['t'] for x in v.values()))
    for (lid, n), v in nums.items():
        for q, bs in v.items():
            if len({k_(b['t']) for b in bs}) > 1 and len({b['m'].get('language') for b in bs}) == 1: add('series_double', bs[0], f"{n} #{q}: " + ' / '.join(b['t'] for b in bs))
    # F850 (The Library Policeman 2011, Harry Potter 1 2017: a reprint's year): the volumes before and after are in order, this one lies
    # outside them by more than a year. A measuring only - a prequel written later is right and stays in the count
    for (lid, n), v in nums.items():
        row = sorted((float(q), int(y), i, b) for q, bs in v.items() if re.fullmatch(r'\d+(?:\.\d+)?', q)
                     for i, b in enumerate(bs) if re.fullmatch(r'\d{4}', y := str(b['m'].get('publishedYear') or '')))
        for (_, y1, _, _), (q, y2, _, b), (_, y3, _, _) in zip(row, row[1:], row[2:]):
            if y1 <= y3 and not y1 - 1 <= y2 <= y3 + 1: add('year_order', b, f'{n} #{q:g}: {y1} [{y2}] {y3}')
    # F1060 ('Die Seiten der Welt.epub' lay loose in the folder of its series, 2026-12-23: ABS took the whole folder for one book and showed volumes 2, 3 and a
    # side volume as missing): such an entry must never be cleaned up as empty. Only the paths ABS lists are compared, no disk is read
    at = {(b['lid'], b['path']): b for b in B if b['path'] and not b['gone']}  # a host that is gone itself (the loose file was moved away) hides nothing
    for b in B:
        up = b['path']; host = None
        while host is None and '/' in up.strip('/'): up = up.rsplit('/', 1)[0]; host = at.get((b['lid'], up))
        if host: add('hidden', b, f"in the folder of '{host['t']}': {b['path']}")
        elif b['gone']: add('missing', b, b['path'])
    for v in twice.values():
        if len(v['x']) > 1: add('book_double', v['x'][0], len(v['x']))
    for e in B:
        if e['a'] or not e['au']: continue
        tw = aud.get((k_(e['t']), S.author_key(e['au'][0])), {}).get('x') or []
        if len(tw) != 1 or tw[0]['m'].get('language') != e['m'].get('language'): continue
        a = tw[0]; y, z = str(e['m'].get('publishedYear') or ''), str(a['m'].get('publishedYear') or '')
        if y and z and y != z: add('pair_year', e, f'{y}, audiobook {z}')
        if {S.author_key(x) for x in e['au']} != {S.author_key(x) for x in a['au']}: add('pair_authors', e, f"{', '.join(e['au'])} | audiobook {', '.join(a['au'])}")
        norm = lambda s: sorted((E.series_key732(E.ebook_series_name748(n)), q) for n, q in s)
        if norm(e['ser']) != norm(a['ser']): add('pair_series', e, f"{e['ser']} | audiobook {a['ser']}")
    return out


def due(A, path):
    """F952: the check only measures (21 of the 270 s of a run, up to 60 runs a day). A run over the library always makes it; the run after an import when the
    last one is EVERY_H hours old, its time is missing or lies in the future."""
    if not getattr(A, 'ONLY_ITEMS', None): return True
    try: age = time.time() - float((A.rw_json(path, track=False) or {}).get('at') or 0)
    except (TypeError, ValueError, AttributeError): return True
    return not 0 <= age < EVERY_H * 3600


def run(A, E, stock, audio_ids, path):
    """check() -> the file and the log. -> the counts."""
    old = (A.rw_json(path, track=False) or {}) if os.path.exists(path) else {}
    logging.info(f"🔎 Full check: comparing {len(stock)} books ... (10 - 15 s)")
    res = check(A, E, stock, audio_ids); cnt = {k: len(res.get(k) or []) for k in KINDS}; was = old.get('counts') or {}
    A.rw_json(path, {'at': int(time.time()), 'books': len(stock), 'counts': cnt, 'before': was, 'examples': {k: v[:25] for k, v in res.items()}})
    logging.info(f"🔎 Full check of {len(stock)} books: " + (', '.join(f'{KINDS[k]} {n}' for k, n in cnt.items() if n) or 'nothing found'))
    for k in KINDS:
        if k in was and cnt[k] > was[k]: logging.info(f"   🔎 {KINDS[k]}: {was[k]} -> {cnt[k]}, e.g. " + '; '.join(f"'{x[2]}' {x[3]}".strip() for x in res[k][:3]))
    return cnt
