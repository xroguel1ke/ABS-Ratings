"""F1680 - F1684 (user 2026-12-25: 'more authors with a biography and a picture'): two more sources for authors_meta.py, both reached through OUR BOOK, never through a search for a name.

F1680 Wikidata: the entry of the book year_source.py has already found (year_cache.json: title and author fit) names its author (P50). That person's entry has a picture (P18, Wikimedia
      Commons: free licences only) and the title of the Wikipedia article. The author must carry our author's full name or have it as an alias, be one human being (Q5), and all our books must lead to the same one.
      Addresses, each only for authors who still lack something, in batches: www.wikidata.org/w/api.php (50 works or 50 people a request), commons.wikimedia.org/w/api.php (50 pictures),
      en.wikipedia.org / de.wikipedia.org/w/api.php (20 introductions); the chosen picture itself from upload.wikimedia.org. Pacing and stop after an error: year_source._get(free) - 3 s apart.
F1682 the e-book's own 'About the author' page. Read through ABS like the text check (ebook_content.fetch), only the pages that can hold it. New e-books at once, the stock 02:00-05:00.
      F1884 - F1887: pages without a heading of their own, several people on one page, the cover flap.
No answer is never 'no': only an answer is kept (author_meta_cache.json: 'wdw' works, 'wdp' people, 'eb' e-books, 'wdb' entries found by title), anything else is asked again."""
import html, logging, os, re, time, zipfile

M = YS = None   # authors_meta / year_source, set by bind()
WIKI = '(Wikipedia, CC BY-SA 4.0)'   # the licence of the text asks for its source; the only addition to a biography
API = 'https://%s/w/api.php'
NOW_MAX, NOW_SEC = 3000, 7200         # the one-time reading by day: files a day, seconds a run
STOCK, RETRY = 60, 180               # e-books of the stock opened in a night run; a file that could not be read: again after so many days
EBV = 2                              # version of about(): a new one reads the files once more
PV = 1760                            # F1760: version of what is kept about a person and the picture: older answers are asked once more
WIDTH = 500                          # one of the sizes Wikimedia keeps ready


def bind(m):
    global M, YS
    import year_source
    M, YS = m, year_source


# ---------------------------------------------------------------------------------------------------------------- Wikidata
def _val(c): return ((c.get('mainsnak') or {}).get('datavalue') or {}).get('value')


def _claims(x, p):
    """The values of a property: the preferred ones if there are any; never the deprecated ones."""
    cs = [c for c in (x.get('claims') or {}).get(p) or [] if c.get('rank') != 'deprecated' and _val(c) is not None]
    return [_val(c) for c in [c for c in cs if c.get('rank') == 'preferred'] or cs]


def works_of(books):
    """The Wikidata works year_source.py has accepted for these books (no series, film, other volume: 'x'; the title is a label of the entry: 'l')."""
    out = []
    for b in books:
        for w in b.get("wd") or YS.cached(b.get("key") or "").get("wd") or []:
            if isinstance(w, dict) and re.fullmatch(r'Q\d+', str(w.get('q'))) and w.get('l') and not w.get('x') and w['q'] not in out: out.append(w['q'])
        if b.get('same') or all(str(x.get('key') or '').split('_', 1)[0] in getattr(M.A, 'MANGA_LIBRARY_IDS', ()) for x in books): out += [q for q in __import__('manga_meta').works1958(M.A, b['key']) if q not in out]  # F1958: a volume has no entry of its own, its series has; same (F2121): the author at the other books is proven to be this one
    return out


def by_title(people, cache):
    """F2123 ('Hideyuki Kikuchi'): a book of the Graphic Audio library that no other library has was never looked up at Wikidata by the years. Its entry, or that of its series, is asked for by title AND author (year_source's own query; no search for a name):
    at most 3 books a person, one request each, kept in the author cache ('wdb'); year_cache.json stays the four libraries'."""
    W = cache.setdefault("wdb", {})
    for p in people:
        if "apart" not in p or works_of(p["books"]): continue
        for b in M.spread([b["id"] for b in p["books"] if b.get("same") and M.kind_of(b["key"].split("_", 1)[0]) == "ga"], 3):
            b = next(x for x in p["books"] if x["id"] == b); s = re.sub(r"\s*#[\d.,–-]+$", "", re.split(r",\s+", b.get("series") or "")[0]); t = b["title"]
            if not M._fresh(W.get(b["id"])):
                d = YS._get(YS.WD_URL, {"query": YS.wd_query(list(dict.fromkeys(x for x in (t, s and f"{s}: {t}", s) if x))), "format": "json"}, "application/sparql-results+json")
                if d is None: return
                W[b["id"]] = {"t": int(time.time()), "wd": YS.wd_parse(d, p["names"])}
            b["wd"] = W[b["id"]]["wd"]
            if works_of([b]): break


def _entities(ids, props, languages='en|de|mul|en-gb|en-us'):
    d = YS._get(API % 'www.wikidata.org', {'action': 'wbgetentities', 'ids': '|'.join(ids), 'props': props, 'languages': languages, 'sitefilter': 'enwiki|dewiki', 'format': 'json'}, 'application/json', free=True)
    return d['entities'] if d and isinstance(d.get('entities'), dict) else None


def _batches(ids, n): return [ids[i:i + n] for i in range(0, len(ids), n)]


def load(people, cache):
    """Fills the cache for these people ([{'names', 'books', ...}]). -> False when a request had no answer (what is missing is asked again next run)."""
    if not YS.ENABLED or YS.SIMULATED: return False
    by_title(people, cache)
    W, P, ok = cache.setdefault('wdw', {}), cache.setdefault('wdp', {}), True
    now = lambda: int(time.time())
    for ids in _batches(sorted({q for p in people for q in works_of(p['books'])[:12] if not M._fresh(W.get(q))}), 50):
        d = _entities(ids, 'claims')
        if d is None: return False
        for q in ids:
            if q in d or len(ids) == 1: W[q] = {'t': now(), 'a': [v['id'] for v in _claims(d.get(q) or {}, 'P50') if isinstance(v, dict) and v.get('id')][:12]}
    ask = sorted({a for p in people for q in works_of(p['books'])[:12] for a in (W.get(q) or {}).get('a') or [] if not (M._fresh(P.get(a)) and P[a].get('v') == PV)})
    wants = lambda e: any(M.same_name(n, x) for p in people for n in p['names'] for x in e['n'])   # a co-author we do not look for costs nothing more
    return _people(ask, wants, P, now) and ok


