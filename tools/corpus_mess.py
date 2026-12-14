"""MESSY-START mutations for the corpus test (tools/corpus_items.py --messy PROFILE) and the truth scoring helpers of
tools/corpus_eval.py --auto. Offline, deterministic (random.Random(f'{seed}:{asin}')).

Why: corpus_items.py builds every fake import from CLEAN Audible data; real chain imports start messier. The rates of PROFILES['normal']
come from the live journal (changes.jsonl, first entry per field of the 1,223 books first seen 2026-11-26 .. 2026-12-14 = chain
imports; 'old' = what the import brought): language empty 87 %, year empty 59 %, year as full date 5.9 %, another year 12 %,
'Audiobook' only 70 %, raw / top-level shop genres 9.9 %, glued tag genres (one comma string) ~5 %, no genre 6.8 %, title
'(Unabridged)' 7.4 %, Audible series label in the title 8.5 %, folder-style title 'Series NN - Title' ~2 %, title with the subtitle
glued on ~3 %, subtitle = series label 1.3 %, series only in the folder 3.4 %, odd series names ('Artemis Fowl (English)',
'Drenai [publication order]') 4.3 %, role-credited extra author ('X - translator') 2.0 %, co-author missing 2.5 %, author respelled
2.4 %, narrator respelled 2.6 %, narrator as author 0.2 % (raised to 0.5 + 1 %: the user sees it in real imports), ASIN empty
(journal: 454 of 1,918 ASIN writes started empty; new books 0.2 % - the journal only logs a FOUND asin, so it undercounts) 5 %, ISBN in
the ASIN field 1 %. 'hard' = about 2-3x. Each mutation is drawn on its own; exclusive groups (year, genres, asin) draw one value.

The TRUTH (the clean Audible product) stays in chunk_NNN_truth.json; the start values are what ABS shows (metadata + file tags)."""
import hashlib, html, random, re, unicodedata

PROFILES = {
    'none': {},
    'normal': {
        'lang_missing': .85, 'year': {'year_missing': .55, 'year_date': .06, 'year_later': .05},
        'genres': {'genre_placeholder': .72, 'genre_raw_top': .10, 'genre_glued': .05, 'genre_empty': .07, 'genre_leaves': .06},
        'title_unabridged': .07, 'title_series_label': .08, 'title_folder_style': .02, 'title_sub_glued': .03, 'sub_series_label': .015,
        'author_role_credit': .02, 'author_coauthor_missing': .025, 'author_respell': .024, 'author_is_narrator': .005,
        'author_plus_narrator': .01, 'narr_respell': .026, 'narr_missing': .01, 'series_missing': .035, 'series_odd_name': .04,
        'asin': {'asin_missing': .05, 'asin_isbn': .01},
    },
    'hard': {
        'lang_missing': .9, 'year': {'year_missing': .55, 'year_date': .15, 'year_later': .12},
        'genres': {'genre_placeholder': .45, 'genre_raw_top': .20, 'genre_glued': .12, 'genre_empty': .13, 'genre_leaves': .10},
        'title_unabridged': .15, 'title_series_label': .15, 'title_folder_style': .05, 'title_sub_glued': .08, 'sub_series_label': .05,
        'author_role_credit': .05, 'author_coauthor_missing': .05, 'author_respell': .05, 'author_is_narrator': .03,
        'author_plus_narrator': .03, 'narr_respell': .05, 'narr_missing': .03, 'series_missing': .08, 'series_odd_name': .08,
        'asin': {'asin_missing': .15, 'asin_isbn': .04},
    },
}
FIC_ROOTS = {'Literature & Fiction', 'Mystery, Thriller & Suspense', 'Romance', 'Science Fiction & Fantasy', 'Erotica',
             'Krimis & Thriller', 'Liebesromane', 'Literatur & Belletristik', 'Erotik'}
