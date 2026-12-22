"""F851 (user rule 2026-12-22: publishedYear = the first BOOK publication of the work in its original language): the original's year of every
volume of a translated light-novel series. Our sources know the English edition for many of them, and one series mixed both ('The Saga of Tanya
the Evil 3' 2014 between 2018 and 2018, Sword Art Online 18, Shield Hero 11-15).

Source: the volume lists of the English Wikipedia ({{Graphic novel list}}: VolumeNumber / OriginalRelDate / LicensedRelDate / LicensedISBN), in
'List of X volumes' or in the series article. One row holds the original's AND the English edition's date of the same volume, so the row itself
says which original a translated volume is; what has to be proven is that our volume is that row (prove851).

Nothing is guessed - no proof, no change:
  - the article is the series' own (its title / its infobox name), names the book's author and describes a Japanese / Korean / Chinese original;
  - only a list under a light-novel / novel heading; manga, spin-offs, side stories, fan books, web novels never; two lists that both could be it: none;
  - our number and the number in our title agree, and the list's numbering fits the ISBNs and years our volumes have.
Answers are kept for good (DATA_DIR/origin_years.json): asked again at most monthly and only when a volume of the library is missing in the list.
'No list' is an answer (noted with its date); no connection / HTTP 429 / a broken page is none (nothing noted, asked in a later run).
Live: one request per series, at most SERIES_PER_RUN per run, never two within GAP seconds - also across runs. The run does not sleep for it."""
import json, os, re, threading, time, unicodedata, logging

import requests

URL = 'https://en.wikipedia.org/w/api.php'
UA = 'book-metadata-check/1.0'  # generic: nothing about the user or this project
SIMULATED = bool(os.getenv('RECORD_DIR', '').strip() or os.getenv('REPLAY_DIR', '').strip())
ENABLED = os.getenv('YEAR_ORIGIN', 'true').lower() == 'true' and not SIMULATED
SERIES_PER_RUN = int(os.getenv('YEAR_ORIGIN_PER_RUN', '1') or 0)
GAP = 35  # seconds between two requests (429 after about 5 quick ones)
RENEW_DAYS, NONE_DAYS = 30, 90
FILE = 'origin_years.json'
DATA = {'series': {}, 'years': {}, 'next': 0}
_PATH, _DIRTY, _LOCK = [None], [False], threading.RLock()


def fold(s):
    s = unicodedata.normalize('NFKD', str(s or '').replace('&amp;', '&')).lower()
    s = re.sub(r"['’`´]", '', ''.join(c for c in s if not unicodedata.combining(c)))
    return ' '.join(re.sub(r'[^\w]+', ' ', s.replace('_', ' ')).split())


# ---------------------------------------------------------------- the article
def _clean(t):
    t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
    t = re.sub(r'<ref\b[^>]*/\s*>', '', t, flags=re.I)
    return re.sub(r'<ref\b[^>]*>.*?</ref\s*>', '', t, flags=re.S | re.I)


def _template(t, i):
    """The template that starts at t[i:i+2] == '{{' -> its text without the outer braces (balanced), or None (never closed)."""
    d, j = 0, i
    while j < len(t) - 1:
        if t[j:j + 2] == '{{': d += 1; j += 2
        elif t[j:j + 2] == '}}':
            d -= 1; j += 2
            if not d: return t[i + 2:j - 2]
        else: j += 1
    return None


def _fields(body):
    """{parameter: value} of a template, split at its own '|' only (not inside a link or an inner template)."""
    out, d, cur, i = [], 0, '', 0
    while i < len(body):
        two = body[i:i + 2]
        if two in ('{{', '[['): d += 1; cur += two; i += 2; continue
        if two in ('}}', ']]'): d -= 1; cur += two; i += 2; continue
        if body[i] == '|' and d <= 0: out.append(cur); cur = ''
        else: cur += body[i]
        i += 1
    out.append(cur)
    return {k.strip(): v.strip() for x in out[1:] if '=' in x for k, v in [x.split('=', 1)]}


