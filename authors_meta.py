"""F773 (user 2026-12-21): a photo and a short biography for the authors in ABS - never of another person.

An ABS author object belongs to ONE library, so a person exists up to four times. Identity comes from the BOOKS, never from a name search:
  - 'product'   the Audible author ID of a verified product of our own book (AUTHOR_LINKS, else Audnexus' record of the book's ASIN);
  - 'hardcover' Hardcover's author behind the surely matched book (HC_CACHE id -> contributions, role author, same name) - it carries
                Hardcover's own bio / picture and the Audible author IDs Hardcover knows;
  - 'twin'      the same person in another library already has the text (its author ID is one of the proven ones, or the text names a book we own).
An author ID ABS already holds is NOT taken as proof: ABS' own 'match' looks for a similar NAME ('Harriet Rix' got Harriet Rubin's ID).
Two people with one name (David Mitchell, novelist / comedian) are told apart per library object; one object with both stays empty.
Only empty fields are filled. A filled one is replaced (or emptied, when nothing proven exists) only when the author ID ABS took it from
provably belongs to somebody with ANOTHER name (James C. Hunter's text on James A. Hunter, Peter May's on Peter Dear).
Everything that stays empty is listed with the reason (author_meta_open.json). All writes: write_author (DRY_RUN, journal, abs_undo).
"""
import hashlib, html, io, json, logging, os, re, time
from collections import Counter, defaultdict

A = E = None  # abs_ratings / ebook_meta, set by run_task
AUDNEXUS_GAP, HC_GAP, WAIT_429 = 1.05, 6.2, 300
RETRY_DAYS = (30, 90)      # an incomplete author is tried again after 30 days, then after 90 more, then only when its books change
CACHE_DAYS = 25            # older answers are asked again (only for authors that are due)
MIN_SIDE, MAX_BIO = 200, 1500
STATE, CACHE, OPEN, BLOCK = 'author_meta_state.json', 'author_meta_cache.json', 'author_meta_open.json', 'author_meta_block.json'
_LAST = {}
PHOTO_WAIT, FAILED = 3, set()  # author objects with a write ABS refused in this run: tried again the next day

RE_NOT_PERSON = re.compile(
    r"(?i)^(?:various|full cast|a full cast|unknown|anonym\w*|n/?a|none|diverse|verschiedene|multiple|others?|dads)\b|"
    r"\b(?:various|autoren|full cast|publish\w*|verlag|press|studios?|productions?|media group|books? inc|editors?|editions?|magazine|"
    r"translat\w+|narrat\w+|illustrat\w+|great courses|audio(?:books?)?|history hourly|university|society|institute|company|entertainment|llc|gmbh|ltd|retail)\b")
RE_TWO_NAMES = re.compile(r"(?i)\s(?:and|und|with|mit|&|aka|/)\s|;")


def _dir(): return os.getenv('AUTHOR_META_DIR') or A.SCRIPT_DIR
def _file(n): return os.path.join(_dir(), n)


def key_of(name):
    from abs_series import name_key
    return name_key(name)


def _toks(n):
    from abs_series import fold_accents
    n = re.sub(r'(?i),?\s+(?:ph\.?\s?d|m\.?d|jr|sr|esq)\.?$|^(?:dr|prof|sir|professor)\.?\s+', '', fold_accents(str(n or '')).strip())
    n = re.sub(r'^([^,]+),\s*([^,]+)$', r'\2 \1', re.sub(r'\([^)]*\)', ' ', n)).lower()  # 'Komori, Kiri'
    n = n.replace("'", '').replace('’', '')
    n = re.sub(r'\b([a-z])\.?(?=\s*[a-z]\.)', r'\1 ', n)
    return re.findall(r'[a-z]+', n)


def same_name(a, b):
    """One person's name in two spellings: equal letters, or equal surname + given names that do not contradict ('Ursula Le Guin' =
    'Ursula K. Le Guin', 'T.H. White' = 'Terence Hanbury White'). 'Harriet Rix' / 'Harriet Rubin', 'Simon Clark' / 'Stephen Clark' are not."""
    if not a or not b: return False
    if key_of(a) == key_of(b): return True
    x, y = _toks(a), _toks(b)
    if len(x) > 1 and sorted(x) == sorted(y) and min(map(len, x)) > 1: return True  # 'Baba Okina' = 'Okina Baba'
    if len(x) < 2 or len(y) < 2 or x[-1] != y[-1]: return False
    fit = lambda p, q: p == q or (len(p) == 1 and q.startswith(p)) or (len(q) == 1 and p.startswith(q))
    if not fit(x[0], y[0]): return False
    s, l = sorted((x[1:-1], y[1:-1]), key=len)
    it = iter(l)
    return all(any(fit(p, q) for q in it) for p in s)  # the shorter one's middle names appear in the longer one, in order


# ------------------------------------------------------------------------------------------------------------------ sources
def _gap(host, gap):
    w = _LAST.get(host, 0) + gap - time.monotonic()
    if w > 0: time.sleep(w)
    _LAST[host] = time.monotonic()


def _fresh(e): return isinstance(e, dict) and time.time() - e.get('t', 0) < CACHE_DAYS * 86400


