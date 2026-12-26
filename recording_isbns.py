"""F2310 (reading of 300 books, 2026-12-26: 'Circe', 'The Blood Mirror', 'Library of Souls' ... with the number of the CD): is this ISBN the one of a recording? Hardcover is no witness for it - it files the CDs of Hachette
Audio, Blackstone and Recorded Books as prints ('Orbit', format 1). Proofs, the cheapest first:
  1. a block of numbers only recordings have (ebook_meta.RE_ISBN_REC1165, the 978 part of RE_ISBN_REC832);
  2. the number is the ASIN of an audiobook here (Audible's older products are called by their ISBN-10: 1490656243 'Age of Legend'; checked 2026-12-26: Audible names the same number for 43 of 43);
  3. Audible names it as the ISBN of the twin's product (178 more e-books) - asked for 50 products at once, the answer is kept in audible_isbns.json;
  4. a number of Blackstone, which presses the CDs of Tantor, Recorded Books, HarperAudio ..., on an e-book of another house (Quirk Books, J-Novel Club, HarperCollins) that Hardcover does not know.
F2311: the number of the play ('Black Coffee' with Samuel French's acting edition, 'The Grapes of Wrath' with that of the Dramatists Play Service) or of a book we know it from (OTHERS) is not the book's either.
A number Hardcover knows as an e-book stays against 3: a small publisher can give one number to everything ('Blood of Liscor')."""
import os
import re
import time

RE_BLACKSTONE = re.compile(r'978(?:1094|1504[67]|1538[45]|1982[56]|1799[789]|1664[2-9]|1665[01])|979(?:8200|8212|887469|88747|88748)')  # its prints and the e-books of Aethon are numbered here too: no proof alone
RE_OWN = re.compile(r'(?i)blackstone|aethon')
RE_SCRIPT = re.compile(r'978(?:0573|08222)')  # Samuel French, Dramatists Play Service
RE_SCRIPT_PUB = re.compile(r'(?i)dramatists play|samuel french|concord theatricals')
RE_ACTS = re.compile(r'(?i)\b(?:play|drama|comedy|tragedy|farce|thriller|mystery) in (?:one|two|three|four|five|\d) acts?\b')
RE_STAGE = re.compile(r'(?i)\b(?:plays?|drama|dramas|theat(?:er|re)|screenplays?)\b')
OTHERS = {'9780786013029': ('Journey of the Mountain Man', None), '9780787118457': ('the cassette', None), '9780787120948': ('the cassette', None), '9780787112851': ('the cassette', None),  # Open Library, 2026-12-26: Hardcover lists them at 'Make Me King' and 'Quitters, Inc.'
          '9781592402779': ("'Digging for the Truth' by Josh Bernstein", None), '9781467976893': ("'Chrysalis - the Awakening' by M. Lacy", None),  # F2456: 'War of the Noobs', 'The Antventure Begins'
          '9780261102224': ('The Book of Lost Tales 1', r'(?i)\b(?:part|book|vol\w*)?\.? ?(?:one|1|I)\b')}
AGAIN = 90 * 86400  # Audible without a number for a product: asked again after this
_KEPT = {'path': None, 'd': {}}  # asin -> [number or '', when]
_ASINS = {'of': None, 's': set()}


def kept(A):
    p = os.path.join(A.SCRIPT_DIR, 'audible_isbns.json')
    if _KEPT['path'] != p: _KEPT.update(path=p, d={k: v for k, v in (A.rw_json(p) or {}).items() if isinstance(v, list) and len(v) == 2})
    return _KEPT['d']


def answered(A, asin): v = kept(A).get(str(asin or '').upper()); return bool(v and (v[0] or time.time() - v[1] < AGAIN))


def ask(A, asins, lang=None, most=20):
    """Audible's own numbers of these products, 50 per request; a German book at audible.de, what it does not have at .com and the other way round. Nothing goes out in a replay."""
    if A.recorder.REPLAY_DIR or A.recorder.RECORD_DIR: return
    todo = [a for a in dict.fromkeys(str(x or '').upper() for x in asins) if re.fullmatch(r'[A-Z0-9]{10}', a) and not answered(A, a)][:50 * most]; new = {}
    for host in (h := ['api.audible.com', 'api.audible.de'])[::-1 if lang == 'German' else 1]:
        left = [a for a in todo if not new.get(a)]
        for n in range(0, len(left), 50):
            A.throttle('audible_api', host)
            try:
                r = A.requests.get(f'https://{host}/1.0/catalog/products', params={'asins': ','.join(left[n:n + 50]), 'response_groups': 'product_details'}, headers={'User-Agent': A.FIXED_USER_AGENT, 'Accept': 'application/json'}, timeout=30)
                got = r.json().get('products') if r.status_code == 200 else None
            except (A.requests.RequestException, ValueError): got = None
            if got is None: todo = [a for a in todo if a not in left[n:n + 50] or new.get(a)]; continue  # no answer is no 'has none'
            for p in got:
                if isinstance(p, dict) and p.get('isbn'): new[str(p.get('asin')).upper()] = A.normalize_isbn(p['isbn']) or ''
    if todo:
        d = kept(A); d.update({a: [new.get(a, ''), int(time.time())] for a in todo})
        if not A.DRY_RUN: A.rw_json(_KEPT['path'], d)


