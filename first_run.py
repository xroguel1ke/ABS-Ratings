"""F1320 - F1326: a new book is right after its FIRST run (raw-import bench 2026-12-24: 740 books of the library as ABS showed them right after the
import, or with nothing but their folder name). Pure functions; the callers are abs_ratings, abs_series and ebook_meta. Without a proof every
function answers "nothing to change"."""
import functools, re

A = None
_DONE = None  # F1321: the books that were finished before this run
_HIST = {}  # F1323: the same, but as it stands now (the run writes into it)


def start(mod, history):
    global A, _DONE, _HIST
    A = mod; _HIST = history if history is not None else {}; _DONE = frozenset(k for k in history or () if k not in mod.NEW_PENDING)


class Names(set):
    """F1321: the lower-case series names of one listed book (FOLDER_SERIES), with its key and the time it was added."""
    def __init__(self, names, key='', added=0.0): super().__init__(names); self.key, self.added = key, added


def unfinished(s):
    """F1321 (raw-import bench 2026-12-24: 'Ile-Rien' #3, #4 and #5 imported together lost the folder's series, because the volume beside them still stood
    there with ABS's own 'Fall of Ile-Rien' only): a book whose first run is not over is no witness for what its folder's volumes carry."""
    import time
    return bool(_DONE is not None and getattr(s, 'key', '') and s.key not in _DONE and s.added and time.time() - s.added <= A.NEW_BOOK_DAYS * 86400)


def raw_now(key, added_ms):
    """F1323 review: a new audiobook whose first run is not over at this moment (left out of a quick run, stopped, not found). Its series is what ABS read off the folder: several of
    them must not prove each other's."""
    import time
    a = float(added_ms or 0) / 1000
    return bool(_DONE is not None and a and time.time() - a <= A.NEW_BOOK_DAYS * 86400 and (key not in _HIST or key in A.NEW_PENDING))


def folder_sets(mod, lib, item_data):
    """F1321 review: the series names of the FINISHED other books in this book's series folder (FOLDER_SERIES)."""
    p = [x.strip().lower() for x in str((item_data or {}).get('relPath') or '').replace('\\', '/').split('/') if x.strip()][:-1]
    return [s for s in mod.FOLDER_SERIES.get((lib, '/'.join(p))) or [] if not unfinished(s) and getattr(s, 'key', '') != f"{lib}_{(item_data or {}).get('id')}"]


def own_count(folder_ser, folder_no, others, sets=()):
    """F1321: the folder's series counts for itself - its number is the 'NN - ' of the book folder and Audible's series has another one ('Ile-Rien' #3 in
    'Ile-Rien/03 - The Wizard Hunters', Audible 'Fall of Ile-Rien' #1). The same number in both ('Camp Half-Blood Chronicles' #3 beside 'Percy Jackson' #3)
    says nothing: there the other volumes decide as before. Review: two or more finished volumes of the folder that carry Audible's series and none that carries the folder's
    ('Camp Half-Blood Chronicles/07' beside two 'Heroes of Olympus' only) - the user's rule of 2026-11-22 stands."""
    fs, au_ = str((folder_ser or {}).get('name') or '').strip().lower(), {str((x or {}).get('name') or '').strip().lower() for x in others or []} - {str((folder_ser or {}).get('name') or '').strip().lower()}
    if not any(fs in s for s in sets) and sum(bool(s & au_) for s in sets) >= 2: return False
    n = lambda x: re.sub(r'^0+(?=\d)', '', str((x or {}).get('sequence') or '').strip()); q = n(folder_ser); o = {n(x) for x in others or [] if x is not folder_ser and x.get('name') != folder_ser.get('name')} - {''}
    return bool(q and folder_no and q == re.sub(r'^0+(?=\d)', '', str(folder_no)) and o and q not in o)


RE_EDITION = re.compile(r'(?i)\b(?:un)?abridged\b|\brevised\b|\bupdated\b|\banniversary\b|\bdramati[sz]\w*|\bfull[- ]cast\b|\bgraphic ?audio\b|\bgekürzt\w*|\bungekürzt\w*|\bhörspiel\b|\blesung\b')


def edition_words(t): return {re.sub(r'\W', '', x.lower()) for x in RE_EDITION.findall(str(t or ''))}


