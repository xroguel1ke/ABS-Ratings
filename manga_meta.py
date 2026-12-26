"""F1950 - F1961 (user 2026-12-25: good metadata for the manga library, automatically, also for volumes added later): the manga libraries (MANGA_LIBRARY_IDS), a step of its own. None of the rules, lists and state files of the
audiobook and e-book libraries see a manga, and nothing here touches one of their books.
What a volume is stands in its folder ('Berserk v25 (148)', 'Vol. 96 (253)' under the series 'One Piece'): name + number (volume1950). Three free sources, each asked ONCE PER SERIES, never per volume:
  Apple Books  the exact English name of the series ('Demon Slayer' -> 'Demon Slayer: Kimetsu no Yaiba'), author, description, cover and rating of every volume
  Wikipedia    the list of chapters: first publication (the Japanese book), title and ISBN of the English edition of every volume; the series' article: the English publisher
  AniList      genres; who draws and writes (a translator beside the author at Apple is none)
Nothing is guessed: name, author and number have to agree, else the field stays as it is. A source that does not answer is no 'not found': nothing is noted, it is asked again in the next run. What a source has said about a volume is kept
(manga_meta.json) and only filled up later, never exchanged (a spoilt Wikipedia page changes no finished volume); only the rating moves. Written through abs_update / set_cover_bytes750: journal, undo, locks, brake."""
import html, json, logging, os, re, time
from collections import Counter, defaultdict
import year_origin as YO
import hand_covers as HC2620  # F2620

FILE, SRC, VER = 'manga_meta.json', 'manga1950', 1  # VER: another number = every source is asked again and its answer replaces the kept one
SOURCES = ('apple', 'wiki', 'anilist')
RENEW, MISSING, RETRY = 30 * 86400, 7 * 86400, 3600  # days until a source is asked again: as a matter of routine, because a held volume was not in its answer, after an outage
GAP = {'itunes.apple.com': 3.5, 'en.wikipedia.org': 10, 'graphql.anilist.co': 2, 'image': 1}  # seconds between two requests to one host
SECONDS, MIN_VOTES = 1500, 20
UA = 'book-metadata-check/1.0'  # generic: nothing about the user or this project
HOUSE = {'viz': 'VIZ Media', 'viz media': 'VIZ Media', 'viz communications': 'VIZ Media', 'viz media llc': 'VIZ Media', 'kodansha usa': 'Kodansha Comics', 'kodansha comics': 'Kodansha Comics', 'kodansha': 'Kodansha Comics',
         'dark horse': 'Dark Horse Comics', 'dark horse manga': 'Dark Horse Comics', 'dark horse comics': 'Dark Horse Comics'}
# the numbers of the houses in their ISBNs, for a series whose own article names none ('Dragon Ball Z' is the animated series there)
ISBNS = {'VIZ Media': ('978156931', '978159116', '97814215', '97819747'), 'Dark Horse Comics': ('978159307', '978159582', '978161655', '97815067'), 'Kodansha Comics': ('978161262', '978163236', '978164651', '978193542')}
GENRES = {'Action': 'Adventure', 'Adventure': 'Adventure', 'Comedy': 'Humorous', 'Drama': 'Drama', 'Fantasy': 'Fantasy', 'Horror': 'Horror', 'Mystery': 'Mystery', 'Psychological': 'Psychological', 'Romance': 'Romance',
          'Sci-Fi': 'Science Fiction', 'Slice of Life': 'Slice of Life', 'Supernatural': 'Supernatural', 'Thriller': 'Thriller', 'Sports': 'Sports'}
ORDER = ('Fantasy', 'Science Fiction', 'Horror', 'Mystery', 'Thriller', 'Romance', 'Adventure', 'Supernatural', 'Psychological', 'Drama', 'Humorous', 'Slice of Life', 'Sports')
LOCK = {'title': 'lock_title', 'subtitle': 'lock_subtitle', 'series': 'lock_series', 'authors': 'lock_authors', 'publishedYear': 'lock_year', 'publisher': 'lock_publisher', 'isbn': 'lock_isbn', 'language': 'lock_language',
        'genres': 'lock_genres', 'description': 'lock_description'}
_LAST, _WORKS = {}, {}
FRESH = []  # F2124: the volumes this run saw for the first time (their authors get photo and biography in the same run)
fold = YO.fold


class Away(Exception):
    """The source did not answer (or not with an answer): nothing may be concluded from it."""


# ---------------------------------------------------------------- what the folder says
RE_VOL = re.compile(r"^(?P<n>.*?)[\s,:_–-]*\b(?:v|vols?|volume|band|bd)[\s._]*0*(?P<v>\d{1,4}(?:\.\d+)?)$", re.I)
RE_BARE = re.compile(r'^(?P<n>.*\D)[\s,:_–-]+0*(?P<v>\d{1,3}(?:\.\d+)?)$')


# another edition or another kind of book under the name of the series: its numbers are not those of the volumes ('One Piece (Omnibus) v01' holds volumes 1 - 3)
RE_SPECIAL = re.compile(r"(?i)\b(?:omnibus|[2-9][ -]?in[ -]?1|box(?:ed)?[ -]?set|deluxe|collector['’]?s|(?:full|digital(?:ly)?|complete)[ -]colou?r(?:ed)?|colou?r(?:ed)? (?:edition|version|walk)|(?:perfect|master|kanzenban|anniversary|ultimate|big) edition"
                        r"|vizbig|kanzenban|light[ -]?novels?|(?:art|guide|data|fan)[ -]?book)\b|\(novels?\)")
RE_PART = re.compile(r'(?i)(?:\d\s*(?:-|–|—|\+|&|to|bis)\s*(?:v|vol\.?|volume|band)?\s*\d+|\b(?:chapters?|ch|kapitel|episodes?|parts?|acts?)[\s._]*\d+(?:\.\d+)?)\s*(?:[(\[][^()\[\]]*[)\]]\s*)?$')  # 'v01-03' (several volumes), 'Chapter 1044'