def _audnexus(path, region):
    """-> dict, {} (not there) or None (no answer: nothing is concluded, asked again next run)."""
    import requests
    for _ in range(3):
        _gap('audnexus', AUDNEXUS_GAP)
        try: r = requests.get(f'https://api.audnex.us/{path}', params={'region': region}, headers={'User-Agent': A.FIXED_USER_AGENT}, timeout=30)
        except requests.RequestException: return None
        if r.status_code == 429:
            logging.info('   👤 Audnexus limit (HTTP 429): waiting 5 minutes'); time.sleep(WAIT_429); continue
        if r.status_code == 404 or 'REGION_UNAVAILABLE' in r.text[:300]: return {}
        try: return r.json() if r.status_code == 200 else None
        except ValueError: return None
    return None


def aud_author(asin, cache, region='us'):
    k = f'{asin}|{region}'
    if not _fresh(cache['aud'].get(k)):
        j = _audnexus(f'authors/{asin}', region)
        if j is None: return cache['aud'].get(k) or None
        cache['aud'][k] = {'t': int(time.time()), 'asin': asin, 'name': j.get('name') or '', 'description': j.get('description') or '', 'image': j.get('image') or ''}
    return cache['aud'][k]


def book_author_asins(asin, lang, cache):
    """[(name, author ASIN)] of our own book's product (co-authors: AUTHOR_LINKS only knows single-author books)."""
    if not _fresh(cache['book'].get(asin)):
        j = _audnexus(f'books/{asin}', 'de' if A.map_language(lang) == 'German' else 'us')
        if j is None: return []
        cache['book'][asin] = {'t': int(time.time()), 'a': [[a.get('name'), a.get('asin')] for a in j.get('authors') or [] if a.get('asin')]}
    return cache['book'][asin]['a']


HC_Q = ('query($ids:[Int!]){ books(where:{id:{_in:$ids}}, limit:100){ id contributions{ contribution author{ id name bio canonical_id alternate_names '
        'identifiers image{ url } } } } }')


def hc_load(ids, cache, save=lambda: None):
    """The author records behind Hardcover book ids into cache['hc'] {book id: {'t', 'a': [{id, name, alt, bio, image, asins}]}}."""
    ids = sorted({int(i) for i in ids if not _fresh(cache['hc'].get(str(i)))})
    for n in range(0, len(ids), 50):
        if not A.HARDCOVER_ENABLED or A.HC_STATE.get('disabled'): return False
        _gap('hardcover', HC_GAP)
        d = E.hc_ask760(HC_Q, {'ids': ids[n:n + 50]}, wait=WAIT_429)
        if d is None: return False
        for b in d.get('books') or []: cache['hc'][str(b['id'])] = hc_slim(b)
        for i in ids[n:n + 50]: cache['hc'].setdefault(str(i), {'t': int(time.time()), 'a': []})
        if n % 250 == 0: save()
        if n % 500 == 0: logging.info(f"   👤 Hardcover authors: {min(n + 50, len(ids))}/{len(ids)} books")
    return True


def hc_slim(b):
    out = []
    for c in b.get('contributions') or []:
        a = (c or {}).get('author') or {}
        if not a.get('id') or c.get('contribution') not in (None, '', 'Author', 'Co-Author', 'Co-author'): continue
        out.append({'id': a['id'], 'canon': a.get('canonical_id'), 'name': a.get('name') or '', 'alt': [x for x in a.get('alternate_names') or [] if isinstance(x, str)],
                    'bio': a.get('bio') or '', 'image': (a.get('image') or {}).get('url') or '',
                    'asins': [x for x in (a.get('identifiers') or {}).get('audible') or [] if re.fullmatch(r'B0[A-Z0-9]{8}', str(x))]})
    return {'t': int(time.time()), 'a': out}


# --------------------------------------------------------------------------------------------------------------------- text
RE_LINK = re.compile(r"(?i)https?:|\bwww\.|\S+@\S+\.\w|(?<!\w)@\w{3,}|\b[\w-]+\.(?:com|net|org|de|co\.uk|io|blog|info|me|ca|us|at|ch|eu|tv|gg)\b")
RE_PROMO = re.compile(
    r"(?i)\b(?:facebook|instagram|twitter|tiktok|patreon|discord|bluesky|goodreads|newsletter|mailing list|book ?bub|follow (?:him|her|them|me|us)|sign up|subscribe|"
    r"join (?:him|her|them|me|us|my|his|the)\b[^.]{0,40}\b(?:list|group|club|community|page)|click (?:here|on|the)|free (?:e-?book|short story|novella|copy)|order (?:now|your|today)|available now|"
    r"pre-?order|buy (?:now|it|the book)|look (?:out )?for\b[^.]{0,60}\b(?:next|new) |connect with|(?:visit|find|check out|check|contact|stalk|reach|learn more|more information|for more)\b[^.]{0,60}"
    r"\b(?:web ?site|online|blog|web ?page|home ?page|social media|page|author)|audiobooks? (?:by|narrated)|photo(?:graph)?(?: credit| by| ©|:)|follow the author|author photo|thanks? (?:you )?for (?:checking|visiting|stopping|looking)|click follow|\btext \w+ to \d+|exclusive content|sale alerts|now available|want a free|new to my work|\bfor faqs|my (?:amazon )?(?:author )?page|author (?:page|profile)|good places to start|out now|new release|besuchen sie|webseite|"
    r"folgen sie|mehr (?:informationen|über den autor)|weitere informationen)\b|©|\[source\]")