def other_volume(title, series, cand_title, cand_series, pairs):
    """F1325 review: Audible counts the candidate as another volume ('Arcane Kingdom Online' #7 and #6 have the same title, reader and nearly the same length): the same series with another number, or
    a title that is only the series' name and another number."""
    from abs_series import series_key
    a, c = [(k, n) for k, n in pairs(series) if n is not None], [(k, n) for k, n in pairs(cand_series) if n is not None]; t = {series_key(title or ''), series_key(cand_title or '')}
    if any(k == k2 and n == n2 for k, n in a for k2, n2 in c): return False
    return bool(any(k == k2 for k, _ in a for k2, _ in c) or a and c and t & {k for k, _ in a + c} and not {n for _, n in a} & {n for _, n in c})


def same_book_1pct(dur, title, authors, aud, mod=None):
    """F1325 ('Assassination Vacation' {Full Cast}: 442 min, Audible 439; 'The World': 4092 / 4089): the file names nobody but the cast, title and author are
    Audible's and the runtime is within 1 % (2 minutes are 0.05 % of 68 hours) - Audible's names of two or more readers, or its own cast credit, may be taken."""
    m = mod or A; rt = (aud or {}).get('runtime_sec'); k = lambda x: m.normalize_title_text(re.split(r':\s', str(x or ''))[0]); nr = [n for n in (aud or {}).get('narrators_raw') or [] if n]
    s = lambda x: m.normalize_title_text(re.split(r':\s', str(x or ''), maxsplit=1)[1]) if re.search(r':\s', str(x or '')) else ''; s1, s2 = s(title), s(aud.get('title_raw')) if aud else ''
    if s1 and s2 and s1 != s2 and not (s1.startswith(s2) or s2.startswith(s1)): return False  # 'Mistborn: The Final Empire' / 'Mistborn: The Hero of Ages': only the head is the same
    return bool(dur and rt and abs(dur - rt) <= 0.01 * rt and k(title) and k(title) == k(aud.get('title_raw')) and not edition_words(title) ^ edition_words(aud.get('title_raw'))
                and authors and m.match_author(authors, ', '.join(aud.get('authors_raw') or [])) and (len(nr) >= 2 or any(m.name_key(n) in m.NARR_CAST_PH for n in nr)))


def author_reads_too(have, aud, authors, mod=None):
    """F1325: all of the book's readers are among Audible's, and what is missing is only the book's own author(s)."""
    k = (mod or A).narr_keys; h = k(have); miss = [n for n in aud or [] if n and not k([n]) & h]
    return bool(h and miss and h <= k(aud) and all(k([n]) & k(authors) for n in miss))


# ------------------------------------------------------------------------------------------------ F1320: tails of e-book titles
_EN = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()
_EN_O = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth'.split()
_DE = 'eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn zwanzig'.split()
_DE_O = 'erst zweit dritt viert fünft sechst siebt acht neunt zehnt elft zwölft dreizehnt vierzehnt fünfzehnt sechzehnt siebzehnt achtzehnt neunzehnt zwanzigst'.split()
_ROM = 'i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx'.split()
_WORDNUM = {**{w: str(i) for l_ in (_EN, _EN_O, _DE, _ROM) for i, w in enumerate(l_, 1)}, **{w + e: str(i) for i, w in enumerate(_DE_O, 1) for e in ('e', 'er', 'es', 'en', 'em')}}
_ART = set('the a an of der die das des dem den ein eine einer eines in aus und and zur zum im von vom'.split())
_LABEL = set('book band bd buch volume vol teil part fall roman romane krimi krimis thriller reihe buchreihe serie series saga zyklus trilogie trilogy cycle chronicles novel novels'.split())
_GENRE = set('fantasy litrpg gamelit epic cozy cosy dark progression portal isekai cultivation adventure adventures action historischer historische historical kriminalroman'.split())
_STRONG = {'litrpg', 'gamelit', 'isekai', 'cultivation', 'progression', 'portal'}
RE_GENRE_DE = re.compile(r'(?i)\s*(?::|\.|\s[-–—])\s+(?:ein(?:e)?\s+)?(?:(?:historisch|phantastisch|fantastisch|episch|spannend|humorvoll|packend)e[rs]?\s+)?(?:[a-zäöüß]+-)?(?:kriminal|fantasy|liebes|psycho|abenteuer)?(?:roman|thriller|krimi)\s*$')
RE_SEP = re.compile(r'\s*[:.]\s+|\s+[-–—]\s+|\s*,\s+|\s*[(\[](?=[^()\[\]]*[)\]]\s*$)')


