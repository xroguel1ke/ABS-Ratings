"""F2380 - F2388, F2520 - F2522 (user 2026-12-26: 'World of Warcraft' had two books #2): the place of a book in a franchise that has several series.
F2380 the publisher's line of books ('The Well of Eternity: Blizzard Legends', '(Blizzard Legends)') is no part of a title or subtitle. F2381 a subtitle of series + number + line, in any order, is a label. F2382 the number of a sub-series
('World of Warcraft: War of the Ancients, Book 2') never stands on the umbrella ('World of Warcraft' #2). F2383 a book without a place in a counted series, which Hardcover counts in another main series of the same franchise ('Warcraft' #3),
stands there. F2384 one number on two different books of a series: the one whose number no source names loses it. F2386 the complete edition of a serial is not its part 1. F2387 the label of a sub-series counts in the series pass, too. F2388 a title is never cut down to the name of its umbrella. F2520 a book that has its place in the other series does not stand in the umbrella without a number as well. F2521 one spelling of a name in the whole franchise ('WarCraft'). Pure functions; the callers write."""
import re

_W = lambda x: re.findall(r"[^\W_]+", re.sub(r"['’`]", '', str(x or '')).lower())
# a word that makes a line of books; 'edition', 'series', 'collection' alone do not ('Young Readers Edition', 'Storyland Collection')
_LINE = {'legends', 'classics', 'originals', 'original', 'press', 'library'}
_FILL = {'the', 'a', 'an', 'and', 'book', 'books', 'edition', 'editions', 'audio', 'audiobook', 'audiobooks', 'from', 'by'}
_GENERIC = {'entertainment', 'group', 'house', 'verlag', 'media', 'studios', 'publishing', 'publishers', 'random', 'recorded', 'inc', 'limited', 'company', 'productions', 'series', 'world', 'star', 'wars', 'novel', 'novels', 'stories', 'collection', 'audible'}
# lines the kept Audible products carry, some of them without a publisher
KNOWN = {'blizzard legends', 'penguin classics', 'encyclopocalypse originals', 'erato press', 'an audible original', 'audible original', 'audible originals', 'recorded books edition'}
_NO = {w: str(i) for i, w in enumerate('one two three four five six seven eight nine ten eleven twelve'.split(), 1)} | {w: str(i) for i, w in enumerate('eins zwei drei vier fünf sechs sieben acht neun zehn'.split(), 1)}
_VOL = r'(?:book|band|buch|teil|volume|vol\.?)\s*#?\s*0*(?P<q>\d{1,3}(?:\.\d+)?|' + '|'.join(_NO) + r')\b'
_LABEL = re.compile(rf'(?i)^(?P<n>[^;!?()\[\]]{{3,90}}?)\s*(?:,|:|\s[-–—]|\s)\s*{_VOL}\.?$')
_KIND = {'novel', 'roman', 'novella', 'story', 'thriller', 'mystery', 'book', 'volume', 'unabridged', 'edition', 'series', 'saga', 'trilogy', 'collection'}


def line2380(part, publisher, series=()):
    """Is this part of a title the publisher's line of books? A known one, or words of the publisher's name (four letters and more) and line words, nothing else. Never the name of the book's own series."""
    w = _W(part); s = set(w)
    if not w or any(_W(n) == w for n in series): return False
    own = {x for x in _W(publisher) if len(x) >= 4} - _LINE - _FILL - _GENERIC
    return ' '.join(w) in KNOWN or bool(own & s) and bool(_LINE & s) and s <= own | _LINE | _FILL


def cut2380(text, publisher, series=()):
    """F2380: a line of books at the end (behind ':' or a dash, or in brackets) or a text that is nothing else -> the text without it."""
    t = re.sub(r'\s+', ' ', str(text or '')).strip()
    if line2380(t, publisher, series): return ''
    while m := re.match(r'^(.*\S)\s*\(([^()]+)\)$', t) or re.match(r'^(.*\S)\s*(?::|\s[-–—])\s+([^:]+?)$', t):
        if not line2380(m[2], publisher, series): break
        t = m[1].rstrip(' ,:–—-')
    return t