RE_PERSON = re.compile(
    r"(?i)\b(?:author|writer|novelist|storyteller|poet|playwright|journalist|professor|scientist|physicist|historian|biologist|philosopher|psychologist|economist|illustrator|"
    r"biographer|memoirist|essayist|humou?rist|dramatist|screenwriter|born|raised|lives|lived|resides|grew up|graduat\w+|degree|studied|worked|career|pen name|pseudonym|husband|wife|married|writes|wrote|writing|he|she|his|her|they|i|my|"
    r"autorin?|schriftsteller(?:in)?|geboren|lebt|lebte|studier\w+|er|sie|arbeitet\w*)\b")
RE_ABBR = re.compile(r"(?:\b[A-Z]|\b(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|vs|No|Nr|Vol|ca|geb|bzw|z\.\s?B|u\.\s?a|Ph\.?\s?D|U\.\s?S))\.$")


def sentences(t):
    out = []
    for s in re.split(r"(?<=[.!?…])(?=[\"”’')\]]*\s)", t):
        lead = re.match(r"[\"”’')\]]+(?=\s)", s)  # a closing quote belongs to the sentence before
        if lead and out: out[-1] += lead.group(0); s = s[lead.end():]
        s = s.strip()
        if not s: continue
        if out and RE_ABBR.search(out[-1]): out[-1] += ' ' + s
        else: out.append(s)
    return out


def clean_bio(text):
    """Plain text: no html, markdown, links, source notes, shop phrases or social-media lines; whole sentences, at most MAX_BIO letters."""
    t = str(text or '')
    if m := re.fullmatch(r'\s*\{"type":\s*"/type/text",\s*"value":\s*(".*")\}\s*', t, re.S):  # Open Library's wrapper
        try: t = json.loads(m.group(1))
        except ValueError: pass
    t = html.unescape(html.unescape(t))
    t = re.sub(r'(?i)<br\s*/?>|</p>|</li>', '\n', t); t = re.sub(r'<[^>]+>', ' ', t); t = re.sub(r'(?i)\(\s*wikipedia\s*\)', ' ', t)
    t = re.sub(r'(?m)^\s*\[\d+\]:.*$', ' ', t)                                             # [1]: http://...
    t = re.sub(r'(?i)[\(\[]*\s*\[?\**\s*(?:source|quelle|photo(?:graph)?(?: credit| by)?)\**\s*[:\]][^\n]{0,200}$', ' ', t, flags=re.M)  # ([source][1]) / (Source: ...)
    t = re.sub(r'(?i)[-–—(]*\s*(?:from )?(?:the )?wikipedia[^\n.]{0,40}\)?\s*$', ' ', t.strip())
    t = re.sub(r'!?\[([^\]]*)\]\((?:[^)]*)\)', r'\1', t); t = re.sub(r'\[([^\]]*)\]\[\d+\]', r'\1', t); t = re.sub(r'\[\d+\]', '', t)
    t = re.sub(r'\*+|__+|(?m:^#+ )', '', t)
    t = re.sub(r'(?i)^\s*(?:official |author )?bio(?:graphy)?\s*:\s*', '', t)
    t = re.sub(r'(?i)\b(at|on|via|visit|see|check out|site|website|blog|here|is)(:?)[ \t]{2,}(?=[A-Z])', r'\1\2 http: . ', t)  # Audnexus cuts addresses out: 'visit him at  John lives'
    t = re.sub(r'(?i)\b(visit|at)[ \t]{2,}(?=[a-z])', r'\1 http: ', t); t = re.sub(r'\(\s+(?=\w)', '', t)
    t = re.sub(r'\((?:[^()]*(?:https?:|www\.|\.com\b)[^()]*)\)', ' ', t)
    keep = []
    for para in t.split('\n'):
        for s in sentences(re.sub(r'\s+', ' ', para).strip()):
            if RE_LINK.search(s) or RE_PROMO.search(s): continue
            keep.append(s)
    while len(keep) > 1 and not re.search(r"[.!?…][\"”’')\]]*$", keep[-1]): keep.pop()      # cut off / a dangling label
    while keep and re.search(r":[\"”’')\]]*$|(?:\.\.\.|…)$", keep[-1]): keep.pop()
    while len(keep) > 1 and sum(map(len, keep)) + len(keep) > MAX_BIO: keep.pop()
    t = re.sub(r'\s+([,.;!?])', r'\1', ' '.join(keep)).strip()
    if t.startswith('"') and t.count('"') % 2: t = t[1:]
    if len(t) > 2 and t[0] == '"' and t[-1] == '"' and t.count('"') == 2: t = t[1:-1]
    return t.strip()


def rough(raw, names):
    """The text lost its beginning (an advert, or the initials Audnexus drops: 'Rowling is the author'): another source's text goes first."""
    c = clean_bio(raw); head = _phrase(raw)[:25]
    return not _phrase(c).startswith(head) or any(len(_toks(n)) > 1 and _phrase(c).startswith(_toks(n)[-1] + ' ') for n in names)


def named_start(t, name):
    """'Rowling is the author' -> 'J.K. Rowling is the author'; 'He was born' (the first sentence was an advert) -> 'Jane Doe was born'."""
    last = name.split()[-1]
    if len(name.split()) > 1 and re.match(re.escape(last) + r"(?:\s+(?:is|was|has|had|lives|grew|became|writes|started)\b|’s|'s)", t): return name + t[len(last):]
    if re.match(r'(?:has|is|was|lives|writes)\s', t): return f'{name} {t}'
    return re.sub(r'^(?:He|She)\s+(?=[a-z])', lambda m: name + ' ', t)