def _w(x):
    import unicodedata
    return re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', str(x or '')).lower().replace('’', "'").replace("'s ", 's '))


def _num(w): return _WORDNUM.get(w) or (re.sub(r'^0+(?=\d)', '', w) if w.isdigit() else None)


def _left(tail, ser):
    """What is left of a title's tail without the words of one own series, its own number and label words -> (rest, whole series name in it, own number in
    it, words of a label). None: the tail names another number."""
    ws = _w(tail); best = None
    for name, q in ser:
        core = [w for w in _w(re.sub(r'\s*\([^()]*\)\s*$', '', str(name or ''))) if w not in _ART and w not in _LABEL]
        if not core or len(''.join(core)) < 3: continue
        rest, need = [], list(core); own = re.sub(r'^0+(?=\d)', '', str(q or '').strip()); no_, lab, bad = False, set(), False
        for w in ws:
            hit = next((c for c in need + core if w == c or w == c + 's' or (_num(w) and _num(w) == _num(c) and len(c) > 1)), None)
            if hit: need = [c for c in need if c != hit]
            elif w in _ART and w != 'i': continue
            elif w in _LABEL: lab.add(w)
            elif _num(w):
                if own and _num(w) == own: no_ = True
                else: bad = True
            else: rest.append(w)
        r_ = (rest, not need, no_, lab)
        if not bad and (best is None or (len(r_[0]), not r_[1]) < (len(best[0]), not best[1])): best = r_
    return best


def _real(x):
    import abs_series as Q
    x = str(x or '').strip(); return len(x) > 2 and Q._real_title810(x) and not re.search(r'(?i)(?:^|\s)(?:of|the|a|an|and|und|der|die|das|des|&|to|from|in|zu|von)$', x) and x.count('(') == x.count(')')


def _same(a, b): return _w(a) == _w(b)


def label_tail(t, ser):
    """F1320: a tail that only says which volume of its own series the book is goes - 'Lunapark. Gereon Raths sechster Fall', "A Scion's Duty, The Grand Game,
    Book 6", 'Harry Potter und die Kammer des Schreckens (Die Harry-Potter-Buchreihe)', 'Die Ewigkeit des Eises: Der 13. Paladin Band XII' ('Der dreizehnte
    Paladin' #12). Every word must be the series' own, the own number or a label; one word more ('Khan: Empire of Silver') and it stays. -> title or None"""
    names = [n for n, _ in ser]
    bare = lambda x: [w for w in _w(x) if w not in _ART]; twice = lambda n, tl: bool(bare(n)) and bare(RE_SEP.split(tl, maxsplit=1)[0]) == bare(n) and all(bare(tl).count(w) >= 2 * bare(n).count(w) for w in bare(n) if w not in _LABEL)
    for m in RE_SEP.finditer(t):
        head, tail, sep = t[:m.start()].rstrip(' -–:,'), t[m.end():], m.group(0).strip()
        if sep == '.' and (not re.match('[A-ZÄÖÜ]', tail) or re.search(r'(?i)(?:^|[\s.])(?:\w|vol|bd|dr|mrs?|st|inc|no|nr|sir|jr|sr|vs|prof|capt|lt|col|gen|sgt|rev|feat|ft)$', head)): continue  # 'Vol. 3', 'Magic, Inc.', 'State vs. Lassiter'
        if sep == ',' and (tw := [w for w in _w(tail) if w not in _ART]) and not (any(tw[0] in _w(n) for n in names) or tw[0] in _LABEL and tw[1:2] and _num(tw[1])): continue  # '..., and the First Fall (<series>)'
        if any(twice(n, tail) for n in names): continue  # 'Nova Terra: Titan (The Titan 1)': the first one belongs to the title
        if any(_w(n)[:len(_w(head)) + 1] == _w(head) + _w(tail)[:1] for n in names): continue  # the comma or colon stands in the series' own name: 'Hey, hey, hey, Taxi! 2', 'Ask, Tell', 'Death: Genesis 4 (Death: Genesis 4)', 'Mushoku Tensei: Jobless Reincarnation'
        # the title's own count with the series behind it: 'The Book of Lost Tales, Part I (The History of Middle-Earth 1)', 'Konosuba, Vol. 3: Konosuba, Book 3' - only what follows it goes
        if (m2 := re.match(r"(?i)(vol(?:ume)?|part|teil|book|band|buch)\b\.?\s*(\w+)\s*(?:[:(\[,]|\s[-–—]\s)\s*\S", tail)) and _num(m2[2].lower()) and (m2[1].lower() in ('vol', 'volume', 'part', 'teil') or any(set(_w(head)) <= set(_w(n)) for n in names)): continue
        if not _real(head) or any(_same(head, n) or _left(head, [(n, q)]) == ([], True, False, set()) for n, q in ser): continue
        r = _left(tail, ser)
        if not r: continue
        rest, whole, no_, lab = r; comma = sep == ','
        if whole and (not rest and (lab or no_) or rest and lab & {'series', 'saga', 'novel', 'reihe', 'buchreihe', 'book'} and set(rest) <= _GENRE) and not (comma and not (no_ or lab & {'series', 'saga'})): return head
    # no separator left (a folder name): the whole series name with 'series' or the own number behind it, nothing else ('A Fellowship of Tomes & Troth Adenashire, A Cozy Fantasy Book Series')
    if re.search(r'[:(\[|/–]|\s-\s', t) or not re.match(r'[A-ZÄÖÜ0-9]', t): return None
    ps = [m.start() for m in re.finditer(r'(?<=\s)(?=[^\W_])', t)]
    for n, q in ser:
        nw = _w(n)
        for p in ps:
            head, tail = t[:p].rstrip(' ,'), t[p:]
            if _w(tail)[:len(nw)] != nw or not _real(head): continue
            r = _left(tail, [(n, q)])
            if r and r[1] and set(r[0]) <= _GENRE and (r[2] and r[3] & {'book', 'band', 'volume', 'vol', 'buch', 'teil'} or r[3] & {'series', 'buchreihe'}): return head
    return None