def special1951(it):
    """Why this is no single volume of the series, or ''."""
    m = it.get('media') or {}; md = m.get('metadata') or {}; folder = os.path.basename(str(it.get('path') or '').rstrip('/')); file = os.path.splitext(str((((m.get('ebookFile') or {}).get('metadata')) or {}).get('filename') or ''))[0]
    for x in (folder, md.get('title'), file, *(s.get('name') for s in md.get('series') or [] if isinstance(s, dict))):
        if h := RE_SPECIAL.search(str(x or '')): return f"another edition or kind of book ('{h[0]}')"
    return next(('several volumes or a chapter' for x in (folder, md.get('title')) if RE_PART.search(str(x or ''))), '')


def split_volume(text):
    """'Berserk v25 (148)' -> ('Berserk', '25'); 'Vol. 96' -> ('', '96'); no number: None."""
    t = re.sub(r'\s*[(\[][^()\[\]]*[)\]]\s*$', '', str(text or '').strip()).strip()
    m = RE_VOL.match(t) or RE_BARE.match(t)
    return (m['n'].strip(' ,:_-–'), YO.number(m['v'])) if m else None


def volume1950(it):
    """-> (names the series may have, best first; number) or (names, None) when the folder and the title name two numbers."""
    md = (it.get('media') or {}).get('metadata') or {}; folder = split_volume(os.path.basename(str(it.get('path') or '').rstrip('/'))); title = split_volume(md.get('title'))
    sers = [s for s in md.get('series') or [] if isinstance(s, dict) and s.get('name')]
    names = [x for x in dict.fromkeys([(folder or ('',))[0], *([title[0]] if title else []), *(s['name'] for s in sers)]) if x]
    if folder and title and folder[1] != title[1] or special1951(it): return names, None
    if folder and folder[0]: k = lambda x: fold(x).replace(' ', ''); names = [x for x in names if k(x).startswith(k(folder[0]))]  # the folder names the series: 'Tokyo Ghoul re v01' in the ABS series 'Berserk' is no Berserk
    got = folder or title  # the number in ABS is no proof: 'Demon Slayer Vol18' stood at 17, 'Attack on Titan v17' at 19
    return names, got[1] if got else None


# ---------------------------------------------------------------- requests
def ask(host, url, **kw):
    """One request to a free source, spaced per host -> the answer (JSON), or Away."""
    import requests
    w = GAP[host] - (time.monotonic() - _LAST.get(host, -99))
    if w > 0: time.sleep(w)
    for again in (True, False):
        try: r = (requests.post if 'json' in kw else requests.get)(url, headers={'User-Agent': UA}, timeout=60, **kw)
        except requests.RequestException as e: raise Away(type(e).__name__)
        finally: _LAST[host] = time.monotonic()
        if r.status_code != 429 or not again: break
        time.sleep(40)  # too fast: one break, one more try
    if r.status_code != 200: raise Away(f'HTTP {r.status_code}')
    try: return r.json()
    except ValueError: raise Away('no JSON')


# ---------------------------------------------------------------- people
def person(n):
    """'Kentarou Miura' = 'Kentaro Miura' = 'MIURA Kentarō'."""
    return frozenset(re.sub(r'oo|ou', 'o', w).replace('uu', 'u') for w in fold(n).split())


def people(text): return [x for x in (p.strip() for p in re.split(r'\s*(?:,|&|;|\band\b)\s*', str(text or ''))) if x]


# ---------------------------------------------------------------- Apple Books
RE_TRACK = re.compile(r'^(?P<n>.+?),?\s+(?:vol\.?|volume)\s*0*(?P<v>\d{1,4}(?:\.\d+)?)$', re.I)


def english_isbn(v):
    """An ISBN-13 of the English-language area with the right check digit, else ''."""
    v = YO.isbn13(v); ok = len(v) == 13 and v.isdigit() and sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(v)) % 10 == 0
    return v if ok and v.startswith(('9780', '9781', '9798')) else ''


def english(text):
    w = Counter(re.findall(r'[a-zà-ÿ]+', str(text or '').lower())); return sum(w[x] for x in ('the', 'and', 'of', 'to', 'in', 'is', 'his', 'with')) * 8 >= sum(w.values()) > 8


def apple_rows(res, authors):
    """The shop's entries -> {name of the series: {number: entry}}: English volumes of our author."""
    out = defaultdict(dict); ours = {person(a) for a in authors}
    for x in res:
        if not isinstance(x, dict) or x.get('kind', 'ebook') != 'ebook' or not {person(p) for p in people(x.get('artistName'))} & ours: continue
        name = re.sub(r'(?i)\s*\(manga\)$', '', ' '.join(str(x.get('trackName') or '').split())); m = RE_TRACK.match(name) or RE_BARE.match(name)
        f = re.search(r'/(\d{13})[^/]*/[^/]*$', str(x.get('artworkUrl100') or ''))
        kind = [str(g) for g in x.get('genres') or []]
        if RE_SPECIAL.search(name) or 'Light Novels' in kind or kind and not re.search(r'(?i)manga|comic|graphic', kind[0]): continue  # the novel of the same name and author ('The Apothecary Diaries'): it is filed under Manga, too, only the first genre counts (F1292)
        if not m or (not english_isbn(f[1]) if f else not english(x.get('description'))): continue  # the publisher's file is named after the ISBN: 978-2 / 978-3 ... are other languages; without one the text shows it
        n, old = YO.number(m['v']), None
        if (old := out[m['n'].strip()].get(n)) and (old.get('userRatingCount') or 0) >= (x.get('userRatingCount') or 0): continue
        out[m['n'].strip()][n] = x
    return out


def pick_name(names, rows, held):
    """The shop's series that is ours: the same name, or the only one that goes on behind ours ('Demon Slayer' -> 'Demon Slayer: Kimetsu no Yaiba', not '... Kimetsu Academy') and has our volumes."""
    for n in names:
        same = [r for r in rows if fold(r) == fold(n)]
        if any(v in rows[b] and rows[a][v].get('description') != rows[b][v].get('description') for i, a in enumerate(same) for b in same[i + 1:] for v in rows[a]): return None  # two series of one name: no proof which is ours
        if same: return max(same, key=lambda r: len(rows[r]))
    for n in names:
        more = [r for r in rows if fold(n) and re.match(rf'{re.escape(fold(n))} ', fold(r)) and re.search(r'[:–—-]', r) and held <= set(rows[r])]
        if len({fold(r) for r in more}) == 1 and len(held) > 1: return more[0]
    return None