NONFIC_ROOTS = {'Arts & Entertainment', 'Biographies & Memoirs', 'Business & Careers', 'Computers & Technology', 'Education & Learning',
                'Health & Wellness', 'History', 'Home & Garden', 'Money & Finance', 'Politics & Social Sciences',
                'Relationships, Parenting & Personal Development', 'Religion & Spirituality', 'Science & Engineering', 'Sports & Outdoors',
                'Travel & Tourism', 'Beziehungen, Elternschaft & persönliche Entwicklung', 'Bildung & Lernen', 'Biografien & Erinnerungen',
                'Computer & Technologie', 'Geld & Finanzen', 'Geschichte', 'Gesundheit & Wellness', 'Haushalt & Garten', 'Kunst & Unterhaltung',
                'Politik & Sozialwissenschaften', 'Reisen & Tourismus', 'Religion & Spiritualität', 'Sport & Freizeit', 'Wirtschaft & Karriere',
                'Wissenschaft & Technik'}
ODD_SERIES = (' (English)', ' [publication order]', ' Series', ' (Unabridged)')


def strip_acc(s): return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()


def respell(name, rng):
    """A spelling the chain really brings: initials spacing 'J. N.' <-> 'J.N.', accents dropped, or one letter doubled at the end."""
    if re.search(r'\b[A-Z]\. [A-Z]\.', name): return re.sub(r'\b([A-Z])\. (?=[A-Z]\.)', r'\1.', name)
    if re.search(r'\b[A-Z]\.[A-Z]\.', name): return re.sub(r'\b([A-Z])\.(?=[A-Z]\.)', r'\1. ', name)
    if strip_acc(name) != name: return strip_acc(name)
    parts = name.split()
    if len(parts) >= 2 and len(parts[-1]) >= 4 and parts[-1].isalpha():
        return ' '.join(parts[:-1] + [parts[-1] + ('s' if rng.random() < .5 else parts[-1][-1])])  # 'Erin Bateman' -> 'Erin Batemans'
    return None


def fake_isbn(asin):
    d = '978' + str(int(hashlib.sha1(('isbn' + asin).encode()).hexdigest()[:12], 16))[:9]
    s = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d))
    return d + str((10 - s % 10) % 10)


def _pick(rng, group):
    x, acc = rng.random(), 0.0
    for k, p in group.items():
        acc += p
        if x < acc: return k
    return None