def again(cache, urls):
    """F1760: the people whose picture we wrote (its addresses) are asked once more when more is kept about a picture now. -> False without a complete answer."""
    if not YS.ENABLED or YS.SIMULATED: return False
    P, files = cache.setdefault('wdp', {}), {file_of(u) for u in urls}
    ask = sorted(q for q, e in P.items() if e.get('v') != PV and e.get('url') and file_of(e['url']) in files)
    return _people(ask, lambda e: True, P, lambda: int(time.time()))


def file_of(u):
    """Which file at Commons an address shows ('a/ab/Jane.jpg'), whatever its host, size and 'utm_...' are."""
    m = re.search(r'/commons/(?:thumb/)?(\w/\w\w/[^/?#]+)', str(u or '')); return m[1] if m else str(u or '')


def _people(ask, wants, P, now):
    ok, got = True, {}
    for ids in _batches(ask, 50):
        d = _entities(ids, 'labels|aliases|claims|sitelinks')
        if d is None: ok = False; break
        for q in ids:
            x = d.get(q) or {}
            nm = [v.get('value') for v in (x.get('labels') or {}).values()] + [a.get('value') for l in (x.get('aliases') or {}).values() for a in l]
            got[q] = {'lab': list(dict.fromkeys(v.get('value') for v in (x.get('labels') or {}).values() if v.get('value'))), 'n': list(dict.fromkeys(n for n in nm if n))[:60], 'q5': 'Q5' in {v.get('id') for v in _claims(x, 'P31') if isinstance(v, dict)}, 'pic': next((v for v in _claims(x, 'P18') if isinstance(v, str)), ''), 'born': _year(x, 'P569'), 'died': _year(x, 'P570'),
                      'en': ((x.get('sitelinks') or {}).get('enwiki') or {}).get('title') or '', 'de': ((x.get('sitelinks') or {}).get('dewiki') or {}).get('title') or ''}
    wanted = {q for q, e in got.items() if e['q5'] and wants(e)}
    pics = {('File:' + got[q]['pic']).replace('_', ' '): q for q in wanted if got[q]['pic']}
    for names in _batches(sorted(pics), 50):
        d = YS._get(API % 'commons.wikimedia.org', {'action': 'query', 'titles': '|'.join(names), 'prop': 'imageinfo', 'iiprop': 'url|mime|size|extmetadata', 'iiurlwidth': WIDTH, 'format': 'json'}, 'application/json', free=True)
        if not d or not isinstance((d.get('query') or {}).get('pages'), dict): ok = False; break
        back = {n.get('to'): n.get('from') for n in d['query'].get('normalized') or []}
        for pg in d['query']['pages'].values():
            q = pics.get(back.get(pg.get('title')) or pg.get('title')) or pics.get(pg.get('title'))
            if q: got[q].update(picture(pg, got[q]['pic']))
        for n in names:
            if 'url' not in got[pics[n]]: got[pics[n]].setdefault('why', 'no picture at Wikimedia Commons')
    for l in ('en', 'de'):
        of = {got[q][l]: q for q in wanted if got[q][l]}
        for ts in _batches(sorted(of), 20):
            d = YS._get(API % f'{l}.wikipedia.org', {'action': 'query', 'titles': '|'.join(ts), 'prop': 'extracts|pageprops', 'ppprop': 'wikibase_item|disambiguation', 'exintro': 1, 'explaintext': 1, 'exlimit': 20, 'redirects': 1, 'format': 'json'}, 'application/json', free=True)
            if not d or not isinstance((d.get('query') or {}).get('pages'), dict): ok = False; break
            for pg in d['query']['pages'].values():
                q = (pg.get('pageprops') or {}).get('wikibase_item')   # the article says itself whose it is: a moved or redirected title brings no other person
                if q in wanted and 'disambiguation' not in pg['pageprops']: got[q]['t' + l] = intro(pg.get('extract'))
            for t in ts: got[of[t]].setdefault('t' + l, '')
    for q, e in got.items():
        if q not in wanted or (not e['pic'] or 'url' in e or 'why' in e) and all(not e[l] or 't' + l in e for l in ('en', 'de')): P[q] = {'t': now(), 'v': PV, **e}   # complete answers only
    return ok


RE_FREE = re.compile(r'(?i)^(?:cc0|cc[ -]by(?:[ -]sa)?[ -]\d|cc[ -]by(?:[ -]sa)?$|public domain|pd\b|gfdl|attribution\b|no restrictions|ogl|fal\b)')
RE_NO_FACE = re.compile(r"(?i)\b(?:signature|autograph|unterschrift|grave\w*|grab\w*|tomb\w*|plaque|gedenk\w*|memorial|monument|denkmal|statue|bust|büste|logo|cover|title ?page|book|house|haus|birthplace|geburtshaus|coat of arms|wappen|street|stra(?:ß|ss)e|"
                        r"museum|manuscript|letter|stamp|briefmarke|star on|hands?|group|family|familie|couple|panel|left|right|links|rechts|meets?|meeting|interview\w*|audience|wife|brothers?|sisters?|firma|tombe|tumba|and|und|with|mit|et|y)\b|&|\+")