def plain(v):
    """Wiki text -> plain text: links, simple templates ({{nihongo|A|..}} -> A), markup."""
    v = re.sub(r'<br\s*/?>', ' ; ', str(v or ''), flags=re.I)
    v = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', v)
    for _ in range(4): v = re.sub(r"\{\{\s*(?:nihongo|korean|lang\w*|nowrap|small|ubl|plainlist|unbulleted list)[^|{}]*\|([^{}]*)\}\}", lambda m: ' '.join(x for x in m.group(1).split('|') if '=' not in x), v, flags=re.I)
    v = re.sub(r'\{\{[^{}]*\}\}', ' ', v); v = re.sub(r"'{2,}|<[^>]*>", '', v)
    return ' '.join(v.split())


def years(v):
    """The years of a date field, sorted. A web release is no book; a field without a full year has none."""
    v = re.sub(r'\{\{\s*ISBN\w*[^{}]*\}\}|\b97[89][- \d]{10,}[\dX]\b', ' ', re.sub(r'<br\s*/?>|\n', ';', str(v or ''), flags=re.I), flags=re.I)
    v = re.sub(r'\{\{\s*(?:start |film |end )?date\w*\s*\|([^{}]*)\}\}', lambda m: ' ' + m.group(1).replace('|', ' ') + ' ', v, flags=re.I)
    out = set()
    for part in v.split(';'):
        if re.search(r'\bweb\b|\bonline\b', part, re.I): continue
        out |= {int(y) for y in re.findall(r'(?<![\d-])((?:19|20)\d{2})(?!\d)', part)}
    return sorted(out)


def isbns(v): return sorted({re.sub(r'[^\dX]', '', x.upper()) for x in re.findall(r'97[89][-– \d]{9,16}[\dX]|\b\d[-– \d]{8,12}[\dXx]\b', str(v or ''))})


def isbn13(v):
    """ISBN-10 / -13 -> the 13 digits (Wikipedia and ABS hold both), '' for anything else."""
    v = re.sub(r'[^\dX]', '', str(v or '').upper())
    if len(v) == 13: return v
    if len(v) != 10: return ''
    b = '978' + v[:9]
    return b + str(-sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(b)) % 10) if b.isdigit() else ''


def number(v):
    """'1' / '7.5' / '04' -> 7.5 as text ('7.5', '4'); a number with anything else ('1 (Part 2)', '1-2') is none."""
    m = re.fullmatch(r'0*(\d+(?:\.\d+)?)', plain(v))
    return re.sub(r'\.0+$', '', m.group(1)) if m else ''


RE_TOKEN = re.compile(r'(?m)^(=+)[ \t]*(.+?)[ \t]*\1[ \t]*$|\{\{\s*(Graphic novel list(?:/header|/footer)?)\s*(?=[|}\n])', re.I)