def bio_fault(t, names):
    """Why a cleaned text is no usable biography ('' = fine)."""
    if len(re.findall(r'[^\W\d_]', t)) < 40: return 'text too short'
    tl = A.text_language(t)
    if tl not in ('English', 'German') and (tl or not re.search(r'(?i)\b(?:the|and|is|was|has|of|she|he|der|die|und|ist)\b', t)): return f'text is {tl or "in an unknown language"}'
    if len(t) > MAX_BIO * 1.4: return 'text is one endless sentence'
    from abs_series import fold_accents
    low = fold_accents(t).lower()
    named = any(w in low for n in names for w in _toks(n) if len(w) > 2)
    if not named and not re.search(r"(?i)\b(?:he|she|i|they|er|sie|ich|author|writer|novelist|humou?rist|physicist|historian|autorin?)\b", t): return 'text names neither the author nor a person'
    if not RE_PERSON.search(t): return 'text describes no person'
    if re.match(r"[^.]{3,60}\b(?:is|tells|follows)\s+(?:a|an|the)\s+(?:\w+\s+){0,3}(?:story|tale|novel|series|book|saga)\b", t): return 'text describes a book'
    return ''


def _phrase(t):
    from abs_series import fold_accents
    return ' '.join(re.findall(r'[a-z0-9]+', fold_accents(html.unescape(str(t or ''))).lower().replace("'", '').replace('’', '')))


def names_our_book(text, phrases):
    """The text names a title / series we own by this author (phrases: owned_phrases)."""
    t = f' {_phrase(text)} '
    return next((p for p in phrases if f' {p} ' in t), '')


RE_WRITER = re.compile(r"(?i)\b(?:author|co-?author\w*|writer|writes|wrote|writing|written|novel\w*|books?|fiction|fantasy|litrpg|stor(?:y|ies|yteller|ytelling)|poet|journalist|"
                       r"bestsell\w*|best-selling|publish\w*|autorin?|schriftsteller\w*|roman\w*|bücher\w*|buch)\b")
_COMMON = frozenset("about after again their there these those which while where would could should being before other through under between because during first second years "
                    "world great history book books novel series story stories author writer writing lives living wrote written published publisher bestselling times york university "
                    "every never everything people human science english american british family children wife husband currently including several".split())


def _content(t): return {w[:7] for w in _phrase(t).split() if len(w) >= 5 and w not in _COMMON}


def supported(text, books, phrases, fiction):
    """A single proof is not enough: Audible linked 'Why Nobody Understands Quantum Physics' to a VETERINARIAN Frank Verstraete. The text must
    name one of our books, share a subject word with their titles / genres, or (novels only) speak of a writer."""
    if names_our_book(text, phrases) or (fiction and RE_WRITER.search(text)): return True
    subj = set().union(*(_content(f"{b['title']} {b.get('series') or ''} {' '.join(b.get('genres') or [])}") for b in books)) if books else set()
    return bool(subj & _content(text))


def texts_agree(a, b, names):
    """Two biographies of one person share distinctive words (Hardcover's Chris Harris is from Birmingham, the page it links to a Canadian)."""
    own = {w[:7] for n in names for w in _toks(n)}
    return len((_content(a) & _content(b)) - own) >= 2 or min(len(_content(a)), len(_content(b))) < 12


def owned_phrases(books, names):
    out, nm = set(), {w for n in names for w in _toks(n)}
    for b in books:
        for p in [b['title'], re.split(r'[:(–]', b['title'] or '')[0]] + [re.sub(r'\s*#[\d.,–-]+$', '', s) for s in re.split(r',\s+', b.get('series') or '')]:
            p = re.sub(r'^(?:the|a|an|der|die|das) ', '', _phrase(p))
            if (len(p.split()) >= 2 and len(p) >= 8 or len(p) >= 7) and not set(p.split()) <= nm: out.add(p)
    return sorted(out, key=len, reverse=True)


RE_DE_NATIVE = re.compile(r"(?i)\b(?:german|austrian|swiss|germany|austria|switzerland|berlin|munich|vienna|hamburg|cologne|deutsch\w*|österreich\w*|schweiz\w*|münchen|wien|köln)\b")
RE_EN_NATIVE = re.compile(r"(?i)^.{0,160}\b(?:british|english|american|irish|scottish|anglo-irish)\b")


def writes_german(books, texts):
    """German books on our shelf AND a biography that places the person in a German-speaking country (Mark Twain in German is no such case)."""
    n = Counter(A.map_language(b.get('lang')) for b in books)
    if not n['German'] or n['German'] < 0.3 * sum(n.values()): return False
    return any(RE_DE_NATIVE.search(t or '') and not (RE_EN_NATIVE.search(t or '') and not RE_DE_NATIVE.search((t or '')[:200])) for t in texts)


# ------------------------------------------------------------------------------------------------------------------ picture
def image_fault(data, covers=()):
    """Why a picture is no usable portrait ('' = fine). Sees: unreadable / tiny / banner formats, flat pictures (logo, silhouette, lettering)
    and our own book covers. Does NOT see: another person, a landscape photo, a drawn avatar, the cover of a book we do not own."""
    if not data: return 'picture not loaded'
    if not (data[:3] == b'\xff\xd8\xff' or data[:8] == b'\x89PNG\r\n\x1a\n' or (data[:4] == b'RIFF' and data[8:12] == b'WEBP')): return 'no jpg / png / webp'
    im = E._img750(data)
    if im is None: return 'picture not readable'
    w, h = im.size
    if min(w, h) < MIN_SIDE: return f'picture too small ({w}x{h})'
    if not 0.45 <= w / h <= 2.2: return f'banner format ({w}x{h})'
    if flat_picture(im): return 'logo / placeholder (flat picture)'
    if covers:
        x = E.dhash763(data)
        if any(c is not None and bin(x ^ c).count('1') <= 40 for c in covers): return 'one of our book covers'
    return ''