def mutate(s, p, lang, asin, profile='normal', seed=1, name_pool=(), only=None):
    """s: the clean start dict (title, subtitle, authors, narrators, series [{name, sequence}], year, language, asin, genres) - changed in
    place; p: the Audible product (truth); only: a set of mutation names (the others are off - ablation); -> list of applied mutation
    names (empty = clean)."""
    prof = PROFILES[profile]
    if not prof: return []
    if only: prof = {k: ({k2: v2 for k2, v2 in v.items() if k2 in only} if isinstance(v, dict) else v) for k, v in prof.items()
                     if isinstance(v, dict) or k in only}
    rng = random.Random(f'{seed}:{asin}')
    de = lang == 'German'
    muts = []
    def hit(k): return rng.random() < prof.get(k, 0)  # every draw happens (also at rate 0): 'only' keeps the other books' draws
    ser = s['series'][0] if s['series'] else None
    num = ser and re.fullmatch(r'\d+(\.\d+)?', str(ser.get('sequence') or ''))
    if hit('lang_missing'): s['language'] = None; muts.append('lang_missing')
    y0, y = s['year'], _pick(rng, prof['year'])
    if y == 'year_missing': s['year'] = None
    elif y == 'year_date':
        d = str(p.get('release_date') or p.get('issue_date') or '')
        if re.fullmatch(r'\d{4}-\d\d-\d\d', d): s['year'] = d if rng.random() < .7 else (p.get('publication_datetime') or d + 'T00:00:00Z')
        else: y = None
    elif y == 'year_later' and s['year']: s['year'] = str(min(2026, int(s['year']) + rng.choice((1, 1, 2, 3))))
    if y and s['year'] != y0: muts.append(y)
    ladders = [[x.get('name') for x in l.get('ladder') or [] if x.get('name')] for l in p.get('category_ladders') or []]
    g = _pick(rng, prof['genres'])
    if g == 'genre_raw_top' and ladders: s['genres'] = list(dict.fromkeys(l[0] for l in ladders if l))
    elif g == 'genre_glued' and ladders: s['genres'] = [', '.join(dict.fromkeys(n for l in ladders for n in l[1:] or l))]
    elif g == 'genre_empty': s['genres'] = []
    elif g == 'genre_leaves' and ladders: s['genres'] = list(dict.fromkeys(l[-1] for l in ladders if l))
    else: g = None  # placeholder 'Audiobook' = the default start
    if g: muts.append(g)
    title0 = s['title']
    if num and hit('title_series_label') and ser['name'].lower() not in title0.lower():
        n = ser['sequence']
        lab = (f"{ser['name']} {n}" if de else f"{ser['name']}, Book {n}")
        s['title'] = f"{title0}: {lab}" if rng.random() < .5 else f"{title0} ({lab})"; muts.append('title_series_label')
    elif num and hit('title_folder_style'):
        q = str(ser['sequence']); q = f"{int(q):02d}" if q.isdigit() else q
        s['title'] = f"{ser['name']} {q} - {title0}"; muts.append('title_folder_style')
    elif p.get('subtitle') and hit('title_sub_glued') and ':' not in title0:
        s['title'] = f"{title0}: {p['subtitle']}"; s['subtitle'] = None; muts.append('title_sub_glued')
    if hit('title_unabridged'): s['title'] += ' (Ungekürzt)' if de else ' (Unabridged)'; muts.append('title_unabridged')
    if num and not s['subtitle'] and hit('sub_series_label'):
        s['subtitle'] = f"{ser['name']} {ser['sequence']}" if de else f"{ser['name']}, Book {ser['sequence']}"; muts.append('sub_series_label')
    au, nr = s['authors'], s['narrators']
    if name_pool and hit('author_role_credit'):
        x = name_pool[rng.randrange(len(name_pool))]
        if x not in au: s['authors'] = [f"{x} - {'Übersetzer' if de and rng.random() < .5 else rng.choice(('translator', 'illustrator', 'editor'))}"] + au; muts.append('author_role_credit')
    if len(au) >= 2 and hit('author_coauthor_missing'): s['authors'] = [a for a in s['authors'] if a != au[-1]]; muts.append('author_coauthor_missing')
    if hit('author_respell'):
        r = respell(au[0], rng)
        if r and r != au[0]: s['authors'] = [r if a == au[0] else a for a in s['authors']]; muts.append('author_respell')
    if nr and nr[0] not in au:
        if hit('author_is_narrator'): s['authors'] = [nr[0]]; muts.append('author_is_narrator')
        elif hit('author_plus_narrator'): s['authors'] = s['authors'] + [nr[0]]; muts.append('author_plus_narrator')
    if nr and hit('narr_missing'): s['narrators'] = []; muts.append('narr_missing')
    elif nr and hit('narr_respell'):
        r = respell(nr[0], rng)
        if r and r != nr[0]: s['narrators'] = [r] + nr[1:]; muts.append('narr_respell')
    if ser and hit('series_missing'): s['series'] = []; muts.append('series_missing')
    elif ser and hit('series_odd_name'):
        s['series'] = [dict(ser, name=ser['name'] + rng.choice(ODD_SERIES))] + s['series'][1:]; muts.append('series_odd_name')
    a = _pick(rng, prof['asin'])
    if a == 'asin_missing': s['asin'] = None; muts.append(a)
    elif a == 'asin_isbn': s['asin'] = fake_isbn(asin); muts.append(a)
    return muts


# ---------------------------------------------------------------------------------------------------------------- scoring helpers
def nkey(s):
    """Name / title key: accents, case, punctuation and spacing do not count ('J.N. Chaney' == 'J. N. Chaney')."""
    return re.sub(r'[^a-z0-9]+', '', strip_acc(html.unescape(str(s or ''))).lower().replace('&', 'and'))