def genre_tail(t, ser):
    """F1320: a tail of pure genre words - 'Der Palast der Meere - Historischer Roman', 'The Violent Stones An Epic Portal Fantasy', 'Judicator Jane 8 A LitRPG
    Adventure', 'Konosuba ..., Vol. 2 (light novel)'. -> (title, tail for an empty subtitle or '') or None"""
    if (m := re.match(r'(?i)^(.+\bvol(?:ume|\.)?\s*\d+)\s*\((?:light |web )?novel\)$', t)): return m[1], ''
    if (m := RE_GENRE_DE.search(t)) and len(_w(m[0])) + m[0].count('-') + (_w(m[0])[-1] not in ('roman', 'thriller', 'krimi')) > 1 and _real(t[:m.start()]) and not re.search(r'(?i)\b(?:der|die|das|the|a)$', t[:m.start()]): return t[:m.start()].strip(), ''
    m = re.match(r"^(.+?[^\s:,.–-])\s+(An?\s+[A-Z][\w'-]*(?:\s+[\w'-]+){1,4})$", t)
    if m:
        ws = [w for w in _w(m[2]) if w not in ('a', 'an')]
        if len(ws) >= 2 and set(ws) <= _GENRE | {'novel', 'series', 'story', 'saga'} and set(ws) & _STRONG and ws[-1] in ('adventure', 'fantasy', 'novel', 'series', 'story', 'saga', 'litrpg') and (_real(m[1]) or any(_left(m[1], [x]) and _left(m[1], [x])[:3] == ([], True, True) for x in ser)): return m[1], m[2]
    return None