def flat_picture(im):
    """A logo / silhouette / lettering has few grey levels and hard steps; a photo - also one on a white ground - has soft shades everywhere."""
    g = im.convert('L').resize((96, 96)); px = list(g.getdata()); n = Counter(px)
    top = sum(c for _, c in n.most_common(6)) / len(px)  # share of the six commonest grey levels
    return top >= 0.80 or len([1 for c in n.values() if c >= 3]) < 40


def fetch_image(url, cache, covers=()):
    """-> cache entry {'why', 'sha', 'w'} of a picture address."""
    e = cache['img'].get(url)
    if e and (_fresh(e) or not e['why']): return e
    import requests
    _gap('img', 0.35)
    try:
        r = requests.get(url, headers={'User-Agent': 'abs-ratings/1.0 (audiobook metadata tool)'}, timeout=60)
        if r.status_code >= 500 or r.status_code == 429: return {'why': f'picture not loaded (HTTP {r.status_code})', 'again': 1}
        data = r.content if r.status_code == 200 else b''
    except requests.RequestException: return {'why': 'picture not loaded', 'again': 1}
    if os.getenv('AUTHOR_META_KEEP') and data:
        os.makedirs(_file('img'), exist_ok=True)
        with open(os.path.join(_file('img'), hashlib.sha1(url.encode()).hexdigest()), 'wb') as f: f.write(data)
    try: import PIL  # noqa: F401
    except ImportError: return {'why': 'picture not checked (Pillow is missing)', 'again': 1}
    cache['img'][url] = {'t': int(time.time()), 'why': image_fault(data, covers), 'sha': hashlib.sha1(data).hexdigest()}
    return cache['img'][url]


# ----------------------------------------------------------------------------------------------------------------- identity
def group_people(objs):
    """[{'names', 'objs': [(lib, author)], 'books'}] - one entry per person; a name whose library objects lead to DIFFERENT Hardcover people
    (both with a bio / picture / author ID and no common ID) becomes one entry per object."""
    by = defaultdict(list)
    for o in objs: by[key_of(o['a']['name'])].append(o)
    out = []
    for os_ in by.values():
        sets = [people_ids(o['hc']) for o in os_ if people_ids(o['hc'])]
        split = len(os_) > 1 and any(not (x & y) for i, x in enumerate(sets) for y in sets[i + 1:])
        for grp in ([[o] for o in os_] if split else [os_]):
            out.append({'objs': grp, 'names': list(dict.fromkeys(o['a']['name'] for o in grp)), 'books': [b for o in grp for b in o['books']],
                        'hc': list({r['id']: r for o in grp for r in o['hc']}.values()), 'split': split})
    return out


def people_ids(recs):
    return {f"h{r['canon'] or r['id']}" for r in recs if r['bio'] or r['image'] or r['asins']} | {i for r in recs for i in r['asins']}


def two_people(recs):
    """Hardcover's records behind ONE author object are different people."""
    rs = [people_ids([r]) for r in recs if people_ids([r])]
    return any(not (x & y) for i, x in enumerate(rs) for y in rs[i + 1:])


def hc_records(name, hc_ids, cache):
    """Hardcover's author records with this name behind our books; the exact name first, an alias ('Robert Galbraith' for J.K. Rowling)
    only when no book shows the name itself."""
    recs = {a['id']: a for i in hc_ids for a in (cache['hc'].get(str(i)) or {}).get('a') or []}.values()
    own = [r for r in recs if key_of(r['name']) == key_of(name)] or [r for r in recs if same_name(r['name'], name)]
    return own or [r for r in recs if key_of(name) in {key_of(x) for x in r['alt']}]