def shadow1952(names, name, authors):
    """'Overlord' -> 'Overlord: The Undead King Oh!': the longer name is a series beside ours when AniList knows a manga of this author under the short name alone."""
    d = ask('graphql.anilist.co', 'https://graphql.anilist.co', json={'query': Q, 'variables': {'n': names[0]}}); media = ((d.get('data') or {}).get('Page') or {}).get('media'); ours = {person(a) for a in authors}
    if not isinstance(media, list): raise Away('no list')
    for m in media:
        t = {fold(x) for x in [(m.get('title') or {}).get('english'), (m.get('title') or {}).get('romaji'), *(m.get('synonyms') or [])] if x}
        if m.get('format') == 'MANGA' and ours & {person(e['node']['name']['full']) for e in (m.get('staff') or {}).get('edges') or []} and t & {fold(n) for n in names} and fold(name) not in t: return True
    return False


def ask_apple(names, authors, held):
    """-> {'name', 'vols': {number: {...}}} or {'name': None}."""
    find = lambda t, k: ask('itunes.apple.com', 'https://itunes.apple.com/search', params={'term': t, 'media': 'ebook', 'entity': 'ebook', 'country': 'us', 'limit': k}).get('results')
    res = find(f'{names[0]} {authors[0]}', 200)
    if not isinstance(res, list): raise Away('no list')
    rows = apple_rows(res, authors); name = pick_name(names, rows, held)
    if not name or not any(fold(n) == fold(name) for n in names) and shadow1952(names, name, authors): return {'name': None, 'vols': {}}
    for n in sorted(held - set(rows[name]), key=float)[:10]:  # more volumes than one answer holds (200)
        one = apple_rows(find(f'{name} Vol. {n} {authors[0]}', 25) or [], authors)
        for k in one:
            if fold(k) == fold(name): rows[name].update({v: x for v, x in one[k].items() if v not in rows[name]})
    seen = Counter(person(p) for x in rows[name].values() for p in people(x.get('artistName')))
    vols = {n: {'au': people(x.get('artistName')), 'main': [p for p in people(x.get('artistName')) if 2 * seen[person(p)] >= len(rows[name])], 'desc': str(x.get('description') or ''), 'en': str(x.get('releaseDate') or '')[:10],
                'cov': str(x.get('artworkUrl100') or ''), 'r': [x.get('averageUserRating'), x.get('userRatingCount') or 0]} for n, x in rows[name].items()}
    if '0' in vols and fold(rows[name]['0'].get('trackName')) == fold(f'{name} 0'): vols['0']['own'] = f'{name} 0'  # F1951: 'Jujutsu Kaisen 0' is its title, no 'Vol. 0'
    ours = next((n for n in names if n.lower() == name.lower() and n not in (n.upper(), n.lower())), None)  # only the capitals differ: the folder's ('That Time I Got', the shop has 'I got')
    return {'name': ours or name, 'vols': vols}


# ---------------------------------------------------------------- the text of a volume
RE_PITCH = re.compile(r"(?i)^(?:for mature readers\W*|(?:over |more than )?millions of copies\b.*|from (?:the )?creator\b.*|(?:created|written|illustrated)(?: and \w+)? by [\w .'’-]+?,? <?.*\b(?:is|delivers|continues|has|brings|fires)\b.*|(?:a |the )?(?:#1 |new york times|usa today)\b.*"
                      r"|winner of\b.*|now an? .*\b(?:anime|series|film)\b.*|anime season \d.*|one of the most popular .*\bmanga series\b.*|the inspiration for .*\b(?:anime|films?|tv series)\b.*|new .*\banime\b.*\bto air\b.*|[\x22“”][^\x22“”]*[\x22“”]\s*[—–-].*|final volume\W*|.*\b(?:contains|includes) mature content\b.*|.*\bcollects? [\w ]*volumes? \d+.*)$", re.S)


def text1954(d):
    """The shop's text -> the text of the volume as HTML: without age notes, sales figures, praise and the publisher's lines about the whole series; a headline in capitals gets its own line."""
    d = html.unescape(str(d or '')).replace('\xa0', ' '); d = re.sub(r'(?i)</p>\s*<p>', '<br><br>', re.sub(r'\s*\n\s*', ' ', d)); d = re.sub(r'(?i)</?(?!br\b|i\b|em\b)[a-z][^>]*>', '', d)
    d = re.split(r'(?:\s\?)*\s*PRAISE FOR\b', d)[0]; d = re.sub(r'(?:\s\?)+(?=\s|$)', ' ', d); d = re.sub(r'\s*\(Rated [^)]*\)', '', d); out = []  # ' ? ?': a lost sign of the shop's
    plain = lambda s: re.sub(r'<[^>]+>', '', s).strip()
    for p in re.split(r'(?i)(?:\s*<br\s*/?>\s*){2,}', d):
        p = re.sub(r'(?<=[a-z][.!?…])(?=[A-Z][a-z])', ' ', ' '.join(p.split())); p = re.sub(r'(?i)^(?:<br\s*/?>\s*)+|(?:\s*<br\s*/?>)+$', '', p)
        if not plain(p) or RE_PITCH.match(plain(p)): continue
        p = re.sub(r"\s*(?:Winner of the \d{4}|Nominated for the|Now an anime)[^.!?]*[.!?]$", '', p)
        p = re.sub(r"(?:(?<=[.!?…])|(?<=[.!?…] ))The megahit [^.!?]*\banime\b[^.!?]*[.!?]$", '', p).strip()
        m = re.match(r"([\"“][A-Z][A-Z '’,!?.-]+[\"”]|[A-Z]{6,})\s+(?=[A-Z][a-z])", p) or re.match(r"((?:[A-Z0-9][A-Z0-9'’,:\-…]*[?!.…]*\s+){1,7}[A-Z0-9][A-Z0-9'’,:\-…]+[?!.…]*)(?:\s+|\s*<br\s*/?>\s*)(?=[\"“'‘]?[A-Z][a-z’']|[\"“'‘]?A [a-z]|I )", p)
        if m and (len(m[1].split()) > 1 or m[1].isalpha()): p = f"{m[1].strip()}<br>{p[m.end():].strip()}"
        elif out and plain(out[-1]).isupper() and len(plain(out[-1])) < 60: out[-1] += '<br>' + p; continue
        out.append(p)
    if len(out) == 1 and '<br>' not in out[0]: return out[0]
    return ''.join(f'<p>{x}</p>' for x in out)