def picture(pg, name):
    """{'url', 'lic'} of a free portrait at Commons, else {'why'}. Two people in one picture and a grave are told by the name of the file ('Lindqvist und Meyer.jpg', 'Grab von ...')."""
    i = (pg.get('imageinfo') or [{}])[0]; x = i.get('extmetadata') or {}
    g = lambda k: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', str((x.get(k) or {}).get('value') or '')))).strip()
    if not i.get('thumburl') and not i.get('url'): return {'why': 'no picture at Wikimedia Commons'}
    if i.get('mime') not in ('image/jpeg', 'image/png', 'image/webp'): return {'why': 'no jpg / png / webp'}
    if RE_NO_FACE.search(re.sub(r'[_\W]+', ' ', re.sub(r'&|\+', ' and ', name.rsplit('.', 1)[0]))): return {'why': 'the picture shows no single person (name of the file)'}
    if not RE_FREE.match(g('LicenseShortName')): return {'why': f"no free licence ({g('LicenseShortName')[:30] or 'not stated'})"}
    u = i['thumburl'] if i.get('thumburl') and (i.get('width') or 0) > WIDTH else i['url']
    return {'url': u, 'date': g('DateTimeOriginal')[:80], 'up': g('DateTime')[:10], 'said': ' | '.join(x for x in (g('ImageDescription')[:600], g('ObjectName')[:100], g('Categories')[:600]) if x), 'lic': f"{name[:80]}, {g('LicenseShortName')[:30]}" + (f", {g('Artist')[:50]}" if g('Artist') else '')}


def _year(x, p):
    v = next((v for v in _claims(x, p) if isinstance(v, dict) and (v.get('precision') or 0) >= 9), {})
    m = re.match(r'\+(\d{4})-', str(v.get('time') or '')); return int(m[1]) if m else 0


_years = lambda t: [int(y) for y in re.findall(r'(?<!\d)(1[5-9]\d\d|20\d\d)(?!\d)', str(t or ''))]
RE_COPY = re.compile(r'(?i)\b(?:scan\w*|reprodu\w*|photograph of|copy|repro|postcard|postkarte|painting|painted|gemälde|drawing|zeichnung|engraving|stich|lithograph\w*|oil on|restored|restoration|archives?|archiv|collection|sammlung|museum|library|before \d|vor \d)\b')
GROWN = 15
RE_TAKEN = re.compile(r'(?i)\b(?:published|taken|photo\w*|picture|portrait|yearbook|aufgenommen|aufnahme|foto\w*|circa|ca?\.)[^|.;]{0,25}?(?<!\d)(1[5-9]\d\d|20\d\d)(?!\d|s\b)')
RE_MAKER = re.compile(r'(?i)\b(?:photo\w*|foto\w*|by|von|creator|artist|collection|sammlung|paint\w*|founded|gegründet)\b')


def _latest(date):
    """The last year the date of a picture allows ('1970s' = 1979, 'after 1935' = open, 'circa 1932' = 1937); 0 = none, or only the start value of a camera's clock."""
    d = str(date or ''); ys = _years(d)
    if not ys or re.match(r'\s*(?:1970|1980|2000)-01-01\b', d): return 0
    if re.search(r'(?i)\b(?:after|since|nach|seit)\b', d): return 9999
    return max(ys + [int(y) + 9 for y in re.findall(r'(?<!\d)(\d{3}0)(?:s\b|er\b)', d)]) + 5 * bool(re.search(r'(?i)\b(?:circa|ca?\.|um|about)', d))


def _by_upload(e):
    """The date is the day the file was scanned / uploaded (at most a month before the upload), not surely the day of the picture."""
    try: a, b = (time.mktime(time.strptime(re.search(r'\d{4}-\d\d-\d\d', str(e.get(k) or ''))[0], '%Y-%m-%d')) for k in ('date', 'up'))
    except (TypeError, ValueError, OverflowError): return False
    return -2 <= (b - a) / 86400 <= 31