def plan_person(p, links, cache, block):
    """-> {'bio', 'bio_src', 'image', 'image_src', 'asin', 'why_bio', 'why_image', 'wrong': [ABS author ids with somebody else's data]}."""
    names, out = p['names'], {'bio': '', 'bio_src': '', 'image': '', 'image_src': '', 'asin': '', 'why_bio': '', 'why_image': '', 'wrong': {}}
    if any(two_people([r for r in o['hc']]) for o in p['objs']):
        out['why_bio'] = out['why_image'] = 'two different people with this name wrote our books'; return out
    phrases = owned_phrases(p['books'], names)
    prod = [] if p['split'] else sorted({i for n in names for i in links.get(key_of(n), ())})
    hc_ids = [i for r in p['hc'] for i in r['asins']]
    if not prod and not hc_ids:
        for b in [b for b in p['books'] if b.get('asin')][:2]:
            prod += [i for n, i in book_author_asins(b['asin'], b.get('lang'), cache) if any(same_name(n, x) for x in names) and i not in prod]
    alias = {key_of(x) for r in p['hc'] for x in r['alt'] + [r['name']]}
    held = {o['a']['asin'] for o in p['objs'] if o['a'].get('asin')}
    recs, noted, clash = [], [], False  # (source, record)
    fiction = not any(b.get('nf') for b in p['books'])
    for i in sorted(set(prod) | set(hc_ids) | held, key=lambda i: (-((i in prod) + (i in hc_ids)), i not in prod, i not in held, i)):
        r = aud_author(i, cache)
        if r is None: noted.append('Audnexus gave no answer'); out['again'] = 1; continue
        if not r['name']: noted.append('Audible author page is gone'); continue
        if blocked(block, names, 'asin', i):  # looked at by hand: a namesake ('Robert Jordan' of Online Access)
            noted.append('author ID of a namesake (refused by hand)')
            for o in p['objs']:
                if o['a'].get('asin') == i: out['wrong'][o['a']['id']] = r
            continue
        # a pen name / nickname page: its text begins with our author's full name ('Nobody103, aka Domagoj Kurmaić', 'Rick Yancey' = Richard)
        intro = any(len(_toks(n)) > 1 and f' {_phrase(n)} ' in f" {_phrase(r['description'][:70])} " for n in names)
        fits = any(same_name(r['name'], n) for n in names) or intro or ((i in prod or i in hc_ids) and key_of(r['name']) in alias)
        if not fits:
            noted.append(f"author ID belongs to '{r['name']}'")
            for o in p['objs']:  # ABS' name match took somebody else: no book and no pen name (Hardcover) ties this ID to our author
                if o['a'].get('asin') == i and i not in prod and i not in hc_ids and key_of(r['name']) not in alias: out['wrong'][o['a']['id']] = r
            continue
        src = 'product+hardcover' if i in prod and i in hc_ids else 'product' if i in prod else 'hardcover-id' if i in hc_ids else ''
        if not src:
            if not names_our_book(r['description'], phrases): noted.append('the author ID in ABS is not confirmed by a book'); continue
            src = 'text names our book'
        if src in ('product', 'hardcover-id'):
            if any(r['description'] and h['bio'] and not texts_agree(r['description'], h['bio'], names) for h in p['hc']):
                noted.append('Audible and Hardcover describe different people'); clash = True; continue
            if not supported(r['description'], p['books'], phrases, fiction):
                noted.append('nothing on the Audible author page fits our books (namesake?)' if r['description'] else 'the Audible author page has no text to check it against our books'); continue
        recs.append((src, r))
    texts = [(s, r['description']) for s, r in recs if r['description']] + [('hardcover', r['bio']) for r in p['hc'] if r['bio']]
    proven = {r['asin'] for _, r in recs}
    for o in p['objs']:  # the person's text in another library
        d = o['a'].get('description')
        if d and o['a']['id'] not in out['wrong'] and (o['a'].get('asin') in proven or names_our_book(d, phrases)): texts.append(('twin', d))
    german = bool(texts) and writes_german(p['books'], [t for _, t in texts])
    if german:
        for s, r in recs:
            g = aud_author(r['asin'], cache, 'de')
            if g and g['description'] and any(same_name(g['name'], n) for n in names): texts.insert(0, (s + ' (German)', g['description']))
    texts.sort(key=lambda x: (A.text_language(x[1]) != 'German' if german else False, rough(x[1], names)))
    faults = []
    for s, t in texts:
        c = named_start(clean_bio(t), names[0]); f = bio_fault(c, names) or blocked(block, names, 'bio', c)
        if f: faults.append(f"{s}: {f}"); continue
        out['bio'], out['bio_src'] = c, s; break
    pics = [(s, r['image'], r['asin']) for s, r in recs if r['image']] + [('hardcover', r['image'], '') for r in p['hc'] if r['image'] and not clash]
    ifaults, covers = [], None
    for s, u, _ in pics:
        if f := blocked(block, names, 'image', u): ifaults.append(f'{s}: {f}'); continue
        if covers is None: covers = own_covers(p['books']) if u not in cache['img'] else ()
        e = fetch_image(u, cache, covers)
        if e.get('again'): out['again'] = 1
        if e['why']: ifaults.append(f"{s}: {e['why']}"); continue
        out['image'], out['image_src'] = u, s; break
    out['asin'] = next((r['asin'] for s, r in recs if r['description'] or r['image']), '')
    base = '; '.join(dict.fromkeys(noted)) or ('' if recs or p['hc'] else 'no proven record (no Audible product, no Hardcover match with this name)')
    if not out['bio']: out['why_bio'] = '; '.join(faults) or base or 'the proven records have no biography'
    if not out['image']: out['why_image'] = '; '.join(ifaults) or base or 'the proven records have no photo'
    return out


def blocked(block, names, kind, value):
    """author_meta_block.json {name: {'image': [address | '*'], 'bio': [text start | '*'], 'asin': [namesake's author ID]}} - looked at by hand and refused."""
    for n in names:
        for x in (block.get(n) or {}).get(kind) or []:
            if x == '*' or value == x or (kind == 'bio' and value.startswith(x)): return 'refused by hand'
    return ''


def own_covers(books):
    """Difference hashes of our covers of this author (at most 6)."""
    out = []
    for b in books[:6]:
        try: r = A.abs_session.get(f"{A.ABS_URL}/api/items/{b['id']}/cover", params={'raw': 1}, timeout=30); out.append(E.dhash763(r.content) if r.status_code == 200 else None)
        except Exception: pass
    return out


# ------------------------------------------------------------------------------------------------------------------- writes
FIELDS = {'author_description': 'description', 'author_asin': 'asin', 'author_image': 'image'}
_norm = lambda t: re.sub(r'\s+', ' ', html.unescape(str(t or ''))).strip()


def undone(aid, field):
    """You undid this field of this author: never written again."""
    return any(f'|author:{aid}|{field}|' in str(x) for x in A._undone_ids())


