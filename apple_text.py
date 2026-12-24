"""F1310 (2026-12-24: 23 e-books without a description, no source had one): Apple Books as the LAST source of an EMPTY e-book description.
Apple was asked before (F770, in the ISBN step of a book), but only once in its life, and `comic_of778` threw away the light novels: J-Novel Club files 'Hell Mode: Volume 5' under Fantasy
first and under Manga as well; the real manga ('Hell Mode (Manga): Volume 5') has the manga genre in the first place. So: the last step of every run that has all titles settled, import
runs for their new books too, the answers the cover search has already got in this run are used again (`ebook_meta.apple_raw1310`), and a book is asked again after WAIT_DAYS.
Never replaces a text. A sure match only (`fits`), the text through the cleaning and the checks every description goes through (`text`, `alien`). Journal source: SRC."""
import logging, os, re, time

FILE = 'apple_text1310.json'  # {library_item: {'q': title|author|language asked for, 't': time, 'r': 'none' or why the entry was refused}} - only real answers, never an outage
SRC, PER_RUN, WAIT_DAYS = 'ebook_apple1310', 20, 30  # requests per run (spaced and counted with the cover search's: APPLE_GAP, APPLE_PER_RUN); days until a book without a text is asked again
RE_NOT_THE_BOOK = re.compile(r"(?i)\b(?:sampler|preview|excerpt|companion|analysis|cliffs?notes|sparknotes|(?:study|reader['’]?s|reading|teacher['’]?s|discussion) guide|notes on|unofficial|trivia|coloring book|boxe?d? ?set|bundle"
                             r"|abridged|gek(?:ü|ue)rzte?|young readers?|(?:screen|stage)play|a play|theat(?:re|er)|drehbuch|leseprobe|dramati[sz](?:ed|ation)|retold|adapted|prequel|sequel|deleted scenes)\b")
_W = 'one two three four five six seven eight nine ten eleven twelve'.split(); _O = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split()
_R = 'i ii iii iv v vi vii viii ix x xi xii'.split(); _D = 'erste zweite dritte vierte fünfte sechste siebte achte neunte zehnte elfte zwölfte'.split()
RE_VOLUME = re.compile(r'(?i)[\s,:–-]*\b(?:volume|vol\.?|book|band|part|teil)\s*0*(\d{1,3})\b(?![.\d])')
RE_SAYS_NO = re.compile(rf"(?i)\b(?:volume|vol\.|book|band)\s+(\d{{1,3}}|{'|'.join(_W + _R[1:])})\b(?!\s*(?:-|–|to|through|and|bis|und|&)\s*\d)|\b(?:the|this)\s+(?:[\w'’-]+\s+){{0,2}}?({'|'.join(_O)})\s+(?:and\s+final\s+)?(?:[\w-]+\s+)?(?:book|volume|novel|instal?lment|entry)\b"
                        rf"|\b({'|'.join(_D)})[rnms]?\s+(?:[\w-]+\s+)?(?:band|teil|roman|buch|fall)\b")
RE_SERIES_TEXT = re.compile(r"(?i)\b(?:the|this) (?:[\w'’-]+ ){0,6}(?:series|saga|trilogy|cycle|chronicles) (?:follows|tells|chronicles|is|are|consists|comprises|spans|includes|contains|collects)\b|\b(?:die|diese) (?:[\w-]+ ){0,4}[\w-]*(?:reihe|serie|saga|trilogie) (?:erzählt|handelt|umfasst|besteht|ist|folgt)\b")
# more books than one, whatever title stands in the text: 'the first three novels of Dune in one volume'
RE_SET_TEXT = re.compile(r"(?i)\b(?:books?|volumes?|bände|band|bücher) \d+\s*(?:-|–|to|through|and|bis|und|&)\s*\d+\b|\bcomplete (?:series|saga|trilogy|collection)\b|\bfirst (?:two|three|four|five|six|\d+) (?:[\w'’-]+ ){0,2}(?:books|novels|volumes)\b"
                         r"|\b(?:contains|collects|includes|gathers|comprises) (?:both |all |the )(?:[\w'’-]+ ){0,2}(?:books|novels|volumes)\b|\bin (?:one|a single) volume\b|\bin einem band\b|\b(?:box(?:ed)? ?set|omnibus|sammelband|gesamtausgabe)\b")