def parse(title, text):
    """An article -> {'title', 'names', 'authors', 'print', 'lead', 'origin', 'lists': [{'h': headings, 'v': [row]}]}; row = {'n': number, 'o' / 'l':
    years of the original / the English edition, 't': titles, 'i': ISBNs of the English edition}."""
    t = _clean(text); heads, lists, cur = [], [], None
    for m in RE_TOKEN.finditer(t):
        if m.group(1):
            lv = len(m.group(1)); heads = [h for h in heads if h[0] < lv] + [(lv, plain(m.group(2)))]; cur = None; continue
        kind = m.group(3).lower()
        if '/' in kind: cur = None; continue
        f = _fields(_template(t, m.start()) or '')
        if not f: continue
        if cur is None: cur = {'h': [h for _, h in heads], 'v': []}; lists.append(cur)
        g = lambda *ks: ' ; '.join(f[k] for k in ks if f.get(k))
        cur['v'].append({'n': number(f.get('VolumeNumber')), 'r': plain(f.get('VolumeNumber'))[:40], 'o': years(f.get('OriginalRelDate') or f.get('RelDate')), 'l': years(f.get('LicensedRelDate')),
                         't': [x for x in (plain(f.get(k)) for k in ('LicensedTitle', 'Title', 'TranslitTitle')) if x], 'i': [y for x in isbns(g('LicensedISBN')) if (y := isbn13(x))]})
    lead = plain(re.split(r'(?m)^==', t, maxsplit=1)[0].rsplit('{{Infobox animanga/Footer}}', 1)[-1])[:1500]
    names, authors, pr = [title], [], []
    for m in re.finditer(r'\{\{\s*Infobox (?:animanga/(Header|Print)|book series|book|novel series)\b', t, re.I):
        f = _fields(_template(t, m.start()) or '')
        if (m.group(1) or '').lower() == 'print':
            pr.append({'type': plain(f.get('type')).lower(), 'author': plain(f.get('author')), 'first': years(f.get('first')), 'title': plain(f.get('title'))})
        elif f.get('name'): names.append(plain(f['name']))
        if f.get('author'): authors.append(plain(f['author']))
    return {'title': title, 'names': list(dict.fromkeys(names)), 'authors': list(dict.fromkeys(authors)), 'print': pr, 'lead': lead,
            'more': [x[0].upper() + x[1:] for x in dict.fromkeys(plain(x) for x in re.findall(r'\{\{\s*(?:main|see also|further)\s*\|\s*(list of [^|{}#\[\]]*(?:volumes|novels))\s*[|}#]', t, re.I))],
            'origin': bool(re.search(r'\b(?:Japanese|South Korean|Korean|Chinese|Taiwanese)\b', lead) or re.search(r'\bja_(?:kanji|romaji)\s*=[ \t]*\w', t)), 'lists': lists}


# ---------------------------------------------------------------- the right list
RE_NOVEL = re.compile(r'^(?:main |original |japanese |published )?(?:light )?novels?(?: series| volumes| list| releases)?$')
RE_PLAIN = re.compile(r'^(?:media|publications?|works|releases?|volumes?(?: list)?|list of volumes|volumes \d+ (?:to )?\d+|volumes \d+ present|print|books?|overview|main series|first series|current)$')
RE_COMIC = re.compile(r'\b(?:manga|comics?|manhwa|manhua|webtoon|chapters)\b')
RE_LISTPAGE = re.compile(r'^list of (.+?) (?:light novels?|novels?|volumes|light novel volumes|novel volumes)$')


def bare(s): return re.sub(r'^(?:the|a|an) ', '', fold(s))


def heads(name):
    """The name's spellings before a subtitle: 'KonoSuba: God's Blessing ...' -> 'konosuba'; '86—EIGHTY-SIX' -> '86'."""
    return [x for x in dict.fromkeys(bare(c) for c in (re.split(r':| [-–] |—|~|～', str(name or ''), maxsplit=1)[0], re.sub(r'\s*\([^)]*\)\s*$', '', str(name or '')))) if x]


def page_names(p):
    out = []
    for n in p.get('names') or []:
        n = re.sub(r'\s*\([^)]*\)\s*$', '', n); m = RE_LISTPAGE.match(fold(n)); out.append(bare(m.group(1)) if m else bare(n))
    return [x for x in dict.fromkeys(out) if x]


def same_series(name, p):
    """The article is about OUR series: the full name, or the part before the subtitle when the article knows that subtitle too ('Sword Art Online:
    Progressive' is not 'Sword Art Online')."""
    full, ns = bare(name), page_names(p); lead = f" {fold(p.get('lead'))} "
    if full in ns: return True
    for h in heads(name):
        if h in ns and h != full:
            rest = full[len(h):].strip()
            if rest and f' {rest} ' in lead or rest and any(x.endswith(' ' + rest) for x in ns): return True
    return False