def label2381(text, publisher='', series=()):
    """-> (series name, number) of a text that is only series + number + line ('World of Warcraft: War of the Ancients, Book One', 'Book 2: <series>'), else None."""
    t = cut2380(text, publisher, series); m = _LABEL.match(t)
    if not m and (r := re.match(rf'(?i)^{_VOL}\s*(?::|,|\s[-–—]|\s(?:of|in|von|der)(?:\s+the)?)\s+(?P<n>[^;!?()\[\]]{{3,90}})$', t)): m = r
    if not m: return None
    n = cut2380(m['n'].strip(' ,:–—-'), publisher, series)
    return (n, _NO.get(m['q'].lower(), m['q'])) if n and not set(_W(n)) <= _KIND | _FILL else None


def inside(small, big):
    """The words of small stand in a row in big, which has more ('Warcraft' in 'World of Warcraft'). -> big's spelling of them, or ''"""
    a, b = _W(small), [m for m in re.finditer(r"[^\W_]+(?:['’][^\W_]+)*", str(big or ''))]; w = [''.join(_W(m[0])) for m in b]
    if a[:1] == ['the']: a = a[1:]
    if not a or len(a) >= len([x for x in w if x != 'the']): return ''
    return next((big[b[i].start():b[i + len(a) - 1].end()] for i in range(len(w) - len(a) + 1) if w[i:i + len(a)] == a), '')


def number(q):
    q = str(q if q is not None else '').strip(); return re.sub(r'\.0+$', '', q) if re.fullmatch(r'\d+(?:\.\d+)?', q) else q


def sub2382(series, title, aud, publisher, hc, clash=lambda n, q: False, stands=()):
    """F2382: the book's series row is '<umbrella>' #n, or it has none, and Audible - which names no series - labels it '<umbrella>: <sub-series>, Book n' in title or subtitle. aud: Audible's (title, subtitle, [series]); hc: Hardcover's
    [name, number] or None. The umbrella keeps the number when Hardcover counts the book there with it ('Exile' = Legend of Drizzt #2, labelled 'Legend of Drizzt: Dark Elf Trilogy, Book 2'). It needs a proof: Hardcover's own sub-series with this
    number, or the row carries this number and another book here has the umbrella's place (clash). Review: a row without a number is no fault - 'Siege of Darkness' (label 'Legacy of the Drow, Book 3', here without a number) would have left 'Legend of Drizzt' only
    because 'Sojourn' is its #3. stands: the folder's, Hardcover's and the present title - 'World of Warcraft: War of the Ancients - Book Three' + 'The Sundering' is turned round only when one of them is the subtitle
    (of 50 such products of the kept 277,760 this one is right, the others are 'Doctor Who: Tenth Doctor Novels Volume 5' + '10th Doctor Novels'). -> (new series rows, title or None)"""
    at, as_, ser_ = aud
    if any(ser_ or ()): return None
    names = [n for n, _ in series]; new_t = None; l = label2381(as_, publisher, names)
    if not l and (l := label2381(at, publisher, names)):
        s = cut2380(as_, publisher, names)  # 'World of Warcraft: War of the Ancients - Book Three' + 'The Sundering': the subtitle is the title
        if not s or label2381(s, publisher, names) or not any(_W(cut2380(x, publisher, names)) == _W(s) for x in stands): return None
        new_t = s
    if not l or not (m := re.match(r'^([^:]{3,40}?)\s*:\s+(\S[^:]{2,60})$', l[0])): return None
    name, q = f'{m[1]}: {m[2]}', l[1]
    if _W(m[2]) == _W(new_t or title): return None
    same = [(n, x) for n, x in series if _W(n) == _W(name)]
    if same: return ([(n, q if _W(n) == _W(name) and not number(x) else x) for n, x in series], new_t) if new_t and all(number(x) in ('', q) for _, x in same) else None
    if new_t and not series: return [(name, q)], new_t
    if len(series) != 1: return None
    n, x = series[0]
    if _W(n) != _W(m[1]) or number(x) not in ('', q): return None
    hn, hq = (list(hc or ()) + [None, None])[:2]
    if hn and _W(hn) == _W(n) and number(hq): return None  # Hardcover has a place in the umbrella itself
    core = lambda s: [w for w in _W(s) if w not in ('the', 'trilogy', 'series', 'saga')]
    if not new_t and not (hn and core(hn) and core(hn) in (core(m[2]), core(name)) and number(hq) == q) and not (number(x) == q and clash(n, q)): return None
    return [(name, q)], new_t