def title1320(t, ser, folder='', hc='', hc_series=(), others=0, parent='', mates=()):
    """F1320: the title of an e-book WITHOUT an audiobook, freed of what its file or folder put behind (or before) it. ser [(series, number)], folder: the title in the
    folder name, hc: the title of the matched Hardcover book ('' = none: only what needs no witness), hc_series its (name, number), others: volumes of the series
    whose title does not hold the series' name, parent: the series folder, mates: titles of its other volumes. -> (title, subtitle for an empty field or '') or None"""
    t0 = t = re.sub(r'\s+', ' ', str(t or '')).strip(); folder, hc = (re.sub(r'\s+', ' ', str(x or '')).strip() for x in (folder, hc)); sub = ''; ser = [(str(n), str(q or '')) for n, q in ser if n]
    if not t: return None
    if m := re.match(r'^-\d{1,2}\s+-\s+(.+)$', t): t = m[1]  # '-1 - Four Shifters and a Stranger'
    split_ = lambda x: (x.partition(': ')[0], x.partition(': ')[2])
    is_ser = lambda x: any(_same(x, n) or _same(re.sub(r'(?i)^the\s+', '', x), re.sub(r'(?i)^the\s+', '', n)) for n, _ in ser)
    # not 'Leia, Princess of Alderaan', 'Mother of Learning Arc 2', 'Chapterhouse Dune' (only the series name behind the colon)
    if hc and _same(hc, t) and ': ' not in t and ' - ' not in t and t.lower().startswith(split_(hc)[0].lower() + ' ') and split_(hc)[1] and not re.match(r'(?i)(?:arc|vol|volume|book|part|band|teil)\b\.?\s*\w+$', split_(hc)[1]) \
            and not ((k := _left(split_(hc)[1], ser)) and k[1] and not k[0]): t = hc  # the folder has no colon: 'Songs of the Sun Eater Tales From The Sun Eater Universe'
    if (m := re.match(r'(?i)^(.{3,}?)[\s:(–-]+star wars legends\)?$', t)) and _real(m[1]) and any(_w(n)[:2] == ['star', 'wars'] for n, _ in ser) and not re.search(r'(?i)^star wars$', m[1]): t = m[1]  # 'The Force Unleashed Star Wars Legends'; without a series the label is the franchise rule's only proof ('Shadows of the Empire: Star Wars Legends' lost its umbrella)
    elif m and _real(m[1]) and _w(m[1])[-2:] != ['star', 'wars'] and ':' not in t and ' - ' not in t: t = f"{m[1].rstrip(' (')}: Star Wars Legends"  # a folder name lost the colon: with it the franchise rule reads the umbrella in the same run
    m = re.match(r'^([^:]+?)(?::|\s[-–])\s+(.+)$', t); import abs_series as Q
    if m and Q.umbrella_series692(m[1]) and not _w(m[1])[:2] == ['star', 'wars'] and _real(m[2]) and _w(folder)[:len(_w(m[2]))] == _w(m[2]): t = m[2]  # 'Forgotten Realms: Homeland' in '01 - Homeland - Legend of Drizzt'
    # 'The High Republic - Race to Crashpoint Tower' in 'Star Wars - The High Republic (Middle Grade)': the folder is the line of the franchise
    p_ = _w(re.sub(r'\s*\([^()]*\)$', '', re.sub(r'(?i)^star wars\W+', '', parent or ''))) if re.match(r'(?i)star wars\W+\w', parent or '') else []
    # the other volumes must show that the line is no part of the titles: 'From a Certain Point of View: Return of the Jedi' became 'Return of the Jedi'
    if len(p_) >= 2 and _w(t)[:len(p_)] == p_ and mates and not any(_w(x)[:len(p_)] == p_ for x in mates) and (m := re.match(r'(?i)^' + r'\W+'.join(p_) + r"\W+(?=[A-Z])(.+)$", t)) and _real(m[1]): t = m[1]
    for _ in range(3):
        if g := genre_tail(t, ser): t, sub = g[0], sub or g[1]; continue
        if x := label_tail(t, ser): t = x; continue
        break
    h_, r_ = split_(t)
    if hc and r_ and _real(h_) and not is_ser(h_):
        k = _left(r_, ser)
        # 'Tales From The Sun Eater Universe' / 'How Power and Politics in Space Will Change Our World': Hardcover has the same two parts, the second one describes the book
        if _same(hc, t) and (k and k[1] and k[0] and set(k[0]) <= {'tales', 'stories', 'from', 'universe', 'world', 'set', 'novella', 'prequel', 'short'} or re.match(r'(?i)(?:how|why|what)\s+(?:\S+\s+){3,}', r_)): t, sub = h_, sub or r_
    if folder and hc:
        m = re.match(r'^(.+?)\s*(?::|\s[-–])\s+(.+)$', t)
        if m and _same(m[1], folder) and (_same(hc, folder) or _same(split_(hc)[0], folder)) and re.match(r'(?i)(?:an?|how|why|the)\s', m[2]) and not re.search(r'\d', m[2]) and (not is_ser(folder) or {q for n, q in ser if _same(n, folder)} == {'1'}) and not _same(hc, t): t, sub = m[1], sub or m[2]  # 'Mythos: A Retelling of the Myths of Ancient Greece'
        if _same(folder, hc) and len(_w(t)) > 1 and re.match(r'(?i)^(?:an?|the)\s', folder) and _w(folder)[1:] == _w(t): t = folder  # 'Promised Land'
    if others >= 2 and folder and _real(folder):
        for n, _ in ser:
            if not Q.franchise_series692(n) and _w(t) == _w(n) + _w(folder) and not is_ser(folder) and folder[:1].isupper(): t = folder  # 'Drachenelfen Die letzten Eiskrieger' in '04 - Die letzten Eiskrieger'
    if hc and is_ser(t) and _real(hc) and not is_ser(hc) and hc_series and ': ' not in hc:
        # 'The Dragon's Blade' #3: file and folder hold only the series; the Hardcover book of this author counts as the same volume of the same series
        for n, q in ser:
            if q not in ('', '0', '1') and _skey(n) == _skey(t) and _skey(hc_series[0]) == _skey(n) and _num(str(hc_series[1]).split('.0')[0]) == q: t = hc; break
    return (t, sub) if t != t0 and t else None