# a text that says itself that it belongs to another form of the book: the comic, a summary, an abridged edition, the recording
RE_OTHER_FORM = re.compile(r"(?i)\b(?:manga|comics?|graphic|webtoon)\b[\w ,'’-]{0,25}\b(?:adapta?tion|version|edition)\b|\b(?:this|a|an|our) (?:[\w-]+ ){0,2}(?:summary|study guide)\b|\babridged\b|\bgekürzte\b|\bfor young(?:er)? readers\b|\bhours of (?:listening|audio)\b|\blesung\b|\bhörbuch\b")
# what the shop may add behind the title: a tagline, never a name of its own ('Tower: The Lost Story of Anna', 'Dune: A Short Story' are other works; same_tail768 lets every tail with 'story' / 'novel' pass)
RE_TAGLINE = re.compile(r"(?i)(?:(?:an?|ein|eine) (?:[\w'’-]+ ){0,6}?)?(?:novel|roman|thriller|krimi(?:nalroman)?|memoir|litrpg|gamelit|romance|mystery|adventure|saga|series)(?: (?:novel|series|adventure))?|(?:[\w'’-]+ ){0,3}(?:anniversary|deluxe|special|collector['’]?s|revised|kindle|illustrated)(?: [\w-]+)? ?edition|(?:book|volume|vol|band|teil|part) [\w]+")
RE_AWARD = re.compile(r"(?i)\b(?:finalist|winner|award|best ?sell(?:er|ing)|notable book|best books?|book of the (?:year|month)|top ten|(?:short|long)listed|editors['’] (?:choice|pick))\b")
_Q = r'["“”„»«\'‘’]'


def praise(block):
    """Every line of this block is praise: a quote with its source, a line of awards, 'Praise for ...'."""
    import html
    def one(t):
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t))).strip()
        if not t: return True
        if re.match(r'(?i)(?:advance )?praise for\b[^.!?]{0,90}$', t) or re.fullmatch(rf'{_Q}.{{8,700}}{_Q}\s*(?:[-–—―]+|\()\s*\S[^.!?]{{1,110}}\.?\)?', t): return True
        caps = re.findall(r'[^\W\d_]', t); return bool(RE_AWARD.search(t)) and len(t) < 400 and ('***' in t or sum(c.isupper() for c in caps) >= 0.6 * len(caps) or not re.search(r'[.!?]', t) and len(t) < 160)
    return bool(re.sub(r'<[^>]+>|\s', '', block)) and all(one(x) for x in re.split(r'(?i)<br\s*/?>', block))


def blocks(d):
    """Apple's text -> its paragraphs, tags whole in each one ('<b>awards<br><br>quote<br></b><br>text')."""
    d = re.sub(r'(?i)&#xa0;|&#160;|&nbsp;|\xa0', ' ', d); br = r'(?:\s*<br\s*/?>)'
    d = re.sub(rf'(?i)({br}+)\s*((?:</(?:b|strong|i|em)>\s*)+)', r'\2\1', d); out, open_ = [], []
    for x in re.split(rf'(?i){br}{{2,}}\s*|\s*</?p\b[^>]*>\s*' if re.search(r'(?i)<br|<p\b', d) else r'\n\s*\n', d):
        t = ''.join(f'<{g}>' for g in open_) + x.strip()
        for m in re.finditer(r'(?i)<(/?)(b|strong|i|em)>', x):
            if not m[1]: open_.append(m[2].lower())
            elif m[2].lower() in open_: open_.reverse(); open_.remove(m[2].lower()); open_.reverse()
        t += ''.join(f'</{g}>' for g in reversed(open_)); t = re.sub(r'(?i)^(?:\s|<br\s*/?>)+|(?:\s|<br\s*/?>)+$', '', t)
        while (n := re.sub(r'(?i)<(b|strong|i|em)>\s*</\1>', '', t)) != t: t = n
        if re.sub(r'<[^>]+>|\s', '', t): out.append(re.sub(r'\s*\n\s*', ' ', t))
    return out