def judge(title, subtitle, series, publisher, aud=None, hc=None, clash=lambda n, q: False, stands=(), label=True):
    """All rules of one book -> {field: new value}. aud: Audible's (title, subtitle, [series names]) of exactly this product, or None. label False: a subtitle that is only series + number stays (a book you have long seen with it, F2288) unless the publisher's
    line stands in it or its series changes here."""
    up, t, s, ser = {}, str(title or ''), str(subtitle or ''), list(series); pub = publisher
    if aud and (r := sub2382(ser, t, aud, pub, hc, clash, [t, *stands])):
        if r[0] != ser: ser = up['series'] = r[0]
        if r[1] and _W(t) != _W(r[1]) and (label2381(t, pub) or _W(t) in [_W(aud[0]), *(_W(x) for a, _ in r[0] for x in (a, a.rsplit(': ', 1)[-1]))]): t = up['title'] = r[1]
    names = [n for n, _ in ser]; n = cut2380(t, pub, names)
    if n and n != t and re.sub(r'\s+', ' ', t).strip() != n: t = up['title'] = n
    c = cut2380(s, pub, names); l = label2381(s, pub, names)
    if s and (_W(c) == _W(t) or c != re.sub(r'\s+', ' ', s).strip() and (any(_W(c) == _W(a) for a, _ in ser) or set(_W(c)) <= set(_W(t))) or l and (label or 'series' in up or c != re.sub(r'\s+', ' ', s).strip()) and any(_W(l[0]) == _W(a) and number(b) == l[1] for a, b in ser)): c = ''
    if c != re.sub(r'\s+', ' ', s).strip(): up['subtitle'] = c
    return up


_TAILW = {'chronicles', 'chronicle', 'saga', 'series', 'trilogy', 'cycle', 'duology', 'quartet', 'universe', 'novels', 'novel', 'books', 'book', 'sequence', 'collection', 'the', 'of', 'a', 'and'}

# behind a title: a volume, a pack, the kind of book, an edition - no name of its own ('Azarinth Healer: Book One', 'Dungeon Crawler Carl: A LitRPG Adventure')
_NOTITLE = re.compile(rf"(?i)^\W*{_VOL}\W*$|^\W*(?:arc|season|staffel|folge|nr\.?|#)?\s*[\divxlc]+\W*$|\b(?:publisher['’]?s pack|box ?set|omnibus|edition|ausgabe|unabridged|ungekürzt\w*|hörbuch|audiobook)\b|\b(?:novel|novella|novelle|roman|litrpg|gamelit|isekai|series|saga|trilogy)\W*$|^(?:an?|eine?) (?:[\w'’-]+ ){{0,4}}(?:novel|roman|thriller|krimi|mystery|litrpg|adventure|story|romance|romantasy|fantasy|memoir)\b")


def bare2388(head, rest, aud_title, here, alone, franchise=lambda n: False):
    """F2388 ('World of Warcraft: Dawn of the Aspects' with the series 'Dawn of the Aspects' #1 -> 'World of Warcraft'): would the title keep only the name of a series, although something of its own stands behind it? head, rest: the two halves of the
    title. Audible's title being the head alone says the head is the title ('Legend: Drenai', 'Skyward: Cytoverse'), and so does a rest that only repeats it ('Red Rising: Red Rising Saga'). here(name): another book of this author here stands in a series of this
    name; alone(): the head is the book's own series ('The Time Traveler's Guides', one volume here), or the rest is called like it and no other book here stands in it - an umbrella this library does not know yet; Audible must have the whole title. -> True: do not cut"""
    w = _W(f'{head} {rest}')
    more = {x for x in set(_W(rest)) - set(_W(head)) - _TAILW if not (x.isdigit() and set(_W(rest)) & set(_W(head)) - _TAILW)}  # 'What If?: What If?, Book 1'
    if _W(aud_title) == _W(head) or not more or _NOTITLE.search(str(rest)) or _LABEL.match(str(rest)): return False
    return bool(franchise(head) or here(head) or _W(aud_title)[-len(w):] == w and alone())


_ROM = {x: i for i, x in enumerate('i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi'.split(), 1)}