def asin_numbers(E):
    """The numbers our audiobooks have as their ASIN."""
    by = E._AUDIO_BY750
    if _ASINS['of'] != (id(by), len(by)):
        m = lambda v: ((v[1].get('media') or {}).get('metadata') or {}).get('asin') if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], dict) else None
        _ASINS.update(of=(id(by), len(by)), s={E.isbn13_755(a) for k, v in by.items() if k[0] == '__folder__' and re.fullmatch(r'\d{9}[\dX]', a := str(m(v) or ''))} - {None})
    return _ASINS['s']


def stage(m):
    """The book is a play itself."""
    return bool(RE_STAGE.search(' | '.join([*map(str, (m or {}).get('genres') or []), str((m or {}).get('title') or '')])))


def other(i13, m):
    """F2311: whose number it is when it is surely not this book's, or ''. m: title and genres."""
    if (o := OTHERS.get(i13 or '')) and not (o[1] and re.search(o[1], str((m or {}).get('title') or ''))): return o[0]
    return 'the script of the play' if i13 and RE_SCRIPT.match(i13) and not stage(m) else ''


# F2456 (live sample 2, 2026-12-26: 'War of the Noobs' with the number of 'Digging for the Truth' by Josh Bernstein, written over a good one): Hardcover's editions WITHOUT a publisher are typed in by hand; of 289 such numbers here Open Library knew
# 107, two of them as another author's other book. Open Library is asked before one is taken (50 numbers per request), and once for each in the stock; the answer is kept for good, 'not known' for AGAIN.
OWNERS = 'isbn_owners2456.json'  # number -> [title, [authors], when]
_OWN = {'path': None, 'd': {}}


def no_house(e): return not str(((e or {}).get('publisher') or {}).get('name') or '').strip()


def owners(A):
    p = os.path.join(A.SCRIPT_DIR, OWNERS)
    if _OWN['path'] != p: _OWN.update(path=p, d={k: v for k, v in (A.rw_json(p) or {}).items() if isinstance(v, list) and len(v) == 3})
    return _OWN['d']


def owner_known(A, i13): v = owners(A).get(i13 or ''); return bool(v and (v[0] or time.time() - v[2] < AGAIN))


def ask_owners(A, E, numbers, most=8):
    """Open Library's title and authors of these numbers. -> False when one was not answered. Nothing goes out in a replay."""
    todo = [n for n in dict.fromkeys(numbers) if n and not owner_known(A, n)]; new, ok = {}, True
    if todo and (A.recorder.REPLAY_DIR or A.recorder.RECORD_DIR): return False
    for i in range(0, len(todo), 50):
        if i >= 50 * most: ok = False; break
        part = todo[i:i + 50]; done, r = E._ask853(E.OL_BASE + '/api/books', {'bibkeys': ','.join(f'ISBN:{n}' for n in part), 'format': 'json', 'jscmd': 'data'}, E._OL734, E.OL_GAP, E.OL_PER_RUN)
        try: got = r.json() if done and r is not None else None
        except ValueError: got = None
        if not isinstance(got, dict): ok = False; break
        for n in part:
            b = got.get(f'ISBN:{n}') or {}; new[n] = [str(b.get('title') or ''), [str(a.get('name') or '') for a in b.get('authors') or [] if isinstance(a, dict)], int(time.time())]
    if new:
        d = owners(A); d.update(new)
        if not A.DRY_RUN: A.rw_json(_OWN['path'], d)
    return ok


def stranger(A, E, i13, m):
    """F2456: whose number it is when Open Library names another book by other people, or ''. One name (three letters and more) in common, or a title that fits, and it stays."""
    v = owners(A).get(i13 or ''); m = m or {}
    if not v or not v[0] or not v[1] or not m.get('title'): return ''
    ours = [a.get('name') if isinstance(a, dict) else a for a in m.get('authors') or ()] or str(m.get('authorName') or '').split(','); w = lambda names: {x for n in names for x in E.fold(str(n or '')).split() if len(x) > 2 and x.isascii()}  # a name in another script cannot be compared
    if not w(ours) or not w(v[1]) or w(ours) & w(v[1]) or not E.other_title761(v[0], m['title']): return ''
    return f"'{v[0]}' by {v[1][0]}"


_PAGES = {'own': {}, 'read': {}}  # F2532: number -> [the book whose file prints it as its own]; book -> the numbers its file names


def book2532(E, m): m = m or {}; a = m.get('authors'); return E.fold(m.get("title")), E.fold((a[0].get('name') if isinstance(a[0], dict) else a[0]) if a else str(m.get('authorName') or '').split(',')[0])


