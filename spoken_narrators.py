"""F957 (2026-12-23, 16 audiobooks without a narrator, no source names one): the import chain listens to the first and last 150 s of such a book and writes its transcript
to spoken_narrators.json {ABS item id: {abs_id, path, title, date, language, intro, credits, heard}}. run() writes a heard name only when it is proven as a narrator's:
  1. the credit is this book's own: 'read by ...' behind its title or 'this book' with nothing unknown in between (plain()), no advertisement, nobody else reading
     along ('and a full cast', 'and others', a name the recogniser did not mark) (credits())
  2. the name is one of the narrators of the library or of Audible's stored answers (pick()); a small hearing mistake counts when exactly one of them fits and stands on a
     book of the same series / author - otherwise Audible's catalogue is asked once by narrator (ask(), MAX_ASK names per run, the answer is kept for good) whether somebody
     really has the heard name; without a common book a mistake counts only in a name of three parts or beside a proven fellow reader
Anything else: nothing is written, the book stays without narrator. What was written stands in spoken957.json: guard() keeps the other passes from changing it (only Audible's
own list may), FILLED_NARR and mark() keep it from proving Audible's recording. Journal source: SOURCE."""
import collections, difflib, json, logging, os, re

FILE, STATE_FILE, SOURCE = 'spoken_narrators.json', 'spoken957.json', 'spoken_narrator957'
MAX_ASK = 3
SET = {}  # {library_item: {'t': title, 'n': [narrators], 'm': minutes of the audio}} - what this rule wrote
ASKED = {}  # {heard name (key): {'q': as heard, 'p': [[narrator, [authors]]]}} - Audible's answers, for good

RE_CREDIT = re.compile(r'(?i)\b(?:(?:read|red|narrated|performed)(?:\s+(?:for|to)\s+you)?\s+by|(?:gelesen|gesprochen|vorgetragen)\s+vo[nm])\s+')
RE_AUTHOR = re.compile(r"(?i)(?:the\s+|der\s+|dem\s+)?(?:author|autor(?:in)?)\b(?!\s*(?:of|von|des|der)\b|['’]s)")
RE_JOIN = re.compile(r'(?i)\s*(?:,\s*(?:and|und|&)?|and\b|und\b|&|\+)\s*')
RE_MORE = re.compile(r"[A-ZÄÖÜ][\w.'’-]*\s+[A-ZÄÖÜ]")
RE_LIST = re.compile(r"(?:[A-ZÄÖÜ][\w.'’-]*\s+){1,3}[A-ZÄÖÜ][\w'’-]*(?:,\s*(?:[A-ZÄÖÜ][\w.'’-]*\s+){1,3}[A-ZÄÖÜ][\w'’-]*)*,?\s+(?:and|und|&)\s+[A-ZÄÖÜ][\w.'’-]*\s+[A-ZÄÖÜ]")
RE_AD = re.compile(r"(?i)\b(?:available|coming\s+(?:soon|next)|also\s+(?:by|from|read|listen)|look\s+for|other\s+(?:titles|books|audio ?books|great)|next\s+(?:book|volume|title|instal\w+|audio ?book)"
                   r"|if\s+you(?:['’]ve)?\s+(?:have\s+)?(?:enjoyed|liked)|you\s+(?:may|might|can)\s+also|preview|excerpt|sneak\s+peek|check\s+out|don['’]?t\s+miss|be\s+sure|sequel|continues\s+(?:in|with)"
                   r"|listen\s+to|auch\s+(?:als|bei|von)|ebenfalls|weitere\w*|demnächst|erschein\w+|erschienen|erhältlich|im\s+handel|[lh]\w*probe|(?:lesen|hören)\s+sie|nächste\w*\s+(?:band|teil|buch|folge)|fortsetzung|empfehl\w+)\b")