def portrait_fault(e):
    """F1760 ('John Williams' of 'Stoner', born 1922: Wikidata's picture 'John Edward Williams.png' is a man out of the 'History of Virginia, Volume VI', published in 1924): what Commons says about the picture contradicts the person's dates.
    Dates nobody can read, or none, are no contradiction. Seen: picture older than the grown person; a photo taken years after the death (a grave, a namesake); other dates of life in the description or a category 'YYYY births'.
    Not seen: another person without any date - nothing but the wrong entry itself tells it."""
    born, died = e.get('born') or 0, e.get('died') or 0
    if not born:   # the article's own first bracket: '(August 29, 1922 – March 3, 1994)', '(* 1959 in ...'
        m = next((m for t in (e.get('ten'), e.get('tde')) if (m := re.search(r'\(([^()]{0,160}\d{4}[^()]*)\)', str(t or '')[:400])) and re.search(r'(?i)\bborn\b|\bgeb\.|\bgeboren|\*|\d{4}[^()\d]*[–—-][^()]*\d{4}|†', m[1])), None); y = _years(m[1]) if m else []   # '(2005)' is the year of a book
        born = y[0] if y else 0
    if not born: return ''
    name, said, date = (str(e.get('lic') or '')).rsplit(',', 2)[0], str(e.get('said') or ''), _years(e.get('date'))
    own = {M._toks(n)[-1] for n in e.get('n') or [] if M._toks(n)}
    for m in re.finditer(r'(?<!\d)(1[5-9]\d\d|20\d\d)\s*(?:[-–—]|bis|to)\s*(1[5-9]\d\d|20\d\d)(?!\d)', t := f'{name} {said}'):
        a, b, lead = m[1], m[2], re.split(r'[|;]', t[max(0, m.start() - 40):m.start()])[-1]
        if RE_MAKER.search(lead) or re.match(r'(?i)[)\], ]*(?:photogra|fotogra)', t[m.end():]) or own and not own & set(M._toks(re.sub(r'[^\w\s.\'’-]', ' ', lead))): continue   # 'Carl Van Vechten (1880-1964), photographer', 'publishing house 1920-1980': not said of the person shown
        if 25 <= int(b) - int(a) <= 105 and abs(int(a) - born) > 2 and abs(int(b) - (died or int(b) + 9)) > 2: return f'the picture is of somebody who lived {a} - {b}'
    births = [int(y) for y in re.findall(r'(?i)(?<!\d)(\d{4}) births\b|\bborn (?:in )?(\d{4})', said) for y in y if y]
    if births and all(abs(y - born) > 2 for y in births): return f'the picture is of somebody born in {births[0]}'
    text = [y for y in _years(f'{name} {said}') if abs(y - born) > 1]
    grown = born + (min(GROWN, max(3, (died - born) // 2)) if died else GROWN)   # Anne Frank (1929 - 1945): every photo of her shows a child
    last = _latest(e.get('date'))
    if last and last < grown and max(text, default=0) < grown: return f'the picture is older ({max(date)}) than the grown author (born {born})'
    shot = [int(y) for y in RE_TAKEN.findall(said)]   # a bare year is anything: '1984' (a novel), 'founded in 1636', the number of a catalogue
    if shot and max(text + shot) < grown and (not date or max(date) > (died or 9999)): return f'the picture is older ({max(shot)}) than the grown author (born {born})'   # the date is only the day of the upload
    free = re.search(r'(?i)public domain|\bpd\b|cc0', str(e.get('lic') or ''))
    if date and died > 1850 and min(date) > died + 1 and not free and not _by_upload(e) and not RE_COPY.search(f'{name} {said}') and not any(born < y <= died + 1 for y in text): return f'the picture was taken after the death ({min(date)}, died {died})'
    return ''


IPA = '[ˈˌəɪʊɛɔæʃʒŋɡɑɒʌːɜθðɹʁɐœøɻʔɾɲʲ]'
LANGS = r'(?:US|UK|British|American|English|French|German|Austrian|Swiss|Spanish|Italian|Polish|Dutch|Danish|Swedish|Norwegian|Czech|Hungarian|Russian|Hebrew|Portuguese|Mandarin|Welsh|Irish|Scottish(?: Gaelic)?)'
WHEN = r'(?:born|née|né|geb\.|geboren|\*|†|c\.|circa|\d{1,2}[ .]|\d{4}|January|February|March|April|May|June|July|August|September|October|November|December)'


def brackets(t):
    """F1762: the pronunciation out of the brackets behind the name, the dates stay: '(DOYTCH; born 18 May 1953)', '(French pronunciation: December 6, 1904 - ...)', '(BAY-dər GHINZ-burg; née Bader; ...)', 'Cham (Spanish) (born 1976)', 'de Waal, (born'.
    '(pronounced Owen)' and names in another script can be read and stay."""
    t = str(t or '')
    def one(m):
        x = m[2]
        if not re.search(rf'{IPA}|(?i:pronunciation|\blisten)|^\s*[;,:]|^{LANGS}:?\s+(?={WHEN})|^[^;()\d]*[A-Z]{{2,}}[^;()\d]*;|^\s*$', x): return m[0]
        y = re.sub(rf'(?i:listeni?)?\s*(?:/[^/()]*{IPA}[^/()]*/|\[[^\]()]*{IPA}[^\]()]*\])', '', x)
        y = re.sub(rf'(?:\b{LANGS}\s+)?(?i:pronunciation|pronounced|IPA)\s*:?\s*(?=$|[;,]|{WHEN})|\b(?i:listeni?)\b', '', y); y = re.sub(rf'(?:^|(?<=;))\s*(?:{LANGS}(?:,?\s*(?:and |also )?{LANGS})*)\s*:?\s*(?=$|[;,]|{WHEN})', '', y)
        ps = [p.strip(' ,:') for p in y.split(';')]
        keep = [p for i, p in enumerate(ps) if p and not (len(ps) > 1 and not re.search(r'\d', p) and (re.search(IPA, p) or re.fullmatch(r"(?=.*(?:[A-Z]{3,}-|-[A-Z]{3,}|^[A-Z]{5,}$))[A-Za-z' -]+", p)))]
        return f"{m[1]}({'; '.join(keep)})" if keep else ''
    h, r = t[:600], t[600:]
    if h.count('(') > h.count(')'): i = h.rfind('('); h, r = h[:i], h[i:] + r
    h = re.sub(r'(\s*)\(([^()]*)\)', one, h)
    h = re.sub(rf'\s*\({LANGS}\)(?=\s*\((?:born|\*|\d))', '', h); h = re.sub(rf',\s*(?=\({WHEN})', ' ', h)
    return re.sub(r'(?<=\S) {2,}(?=\()| +(?=[,;.](?:\s|$))', lambda m: ' ' if m[0] and m.end() < len(h) and h[m.end()] == '(' else '', h) + r


def intro(t):
    """Wikipedia's introduction without what the plain text leaves behind: pronunciation, empty brackets, other scripts."""
    t = brackets(re.sub(r'\s+', ' ', str(t or '')))
    t = re.sub(r'/[^/()\n]{2,60}/\s*[;,]?\s*|\[[^\]\n]{2,60}\]\s*[;,]?\s*', '', t)
    t = re.sub(r'\b(?:pronounced|IPA|listen|pronunciation)\b:?\s*[;,]?\s*(?=[);])', '', t)
    t = re.sub(r'\(\s*[;,:]\s*', '(', re.sub(r'\s*[;,:]\s*\)', ')', t)); t = re.sub(r'\s*\(\s*\)', '', t)
    return re.sub(r'\s+([,.;])', r'\1', brackets(t)).strip()[:6000]


RE_SHARED = re.compile(r'(?i)\b(?:shared|joint(?:ly)?|collective(?:ly)?|house name|collaborat\w*|co-?(?:writ|author)\w*|together|one of (?:the |several |many )?(?:authors|writers)|wife|husband|brothers?|sisters?|both|duo|couple|team|gemeinsam\w*|zusammen|mehrere\w*|sammelpseudonym)\b')


def pen_name(e, names):
    """Our name is only an ALIAS of this person (Joanne Rowling = 'Robert Galbraith'): the article has to say so, and must not speak of a shared one there ('Erin Hunter', 'James S. A. Corey', 'Ilona Andrews' are several people:
    neither the face nor the life of one of them)."""
    said = [s for t in (e.get('ten'), e.get('tde')) if t for s in M.sentences(t) for n in names if f' {M._phrase(n)} ' in f' {M._phrase(s)} ']
    return bool(said) and not any(RE_SHARED.search(s) for s in said)


def person(p, cache):
    """The one Wikidata person behind the books of p -> {'q', 'n', 'url', 'lic', 'ten', 'tde', ...}, {} (none, or two different ones), None = not (completely) asked."""
    W, P, found = cache.get('wdw') or {}, cache.get('wdp') or {}, {}
    if p.get('split'): return {}
    works = works_of(p['books'])[:12]
    for q in works:
        if q not in W: return None
        for a in W[q]['a']:
            if a not in P or P[a].get('v') != PV and P[a].get('url') and any(M.same_name(n, x) for n in p['names'] for x in P[a].get('n') or []): return None   # review: a picture nobody could judge yet (Commons gave no answer) waits
            if P[a].get('q5') and any(M.same_name(n, x) for n in p['names'] for x in P[a].get('n') or []):
                if any(M.same_name(n, x) for n in p['names'] for x in P[a].get('lab') or P[a]['n']) or len(W[q]['a']) == 1 and pen_name(P[a], p['names']): found[a] = P[a]
                else: return {}   # a pen name that is not proven to be this one person's
    if len(found) != 1: return {}
    e = dict(next(iter(found.values()))); f = portrait_fault(e) if e.get('url') else ''   # judged here, from what is kept: a stricter rule needs no new request
    if f: e.pop('url'); e['why'] = f
    return {'q': next(iter(found)), **e}


# ------------------------------------------------------------------------------------------------------- the e-book's own page
RE_ABOUT = re.compile(r"(?i)^\W*(?:(?:a note )?(?:about|meet|on) the (?:authors?|writers?|editors?)|(?:the )?author(?:['’]?s)? (?:bio(?:graphy)?|profile|page)|biographical note|about the author and .{3,60}|"
                      r"(?:über|zu|zum|zur) (?:den |die |der |dem )?autor(?:in|en|innen)?|(?:der autor|die autor(?:in|en))|autoren(?:porträt|portrait|info(?:rmation)?|vita)|(?:zur person|vita))\W*$")
RE_NAME_HEAD = re.compile(r"(?i)^\W*(?:about|meet|über)\s+(.{3,60}?)\W*$")
RE_NEXT = re.compile(r"(?i)^\W*(?:about the (?:publisher|narrator|translator|illustrator|artist|series|book|type)|(?:the |about )?(?:translator|illustrator)\b|(?:also|other|more|further)\b.{0,40}\b(?:by|from|books|titles|novels)\b|books by\b|by the same|by [\w. ]{3,40}\W*$|"
                     r"acknowledge?ments?|copyright|newsletter|connect with|stay in touch|follow\b|discover (?:more|your)|table of contents|contents|glossary|appendix|notes|index|weitere (?:titel|bücher)|über das buch|impressum|danksagung|chapter \d|kapitel \d|the end|"
                     r"(?:a )?(?:note|word) (?:from|on|about)|(?:about|meet|über)\s+[A-ZÄÖÜ].{2,50}$|if you (?:enjoyed|liked|loved)\b|look out for\b|turn the page\b|read on\b|keep reading\b|praise for\b|soundtrack\b|wenn (?:ihnen|dir)\b|(?:an? )?(?:interview|excerpt|extract|leseprobe|preview)\b)")
RE_LEGAL = re.compile(r"(?i)©|\(c\)\s*\d|\bcopyright\b|\ball rights reserved\b|\balle rechte\b|\bisbn\b|\bgmbh\b|\bfirst published\b|\bpublished by\b|\bprinted in\b")   # 'Die Therapie': the imprint stands under the text about Sebastian Fitzek


def _is_head(x, names):
    if len(x) > 70: return False
    if RE_ABOUT.match(x): return True
    m = RE_NAME_HEAD.match(x)
    return bool(m) and any(M.key_of(m[1]) == M.key_of(n) for n in names)


def _tells(t, name):
    """The text speaks of this person by name near its beginning - the full name ('Jane Doe', 'Jane A. Doe', 'Abraham (Avi) Loeb'), not only the surname."""
    k = M._toks(name)
    if not k: return False
    for h in dict.fromkeys((t[:260], re.sub(r'\w+ \((\w+)\)', r'\1', t[:260]))):
        w = M._toks(h)
        if len(k) == 1:
            if k[0] in w: return True
            continue
        long = [x for x in (k[0], k[-1]) if len(x) > 1]
        if k[-1] in w and all(x in w for x in long) and (len(k[0]) > 1 or any(a[:1] == k[0] and k[-1] in w[i + 1:i + 5] for i, a in enumerate(w))): return True
    return False


RE_IMPRINT = re.compile(r'(?i)©\s*(?:by |\d)|\bcopyright ©|\ball rights reserved\b|\balle rechte\b|\bisbn\b|\bprinted in\b')   # 'The Phantom Menace©' is none
RE_PRAISE = re.compile(r"[—–―]\s*[A-Z][^.!?]{2,90}$")
RE_CREDIT = re.compile(r'(?i)^\W*(?:©|\(c\)|copyright\b|photo|foto|image\b|portrait\b|courtesy\b)')
RE_ALSO = re.compile(r"(?i)\b(?:also known as|better known as|a\.?k\.?a\.?|writing as|writes as|writes under|under the (?:pen ?name|pseudonym|name)|pen ?name|pseudonym)\b")
RE_PAIR = re.compile(r"(?:They|Both|Together|The (?:couple|two|pair|authors|brothers|sisters)|The [A-Z][\w’'-]+s)\b")
RE_SOMEBODY = re.compile(r"(?:(?:Dr\.?|Prof\.?|Professor|Sir|Dame) )?(?:[A-Z][\w.'’-]+ ){2,4}(?:is|was|has|had|lives|writes|teaches|makes|holds|grew|works|ist|lebt|wurde)\b")


def _other_first(y, names, others):
    """review ('Zach makes comics.' behind Kelly Weinersmith's sentences): the text goes on with another author of the book by his first name or surname alone; a surname both have says nothing."""
    m = re.match(r"(?:(?:Dr|Mr|Mrs|Ms|Prof)\.? |Professor )?([^\W\d_][\w’'-]+)", y); w = M._toks(re.sub(r"[’']s$", '', m[1])) if m else []
    mine = {x for n in names for x in M._toks(n)}
    return bool(w) and any(w[0] in (k[0], k[-1]) for o in others if (k := M._toks(o))) and w[0] not in mine


def _somebody_else(y, names):
    """review ('John Roe is the author of the Fox series, written with Jane Doe'): the paragraph begins with the full name of somebody who is not our author, and no 'also known as' ties the two."""
    m = RE_SOMEBODY.match(y) or re.match(r"(?:[A-Z][\w.'’-]+ ){2,4}(?=\((?:co-?)?(?:editor|illustrator|translator|narrator|consultant|photographer)\b)", y)
    return bool(m) and not re.match(r"(?:The|A|An|In|His|Her|My|Our|Mr|Mrs|Ms|New York|USA|Wall Street|Sunday Times)\b", y) and not any(_tells(m[0], n) or n.lower() in m[0].lower() for n in names) and not RE_ALSO.search(y[:260]) and not any(re.search(rf"(?i)\bas {re.escape(n)}\b", y[:260]) for n in names)


def _own_part(p, names, others):
    """F1886: a paragraph about several people ('The Weinersmiths ... Dr. Kelly Weinersmith is an adjunct faculty member ... Zach Weinersmith makes ...'): the sentences from the one that begins with our author to the next person's or the couple's."""
    out = []
    for s in M.sentences(p):
        mine = any(_tells(s[:60], n) for n in names) and bool(RE_SOMEBODY.match(s)) and not any(_tells(s[:60], o) for o in others)
        if not mine and (RE_PAIR.match(s) or RE_SOMEBODY.match(s) or _other_first(s, names, others) or any(_tells(s[:40], o) for o in others)):
            if out: break
            continue
        if mine or out: out.append(s)
    return ' '.join(out)


def about(lines, names, others=(), headed=False):
    """The biography on one page (its lines) -> '' or the text. names: spellings of our author, others: the book's other authors.
    A page about several people gives only the paragraphs that begin with our author, up to the next one's name.
    headed (F1884): the table of contents or the name of the file calls the whole page 'About the Author', on the page itself the heading is a picture or missing."""
    heads = [i for i, x in enumerate(lines) if _is_head(x, names)]
    for i in heads or ([-1] if headed and sum(map(len, lines)) < 60000 else []):
        x = lines[i] if i >= 0 else 'about the authors' if others else 'about the author'
        rest = lines[i + 1:]
        while rest and (len(rest[0]) < 80 and RE_CREDIT.match(rest[0]) or len(rest[0]) < 40 and re.match(r'(?i)\W*(?:&|and|und)\W+(?:the )?(?:illustrator|translator|editor|narrator|artist|contributor)s?\W*$', rest[0])):   # F1884 ('Brian Klaas', 'Avi Loeb'): the photo's credit under the heading is no imprint
            if re.search(r'(?i)illustrator|translator|editor|narrator|artist|contributor', rest[0]): x = 'about the authors'
            rest = rest[1:]
        many = i < 0 or bool(others) or bool(re.search(r'(?i)\b(?:authors|editors|autoren|contributors)\b|\bauthor (?:and|&) \w+', x)); out, head_ = [], False   # i < 0: the introducer or the illustrator may follow without any heading ('We Have Always Lived in the Castle')
        for y in rest[:400 if many else 39]:
            if RE_NEXT.match(y) and len(y) < 90 and not (many and any(_tells(y, n) for n in names)) or RE_LEGAL.search(y) and not (many and len(y) > 200 and (RE_SOMEBODY.match(y) or not RE_IMPRINT.search(y))) or out and len(y) < 120 and re.search(r'[:?]\W*$', y) and not _tells(y, names[0]): break   # questions to the author, 'Lieblingssatz aus dem Buch:'
            out.append(y)
            if sum(map(len, out)) > (60000 if many else 4000): break
        while out and re.match(r"['‘\"“„»]", out[0]) and not any(_tells(out[0][:90], n) for n in names): out.pop(0)   # a motto of the author in front ('Sapiens')
        while out and len(out[0]) < 60 and not re.search(r'[.!?]\W*$', out[0]) and not (many and any(_tells(out[0], n) for n in names)): out.pop(0)   # the name as a second heading, 'Photo: ...'
        if not out: continue
        if many:
            mine, on = [], False
            for y in out:
                head = y[:90]; both = bool(RE_ALSO.search(y[:160])) and any(_tells(y[:160], n) for n in names)   # F1886 ('Christopher Hall, also known as Maxlex, is ...'): the other name on the cover is his own
                if both or any(_tells(head, n) for n in names) and not _somebody_else(y, names) and not any(_tells(y[:40], o) for o in others) and not (others and RE_PAIR.match(y)): on = True
                elif any(_tells(head, o) for o in others) or on and (_other_first(y, names, others) or RE_PAIR.match(y) or RE_SOMEBODY.match(y) or len(y) > 60 and re.match(r"(?:[A-Z][A-Z.'’-]+ ){2,4}", y)): on = False   # the next person, also one ABS does not name
                if i < 0 and mine and re.match(r"['‘\"“„»]", y): on = False   # praise
                if on and len(y) < 40 and not re.search(r'[.!?]\W*$', y) and any(_tells(y, n) for n in names): head_ = True; continue   # his name as a heading
                if on: mine.append((_own_part(y, names, others) if others and not both and any(_other_first(s, names, others) for s in M.sentences(y)[1:]) else '') or y)
            if not mine and others and len(others) < 4: mine = [y for y in out if len(y) > 100 and any(_tells(y[:120], n) for n in names) and all(_tells(y[:120], o) for o in others)][:1]   # F1886 ('STEVEN NAIFEH and GREGORY WHITE SMITH graduated from ...'): one text about all of them
            if not mine: mine = [z for y in out if (z := _own_part(y, names, others))][:1]
            out = mine
        elif _somebody_else(out[0], names): continue   # review: an author advertised at the end of the book, the foreword's writer
        else: out = out[:next((j for j, y in enumerate(out) if j and _somebody_else(y, names)), None)]   # 'Jeff Kirkham (editor/consultant) served ...', 'BEN MCSWEENEY is an illustrator ...'
        t = '\n'.join(out)
        if re.match(r'(?:His|Her|Their|Seine?|Ihre?)\b', t): continue   # the beginning is missing
        if len(set(re.findall(r'\b(?!Ma?c|De|La|Le|Van|Fitz)[A-Za-z]*[a-z][A-Z][a-z]{2,}', t))) >= 4: continue   # review: the file lost its spaces ('New YorkTimes', 'TheKill Order')
        if i < 0 and not (M.RE_PERSON.search(t) and re.search(r"\b(?:is|was|has|lives|born|writes|grew|ist|wurde|lebt)\b", t[:300])): continue   # without a heading of its own the page has to sound like one
        if out and (head_ or any(_tells(t, n) for n in names)): return t[:4000]
    return ''


def flap(lines, names):
    """F1887 ('Author Ryo Kawakami is an award-winning novelist as well as a game designer', Kij Johnson's cover flap): a short page without a heading, one paragraph of which begins with the author's full name and says what he is or where he lives."""
    if sum(map(len, lines)) > 3000 or any(RE_LEGAL.search(x) for x in lines): return ''
    for j, y in enumerate(lines):
        after = lines[j + 1] if j + 1 < len(lines) else ''
        if RE_PRAISE.search(y) or re.match(r'\s*[—–―-]', after) or len(after) < 70 and re.search(r'(?i)\b(?:times|review|post|guardian|kirkus|weekly|journal|author of)\b', after): continue   # review ('Jane Doe has written a masterpiece. —John Roe, bestselling author of ...'): praise
        for n in names:
            if len(M._toks(n)) > 1 and 90 < len(y) < 2000 and re.match(rf"(?i:author |dr\.? |professor )?(?i:{re.escape(n)})(?: \([^)]*\))? (?i:is|was|lives|has (?:written|worked|won|published|been)|teaches|works|grew up|studied|ist|wurde|lebt)\b", y) and RE_TRADE.search(y[:400]): return re.sub(r'^(?i:author) (?=[A-Z])', '', y)
    return ''


RE_TRADE = re.compile(r"(?i)\b(?:author|co-?author|writer|novelist|professor|journalist|historian|physicist|scientist|biologist|psychologist|philosopher|economist|mathematician|curator|lecturer|researcher|born in|bestselling|autorin?|schriftsteller(?:in)?|geboren)\b")
RE_FILE = re.compile(r'(?i)about[-_ ]?the[-_ ]?(?:author|contributor)|author[-_ ]?bio|(?:^|[_-])ata\d?(?:[_.-]|$)|^about[-_ ]?author|ueber[-_ ]?(?:den|die)[-_ ]?autor')


def read_about(f, people, others):
    """{key of the name: text} for people ([[spellings]]) of one EPUB (file object). Only pages called 'about...', and the first 12 and last 25 of the reading order."""
    import ebook_content as C
    try: z = zipfile.ZipFile(f)
    except Exception as e: raise C.Unreadable(f'no EPUB ({type(e).__name__})')
    out, spare = {}, {}
    with z:
        info = {i.filename: i for i in z.infolist()}
        order = [n for n in info if re.search(r'(?i)\.x?html?$', n)]
        opf = next((n for n in info if n.lower().endswith('.opf')), None)
        if opf:   # the reading order of the file's own record
            import posixpath, urllib.parse
            page = lambda n, cap=1_500_000: z.open(info[n]).read(cap).decode('utf-8', 'replace')
            with z.open(info[opf]) as h: o = h.read(3_000_000).decode('utf-8', 'replace')
            at = lambda tag: {k.lower(): html.unescape(v) for k, _, v in re.findall(r'([\w:-]{1,40})\s*=\s*(["\'])(.*?)\2', tag, re.S)}
            man = {a.get('id'): posixpath.normpath(posixpath.join(posixpath.dirname(opf), urllib.parse.unquote(a.get('href') or ''))) for a in map(at, re.findall(r'<(?:\w{1,20}:)?item\b[^<>]{0,5000}>', o))}
            order = [n for n in (man.get(at(t).get('idref')) for t in re.findall(r'<(?:\w{1,20}:)?itemref\b[^<>]{0,5000}>', o)) if n in info] or order
        near, calls = [], set()
        if opf:   # what the table of contents calls so, wherever it stands (long previews behind it)
            try: near = [t[2] for t in C.toc_of(page, info, next((posixpath.normpath(posixpath.join(posixpath.dirname(opf), urllib.parse.unquote(a.get('href') or ''))) for a in map(at, re.findall(r'<(?:\w{1,20}:)?item\b[^<>]{0,5000}>', o)) if 'nav' in (a.get('properties') or '').split()), '')) if t[2] in info and any(_is_head(t[1], ns) for ns in people)]
            except Exception: pass
        calls = set(near)
        order = list(dict.fromkeys(order)); near += [n for n in order if re.search(r'(?i)about|author|autor|\bata\b|bio', n.rsplit('/', 1)[-1])]
        calls |= {n for n in order if RE_FILE.search(n.rsplit('/', 1)[-1])}
        for n in dict.fromkeys([*near, *order[:-26:-1], *order[:12]]):
            if info[n].file_size > 1_500_000: continue
            try:
                with z.open(info[n]) as h: raw = h.read().decode('utf-8', 'replace')
            except Exception: continue   # one damaged or encrypted page
            if n not in calls and info[n].file_size > 9000 and not re.search(r'(?i)author|autor|about|über|meet|biograph|vita|zur person', re.sub(r'<[^<>]*>', '', raw)): continue   # F1884 ('A<small>BOUT</small> ...'): small capitals
            L = C.lines_of(raw)
            for names in people:
                k = M.key_of(names[0])
                if k not in out and (t := about(L, names, others, n in calls)): out[k] = t
                elif k not in out and k not in spare and (t := flap(L, names)): spare[k] = t
            if len(out) == len(people): break
    return {**spare, **out}


def _import_waits(at=[0, False]):
    """ABS has got a book since this run began (asked every 30 s): the reading by day makes room for it."""
    if time.time() - at[0] < 30: return at[1]
    at[0], at[1] = time.time(), False
    for l in dict.fromkeys([*M.A.LIBRARY_IDS, *M.A.EBOOK_LIBRARY_IDS]):
        try: new = (M.A.abs_session.get(f'{M.A.ABS_URL}/api/libraries/{l}/items', params={'sort': 'addedAt', 'desc': 1, 'limit': 3, 'minified': 1}, timeout=20).json() or {}).get('results') or []
        except Exception: continue
        if any(float(i.get('addedAt') or 0) / 1000 > M.A.PROC_START for i in new if isinstance(i, dict)): at[1] = True
    return at[1]


def ebooks(people, cache, budget=STOCK, save=lambda: None):
    """F1682: opens e-books for the people without a biography -> number of files still to be read (another night). At most 3 files a person, never the same file twice."""
    import ebook_content as C
    st, left, opened, fails, night = cache.setdefault('eb', {}), 0, 0, 0, C.night()
    # review: AUTHOR_EBOOKS_NOW = files (run setting of ONE run started on purpose, with AUTHORS_NOW): the stock at any hour, so many files a day, two hours at most, not after AUTHOR_EBOOKS_UNTIL, and it stops when an import waits
    now_, until, t0, why, day = int(getattr(M.A, 'AUTHOR_EBOOKS_NOW', 0) or 0), str(getattr(M.A, 'AUTHOR_EBOOKS_UNTIL', '') or ''), time.time(), '', time.strftime('%Y-%m-%d')
    done = (cache.get('ebn') or {}).get(day, 0) if now_ else 0
    if now_: night, budget = True, max(0, min(now_, NOW_MAX) - done)
    for p in people:
        k = M.key_of(p['names'][0])
        have = [b for b in p['books'] if b.get('epub')]
        seen = lambda b: (e := st.get(b['id'])) and e.get('v') == EBV and (k in e.get('n', ()) or 'fail' in e and time.time() - e['t'] < RETRY * 86400)
        if any((st.get(b['id']) or {}).get('a', {}).get(k) for b in have): continue
        tried = sum(1 for b in have if seen(b))
        for b in sorted(have, key=lambda b: (b.get('lang') not in (None, '', 'English', 'en'), -(b.get('added') or 0))):
            if tried >= 3: break
            if seen(b): continue
            fresh = (b.get('added') or 0) > (time.time() - C.NEW_H * 3600) * 1000   # still on the cache disk, as F1190
            if now_ and not why: why = 'the time given is over' if until and time.strftime('%Y-%m-%d %H:%M') >= until else 'two hours are over' if time.time() - t0 > NOW_SEC else 'an import waits' if _import_waits() else ''
            if why or fails >= 3 or opened >= budget or not (fresh or night): left += 1; break
            opened += 1; tried += 1
            if now_:
                cache['ebn'] = {day: done + opened}
                if opened % 50 == 0: save(); logging.info(f'   👤 "About the author": {opened} e-books read in {time.time() - t0:.0f} s')
            try: t = read_about(C.fetch(M.A, b['id'], b.get('size') or 0), [p['names']], [n for n in b.get('au') or [] if not any(M.same_name(n, x) for x in p['names'])])
            except (C.Unreadable, zipfile.BadZipFile) as e: st[b['id']] = {'t': int(time.time()), 'v': EBV, 'fail': str(e)[:80]}; continue
            except Exception as e: fails += 1; left += 1; logging.debug(f"   👤 e-book '{b['title']}' not read ({type(e).__name__}) - again next run"); break   # ABS did not deliver it: no answer
            e = st.get(b['id']) or {}
            if e.get('v') != EBV or 'fail' in e: e = {'v': EBV, 'n': [], 'a': {}}
            st[b['id']] = {'t': int(time.time()), 'v': EBV, 'n': [*e['n'], k], 'a': {**e['a'], **t}}
            if t: break
    if opened: logging.info(f'   👤 "About the author" looked for in {opened} e-books' + (f', stopped: {why}' if why else ''))
    return left


def unread(p, cache):
    """An e-book of p that may still hold the page (at most three files a person are opened)."""
    k, st = M.key_of(p['names'][0]), cache.get('eb') or {}
    have = [b for b in p['books'] if b.get('epub')]; seen = [b for b in have if (e := st.get(b['id'])) and e.get('v') == EBV and (k in e.get('n', ()) or 'fail' in e)]
    return len(seen) < min(3, len(have))


def own_pages(p, cache):
    """The texts of the e-books' own pages about p."""
    k = M.key_of(p['names'][0])
    return list(dict.fromkeys(t for b in p['books'] if (t := ((cache.get('eb') or {}).get(b['id']) or {}).get('a', {}).get(k))))