def author_ok(authors, p):
    """One of our authors is the article's (both orders of a name; a pen name of one word only as the whole field or 'written by X')."""
    lead = f" {fold(p.get('lead'))} "; fields = [set(fold(a).split()) for a in p.get('authors') or []]
    for a in authors or []:
        t = fold(a).split()
        if not t: continue
        if len(t) == 1:
            if any(f == set(t) for f in fields) or f' written by {t[0]} ' in lead: return True
        elif any(set(t) <= f for f in fields) or f" {' '.join(t)} " in lead or f" {' '.join(reversed(t))} " in lead: return True
    return False


def own_pages(name, authors, pages):
    """The titles (folded) of the articles that are surely this series': by name and author, plus the volume list such an article points to and one
    that carries the same short name ('List of Mushoku Tensei volumes' never names the subtitle 'Jobless Reincarnation')."""
    sure = [p for p in pages or [] if same_series(name, p) and author_ok(authors, p)]
    link = {fold(x) for p in sure for x in p.get('more') or []}; ns = {n for p in sure for n in page_names(p)}
    return {fold(p['title']) for p in pages or [] if p in sure or fold(p['title']) in link or author_ok(authors, p) and RE_LISTPAGE.match(fold(p['title'])) and set(page_names(p)) & ns}


def novel_list(name, authors, pages):
    """-> ({number: row}, why). The rows of the series' own novel volumes, or ({}, why not)."""
    own, seen, full = [], False, bare(name); mine = own_pages(name, authors, pages)
    sure = [p for p in pages or [] if fold(p['title']) in mine]; origin = any(p.get('origin') for p in sure)
    types = {x['type'] for p in sure if full in page_names(p) for x in p.get('print') or []}; only_novel = len(full.split()) > 1 and bool(types) and all('novel' in t and 'graphic' not in t for t in types)
    keys = {bare(name), *heads(name)}
    for p in pages or []:
        same = fold(p['title']) in mine
        if not (p.get('lists') and (p.get('origin') or origin) and (same or author_ok(authors, p) or only_novel)): continue
        for l in p['lists']:
            hs = [fold(h) for h in l['h']]; hb = [bare(h) for h in l['h']]
            if re.match(r'^list of .* novels$', fold(p['title'])) and not any(RE_NOVEL.match(h) for h in hs): hs, hb = ['novels'] + hs, ['novels'] + hb  # 'List of Spice and Wolf light novels': the page's title is the heading
            if only_novel and hb and hb[-1] == full: hs[-1] = 'novels'  # a list in the franchise's article under the name of a work that exists as a novel only (Neon Genesis Evangelion: Anima)
            if not any(RE_NOVEL.match(h) for h in hs): continue
            i = max(k for k, h in enumerate(hs) if RE_NOVEL.match(h)); inner = [k for k in range(i + 1, len(hs)) if not RE_PLAIN.match(hs[k])]
            seen = seen or same
            if any(not RE_PLAIN.match(h) and b not in keys and not RE_NOVEL.match(h) for h, b in zip(hs[:i], hb[:i])): continue
            if inner:
                # a list with its own name below 'Light novels': only ours ('The Reprise of the Spear Hero' is another work)
                if all(hb[k] == full for k in inner): own.append((0, l))
                elif same and all(hb[k] in keys for k in inner): own.append((1, l))
            elif same or hb[i] == full: own.append((1, l))
    if not own: return {}, 'no light-novel list of this series' if not seen else 'only lists of side stories'
    best = min(o[0] for o in own); rows = {}
    for r_, l in own:
        if r_ != best: continue
        nums = [v['n'] for v in l['v'] if v['n']]
        if len(nums) != len(set(nums)): return {}, 'one list has a number twice'
        for v in l['v']:
            if not v['n']: continue
            if v['n'] in rows and (rows[v['n']]['o'][:1] != v['o'][:1] or not v['o']): return {}, f"two lists with different dates for volume {v['n']}"
            rows.setdefault(v['n'], v)
    return rows, ''