RE_OPENING = re.compile(r'(?i)\b(?:this\s+(?:(?:un)?abridged\s+)?(?:audio ?)?(?:book|program(?:me)?|recording|reading)|diese[rs]?\s+(?:hörbuch|buch|lesung|aufnahme))\b')
# in front of the title in its sentence: nothing, or one of these ('Children of Dune', 'from the author of Carrie', 'I am Legend' are other books)
RE_LEAD = re.compile(r"(?i)(?:^|\b(?:presents?|presenting|präsentier(?:t|en)|(?:end|production|recording|reading|presentation|performance|conclusion|edition)\s+of|(?:ende|lesung|hörbuchs?)\s+(?:von|des|der)|heard"
                     r"|listen(?:ing|ed)\s+to|(?:this|that)(?:\s+is|['’]s|\s+was|\s+has\s+been)|(?:sie\s+)?hör(?:en|ten)(?:\s+sie)?|das\s+(?:war|ist)))\W*(?:the|das|die|der)?\W*$")
# between the title and the credit stands nothing but this (plain())
RE_FILL = re.compile(r"(?i)[\s.,;:–—-]+|(?:and|und|is|was|wird|wurde|has\s+been|this|the|an?|eine?|novel(?:la)?|roman|thriller|audio ?book|book|recording|reading|program(?:me)?|(?:un)?abridged|lesung|hörbuch|(?:un)?gekürzte?"
                     r"|bearbeitet|adapted|abridged|directed|produced|dramati[sz]ed)\b")
RE_WRITER = re.compile(r"(?i)(?:(?:written|geschrieben)\s+)?(?:by|von)\s+([^.,;:!?]+)")
RE_CREW = re.compile(r"(?i)(?:text\s+|cover\s+)?(?:(?:illustrated|translated|adapted|edited|abridged|directed|produced|published|dramati[sz]ed|illustriert|übersetzt|bearbeitet)(?:\s+(?:and|und)\s+\w+)?\s+(?:by|von)\s+[^.,;:!?]+|copyright\b[^.]*)")
RE_VOLUME = re.compile(r"(?i)\b(?:book|volume|vol|band|teil|part|number|episode)\b\.?\s+\w+")
RE_SAYS = re.compile(r"(?i)(?:^\s*(?:is|was|has\s+been|wird|wurde)|\bit(?:['’]s|\s+is|\s+was|\s+has\s+been))\s*$")
# behind the names: somebody else reads, too, or the name goes on ('Grace Hall Miller')
RE_CAST = re.compile(r"(?i)[\s,.]*(?:(?:(?:and|und|with|mit)(?!\s+(?:produ|direct|publish|record|edit|is\b|was\b|musi))|&|as|als|sowie|plus|featuring|feat|among|unter|u\.\s*a\b|et\s+al)(?!\w)|(?:a\s+)?full\s+cast\b|others\b|andere\w*\b|(?:also\s+)?(?:read|narrated|performed|gelesen|gesprochen)\s+(?:by|von)\b)")
RE_ON = re.compile(r"-\w|\s+(?-i:[A-ZÄÖÜ])")
RE_CREWNAME = re.compile(r"(?i)(?:regie|musik|produ\w+|direct\w*|record\w*|copyright|redaktion|ton|music|übersetz\w*|translat\w*|audible|audio\w*|penguin|random|hörbuch\w*|der|die|das|in|for|the|this|chapter|kapitel|erste\w*|part|teil)\b")
RE_SELF = re.compile(r'(?i)\bthis\s+is\s+the\s+author,?\s+')
RE_BYE = re.compile(r"(?i)\bthis\s+is\s+((?:\w+\.?\s+){0,3}\w+)\.\s+(?:i|we)\s+hope\s+you(?:['’]ve|\s+have)?\s+enjoyed\b")
NUMBER = {w: str(i % 12 + 1) for i, w in enumerate('one two three four five six seven eight nine ten eleven twelve eins zwei drei vier funf sechs sieben acht neun zehn elf zwolf'.split())}
STOP = {'the', 'and', 'der', 'die', 'das', 'und', 'von', 'des', 'for', 'with', 'ein', 'eine', 'vol', 'volume', 'book', 'band'}