DEGREE = re.compile(r'(?i)(?:,?\s+(?:PhD|Ph\.D\.|MD|M\.D\.|MBA|DPhil|JD|PsyD|DO|RN|LCSW|MSc|MA|BA|MPH|DDS|DVM|MS|MSW|LMFT|FACP)\.?)+$')  # F685: 'MD MPH'
ROLE = re.compile(r'\s+[-—–]\s+\S.*$')  # Audible's credit form 'Name - translator' / 'Name — Introduction'
PH_NAMES = {'div', 'nn', 'anonymous', 'anonym', 'various', 'variousauthors', 'unknown', 'diverse', 'verschiedene', 'jd', 'phd', 'md', 'author', 'autor'}


def pkey(s):
    """Person key: + degree and role credit removed."""
    return nkey(DEGREE.sub('', ROLE.sub('', str(s or '')).strip()))


CAST_KEYS = {'various', 'variousnarrators', 'fullcast', 'afullcast', 'fullcastproduction', 'ensemblecast'}


def narr_key(s):
    """F685 (pop4 clean B002V5CK32 'Various' -> 'Full Cast'): the cleaner writes Audible's cast placeholders as 'Full Cast' on purpose."""
    k = pkey(s)
    return 'fullcast' if k in CAST_KEYS else k


def needed_people(names, publisher=None):
    """The truth names a result must keep: no role credit (translator, introduction ... - the cleaner drops them), no placeholder
    ('div.', 'N.N.', 'Anonymous'), no publisher / imprint listed as author."""
    pub = nkey(publisher)
    return [x for x in names if not ROLE.search(x) and pkey(x) not in PH_NAMES and pkey(x) != pub
            and not re.search(r'(?i)\b(press|publishing|publishers?|verlag|books|media|productions?|audio|ltd|llc|inc|gmbh)\.?$', x)]


SER_JUNK = re.compile(r'(?i)\s*(\((english|unabridged|ungekürzt|german|deutsch|[^)]*edition)\)|\[[^\]]*\]|\s(series|reihe|saga|trilogy|trilogie)$)')
def strip_junk(s):
    s = str(s or '')
    for _ in range(3): s = SER_JUNK.sub('', s).strip()
    return s


def skey(s): return nkey(re.sub(r'(?i)^(the|a|an|der|die|das)\s+', '', strip_junk(s)))


BAD_SER = re.compile(r'(?i)\((english|unabridged|ungekürzt)\)|\[publication order\]|\sseries$')


def series_same(res, truth):
    a, b = skey(res), skey(truth)
    return bool(a and b) and (a == b or (min(len(a), len(b)) >= 5 and (a in b or b in a)))


def series_name_ok(res, truth):
    """Same series and no junk label in the result that Audible's name does not have ('(English)', '[publication order]' kept = wrong;
    the user's / library's form 'The Twilight Saga' for 'Twilight', '(German Edition)' removed = fine)."""
    j = lambda x: {m.group(0).lower() for m in BAD_SER.finditer(str(x or ''))}
    return series_same(res, truth) and j(res) <= j(truth)


TITLE_SEP = re.compile(r'(?::\s|\.\s|\s[-–—]\s|,\s|\s(?=\()|\s(?=\[))')


def title_variants(truth):
    """Truth title + the forms the cleaner makes on purpose: a bracket ('[Her Cyborg Beast]', '(Unabridged)') removed, a tail cut
    (series label, marketing, '. Das Original-Hörspiel zum Film') and / or a franchise / series prefix cut ('Murder, She Wrote: ...')."""
    t = str(truth or '')
    base = {t, re.sub(r'\s*[\[(][^\])]*[\])]', '', t).strip()}
    out = set()
    for v in base:
        cuts = [0] + [m.end() for m in TITLE_SEP.finditer(v)]
        ends = [m.start() for m in TITLE_SEP.finditer(v)] + [len(v)]
        for i in cuts:
            for j in ends:
                if j > i: out.add(nkey(v[i:j]))
    return {x for x in out if len(x) >= 2}