def parts2386(chapters):
    """-> how many parts the chapter list names ('Part I' ... 'Part V', in this order, each once), 0 when it is no such row."""
    got = []
    for c in chapters or ():
        if m := re.match(r'(?i)^(?:part|teil)\s+(\d{1,2}|[ivx]+|' + '|'.join(_NO) + r')(?=$|\s*[:.–—-])', str((c.get('title') if isinstance(c, dict) else c) or '').strip()):
            q = m[1].lower(); got.append(int(q) if q.isdigit() else int(_NO.get(q) or _ROM.get(q) or 0))
    return len(got) if got and got == list(range(1, len(got) + 1)) else 0


def complete2386(title, series, aud, hc, sn, umbrella, chapters=lambda: ()):
    """F2386 ('World of Warcraft: Dawn of the Aspects', 842 min: Hardcover counts it as 'Dawn of the Aspects' #1, a serial in five parts; this recording has 'Part I' to 'Part V'): the complete edition is not the serial's part 1, it stands in the umbrella,
    without a number. All of it is needed: the title is '<umbrella>: <serial>' with an umbrella the library has (umbrella(name) -> its spelling here), the only series is the serial #1 and that is Hardcover's as well, Audible names no series, and the chapters
    name as many parts as Hardcover counts main volumes, four and more. Many a novel in three parts opens a trilogy of its name ('The Hunger Games', 'The Poppy War'). chapters(): asked last. -> (umbrella, title) or None"""
    if len(series) != 1 or aud or number(series[0][1]) != '1' or not hc or number(hc[1]) != '1' or _W(hc[0]) != _W(series[0][0]) or (sn or 0) < 4: return None
    if not (m := re.match(r'^([^:]{3,40}?)\s*:\s+(\S.*)$', str(title or ''))) or _W(m[2]) != _W(series[0][0]) or not (u := umbrella(m[1])): return None
    return (u, m[2]) if parts2386(chapters()) == sn else None


def leftover2520(ser, hc, au, same, closed, counted):
    """F2520 ('Day of the Dragon': 'World of Warcraft' without a number AND 'WarCraft' #1): two series, one without a number, the other with the very number Hardcover has for this book in it, one name inside the other: the one without is only what a shop
    calls the franchise. counted(name): five works here have Hardcover's number of that very series, so it is counted and this book has no place in it ('Star Wars' is closed(), 'The Cosmere' names no part; Discworld and Drizzt have numbers in both).
    -> the name that goes, or ''"""
    if len(ser) != 2 or not hc or not hc[0]: return ''
    for (n, q), (s, p) in (ser, ser[::-1]):
        if number(q) or not re.fullmatch(r'[1-9]\d*', number(p)) or number(hc[1]) != number(p) or not same(hc[0], s) or same(n, s): continue
        if not (inside(s, n) or inside(n, s)) or closed(n) or closed(s) or any(b and same(a, n) for a, b in au): continue
        if counted(n): return n
    return ''


def spelled2521(groups):
    """F2521 ('WarCraft', as Audible spells one volume, beside 'World of Warcraft', 'Warcraft: The Official Movie'): the capitals inside a word of a series name against the names here that contain it. groups: {name in small letters: [(name, {surnames})]}.
    Two longer names and more books than the series itself has, one spelling in all of them, a shared author; only 'WarCraft' -> 'Warcraft', never the other way ('LitRPG' stays when nobody writes it otherwise). -> {name in small letters: new name}"""
    out = {}
    for k, rows in groups.items():
        odd = sorted({n for n, _ in rows if re.search(r'[a-zß-ÿ][A-Z]', n)}); au = set().union(*(a for _, a in rows))
        for n in odd:
            seen, names, books = set(), set(), 0
            for k2, rows2 in groups.items():
                if k2 == k or k not in k2: continue
                for b, a in rows2:
                    if a & au and (s := inside(n, b)) and s.lower() == k: seen.add(s); names.add(k2); books += 1
            if len(seen) != 1 or len(names) < 2 or books <= len(rows): continue
            new = seen.pop(); x, y = n.split(), new.split()
            if new != n and len(x) == len(y) and all(p == q or re.search(r'[a-zß-ÿ][A-Z]', p) and q == p.capitalize() for p, q in zip(x, y)): out[k] = new
    return out