def ratio(a, b): return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def sound(A, w):
    """How a word of a name sounds, roughly: its consonants without their spelling ('Redding' / 'Reading', 'Talbach' / 'Thalbach', 'Named' / 'Németh')."""
    s = re.sub(r'[^a-z]', '', A.fold_accents_s(w).lower())
    for a, b in (('sch', '$'), ('sh', '$'), ('ph', 'f'), ('th', 't'), ('ck', 'k'), ('ch', 'k'), ('x', 'ks')): s = s.replace(a, b)
    s = s.translate(str.maketrans('cqgdbvwz', 'kkktpffs')); s = ('0' if s[:1] in tuple('aeiou') else '') + re.sub(r'[aeiouyjh]', '', s)
    return re.sub(r'(.)\1+', r'\1', s)


def parts(A, n): return [x for w in re.split(r'[\s-]+', A.fold_accents_s(n or '').lower()) if (x := re.sub(r'[^a-z]', '', w))]


def misheard(A, heard, name):
    """The same name with one part misheard: every other part to the letter; that part has five letters or more, sounds the same and is one letter off - of three parts
    or more a rough likeness is enough. The end of a first name decides ('Christian' / 'Christina')."""
    from abs_series import one_slip909
    a, b = parts(A, heard), parts(A, name); off = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(a) != len(b) or len(a) < 2 or len(off) != 1: return False
    x, y = a[off[0]], b[off[0]]
    if min(len(x), len(y)) < 5 or x[0] != y[0] or sound(A, x) != sound(A, y) or off[0] == 0 and x[-1] != y[-1]: return False
    return one_slip909(x, y) or len(a) >= 3 and ratio(x, y) >= 0.5


def words(A, s): return [NUMBER.get(x, x) for w in str(s or '').split() if (x := re.sub(r'[^a-z0-9]', '', A.fold_accents_s(w).lower()))]


def title_forms(A, title, series):
    """The title and its last part without the series ('Merle. Das Gläserne Wort' -> 'Das Gläserne Wort')."""
    out, own = [words(A, title)], {''.join(words(A, s)) for s in series}
    p = [x for x in re.split(r'[.:–—]\s+|\s+-\s+', str(title or '')) if x.strip()]
    if len(p) > 1 and len(w := words(A, p[-1])) >= 2 and not {'vol', 'volume', 'book', 'band', 'teil', 'part'} & {w[0]} and ''.join(w) not in own: out.append(w)
    return [w for w in out if w]


def find_title(A, forms, text):
    """[(start, end)] where the recogniser wrote this title ('Das Glesene Wort', 'White Goldweilder'). Every longer word has to be there, a number exactly."""
    tok = [(m.start(), m.start() + len(re.sub(r'\W+$', '', m[0])), w) for m in re.finditer(r'\S+', text) if (w := ''.join(words(A, m[0])))]; out = []
    for f in forms:
        hits = []; t = ''.join(f); big = [w for w in f if len(w) >= 4 and w not in STOP]; dig = sorted(w for w in f if w.isdigit())
        for i in range(len(tok)):
            best = (0, None)
            for n in {max(1, len(f) - 1), len(f), len(f) + 1}:
                g = tok[i:i + n]; s = ''.join(x[2] for x in g)
                if len(g) < n or sorted(x[2] for x in g if x[2].isdigit()) != dig: continue
                r = ratio(s, t)
                if len(t) < 5: ok = s == t and text[g[0][0]].isupper()
                else: ok = r >= 0.9 or r >= 0.75 and big and all(any(ratio(w, x[2]) >= 0.75 for x in g) for w in big)
                if ok and r > best[0]: best = (r, (g[0][0], g[-1][1]))
            if best[1]: hits.append(best)
        own = []
        for _, x in sorted(hits, key=lambda h: (-h[0], h[1])):  # the best of those that overlap: 'Second Foundation' only holds 'Foundation'
            if not any(x[0] < b and a < x[1] for a, b in own): own.append(x)
        out += own
    return out