def text(E, desc, lang):
    """Apple's description as this tool writes one: without praise at both ends, shop notes and advertising, in the book's language, whole -> HTML or ''."""
    A = E.A; ps = blocks(str(desc or ''))
    while len(ps) > 1 and praise(ps[0]): ps = ps[1:]  # 'Life's Edge': 'FINALIST FOR THE PEN/E.O. WILSON ... ***A NEW YORK TIMES NOTABLE BOOK', then a quote from its review
    while len(ps) > 1 and praise(ps[-1]): ps = ps[:-1]
    d = ''.join(f'<p>{x}</p>' for x in ps)
    if not d or E.RE_SHOP770.search(A._plain_text(d)): return ''
    d = A.desc_tidy940(E.apple_clean770(d, lang) or '') or ''
    if d and (t := E.RL.own_tail(d)) and E.desc_ok755(t, lang): d = t  # closing lines of advertising (settle)
    d = E.desc_choice755('', lang, d)[0] if d else ''  # its last test: complete, no word about a recording, no web address, no advertising lead
    return '' if not d or A.fault942(d, lang) else re.sub(r'\s*<p>\s*</p>\s*', '', d)


def fits(E, b, x):
    """This entry of the shop is the book. b: {'title', 'sub', 'authors', 'series', 'lang'}. -> why not, or ''"""
    n = str(x.get('trackName') or ''); own = f"{b['title']} {b['sub']}"
    if x.get('kind', 'ebook') != 'ebook': return 'no e-book'
    # a light novel is filed under Manga, too: only the first genre counts
    if E.comic_of778(b['title'], n, (x.get('genres') or [x.get('primaryGenreName')])[:1], x.get('description')): return 'the comic'
    for rx in (RE_NOT_THE_BOOK, E.RE_OTHER825, E.RE_OMNI759):  # before the title: 'Death Valley (Box Set)'
        if rx.search(f"{n} | {x.get('artistName')}") and not rx.search(own): return 'a collection / a book about the book'
    v = lambda t: RE_VOLUME.sub(r' \1', str(t or ''))  # 'Hell Mode 5' = 'Hell Mode: Volume 5'
    if not E.same_work853(b, n, x.get('artistName')) and not (re.search(r'\d', b['title']) and E.same_work853({**b, 'title': v(b['title'])}, v(n), x.get('artistName'))): return 'another title, volume or author'
    ours = lambda a: any(E.same_author761(a, o) or E._name853(a) == E._name853(o) for o in b['authors'])
    if o := [a for a in re.split(r'\s*(?:,|&|;| and | und )\s*', str(x.get('artistName') or '')) if a and not ours(a)]: return f"'{o[0]}' beside the author"  # 'Mark Haddon & Simon Stephens' is the stage play; the artist of the manga
    parts = [p for p in re.split(r'\s*:\s*|\s+[-–—]\s+', re.sub(r'\s*[(\[][^()\[\]]*[)\]]', '', n).strip()) if p]; f = E.fold; i = next((i for i, p in enumerate(parts) if f(p) == f(b['title'])), None)
    sers = {f(s) for s, _ in b['series']}; known = lambda p: f' {p} ' in f' {f(own)} ' or p in sers or any(f' {s} ' in f' {p} ' and all(w.isdigit() or w in E.SER_WORDS853 for w in p.replace(s, ' ', 1).split()) for s in sers if s)
    if i is not None and any(not known(f(p)) and not RE_TAGLINE.fullmatch(p.strip()) for p in parts[i + 1:]): return 'another work behind the title'
    # the title is the bare name of the series: 'Hell Mode' at number 5 here, 'Hell Mode' in the shop is volume 1 (or the whole series)
    if f(b['title']) in sers and not re.search(r'\d', n) and not any(E.A.num849(q) == 1 for s, q in b['series'] if f(s) == f(b['title'])): return "only the series' name, no number"
    if E.CT.another_work(n, b['title'], b['authors'], ''): return 'another work'
    return '' if E.lang_of(E.A.text_language(str(x.get('description') or ''))) == b['lang'] else 'another language'