def _skey(n): return [w for w in _w(n) if w not in ('the', 'series', 'saga')]


# ------------------------------------------------------------------------------------------------ F1323 / F1324: series of a book beside its other volumes
def _q(x):
    x = re.sub(r'^0+(?=\d)', '', str(x or '').strip()); return re.sub(r'\.0+$', '', x)


def _f(x): return float(x) if re.fullmatch(r'\d+(?:\.\d+)?', _q(x)) else None


def series_plan(rows, umbrella=lambda n: False, clean=lambda n: n):
    """F1323 / F1324: what the other volumes in the library prove about a book's series. rows: one dict per book of both libraries: k (key), t (folded title; the same title
    or the same 'series folder / number' = one work in two editions), au (author
    surnames), la (language or ''), ser [(name, number)], dir (series folder 'author/series', '' = none), no (its 'NN - '), rg (its 'A-B - '), fs (name of that folder), fix (may be changed),
    raw (its own first run is not over: it can speak against a change, never for one). clean: a series name without shop words.
    F1323 (raw-import bench 2026-12-24) one series under two names: 'Mickey Haller' #2 beside 'Lincoln Lawyer' #2, 'Lightbringer Saga' #2 beside 'Licht-Saga' #2 on the German book - the name no
    other volume carries goes; 'Pern Pass 3' #3 in 'Pern/19', 'Realist Hero' in the folder of 'How a Realist Hero Rebuilt the Kingdom' - every other volume of the folder has the series, the number is the folder's.
    F1324 the wider series every other volume of the book's own one carries ('The Fall of Shannara' #2 -> 'Shannara (Chronological Order)' #28), its number by the one distance all others show.
    -> {key: (new series, reason)}"""
    out, carry, dirs, up, all_au = {}, {}, {}, {}, {}

    def root(x):
        while up.setdefault(x, x) != x: x = up[x]
        return x
    for r in rows:
        ids = [('t', r['t'], a) for a in r['au']] + ([('d', r['dir'], _q(r['no']))] if r['dir'] and r['no'] else []) or [('k', r['k'])]
        for i in ids[1:]: up[root(i)] = root(ids[0])
        r['w'] = ids[0]
    for r in rows: r['w'] = root(r['w'])
    for r in rows:
        for n, q in r['ser']: carry.setdefault(n.lower(), {}).setdefault(r['w'], []).append((r, _q(q))); all_au.setdefault(n.lower(), set()).update(r['au'])
        if r['dir']: dirs.setdefault(r['dir'], {}).setdefault(r['w'], []).append(r)
    names_ = lambda r: {n.lower() for n, _ in r['ser']}
    others = lambda n, r: {w: v for w, v in (carry.get(n.lower()) or {}).items() if w != r['w'] and any(x['au'] & r['au'] for x, _ in v)}
    lang_ = lambda a, b: not a['la'] or not b['la'] or a['la'] == b['la']
    ripe = lambda d: {w for w, v in d.items() if any(not (x[0] if isinstance(x, tuple) else x).get('raw') for x in v)}  # works that may prove something
    near = lambda d, r: {w for w in ripe(d) if any(lang_(x[0] if isinstance(x, tuple) else x, r) for x in d[w])}  # ... in the book's own language: a German e-book gets no name only English books carry
    held = lambda n, q, r: any(q_ == q and lang_(x, r) for v in others(n, r).values() for x, q_ in v)
    key = lambda n: [w for w in _w(re.sub(r'\s*\([^()]*\)\s*$', '', n)) if w not in _ART and w not in ('series', 'saga', 'reihe', 'light', 'novel')]
    inside = lambda a, b: bool(a and b) and len(''.join(a)) >= 4 and (set(a) <= set(b) or set(b) <= set(a) and len(''.join(b)) >= 4)
    for r in rows:
        ser, why = [(n, str(q or '')) for n, q in r['ser']], []
        if not r['fix'] or not ser or not r['au'] or any(umbrella(n) for n, _ in ser): continue
        mates = {w: v for w, v in (dirs.get(r['dir']) or {}).items() if w != r['w'] and any(x['au'] & r['au'] for x in v)} if r['dir'] else {}
        # '1-3 - His Dark Materials' (ABS and Hardcover's position: #1): the omnibus holds the volumes its folder names, all 23 of the library have it that way
        if r.get('rg'):
            lo = r['rg'].split('-')[0]; i = [i for i, (n, q) in enumerate(ser) if _q(q) in ('', lo) and key(n) and key(n) == key(r['fs'])]
            if len(i) == 1: ser[i[0]] = (ser[i[0]][0], r['rg']); why.append(f"'{ser[i[0]][0]}' #{r['rg']} (the folder's volumes)")
        # 'A Jack Ryan Novel' #27 by a new author of the line: the library's 'Jack Ryan' (several authors), the number is free
        for i, (n, q) in enumerate(ser):
            c = str(clean(n) or ''); v = {w: b for w, b in (carry.get(c.lower()) or {}).items() if w != r['w']}
            if c.lower() == n.lower() or not _q(q) or c.lower() in names_(r) or len(near(v, r)) < 2 or len(carry.get(n.lower()) or {}) > 1 \
                    or not (all_au[c.lower()] & r['au'] or not set.intersection(*(set().union(*(x['au'] for x, _ in b)) for b in v.values())) or len(all_au[c.lower()]) >= 4) \
                    or any(q_ == _q(q) for b in v.values() for _, q_ in b): continue
            ser[i] = (next(x for b in v.values() for y, _ in b for x, _ in y['ser'] if x.lower() == c.lower()), q); why.append(f"'{n}' -> '{ser[i][0]}' (the library's name)")
        # two names, one number
        for x, qx in list(ser):
            for y, qy in ser:
                if x == y or not _q(qx) or _q(qx) != _q(qy) or (x, qx) not in ser: continue
                oy, ox = others(y, r), others(x, r); q = _q(qx)
                if len(near(oy, r)) < 2 or any(x.lower() in names_(b) for v in oy.values() for b, _ in v): continue
                foreign = ox and r['la'] and all(b['la'] and b['la'] != r['la'] for v in ox.values() for b, _ in v) and key(y) == key(r['fs'])
                if ox and not foreign: continue
                before = q.isdigit() and int(q) >= 2 and any(q_ == str(int(q) - 1) for v in oy.values() for _, q_ in v)  # a series of its own would have its number 1 among them
                if before or inside(key(x), key(y)): ser.remove((x, qx)); why.append(f"'{x}' is '{y}' under another name"); break
        # every other volume of the folder has a series this book lacks, and the book's own one is on no other book
        if len(near(mates, r)) >= 2 and r['no'] and _f(r['no']) is not None:
            all_ = set.intersection(*(set.intersection(*(names_(b) for b in v)) for v in mates.values())) - {n.lower() for n, _ in ser}
            cand = [y for y in all_ if not umbrella(y)]
            y = cand[0] if len(cand) == 1 else next((c for c in cand if key(c) == key(r['fs'])), None)
            # the folder's number is the number of that series on the others
            if y and all(any(n.lower() == y and _q(q) == _q(b['no']) for n, q in b['ser']) for v in mates.values() for b in v if b['no']) and not held(y, _q(r['no']), r):
                y_ = next(n for v in mates.values() for b in v for n, _ in b['ser'] if n.lower() == y); alone = [(n, q) for n, q in ser if not others(n, r) and inside(key(n), key(y_))]
                if len(alone) == 1:
                    (n, q), = alone; i = ser.index((n, q)); sub_ = ':' in n and _q(q) != _q(r['no'])
                    ser[i:i + 1] = [(y_, _q(r['no']))] + ([(n, q)] if sub_ else []); why.append(f"'{n}' -> '{y_}' #{_q(r['no'])} (every other volume of the folder)")
        # the wider series
        for s, qs in list(ser):
            os_ = others(s, r); k = _f(qs)
            if k is None or not near(os_, r): continue
            for u in sorted(set.intersection(*(set.intersection(*(names_(b) for b, _ in v)) for v in os_.values())) - {s.lower()}):
                have = next((i for i, (n, _) in enumerate(ser) if n.lower() == u), None)
                if have is not None and _q(ser[have][1]) or umbrella(u): continue
                name = next(n for v in os_.values() for b, _ in v for n, _ in b['ser'] if n.lower() == u)
                if [w for w in _w(name) if w not in _ART] == [w for w in _w(s) if w not in _ART]: continue  # "Captive's War" / "The Captive's War": one series, no second entry
                ou = others(name, r)
                pairs = {(_f(q), _f(next(q2 for n2, q2 in b['ser'] if n2.lower() == u))) for v in os_.values() for b, q in v}
                if not (ripe(ou) - set(os_)) or any(None in p for p in pairs): continue  # the wider one has volumes outside the own series, every volume its number
                if k >= 1: pairs = {p for p in pairs if p[0]}  # a prequel #0 stands elsewhere: 'First King of Shannara' is #0 and #9, the trilogy #1 - #3 is #11 - #13
                d = {b - a for a, b in pairs}
                if len(d) != 1 or not pairs or len(ripe(os_)) < 2 and not (d == {0.0} and set(key(name)) & set(key(s))): continue
                if (k != int(k) or k < 1) and d != {0.0}: continue  # 'First King of Shannara' (#0) is no #10; 'The Inheritance' (Rain Wild #0.5): where a story stands in the wider count nobody has said
                n_ = k + next(iter(d)); a_ = min((a for a, _ in pairs), key=lambda a: abs(a - k)); lo, hi = sorted((k, a_))
                if n_ <= 0 or abs(k - a_) > 1 and any(float(i) not in {a for a, _ in pairs} for i in range(int(lo) + 1, int(hi + 0.999))): continue
                # a volume of another line between this one and the nearest known one: the distance does not hold here (Discworld)
                if any(q2 is not None and min(n_, n_ + a_ - k) <= q2 <= max(n_, n_ + a_ - k) and s.lower() not in names_(b) for v in ou.values() for b, qq in v for q2 in [_f(qq)]): continue
                no = f'{n_:g}'
                if held(name, no, r): continue
                if have is None: ser.append((name, no))
                else: ser[have] = (ser[have][0], no)
                why.append(f"+ '{name}' #{no} (every other volume of '{s}')")
        if why and ser and sorted((n, _q(q)) for n, q in ser) != sorted((n, _q(q)) for n, q in r['ser']): out[r['k']] = (ser, '; '.join(why))
    return out