def plain(A, gap, authors, volumes):
    """Between the title and the credit stands only what belongs to this book: a subtitle before the author, the author, other roles, 'this audiobook is'.
    Anything unknown ('and The Shining', 'Chapter one', 'introduction', 'not') makes the credit doubtful. volumes: 'Book Two' may stand there."""
    au = [p for a in authors for p in parts(A, a)]; wrote = comma = False; gap = re.sub(r'\b([A-Z])\.', r'\1', gap)
    if not volumes and RE_VOLUME.search(gap): return False
    def writer(m):
        w = parts(A, m[1]); w = w[:-1] if w and w[-1] in ('and', 'und', 'is', 'was') else w; w = [x for x in w if len(authors) < 2 or x not in ('and', 'und')]
        like = [any(ratio(p, x) >= 0.6 for p in au) for x in w]
        return any(like) and not {'and', 'und', 'the', 'der', 'die', 'das'} & set(w) and (len(w) <= len(au) or all(k or len(x) == 1 for k, x in zip(like, w)))
    while gap:
        if not wrote and (m := RE_WRITER.match(gap)):
            if not writer(m): return False
            wrote = True
        elif not (m := RE_CREW.match(gap)):  # the subtitle: only behind a comma and in front of the author
            m = re.match(r"(?!(?:and|und)\b)[^.!?]*?[\s,](?=(?:(?:written|geschrieben)\s+)?(?:by|von)\s)", gap) if comma and not wrote else None
            if not (m and (n := RE_WRITER.match(gap[m.end():])) and writer(n)) and not (m := RE_FILL.match(gap)): return False
        comma = bool(re.fullmatch(r'[\s,;:–—-]*[,;:–—-][\s,;:–—-]*', m[0])); gap = gap[m.end():]
    return True


def own_credit(A, text, m, rest, forms, authors, series, intro):
    """The credit at m (rest = the text behind its names) speaks of this book: its title - or 'this book' in a text that names the title - stands before it, nothing else in between."""
    at = m.start(); found = find_title(A, forms, text)
    if not found or RE_AD.search(text[max(0, at - 400):at]) or RE_AD.search(re.match(r'[^.]{0,80}', text[m.end():])[0]): return False
    au = {p for a in authors for p in parts(A, a)}
    def lead(s):
        before = re.split(r'[.!?:]\s+', text[max(0, s - 150):s])[-1]
        return bool(RE_LEAD.search(before)) or all(any(ratio(p, w) >= 0.8 for p in au) for w in parts(A, re.sub(r"['’]s\b", '', before)))  # 'Stephen King's Carrie'
    own = {''.join(words(A, x)) for x in series}; volumes = bool(own) and all(''.join(f) not in own for f in forms)  # 'Overlord, Volume 4' is not 'Overlord'
    if any(at - 300 <= e <= at and lead(s) and not (e - s < 5 and re.match(r'\s+(?:is|was|has)\b', text[e:])) and plain(A, text[e:at], authors, volumes) for s, e in found): return True  # 'It was read by'
    o = [x.end() for x in RE_OPENING.finditer(text, max(0, at - 160), at)]
    # 'This book contains 12 chapters. It's 6,058 minutes long, and it's read by ...': no other name or title in it
    if o and RE_SAYS.search(gap := text[o[-1]:at]) and not re.search(r'[^\s.!?]\s+[A-ZÄÖÜ]', gap): return True
    after = len(text) - len(rest); after += len(re.match(r'[\s.,]*', rest)[0])
    return intro and not text[:at].strip(' .,') and any(s == after for s, _ in found)  # 'Read by X. The One Tree, by ...'