def texts(vols):
    """{number: text}: a text that stands at two volumes, or tells the series and not the volume, is none."""
    key = lambda t: re.sub(r'\W+', '', re.sub(r'<[^>]+>', '', t)).lower()
    out = {n: text1954(v.get('desc')) for n, v in vols.items()}; c = Counter(key(t) for t in out.values() if t)
    return {n: t for n, t in out.items() if len(key(t)) >= 60 and c[key(t)] == 1}


# ---------------------------------------------------------------- Wikipedia
RE_LIST = re.compile(r'^lists? of (.+?) (?:manga )?(?:chapters|volumes)$')
PLAIN = {'volumes', 'volume list', 'list of volumes', 'manga', 'chapters', 'manga volumes', 'main series', 'tankobon volumes', 'publication', 'media', 'manga chapters', 'chapter list', 'volumes and chapters', 'release', 'list of chapters'}


def page_name(title): return (lambda f: (m[1] if (m := RE_LIST.match(f)) else f))(fold(re.sub(r'\s*\([^)]*\)\s*$', '', title)))


def own_list(name, title, heads):
    """This list stands for the main volumes of our series: the page is ours and every heading says nothing, or the last heading is our name; never the novels, a spin-off or another edition."""
    n, hs = fold(name), [fold(h) for h in heads]
    if any(re.search(r'\bnovels?\b|\banime\b', h) for h in hs): return False
    return page_name(title) == n and all(h in PLAIN or h == n for h in hs) or bool(hs) and hs[-1] == n