def row(key, title, authors, language, series, path, fix, mod=None, raw=False):
    """One book for series_plan; path: with the author folder ('.../ebooks/Author/Series/NN - Title' or relPath)."""
    p = [x for x in str(path or '').replace('\\', '/').split('/') if x]; r_ = next((i for i, x in enumerate(p) if x in ('audiobooks', 'non_fiction_audiobooks', 'ebooks', 'non_fiction_books', 'manga')), -1); p = p[r_ + 1:]
    m = re.match(r'^(\d+(?:\.\d+)?)\s+-\s+', p[-1]) if p else None; g = re.match(r'^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\s+-\s+', p[-1]) if len(p) >= 3 else None; la = (mod or A).map_language(language) if language and (mod or A) else language
    return {'k': key, 't': ' '.join(_w(title)), 'au': {(_w(a) or [''])[-1] for a in authors or []} - {''}, 'la': str(la or '').lower(), 'ser': [(str(n), str(q or '')) for n, q in series if n],
            'dir': '/'.join(p[:-1]).lower() if len(p) >= 3 else '', 'fs': p[-2] if len(p) >= 3 else '', 'no': m[1] if m else '', 'rg': f'{_q(g[1])}-{_q(g[2])}' if g and float(g[1]) < float(g[2]) else '', 'fix': fix, 'raw': raw}