def credits(A, e, title, authors, series):
    """The narrator lists the transcript names for this very book: [[heard name or None for the author]]; None = doubtful (a name of a list is missing)."""
    heard = sorted({' '.join(h.split()) for h in e['heard'] if isinstance(h, str) and h.strip()}, key=len, reverse=True); forms = title_forms(A, title, series); out = []
    for f in ('intro', 'credits'):
        text = ' '.join(e[f].split())
        for m in RE_CREDIT.finditer(text):
            rest, names, joined = text[m.end():], [], ''
            while True:
                h = next((h for h in heard if rest.lower().startswith(h.lower()) and not rest[len(h):len(h) + 1].isalnum()), None); a = None if h else RE_AUTHOR.match(rest)
                if not h and not a: break
                names.append(h); rest = rest[len(h) if h else a.end():]; joined = ''
                if not (j := RE_JOIN.match(rest)): break
                joined, rest = j[0], rest[j.end():]
            if not names or not own_credit(A, text, m, rest, forms, authors, series, f == 'intro'): continue
            if joined and (RE_LIST.match(rest) or RE_MORE.match(rest) and (joined.strip() != ',' or not RE_CREWNAME.match(rest))): return None
            if RE_CAST.match(joined + rest) or not joined and RE_ON.match(rest) and not RE_CREWNAME.match(rest.strip()): return None  # 'and a full cast', 'and others', 'as Billy'
            if names not in out: out.append(names)
    if not out and len(authors) == 1 and (a := parts(A, authors[0])) and len(a) >= 2:
        # 'The Coming Wave': 'This is the author, Mustafa ...' behind the title and 'This is ... We hope you have enjoyed' at the end: he reads all of it himself
        text = ' '.join(e['intro'].split()); m = RE_SELF.search(text); bye = RE_BYE.search(' '.join(e['credits'].split()))
        if m and m.start() < 400 and bye and parts(A, (text[m.end():].split() or [''])[0]) == a[:1] and len(sound(A, a[-1])) >= 3 and sound(A, a[-1]) in sound(A, bye[1].split()[-1]) \
                and any(x <= m.start() for _, x in find_title(A, forms, text)): out.append([None])
    return out


def person(A, n, publisher=None):
    from abs_series import narr_label651
    return isinstance(n, str) and 2 <= len(parts(A, n)) <= 5 and not re.search(r'\d', n) and A.name_key(n) not in A.NARR_PLACEHOLDERS and not (publisher and narr_label651(n, publisher))


def known(A, E, rows):
    """The proven narrators: of the library's audiobooks (rows) and of Audible's stored answers. -> {key: {'n': Counter of spellings, 'aud': bool, 's': series, 'a': authors, 'p': publishers}}"""
    from abs_series import is_role_credit, narr_role650, role_base, umbrella_series692
    out = {}; k_ = A.name_key; L = lambda v: [x for x in v or [] if isinstance(x, str)] if isinstance(v, (list, tuple)) else []
    def add(n, aud, s, a, p):
        n = ' '.join(narr_role650(role_base(n) if is_role_credit(n) else n).split())
        if not person(A, n) or not (k := k_(n)): return
        r = out.setdefault(k, {'n': collections.Counter(), 'aud': False, 's': set(), 'a': set(), 'p': set()})
        r['n'][n] += 1; r['aud'] |= aud; r['s'] |= s; r['a'] |= a; r['p'] |= p
    ser = {}
    for k, m, series in rows:
        ser[k] = s = {E.series_key732(n) for n in series if not umbrella_series692(n)} - {''}
        for n in str(m.get('narratorName') or '').split(', '): add(n, False, s, {k_(a) for a in E.author_list732(m.get('authorName'))}, {E.fold(m.get('publisher'))} - {''})
    for k, x in list((A.SOURCE_STATE or {}).items()):
        a = x.get('aud') if isinstance(x, dict) else None
        if not isinstance(a, dict): continue
        for n in L(a.get('narrators_raw')): add(n, True, ser.get(k, set()), {k_(role_base(b)) for b in L(a.get('authors_raw'))} - {''}, set())
    return out