def alien(E, b, x, res, t):
    """The text t of the right entry x is not about this volume -> why, or ''. res: all entries of the answer."""
    A = E.A; p = A._plain_text(t); k = E.text_key792(t); names = E.core_title(b['title'])
    if o := E.foreign_text830(t, b['title'], ', '.join(n for n, _ in b['series'])) or E.sibling_text1240(t, b['title'], b['series']): return f"the text of '{o}'"
    for y in res:  # the publisher's one text for every volume
        if y is not x and k and E.text_key792(E.apple_clean770(''.join(f'<p>{q}</p>' for q in blocks(str(y.get('description') or '')) if not praise(q)), b['lang'], cut=False)) == k and not E.same_work853(b, y.get('trackName'), y.get('artistName')): return f"the same text at '{y.get('trackName')}'"
    own = E.fold(b['title']); fp = f' {E.fold(p)} '; umbrella = own in {E.fold(n) for n, _ in b['series']}  # 'The Dune series follows ...' names 'Dune', too: no proof
    if RE_SERIES_TEXT.search(p) and not (names and not umbrella and f' {own} ' in fp): return 'a text about the series'
    if RE_SET_TEXT.search(p) and not E.RE_OMNI759.search(f"{b['title']} {b['sub']}"): return 'a text about several books'
    if (m := RE_OTHER_FORM.search(p)) and not RE_OTHER_FORM.search(f"{b['title']} {b['sub']}"): return f"the text of another form of the book ('{m[0]}')"
    if own and re.search(rf' (?:sequel|prequel|follow up|companion|successor|fortsetzung) (?:to|of|von|zu) (?:\w+ ){{0,3}}?{re.escape(own)} ', fp): return 'the text of the next volume'
    mine = {int(float(q)) for _, q in b['series'] if A.num849(q) is not None} | {int(q) for q in re.findall(r'(?<![\d.])(\d{1,3})(?![\d.]*\d|[^\W\d_])', b['title'])}
    num = lambda w: int(w) if w.isdigit() else next(L.index(w) + 1 for L in (_W, _O, _R, _D) if w in L)
    said = {num(next(g for g in m.groups() if g).lower()) for m in RE_SAYS_NO.finditer(p)}
    return f"the text speaks of volume {', '.join(map(str, sorted(said)))}" if mine and said and not mine & said else ''


def find(E, b, room):
    """-> (answered by every shop asked, HTML or '', why nothing was taken). room(): may one more request go out?"""
    why = 'none'
    for store in ('',) if b['lang'] != 'english' else ('', 'gb'):  # '' = the shop of the book's language; Orbit, Gollancz ... sell in Britain only
        ok, res = E.apple_raw1310(b['title'], b['authors'], b['lang'], store, room)
        if not ok: return False, '', ''
        for x in res:
            if w := fits(E, b, x):
                if w == 'another language' and why == 'none': why = w
                continue
            t = text(E, x.get('description'), E.A.map_language(b['lang'].capitalize()))
            if not t: why = 'no whole text'; continue
            if w := alien(E, b, x, res, t): why = w; continue
            return True, t, ''
    return True, '', why