def as_jpeg1300(url):
    """F1300 (runs 2026-12-23 / 24, Robert Jordan and five more: 'Invalid content type "application/octet-stream"'): photos uploaded to Hardcover are served without their type, ABS refuses them.
    Hardcover's own picture service delivers the same photo as JPEG. -> address, '' for any other host."""
    return f'https://img.hardcover.app/enlarge?url={url}&width=600&type=jpeg' if re.fullmatch(r'https://assets\.hardcover\.app/[\w./-]+', str(url or '')) else ''


def write_author(lib, a, field, new, source, old=None):
    """The ONLY way this step writes to ABS: one field of one author object, journaled (item 'author:<id>'; abs_undo puts 'old' back: the old
    text / ID, or the picture removed / loaded again from 'old'). DRY_RUN: only the planned-changes file. -> True when ABS has the value."""
    if undone(a['id'], field): return False
    if not A.DRY_RUN:
        A.scan_gate()
        url = f"{A.ABS_URL}/api/authors/{a['id']}"
        try:
            if field == 'author_image' and not new: r = A.abs_session.delete(f'{url}/image', timeout=60)
            elif field == 'author_image':
                for n_ in range(4):  # first live run: ABS' own download failed to connect now and then ('Unknown error') - the same address worked seconds later
                    if n_: time.sleep(PHOTO_WAIT * n_)
                    r = A.abs_session.post(f'{url}/image', json={'url': new}, timeout=120)
                    if r.status_code == 200 or 'content type' in r.text.lower(): break
                if r.status_code != 200 and 'content type' in r.text.lower() and (as_ := as_jpeg1300(new)): r = A.abs_session.post(f'{url}/image', json={'url': as_}, timeout=120)
            else: r = A.abs_session.patch(url, json={FIELDS[field]: new}, timeout=60)
            got = (r.json() or {}).get('author') or {} if r.status_code == 200 else {}
            err = '' if got else f'HTTP {r.status_code}: {r.text[:150]}'
        except Exception as e:  # a late answer: read back once, so that a taken write is never without journal
            err = type(e).__name__
            try: got = A.abs_session.get(url, timeout=30).json() or {}
            except Exception: got = {}
        ok = bool(got) and bool(got.get('imagePath')) == bool(new) if field == 'author_image' else _norm(got.get(FIELDS[field])) == _norm(new)
        if not ok: FAILED.add(a['id']); logging.warning(f"   👤 '{a['name']}': {field} not written ({err or 'ABS kept another value'})"); return False
    A.journal_change(f"author:{a['id']}", '', a['name'], field, old, new, source, {'lib': lib})
    return True


# --------------------------------------------------------------------------------------------------------------------- task
def due(a, s, now, proven=()):
    """New author, or incomplete and its 30 / 90 day retry has come, or the author got other books since. A complete one is looked at once
    when no product of ours confirms the author ID ABS holds (its owner's name is checked)."""
    if a.get('imagePath') and a.get('description'): return bool(a.get('asin')) and a['asin'] not in proven and not s
    if not s or s.get('name') != a['name']: return True
    if s.get('again') and now - s['t'] > 86400: return True  # no answer from a source last time
    if s.get('done') and now - s['t'] < RETRY_DAYS[0] * 86400: return False
    n = s.get('n', 1)
    if n > len(RETRY_DAYS): return (a.get('numBooks') or 0) > s.get('books', 0) and now - s['t'] > RETRY_DAYS[-1] * 86400
    return now - s['t'] > RETRY_DAYS[n - 1] * 86400