def pick(A, heard, book, pool, asked=None, beside=()):
    """The proven narrator behind a heard name -> spelling, '' = nobody, None = Audible has to be asked first. book: {'s', 'a', 'p'} keys; asked: its answer for this name;
    beside: the answers for the other names of the same list (Nina Petri's products name Katharina Thalbach)."""
    from abs_series import best_spelling790
    pool = dict(pool); k = A.name_key(heard)
    for n, au in [*((asked or {}).get('p') or ()), *beside]:
        if not person(A, n): continue
        r = pool.get(A.name_key(n)) or {'n': collections.Counter(), 's': set(), 'a': set(), 'p': set()}
        pool[A.name_key(n)] = {**r, 'n': r['n'] + collections.Counter([n]), 'aud': True, 'a': r['a'] | {A.name_key(x) for x in au}}
    fits = [x for x in pool if x != k and misheard(A, heard, next(iter(pool[x]['n'])))]; spell = lambda x: best_spelling790(dict(pool[x]['n']))
    # one book's file tag alone ('Kate Redding') proves nothing beside a narrator of many books who sounds like that
    if k in pool and (pool[k]['aud'] or not any(sum(pool[x]['n'].values()) >= 10 * sum(pool[k]['n'].values()) for x in fits)): return spell(k)
    read_with = {A.name_key(n) for n, _ in beside}
    for f in 'sap':
        if len(near := [x for x in fits if pool[x][f] & book[f]]) == 1 and (f != 'p' or asked is not None): return spell(near[0])
        if near: fits = near
    return None if asked is None else spell(fits[0]) if len(fits) == 1 and (len(parts(A, heard)) > 2 or fits[0] in read_with) else ''  # 'David Miller' of an old tape is not the 'David Müller' of the library


def ask(A, name, language, beside=()):
    """One question to Audible's catalogue: products with this narrator. -> {'q', 'p': [[narrator, [authors]]]}; None = no answer (never a 'no')"""
    host = A.AUDIBLE_API_HOSTS['www.audible.de' if A.map_language(str(language or '')) == 'German' else 'www.audible.com']; A.throttle('audible_api', host)
    try:
        r = A.requests.get(f"https://{host}/1.0/catalog/products", params={'narrator': name, 'num_results': 20, 'response_groups': 'product_attrs,contributors'},
                           headers={'User-Agent': A.FIXED_USER_AGENT, 'Accept': 'application/json'}, timeout=15)
        prods = r.json().get('products') if r.status_code == 200 else None
    except (A.requests.RequestException, ValueError, AttributeError): return None
    if not isinstance(prods, list): return None
    out = {}; N = lambda v: [x['name'] for x in v or [] if isinstance(x, dict) and isinstance(x.get('name'), str)]
    for p in prods:
        for n in N(p.get('narrators')) if isinstance(p, dict) else ():
            if any(A.name_key(n) == A.name_key(h) or misheard(A, h, n) for h in (name, *beside)): out.setdefault(n, set()).update(N(p.get('authors')))
    return {'q': name, 'p': [[n, sorted(a)] for n, a in sorted(out.items())]}


def narrators(A, lists, authors, book, pool):
    """The narrators behind the lists of one transcript -> (names or None, [heard names Audible has to be asked about])."""
    beside = lambda L, h: [p for x in L if x and x != h for p in (ASKED.get(A.name_key(x)) or {}).get('p') or ()]
    got = [[(h, authors[0] if h is None and len(authors) == 1 else '' if h is None else next((a for a in authors if A.name_key(a) == A.name_key(h)), None)
             or pick(A, h, book, pool, ASKED.get(A.name_key(h)), beside(L, h))) for h in L] for L in lists]
    sure = [L for L in got if all(n for _, n in L)]; keys = lambda L: {A.name_key(n) for _, n in L}
    # the same list once more, a name written otherwise by the recogniser: the proven one counts
    alike = lambda L, S: len(L) == len(S) and all(n and A.name_key(n) == A.name_key(m) or h and g and ratio(''.join(parts(A, h)), ''.join(parts(A, g))) >= 0.7 for (h, n), (g, m) in zip(L, S))
    todo = [L for L in got if L not in sure and not any(alike(L, S) for S in sure)]
    if todo: return None, [h for L in todo for h, n in L if n is None] if all(n != '' for L in todo for _, n in L) else []
    best = max(sure, key=len, default=None)
    if not best or not all(keys(L) <= keys(best) for L in sure): return None, []
    return list({A.name_key(n): n for _, n in best}.values()), []