def places2383(rows, same, closed, taken_by=lambda k, n, q: False):
    """F2383 / F2384 over the whole stock. rows: {'k': book, 'lib', 'w': its work (title, author), 'ser': [(name, number)], 'au': Audible's series, 'hc': Hardcover's (name, number), 'sn': main volumes Hardcover counts there, 'free': may be written, 'fo': the folder's number, 'la': its language}.
    same(a, b): one series under two names; closed(name): a franchise without a count ('Star Wars': nothing is moved there); taken_by(k, name, number): a step of ours or you wrote this number.
    F2383: five volumes and more of the series here have Hardcover's number of this very series, so it is counted like Hardcover; a book Hardcover files elsewhere has no place in it. Elsewhere = one whole number of a series whose name is a part of this
    one's ('Warcraft' in 'World of Warcraft'), proven as a series: three main volumes and more there, or two different works here with two numbers of it. 'Exploring Azeroth' #1 names no part and stays. -> {book: [(name, number)]}, {book: reason}"""
    out, why, by, there, held = {}, {}, {}, {}, {}
    for r in rows:
        hn, hq = r['hc'] or (None, ''); hq = number(hq)
        if hn and re.fullmatch(r'[1-9]\d*', hq): there.setdefault(' '.join(_W(hn)), {}).setdefault(hq, set()).add(r['w'])
        for n, q in r['ser']:
            by.setdefault((r['lib'], ' '.join(_W(n))), []).append(r)
            if number(q): held.setdefault((r['lib'], ' '.join(_W(n)), number(q)), []).append(r)
    spelled = {' '.join(_W(n)): n for r in rows for n, _ in r['ser']}
    ours = lambda r, n: next((number(b) for a, b in [r['hc'] or ('', '')] if a and number(b) and same(a, n)), '')
    counted = lambda r, n: len({x['w'] for x in by.get((r['lib'], ' '.join(_W(n))), ()) if x is not r and (o := ours(x, n)) and any(same(a, n) and number(b) == o for a, b in x['ser'])}) >= 5
    for r in rows:  # F2520
        if r['free'] and len(r['ser']) == 2 and (n := leftover2520(r['ser'], r['hc'], r['au'], same, closed, lambda n_: counted(r, n_))):
            out[r['k']] = [x for x in r['ser'] if x[0] != n]; why[r['k']] = f"its place is there, '{n}' has none for it"
    for r in rows:
        if not r['free'] or len(r['ser']) != 1 or not r['hc'] or not r['hc'][0]: continue
        (n, q), (hn, hq) = r['ser'][0], r['hc']; q, hq, name = number(q), number(hq), inside(hn, n)
        if not name or closed(n) or same(hn, n) or not re.fullmatch(r'[1-9]\d*', hq) or any(b and same(a, n) for a, b in r['au']) or q and (r.get('fo') == q or taken_by(r['k'], n, q)): continue
        if not counted(r, n): continue
        t = there.get(' '.join(_W(hn))) or {}; works = {w for v in t.values() for w in v}
        if not ((r.get('sn') or 0) >= 3 or len(t) >= 2 and len(works) >= 2) or len(t.get(hq) or ()) > 1: continue  # two works on this number at Hardcover: no counted series
        name = spelled.get(' '.join(_W(hn)), name)
        if any(x['w'] != r['w'] for x in held.get((r['lib'], ' '.join(_W(name)), hq), ())): continue
        out[r['k']] = [(name, hq)]; why[r['k']] = f"Hardcover counts it there, '{n}' has no place for it"
    for (lib, _, q), v in held.items():  # F2384
        if len({x['w'] for x in v}) < 2: continue
        for r in v:
            n = next(a for a, b in r['ser'] if number(b) == q and ' '.join(_W(a)) == _); says = lambda x: any(number(b) == q and same(a, n) for a, b in [*x['au'], *([x['hc']] if x['hc'] and x['hc'][0] else [])])
            if r.get('la') != 'English': continue  # review: as in series_cleanup: 'Harry Potter und der Stein der Weisen' beside 'Harry Potter and the Philosopher's Stone', a German volume in two parts: one number on two titles is right
            if r['k'] in out or not r['free'] or closed(n) or says(r) or not any(x['w'] != r['w'] and x.get('la') == 'English' and says(x) for x in v) or r.get('fo') == q or taken_by(r['k'], n, q): continue
            out[r['k']] = [(a, '' if (a, number(b)) == (n, q) else b) for a, b in r['ser']]; why[r['k']] = f"'{n}' #{q} is another book, no source gives this one the number"
    return out, why