def pages(A, E, ebooks, content):
    """F2532 ('The General of Izril' had the number that the file of 'The Witch of Webs' prints): what the files themselves say about the numbers, once per run. A number is a file's own when the page calls it the e-book's or it is the only one
    without a word, the file holds one book, and the number does not belong to another language area."""
    own, read = {}, {}
    for l_, it in ebooks:
        e = content.get(f"{l_}_{it['id']}") or {}; m = (it.get('media') or {}).get('metadata') or {}
        if e.get('v') not in ('right', 'unclear') or 'nv' not in e: continue
        b = book2532(E, m); n = [(E.isbn13_755(x), q) for x, q in e.get('ni') or ()]; read.setdefault(b, set()).update(i for i, _ in n)
        mine = {i for i, q in n if q == 'e'} or {i for i, q in n if q == ''}
        if len({i for i, q in n if q in ('e', 'p', '')} - {None}) > 4 and len(mine) == 1 and (rec_ := {i for i, q in n if q == 'r'} & {i for i, q in n if q == ''}) - mine - {i for i, q in n if q == 'p'} and not rec_ & mine:
            continue   # F2534: 'Firefight' lists the numbers of the whole series, one of them as an e-book's: that of 'Calamity'; the file's record names another printed one. Review: 16 more books print as many, one for each format ('Six of Crows', 'Der Schwarm'): those keep theirs
        if len(mine) == 1 and not e.get('many') and not E.other_market830(i := mine.pop(), m.get('language')): own.setdefault(i, []).append((b, m.get('title'), A.map_language(m.get('language')) or '', (i, 'r') in n))
    _PAGES.update(own=own, read=read)


def not_a_recording(E, e, m):
    """F2533 ('Monster Hunter Siege': Hardcover calls Baen's hardcover 9781481482554 an audio edition, so the ISBN step took it off again after the file's own page had given it): a number this book's own file prints as its own is no recording's
    because of the word 'audio' alone. With a length or an audiobook publisher the edition stays a recording. -> the edition, as a print one."""
    if e.get('reading_format_id') != 2 or not E.edition_audio755(e) or E.edition_audio755(p := {**e, 'reading_format_id': 1}): return e
    return p if any(b == book2532(E, m) for i in (e.get('isbn_13'), e.get('isbn_10')) if i for b, *_ in _PAGES['own'].get(E.isbn13_755(i), ())) else e


def printed_elsewhere(A, E, i13, m):
    """F2532: the title of the book whose own file prints this number while this book's file, read for it, does not name it, or ''. One slip of a page is possible ('Death and Glory' prints the number of 'Sand and Steel'), so when Hardcover or Open Library
    has the number on this very book, the record inside the other file has to agree with its page."""
    rows = _PAGES['own'].get(i13 or '')
    if not rows or not (m or {}).get('title') or (b := book2532(E, m)) not in _PAGES['read'] or i13 in _PAGES['read'][b] or len({x[0] for x in rows}) > 1 or rows[0][0] == b: return ''
    _, t, lang, rec = rows[0]
    if (A.map_language(m.get('language')) or '') != lang: return ''
    if not rec and ((v := owners(A).get(i13)) and v[0] and not E.other_title761(v[0], m['title']) or any(i13 in (E.isbn13_755(e.get('isbn_13')), E.isbn13_755(e.get('isbn_10'))) and not E.other_title761(e.get('title'), m['title']) for _, e in E.kept_editions1011())): return ''
    return t


def block(i13):
    import ebook_meta as E
    return bool(E.RE_ISBN_REC1165.match(i13) or i13.startswith('978') and E.RE_ISBN_REC832.match(i13))


def sure(E, i13): return block(i13) or i13 in asin_numbers(E)


def why(A, E, i13, pub, twin, m=None):
    """Why the number is a recording's, or ''. twin: the audiobook's metadata, m: the book's own. 'strong ...': against Hardcover's e-book edition, too. Asks nobody."""
    if not i13: return ''
    if o := other(i13, m) or stranger(A, E, i13, m): return f'strong: the number of {o}'
    if t := printed_elsewhere(A, E, i13, m): return f"strong: the number of '{t}', whose file prints it"
    if sure(E, i13): return 'strong: only recordings have such a number'
    if (v := kept(A).get(str((twin or {}).get('asin') or '').upper())) and v[0] and E.isbn13_755(v[0]) == i13: return 'Audible has it on the recording'
    if RE_BLACKSTONE.match(i13) and E.publisher_clean755(pub)[1] == 'ok' and not RE_OWN.search(str(pub)): return f"weak: a number of Blackstone, the book is from '{pub}'"
    return ''


def open_question(A, E, i13, twin):
    """Would Audible's answer decide? Only for the twin's own number."""
    return bool(i13 and (twin or {}).get('asin') and E.isbn13_755(twin.get('isbn')) == i13 and not sure(E, i13) and not answered(A, twin['asin']))