def read(A):
    """The chain's file; missing, half written or odd entries = simply not there."""
    try: d = json.load(open(os.path.join(A.SCRIPT_DIR, FILE), encoding='utf-8'))
    except (OSError, ValueError, RecursionError): return {}
    ok = lambda i, e: isinstance(e, dict) and all(isinstance(e.get(f), str) for f in ('path', 'intro', 'credits')) and e['path'] and isinstance(e.get('heard'), list) and e.get('abs_id', i) == i
    return {i: e for i, e in d.items() if ok(i, e)} if isinstance(d, dict) else {}


def load(A):
    SET.clear(); ASKED.clear(); d = A.rw_json(os.path.join(A.SCRIPT_DIR, STATE_FILE), track=False); d = d if isinstance(d, dict) else {}; S = lambda L: isinstance(L, list) and all(isinstance(x, str) for x in L)
    f = lambda x: x.items() if isinstance(x, dict) else ()
    SET.update({k: e for k, e in f(d.get('set')) if isinstance(e, dict) and isinstance(e.get('t'), str) and S(e.get('n')) and isinstance(e.get('m', 0), (int, float))})
    ASKED.update({k: e for k, e in f(d.get('asked')) if isinstance(e, dict) and isinstance(e.get('p'), list) and all(isinstance(x, list) and len(x) == 2 and isinstance(x[0], str) and S(x[1]) for x in e['p'])})
    A.FILLED_NARR.update(SET)


class Heard(list):
    """The narrators this rule wrote, marked for the book step (mark()): no proof there that Audible's product is this recording (same_recording)."""


def ours(A, key, meta, title=None):
    """The entry still holds what this rule wrote: this narrator, this book (its title may have been cleaned), an audio file of the same length."""
    e = SET.get(key); k = lambda L: {A.name_key(x) for x in L or [] if isinstance(x, str)} - {''}
    if not e or k(meta.get('narrators')) != k(e['n']) or not A._related846(meta.get('title') or title, e['t']): return False
    now = (A.SOURCE_STATE.get(key) or {}).get('file_min'); return not (e.get('m') and isinstance(now, (int, float)) and abs(now - e['m']) > 2)


def mark(A, key, meta):
    if ours(A, key, meta): meta['narrators'] = Heard(meta['narrators'])


def guard(A, key, up, old, title, source):
    """A narrator from the recording itself stays: only another spelling of it, or people Audible's record of this book names (the steps that write those have checked the
    recording), may replace it. An entry with another book, another file or another narrator now is not ours any more. -> updates"""
    from abs_series import narr_role650, role_base
    k = lambda L: {A.name_key(x) for x in L or [] if isinstance(x, str)} - {''}
    if 'narrators' not in up or not ours(A, key, old, title) or k(up['narrators']) == k(SET[key]['n']): return up
    if up.get('title') and not A._related846(up['title'], SET[key]['t']): return up  # the entry gets the metadata of another book
    aud = (A.SOURCE_STATE.get(key) or {}).get('aud') or {}; names = k(narr_role650(role_base(x)) for x in aud.get('narrators_raw') or [] if isinstance(x, str)) | {'fullcast'}
    if source in ('audible_meta', 'main_fields924') and up['narrators'] and k(up['narrators']) <= names: return up
    return {f: v for f, v in up.items() if f != 'narrators'}