def title_ok(res, truth, truth_sub=None, series=None, authors=None):
    """The final title is the truth title or one of its accepted cleanups (title_variants) - never a longer or another title."""
    r = nkey(res)
    if bool(r) and (r == nkey(truth) or r in title_variants(truth)): return True
    return bool(r) and intended_title685(res, truth, truth_sub, series, authors)


BARE_LABEL = re.compile(r'(?i)(?:book|volume|vol\.?|band|teil|folge)\s+0*(\d{1,4})')


def intended_title685(res, truth, truth_sub, series=None, authors=None):
    """F685 scorer (pop4 clean run, all deliberate cleaner forms the plain variants miss):
    (a) F651/F656 '<title> N' when Audible's subtitle is only the bare label 'Book N' ('The Hunter's Code 16', 'What Lurks Beyond 1');
    (b) title_is_series_name: Audible's title is the name of the book's own series -> the volume name of the subtitle is the title
        ('Jake Drake' + 'Know-It-All' -> 'Know-It-All');
    (c) F639 franchise owner's name in front cut ('Tom Clancy Code of Honor' by Marc Cameron -> 'Code of Honor')."""
    r, t, s = nkey(res), str(truth or '').strip(), str(truth_sub or '').strip()
    if (m := BARE_LABEL.fullmatch(s)) and r == nkey(f"{t} {int(m.group(1))}"): return True
    if s and r == nkey(s) and not BARE_LABEL.search(s) and any(nkey(x) == nkey(t) for x in series or []): return True
    if (m := re.match(r"^([A-Z][a-z]+(?: [A-Z]\.?)? [A-Z][a-z]+)(?:'s|’s)? (\S.{2,})$", t)) and r == nkey(m.group(2)) \
            and nkey(m.group(1)) not in {pkey(a) for a in authors or []}: return True
    return False


def all_caps(s):
    """'LAWN BOWLS: TAKING YOUR GAME' - the cleaner re-cases such shop titles (a clean start does it; t2_m3: a messy start did not)."""
    w = re.findall(r'[^\W\d_]{3,}', str(s or ''))
    return len(w) >= 2 and sum(x.isupper() for x in w) >= 0.8 * len(w)


TRANS_BRACKET = re.compile(r'\s\[[^\]]{3,}\]\s*$')  # 'Ihr Cyborg-Biest [Her Cyborg Beast]': the translated title in brackets
SUB_SERIES_LABEL = re.compile(r'(?i)(,\s*|\s)(book|band|teil|folge|volume|vol\.?)\s*\d+(\.\d+)?\s*$')


def sub_ok(res, truth_title, truth_sub):
    if not res: return True
    r = nkey(res)
    if r == nkey(truth_sub): return True
    if re.search(r'(?i)unabridged|ungekürzt', res): return False
    if r in nkey(f"{truth_title} {truth_sub or ''}") and r != nkey(truth_title): return True
    return False


def year_check(res, p):
    """'' = fine; else the error kind. The year may be earlier than Audible's release (original publication), never later."""
    ys = [str(p.get(k) or '')[:4] for k in ('release_date', 'issue_date', 'publication_datetime')]
    ys = [int(y) for y in ys if re.fullmatch(r'\d{4}', y)]
    if not res: return 'missing'
    if not re.fullmatch(r'\d{4}', str(res)): return 'format'
    if ys and int(res) > max(ys): return 'later than Audible'
    return ''


def fic_class(roots):
    f, n = bool(set(roots) & FIC_ROOTS), bool(set(roots) & NONFIC_ROOTS)
    return 'fiction' if f and not n else 'non-fiction' if n and not f else None


def genre_classes(tree):
    """{genre name: 'fiction' | 'non-fiction'} from the category trees (names under both kinds of root are left out)."""
    seen = {}
    def walk(c, root):
        seen.setdefault(c['name'], set()).add(root)
        for x in c.get('children') or []: walk(x, root)
    for t in tree:
        for c in t.get('categories') or []: walk(c, c['name'])
    out = {}
    for name, roots in seen.items():
        k = fic_class(roots)
        if k and not (roots - FIC_ROOTS - NONFIC_ROOTS): out[name] = k
    return out