# ---------------------------------------------------------------- our volumes
RE_PART = re.compile(r'\bpart\s+(\d+)\b.*?\bvol(?:ume)?\b\.?\s*(\d+)\b', re.I)
RE_TNUM = re.compile(r'\b(?:vol(?:ume)?|band|book)\b\.?\s*(\d+(?:\.\d+)?)\b', re.I)
RE_BUNDLE = re.compile(r'\b(?:omnibus|box(?:ed)? set|collection|collector|anthology|manga|comic|short stor(?:y|ies)|side stor(?:y|ies)|fan ?book|art ?book)\b|\b\d+\s*[-–&]\s*\d+\b', re.I)


def volume(rows, title, seq):
    """The number of the row that is our volume, or '' (unclear): 'Part 5 ... Volume 12' by the row's own title, else our series number - and a
    number in our title must be the same one."""
    t = str(title or '')
    if RE_BUNDLE.search(t): return ''
    q = re.sub(r'\.0+$', '', str(seq or '').strip())
    if m := RE_PART.search(t):
        hit = [n for n, r in rows.items() if any((x := RE_PART.search(y)) and x.groups() == m.groups() for y in r['t'])]
        return hit[0] if len(hit) == 1 else ''
    if re.search(r'\bpart\s+\d+\b', t, re.I) or not re.fullmatch(r'\d+(?:\.\d+)?', q) or q not in rows: return ''
    nums = {re.sub(r'\.0+$', '', x.lstrip('0') or '0') for x in RE_TNUM.findall(t)} or {x.lstrip('0') for x in re.findall(r'\D (\d{1,2})(?=$|:)', t)}
    return q if not nums or nums == {q} or nums == {q.split('.')[0]} - set(rows) else ''  # 'Volume 3 Primus' = 3.1 of a list that has no 3


def decide(name, books, pages, this_year=None):
    """books = [{'key', 'title', 'seq', 'year', 'isbn', 'authors', 'more': other years we know of the English edition}] of one series ->
    ({key: (year, row number)}, why not / notes)."""
    now = this_year or time.gmtime().tm_year
    rows, why = novel_list(name, [a for b in books for a in b.get('authors') or []], pages)
    if not rows: return {}, why
    by_isbn = {}
    for p in pages or []:
        for l in p.get('lists') or []:
            comic = bool(RE_COMIC.search(fold(' '.join([p['title'], *l['h']]))))
            for v in l['v']:
                for i in v['i']: by_isbn.setdefault(i, []).append((v, comic))
    vol, yes, no, dated, fits, notes, skip = {}, set(), set(), set(), set(), [], set()
    heard = {volume(rows, b['title'], b['seq']) for b in books if b.get('audio')}  # the recordings: always the novel, never the comic
    for b in books:
        n = volume(rows, b['title'], b['seq'])
        if not n: continue
        r = rows[n]; vol[b['key']] = n; i = isbn13(b.get('isbn'))
        if i in by_isbn:
            if any(v is r for v, _ in by_isbn[i]): yes.add(n)
            elif any(v is x for v, _ in by_isbn[i] for x in rows.values()): skip.add(b['key']); no.add(n); notes.append(f"{n}: the book's ISBN is another volume's")
            elif all(c for _, c in by_isbn[i]):
                # the comic's ISBN on a novel (Hardcover keeps both in one entry): says nothing about the volume - only a lone e-book may BE the comic
                if n not in heard: skip.add(b['key']); notes.append(f"{n}: the book's ISBN is the comic's")
            else: skip.add(b['key']); notes.append(f"{n}: the book's ISBN is a side series'")
        ys = {int(y) for y in [b.get('year'), *(b.get('more') or [])] if str(y or '').isdigit()}
        if ys and r['l']:
            dated.add(n)
            if any(min(r['l']) <= y <= max(r['l']) + 1 for y in ys) or ys & set(r['o']): fits.add(n)
    if no and len(no) >= max(1, len(yes)): return {}, f"the numbering does not fit: the ISBNs of {sorted(no, key=float)} belong to other volumes"
    if not (len(yes) >= min(2, len(set(vol.values()))) and yes or len(fits) >= 2 and len(fits) >= 0.6 * len(dated)):
        return {}, f"the numbering is not proven ({len(yes)} ISBNs, {len(fits)} of {len(dated)} years fit)"
    out = {}
    for k, n in vol.items():
        r = rows[n]
        if k in skip or not r['o'] or not r['l']: continue  # not translated according to the list: no proof that both number alike
        if r['o'][0] > now or r['o'][0] > r['l'][0]: continue
        # a volume between its neighbours: a typing error in the article ('2071', one volume years before the one in front of it) is no proof
        f = float(n); before = [v['o'][0] for m, v in rows.items() if v['o'] and float(m) == f - 1]; after = [v['o'][0] for m, v in rows.items() if v['o'] and float(m) == f + 1]
        if before and r['o'][0] < before[0] or after and r['o'][0] > after[0]: notes.append(f"{n}: {r['o'][0]} does not lie between the other volumes"); continue
        out[k] = (str(r['o'][0]), n)
    return out, '; '.join(dict.fromkeys(notes))