def run_task(mod, lib_ids, dry=False, max_seconds=2400, only=None):
    """Photo + biography for the due authors of these libraries. State per ABS author id, answers cached: a stopped run goes on where it was.
    only (F1105): the keys of the new books of a quick run - only their authors, the others wait for the full run."""
    global A, E
    import ebook_meta
    A, E = mod, ebook_meta
    if getattr(E, 'A', None) is None: E.A = A
    t0, now, st = time.monotonic(), int(time.time()), Counter()
    state, block = A.rw_json(_file(STATE)) or {}, A.rw_json(_file(BLOCK)) or {}
    cache = {k: {} for k in ('aud', 'book', 'hc', 'img')}; cache.update(A.rw_json(_file(CACHE)) or {})
    libs = {}
    for l in lib_ids:
        try: libs[l] = A.abs_session.get(f'{A.ABS_URL}/api/libraries/{l}/authors', timeout=120).json()['authors']
        except Exception as e: logging.warning(f'   👤 Authors of library {l} not listed ({type(e).__name__}) - skipped')
    links = defaultdict(set)
    for n, s in list(A.AUTHOR_LINKS.items()): links[key_of(n)] |= set(s)
    todo = {a['id'] for as_ in libs.values() for a in as_ if a.get('numBooks') and not RE_NOT_PERSON.search(a['name']) and due(a, state.get(a['id']), now, links.get(key_of(a['name']), ()))}
    if todo and only is not None:
        here = {key_of(n) for l in libs for it in E.items(l) if f"{l}_{it['id']}" in only for n in re.split(r',\s+', it['media']['metadata'].get('authorName') or '')}
        todo = {a['id'] for as_ in libs.values() for a in as_ if a['id'] in todo and key_of(a['name']) in here}
    st['due'] = len(todo)
    if not todo: return dict(st)
    keys = {key_of(a['name']) for as_ in libs.values() for a in as_ if a['id'] in todo}
    objs, books = [], defaultdict(list)
    for l in libs:
        for it in E.items(l):
            m = it['media']['metadata']
            for n in re.split(r',\s+', m.get('authorName') or ''):
                if key_of(n) in keys:
                    books[l, key_of(n)].append({'id': it['id'], 'title': m.get('title') or '', 'series': m.get('seriesName') or '', 'asin': m.get('asin') if l in A.LIBRARY_IDS else '',
                                                'lang': m.get('language'), 'genres': m.get('genres') or [], 'nf': not A.library_fiction756(l), 'hc': A.hc_facts(f"{l}_{it['id']}").get('id')})
    for l, as_ in libs.items():
        for a in as_:
            if key_of(a['name']) in keys and a.get('numBooks'): objs.append({'lib': l, 'a': a, 'books': books[l, key_of(a['name'])]})
    pick = lambda o: spread([b['hc'] for b in o['books'] if b['hc']], 4)
    logging.info(f"👤 Authors: {len(todo)} new / without photo or biography due ({len(keys)} people)")
    keep = not dry or _dir() != A.SCRIPT_DIR  # a dry run in the live folder leaves no trace
    save = lambda: keep and (A.rw_json(_file(CACHE), cache), not dry and A.rw_json(_file(STATE), state))
    hc_ok = hc_load([i for o in objs for i in pick(o)], cache, save)
    save()
    for o in objs: o['hc'] = hc_records(o['a']['name'], pick(o), cache)
    people = [p for p in group_people(objs) if any(o['a']['id'] in todo for o in p['objs'])]
    open_, plans = {k: v for k, v in (A.rw_json(_file(OPEN)) or {}).items() if k in {a['id'] for as_ in libs.values() for a in as_} and k not in todo}, []
    for n, p in enumerate(people, 1):
        if time.monotonic() - t0 > max_seconds: logging.info(f'👤 Authors: time budget used - {len(people) - n + 1} people follow next run'); st['left'] = len(people) - n + 1; break
        try: pl = plan_person(p, links, cache, block)
        except Exception as e: logging.warning(f"   👤 '{p['names'][0]}': failed ({type(e).__name__}: {e}) - again next run"); st['failed'] += 1; continue
        plans.append((p, pl))
        if n % 50 == 0: save(); logging.info(f'   👤 {n}/{len(people)} people looked up')
    shared = Counter(cache['img'].get(pl['image'], {}).get('sha') for _, pl in plans if pl['image'])
    for p, pl in plans:
        if pl['image'] and shared[cache['img'][pl['image']].get('sha')] > 1: pl.update(image='', why_image='the same picture belongs to several authors')
        write_person(p, pl, todo, state, open_, st, now, hc_ok)
    if A.HC_USAGE.get('requests'): st['hc_requests'] = A.HC_STATE.get('requests', 0)
    save()
    if keep: A.rw_json(_file(OPEN), open_)
    logging.info(f"👤 Authors done{' (DRY_RUN)' if A.DRY_RUN else ''}: {json.dumps(dict(st))}")
    run_task.plans = plans  # for reports / tests
    return dict(st)


def write_person(p, pl, todo, state, open_, st, now, hc_ok=True):
    for o in p['objs']:
        a = o['a']
        if a['id'] not in todo: continue
        wrong, miss = a['id'] in pl['wrong'], []
        has_bio, has_img = bool(a.get('description')) and not wrong, bool(a.get('imagePath')) and not wrong
        if wrong: logging.info(f"   👤 '{a['name']}': the author ID in ABS belongs to '{pl['wrong'][a['id']]['name']}'")
        old_img = (pl['wrong'][a['id']]['image'] or None) if wrong and a.get('imagePath') else None  # undo loads the old picture again from the web
        if not has_bio:
            if pl['bio'] and write_author(o['lib'], a, 'author_description', pl['bio'], f"authors773: {pl['bio_src']}", a.get('description')): st['bio'] += 1
            else:
                miss.append(f"biography: {pl['why_bio'] or 'not written'}")
                if wrong and a.get('description') and write_author(o['lib'], a, 'author_description', None, 'authors773: text of another person', a['description']): st['cleared'] += 1
        if not has_img:
            if pl['image'] and write_author(o['lib'], a, 'author_image', pl['image'], f"authors773: {pl['image_src']}", old_img): st['photo'] += 1
            else:
                miss.append(f"photo: {pl['why_image'] or 'not written'}")
                if old_img and write_author(o['lib'], a, 'author_image', None, 'authors773: photo of another person', old_img): st['cleared'] += 1
        if (pl['asin'] and not a.get('asin') or wrong) and write_author(o['lib'], a, 'author_asin', pl['asin'] or None, 'authors773', a.get('asin')): st['asin'] += 1
        old = state.get(a['id']) or {}
        state[a['id']] = {'t': now, 'name': a['name'], 'n': old.get('n', 0) + 1, 'books': a.get('numBooks') or 0,
                          **({'done': 1} if not miss else {}), **({'again': 1} if miss and (pl.get('again') or not hc_ok or a['id'] in FAILED) else {})}
        if miss: open_[a['id']] = {'name': a['name'], 'lib': o['lib'], 'why': ' | '.join(miss)}; st['open'] += 1
        else: st['complete'] += 1


def spread(ids, n):
    """At most n different ids, spread over the list (not only the first series)."""
    ids = list(dict.fromkeys(ids))
    return ids if len(ids) <= n else [ids[i * (len(ids) - 1) // (n - 1)] for i in range(n)]