def rows_of(name, title, text):
    """{number: {'y', 'sub', 'isbn'}} of an article."""
    t = YO._clean(text); heads, out, bad = [], {}, set()
    for m in YO.RE_TOKEN.finditer(t):
        if m.group(1): lv = len(m.group(1)); heads = [h for h in heads if h[0] < lv] + [(lv, YO.plain(m.group(2)))]; continue
        if '/' in m.group(3) or not own_list(name, title, [h for _, h in heads]): continue
        f = YO._fields(YO._template(t, m.start()) or ''); n = YO.number(f.get('VolumeNumber')); y, l = YO.years(f.get('OriginalRelDate') or f.get('RelDate')), YO.years(f.get('LicensedRelDate'))
        if not n: continue
        sub = YO.plain(f.get('LicensedTitle') or (f.get('Title') if f.get('LicensedRelDate') and not re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', f.get('Title') or '') else ''))
        sub = re.sub(r'\s+\([^()]*\)$', '', re.sub(r'\s*;.*', '', sub)).strip() if sub else ''  # 'The Monkey King (Son Goku and Friends)': in brackets what the Japanese title says
        isbn = [x for x in (english_isbn(i) for i in YO.isbns(f.get('LicensedISBN'))) if x]
        if re.fullmatch(r'["“][^"“”]*["”]', sub): sub = sub[1:-1].strip()
        row = {'y': y[0] if y and (not l or y[0] <= l[0]) else None, 'sub': sub if l and re.search(r'[A-Za-z0-9]', sub) else '', 'isbn': isbn[0] if len(isbn) == 1 else ''}
        if n in out and out[n] != row: bad.add(n)
        out[n] = row
    return {n: r for n, r in out.items() if n not in bad}


def sane(rows):
    """Years that go back between two volumes that agree, and an ISBN that stands twice, are typing errors: not used."""
    rows = {n: dict(r) for n, r in rows.items()}; line = [n for n in sorted(rows, key=float) if float(n) >= 1 and float(n).is_integer() and rows[n]['y']]
    for a, b, c in zip(line, line[1:], line[2:]):
        if rows[a]['y'] and rows[a]['y'] <= rows[c]['y'] and not rows[a]['y'] <= rows[b]['y'] <= rows[c]['y']: rows[b]['y'] = None
    twice = Counter(r['isbn'] for r in rows.values())
    for r in rows.values():
        if r['isbn'] and twice[r['isbn']] > 1: r['isbn'] = ''
    return rows


def wiki_pages(titles, work=None):
    """{title: text} of the articles that exist (redirects followed). work: gets {title: the article's Wikidata entry}."""
    d = ask('en.wikipedia.org', YO.URL, params={'action': 'query', 'prop': 'revisions|pageprops', 'ppprop': 'wikibase_item', 'rvprop': 'content', 'rvslots': 'main', 'format': 'json', 'formatversion': '2', 'redirects': '1', 'titles': '|'.join(titles[:50])})
    if not isinstance((d.get('query') or {}).get('pages'), list): raise Away('no pages')
    if d.get('continue'): raise Away('answer cut')
    if work is not None: work.update({p['title']: (p.get('pageprops') or {}).get('wikibase_item') or '' for p in d['query']['pages']})
    return {p['title']: p['revisions'][0]['slots']['main']['content'] for p in d['query']['pages'] if not p.get('missing') and p.get('revisions')}


def house(text):
    """The publisher of the English edition from the article's infobox (the first {{English manga publisher | NA = ...}})."""
    for m in re.finditer(r'\{\{\s*English manga publishers?\s*\|', text, re.I):
        t = YO._template(text, m.start()) or ''; f = YO._fields(t); pair = re.search(r'\|\s*\[\[[^\]|]*\|\s*NA\s*\]\][^|{}\[]*(?:\[\[[^\]]*\]\][^|{}\[]*)*\|\s*((?:\[\[[^\]]*\]\]|[^|{}\[])+)', t)  # '| [[Northern America|NA]]/[[United Kingdom|UK]]|[[Viz Media]]': place and house in turn
        p = [x for x in re.split(r'\s*;\s*|\s*,\s*', YO.plain(f.get('NA') or (pair[1] if pair else ''))) if x]
        if p:
            x = re.sub(r'\s*\([^)]*\)$', '', p[-1]); f = f' {fold(x)} '  # several: the last one is today's
            return HOUSE.get(f.strip()) or ('' if any(f' {h} ' in f for h in HOUSE) else x)  # 'Viz Media Yen Press': two houses without a sign between them
    return ''


def ask_wiki(name, authors, held):
    work = {}; pages = wiki_pages([f'List of {name} chapters', f'Lists of {name} chapters', f'List of {name} manga volumes', f'List of {name} volumes', f'{name} (manga)', name], work)
    about = lambda t, x: page_name(t) == fold(name)
    more = {re.sub(r'\s+', ' ', x.strip()) for t, x in pages.items() for x in re.findall(r'(?:\[\[|\{\{\s*:|\{\{\s*main\s*\|)\s*(Lists? of [^\]|{}#\[]+?(?:chapters|volumes)(?: \([^()]*\))?)\s*(?=[\]|}#])', x) if page_name(x) == fold(name)} - set(pages)
    if more: pages.update(wiki_pages(sorted(more)))
    mine = {t: x for t, x in pages.items() if about(t, x)}; words = {w for x in mine.values() for w in fold(YO.plain(x[:20000])).split()}
    if not any({w for w in fold(a).split()} <= words for a in authors): return {'pub': '', 'q': '', 'vols': {}}  # another work of that name
    rows, bad = {}, set()
    for t, x in pages.items():
        for n, r in rows_of(name, t, x).items():
            if rows.setdefault(n, r) != r: bad.add(n)
    rows = {n: r for n, r in rows.items() if n not in bad}
    if extra := sorted((n for n in held - set(rows)), key=float)[:5]:  # a volume with an article of its own ('Jujutsu Kaisen 0'), a list without a number
        for t, x in wiki_pages([f'{name} {n}' for n in extra]).items():
            n = next((n for n in extra if fold(t) == fold(f'{name} {n}')), None)
            if n and len(ls := [l for l in YO.parse(t, x)['lists']]) == 1 and len(ls[0]['v']) == 1 and any(set(fold(a).split()) <= set(fold(x[:20000]).split()) for a in authors):
                v = ls[0]['v'][0]; i = [y for y in map(english_isbn, v['i']) if y]
                if v['n'] in ('', n) and v['o']: rows[n] = {'y': v['o'][0], 'sub': '', 'isbn': i[0] if len(i) == 1 else ''}
    pub = next((p for t in sorted(mine, key=lambda t: '(manga)' not in t) if (p := house(mine[t]))), '')
    q = next((work[t] for t in sorted(mine, key=lambda t: '(manga)' not in t) if work.get(t) and not RE_LIST.match(fold(t))), '')
    return {'pub': pub, 'q': q, 'vols': sane(rows)}


# ---------------------------------------------------------------- AniList
Q = 'query($n:String){Page(perPage:10){media(search:$n,type:MANGA){id title{romaji english} synonyms format genres staff(perPage:25){edges{role node{name{full}}}}}}}'
RE_MAKER, RE_HELPER = re.compile(r'(?i)\b(?:story|art|original|supervisor|illustration)\b'), re.compile(r'(?i)touch|letter|translat|edit|assist|design')


def ask_anilist(name, authors):
    d = ask('graphql.anilist.co', 'https://graphql.anilist.co', json={'query': Q, 'variables': {'n': name}}); ours = {person(a) for a in authors}
    media = ((d.get('data') or {}).get('Page') or {}).get('media')
    if not isinstance(media, list): raise Away('no list')
    def makers(m): return [e['node']['name']['full'] for e in (m.get('staff') or {}).get('edges') or [] if RE_MAKER.search(e.get('role') or '') and not RE_HELPER.search(e.get('role') or '')]
    mine = [m for m in media if m.get('format') == 'MANGA' and ours & {person(p) for p in makers(m)}]
    names = lambda m: [fold(x) for x in [m['title'].get('english'), m['title'].get('romaji'), *(m.get('synonyms') or [])] if x]
    hit = next((m for m in mine if fold(name) in names(m)), None) or next((m for m in mine if any(fold(name).startswith(x + ' ') for x in names(m)[:2])), None)  # 'Dragon Ball Z' is the second half of 'Dragon Ball'
    if not hit: return {'genres': [], 'makers': []}
    g = {GENRES[x] for x in hit.get('genres') or [] if x in GENRES}
    return {'genres': [x for x in ORDER if x in g], 'makers': makers(hit)}


# ---------------------------------------------------------------- one series
def asked(s, src, held, now, known=None):
    """Is this source due for this series?"""
    a = (s.get('src') or {}).get(src) or {}
    if a.get('v') != VER or not a.get('t'): return now - a.get('away', 0) > RETRY
    lack = held - set(a.get('had') or [])
    return now - a['t'] > RENEW or bool(lack - set(a.get('for') or [])) and now - a.get('away', 0) > RETRY or bool(lack) and now - a['t'] > MISSING


def learn(s, names, authors, held, now=None):
    """Asks what is due, keeps what it says. s: the kept record of the series (changed in place). -> names of the sources that did not answer"""
    now = now or int(time.time()); away = []; src = s.setdefault('src', {}); vols = s.setdefault('vols', {})
    def take(k, fn):
        if not asked(s, k, held, now): return None
        try: d = fn()
        except Away as e: away.append(f'{k} ({e})'); src.setdefault(k, {})['away'] = now; return None
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e: away.append(f'{k} (answer not understood: {type(e).__name__})'); src.setdefault(k, {})['away'] = now; return None
        fresh = (src.get(k) or {}).get('v') != VER; got = d.get('vols') if 'vols' in d else {n: 1 for n in held}
        src[k] = {'v': VER, 't': now, 'had': sorted(set(got) & held, key=float), 'for': sorted(held, key=float)}
        for n, v in (d.get('vols') or {}).items():
            old = vols.setdefault(n, {})
            for f, x in v.items():
                if x not in (None, '', []) and (fresh or f == 'r' or old.get(f) in (None, '', [])): old[f] = x
        return d
    if (d := take('apple', lambda: ask_apple(names, authors, held))) and d['name']: s.setdefault('name', d['name'])
    name = s.get('name')
    if not name: return away
    if (d := take('wiki', lambda: ask_wiki(name, authors, held))) is not None: s['pub'], s['q'] = s.get('pub') or d['pub'], s.get('q') or d['q']
    if d := take('anilist', lambda: ask_anilist(name, authors)): s['genres'], s['makers'] = d['genres'] or s.get('genres') or [], d['makers'] or s.get('makers') or []
    return away


def digits1951(s, held, titles):
    """How many digits the numbers in the titles have: as many as the series HAS volumes, never fewer than before (ABS sorts titles letter by letter: 'Vol. 100' would stand before 'Vol. 11'). None: not known yet."""
    whole = {int(n) for n in s.get('vols') or {} if '.' not in n and int(n) > 0}; top = max([len(whole), *(int(float(n)) for n in held)])
    old = [len(m[1]) for t in titles if (m := re.fullmatch(re.escape(s.get('name') or '') + r', Vol\. (\d+)', str(t or '')))]
    s['digits'] = max(2, len(str(top)), s.get('digits') or 0, *old)
    return None if 60 <= top < 100 and s['digits'] < 3 and not ((s.get('src') or {}).get('wiki') or {}).get('t') else s['digits']  # the list of all volumes has not answered yet: no title that is another one an hour later


def wanted(s, n, width, cur, A):
    """The values of volume n: {field: value}, only what is proven."""
    v, name = (s.get('vols') or {}).get(n) or {}, s.get('name')
    if not name or not v: return {}
    pad = n if '.' in n else n.zfill(width or 0); out = {**({'title': v.get('own') or f'{name}, Vol. {pad}'} if width or v.get('own') else {}), 'series': [{'name': name, 'sequence': n}], 'language': 'English'}
    if v.get('sub') and fold(v['sub']) != fold(name): out['subtitle'] = v['sub']
    if v.get('y'): out['publishedYear'] = str(v['y'])
    if v.get('isbn'): out['isbn'] = v['isbn']
    i = [x['isbn'] for x in s['vols'].values() if x.get('isbn')]  # the ISBNs first: the article of 'That Time I Got Reincarnated as a Slime' names the house of the novels
    if pub := next((h for h, p in ISBNS.items() if i and all(x.startswith(p) for x in i)), '') or s.get('pub'): out['publisher'] = pub
    if s.get('genres'): out['genres'] = [*s['genres'], 'Manga']
    makers = {person(p): p for p in s.get('makers') or []}; have = [p for p in cur.get('authors') or [] if p]
    au = [p for p in v.get('au') or [] if (person(p) in makers if makers else p in (v.get('main') or []))]; au = [makers.get(person(p), p) if p.isupper() else p for p in au]  # a translator beside the author ('Duane Johnson', 'Akira Watanabe') is none
    if au and makers: au += [p for p in have if person(p) in makers and person(p) not in {person(x) for x in au}]  # the shop names one of two ('Death Note': only the writer)
    if au and (makers or {person(p) for p in have} <= {person(p) for p in au}): out['authors'] = au
    t = texts(s['vols']).get(n) or A.RB.without(cur.get('description') or ''); val, k = (v.get('r') or [None, 0])[:2]
    if val and k >= max(MIN_VOTES, A.RATING_MIN_COUNT or 0):
        L = A.LABELS.get(A.RATING_LABELS, A.LABELS['en']); block = '<br>'.join([f"{A.BLOCK_RULE} {L['head']} {A.BLOCK_RULE}", f'Apple Books ({k}):', f"🏆 {A.moon_rating(A.r1(val))} {A.r1(val)} / 5 - {L['rating']}", A.BLOCK_END])
        t = A.RB.join(t, block, A.RATING_POSITION)
    if t: out['description'] = t
    return out


def now_of(md):
    """The values of a book as wanted() writes them."""
    o = {f: md.get(f) or '' for f in ('title', 'subtitle', 'publishedYear', 'publisher', 'isbn', 'language', 'description')}
    o['authors'] = [a.get('name') if isinstance(a, dict) else a for a in md.get('authors') or []]; o['genres'] = list(md.get('genres') or [])
    o['series'] = [{'name': x.get('name'), 'sequence': str(x.get('sequence') or '')} for x in md.get('series') or [] if isinstance(x, dict)]
    return o


def same(A, f, a, b):
    """One value in two forms: ABS keeps a text with its own line breaks and entities; the order of genres says nothing."""
    if f == 'description': return A.normalize_desc(a or '') == A.normalize_desc(b or '')
    return sorted(a or []) == sorted(b or []) if f == 'genres' else a == b


def changes(A, key, want, cur, note, tags):
    """What is to be written: {field: value}. A field this step has filled once and that says something else today was changed (or undone) by the owner: it stays his."""
    from abs_series import expand_locks
    locks = expand_locks({t.strip() for t in tags or [] if isinstance(t, str)}); out = {}
    if 'lock_all' in locks: return {}
    mine, yours = note.get('w') or {}, A.MANUAL_FIELDS.get(key) or {}
    for f, v in want.items():
        if same(A, f, cur[f], v) or LOCK[f] in locks or f == 'subtitle' and 'lock_title' in locks: continue
        if f in yours or f in mine and not same(A, f, cur[f], mine[f]): continue
        if note.get('n') and f not in mine and cur[f] and (f not in (note.get('o') or {}) or not same(A, f, cur[f], note['o'][f])): continue  # it came after our first look, and not from us
        out[f] = v
    return out


# ---------------------------------------------------------------- covers
def cover_url(u): return re.sub(r'/\d+x\d+bb\.(?:jpg|png)$', '/2000x2000bb.jpg', u) if re.search(r'/\d+x\d+bb\.(?:jpg|png)$', str(u or '')) else ''


def cover1957(E, have, new):
    """-> why the new cover is taken, or ''. The same picture stays unless the new one is clearly larger."""
    a, b = E.image_size742(have) if have else None, E.image_size742(new)
    if not b or E.cover_bad750(new) and E.cover_bad750(new) != 'text-like' or b[1] < 1000: return ''
    if not a: return 'no cover'
    if not E.same_picture763(have, new, 32): return 'another picture'  # of 256: the French Tokyo Ghoul 12 lies 38 away, the same cover in another scan 0 to 32
    return f'larger ({a[0]}x{a[1]})' if a[1] * 1.25 < b[1] else ''


def cover_step(A, E, lib, it, url, note, dry):
    """One look per volume and picture of the shop. -> True when a cover was (would be) set"""
    import requests
    from abs_series import expand_locks
    iid, key, title = it['id'], f"{lib}_{it['id']}", it['media']['metadata'].get('title')
    if not url or note.get('cv') == url or A.cover_undone(key) or it['media'].get('coverPath') and HC2620.chosen(A, key) or {'lock_cover', 'lock_all'} & expand_locks({t.strip() for t in it['media'].get('tags') or [] if isinstance(t, str)}): return False
    w = GAP['image'] - (time.monotonic() - _LAST.get('image', -99))
    if w > 0: time.sleep(w)
    try:
        r = requests.get(url, headers={'User-Agent': UA}, timeout=60); _LAST['image'] = time.monotonic()
        if r.status_code != 200 or r.content[:3] != b'\xff\xd8\xff': raise Away(f'HTTP {r.status_code}')
        have = A.abs_session.get(f'{A.ABS_URL}/api/items/{iid}/cover', params={'raw': 1}, timeout=60)
        if have.status_code not in (200, 404): raise Away(f'ABS HTTP {have.status_code}')
    except (requests.RequestException, Away) as e: raise Away(f'cover: {e}')
    why = cover1957(E, have.content if have.status_code == 200 else None, r.content)
    if why and not E.set_cover_bytes750(iid, key, title, r.content, SRC, have.status_code == 200): return False
    if why: logging.info(f"        🖼️ Cover of '{title}': {why}")
    note['cv'] = url
    return bool(why)


def works1958(A, key):
    """F1958: the Wikidata entry of the series this volume belongs to: it names the author for the author task (F1680 finds photo and biography there)."""
    path = os.path.join(A.SCRIPT_DIR, FILE); t = os.path.getmtime(path) if os.path.exists(path) else 0
    if _WORKS.get('t') != (path, t):
        d = (A.rw_json(path, track=False) if t else {}) or {}; _WORKS.clear()
        _WORKS.update(t=(path, t), q={f"{x.get('lib')}_{i}": q for i, x in (d.get('items') or {}).items() if (q := ((d.get('series') or {}).get(x.get('s')) or {}).get('q'))})
    return [q] if (q := _WORKS['q'].get(key)) else []


# ---------------------------------------------------------------- the step
def recall1961(A, notes, its):
    """The state file is lost or damaged: what this step wrote stands in the journal. Without it every volume would be new - free of the brake, and your own values would be overwritten."""
    keys = {}
    for l in A.journal_lines(A.CHANGES_FILE, f'"{SRC}"') if os.path.exists(A.CHANGES_FILE) else ():
        try: e = json.loads(l)
        except ValueError: continue
        if isinstance(e, dict) and e.get('source') == SRC and not e.get('dry_run') and e.get('field') in LOCK: keys.setdefault(e.get('key'), {})[e['field']] = e.get('new')
    n = 0
    for lib, it in its:
        w = keys.get(f"{lib}_{it['id']}")
        if not w or (notes.get(it['id']) or {}).get('n'): continue
        w = {f: [p.get('name') if isinstance(p, dict) else p for p in v or []] if f == 'authors' else [{'name': x.get('name'), 'sequence': str(x.get('sequence') or '')} for x in v or [] if isinstance(x, dict)] if f == 'series' else v for f, v in w.items()}
        notes.setdefault(it['id'], {'lib': lib}).update(w=w, n=1); n += 1
    if n: logging.warning(f'   📚 Manga: {FILE} was lost - what was written on {n} volumes is taken from the journal')


def books(A, lib):
    """The whole records of a library (the short listing has no series numbers)."""
    its = A.abs_session.get(f'{A.ABS_URL}/api/libraries/{lib}/items', params={'limit': 0}, timeout=120).json()['results']; __import__('new_books').note(lib, its); ids = [x['id'] for x in its if not x.get('isMissing')]; out = []  # F2261
    for i in range(0, len(ids), 50): out += A.abs_session.post(f'{A.ABS_URL}/api/items/batch/get', json={'libraryItemIds': ids[i:i + 50]}, timeout=120).json()['libraryItems']
    return out


def groups(its):
    """{(name, author): [(number, item)]} and what could not be placed."""
    g, odd = defaultdict(list), []
    for it in its:
        names, n = volume1950(it); au = [a['name'] for a in it['media']['metadata'].get('authors') or [] if a.get('name')]
        if n is None or not names or not au: odd.append((it, 'folder and title name two numbers' if names and au and split_volume(it['media']['metadata'].get('title')) else 'no series name, volume number or author') if not (sp := special1951(it)) else (it, sp)); continue
        g[fold(names[0]), person(au[0])].append((n, it, names, au))
    return g, odd


def report(name, vols, st):
    """Gaps and doubles of a series, for the log."""
    c = Counter(n for n, *_ in vols); whole = {int(n) for n in c if '.' not in n}
    gap, two = [str(x) for x in range(1, max(whole or {0})) if x not in whole], [n for n, k in c.items() if k > 1]
    if gap: st['gaps'] += len(gap); logging.info(f"        ℹ️ {name}: missing between the volumes: {', '.join(gap)}")
    if two: st['doubles'] += len(two); logging.warning(f"        ⚠️ {name}: volume {', '.join(sorted(two, key=float))} is there twice")
    return set(two)


def one_series(A, E, BR, lib, key, vols, s, notes, st, dry, live, t0, save):
    """All held volumes of one series."""
    held = {n for n, *_ in vols}; FRESH.extend(f"{lib}_{it['id']}" for _, it, *_ in vols if not (notes.get(it['id']) or {}).get('s'))
    for _, it, *_ in vols: notes.setdefault(it['id'], {'lib': lib})['s'] = key  # seen: the quick mode starts no run for it any more
    names = list(dict.fromkeys(x for _, _, ns, _ in vols for x in ns)); au = list(dict.fromkeys(x for *_, aus in vols for x in aus))
    if A.map_language(next((l for _, it, *_ in vols if (l := it['media']['metadata'].get('language'))), 'English')) != 'English': st['other_language'] += len(vols); return  # the sources speak of the English edition
    if away := learn(s, names, au, held): st['away'] += len(away); logging.warning(f"        ⚠️ {names[0]}: no answer from {', '.join(away)} - again next run")
    save(); twice = report(s.get('name') or names[0], vols, st)
    if not s.get('name'): st['unknown'] += len(vols); logging.warning(f"        ⚠️ {names[0]}: not found at Apple Books under this name and author - left as it is"); return
    width = digits1951(s, held, [it['media']['metadata'].get('title') for _, it, *_ in vols])
    for n, it, *_ in sorted(vols, key=lambda x: float(x[0])):
        iid, k = it['id'], f"{lib}_{it['id']}"; md = it['media']['metadata']; cur = now_of(md); note = notes.setdefault(iid, {'lib': lib}); note.pop('odd', None); first = not note.get('n')
        if first: BR.RUN.added[k] = time.time()  # new to this step: its first values are no mass change (F922); every later one counts
        up = changes(A, k, wanted(s, n, width, cur, A), cur, note, it['media'].get('tags')); wrote = {}
        if n not in s['vols']: st['no_volume'] += 1
        ok = True
        if up:
            A.scan_gate()
            try: ok = A.abs_update(iid, k, md.get('title'), {**up, **({'authors': [{'name': p} for p in up['authors']]} if 'authors' in up else {})}, md, SRC, written=wrote)
            except Exception as e: ok = False; logging.warning(f"        ⚠️ '{md.get('title')}' not written ({type(e).__name__}) - again next run")
            if ok: st['books'] += 1; st['fields'] += len(up)
            if ok and live:
                for f in up:
                    if f in wrote or not wrote: note.setdefault('w', {})[f] = [p['name'] if isinstance(p, dict) else p for p in wrote.get(f, up[f])] if f == 'authors' else wrote.get(f, up[f])
        if first and ok and live and n in s['vols']: note['n'] = 1; note['o'] = {f: x for f, x in cur.items() if x and f not in (note.get('w') or {})}  # F1961: from now on every change counts, and what we did not write is remembered
        if n not in twice and time.monotonic() - t0 < SECONDS and (A.UPDATE_COVERS or A.FILL_COVERS):
            try: st['covers'] += cover_step(A, E, lib, it, cover_url((s['vols'].get(n) or {}).get('cov')), note, dry)
            except Away as e: st['cover_away'] += 1; logging.debug(str(e))


def run(A, libs, dry=False, new_only=False):
    """libs: the ids of the manga libraries. new_only: the quick run - only series with a volume this step has not seen yet. -> Counter"""
    import ebook_meta as E, brake as BR
    if getattr(E, 'A', None) is None: E.A = A
    libs = [l for l in libs if l not in A.LIBRARY_IDS and l not in A.EBOOK_LIBRARY_IDS]; st = Counter()
    if not libs or A.recorder.RECORD_DIR or A.recorder.REPLAY_DIR: return st
    path = os.path.join(A.SCRIPT_DIR, FILE); d = A.rw_json(path, track=False) if os.path.exists(path) else {}; d = d if isinstance(d, dict) else {}
    series, notes = d.setdefault('series', {}), d.setdefault('items', {}); t0, before = time.monotonic(), json.dumps(d, sort_keys=True); live = not dry and not A.DRY_RUN
    save = lambda: live and A.rw_json(path, d)
    for lib in libs:
        try: its = books(A, lib)
        except Exception as e: logging.warning(f'   📚 Manga library not listed ({type(e).__name__}) - again next run'); st['failed'] += 1; continue
        gone = {i for i, x in notes.items() if x.get('lib') == lib} - {i['id'] for i in its}
        if len(gone) * 2 < len(its): [notes.pop(i) for i in gone]
        g, odd = groups(its)
        for it, why in odd:
            if not (notes.get(it['id']) or {}).get('odd'): logging.warning(f"        ⚠️ '{it['media']['metadata'].get('title')}': {why} - left as it is")
            notes.setdefault(it['id'], {}).update(lib=lib, odd=1); st['odd'] += 1
        if not any(x.get('n') for x in notes.values() if x.get('lib') == lib): recall1961(A, notes, [(lib, it) for vols in g.values() for _, it, *_ in vols])
        for (n_, a_), vols in sorted(g.items(), key=lambda x: x[0][0]):
            if new_only and all(it['id'] in notes and notes[it['id']].get('s') for _, it, *_ in vols): continue
            if time.monotonic() - t0 > SECONDS: st['left'] += len(vols); continue
            key = f"{n_}|{' '.join(sorted(a_))}"
            try: one_series(A, E, BR, lib, key, vols, series.setdefault(key, {}), notes, st, dry, live, t0, save)
            except Exception as e: st['failed'] += 1; logging.warning(f"        ⚠️ {n_}: not finished ({type(e).__name__}: {e}) - the other series go on")
            save()
    if live and json.dumps(d, sort_keys=True) != before: A.rw_json(path, d)
    if st: logging.info(f"   📚 Manga: {st['books']} volumes, {st['fields']} fields, {st['covers']} covers" + ''.join(f", {st[k]} {t}" for k, t in (('no_volume', 'not found'), ('unknown', 'in unknown series'), ('odd', 'without a clear number'), ('gaps', 'missing between held volumes'),
                         ('doubles', 'twice'), ('left', 'follow in the next run')) if st[k]))
    return st