# ---------------------------------------------------------------- store + the one live request
def skey(name): return bare(name)


def load(data_dir):
    _PATH[0] = os.path.join(data_dir, FILE)
    d = _read()
    if d is None:  # damaged: the next save would put an empty file in its place - months of answers (one request per run)
        d = {}
        try: os.replace(_PATH[0], _PATH[0] + '.damaged'); logging.warning(f"{FILE} is damaged - kept as {FILE}.damaged, the lists are asked again")
        except OSError: pass
    with _LOCK: DATA.clear(); DATA.update({'series': {}, 'years': {}, 'next': 0}); DATA.update(d); _DIRTY[0] = False


def _read():
    """The stored file, only its parts of the right kind. {} = there is none (or not readable now), None = damaged."""
    try:
        with open(_PATH[0], encoding='utf-8') as f: d = json.load(f)
    except OSError: return {}
    except ValueError: return None
    if not isinstance(d, dict): return None
    out = {k: {a: b for a, b in d[k].items() if isinstance(b, dict)} for k in ('series', 'years') if isinstance(d.get(k), dict)}
    return dict(out, next=d['next']) if isinstance(d.get('next'), (int, float)) else out


def save():
    if not _PATH[0] or not _DIRTY[0]: return
    with _LOCK:
        d = _read() or {}  # another process (quick run beside the full one) may have asked a series meanwhile: the newer answer of each stays
        for k, e in (d.get('series') or {}).items():
            if (e.get('ts') or 0) > ((DATA['series'].get(k) or {}).get('ts') or 0): DATA['series'][k] = e
        DATA['next'] = max(DATA.get('next') or 0, d.get('next') or 0); tmp = f"{_PATH[0]}.{os.getpid()}.tmp"
        try:
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(DATA, f, ensure_ascii=False, separators=(',', ':'))
            os.replace(tmp, _PATH[0]); _DIRTY[0] = False
        except OSError as e: logging.warning(f"{FILE} not written: {e}")


def keep(name, authors, raw, known=None):
    """A complete API answer -> the entry to store: only the articles that can be this series' ('pages' empty = no list there)."""
    pages, known = [], known or []
    for p in sorted((raw.get('query') or {}).get('pages') or [], key=lambda p: p.get('index') or 99):
        t = (((p.get('revisions') or [{}])[0].get('slots') or {}).get('main') or {}).get('content') or ''
        if not t: continue
        a = parse(p.get('title') or '', t)
        pages.append(a)
    mine = own_pages(name, authors, pages + known)
    return [a for a in pages if fold(a['title']) in mine or (a['lists'] or a['more']) and author_ok(authors, a) or mine and any(l['h'] and bare(l['h'][-1]) == bare(name) for l in a['lists'])]


def list_page(name, authors, pages):
    """The separate volume list the series' own article points to ('List of KonoSuba volumes', not among the search hits), '' when there is none
    or it is known already."""
    have = {fold(p['title']) for p in pages or []}
    return next((x for p in pages or [] if same_series(name, p) and author_ok(authors, p) for x in p.get('more') or [] if fold(x) not in have), '')