def run(A, only=()):
    """Every run, before the embed. only: the books of a quick run ('<lib>_<item>'). -> number of books written"""
    if A.recorder.RECORD_DIR or A.recorder.REPLAY_DIR: return 0
    ids = {k.partition('_')[2] for k in only or ()}
    todo = {i: e for i, e in read(A).items() if (not only or i in ids) and (e['heard'] or RE_CREDIT.search(e['intro'] + ' ' + e['credits']) or RE_SELF.search(e['intro']))}
    if not todo: return 0
    import ebook_meta as E
    import main_fields as MF
    Q = __import__('abs_series'); E.A = A; A.journal_last('', 'title'); done = asked = 0; stop = not A.USE_AUDIBLE_API or 'audible' in A.SOURCE_DOWN; changed = False
    books = [(l_, it, (it.get('media') or {}).get('metadata') or {}) for l_ in A.LIBRARY_IDS for it in E.items(l_)]
    if not any(it['id'] in todo and not m.get('narratorName') for _, it, m in books): return 0
    ser = lambda l_, m: [n for n, _ in A.split_series_name(m.get('seriesName') or '', E.lib_series_names732(l_)) if n]
    pool = known(A, E, [(f"{l_}_{it['id']}", m, ser(l_, m)) for l_, it, m in books])
    for l_, it, m in books:
        e, k, t = todo.get(it['id']), f"{l_}_{it['id']}", m.get('title')
        if not e or m.get('narratorName') or m.get('narrators') or it.get('path') != e['path'] or MF.held_(A, Q, k, it, 'narrators'): continue
        try:
            authors = E.author_list732(m.get('authorName')); series = ser(l_, m)
            if not (lists := credits(A, e, t, authors, series)): continue
            book = {'s': {E.series_key732(n) for n in series if not Q.umbrella_series692(n)} - {''}, 'a': {A.name_key(a) for a in authors}, 'p': {E.fold(m.get('publisher'))} - {''}}
            if not all(h is None or person(A, h, m.get('publisher')) for L in lists for h in L): continue
            names, open_ = narrators(A, lists, authors, book, pool)
            while open_ and not stop and asked < MAX_ASK:
                h = open_[0]; asked += 1; a = ask(A, h, e.get('language') or m.get('language'), [x for L in lists if h in L for x in L if x and x != h])
                if a is None: stop = True; logging.info(f"   🎙️ '{t}': Audible gave no answer about the narrator '{h}' - next run"); break
                ASKED[A.name_key(h)] = a; changed = True; names, open_ = narrators(A, lists, authors, book, pool)
            if not names:
                logging.info(f"   🎙️ '{t}': the recording names {', '.join(h or 'the author' for L in lists for h in L)} - " + ('Audible is asked in a later run' if open_ else 'no known narrator, nothing written')); continue
            if A.listing_value('narrators', names) in A._UNDONE_VAL.get((k, 'narrators'), ()): continue
            f_ = E.full(it['id']); em = f_['media']['metadata']
            if em.get('narrators') or em.get('title') != t or f_.get('path', it['path']) != e['path'] or MF.held_(A, Q, k, it, 'narrators', f_['media'].get('tags')): continue
            wr = {}
            if A.abs_update(it['id'], k, t, {'narrators': names}, em, SOURCE, written=wr):
                done += 1; logging.info(f"   🎙️ '{t}': narrator {', '.join(names)} (named in the recording)")
                if not A.DRY_RUN: SET[k] = {'t': t, 'n': wr.get('narrators') or names, 'm': round(((it.get('media') or {}).get('duration') or 0) / 60)}; A.FILLED_NARR.add(k); changed = True
        except Exception as x: logging.warning(f"   🎙️ '{t}': narrator from the recording failed ({type(x).__name__}: {x})")
    if changed:  # answers are knowledge: kept in a dry run too. What another process wrote meanwhile stays
        mine = dict(SET), dict(ASKED); load(A); SET.update(mine[0]); ASKED.update(mine[1]); A.rw_json(os.path.join(A.SCRIPT_DIR, STATE_FILE), {'set': SET, 'asked': ASKED})
    return done