def run(E, pairs, state, faulty, dry, st, only=None):
    """pairs: the fresh listing of the e-books [(library, item)]; state: ebook_state.json (only processed books); only: the item ids of an import run's new books."""
    A = E.A; S = __import__('abs_series'); now = time.time(); empty = lambda d: not A._plain_text(A.strip_rating_block(d or '')).strip()
    path = os.path.join(A.SCRIPT_DIR, FILE); notes = A.rw_json(path, track=False); notes = {k: v for k, v in notes.items() if isinstance(v, dict)} if isinstance(notes, dict) else {}; old = dict(notes)
    held = lambda k, tags: bool({'lock_all', 'lock_metadata', 'lock_description'} & S.expand_locks({t.strip() for t in tags or [] if isinstance(t, str)}) or 'description' in (A.MANUAL_FIELDS.get(k) or {}))
    due = []
    for l_, it in pairs:
        k, m = f"{l_}_{it['id']}", (it.get('media') or {}).get('metadata') or {}; s = state.get(it['id']) or {}
        if only is not None and it['id'] not in only or not empty(m.get('description')) or not s.get('t') or s.get('mm') or k in faulty or held(k, (it.get('media') or {}).get('tags')): continue
        b = {'title': m.get('title') or '', 'sub': m.get('subtitle') or '', 'authors': E.author_list732(m.get('authorName')), 'series': E.eb_series849(m, l_), 'lang': E.lang_of(m.get('language'))}
        if not b['title'] or not b['authors'] or not b['lang']: continue
        q = '|'.join((b['title'], b['authors'][0], b['lang'])); n = notes.get(k) or {}; t = n.get('t') if isinstance(n.get('t'), (int, float)) else 0
        if n.get('q') == q and 0 <= now - t < WAIT_DAYS * 86400: continue  # a corrected title asks at once
        due.append((t if n.get('q') == q else 0, k, l_, it, b, q))
    live0, bad = E._APPLE750['live'], 0; room = lambda: E._APPLE750['live'] - live0 < PER_RUN
    for _, k, l_, it, b, q in sorted(due, key=lambda x: x[0]):
        if not room() or bad >= (3 if only is None else 1) or E._APPLE750['stopped']: break
        try:  # an import run gives up at the first time-out (40 s each), the full run asks again
            ok, t, why = find(E, b, room)
            if not ok: bad += 1; continue  # an outage, a limit (HTTP 403 / 429), the end of the budget: nothing is noted, asked again next run
            bad = 0
            if t and E.others792(E._EB_TEXT792.get((l_, E.text_key792(t)), set()), k, b['title']): t, why = '', 'the text of another volume here'
            if t:
                f_ = E.full(it['id']); em = f_['media']['metadata']  # the listing can be older than your last change
                if not empty(em.get('description')) or held(k, f_['media'].get('tags')) or em.get('title') != b['title']: continue
                d = A.build_description(t, {}, {s_: v for s_, v in A.parse_rating_block(em.get('description') or '').items() if s_ in ('Hardcover', 'Goodreads')})
                if A.undone_before(k, 'description', d): t, why = '', 'undone by you'
                elif dry and not A.DRY_RUN: pass
                elif not A.abs_update(it['id'], k, em.get('title'), {'description': d}, em, SRC, written=(w_ := {})):
                    if not w_.get('_undone'): continue  # ABS did not take it: again next run
                    t, why = '', 'undone by you'
                elif not A.DRY_RUN: it['media']['metadata']['description'] = d; E._EB_TEXT792.setdefault((l_, E.text_key792(t)), set()).add(k); E.review758(k, 'description', None)
            if t: st['apple1310'] = st.get('apple1310', 0) + 1; notes.pop(k, None); logging.info(f"   📕 '{b['title']}': description (empty) -> Apple Books: {A._plain_text(t)[:80]} ..."); continue
            notes[k] = {'q': q, 't': int(now), 'r': why}
            if why not in ('none', 'undone by you'): logging.info(f"   📕 '{b['title']}': Apple Books' text not taken ({why})")
        except Exception as e: logging.warning(f"   📕 '{b['title']}': Apple Books' answer not readable ({type(e).__name__}: {e})")  # one book never stops the others
    if not dry and not A.DRY_RUN:
        notes = {k: v for k, v in notes.items() if isinstance(v.get('t'), (int, float)) and now - v['t'] < 4 * WAIT_DAYS * 86400}  # books that are gone or have a text
        if notes != old: A.rw_json(path, notes)