def ask(name, authors, page=''):
    """One live request (the search with its articles, or one named list page) -> True (answered and stored) / False (no answer: nothing noted about the series)."""
    now = time.time(); k = skey(name)
    e = DATA['series'].setdefault(k, {}); e['tried'] = int(now); DATA['next'] = int(now + GAP); _DIRTY[0] = True
    try:
        r = requests.get(URL, params={'action': 'query', 'format': 'json', 'formatversion': 2, **({'titles': page} if page else {'generator': 'search', 'gsrsearch': f"{name} light novel", 'gsrlimit': 5, 'gsrnamespace': 0}),
                                      'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'redirects': 1}, headers={'User-Agent': UA}, timeout=40)
        why = None if r.status_code == 200 else f"HTTP {r.status_code}"
        d = r.json() if not why else None
        if not why and (not isinstance(d, dict) or d.get('error') or not d.get('batchcomplete')): why = 'incomplete answer'
    except (requests.RequestException, ValueError) as x: why, r = type(x).__name__, None
    if why:
        w = str((r.headers or {}).get('Retry-After') or '') if r is not None else ''
        DATA['next'] = int(time.time() + max(int(w) if w.isdigit() else 0, 6 * 3600 if r is not None and r.status_code in (403, 429) else 3600))
        logging.info(f"   📅 First years of the originals: no answer from Wikipedia ({why}) - '{name}' is asked again in a later run"); return False
    old = e.get('pages') or []
    try: new = keep(name, authors, d, old)
    except Exception as x:  # an article nobody can parse must not stop the whole step in every run (the longest untried series is next)
        logging.info(f"   📅 First years of the originals: Wikipedia's articles for '{name}' not readable ({type(x).__name__}: {x})"); return False
    have = {fold(p['title']) for p in new}
    new += [p for p in old if fold(p['title']) not in have]  # an article that is no hit any more stays known
    if novel_list(name, authors, old)[0] and not novel_list(name, authors, new)[0]: new = old  # a list that was there does not go because the article is being rewritten
    e.update(name=name, ts=int(now), pages=new)
    if page: e['more'] = page
    return True


def due(name, books):
    """0 = nothing to ask; 1 = never answered; 2 = a volume of the library is missing in the stored list (monthly) / no list there (every 90 days)."""
    e = DATA['series'].get(skey(name)) or {}
    if not e.get('ts'): return 1
    age = (time.time() - e['ts']) / 86400
    rows = novel_list(name, [a for b in books for a in b.get('authors') or []], e.get('pages'))[0]
    if not rows and (p := list_page(name, [a for b in books for a in b.get('authors') or []], e.get('pages'))) and p != e.get('more'): return 1
    if not rows: return 2 if age > NONE_DAYS else 0
    top = max((float(n) for n, r in rows.items() if r['l']), default=0)
    return 2 if age > RENEW_DAYS and any(re.fullmatch(r'\d+(\.\d+)?', str(b['seq'] or '')) and float(b['seq']) > top for b in books) else 0


def refresh(series):
    """series = {name: books}. Asks at most SERIES_PER_RUN series (never answered first, the longest untried first), no waiting. -> number asked."""
    n = 0
    if not ENABLED: return 0
    todo = sorted(((due(k, b), (DATA['series'].get(skey(k)) or {}).get('tried') or 0, k) for k, b in series.items()), key=lambda x: x)
    for d, _, k in [t for t in todo if t[0]][:SERIES_PER_RUN]:
        if time.time() < DATA.get('next', 0): break
        n += 1
        au = [a for b in series[k] for a in b.get('authors') or []]; e = DATA['series'].get(skey(k)) or {}
        page = (list_page(k, au, e.get('pages')) if d == 1 else e.get('more') or '') if e.get('ts') else ''
        if not ask(k, au, page): break
    return n
