"""F729 e-book libraries (user 2026-12-20: 'genau so gute Metadaten, bereinigte Reihen, Autoren wie in der Audiobook-Library'; Manga
left out; ratings Hardcover + Goodreads only, never Audible; the year only when it is surely the first publication).

Per e-book (new, changed, or older than REFRESH_DAYS), after the normal run:
 1. TWIN TRANSFER: an e-book whose audiobook twin abs_ratings already processed takes the values that belong to the BOOK (title,
    subtitle, authors, series + number, description, genres, print ISBN, language, Hardcover / Goodreads rating lines) - never the
    RECORDING's (audio publisher, ASIN, narrators, Audible rating, square cover, chapters). The twin's year only when it is a verified
    first publication. Every pair passes the same-book check (title, author, language, series / volume numbers, title tail).
 2. HARDCOVER (sure match only): rating line (the Goodreads line stays), print ISBN, EMPTY description / genres / subtitle, and the
    tool's first-publication year step (F690: Wikidata / Hardcover + Open Library).
abs_ratings.py calls run_task(<its own module>, ...) - this module never imports abs_ratings itself (the running script is __main__).
CLI (in the container): python ebook_meta.py [--dry] [--limit N] [--all]"""
import os, re, json, sys, logging, argparse, unicodedata, difflib, time, contextlib, hashlib, zlib, functools, marshal
import cover_text as CT

import apple_text  # F1310
import main_fields as MF
import series_proofs as SP
import anthologies as AN  # F1351
import first_run as FR
import first_proofs as FP
import first_kinds as FK
import first_credits as FC  # F1640 - F1645
import kept_answers as KA  # F1660
import folder_covers  # F1741
import settle as RL
A = None  # the abs_ratings module (bound by run_task)


TWIN_SOURCE = 'ebook_twin725'
# review 2026-12-20 (Der Krieg der Zwerge: 'book_year' 2001 of 2026-11-15, the book is from 2004): Hardcover's plain year before the
# first-publication step (F690) is not sure enough - only Wikidata / Hardcover + Open Library / your own value, or a confirmation in the last log
YEAR_OK_SOURCES = ('year_origin851', 'year_imprint1107', 'year_wikidata', 'year_hc_ol', 'year_hc_ed840', 'year_ol697', 'manual', 'applied:', 'review')
PLAN_FILES = [p for p in os.getenv('EB_PLAN_FILES', '').split(',') if p]  # optional: a distribution plan {eb_target, ab_target} (e-book copied FOR that audiobook)
AUDIO_GENRES = {'audiobook', 'audiobooks', 'hörbuch', 'hörbücher', 'audio drama', 'hörspiel'}
RE_TAGLINE = re.compile(r'(?i)\b(novel|novella|litrpg|gamelit|adventure|fantasy|saga|book|volume|vol|series|epic|thriller|progression|memoir|'
                        r'chronicles?|trilogy|cultivation|isekai|dungeon|romance|mystery|stor(?:y|ies)|edition|tale|cozy|sci-fi|apocalypse|'
                        r'harem|wuxia|xianxia|roman|band|teil|reihe)\b')
# review 2026-12-20 (A Christmas Carol: 'A Signature Performance by Tim Curry'; The Thousand Orcs: 'Legend of Drizzt: Hunter's Blade
# Trilogy, Book 1'): a subtitle about the RECORDING or a series label is no subtitle of the e-book
RE_AUDIO_SUB = re.compile(r'(?i)\b(performance|performed|narrat\w*|read by|gelesen|dramati[sz]\w*|full[- ]cast|bbc|audible|radio|'
                          r'unabridged|abridged|hörspiel|lesung|audio)\b|\b(?:book|volume|vol\.?|band|teil|part|folge)\s*#?\d|#\d')
RE_AUDIO_TEXT = re.compile(r'(?i)\b(audiobook|audio book|hörbuch|narrated by|gelesen von|performed by|listen(ing)? (to|experience)|unabridged|ungekürzt)\b')


def text_cache950(f):
    """F950: a pure function of ONE text answers the same name, title or path from memory (a run asked fold() 3.8 million times for some 30,000 texts). Every
    falsy value counts as ''; long texts (descriptions) are not kept."""
    g = functools.lru_cache(maxsize=65536)(f)
    @functools.wraps(f)
    def h(s):
        s = str(s or '')
        return g(s) if len(s) < 400 else f(s)
    return h


@text_cache950
def fold(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\b(the|a|an|der|die|das)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


@text_cache950
def core_title(t):
    """Title without volume prefix / '(Volume 5)' / subtitle after ':' - for the same-book check only."""
    t = re.sub(r'^\s*\d+(\.\d+)?\s*-\s*', '', str(t or ''))
    t = re.split(r'\s*[:]\s*', t)[0]
    return fold(re.sub(r'\((?:vol(?:ume)?|book|band|teil)\.?\s*\d+[^)]*\)', ' ', t, flags=re.I))


@text_cache950
def surname(n):
    """Last name; 'Williams, Tad' (library-style e-book metadata) -> 'williams'."""
    n = str(n or '')
    if ',' in n and len(n.split(',')[0].split()) <= 2: return (fold(n.split(',')[0]).split() or [''])[-1]
    return (fold(n).split() or [''])[-1]


def lang_of(x):
    x = str(x or '').strip()
    if not x or x.lower() in ('und', 'unknown', 'mul', 'zxx'): return ''
    return str(A.map_language(x) or x).lower()


def num(x): return _num1044('' if x is None else str(x))


@functools.lru_cache(maxsize=65536)
def _num1044(t):
    t = t.strip()
    return str(float(t)).rstrip('0').rstrip('.') if re.fullmatch(r'\d+(?:\.\d+)?', t) else t


def same_book(eb, ab):
    """(ok, why). eb / ab: expanded ABS metadata. Title core equal or >= 0.9 similar, first author's surname shared, same language when
    both are set, series numbers equal when both carry the same series."""
    te, ta = core_title(eb.get('title')), core_title(ab.get('title'))
    if not te or not ta: return False, 'no title'
    sim = difflib.SequenceMatcher(None, te, ta).ratio()
    if te != ta and sim < 0.9 and not (len(te) > 6 and len(ta) > 6 and (te in ta or ta in te)): return False, f"titles differ ({sim:.2f})"
    ae = {surname(a.get('name')) for a in eb.get('authors') or []}; aa = {surname(a.get('name')) for a in ab.get('authors') or []}
    if ae and aa and not (ae & aa): return False, 'no shared author'
    le, la = lang_of(eb.get('language')), lang_of(ab.get('language'))
    if le and la and le != la: return False, f"language {le} vs {la}"
    se = {fold(s.get('name')): num(s.get('sequence')) for s in eb.get('series') or []}
    # F861: the web version is divided otherwise, its volume 5 is no audiobook of the book series - also when the title is only the series name
    web_ = [{(bool(RE_WEB861.search(str(s.get('name') or ''))), fold(RE_WEB861.sub('', str(s.get('name') or '')))) for s in m.get('series') or []} for m in (eb, ab)]
    if any((not w_, n_) in web_[1] and (w_, n_) not in web_[1] for w_, n_ in web_[0]): return False, 'web version and book series'
    for s in ab.get('series') or []:
        n_ = fold(s.get('name'))
        if n_ in se and se[n_] and num(s.get('sequence')) and se[n_] != num(s.get('sequence')):
            return False, f"series number {se[n_]} vs {num(s.get('sequence'))}"
    # review 2026-12-20 ('Melody of Mana 5' = audiobook 'Melody of Mana' #1): every volume number in the e-book's title is the twin's
    # (its title / subtitle numbers or series numbers), and the twin's title numbers are the e-book's
    def nums_(t):  # F1116: '7 1/2' = '7 ½' is one number, not the volumes 1 and 2
        t = str(t or ''); f = {f"{a} {b or {'½': '1/2', '⅓': '1/3', '⅔': '2/3', '¼': '1/4', '¾': '3/4'}[c]}" for a, b, c in RE_FRACTION1116.findall(t)}
        return f | {int(x) for x in re.findall(r'(?<![\d.])(\d{1,4})(?![\d.])', RE_FRACTION1116.sub(' ', t))}
    tw_ = nums_(ab.get('title')) | nums_(ab.get('subtitle')) | {int(float(num(s.get('sequence')))) for s in ab.get('series') or [] if re.fullmatch(r'\d+(?:\.\d+)?', num(s.get('sequence')))}
    eb_ = nums_(eb.get('title')) | {int(float(num(s.get('sequence')))) for s in eb.get('series') or [] if re.fullmatch(r'\d+(?:\.\d+)?', num(s.get('sequence')))}
    if nums_(eb.get('title')) - tw_: return False, f"volume number {sorted(nums_(eb.get('title')) - tw_, key=str)} not the twin's"
    if nums_(ab.get('title')) - eb_ - nums_(eb.get('subtitle')): return False, f"twin's volume number {sorted(nums_(ab.get('title')) - eb_, key=str)} not in the e-book"
    # review 2026-12-20 ('Space Team: The Search for Splurt' = audiobook 'Space Team' #1): a title tail after ':' that is no tagline must be
    # the twin's subtitle / title tail
    tail_ = str(eb.get('title') or '').split(':', 1)[1] if ':' in str(eb.get('title') or '') else ''
    if fold(tail_) and not RE_TAGLINE.search(tail_):
        full_ = fold(f"{ab.get('title') or ''} {ab.get('subtitle') or ''}")
        if fold(tail_) not in full_ and difflib.SequenceMatcher(None, fold(tail_), fold(ab.get('subtitle'))).ratio() < 0.8:
            return False, f"title tail '{tail_.strip()[:40]}' is not the twin's"
    return True, f"title {sim:.2f}, author ✓"


def year_verified(akey, year, journal):
    """True when the twin's current year is a verified first publication: the latest publishedYear journal entry that set this value came
    from a first-publication source (or you), or the last run's log confirmed it ('= the first publication')."""
    if not year: return False
    for e in reversed(journal.get(akey, [])):
        if str(e.get('new')) == str(year): return str(e.get('source') or '').startswith(YEAR_OK_SOURCES) and not A.imprint_open1230(akey, year)
        break  # a later value replaced it
    log = (A.RESULTS.get(akey) or {}).get('log') or []
    return any(re.search(rf"(?:✓ Year {re.escape(str(year))} = the first publication|-> '{re.escape(str(year))}' \(first publication)", l_) for l_ in log)


def load_year_journal():
    out = {}
    for line in A.journal_lines(A.CHANGES_FILE, '"publishedYear"'):
        try: e = json.loads(line)
        except ValueError: continue
        if e.get('field') == 'publishedYear' and not e.get('dry_run'): out.setdefault(e.get('key'), []).append(e)
    return out


_ITEMS1043 = {}  # library -> (the answer's bytes, its books in Python's own form)


def items(lib_id):
    r = A.abs_session.get(f"{A.ABS_URL}/api/libraries/{lib_id}/items", params={'limit': 0}, timeout=600)
    # F1043: the kept answer of F951 is parsed once; every caller still gets its own copy, made 3 times faster than from the text (100 times a run)
    raw, old = getattr(r, 'content', None), _ITEMS1043.get(lib_id)
    if type(raw) is bytes and old and old[0] is raw: its = marshal.loads(old[1])
    else:
        its = r.json()['results']; _ITEMS1043.pop(lib_id, None)
        if type(raw) is bytes and raw: _ITEMS1043[lib_id] = (raw, marshal.dumps(its))
    __import__('new_books').note(lib_id, its); __import__('brake').note(lib_id, its)  # F900 / F922
    return its


def full(iid): return A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}", params={'expanded': 1}, timeout=60).json()


def plan_links():
    """{e-book item folder: audiobook item folder} from the chain's distribution plans (container paths /data/media/books/...)."""
    out = {}
    for p in PLAN_FILES:
        try: rows = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError): continue
        for r in rows:
            ab = os.path.dirname(r.get('ab_target') or '')
            eb = r.get('eb_target') or (r.get('src') if '/media/books/ebooks/' in str(r.get('src') or '') or '/media/books/non_fiction_books/' in str(r.get('src') or '') else None)
            if ab and eb: out[os.path.dirname(eb)] = ab
    return out


def own_names869(lid, series):
    """F869: series [(name, number)] of an audiobook under the names the e-book library lid gave them (series_aliases.json) - only when it holds the target and
    not the audiobook's name: an old alias 'The Bound and the Broken' -> 'The Bound and The Broken' (capitals only) and series_step732 wrote 7 e-books to and fro.
    Two names that become one stand once, with the number."""
    held, out = lib_series_names732(lid) or (), {}
    for n, q in series:
        t = A.USER_ALIAS870.get(A.alias_key870(n)) or A.alias862(lid, n)
        if t and A.alias_key870(n) not in A.USER_ALIAS870 and (t.strip().lower() not in held or str(n).strip().lower() in held): t = None
        t = t or n
        if not out.get(t): out[t] = q
    return list(out.items())


def kept_numbers914(se, eb_series, item):
    """F914 ('Starfighters of Adumar' X-Wing #9, 'The Future of Geography' Politics of Place #5, 2026-12-23): an audiobook that has just arrived often has its series
    without the number, which the library step adds a run later - the e-book's right number was thrown away meanwhile. For two days after the import the e-book keeps
    its number in the same series; an umbrella series stays without one, and an older audiobook without a number decides as before.
    The same name, or same_series859 when only one series on each side can be meant: 'Riyria Universe' never gets the number of 'The Riyria Chronicles'."""
    if time.time() - float((item or {}).get('addedAt') or 0) / 1000 > 2 * 86400: return se
    Q = __import__('abs_series'); have = {fold(s['name']): s for s in eb_series or [] if s.get('name') and s.get('sequence')}; taken = {fold(s['name']) for s in se}
    def number(n):
        if fold(n) in have: return have[fold(n)]['sequence']
        c_ = [x for k_, x in have.items() if k_ not in taken and same_series859(x['name'], n)]
        return c_[0]['sequence'] if len(c_) == 1 and sum(same_series859(c_[0]['name'], s['name']) for s in se) == 1 else None
    return [dict(s, sequence=number(s['name'])) if not s.get('sequence') and not Q.umbrella_series692(s['name']) else s for s in se]


def ebook_updates(eb, ab, akey, journal, lid=None, item=None):
    """The fields the e-book takes from its twin (only real changes). -> (updates, notes). lid: the e-book's library (F869)."""
    up, notes = {}, []
    if ab.get('title') and ab['title'] != eb.get('title'): up['title'] = ab['title']
    if ab.get('subtitle') and ab.get('subtitle') != eb.get('subtitle'):
        if RE_AUDIO_SUB.search(ab['subtitle']) or any(fold(s.get('name')) and fold(s.get('name')) in fold(ab['subtitle']) for s in ab.get('series') or []):
            notes.append(f"subtitle '{ab['subtitle']}' not taken (recording / series label)")
        elif not MF.clean_subtitle(ab['subtitle'], '', []): notes.append(f"subtitle '{ab['subtitle']}' not taken (an edition note)")  # F973
        else: up['subtitle'] = ab['subtitle']
    au = [{'name': a['name']} for a in ab.get('authors') or [] if a.get('name')]
    if au and [a['name'] for a in au] != [a.get('name') for a in eb.get('authors') or []]: up['authors'] = au
    se = [{'name': ebook_series_name748(s['name']), 'sequence': s.get('sequence')} for s in ab.get('series') or [] if s.get('name')]
    # F869 ('Dark Imperium - Warhammer 40,000' / 'Dark Imperium: Warhammer 40,000', written to and fro in every run): the merge's own name for it stays
    if lid: se = [{'name': n, 'sequence': q} for n, q in own_names869(lid, [(s['name'], s.get('sequence')) for s in se])]
    se = kept_numbers914(se, eb.get('series'), item)
    if se and [(s['name'], str(s['sequence'] or '')) for s in se] != [(s.get('name'), str(s.get('sequence') or '')) for s in eb.get('series') or []] \
            and (s842_ := __import__('abs_series').series_order842(se, eb.get('series') or [])) is not None:  # F842: another order alone is no change
        up['series'] = s842_
    g = ebook_genres752(ab.get('genres'))  # F752: the audiobook vocabulary, no audio genre
    if g and g != list(eb.get('genres') or []): up['genres'] = g
    # F755: the e-book's own title rules on the twin's title / subtitle too (same result as fields_step733: no ping-pong)
    sub_set_ = 'subtitle' in up
    ct_, cs_ = (ab.get('title') or eb.get('title') or ''), (up.get('subtitle', eb.get('subtitle')) or '')
    tr_, _ = title_rules755(ct_, [(s['name'], s.get('sequence')) for s in (se or eb.get('series') or []) if s.get('name')],
                            [a['name'] for a in au] or [a.get('name') for a in eb.get('authors') or []], eb.get('language') or ab.get('language'), cs_)
    ct_, cs_ = tr_.get('title', ct_), tr_.get('subtitle', cs_)
    up.pop('title', None); up.pop('subtitle', None)
    if ct_ and ct_ != eb.get('title'): up['title'] = ct_
    if (sub_set_ or 'subtitle' in tr_) and cs_ != (eb.get('subtitle') or ''): up['subtitle'] = cs_
    # F867: the audiobook's new title 'Genghis: Birth of an Empire' holds the e-book's old subtitle
    elif 'title' in up and cs_ and not str(ab.get('subtitle') or '').strip() and A.sub_repeats667(cs_, ct_): up['subtitle'] = ''
    # F755: ISBN and description are decided by isbn_pub_step755 (verified editions; whole clean texts only)
    if ab.get('language') and not lang_of(eb.get('language')) and str(ab['language']).strip().lower() not in ('und', 'unknown'): up['language'] = ab['language']  # review 5: 'und' = empty
    y = ab.get('publishedYear')
    if y and str(y) != str(eb.get('publishedYear') or ''):
        if year_verified(akey, y, journal): up['publishedYear'] = str(y)
        else: notes.append(f"year {y} not taken (not a verified first publication)")
    return up, notes


HC_SOURCE2 = 'ebook_hc725'
HC_VERSION740 = 762  # state 'hv': the Hardcover step ran with these match rules (F740; F759 / F762: every book without a match once more)
RE_JUNK_GENRE = re.compile(r'(?i)^(kindle|unread|to-read|ebook|e-book|general|fiction|nonfiction|non-fiction|adult|audiobooks?|\w+_\w+.*|.*;.*)$')


def hc_genres(votes):
    """Hardcover's confirmed genre votes (the tool's F666b thresholds) as library genres (genre rules + canonical names)."""
    from abs_series import canonical_genre as cg
    vs = []
    for v in votes or []:
        try: vs.append((str(v[0] or '').strip(), int(v[1] or 0)))
        except (TypeError, ValueError, IndexError): continue
    if not vs or sum(c for _, c in vs) < A.HC_CONFIRM666B_TOTAL: return []
    top, out = max(c for _, c in vs), []
    for t, c in vs:
        if not t or c < A.HC_CONFIRM666B_MIN or c < A.HC_CONFIRM666B_SHARE * top: continue
        g = cg(A.apply_genre_rules(A.de_genre_en(t)) or t)
        if g and g not in out and 'audiobook' not in g.lower() and 'hörbuch' not in g.lower(): out.append(g)
    return out


RE_PROMO_SUB = re.compile(r'(?i)\s*[:(\[]\s*(?:an?\s+)?(?:[\w\' -]{0,40}\s)?(?:litrpg|gamelit|isekai|progression fantasy|cultivation|harem|system apocalypse)[^:)\]]*[)\]]?\s*$')


def clean_search_title(t):
    """Search title without shop taglines (': A LitRPG Adventure', '(An Isekai LitRPG)'), '(Songs of Chaos Book 4)' series brackets,
    file-name junk ('(elib.cc)', ' kd-5', 'Series [02] - ', 'Series 01: ')."""
    t = str(t or '')
    t = re.sub(r'\((?:[a-z0-9-]+\.)+(?:cc|com|org|net|ru)\)', '', t, flags=re.I)
    t = re.sub(r'\s+[a-z]{2,4}-\d{1,3}$', '', t)
    for _ in range(2): t = RE_PROMO_SUB.sub('', t).strip()
    t = re.sub(r'\s*\([^()]*\b(?:book|vol(?:ume)?|band)\s*\d+[^()]*\)\s*$', '', t, flags=re.I)
    t = re.sub(r'^[^:\[]{2,40}?\s*(?:\[\d{1,3}\]|#?\d{1,3})\s*[-:]\s+', '', t)
    return t.strip(' -:')


def hc_same_book(eb, hc):
    """The Hardcover book is this e-book: the tool's sure match (ISBN / close title + author), the volume numbers of the title agree with
    Hardcover's title / series position, no other series number."""
    title, authors = eb.get('title') or '', [x.get('name') for x in eb.get('authors') or [] if x.get('name')]
    if not A.hc_sure_match(hc, title, authors) and not A.hc_sure_match(hc, core_title(title), authors) and not A.hc_sure_match(hc, clean_search_title(title), authors) \
       and not _hc_sub_match740(eb, hc, title, authors): return False, 'no sure match'
    return _hc_checks759(eb, hc)


# F764: an ordinal in Hardcover's title that the e-book's lacks is another book ('Mountain Man Prequel' / 'Mountain Man: 2nd Prequel',
# 'Foundation' / 'Second Foundation'); not 'The First Book of a Pitiless Rain' (a subtitle's own count), 'Second Edition'
RE_ORDINAL764 = re.compile(r'(?i)\b(\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|zweite[rsn]?|dritte[rsn]?|vierte[rsn]?)\b(?!\s+(?:book|novel|volume|edition|part|in\b|installment|buch|band|teil))')


def ordinal_differs764(eb, hc):
    o_ = lambda t: {fold(x) for x in RE_ORDINAL764.findall(str(t or ''))}
    own = o_(eb.get('title')) | o_(eb.get('subtitle')) | {w for s_ in eb.get('series') or [] for w in o_(s_.get('name'))}
    ht_ = str(hc.get('title') or '')
    # F762 (all 4,454 matched e-books checked): under exactly our title the ordinal of Hardcover's SUBTITLE counts nothing ('Extraterrestrial:
    # The First Sign of Intelligent Life', 'A Distant Mirror: The Calamitous 14th Century') - unless the title is only the series name
    if fold(ht_.split(':')[0]) == fold(eb.get('title')) and not any(fold(s_.get('name')) == fold(eb.get('title')) for s_ in eb.get('series') or []): ht_ = ht_.split(':')[0]
    return lang_of(eb.get('language')) != 'german' and bool(o_(ht_) - own)


def _hc_checks759(eb, hc, series_ok=False):
    """hc_same_book after its title gate: author, web serial, volume / series numbers, foreign-language entry. series_ok=True (F759): the
    series NUMBER differs only in the numbering scheme (proved by the caller) - every other check stays."""
    title, authors = eb.get('title') or '', [x.get('name') for x in eb.get('authors') or [] if x.get('name')]
    if authors and hc.get('authors') and not A.match_author(authors, ', '.join(hc.get('authors') or [])): return False, 'author differs'
    if ordinal_differs764(eb, hc): return False, "Hardcover's title counts another book (2nd / second ...)"
    if re.search(r'(?i)\bweb\s*serial\b', str(hc.get('title') or '')) and not re.search(r'(?i)\bweb\s*serial\b', title): return False, 'Hardcover entry is the web serial'
    ROM_ = {'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6, 'vii': 7, 'viii': 8, 'ix': 9, 'x': 10, 'xi': 11, 'xii': 12, 'xiii': 13, 'xiv': 14, 'xv': 15}
    nums_ = lambda t: {int(x) for x in re.findall(r'(?<![\d.])(\d{1,4})(?![\d.])', str(t or ''))} | {ROM_[x.lower()] for x in re.findall(r'(?<![\w\'])([IVX]{2,4}|V|X)(?=\s*(?::|$|\(|-))', str(t or '')) if x.lower() in ROM_}
    hpos = {int(float(p)) for _, p in hc.get('series') or [] if p is not None and re.fullmatch(r'\d+(?:\.\d+)?', str(p))}
    snum_ = set().union(*[nums_(x.get('name')) for x in eb.get('series') or []], *[nums_(hn) for hn, _ in hc.get('series') or []], nums_(re.sub(r'[:(].*', '', str(hc.get('title') or ''))) if re.match(r'^\d', str(hc.get('title') or '')) else set())
    if nums_(title) - nums_(hc.get('title')) - hpos - snum_: return False, f"volume number {sorted(nums_(title) - nums_(hc.get('title')) - hpos)} not Hardcover's"
    for s in eb.get('series') or []:
        for hn, hp in hc.get('series') or []:
            if hn and hp is not None and s.get('sequence') and difflib.SequenceMatcher(None, fold(hn), fold(s.get('name'))).ratio() >= 0.85 and num(hp) != num(s.get('sequence')) and not series_ok:
                return False, f"series number {s.get('sequence')} vs Hardcover {hp}"
    le, hl = lang_of(eb.get('language')), ''
    if le and A.hc_foreign697(hc.get('title'), eb.get('language')): return False, 'Hardcover entry is a foreign-language edition'
    return True, 'sure match'




# F760 (2026-12-21: one HTTP 429 - two processes on one token - switched Hardcover off for the rest of the sweep, silently: 826 of 900
# books without the ISBN step): the per-minute limit is waited out (60 s, up to 8 times per run in a row), every giving-up is logged, and a
# book whose Hardcover questions stayed unanswered is NOT marked done ('hv' / 'iv' stay open: asked again next run).
_HCF760 = {'failed': False, 'row': 0}
_HC_POP760 = set()  # cache keys whose Hardcover book was rejected in this run (not taken back from the file when saving)


# F855 (user 2026-12-22 'only 10k of 50k Hardcover requests left, please be more economical'; later 5,000 a day must do): Hardcover's edition
# lists, series and author shelves hardly change, but after every new rule the same questions were asked again for the same books. The answers are
# kept on disk (hardcover_answers.sqlite) 20-34 days (spread, not all due on one day), an empty answer 2 days. Never kept: book data with the
# ratings (HC_BOOK_FIELDS), author data, failed requests. HC_ANSWERS=false switches it off; off in record / replay runs.
_KEEP855 = {'path': None, 'hits': 0}


def eds_key855(hid): return 'eds:' + hashlib.sha1((HC_EDITIONS766 + HC_EDITIONS819).encode()).hexdigest()[:8] + f':{int(hid)}'  # with the query text: a new field is asked for


def open_answers855():
    _KEEP855.update(path=None, hits=0, all=None)
    if os.getenv('HC_ANSWERS', 'true').lower() != 'true' or not os.getenv('DATA_DIR') or A.recorder.REPLAY_DIR or A.recorder.RECORD_DIR: return
    try:
        import sqlite3
        p_ = os.path.join(A.SCRIPT_DIR, 'hardcover_answers.sqlite')
        for again_ in (False, True):
            try:
                with contextlib.closing(sqlite3.connect(p_, timeout=10)) as c, c:
                    c.execute('CREATE TABLE IF NOT EXISTS a (k TEXT PRIMARY KEY, until REAL, v BLOB)'); c.execute('DELETE FROM a WHERE until < ?', (time.time(),))
                break
            except sqlite3.DatabaseError as e:  # a damaged file would switch the store off for good: it only holds copies - start anew (never for 'locked' / 'readonly')
                if again_ or not re.search(r'not a database|malformed', str(e)): raise
                logging.info(f"   📕 Kept Hardcover answers damaged ({e}) - started anew"); os.remove(p_)
        _KEEP855['path'] = p_
    except Exception as e: logging.info(f"   📕 Kept Hardcover answers not usable ({type(e).__name__}: {e}) - asked live")


def answers1044():
    """F1044: {key: (valid until, packed answer)} of the whole file (4 MB), read once per run - it was opened 20,000 times. {} when it cannot be read: asked one by one."""
    if (d_ := _KEEP855.get('all')) is None or d_[0] != _KEEP855['path']:
        try:
            import sqlite3
            with contextlib.closing(sqlite3.connect(_KEEP855['path'], timeout=10)) as c: d_ = (_KEEP855['path'], {k: (u, v) for k, u, v in c.execute('SELECT k, until, v FROM a')})
        except Exception: d_ = (_KEEP855['path'], {})
        _KEEP855['all'] = d_
    return d_[1]


def answer_get855(key):
    if not _KEEP855['path']: return None
    try:
        import sqlite3
        r = answers1044().get(key)
        if r and r[0] > time.time(): r = (r[1],)
        else:  # not there when the run began (or written since, also by another process)
            with contextlib.closing(sqlite3.connect(_KEEP855['path'], timeout=10)) as c: r = c.execute('SELECT v FROM a WHERE k=? AND until>?', (key, time.time())).fetchone()
        d_ = json.loads(zlib.decompress(r[0])) if r else None
    except Exception: return None
    if isinstance(d_, dict): _KEEP855['hits'] += 1; return d_
    return None


def answer_put855(key, data, spread=None):
    if not _KEEP855['path'] or not isinstance(data, dict): return
    full_ = bool(data['editions']) if 'editions' in data else any(data.values())  # a book without editions yet: its description alone is no full answer
    days = 20 + int(hashlib.sha1((spread or key).encode()).hexdigest(), 16) % 15 if full_ else 2  # spread: answers asked together expire together
    try:
        import sqlite3
        answers1044().pop(key, None)
        with contextlib.closing(sqlite3.connect(_KEEP855['path'], timeout=10)) as c, c: c.execute('REPLACE INTO a VALUES (?,?,?)', (key, time.time() + days * 86400, zlib.compress(json.dumps(data, ensure_ascii=False).encode())))  # (an author shelf has 100+ kB)
    except Exception as e: logging.debug(f"Hardcover answer not kept: {e}")


def kept_editions1011():
    """F1011: every edition of the kept edition lists -> [(Hardcover book, edition)]; no request, [] without the store."""
    out = []
    if not _KEEP855['path']: return out
    try:
        import sqlite3
        with contextlib.closing(sqlite3.connect(_KEEP855['path'], timeout=10)) as c:
            for k, v in c.execute('SELECT k, v FROM a WHERE k LIKE ? AND until > ?', (eds_key855(0).rsplit(':', 1)[0] + ':%', time.time())):
                try: out += [(int(k.rsplit(':', 1)[1]), e) for e in (json.loads(zlib.decompress(v)).get('editions') or []) if isinstance(e, dict)]
                except Exception: continue
    except Exception as e: logging.debug(f"Kept edition lists not read: {e}")
    return out


def hc_ask760(query, variables=None, wait=60):
    """The kept answer (F855) or A.hc_query that waits for the per-minute limit. -> data dict or None (then _HCF760['failed'] is set)."""
    key_ = None if A.HC_BOOK_FIELDS in query or 'authors(' in query or query in (HC_EDITIONS766, HC_EDITIONS819) else \
        hashlib.sha1(json.dumps([query, variables or {}], sort_keys=True, ensure_ascii=False).encode()).hexdigest()  # edition lists: kept per book
    if key_ and (d_ := answer_get855(key_)) is not None: return d_
    d_ = _hc_live855(query, variables, wait)
    if key_ and d_ is not None: answer_put855(key_, d_)
    return d_


def _hc_live855(query, variables=None, wait=60):
    while True:
        if A.HC_STATE.get('disabled'): _HCF760['failed'] = True; return None
        try:
            d_ = A.hc_query(query, variables)
            if d_ is None: _HCF760['failed'] = True
            else: _HCF760['row'] = 0
            return d_
        except A.SourceBlockedException as e:
            if time.time() - _HCF760.get('last', 0) > 45: _HCF760['row'] += 1; _HCF760['last'] = time.time()  # several workers seeing the same block count once
            if _HCF760['row'] > 8:
                A.HC_STATE['disabled'] = f"per-minute limit ({e}), 8 waits in a row"; _HCF760['failed'] = True
                logging.warning(f"   📕 Hardcover {A.HC_STATE['disabled']} - off for the rest of this run, the open books follow next run"); return None
            logging.info(f"   ⏸️ Hardcover per-minute limit ({e}): waiting {wait} s ({_HCF760['row']}/8)"); time.sleep(wait)


_YIELD799 = {'t': 0.0, 'hit': False}


PASSES1291, _PROGRAM1291 = 'ebook_passes1291.json', {}


def program1291():
    """F1291: a fingerprint of the program (its *.py and the shipped rule list): new rules since the last time? '' = not readable, counts as unchanged. Once per process."""
    if 'fp' not in _PROGRAM1291:
        try:
            d = os.path.dirname(os.path.abspath(__file__)); h = hashlib.md5(); names = sorted(n for n in os.listdir(d) if n.endswith('.py') or n == 'cover_refused.json')
            for n in names:
                with open(os.path.join(d, n), 'rb') as f_: h.update(n.encode() + b'\0' + hashlib.md5(f_.read()).digest())
            _PROGRAM1291['fp'] = h.hexdigest()[:16]
        except OSError as e: _PROGRAM1291['fp'] = ''; logging.warning(f"   📕 Program files not readable ({e}) - taken for unchanged")
    return _PROGRAM1291['fp']


def passes_due1291():
    """F1291 (2026-12-24, 'Camelot' kept its advertising subtitle after the deploy: no e-book was due, so none of the passes over the whole library ran): why a run over the library makes them although no e-book
    is due: the program has changed since they last ran to their end, or that was too long ago (once every night; by day after 24 h: the stored answers of the audiobooks change, too). '' = not now."""
    if getattr(A, 'ONLY_ITEMS', None): return ''
    d = A.rw_json(os.path.join(A.SCRIPT_DIR, PASSES1291), track=False); d = d if isinstance(d, dict) else {}; fp = program1291()
    try: age = time.time() - float(d.get('t') or 0)
    except (TypeError, ValueError): age = 1e9
    if fp and d.get('fp') != fp: return 'the program has changed'
    return 'the last time was a day ago' if age > 86400 or age < -3600 or age > 4 * 3600 and night1190() else ''


def passes_done1291(failed):
    """Noted only when they ran to their end, none of them failed."""
    if failed: logging.info(f"   📕 {failed} of the passes over all books failed: all of them once more in the next run over the library"); return
    A.rw_json(os.path.join(A.SCRIPT_DIR, PASSES1291), {'fp': program1291(), 't': int(time.time())})


def text_task(mod, lib_ids, dry=False):
    """F1290: the night job of the web UI (EBOOK_TEXT_ONLY): nothing but the pass over the files of the old books (ebook_content.stock), with the same listings as the e-book task. Only from complete ones."""
    global A
    A = mod; import ebook_content
    audio = {it['path']: (l_, it) for l_ in A.LIBRARY_IDS for it in items(l_)}; _AUDIO_BY750.clear(); _AUDIO_BY750.update(audio_index1092(audio))
    try: folder_covers.night(A, sys.modules[__name__], [(l_, it) for l_ in lib_ids for it in items(l_)], dry)  # F1741: first, it takes a minute or two
    except Exception as e: logging.warning(f"   🖼️ Covers in the book folders: failed ({type(e).__name__}: {e})")
    c = ebook_content.Check(A, sys.modules[__name__], [(l_, it) for l_ in lib_ids for it in items(l_)], list(audio.values()), dry); c.stock(); A.BR.finish(A); return c


def audio_waiting799():
    """F799 (2026-12-22: 47 new audiobooks waited up to 3 h without cover / text / rating behind 300 e-books): an audiobook that came after
    this process started is waiting for the next run. Asked at most once a minute (the 3 newest items per library)."""
    if _YIELD799['hit'] or time.time() - _YIELD799['t'] < 60: return _YIELD799['hit']
    _YIELD799['t'] = time.time()
    for l_ in A.LIBRARY_IDS:
        try: new_ = (A.abs_session.get(f"{A.ABS_URL}/api/libraries/{l_}/items", params={'sort': 'addedAt', 'desc': 1, 'limit': 3, 'minified': 1}, timeout=20).json() or {}).get('results') or []
        except Exception: continue
        if any(float(i_.get('addedAt') or 0) / 1000 > A.PROC_START for i_ in new_ if isinstance(i_, dict)): _YIELD799['hit'] = True
    return _YIELD799['hit']


def save_hc760():
    """The Hardcover cache with this run's entries (merged into the file: other processes may have added theirs)."""
    m_ = {**(A.rw_json(A.HC_CACHE_FILE) or {}), **A.HC_CACHE}
    for k_ in _HC_POP760:
        if k_ not in A.HC_CACHE: m_.pop(k_, None)
    A.rw_json(A.HC_CACHE_FILE, m_)


# F759 (e-book match push 2026-12-21: 596 of 4,870 e-books without a sure Hardcover match): more sure matches, never a doubtful one.
#  a) the audiobook TWIN's Hardcover book (same folder + same_book, the audiobook 'ok'): checked like a search hit (hc_same_book) - for a
#     book without a cache entry it is asked FIRST (one request instead of three searches; the 'Mark of the Fool 5' / 'Sword Art Online'
#     volumes the search never accepted);
#  b) a title the plain check cannot see: Hardcover's light-novel form ('Overlord (Light Novel), Vol. 1: The Undead King' for 'Overlord,
#     Vol. 1'), the ', or' alternative title ('The Hobbit, or There and Back Again');
#  c) a translation / other title ('Die Zwerge' = 'The Dwarves', 'The Professor and the Madman' = 'The Surgeon of Crowthorne'): Hardcover
#     lists an EDITION of that book with the e-book's title (one request, the edition's language must not contradict);
#  d) the series number in another scheme ('The Last Wish' #0.1 vs Hardcover #1): only for the twin's own book with the same title and
#     the twin carrying the e-book's number;
#  never: another author, an omnibus on one side only, a split edition (two e-books of one language and different titles on one book).
RE_LN759 = re.compile(r'(?i)\s*\(light novel\)|,?\s+light novel\b')
RE_OMNI759 = re.compile(r'(?i)\b(?:complete|collection|collected|omnibus|box(?:ed)?\s*set|trilogy|quartet|anthology|sammelband|gesamtausgabe|'
                        r'sammlung|(?:books?|volumes?|vols?\.?|parts?|bände|bücher|teile)\s*\d+\s*(?:[-–&]|to|bis)\s*\d+)|#\d+\s*[-–]\s*\d+\b')  # not 'Chapters 190-266'


def _n759(x):
    """fold() with leading zeros off numbers ('Vol. 02' = 'Vol. 2') and 'vol.' = 'volume'."""
    x = re.sub(r'(?i)\bvol(?:ume)?\b\.?', ' volume ', str(x or '').replace('&', ' and ').replace('’', "'"))
    return re.sub(r'\b0+(?=\d)', '', fold(x))


def _hc_forms759(t):
    """Hardcover title forms: the whole title, without the light-novel label, its part before ':' / ', or '."""
    import html as _h
    t = RE_LN759.sub('', _h.unescape(str(t or '')))
    out = {t}
    for sep in (r'\s*:\s*', r',\s+or\s+'):
        p_ = re.split(sep, t, maxsplit=1)
        if len(p_) == 2 and p_[0].strip(): out.add(p_[0])
    return {_n759(x) for x in out} - {''}


def _eb_forms759(eb):
    t = eb.get('title') or ''
    return {_n759(x) for x in (t, clean_search_title(t), RE_LN759.sub('', t)) if x} - {''}


def series_head771(eb, hc):
    """Hardcover's title is the e-book's own series (with or without a number) in front of the e-book's title: 'Guild Mage: Journeyman',
    'Darkblade Savior', 'The Beginning After The End (Book 11): Providence', "A Soldier's Life: Book 4: The Hounds" -> True. The number in
    that head, and Hardcover's series position, must be the e-book's."""
    import html as _h
    h_, t_ = _h.unescape(str(hc.get('title') or '')), fold(eb.get('title'))
    if len(t_) < 3: return False
    names = {fold(s.get('name')) for s in eb.get('series') or [] if s.get('name')} | {fold(n) for n, _ in hc.get('series') or [] if n}
    names |= {re.sub(r'^(?:the|a|an) ', '', n) for n in names} | {re.sub(r' (?:series|saga|chronicles|trilogy)$', '', n) for n in names}
    es_ = {num(s.get('sequence')) for s in eb.get('series') or [] if s.get('sequence')}; hp_ = {num(p_) for _, p_ in hc.get('series') or [] if p_ is not None}
    if es_ and hp_ and not es_ & hp_: return False
    f_ = fold(h_)
    m_ = re.match(r'^(.*?)\b' + re.escape(t_) + r'(?: (.*))?$', f_)
    if not m_ or not m_.group(1).strip(): return False
    head, tail = m_.group(1).strip(), (m_.group(2) or '').strip()
    n_ = re.findall(r'\d+(?:\.\d+)?', head); head = re.sub(r'\b(?:book|volume|vol|part|star wars|legends)\b|\d+(?:\.\d+)?', ' ', head); head = re.sub(r'\s+', ' ', re.sub(r'^(?:the|a|an) ', '', head.strip())).strip()
    if n_ and es_ and not {num(x) for x in n_} & es_: return False
    if head and head not in names and not any(head == re.sub(r'\b(?:star wars|legends)\b', ' ', n).strip() for n in names): return False
    return not tail or bool(RE_TAGLINE.search(tail)) or all(w in ' '.join(names) or w.isdigit() or w in ('a', 'the', 'book', 'novel', 'litrpg', 'adventure', 'fantasy', 'progression') for w in tail.split())


def title_form759(eb, hc):
    """b) the e-book's title is one of Hardcover's title forms (whole, light-novel label off, part before ':' / ', or')."""
    if series_head771(eb, hc): return True
    hit = {x for x in _eb_forms759(eb) & _hc_forms759(hc.get('title')) if len(x) >= 4}
    # F762: the bare series name in front of ':' is no title ('Space Team' / 'Space Team: The Search for Splurt') unless the number agrees
    if hit and _n759(hc.get('title')) not in hit and ':' in str(hc.get('title') or ''):
        keys = _keys762(series_names762(eb, hc)); es_ = {num(s.get('sequence')) for s in eb.get('series') or [] if s.get('sequence')}
        if not es_ & _positions762(hc) and not tagline762(str(hc['title']).split(':', 1)[1], keys): hit = {x for x in hit if re.search(r'\d', x) or not _series_word762(x, keys)}
    return bool(hit)


def edition_fits759(ed_title, eb):
    """c) an edition title of the Hardcover book is the e-book's title: the same words (articles / punctuation / leading zeros aside), or
    the same title core and the same numbers."""
    import html as _h
    e_, t_ = _h.unescape(str(ed_title or '')), str(eb.get('title') or '')
    if not e_ or not t_: return False
    if _n759(e_) == _n759(t_) and len(_n759(t_)) >= 3: return True
    nums_ = lambda x: {int(n) for n in re.findall(r'\d+', str(x))}
    ct_ = core_title(t_)
    # F762: '... : Der dreizehnte Paladin 9' - the e-book's own series number in the edition's tail is no other volume
    own_ = {int(float(s_['sequence'])) for s_ in eb.get('series') or [] if re.fullmatch(r'\d+(?:\.0)?', str(s_.get('sequence') or ''))}
    return len(ct_) >= 4 and core_title(e_) == ct_ and (nums_(e_) == nums_(t_) or nums_(e_) - nums_(t_) <= own_ and nums_(t_) <= nums_(e_)) and ':' not in t_


def omnibus759(eb, hc):
    """An omnibus / collection / book range on one side only ('Galaxy Outlaws: The Complete Black Ocean Mobius Missions 1-16' for
    'Galaxy Outlaws', 'Blackwater: The Complete Saga')."""
    names = series_names762(eb, hc)
    # F762: the e-book itself is '#1-16.5'; Hardcover's series place '1-6' - both ranges must be the same one
    ra_ = next((r for s in eb.get('series') or [] if (r := _range762(s.get('sequence')))), ''); rb_ = _range762(hc.get('range'))
    if ra_ and rb_ and ra_ != rb_: return True
    a_ = _omni762(eb.get('title'), eb.get('subtitle'), names, bool(ra_)) or _omni762(eb.get('folder_title'), '', names) \
        or ('range' if len([x for x in re.split(r'\s+/\s+', str(eb.get('title') or '')) if len(fold(x)) >= 4]) >= 3 else '')  # 'Dämonenblut / Nachtfeuer / Perlmond'
    b_ = _omni762(hc.get('title'), hc.get('subtitle'), names, bool(rb_))
    # Hardcover's subtitle is any edition's ('Dissolution' / 'The War of the Spider-Queen Omnibus', 'The Adventures of Tom Sawyer' / 'Collection
    # of the 2 Novels'): alone it makes no omnibus of a book with ONE place in its series
    if b_ and not rb_ and not a_ and re.fullmatch(r'\s*\d+(?:\.\d+)?\s*', str(hc.get('range') or '')) and not _omni762(hc.get('title'), '', names): b_ = ''
    if b_ == 'range' and not a_:  # 'The Many Lives of Stephen Leeds' (#4 in the library) = 'Legion: The Many Lives of Stephen Leeds' (#1-3): the collection's own title, our number is none of its volumes
        q_ = [float(num(s.get('sequence'))) for s in eb.get('series') or [] if re.fullmatch(r'\d+(?:\.\d+)?', num(s.get('sequence')))]; lo_, hi_ = map(float, rb_.split('-'))
        if q_ and all(not lo_ <= x <= hi_ for x in q_) and len(_words(eb.get('title'))) >= 3 and _n759(eb.get('title')) in {_n759(x) for x in (hc.get('title'), *re.split(r'\s*:\s*', str(hc.get('title') or '')))}: b_ = ''
    if bool(a_) == bool(b_): return False
    # F762 ('Memory's Legion: The Complete Expanse Story Collection'): a story collection under the same main title is the same book
    m_ = lambda x: fold(str(x.get('title') or '').split(':')[0])
    # ('Arcanum Unbounded: The Cosmere Collection': a collection named after a wider world; the main title is no series name)
    own_ = m_(eb) and len(m_(eb).split()) >= 2 and m_(eb) not in {fold(n) for n in series_names762(eb)} and re.search(r'(?i)\bcollection\b', a_ or b_)
    return not (m_(eb) and m_(eb) == m_(hc) and (RE_STORIES762.search(a_ or b_) or own_) and not RE_SET762.search(a_ or b_))


def _hc_editions759(hc_id, title, lang=''):
    """Hardcover editions of the book with the e-book's title (a few spellings) or in the e-book's language (one request; Hardcover
    forbids ilike) -> [(title, language)], None when the request failed."""
    t = str(title or '').strip()
    if not hc_id or not t: return []
    vs_ = {t, re.sub(r'\b0+(?=\d)', '', t), clean_search_title(t), t.replace("'", '’'), t.replace('’', "'"), t.replace(' - ', ': '), t.replace(': ', ' - ')}
    w_ = {'book_id': {'_eq': int(hc_id)}, '_or': [{'title': {'_in': sorted(v for v in vs_ if v)}}]}
    if lang in ('english', 'german'): w_['_or'].append({'language': {'language': {'_eq': lang.capitalize()}}})
    try: d_ = hc_ask760("query($w:editions_bool_exp!){ editions(where:$w, limit:100){ title language{ language } } }", {'w': w_})
    except Exception as e:  # SourceBlockedException (429) and network errors: no evidence
        logging.info(f"      ⚠️ Hardcover editions of {hc_id} not read ({type(e).__name__})"); return None
    if d_ is None: return None
    return [(e.get('title'), ((e.get('language') or {}).get('language') or '')) for e in d_.get('editions') or []]


def edition_tie759(eb, hc):
    """c) Hardcover lists an edition of this book with the e-book's title, in the e-book's language (or without language)."""
    le = lang_of(eb.get('language'))
    eds = _hc_editions759(hc.get('id'), eb.get('title'), le)
    hit = next((t_ for t_, l_ in eds or [] if not (l_ and le and lang_of(l_) and lang_of(l_) != le) and edition_fits759(t_, eb)), '')
    if not hit: return ''
    # a split translation ('Die Nornenkönigin' + 'Der Engelsturm' = 'To Green Angel Tower'): another edition in the e-book's language
    # with another title (neither title's words inside the other) - the e-book may be one part only, no proof
    # F762: no other work's title are the original title filed under German ('The Way of Shadows'), the series name ('Das Geheimnis der Großen
    # Schwerter', 'Der Herr der Ringe, Band 1'), another spelling ('... des Phoenix'); a single stray title ('Sterne der Sehnsucht' beside 14
    # x 'Harry Potter und der Feuerkelch') is a filing mistake unless a book of that title by the author is in the library
    ow_ = _words(core_title(eb.get('title'))) or _words(eb.get('title'))
    tl_ = lambda x: fold(re.sub('[äöüßÄÖÜ]', lambda m: {'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss'}[m.group(0).lower()], unicodedata.normalize('NFC', str(x or ''))))
    known_ = _words(f"{hc.get('title') or ''} {hc.get('subtitle') or ''}") | _words(' '.join(series_names762(eb, hc))) | {'band', 'buch', 'teil', 'roman'}
    own_, other_ = 0, {}
    for t_, l_ in eds or []:
        if not (le and l_ and lang_of(l_) == le): continue
        tw_ = _words(t_)
        dg_ = lambda x: {int(n) for n in re.findall(r'(?<!\d)\d{1,2}(?!\d)', str(x or ''))}
        if dg_(eb.get('title')) and dg_(t_) and not dg_(eb.get('title')) & dg_(t_): other_[tl_(t_)] = (other_.get(tl_(t_), (0, ''))[0] + 1, t_); continue  # '... 1' / '... 2'
        if re.search(r'(?i)\b(?:schuber|gesamtausgabe|sammelband|bänden?|boxed set|box set)\b', str(t_)): continue  # a set filed under the first volume
        if not tw_ or not ow_ or ow_ <= tw_ or tw_ <= _words(eb.get('title')): own_ += 1; continue
        if tw_ <= known_ or difflib.SequenceMatcher(None, tl_(eb.get('title')), tl_(t_)).ratio() >= 0.85: continue
        st_ = lambda ws: {re.sub(r's$', '', tl_(w))[:5] for w in ws}
        if len(sh_ := st_(ow_) & st_(tw_)) >= 2 and 2 * len(sh_) > len(st_(ow_)): own_ += 1; continue  # 'Tom Sawyers Abenteuer' = 'Die Abenteuer des Tom Sawyer'
        other_[tl_(t_)] = (other_.get(tl_(t_), (0, ''))[0] + 1, t_)
    n_ = sum(c for c, _ in other_.values())
    if n_ and not (own_ >= 8 * n_ or (n_ == 1 and own_ >= 4 and not next(iter(other_)) in _own_titles762(eb))):
        logging.info(f"      ✖ Hardcover {hc.get('id')}: also the {le} edition '{next(iter(other_.values()))[1][:60]}' - a split translation?"); return ''
    return hit


def _own_titles762(eb):
    """Folded titles of the author's audiobooks (the other half of a split translation is usually there too)."""
    surs = {surname(x.get('name')) for x in eb.get('authors') or []}
    return {fold(it['media']['metadata'].get('title')) for _, it in (_CTX759.get('audio') or {}).values()
            if surs & {surname(a) for a in author_list732(it['media']['metadata'].get('authorName'))}}


def hc_extra759(eb, hc, why, twin=None):
    """F759: a Hardcover book hc_same_book rejected is still the e-book's. twin = {'id': twin's Hardcover id, 'series': twin's series
    [{'name', 'sequence'}], 'title'} or None. -> (ok, reason)."""
    title, authors = eb.get('title') or '', [x.get('name') for x in eb.get('authors') or [] if x.get('name')]
    if not hc or not hc.get('id') or not authors or not hc.get('authors') or not A.match_author(authors, ', '.join(hc.get('authors') or [])):
        return False, why
    if omnibus759(eb, hc): return False, 'omnibus / collection on one side only'
    tw_same = bool(twin and twin.get('id') == hc.get('id'))
    if why.startswith('series number'):
        # d) Hardcover numbers the series another way: the twin's own book, the same title, the twin has the e-book's number
        tn_ = {(series_key732(s.get('name')), num(s.get('sequence'))) for s in (twin or {}).get('series') or [] if s.get('name')}
        en_ = {(series_key732(s.get('name')), num(s.get('sequence'))) for s in eb.get('series') or [] if s.get('name') and s.get('sequence')}
        if not (tw_same and en_ and en_ <= tn_ and _n759(title) in _hc_forms759(hc.get('title'))
                and not any(series_key732(s.get('name')) == series_key732(title) for s in eb.get('series') or [])):
            return False, why
        ok_, w_ = _hc_checks759(eb, hc, series_ok=True)
        return (True, "the twin's book, Hardcover numbers the series differently") if ok_ else (False, w_)
    if why != 'no sure match': return False, why
    if twin and twin.get('id') and not tw_same: return False, f"{why} (the audiobook twin has another Hardcover book)"
    # a translation names its series differently ('Die Zwerge' / 'The Dwarves'), so hc_same_book compares no number: here a numbered
    # e-book series and Hardcover's numbered position must agree whatever the names (a split German edition is numbered differently)
    hp_ = {num(p_) for _, p_ in hc.get('series') or [] if p_ is not None and re.fullmatch(r'\d+(?:\.\d+)?', str(p_))}
    es_ = {num(s_.get('sequence')) for s_ in eb.get('series') or [] if re.fullmatch(r'\d+(?:\.\d+)?', str(s_.get('sequence') or ''))}
    if hp_ and es_ and not hp_ & es_: return False, f"series number {sorted(es_)} vs Hardcover {sorted(hp_)}"
    if title_form759(eb, hc): how = "Hardcover's title form"
    elif (ed_ := edition_tie759(eb, hc)): how = f"Hardcover edition '{ed_[:60]}'"
    else: return False, why
    ok_, w_ = _hc_checks759(eb, hc)
    return (True, how) if ok_ else (False, w_)


_CTX759 = {}  # run_task: 'audio' {path: (lib, item)}, 'links' (plan), 'idx' {hc id: {(language, core title)}} of the e-books


def twin_hc759(em, path):
    """The sure audiobook twin's Hardcover book: {'id', 'series', 'title', 'key'} or None (same folder / plan / title, same_book, the
    audiobook processed 'ok' with a cached Hardcover id)."""
    if not _AUDIO_BY750: return None
    m_ = {'title': em.get('title'), 'authorName': ', '.join(a.get('name') for a in em.get('authors') or [] if a.get('name'))}
    tw, how = _same_twin(m_, _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, path)
    if not tw: return None
    alid, ait = tw; akey = f"{alid}_{ait['id']}"
    hid = (A.HC_CACHE.get(akey) or {}).get('id')
    if (A.HC_CACHE.get(akey) or {}).get('eb'): return None  # F1095: the audiobook has it from an e-book - no proof for one
    if not hid or (A.RESULTS.get(akey) or {}).get('status') != 'ok': return None
    am = (ait.get('media') or {}).get('metadata') or {}
    ab = {'title': am.get('title'), 'language': am.get('language'), 'authors': [{'name': a} for a in author_list732(am.get('authorName'))],
          'series': [{'name': n_, 'sequence': q_} for n_, q_ in A.split_series_name(am.get('seriesName'), lib_series_names732(alid))] if am.get('seriesName') else []}
    if not same_book(em, ab)[0]: return None  # a folder twin with another title (F739) is no proof for Hardcover
    return {'id': hid, 'series': ab['series'], 'title': ab['title'], 'key': akey}


def hc_book759(hc_id):
    """One Hardcover book by id (the tool's book fields) -> hc_result or None."""
    try: d_ = hc_ask760(f"query($id:Int!){{ books(where:{{id:{{_eq:$id}}}}, limit:1){{ {A.HC_BOOK_FIELDS} }} }}", {'id': int(hc_id)})
    except Exception as e:
        logging.info(f"      ⚠️ Hardcover book {hc_id} not read ({type(e).__name__})"); return None
    b_ = ((d_ or {}).get('books') or [None])[0]
    return A.hc_result(b_, 'twin') if b_ else None


VERIFY_DAYS771 = 14
# F783 (user 2026-12-21 'Illustratoren, Übersetzer etc. sollen raus'): roles on Hardcover that are no authorship. 'Narrator' is not among them
# (Rhett C. Bruno, co-author of 'Dead Acre', is listed as one), nor 'Editor' (anthologies) and 'Original Creator'
NO_AUTHOR783 = {'illustrator', 'artist', 'cover artist', 'cover design', 'cover designer', 'character design', 'character designer', 'translator', 'foreword',
                'introduction', 'afterword', 'preface', 'letterer', 'colorist', 'photographer'}


def real_authors783(names, contributions, known=()):
    """Our author names without the people Hardcover's entry of this very book credits only with a role that is no authorship -> new list, or
    None when nothing changes. known: people who are nothing but illustrators in several books of the library (author keys) - their role on one
    volume may be missing or wrong ('So I'm a Spider, So What?' 12). At least one remaining name must be credited as author there."""
    import abs_series as S
    cr = {}
    for c in contributions or []:
        n_ = ((c or {}).get('author') or {}).get('name') if isinstance(c, dict) else None
        if n_ and 'contribution' in c: cr.setdefault(S.author_key(n_), set()).add(str(c.get('contribution') or 'Author').strip().lower())
    au_ = {'author', 'writer', 'co-author'}
    out = [n for n in names if not (cr.get(S.author_key(n)) and cr[S.author_key(n)] <= NO_AUTHOR783 or S.author_key(n) in known and not cr.get(S.author_key(n), set()) & au_)]
    if out and len(out) < len(names) and all(S.author_key(n) in known for n in names if n not in out): return out  # the entry may name no roles at all
    return out if out and len(out) < len(names) and any(cr.get(S.author_key(n), set()) & au_ for n in out) else None


def goodreads_other779(title, mine, books_by_gr, gid):
    """F779 (full check 2026-12-21: 'He Who Fights with Monsters' 1 showed the Goodreads rating of volume 5, 'Dungeon World 2' of volume 3,
    'Dragonsblood' of 'Dragon's Kin'): Hardcover knows this Goodreads id only for ANOTHER volume of the same series - other number AND other
    title (Hardcover's own numbers may be wrong: 'Mimic & Me 4' stands at 1 there). -> that book's title or ''."""
    ids = lambda b: {str(x.get('external_id')) for x in (b or {}).get('book_mappings') or [] if x.get('external_id')}
    def pos(b):
        f = (b or {}).get('cached_featured_series') or {}; s_ = f.get('series')
        return (series_key732(s_.get('name')) if isinstance(s_, dict) and s_.get('name') else '', f.get('position'))
    oth = [b for b in books_by_gr.get(str(gid), []) if b.get('id') != (mine or {}).get('id')]
    if not mine or not oth or str(gid) in ids(mine): return ''
    a = pos(mine)
    if not a[0] or a[1] is None or any(pos(b)[0] != a[0] or pos(b)[1] in (None, a[1]) for b in oth): return ''
    # the same title = the same book under a wrong number. Whole titles: 'Mark of the Crijik' is not 'Mark of the Crijik: Koshima Academy',
    # 'BuyMort: Smart Shopper' not 'BuyMort: Grand Opening'
    k_ = lambda t: re.sub(r'[^a-z0-9]+', '', fold(t))
    if any(k_(b.get('title')) in (k_(title), k_(mine.get('title'))) or (len(k_(title)) > 9 and k_(title) in k_(b.get('title')) and same_volume767(title, b.get('title'))) for b in oth): return ''
    return oth[0].get('title') or '?'


def goodreads_step779(key, it, mine, books_by_gr, st, other=''):
    """Takes the Goodreads rating of another volume off one book and has it asked again (with Hardcover's own Goodreads id when it knows one)."""
    m = it['media']['metadata']; g = re.search(r'goodreads\.com/book/show/(\d+)', m.get('description') or '') or re.search(r'/book/show/(\d+)', str(A.GR_CACHE.get(key) or ''))
    o = other or (goodreads_other779(m.get('title'), mine, books_by_gr, g.group(1)) if g else '')  # other: F929 knows it by the link's name
    if not o: return False
    logging.info(f"   📕 '{m.get('title')}': Goodreads rating belongs to '{o}' - taken off, asked again"); st['goodreads779'] = st.get('goodreads779', 0) + 1
    own_ = next((str(x['external_id']) for x in (mine.get('book_mappings') or []) if str(x.get('external_id') or '').isdigit()), '')
    if own_: A.GR_CACHE[key] = f"https://www.goodreads.com/book/show/{own_}"
    else: A.GR_CACHE.pop(key, None)
    if key.split('_', 1)[0] in A.LIBRARY_IDS: A.SOURCE_STATE.setdefault(key, {})['goodreads'] = {'st': 'missing', 'ts': '2020-01-01T00:00:00+00:00'}
    else:
        gs_ = A.rw_json(_gr_state_file735(), track=False) or {}
        if gs_.pop(key, None) is not None: A.rw_json(_gr_state_file735(), gs_)
    em = full(it['id'])['media']['metadata']; blk = A.parse_rating_block(em.get('description') or '')
    if 'Goodreads' not in blk: return True
    nd = A.build_description(A.strip_rating_block(em.get('description') or ''), {}, {a: b for a, b in blk.items() if a != 'Goodreads'}, tidy=False)
    return bool(A.abs_update(it['id'], key, m.get('title'), {'description': nd}, em, 'goodreads779'))


def only_roles783(books):
    """Author keys of the people whom at least two of these Hardcover books credit with a non-author role and none as author."""
    import abs_series as S
    no, yes = {}, set()
    for i, b in enumerate(books):
        for c in (b or {}).get('contributions') or []:
            n_ = ((c or {}).get('author') or {}).get('name') if isinstance(c, dict) else None
            if not n_: continue
            r_ = str(c.get('contribution') or 'Author').strip().lower()
            if r_ in NO_AUTHOR783: no.setdefault(S.author_key(n_), set()).add(i)
            elif r_ != 'narrator': yes.add(S.author_key(n_))
    return {k for k, v in no.items() if len(v) >= 2} - yes


def roles_step783(iid, key, title, names, tags, contributions, st, known=()):
    """Takes the illustrators / translators out of one book's authors (journaled). -> True when written."""
    new = real_authors783(names, contributions, known)
    if not new or {'lock_authors', 'lock_all', 'lock_metadata'} & __import__('abs_series').expand_locks(set(tags or [])): return False
    logging.info(f"   📕 '{title}': authors {names} -> {new} (Hardcover credits the others only as illustrator / translator / foreword)")
    st['roles783'] = st.get('roles783', 0) + 1
    return bool(A.abs_update(iid, key, title, {'authors': [{'name': n} for n in new]}, {'authors': [{'name': n} for n in names]}, 'ebook_roles783'))


def verify_matches771(all_, state, dry, st):
    """F771 (full check 2026-12-21: 11 of 4,340 stored Hardcover matches were another book - 'Dune' = 'Sisterhood of Dune', three Space Team
    volumes = volume 1; stored ids were never looked at again): every VERIFY_DAYS771 days all stored ids are read in bulk (100 per
    request) and judged with today's rules. A match no rule supports is dropped: its rating line goes, the book is searched again."""
    if dry or not A.HARDCOVER_ENABLED or A.HC_STATE.get('disabled'): return
    vf_ = os.path.join(A.SCRIPT_DIR, 'ebook_hc_verify.json'); d_ = A.rw_json(vf_) or {}
    if time.time() - (d_.get('t') or 0) < VERIFY_DAYS771 * 86400 and d_.get('v') == HC_VERSION740: return
    mine = {f"{l_}_{it['id']}": (l_, it) for l_, it in all_ if (A.HC_CACHE.get(f"{l_}_{it['id']}") or {}).get('id')}
    audio_ = {f"{l_}_{it['id']}": it for l_ in A.LIBRARY_IDS for it in items(l_)}  # F783: the roles of the audiobooks' authors too
    audio_ = {k: it for k, it in audio_.items() if (A.HC_CACHE.get(k) or {}).get('id')}
    ids = sorted({A.HC_CACHE[k]['id'] for k in [*mine, *audio_]}); books = {}
    for n in range(0, len(ids), 100):
        r_ = hc_ask760(f"query($ids:[Int!]){{ books(where:{{id:{{_in:$ids}}}}, limit:100){{ {A.HC_BOOK_FIELDS} }} }}", {'ids': ids[n:n + 100]})
        if r_ is None: logging.info("   📕 Hardcover matches not verified (no answer) - next run"); return
        books.update({b['id']: b for b in r_.get('books') or []})
    A.note849(books)  # F849
    bad = []
    for k, (l_, it) in mine.items():
        b_ = books.get(A.HC_CACHE[k]['id']); m = (it.get('media') or {}).get('metadata') or {}
        if not b_ or not m.get('title') or not m.get('authorName'): continue
        em = {'title': m['title'], 'subtitle': m.get('subtitle'), 'language': m.get('language'), 'authors': [{'name': a} for a in author_list732(m['authorName'])],
              'series': [{'name': n_, 'sequence': q_} for n_, q_ in A.split_series_name(m.get('seriesName'), lib_series_names732(l_))] if m.get('seriesName') else []}
        hc = A.hc_result(b_, 'cache'); ok, why = hc_same_book(em, hc)
        if not ok and not why.startswith('series number') and lang_of(m.get('language')) != 'german': ok = title_form759(em, hc) and _hc_checks759(em, hc)[0]
        if not ok and why.startswith('series number') and _n759(em['title']) in _hc_forms759(hc.get('title')): ok = True  # another numbering scheme, the same title
        if not ok and lang_of(m.get('language')) == 'german': continue  # a translation's title is proved by its edition (edition_tie759), not here
        if not ok and not other_or_volume771(em, hc): continue  # only a spelling the rules cannot place: no proof against it
        if not ok: bad.append((k, l_, it, hc, why))
    for k, l_, it, hc, why in bad:
        t_ = it['media']['metadata'].get('title'); logging.info(f"   📕 '{t_}': stored Hardcover book '{hc.get('title')}' is another book ({why}) - dropped, searched again")
        A.HC_CACHE.pop(k, None); _HC_POP760.add(k); state.setdefault(it['id'], {})['hv'] = 0; state[it['id']].pop('iv', None)
        em = full(it['id'])['media']['metadata']; blk = A.parse_rating_block(em.get('description') or '')
        if 'Hardcover' in blk:
            nd = A.build_description(A.strip_rating_block(em.get('description') or ''), {}, {a: b for a, b in blk.items() if a == 'Goodreads'}, tidy=False)
            A.abs_update(it['id'], k, t_, {'description': nd}, em, 'ebook_hc_verify771')
    gone_, known_, by_gr_ = {k for k, *_ in bad}, only_roles783(books.values()), {}
    for b_ in books.values():
        for x_ in b_.get('book_mappings') or []:
            if x_.get('external_id'): by_gr_.setdefault(str(x_['external_id']), []).append(b_)
    for k, it in [*((k, x[1]) for k, x in mine.items() if k not in gone_), *audio_.items()]:
        m = it['media']['metadata']; names = [a for a in str(m.get('authorName') or '').split(', ') if a]
        try: goodreads_step779(k, it, books.get(A.HC_CACHE[k]['id']), by_gr_, st)
        except Exception as e: logging.info(f"   📕 '{m.get('title')}': Goodreads check failed ({type(e).__name__}: {e})")
        if len(names) > 1 and (b_ := books.get(A.hc_facts(k).get('id'))): roles_step783(it['id'], k, m.get('title'), names, it['media'].get('tags'), b_.get('contributions'), st, known_)
    st['hc_verified'], st['hc_dropped'] = len(mine), len(bad); save_hc760(); A.rw_json(vf_, {'t': int(time.time()), 'v': HC_VERSION740})


def other_or_volume771(em, hc):
    """Positive evidence that Hardcover's book is another one: the title words differ on both sides, or one title is only part of the
    other's ('Dune' in 'Sisterhood of Dune', 'Foundation' in 'Second Foundation', 'Slayer' in 'Paragon Slayer') without the series name."""
    st_ = {'the', 'a', 'an', 'of', 'and', 'in', 'to', 'novel', 'book', 'volume', 'vol', 'part', 'light', 'litrpg', 'series'}
    w_ = lambda t: {re.sub(r's$', '', x) for x in re.findall(r'[^\W_]+', fold(t)) if x not in st_}
    ser_ = set().union(*[w_(s.get('name')) for s in em.get('series') or [] if s.get('name')], *[w_(n) for n, _ in hc.get('series') or [] if n]) if (em.get('series') or hc.get('series')) else set()
    # Hardcover names the volume only by its series ('Mark of the Crijik 2' = 'Koshima Academy' #2, 'Dual Class I' = 'Dual Class' #1): the
    # e-book's own number (none = the first volume) is no evidence against it
    aw_ = set().union(*[w_(x.get('name')) for x in em.get('authors') or []]) if em.get('authors') else set(); rom_ = {'i': '1', 'ii': '2', 'iii': '3', 'iv': '4', 'v': '5'}
    hw_ = [rom_.get(x, x) for x in re.findall(r'[^\W_]+', fold(str(hc.get('title') or '').split(':')[0].replace('_', ' ')))]
    hn_ = {num(x) for x in hw_ if x.isdigit()}; es_ = {num(s.get('sequence')) for s in em.get('series') or [] if s.get('sequence')}
    if es_ and not [x for x in hw_ if not x.isdigit() and re.sub(r's$', '', x) not in ser_ | aw_ | st_] and (hn_ & es_ if hn_ else '1' in es_): return False
    a, b = w_(em.get('title')), w_(str(hc.get('title') or '').split(':')[0]) | w_(hc.get('title'))
    if not a or not b: return False
    if a <= b:  # Hardcover's extra words: only series words / a tagline after ':' are harmless
        head = w_(str(hc.get('title') or '').split(':')[0]); return bool((head - a) - ser_) and a <= head
    if a & b - ser_: return False
    return True


def split_twin759(hc_id, em):
    """Another e-book of the same language with another title already holds this Hardcover book (a split edition: 'Sphären der Macht' +
    'Schattenblender' = 'The Broken Eye'; or a wrong match) -> its title, else ''."""
    me = (lang_of(em.get('language')), core_title(em.get('title')))
    for l_, t_ in (_CTX759.get('idx') or {}).get(hc_id) or ():
        if l_ == me[0] and t_ and t_ != me[1]: return t_
    return ''


def _words(t): return {w for w in fold(t).split() if len(w) > 2 and not w.isdigit()}


def series_folder885(it):
    """F879 / F885: the folder names only the series ('03 - Arcane Kingdom Online') or the series and its volume ('06 - Chrysalis 6', '05 - 12 Miles Below V',
    'Elydes, Book Two'), and series, number and author of the item are the folder's -> True. Two different numbers in one folder name prove nothing."""
    md_ = (it.get('media') or {}).get('metadata') or {}; parts = str(it.get('path') or '').rstrip('/').split('/')
    if not any(surname(a) and surname(a) in fold(' '.join(parts[:-1])).split() for a in author_list732(md_.get('authorName'))): return False
    fo_ = re.match(r'0*(\d+(?:\.\d+)?)\s+-\s+', parts[-1]); ft_ = folder_title854(it); names_ = [(series_key732(ft_), num(fo_[1]) if fo_ else '')]
    if m_ := re.fullmatch(r'(.*\S)[\s,:#–-]+(\d+(?:\.\d+)?|[^\W\d_]+)', ft_):
        w_ = m_[2].lower(); n_ = num(m_[2].lstrip('0') or '0') if m_[2][0].isdigit() else dict(A._NUMW675).get(w_) or str(A.roman_int(m_[2]) or '')
        if n_ and (not fo_ or num(fo_[1]) == n_): names_.append((series_key732(re.sub(r'(?i)[\s,:–-]+(?:book|vol(?:ume|\.)?|part|band|teil|buch|no\.?)$', '', m_[1])), n_))
    return any(k and q and series_key732(n) == k and num(s_) == q for k, q in names_ for n, s_ in A.split_series_name(md_.get('seriesName') or '', None))


def folder_mismatch(it):
    """Review 2026-12-20 (user: Faraway Paladin twice, 1% Lifesteal 5 holds book 1): ABS can show ANOTHER book's metadata on an item
    ('1 - The Hobbit/The Hobbit.epub' titled 'Season of Storms'). The e-book's title must share a word with its folder, its series folder
    or its file name - else nothing is taken (neither audiobook twin nor Hardcover: both would follow the wrong title). -> reason or ''."""
    parts = str(it.get('path') or '').rstrip('/').split('/')
    ref = _words(re.sub(r'^[\d.]+(?:-[\d.]+)? - ', '', parts[-1])) | (_words(parts[-2]) if len(parts) > 5 else set()) | _words(os.path.splitext(os.path.basename(str(it.get('relPath') or '')))[0])
    t = (it.get('media') or {}).get('metadata', {}).get('title') or ''
    tw = _words(t)
    # F749 (user 2026-12-21: a Fitzek e-book showed the Greek 'Μάτια 2 - Ο κυνηγός'): a title in another script (Greek, Cyrillic, CJK ...)
    # folds to no word at all - it never fitted a Latin folder, it was only never compared
    if not tw and ref and re.search(r'[\u0370-\u03ff\u0400-\u04ff\u0590-\u06ff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]', t):
        return f"title '{t[:60]}' (another script) does not fit its folder '{parts[-1][:60]}'"
    if not tw or not ref or tw & ref: return ''
    # F757 (27 e-books skipped for everything, 20 of them right: 'Alicization Awakening' in '17 - Sword Art Online 17'): the folder's
    # audiobook twin carries this title (or it as subtitle / volume name) and the same author -> the folder name is only generic
    twin_ = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
    if twin_:
        am_ = ((twin_[1].get('media') or {}).get('metadata') or {})
        aw_ = _words(f"{am_.get('title') or ''} {am_.get('subtitle') or ''}")
        same_author_ = {surname(a) for a in str(am_.get('authorName') or '').split(',')} & {surname(a) for a in str((it.get('media') or {}).get('metadata', {}).get('authorName') or '').split(',')} - {''}
        if same_author_ and tw <= aw_: return ''
    # F879 review ('The Fallen City' in '03 - Arcane Kingdom Online', series Arcane Kingdom Online #3): a cleaned title in a folder that only names the series -
    # the OPF repair took it for another book's and wiped year, genres and text. Series, number and author all fit the folder: it is this book
    if series_folder885(it): return ''
    return f"title '{t[:60]}' does not fit its folder '{parts[-1][:60]}'"


def file_faults(lib_items, now_iso=''):
    """Review 2026-12-20 (user: '1% Lifesteal book 5 mit book 1 drin', Faraway Paladin 3.1 = 3.2): one file in two volume folders of the
    same author = a wrong copy. Same size (> 50 kB) under the same author folder: the copies added within 10 min of the newest are wrong
    (an older copy is the original; copied together = all wrong). -> {key: download order for the chain (kind 'ebook_wrong_file')}."""
    groups = {}
    for lid, it in lib_items:
        sz, parts = it.get('size') or 0, str(it.get('path') or '').rstrip('/').split('/')
        # the AUTHOR folder: the one after the library folder (/data/media/books/<library>/<author>/...); a standalone book has no series folder
        root_ = next((i for i, x in enumerate(parts) if x in ('ebooks', 'non_fiction_books') and i + 2 < len(parts)), None)
        auth_ = '/'.join(parts[:root_ + 2]) if root_ is not None else '/'.join(parts[:-1])
        if sz > 50000 and len(parts) > 2: groups.setdefault((lid, sz, auth_), []).append((lid, it))
    out = {}
    for (lid, _, _), g in groups.items():
        if len(g) < 2: continue
        g.sort(key=lambda x: x[1].get('addedAt') or 0)
        newest = g[-1][1].get('addedAt') or 0
        bad = [x for x in g if newest - (x[1].get('addedAt') or 0) <= 600000]
        if len(bad) == len(g) and len(g) > 1 and (g[-1][1].get('addedAt') or 0) - (g[0][1].get('addedAt') or 0) > 600000: bad = g[1:]
        for l_, it in bad:
            others = [x[1]['path'].rstrip('/').split('/')[-1] for x in g if x[1]['id'] != it['id']]
            m = (it.get('media') or {}).get('metadata') or {}
            out[f"{l_}_{it['id']}"] = {'item_id': it['id'], 'title': m.get('title'), 'authors': [a for a in str(m.get('authorName') or '').split(', ') if a],
                                      'path': it.get('path'), 'media': 'ebook', 'kind': 'ebook_wrong_file', 'since': now_iso,
                                      'reason': f"the same file as '{'; '.join(others)[:120]}' - another volume: load this volume's e-book"}
    return out


OPF_SOURCE731 = 'ebook_opf731'
MM_VERSION = 757  # F757: re-check with the twin-aware folder test; state 'mm': the folder check version that skipped the book


def folder_sig885(it):
    """F885: what folder_mismatch judged - another title, author, series or folder is another question and is checked again (state 'fm')."""
    m = (it.get('media') or {}).get('metadata') or {}
    return hashlib.md5('|'.join(str(x or '') for x in (MM_VERSION, it.get('path'), m.get('title'), m.get('authorName'), m.get('seriesName'))).encode()).hexdigest()[:12]


def parse_opf731(xml):
    """The book's own metadata from its OPF: title, authors (dc:creator, role aut or none), series (calibre:series / EPUB3
    belongs-to-collection) + number, language, ISBN, description."""
    import html as _h
    x = str(xml or '')
    g = lambda pat: [_h.unescape(re.sub(r'<[^>]+>', '', v)).strip() for v in re.findall(pat, x, re.S | re.I)]
    title = (g(r'<dc:title[^>]*>(.*?)</dc:title>') or [''])[0]
    auth = []
    for attrs, v in re.findall(r'<dc:creator([^>]*)>(.*?)</dc:creator>', x, re.S | re.I):
        role = re.search(r'role="([^"]+)"', attrs)
        if role and role.group(1).lower() not in ('aut', 'author'): continue
        v = _h.unescape(re.sub(r'<[^>]+>', '', v)).strip()
        if v and v not in auth: auth.append(v)
    ser = re.search(r'name="calibre:series"\s+content="([^"]+)"', x) or re.search(r'content="([^"]+)"\s+name="calibre:series"', x)
    idx = re.search(r'name="calibre:series_index"\s+content="([^"]+)"', x) or re.search(r'content="([^"]+)"\s+name="calibre:series_index"', x)
    if not ser and (m3 := re.search(r'<meta[^>]*property="belongs-to-collection"[^>]*>([^<]+)</meta>', x)): ser = m3
    series = []
    if ser:
        n = _h.unescape(ser.group(1)).strip(); q = idx.group(1).strip() if idx else ''
        try: q = num(q) if q and float(q) > 0 else ''
        except ValueError: q = ''
        if n: series = [{'name': n, 'sequence': q or None}]
    isbn = next((re.sub(r'[^0-9Xx]', '', v) for v in g(r'<dc:identifier[^>]*>(.*?)</dc:identifier>') if re.fullmatch(r'(?:urn:)?(?:isbn:)?\s*97[89][\d-]{10,14}', v.strip(), re.I)), '')
    lang = (g(r'<dc:language[^>]*>(.*?)</dc:language>') or [''])[0]
    desc = (re.findall(r'<dc:description[^>]*>(.*?)</dc:description>', x, re.S | re.I) or [''])[0]
    pub = (g(r'<dc:publisher[^>]*>(.*?)</dc:publisher>') or [''])[0]
    return {'title': title, 'authors': auth, 'series': series, 'isbn': isbn, 'language': lang, 'description': __import__('html').unescape(desc).strip(), 'publisher': pub}


def read_opf731(iid):
    """The e-book file through ABS (no library mount needed) -> its OPF text, or '' (no EPUB / unreadable)."""
    import io, zipfile
    try:
        r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/ebook", timeout=180)
        if r.status_code != 200 or not r.content[:2] == b'PK': return ''
        z = zipfile.ZipFile(io.BytesIO(r.content))
        opf = next((n for n in z.namelist() if n.lower().endswith('.opf')), None)
        return z.read(opf).decode('utf-8', 'replace') if opf else ''
    except Exception: return ''


def repair_from_opf731(lid, it, dry):
    """F731 (user 2026-12-20: 'ebooks mit vertauschten daten sollen neu eingelesen werden'): ABS shows another book's metadata and a
    rescan cannot help (ABS's own stored metadata wins over the OPF). When the e-book's OWN OPF title fits its folder, the book takes
    the OPF's title / authors / series / language / ISBN / description; the other book's subtitle, genres and year go. -> True when repaired."""
    o = parse_opf731(read_opf731(it['id']))
    fits_ = lambda t: bool(t) and not folder_mismatch({'path': it.get('path'), 'relPath': it.get('relPath'), 'media': {'metadata': {'title': t}}})
    if not fits_(o['title']) and len(o['authors']) == 1 and fits_(re.sub(r'\s*\((?:v[\d.]+|mobi|epub)\)', '', re.sub(r'^.*?\b\d{1,3}\s+-\s+', '', o['authors'][0]), flags=re.I)):
        # the OPF swapped title and author ('Erak's Ransom' by 'John Flanagan' as title 'John Flanagan', creator 'Erak's Ransom'): the
        # title must be a name of the author folder
        parts_ = str(it.get('path') or '').rstrip('/').split('/')
        auth_dir = next((parts_[i + 1] for i, x in enumerate(parts_) if x in ('ebooks', 'non_fiction_books') and i + 1 < len(parts_)), '')
        if _words(o['title']) and _words(o['title']) <= _words(auth_dir) | {'jr', 'sr'}:
            t_ = re.sub(r'\s*\((?:v[\d.]+|mobi|epub)\)', '', re.sub(r'^.*?\b\d{1,3}\s+-\s+', '', o['authors'][0]), flags=re.I).strip()
            o = dict(o, title=t_, authors=[o['title']])
    if not o['title'] or folder_mismatch({'path': it.get('path'), 'relPath': it.get('relPath'), 'media': {'metadata': {'title': o['title']}}}): return False
    f_ = full(it['id']); em = f_['media']['metadata']
    tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if 'lock_all' in tags: return False
    up = {'title': o['title'], 'subtitle': '', 'genres': [], 'publishedYear': '', 'series': o['series'], 'isbn': o['isbn'],
          'description': o['description']}
    if o['authors']: up['authors'] = [{'name': a} for a in o['authors']]
    if o['language']: up['language'] = A.map_language(o['language']) or o['language']
    # F1780 ('Unmapped' kept 'Seven Seas Entertainment', the house of 'Perfect Blue'; 'The Wandering Inn' 3 - 7 kept 'Signet' / 'Roc'): what only the other book had goes, too. The file's own publisher, else none; volumes of one author mostly
    # have one house, there an empty record says nothing
    pub = str(o.get('publisher') or '').strip(); pub = '' if RE_PUB_NONE921.match(pub) else pub; other = bool(o['authors']) and not any(same_author761(x, y.get('name')) for x in o['authors'] for y in em.get('authors') or [])
    if pub or other and em.get('publisher'): up['publisher'] = pub
    if em.get('narrators'): up['narrators'] = []
    if em.get('asin'): up['asin'] = ''
    up = {k: v for k, v in up.items() if not _locked837(k, tags) and v != em.get(k) and not (k == 'authors' and [x['name'] for x in v] == [x.get('name') for x in em.get('authors') or []])}
    logging.warning(f"   📕 '{em.get('title')}' -> '{o['title']}': ABS showed another book's metadata - the e-book's own data (OPF) restored ({', '.join(sorted(up))})")
    if not dry and up: A.abs_update(it['id'], f"{lid}_{it['id']}", em.get('title'), up, em, OPF_SOURCE731)
    if not A.DRY_RUN and A.BR.held(f"{lid}_{it['id']}", OPF_SOURCE731): return False  # F922: ABS still shows the other book
    md = it.setdefault('media', {}).setdefault('metadata', {})
    md.update(title=o['title'], authorName=', '.join(o['authors']) or md.get('authorName'),
              seriesName=', '.join(f"{x['name']}" + (f" #{x['sequence']}" if x.get('sequence') else '') for x in o['series']))
    return True


def series_authors826(all_):
    """F826 (2026-12-22: 20 'Very Short Introductions' imported with the same 18 authors - the author list of the whole SERIES): items whose author
    list has 6+ names and stands word for word on 3+ e-books with different titles. An anthology has its own list, volumes of one series never
    share such a long one; the parts of ONE split anthology ('Dangerous Women Part 1' .. 3) are one title. -> [(library, item)]"""
    part_ = lambda t: re.sub(r'(?:\s+(?:part|volume|vol|book|band|teil|buch|no|\d+|[ivx]+|one|two|three|four|five|six|eins|zwei|drei|vier))+$', '', core_title(t))
    g = {}
    for l_, i_ in all_:
        m = (i_.get('media') or {}).get('metadata') or {}; a = tuple(fold(x) for x in author_list732(m.get('authorName')))
        if len(a) >= 6: g.setdefault((l_, a), []).append((l_, i_))
    return [x for v in g.values() if len({part_(i_['media']['metadata'].get('title')) for _, i_ in v}) >= 3 for x in v]


RE_NOPERSON826 = re.compile(r'(?i)\b(?:and|und|with|by|press|publish\w*|verlag|university|universität|unknown|unbekannt|various|anonymous|authors?|autor(?:en)?|editors?|'
                            r'inc|ltd|llc|gmbh|society|institute|association|foundation|calibre)\b')


def person826(n):
    """'Critchley, Simon; ' -> 'Simon Critchley'; '' when the field is no single clean name ('Christopher;taylor, C. C. W. Taylor'), two people, a
    publisher / placeholder or written in capitals / small letters only. 'King, Martin Luther, Jr.' -> 'Martin Luther King Jr.', a degree goes."""
    n = re.sub(r'[\s;,]+$', '', re.sub(r'\s+', ' ', str(n or ''))).strip(); suf_ = ''
    if m := re.fullmatch(r'(.+?),? (jr|sr)\.?', n, re.I): n, suf_ = m.group(1), f" {m.group(2).capitalize()}."
    else: n = re.sub(r'(?i)(?:, ?(?:ph\.? ?d|m\.? ?d|d\.? ?phil|m\.? ?a|esq|obe|cbe|mbe|frs)\.?)+$', '', n)
    if m := re.fullmatch(r'([^,;]+), ([^,;]+)', n): n = re.sub(r'(?<=[^\W\d_]{3})\.$', '', m.group(2)) + ' ' + m.group(1)
    if RE_NOPERSON826.search(n) or n.lower() != n.upper() and n in (n.lower(), n.upper()) or len(n.split()) < 2: return ''
    n += suf_
    return n if re.fullmatch(r"[^\W\d_][^,;:/&\d_()\[\]]+", n) and len(n.split()) >= 2 else ''


def own_authors826(all_, dry, st, state=None, faulty=()):
    """The authors the e-book file itself names (OPF) instead of the series' list; no clean name there -> review list, nothing guessed. Not for a
    wrong file (its author is another book's) or a locked book. A file that gave no name is read again after 30 days (state 'oa'), its review
    entry stays. -> [(library, item)] written."""
    done, now, state = [], int(time.time() * 1000), state if state is not None else {}
    list_ = lambda m: tuple(fold(x) for x in author_list732(m.get('authorName')))
    audio_ = {list_((a_.get('media') or {}).get('metadata') or {}) for v_ in _AUDIO_BY750.values() for _, a_ in (v_ if isinstance(v_, list) else [v_])}
    for lid, it in series_authors826(all_):
        key, m, s_ = f"{lid}_{it['id']}", it['media']['metadata'], state.get(it['id']) or {}
        if key in faulty or folder_mismatch(it) or 'authors' in (A.MANUAL_FIELDS.get(key) or {}) or now - s_.get('oa', 0) < 30 * 86400000 \
                or {'lock_all', 'lock_authors'} & __import__('abs_series').expand_locks({t.strip() for t in it['media'].get('tags') or [] if isinstance(t, str)}): continue
        try:
            if list_(m) in audio_:  # the twin step would write the audiobook's list back in every run
                review758(key, 'authors', f"the author list is the whole series' ({m.get('authorName')[:60]} ...), an audiobook has it too - correct that one first", m.get('title')); continue
            o_ = parse_opf731(read_opf731(it['id'])); raw = o_['authors']; tw_ = _words(f"{m.get('title')} {m.get('seriesName') or ''}")
            au = list(dict.fromkeys(person826(p) for x in raw for p in re.split(r'\s+(?:and|&|und)\s+', x)))
            wrong_ = bool(o_.get('title') and folder_mismatch({**it, 'media': {'metadata': {**m, 'title': o_['title']}}}))  # the file is another book
            if not au or '' in au or len(au) > 5 or wrong_ or any(_words(a) <= tw_ for a in au):
                if s_.get('t') and not dry: s_['oa'] = now
                review758(key, 'authors', f"the author list is the whole series' ({m.get('authorName')[:60]} ...), the file names {raw[:3] or 'nobody'}", m.get('title')); continue
            f_ = full(it['id']); em = f_['media']['metadata']
            if {'lock_all', 'lock_authors'} & __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)}): continue
            if dry and not A.DRY_RUN or not A.abs_update(it['id'], key, em.get('title'), {'authors': [{'name': a} for a in au]}, em, 'ebook_authors826'): continue
            logging.info(f"   📕 '{em.get('title')}': authors of the whole series ({len(em.get('authors') or [])} names) -> {au} (the e-book file)")
            st['authors826'] = st.get('authors826', 0) + 1; review758(key, 'authors', None)
            if not A.DRY_RUN: m['authorName'] = ', '.join(au); done.append((lid, it))
        except Exception as e: logging.warning(f"   📕 '{m.get('title')}': authors not checked ({type(e).__name__}: {e})")
    return done


@text_cache950
def folder_key739(path):
    """F739: 'Author/Series/NN - Title' below the library folder, narrator braces / copy marks off - the same for an audiobook and the
    e-book the chain put beside it. -> tuple or None."""
    parts = str(path or '').rstrip('/').split('/')
    root_ = next((i for i, p in enumerate(parts) if p in ('audiobooks', 'non_fiction_audiobooks', 'ebooks', 'non_fiction_books')), None)
    if root_ is None or len(parts) - root_ < 3: return None
    last = re.sub(r'\s*\(\d\)\s*$', '', re.sub(r'\s*\{[^}]*\}\s*$', '', parts[-1]))
    return tuple(fold(p) for p in parts[root_ + 1:-1]) + (fold(last),)


def _same_twin(m, audio, by_title, links, path):
    # F739 (chain 2026-12-21: 'City of Golden Shadow' holds a file whose OPF says 'Otherland'): the audiobook in the SAME folder first
    if (fk_ := folder_key739(path)) and (tw := by_title.get(('__folder__', fk_))): return tw, 'folder'
    tw = audio.get(links.get(path, '')); how = 'plan'
    if not tw:
        c_ = by_title.get((core_title(m.get('title')), surname((m.get('authorName') or '').split(',')[0])), [])
        tw = c_[0] if len(c_) == 1 else None; how = 'title'
    return tw, how


def twin_differs926(lid, it, key, tw, akey, how):
    """F926 ('Factfulness': the audiobook got the Roslings a day after the e-book's last turn; five 'The Last Jedi' novels, 'Rubicon'): what the twin step would write into
    title, authors or series of this e-book today, from the listing - it is looked at once for each such difference, not when the book is due weeks later. '' = the same.
    An audiobook that still carries a name our own run took off it (F917: Sharon Gelman) is corrected first. Only an audiobook a source has confirmed: one that is new and
    not checked yet, or found nowhere, changes nothing here (noted now, its difference would not be looked at again after the check)."""
    if not how or (s_ := (A.RESULTS.get(akey) or {}).get('status')) not in ('ok', 'other_edition') and not (how == 'folder' and s_ == 'no_ratings_yet'): return ''
    em, am = twin_md886((lid, it)), twin_md886(tw); Q = __import__('abs_series')
    if {A.name_key(a['name']) for a in am['authors']} & A.authors_off917(akey) or {'lock_all', 'lock_metadata'} & Q.expand_locks({x.strip() for x in it['media'].get('tags') or [] if isinstance(x, str)}): return ''
    if how != 'hardcover' and not twin_fits886(em, am, how, akey, (folder_ref733(it) or ('',))[0]): return ''
    up = ebook_updates(em, am, akey, {}, lid, tw[1])[0]; man_ = A.MANUAL_FIELDS.get(key) or {}
    if 'series' not in up and twin_no_series973(em, am): up['series'] = []
    if 'authors' in up and {a['name'] for a in up['authors']} == {a['name'] for a in em['authors']}: up.pop('authors')  # the order alone: F856
    return json.dumps({f: up[f] for f in ('title', 'authors', 'series') if f in up and f not in man_}, ensure_ascii=False, sort_keys=True) if {'title', 'authors', 'series'} & set(up) - set(man_) else ''


def num_of938(m, am):
    """Both listing entries stand in the same series with the same number."""
    s_ = lambda x: {t for t in re.findall(r'([^,]+?) #([\d.]+)', str(x.get('seriesName') or ''))}
    return bool(s_(m) & s_(am))


def same_work1272(m, am):
    """F1272 ('Empire of Silver' beside the audiobook 'Khan: Empire of Silver', 'He Who Fights with Monsters 1' beside 'He Who Fights with Monsters'): two entries of one series and number whose titles differ only by the
    words before the colon or by that very number. Asked only for the same Hardcover book, language and author (hc_twin834)."""
    if not num_of938(m, am): return False
    long, short = sorted((str(m.get('title') or ''), str(am.get('title') or '')), key=lambda t: -len(fold(t))); a, b = fold(long), fold(short)
    if not b or RE_OMNI759.search(long): return False
    if len(b.split()) > 1 and fold(long.partition(': ')[2]) == b: return not re.search(r'(?i)\b(?:part|teil|book|volume|vol|band|episode|act)\b\W*(?:\d|one|two|three|four|five|eins|zwei|drei|[ivx]+\b)', long.partition(': ')[0])  # review: 'Part One: The Long War' is half of it
    q = {n for _, n in re.findall(r'([^,]+?) #([\d.]+)', str(m.get('seriesName') or ''))}
    return a.rpartition(' ')[0] == b and a.rpartition(' ')[2] in q and any(series_key732(n) == series_key732(short) for n, _ in re.findall(r'([^,]+?) #([\d.]+)', str(m.get('seriesName') or '')))


def hc_twin834(key, m):
    """F834 (comparison 2026-12-22: 'The Maid's War: A Kingfountain prequel' stood in another folder as Muirwood #3, its audiobook is Kingfountain
    #0.5): no audiobook in the folder / by title, but exactly one of the SAME Hardcover book -> (library id, item) or None. Language, first author's
    surname, volume and a title core inside the other must fit; never a collection beside a single book."""
    tw = _AUDIO_ITEM834.get(str((A.HC_CACHE.get(key) or {}).get('id') or ''))
    if not tw: return None
    am = (tw[1].get('media') or {}).get('metadata') or {}; te, ta = (str(t.get('title') or '').replace('&', 'and').replace('½', '1/2') for t in (m, am)); x, y = core_title(te), core_title(ta)
    if not lang_of(m.get('language')) or lang_of(m.get('language')) != lang_of(am.get('language')): return None
    if x and x == fold(am.get('subtitle')) and fold(te) in fold((A.HC_CACHE.get(key) or {}).get('slug')) and num_of938(m, am): return tw  # F938: 'The Final Chapter' is 'The Romanovs' + that subtitle, series and number the same
    whole = same_work1272(m, am)
    if not x or not y or not whole and not (f' {x} ' in f' {y} ' or f' {y} ' in f' {x} ' or difflib.SequenceMatcher(None, x, y).ratio() >= 0.9): return None
    if not {surname(a) for a in author_list732(m.get('authorName'))} & {surname(a) for a in author_list732(am.get('authorName'))}: return None
    box = lambda t: (bool(RE_OMNI759.search(str(t or ''))), [x.lower() for x in re.findall(r'(?i)\b(?:part|teil|book|volume|band) (one|two|three|four|five|eins|zwei|drei|i{1,3}|iv|v)\b', str(t or ''))])  # review: 'Sammelband', 'Part One' beside the whole book
    return tw if whole or box(m.get('title')) == box(am.get('title')) and same_volume767(te, ta) else None


def twin_no_sub835(sub, title, am):
    """F835 (comparison 2026-12-22, 24 e-books with a subtitle their audiobook lacks: 'Le faucheur', 'Play', 'A Discworld Big Comic', 'Stormbringer' on
    'Nova Terra: Stormbringer' - Hardcover's field of another edition, or a label): the audiobook, whose subtitle Audible decides, has none and does
    not name it in its title -> True. Non-fiction keeps a real subtitle (four words and more)."""
    s_ = fold(sub)
    if not s_ or str(am.get('subtitle') or '').strip(): return False
    if s_ in fold(title): return True  # 'Stormbringer' under 'Nova Terra: Stormbringer'
    if s_ in fold(am.get('title')): return False
    fic = any(fold(g) in ('fiction', 'fantasy', 'science fiction', 'litrpg', 'mystery', 'thriller', 'horror', 'romance', 'historical fiction', 'young adult', 'classics') or 'fantasy' in fold(g) for g in am.get('genres') or [])
    return len(s_.split()) < 4 or fic


def twin_no_series973(em, am):
    """The audiobook has no series and the e-book's is none of the e-book-only series on the chain's list: twin_step takes it off. F973 ('Freakonomics' #1, copied from the
    audiobook in the minutes before that lost it): twin_differs926 asks this too, else it stayed until the e-book was due again (up to 90 days)."""
    if [s for s in am.get('series') or [] if s.get('name')] or not em.get('series'): return False
    keep_ = {series_key732(n) for n in only_names732(os.path.join(A.SCRIPT_DIR, 'ebook_only_series.json'))}
    return not any(series_key732(s.get('name')) in keep_ for s in em.get('series') or [])


def twin_up1092(lid, it, em, am, akey, journal, item=None, lang=None):
    """What the e-book takes from its audiobook, every guard but abs_update's. em / am: metadata of full items (twin_step) or of the listing (twin_due1092) - one decision for both. -> (updates, notes)"""
    key = f"{lid}_{it['id']}"; names = lambda m: [a.get('name') for a in m.get('authors') or [] if a.get('name')]
    if (off_ := A.authors_off917(akey)) and (au_ := [a for a in am.get('authors') or [] if A.name_key(a.get('name')) not in off_]): am = dict(am, authors=au_)  # F1092: a name our own run took off the audiobook (F917: Sharon Gelman)
    up, notes = ebook_updates(em, am, akey, journal, lid, item)
    if up.get('genres') and (g_ := genres_kept1092(key, akey, lid, em, am, up['genres'])) != up['genres']:
        notes.append(f"genres kept: {', '.join(x for x in g_ if x not in up['genres']) or '-'}, not taken: {', '.join(x for x in up['genres'] if x not in g_) or '-'}"); up['genres'] = g_
        if g_ == list(em.get('genres') or []): up.pop('genres')
    # F846: the genres as abs_update will write them - a twin without 'LitRPG' (locked) was reported as a change in every run
    if up.get('genres') and A.litrpg846(key, up['genres'], em.get('title'), em.get('subtitle')) == list(em.get('genres') or []): up.pop('genres')
    if 'genres' in up and set(em.get('genres') or []) - set(up['genres']) and A.genres_from_ebook1092(akey): up.pop('genres'); notes.append("genres not taken (the audiobook has them from this e-book)")
    if 'authors' in up and sorted(x['name'] for x in up['authors']) == sorted(names(em)) and order_kept1092(key, names(em), names(am), em.get('series'), akey): up.pop('authors'); notes.append("the e-book's order of the authors stays")
    # F1106 ('Blood Song' (c) 2011, 'Der nasse Fisch' (c) 2007 in their imprints - 'The Hidden Kingdom' is the audiobook's 2013): Hardcover's checked year one before the audiobook's - either may be right, both stay
    # - only where the imprint did not decide (F1107)
    if i_ := up.get('publishedYear') and A.imprint_year1107(key, em.get('title'), em.get('publishedYear')):
        if str(up['publishedYear']) != i_: notes.append(f"year {up.pop('publishedYear')} not taken (the imprint: {i_})")
    elif (y_ := str(up.get('publishedYear') or '')).isdigit() and str(em.get('publishedYear') or '') == str(int(y_) - 1) and (j_ := A.journal_last(key, 'publishedYear') or {}) \
            and str(j_.get('source') or '').startswith('year_hc') and str(j_.get('new')) == str(em['publishedYear']): up.pop('publishedYear'); notes.append(f"year {y_} not taken (Hardcover: one year earlier)")
    elif y_.isdigit() and str(em.get('publishedYear') or '').isdigit() and (c_ := A.YS.cached(key)).get('wd') and A.YS.wd_year(c_['wd'])[0] == int(y_) \
            and A.YS.veto840(int(y_), A.eds840(key, em.get('title'), em.get('genres'), em.get('language')), (c_.get('ol') or {}).get('y')) == int(em['publishedYear']):
        # F1573 ('The Gingerbread Girl': the magazine's 2007 at Wikidata, all five editions 2008): the e-book's step writes 2008, the audiobook keeps the 2007 until its own turn - copied, the e-book went 2008 -> 2007 at every turn of its own
        up.pop('publishedYear'); notes.append(f"year {y_} not taken (Wikidata's; most of Hardcover's editions say {em['publishedYear']})")
    if lang: up['language'] = lang
    if 'subtitle' not in up and (A.RESULTS.get(akey) or {}).get('status') == 'ok' and 'subtitle' not in (A.MANUAL_FIELDS.get(key) or {}) and twin_no_sub835(em.get('subtitle'), em.get('title'), am): up['subtitle'] = ''; notes.append(f"subtitle '{em['subtitle']}' removed (the audiobook has none)")
    # user 2026-12-21 ('120 Reihen mehr als bei den Hörbüchern'): the sure twin has NO series -> the e-book keeps none either ('Fight Club',
    # 'Jaws', 'Tigana'), except a real e-book-only series on the chain's list
    if 'series' not in up and twin_no_series973(em, am):
        up['series'] = []; notes.append(f"series {', '.join(s.get('name') or '' for s in em['series'])} removed (the audiobook has none)")
    locks = __import__('abs_series').expand_locks({t.strip() for t in it['media'].get('tags') or [] if isinstance(t, str)}) | {f'lock_{f}' for f in A.MANUAL_FIELDS.get(key) or {}}
    if {'lock_title', 'lock_subtitle'} & locks and ({'title', 'subtitle'} & set(up)):  # F755: title + subtitle move together (a tagline) or not at all
        up.pop('title', None); up.pop('subtitle', None)
    for k_ in [k_ for k_ in up if _locked837(k_, locks)]: up.pop(k_)
    return up, notes


_ORDERS1092 = {}  # (series, the authors) -> {their order: books of both libraries}, series '' = any book of theirs; (series, None) -> {first author: books}


def orders1092(pairs):
    from abs_series import genre_key
    _ORDERS1092.clear(); _VOLUMES1092.clear()
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}; au = tuple(author_list732(m.get('authorName')))
        if len(au) > 1: c_ = _ORDERS1092.setdefault(('', frozenset(au)), {}); c_[au] = c_.get(au, 0) + 1
        if not au or not m.get('seriesName'): continue
        gs_ = frozenset(genre_key(re.sub(r'(?i)audiobooks', 'Books', g)) for g in m.get('genres') or [] if isinstance(g, str))
        for n, _ in A.split_series_name(m['seriesName'], lib_series_names732(l_)):
            if gs_: _VOLUMES1092.setdefault(series_key732(n), []).append((l_ in A.LIBRARY_IDS, core_title(m.get('title')), gs_))
            for k_, v_ in ((frozenset(au), au), (None, au[0])): c_ = _ORDERS1092.setdefault((series_key732(n), k_), {}); c_[v_] = c_.get(v_, 0) + 1


_VOLUMES1092 = {}  # series -> [(audiobook?, title core, its genre keys)] of both libraries
_SF_SHELVES1092 = {'dystopian', 'cyberpunk', 'spaceopera', 'militarysciencefiction', 'hardsciencefiction'}  # Audible's shelves below 'Science Fiction'
_TOPICS1092 = {'history', 'science', 'humorous'}  # the main topics of non-fiction a file may name


def genres_kept1092(key, akey, lid, em, am, new):
    """F1092 review: the audiobook's genres, but a right one of the e-book is not lost to a poorer list. Kept are
    - a main genre or 'LitRPG' the e-book's own file names, when half of the other volumes' audiobooks have it ('Invasion', Viceroy's Pride #2: LitRPG as on #1; not 'Science
      Fiction' on 'The One Tree', which no other Thomas Covenant volume has);
    - what Audible itself said about the e-book (F825: 'The Scarlet Pimpernel' - Historical Fiction, Romance), without 'Classics' and the choice between Fantasy and Science Fiction (own rules);
    - non-fiction: History, Science, Humorous when the file names it ('Assassination Vacation', 'And Then You're Dead'), and what all other volumes of the series have ('Frederick Douglass').
    Never one the library's rules or you took off the audiobook. And a shelf below Science Fiction that only the series lent an audiobook without Science Fiction is not
    taken ('Die Spur der Bücher': Dystopian)."""
    from abs_series import genre_key, MAIN_GENRES, umbrella_series692
    gk = lambda g: genre_key(re.sub(r'(?i)audiobooks', 'Books', str(g))); cur = [g for g in em.get('genres') or [] if isinstance(g, str)]; have, own = {gk(g) for g in new}, {gk(g) for g in cur}
    a_ = A.genre_history1092(akey); out = [g for g in new if gk(g) in own or 'sciencefiction' in have or gk(g) not in _SF_SHELVES1092 or gk(g) not in a_.get('lent', ())] if cur else list(new)
    lost = [g for g in cur if gk(g) not in have and gk(g) not in a_.get('off', ()) and not A.genre_blocked756(g, lid) and ebook_genres752([g])]
    if not lost: return out or new
    h_, cores = A.genre_history1092(key), {core_title(em.get('title')), core_title(am.get('title'))}; nf = not A.library_fiction756(lid) and A._LIB_NF756.get(lid) is True  # not known (ABS did not answer): as fiction
    vols = {series_key732(s.get('name')): [v for v in _VOLUMES1092.get(series_key732(s.get('name'))) or () if v[1] not in cores] for s in em.get('series') or [] if s.get('name') and s.get('sequence') and not umbrella_series692(s['name'])}
    def keep(g):
        k = gk(g); file_ = k in h_.get('file', ()) or k not in h_.get('given', set()) | h_.get('audible', set())
        if k in h_.get('audible', ()) and k not in ('classics', 'fantasy', 'sciencefiction'): return True
        if nf: return file_ and k in _TOPICS1092 or any(len({v[1] for v in vs}) >= 2 and any(v[0] for v in vs) and all(k in v[2] for v in vs) for vs in vols.values())
        return file_ and k in MAIN_GENRES | {'litrpg'} and any((au := [v for v in vs if v[0]]) and 2 * sum(k in v[2] for v in au) >= len(au) for vs in vols.values())
    kept = [g for g in lost if keep(g)]; main = [g for g in kept if gk(g) in MAIN_GENRES | _TOPICS1092]
    if not kept: return out or new
    out = main + out + [g for g in kept if g not in main]
    while A.GENRE_MAX and len(out) > A.GENRE_MAX: out.pop(next((i for i in range(len(out) - 1, -1, -1) if out[i] not in kept and gk(out[i]) not in MAIN_GENRES), len(out) - 1))
    return cur if {gk(g) for g in out} == own else out  # the same genres in another order: no write


def order_kept1092(key, own, theirs, series, akey=''):
    """F1092: the same authors in another order. The e-book's stays when Hardcover gave it (F889: 'Guernsey', Mary Ann Shaffer first) or the other volumes of the series
    carry it ('Threat Vector': Tom Clancy first on the four others) or are led by its first author alone ('Bastille vs. the Evil Librarians': Brandon Sanderson), or when all
    their other books have it ('Black Holes' beside 'The Quantum Universe': Brian Cox), or when Audible's / Hardcover's list of this very audiobook has the e-book's order and
    neither has the other one ('Why Nobody Understands Quantum Physics': Frank Verstraete) - else the audiobook's, as before."""
    if own and A.name_key(own[0]) in {A.name_key(x) for x in (A.CO_AUTHORS889.get(key) or {}).get('a') or ()}: return True
    for s in series or []:
        c_, l_ = (_ORDERS1092.get((series_key732(s.get('name')), k_)) or {} for k_ in (frozenset(own), None))  # each - 1: without this pair itself
        if c_.get(tuple(own), 0) - 1 > max(c_.get(tuple(theirs), 0) - 1, 0) or theirs and l_.get(own[0], 0) > 2 and l_.get(theirs[0], 0) < 2 and own[0] != theirs[0]: return True
    keys_ = [A.name_key(x) for x in own]; said = [[k for x in str(v or '').split(',') if (k := A.name_key(x)) in keys_] for v in (((A.RESULTS.get(akey) or {}).get('compare') or {}).get('Autor') or [])[1:3]]
    if len(own) > 1 and keys_ in said and [A.name_key(x) for x in theirs] not in said: return True
    c_ = _ORDERS1092.get(('', frozenset(own))) or {}; return c_.get(tuple(own), 0) > 1 and c_.get(tuple(theirs), 0) < 2


def twin_of1092(lid, it, audio, by_title, links):
    """-> (audiobook, how, its key) when its state allows to take something from it, else (None, '', '')."""
    m = it['media']['metadata']
    tw, how = _same_twin(m, audio, by_title, links, it.get('path'))
    if (not tw or how == 'title') and (tw_ := hc_twin834(f"{lid}_{it['id']}", m)) and (not tw or tw_[1]['id'] == tw[1]['id']): tw, how = tw_, 'hardcover'  # F834
    if not tw: return None, '', ''
    akey = f"{tw[0]}_{tw[1]['id']}"
    # F761: the audiobook in the SAME folder counts whatever its rating state ('no_ratings_yet', 'not_found' say nothing about its metadata)
    if (A.RESULTS.get(akey) or {}).get('status') not in ('ok', 'other_edition') and not (how == 'folder' and (A.RESULTS.get(akey) or {}).get('status') in ('not_found', 'no_ratings_yet')): return None, '', ''
    return tw, how, akey


def twin_due1092(lid, it, audio, by_title, links, journal, only=None):
    """F1092: what twin_step would write into this e-book now, from the listing alone. only: these audiobooks. -> mark of the difference, '' = nothing. The old values belong to
    it: a value that comes back is looked at again, one that abs_update refuses is not read in every run."""
    tw, how, akey = twin_of1092(lid, it, audio, by_title, links)
    if not tw or only is not None and tw[1]['id'] not in only: return ''
    em, am = twin_md886((lid, it)), twin_md886(tw)
    up = twin_up1092(lid, it, em, am, akey, journal, tw[1])[0]
    if not up or how != 'hardcover' and not twin_fits886(em, am, how, akey, (folder_ref733(it) or ('',))[0]) or folder_mismatch(it): return ''
    return hashlib.sha1(json.dumps({f: [em.get(f), v] for f, v in up.items()}, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]


def twin_pass1092(books, audio, by_title, links, journal, state, faulty, dry, st, only=None):
    """F1092 (2026-12-23: over 100 genre lists and 24 subtitles of e-books behind their audiobook): an e-book took over its audiobook's values only when it was due itself - new,
    changed in ABS, or after 90 days; a change of the audiobook makes nobody due. Every pair of the stock in every full run, from the listings; only where twin_step would write
    are the two books read and twin_step does it. State 'tg': the difference it has dealt with. Not after an ABS error, not while the brake holds it. -> books written"""
    n = bad = 0
    for lid, it in books:
        if bad >= 5: logging.warning("   📕 E-books like their audiobooks: ABS does not answer - the rest in the next run"); break
        key, s_ = f"{lid}_{it['id']}", state.get(it['id']) or {}
        if not s_.get('t') or key in faulty or it.get('isMissing'): continue  # never processed: the whole e-book task does it
        try:
            d_ = twin_due1092(lid, it, audio, by_title, links, journal, only)
            if not d_ or s_.get('tg') == d_: continue
            out = {}; ok = twin_step(lid, it, audio, by_title, links, journal, dry, st, out); bad = 0
        except Exception as e: bad += 1; logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': not brought in line with its audiobook ({type(e).__name__}: {e}) - again next run"); continue
        n += bool(ok)
        if dry or A.DRY_RUN or A.BR.held(key, TWIN_SOURCE) or out.get('asked') and not ok and not out.get('_undone'): continue
        s_['tg'] = d_
    if n: st['twins1092'] = st.get('twins1092', 0) + n; logging.info(f"   📕 {n} e-books brought in line with their audiobook")
    return n


def twins_waiting1092(books, audio, by_title, state, faulty):
    """Nothing else is due: is there an e-book for twin_pass1092? With the real plans and year journal - without them a changed year alone was not seen, and a difference dealt with had another mark (all steps ran in every run)."""
    links, journal = plan_links(), load_year_journal()
    return any((s_ := state.get(it['id']) or {}).get('t') and f"{l_}_{it['id']}" not in faulty and not it.get('isMissing') and (d_ := twin_due1092(l_, it, audio, by_title, links, journal)) and s_.get('tg') != d_ for l_, it in books)


def audio_index1092(audio):
    """The audiobooks {path: (library, item)} by title and by folder, for the twin rules."""
    by_title = {}
    for alid, it in audio.values():
        m = it['media']['metadata']; by_title.setdefault((core_title(m.get('title')), surname((m.get('authorName') or '').split(',')[0])), []).append((alid, it))
        if fk_ := folder_key739(it.get('path')): by_title[('__folder__', fk_)] = (alid, it)
    return by_title


def genre_index1092(audio, books):
    """The audiobook library's genres (F752 / F755) and the authors' order per series (F1092)."""
    from collections import Counter
    from abs_series import genre_key as _gk752
    cnt_ = Counter(g for _, a_ in audio.values() for g in ((a_.get('media') or {}).get('metadata') or {}).get('genres') or [] if isinstance(g, str))
    _AUDIO_GENRE_NAMES755.clear()
    for g, _ in cnt_.most_common(): _AUDIO_GENRE_NAMES755.setdefault(_gk752(g), g)
    _AUDIO_GENRES752.clear(); _AUDIO_GENRES752.update(map(_gk752, cnt_)); orders1092([*audio.values(), *books])


def twins_now1092(mod, keys, state_file, dry):
    """F1092: a run for single books - the e-books of these audiobooks at once, by the same pass."""
    global A
    A = mod
    if A.recorder.RECORD_DIR or A.recorder.REPLAY_DIR: return {}  # recordings know nothing of these listings
    only = {k.partition('_')[2] for k in keys if k.partition('_')[0] in A.LIBRARY_IDS}; st, state = {}, A.rw_json(state_file) or {}
    if not only or not state: return st
    audio = {it['path']: (l_, it) for l_ in A.LIBRARY_IDS for it in items(l_)}; books = [(l_, it) for l_ in A.EBOOK_LIBRARY_IDS for it in items(l_)]
    by_title = audio_index1092(audio); _AUDIO_BY750.clear(); _AUDIO_BY750.update(by_title); index_hc833(audio.values()); genre_index1092(audio, books)
    old_ = {it['id'] for _, it in books if (it.get('updatedAt') or 0) <= (state.get(it['id']) or {}).get('t', 0)}
    if twin_pass1092(books, audio, by_title, plan_links(), load_year_journal(), state, set(A.rw_json(A.EBOOK_FAULTS_FILE) or {}), dry, st, only) and not dry and not A.DRY_RUN:
        for it in (i_ for l_ in A.EBOOK_LIBRARY_IDS for i_ in items(l_)):  # our own write makes no book due (F803)
            if it['id'] in old_ and (s_ := state.get(it['id']) or {}).get('t') and (it.get('updatedAt') or 0) > s_['t']: s_['t'] = int(it['updatedAt']) + 1000
    if not dry and not A.DRY_RUN: A.rw_json(state_file, state)
    return st


def twin_step(lid, it, audio, by_title, links, journal, dry, st, out=None):
    """Stage 1 for one e-book. -> True when something was written. out: 'asked' = abs_update was called, and what it says about it."""
    tw, how, akey = twin_of1092(lid, it, audio, by_title, links)
    if not tw: return False
    ait = tw[1]
    ebf, abf = full(it['id']), full(ait['id'])
    em, am = ebf['media']['metadata'], abf['media']['metadata']
    lang761_ = None
    if how == 'folder' and lang_of(em.get('language')) and lang_of(am.get('language')) and lang_of(em.get('language')) != lang_of(am.get('language')):
        # F761 ('The Burning Bridge' = German, 'Der Steppenwolf' = English): the book's own text decides which language field is wrong
        tl_ = text_language751(it['id'])
        if tl_ and lang_of(tl_) == lang_of(am.get('language')): lang761_ = tl_; em = dict(em, language=tl_)
    ok, why = same_book(MF.credited(A, em, am, akey), am)  # F925
    if not ok and how == 'hardcover' and not str(why).startswith('volume'): ok, why = True, 'the same Hardcover book'  # hc_twin834 has checked the rest
    if not ok and how == 'folder' and (ok2 := folder_twin_ok739(em, am))[0]: ok, why = ok2  # the chain's folder is the proof
    if not ok and how == 'folder' and 'volume number' in str(ok2[1]):
        # F739b (chain 2026-12-21: 'Melody of Mana 5' in the folder of #1 IS volume 1 - the title came from an old ABS match, not the
        # file): the file's own OPF title decides
        o_ = parse_opf731(read_opf731(it['id'])) or {}; ot_ = o_.get('title') or ''
        if ot_ and (ok3 := folder_twin_ok739(dict(em, title=ot_, series=o_.get('series') or [], language=o_.get('language') or em.get('language')), am))[0]: ok, why = True, f"{ok3[1]} (the file's own title '{ot_[:40]}')"
    if not ok and how == 'folder':
        ok4, w4 = folder_twin761(em, am, (folder_ref733(it) or ('',))[0])
        if ok4: ok, why = True, w4
    if not ok:
        logging.info(f"   📕 '{em.get('title')}': audiobook '{am.get('title')}' is not the same book ({why}) - nothing taken")
        review758(f"{lid}_{it['id']}", 'twin', f"the audiobook '{am.get('title')}' (same folder / title) is not the same book: {why}", em.get('title')); return False
    review758(f"{lid}_{it['id']}", 'twin', None)
    up, notes = twin_up1092(lid, {**it, 'media': ebf['media']}, em, am, akey, journal, abf, lang761_)
    if not up: return False
    logging.info(f"   📕 '{em.get('title')}': from the audiobook ({how}): {', '.join(sorted(up))}" + (f" ({'; '.join(notes)})" if notes else ''))
    st['twin'] = st.get('twin', 0) + 1
    if out is not None: out['asked'] = True
    return bool(A.abs_update(it['id'], f"{lid}_{it['id']}", em.get('title'), up, em, TWIN_SOURCE, **({'written': out} if out is not None else {}))) and not dry


_PATH766 = {}  # item id -> folder of the listed e-books (run_task)


def recorded1404(key, path=None):
    """F1404 ('Ascension', The Godling Chronicles 8: Open Library's 2024 of another book over the file's 2021 at the first run; the audiobook came out in June 2021): a book is not first published after somebody has
    recorded it. key: an e-book. -> the year in which Audible brought out the recording in its folder (the product proven for that audiobook) - or the audiobook's own year when that is later: then Audible's date is wrong
    ('Der Augensammler': 2009, the book is from 2010) -, or None"""
    l_, _, i_ = str(key or '').partition('_')
    if A is None or not i_ or l_ in A.LIBRARY_IDS or not (p_ := path or _PATH766.get(i_)) or not (tw := _AUDIO_BY750.get(('__folder__', folder_key739(p_)))): return None
    s_ = A.SOURCE_STATE.get(f"{tw[0]}_{tw[1]['id']}") or {}; y_ = str((s_.get('aud') or {}).get('release') or '')[:4]
    if (s_.get('audible') or {}).get('st') != 'found' or not y_.isdigit() or int(y_) <= 1900: return None
    o_ = str(((tw[1].get('media') or {}).get('metadata') or {}).get('publishedYear') or ''); return max(int(y_), int(o_) if o_.isdigit() else 0, _SCRIPT1580.get(f"{tw[0]}_{tw[1]['id']}", 0))


_SCRIPT1580 = {}  # F1580: audiobook key -> year in which the script of an original audio drama came out as a book, decided in this run (from the next one on the audiobook has that year itself)


def twin_year766(em, path):
    """F766 (user 2026-12-21: take a year from the audiobook 'nur wenn es sicher das Buch-Release-Jahr ist und nicht das des Hörbuchs'): the
    first publication PROVEN for the audiobook twin - the stored answers of its own year search (Wikidata's first publication, or Hardcover
    and Open Library naming the same year) through the same decision, never the audiobook's displayed year. 2,764 e-books waited for the
    same slow lookups. -> (year, source, why) or (None, None, '')."""
    tw = _AUDIO_BY750.get(('__folder__', folder_key739(path)))
    if not tw: return None, None, ''
    akey = f"{tw[0]}_{tw[1]['id']}"; am = (tw[1].get('media') or {}).get('metadata') or {}; e_ = A.YS.cached(akey)
    if 'wd' not in e_ and 'ol' not in e_: return None, None, ''
    e_ = A.YS.vol840(e_)  # F840: like the audiobook's own step, else the series' first year came back through its e-book
    ab = {'title': am.get('title'), 'subtitle': am.get('subtitle'), 'language': am.get('language'), 'authors': [{'name': a} for a in author_list732(am.get('authorName'))],
          'series': [{'name': n_, 'sequence': q_} for n_, q_ in A.split_series_name(am.get('seriesName'), lib_series_names732(tw[0]))] if am.get('seriesName') else []}
    if not (same_book(em, ab)[0] or folder_twin761(em, ab, (folder_ref733({'path': path}) or ('',))[0])[0]): return None, None, ''
    cmp_ = ((A.RESULTS.get(akey) or {}).get('compare') or {}).get('Jahr') or []
    ay_ = int(cmp_[1]) if len(cmp_) > 1 and str(cmp_[1] or '').isdigit() else None
    h_ = A.HC_CACHE.get(akey) or {}
    y_, src_, why_ = A.YS.decide(e_.get('wd'), A.hc_own_year828({'year': h_.get('y'), 'year_raw': h_.get('yr')}, ay_, A.is_light_novel(am.get('genres') or [])), e_.get('ol'), ay_,
                                eds=A.eds840(akey, am.get('title'), am.get('genres'), am.get('language')), cur=em.get('publishedYear'))
    return (str(y_), src_, why_) if y_ and src_ in ('year_wikidata', 'year_hc_ol', 'year_hc_ed840') else (None, None, '')


def first_year828(eys):
    """F828 (measured 2026-12-22 against Wikidata, 763 books from 2005 on): the EARLIEST edition year of Hardcover is right in 89 % only - one
    edition with a placeholder date is enough (Empire of the Vampire 2020, Illuminae 2013, City of Miracles 2016). Carried by 3+ editions and
    30 %+ of them it is right in 97 %. ONE lone edition before such a strong year is a wrong date (92 % right with the strong year). Anything
    else is unclear -> None. Under 3 editions (self-published books, mostly one edition) nothing can be compared: the earliest."""
    e = sorted(int(x) for x in eys or [] if str(x).isdigit() and 1400 < int(x) <= time.localtime().tm_year)  # an announced edition says nothing about a book that is here
    if len(e) < 3: return e[0] if e else None
    strong = lambda y: e.count(y) >= max(3, 0.3 * len(e))
    if strong(e[0]) or len(set(e)) == 1: return e[0]
    return e[1] if strong(e[1]) and e[1] != e[0] else None


def hc_year767(hc, em):
    """Hardcover's year after all of the audiobook library's checks (first / majority edition, plausible, language) for a book first
    published 2005 or later: such books have no Wikidata entry (LitRPG, light novels ...) and Hardcover is the trusted source (user
    2026-12-15). Older books wait for Wikidata: Hardcover often dates them by a reprint. -> 'YYYY' or None."""
    if not hc or not hc.get('year'): return None
    ln = A.is_light_novel(em.get('genres') or [])
    if not ln:  # F828
        if any('translat' in str((c or {}).get('contribution') or '').lower() for c in hc.get('contributions') or [] if isinstance(c, dict)): return None  # the original is older
        if len(hc.get('edition_years') or []) >= 3:
            if not (f_ := first_year828(hc['edition_years'])): return None
            e0_ = min(int(x) for x in hc['edition_years'] if int(x) > 1400)
            hc = dict(hc, year=f_, year_raw=e0_ if e0_ < f_ else None, edition_years=[x for x in hc['edition_years'] if int(x) >= f_])
    y_ = A.hc_fill_year(hc, None, True, ln, A.map_language(em.get('language')) or 'English')
    eys = hc.get('edition_years') or []
    if not y_ or int(y_) < 2005 or not eys or (not ln and min(eys) < int(y_)): return None  # an earlier edition: unclear, Wikidata decides
    if not ln and int(y_) not in {int(e_) for e_ in eys} and str(em.get('publishedYear') or '').strip() in {str(e_) for e_ in eys}: return None  # F1573 ('Prophecy of the End' 2026 -> 2025): its only edition is of the year the book has, none is of Hardcover's own
    if ln:  # F827 review: the Japanese / Korean original counts - never later than the year it has (F131, as for the audiobooks), an empty one only from an original edition
        cur_ = str(em.get('publishedYear') or '').strip()
        if cur_.isdigit() and int(cur_) > 1400:
            if int(y_) > int(cur_): return None
        elif not (hc.get('id') and A.hc_year_langs828(hc['id'], y_) or set()) & A.ASIAN_ORIGINAL_LANGS: return None
    return str(y_)


def hc_year827(key, em, ask=True):
    """F827 (count 2026-12-22: 141 of 213 e-books without a year have one in the stored Hardcover entry - Revival, Gravesong): the sweep over the
    waiting books had no Hardcover answer in hand and never looked at the stored one ('y' + the editions' years 'ey') -> the same strict rule
    (hc_year767). Broken edition years (8, 18, 1890 in a list of 2015) are left out below 1400 only. English books: the language check of a translation needs the full answer. ask=False: only whether there is a candidate (no request)."""
    h = A.HC_CACHE.get(key) or {}; eys = sorted(int(e) for e in h.get('ey') or [] if str(e).isdigit() and int(e) > 1400)
    if not h.get('id') or not eys or lang_of(em.get('language')) != 'english': return None
    y = int(h['y']) if str(h.get('y') or '').isdigit() else 0
    f_ = first_year828(eys); ln = A.is_light_novel(em.get('genres') or [])
    if ln: y = min(y if y > 1400 else 9999, eys[0])
    if not ask: return str(f_) if f_ and f_ >= 2005 and (y in (eys[0], f_) or y < 1400) else None
    if (b_ := A.HC_PREFETCH.get(h['id'])) is None: A.HC_STATE['no_answer828'] = A.HC_STATE.get('no_answer828', 0) + 1; return None  # who translated it is not known
    return hc_year767({'id': h['id'], 'contributions': b_.get('contributions') or [], 'year': y if y > 1400 else eys[0], 'edition_years': eys}, em)


_AUDIO_HC833 = {}  # Hardcover id -> metadata of the one English audiobook with it (run_task)


_AUDIO_ITEM834 = {}  # Hardcover id -> (library id, item) of the ONLY audiobook with it, any language (run_task)


def index_hc833(pairs):
    """(library id, item) of the audiobooks -> _AUDIO_HC833. Two recordings of one Hardcover book with two years: nothing sure, left out."""
    _AUDIO_HC833.clear(); _AUDIO_ITEM834.clear(); two_, n_ = set(), {}
    for l_, a_ in pairs:
        am_, h_ = (a_.get('media') or {}).get('metadata') or {}, str((A.HC_CACHE.get(f"{l_}_{a_['id']}") or {}).get('id') or '')
        if (A.HC_CACHE.get(f"{l_}_{a_['id']}") or {}).get('eb'): continue  # F1095
        if h_: _AUDIO_ITEM834[h_] = (l_, a_); n_[h_] = n_.get(h_, 0) + 1
        if not h_ or lang_of(am_.get('language')) != 'english': continue
        if h_ in _AUDIO_HC833 and _AUDIO_HC833[h_].get('publishedYear') != am_.get('publishedYear'): two_.add(h_)
        _AUDIO_HC833[h_] = am_
    for h_ in two_: _AUDIO_HC833.pop(h_, None)
    for h_ in n_:
        if n_[h_] > 1: _AUDIO_ITEM834.pop(h_, None)


def twin_hc_year833(key, em, hc=None, ask=True):
    """F833 (comparison 2026-12-22: 419 e-books show another year than the audiobook of the SAME Hardcover book, mostly a reprint's - Gone With the
    Wind 2008, A Distant Mirror 2011): the audiobook's year when it is also Hardcover's strong first year (3+ editions, 30 %+: first_year828).
    Measured against Wikidata: 1071 of 1106 the same (half of the rest is Wikidata's error); with a weaker Hardcover year only 76 % - not taken.
    English books only, no light novel, no translation (the original is older); a book Wikidata knows is Wikidata's. ask=False: candidate only."""
    if lang_of(em.get('language')) != 'english' or A.is_light_novel(em.get('genres') or []): return None
    h = A.HC_CACHE.get(key) or {}; hid = str((hc or {}).get('id') or h.get('id') or ''); a = _AUDIO_HC833.get(hid)
    if not hid or not a or not same_volume767(em.get('title'), a.get('title')): return None
    eys = [int(e) for e in ((hc or {}).get('edition_years') or h.get('ey') or []) if str(e).isdigit() and int(e) > 1400]
    f_ = first_year828(eys)
    if not f_ or eys.count(f_) < max(3, 0.3 * len(eys)) or str(a.get('publishedYear') or '').strip() != str(f_): return None
    ys_ = A.YS.cached(key)
    if any(x.get('y') for x in ys_.get('wd') or [] if isinstance(x, dict)): return None
    # review 2026-12-22, all three measured against Wikidata: Open Library names another year (14 of 26 wrong: 'Rise of Empire' 2010 for 2011); a second
    # strong year in Hardcover ('Cosmology' 1995 / 2001: two books in one entry, 'Flowers for Algernon' 1959 story / 1966 novel); the book's own year is
    # one later (14 % wrong, mostly a pre-release date or the RECORDING's year: 'Horns' 2009, 'Tempest Runner' 2021) or an earlier edition's ('The Pale Horseman' 2005)
    cur_ = int(em['publishedYear']) if str(em.get('publishedYear') or '').strip().isdigit() else 0
    if (ys_.get('ol') or {}).get('y') not in (None, f_) or any(eys.count(y) >= max(3, 0.3 * len(eys)) for y in set(eys) - {f_}) or cur_ == f_ + 1 or cur_ < f_ and cur_ in eys: return None
    if not ask: return str(f_)
    b_ = hc if hc else A.HC_PREFETCH.get(h.get('id'))
    if b_ is None: A.HC_STATE['no_answer828'] = A.HC_STATE.get('no_answer828', 0) + 1; return None  # who translated it is not known
    return None if any('translat' in str((c or {}).get('contribution') or '').lower() for c in b_.get('contributions') or [] if isinstance(c, dict)) else str(f_)


def framed_year1596(em, hc, oy=None):
    """F1596 for one e-book: only from 2005 on, like hc_year767 (older books wait for Wikidata), without a translator, no light novel, no compilation. -> (year, why) or None"""
    if not str(hc.get('year') or '').isdigit() or int(hc['year']) < 2005 or hc.get('compilation') or A.is_light_novel(em.get('genres') or []) or lang_of(em.get('language')) != 'english' \
            or any('translat' in str((c or {}).get('contribution') or '').lower() for c in hc.get('contributions') or [] if isinstance(c, dict)): return None
    lo, hi, all_, own = [], [], [], core_title(em.get('title'))
    for s in em.get('series') or []:
        q = num(s.get('sequence'))
        if not re.fullmatch(r'\d+', q or ''): continue
        v = {n: ys for n, x in (_YEARS1596.get((str(s.get('name')).lower(), 'english')) or {}).items() if (ys := [y for t, y in x if t != own])}; all_ += [y for ys in v.values() for y in ys]
        if a := [n for n in v if n < int(q)]: lo.append(max(v[max(a)]))
        if b := [n for n in v if n > int(q)]: hi.append(min(v[min(b)]))
    return FK.framed1596(int(hc['year']), hc.get('edition_years'), hc.get('edition_days'), max(lo, default=None), min(hi, default=None), min(all_, default=None), oy)


def year_pick766(key, em, path, hc=None):
    """The choice of year_step766 alone -> (year or None, source, why)."""
    y_, src_, why_ = twin_year766(em, path)
    if o_ := A.origin_year851(key, em.get('title'), em.get('publishedYear')): y_, src_, why_ = o_, 'year_origin851', "the original's volume"  # F851
    elif i_ := A.imprint_year1107(key, em.get('title'), em.get('publishedYear')): y_, src_, why_ = i_, 'year_imprint1107', 'the imprint'  # F1107: before F1106 and all sources
    em0_ = {**em, 'publishedYear': ''} if A.imprint_open1230(key, em.get('publishedYear')) else em  # F1230
    if not y_ and (y_ := hc_year767(hc, em0_)): src_, why_ = 'year_hc767', f"Hardcover's first year {y_}, no earlier edition"
    if not y_ and not hc and not str(em0_.get('publishedYear') or '').strip() and (y_ := hc_year827(key, em0_)): src_, why_ = 'year_hc767', f"Hardcover's first year {y_}, no earlier edition"
    if not y_ and (not hc or 'wd' in A.YS.cached(key)) and (y_ := twin_hc_year833(key, em0_, hc)):  # full step: Wikidata is asked first (year690)
        src_, why_ = 'year_hc767', f"{y_} = the audiobook's year and most of Hardcover's first editions"
    cur_ = str(em.get('publishedYear') or '').strip()
    if not y_ and hc and (not cur_ or not re.fullmatch(r'1[4-9]\d\d|20\d\d', cur_)) and (r_ := framed_year1596(em, hc, ((A.YS.cached(key) or {}).get('ol') or {}).get('y'))): y_, src_, why_ = str(r_[0]), 'year_hc767', r_[1]  # F1596
    return y_, src_, why_


def year_step766(iid, key, em, tags, path, hc=None):
    """-> True when the twin's proven first publication decided the year (written or already right)."""
    if 'lock_year' in tags or 'lock_publishedYear' in tags or 'publishedYear' in (A.MANUAL_FIELDS.get(key) or {}): return False
    y_, src_, why_ = year_pick766(key, em, path, hc); cur_ = str(em.get('publishedYear') or '').strip()
    if not y_: return False
    if src_ == 'year_hc767' and FK.omnibus_year1597(hc, y_, cur_, ((A.YS.cached(key) or {}).get('ol') or {}).get('y')): return True  # F1597
    if cur_ != y_:
        # F847: Hardcover's single edition does not raise the year again that its series put right
        if src_ == 'year_hc767' and cur_.isdigit() and int(y_) > int(cur_) and any(e_.get('source') == 'year_series847' and str(e_.get('new')) == cur_ for e_ in year_writes847(key)): return False
        if A.user_year666(key, cur_, False) or A.imprint_late1230(key, cur_, y_): return False
        if src_ == 'year_wikidata' and cur_.isdigit() and int(y_) == int(cur_) + 1 and (j_ := A.journal_last(key, 'publishedYear') or {}) and str(j_.get('source') or '').startswith('year_hc') and str(j_.get('new')) == cur_: return True  # F1106: also when the book is due
        if A.year_later1573(key, cur_, y_, src_, em): return True  # F1573: abs_update writes nothing
        if not A.guard867(key, {'publishedYear': y_}, em, em.get('title'), src_): return True  # review of F1270 ('Challenger' 2024): refused there = nothing is written; it stood in the log as done and in the entry the run goes on with
        if not A.abs_update(iid, key, em.get('title'), {'publishedYear': y_}, em, src_): return A.BR.held(key, src_)  # F922: held = decided, no other source writes over it
        logging.info(f"   📕 '{em.get('title')}': year '{cur_}' -> '{y_}' (first publication: {why_})"); em['publishedYear'] = y_
    return True


def file_author990(key, em, hc, it, tags=()):
    """F990 (import 2026-12-23 'Thunderbolt from Navarone', Guns of Navarone #4 by Sam Llewellyn, stood under Alistair MacLean, the folder of the series): Hardcover's book has our
    title (or our ISBN) and only other authors, and the file itself names one of THEM and none of ours - two sources against the folder. The file's name alone says nothing (a
    namesake: 'Eclipses', 'Entropy' have our author in the file too), Hardcover's alone neither. Never against you, a lock, or the audiobook of the same book. The file is read
    once (file_opf871), only for such a book. -> the authors in Hardcover's spelling and order, or None"""
    ours, ha = [x.get('name') for x in em.get('authors') or [] if x.get('name')], [a for a in (hc or {}).get('authors') or [] if a]; P = person_key871; O = {P(a) for a in ours}
    if not ours or not ha or O & {P(a) for a in ha} or {'lock_all', 'lock_metadata', 'lock_authors'} & set(tags) or 'authors' in (A.MANUAL_FIELDS.get(key) or {}): return None
    if _n759(em.get('title')) not in _hc_forms759(hc.get('title')) and not (hc.get('isbn_hit') and _words(em.get('title')) & _words(hc.get('title'))): return None
    if RE_FORMAT762.search(f"{hc.get('title')} {hc.get('subtitle') or ''}") or RE_YOURS990.match(src_ := str((A.journal_last(key, 'authors') or {}).get('source') or '')) or src_ == AN.SOURCE: return None  # F1351: the file still names the contributor
    tw = _same_twin({'title': em.get('title'), 'authorName': ', '.join(ours)}, _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, it.get('path'))[0]
    if tw and O & {P(a) for a in author_list732(((tw[1].get('media') or {}).get('metadata') or {}).get('authorName'))}: return None
    own = file_authors871(it) or []; F = {P(a) for a in own}
    if not own or O & F or not all(RE_PERSON871.fullmatch(a) for a in own) or not F <= {P(a) for a in ha}: return None
    new = [a for a in dict.fromkeys(ha) if P(a) in F]
    w_ = lambda L: {x for a in L for x in fold(a).split() if len(x) > 2}
    if w_(ours) & w_(new) or not all(RE_PERSON871.fullmatch(a) and re.search(r'[A-Za-z]', a) for a in ours): return None  # the same person written otherwise ('Motion Andrew', 'Hamuo' in another script), a handle ('JKSManga')
    return new if all(RE_PERSON871.fullmatch(a) for a in new) and not any(removed889(key, a) for a in new) else None


def series_ours990(em, hc, new):
    """F990 review: which of the two is right - the author or the FILE ('Eclipses' by another author under the same title is a wrong download, its folder is right)? Only the series tells: Hardcover's
    book stands in our series, with our number when both have one, and Hardcover gives another volume of it to OUR author ('Guns of Navarone' #1 is Alistair MacLean's, #4 is not). So a pen name never
    changes: 'Cormoran Strike' under J. K. Rowling has Robert Galbraith on every volume. At most one request (hc_books871, kept)."""
    P = person_key871; O, N = {P(a.get('name')) for a in em.get('authors') or [] if a.get('name')}, {P(a) for a in new}; su = {surname(a.get('name')) for a in em.get('authors') or []}; ids = set()
    for s in em.get('series') or []:
        if __import__('abs_series').umbrella_series692(s.get('name')) or not any(same_series859(n, s.get('name')) and (q is None or not s.get('sequence') or num(q) == num(s['sequence'])) for n, q in hc.get('series') or [] if n): continue
        ids |= {h for u, h, *_ in (_CTX759.get('sib') or {}).get(series_key732(s.get('name'))) or () if u in su and str(h).isdigit() and h != hc.get('id')}
    return any((x := {P(a) for a in b[1]}) & O and not x & N for b in (hc_books871(ids)[0].values() if ids else ()))


def folder_author1431(key, em, it, tags=()):
    """F1431 for a new e-book without a Hardcover book: its author is a person who shares nothing with the folder's -> the folder's author, when Hardcover has a book of exactly the folder's title by him and none by the file's.
    One request. A wrong file under the same title ('Eclipses') is meant too: only with the folder's author does ebook_content see that the text is by somebody else ('our author is nowhere in it') and order the right one. Another title: folder_mismatch. Never a finished book, a lock, a value of yours. -> name or None"""
    ref = folder_ref733(it); ours = [x.get('name') for x in em.get('authors') or [] if x.get('name')]; ser = [s.get('name') for s in em.get('series') or [] if s.get('name')]
    if not ref or not ours or not FR.fresh1382(it.get('addedAt')) or {'lock_all', 'lock_metadata', 'lock_authors'} & set(tags) or 'authors' in (A.MANUAL_FIELDS.get(key) or {}) or RE_YOURS990.match(str((A.journal_last(key, 'authors') or {}).get('source') or '')): return None
    f = FR.folder_person1430(ref[0], ref[1], ser)
    if not f or len(ours) != 1 or FR.akin1430(ours[0], f) or not FR.fits1431(em.get('title'), ref[1]) or removed889(key, f): return None  # several people in an anthology are its writers
    return f if FR.online1431(ours, f, ref[1], A.hc_hits1431(ref[1], f) or ()) else None


RE_YOURS990 = re.compile(r'manual|applied:|review|book_page|series_page|user|undo')


def author_due990(all_, state, faulty=()):
    """F990 on the stock: the books whose Hardcover book was refused for its author, once per title and author. -> [(library id, item)]"""
    rv = {**(A.rw_json(os.path.join(A.SCRIPT_DIR, RL.SETTLED_FILE), track=False) or {}), **(A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_review.json'), track=False) or {})}; out = []  # F1116
    for l_, it in all_:
        k = f"{l_}_{it['id']}"; s = state.get(it['id']) or {}; m = (it.get('media') or {}).get('metadata') or {}
        if ': author differs' in str((rv.get(f'{k}|hardcover') or {}).get('reason') or '') and s.get('t') and k not in faulty and s.get('a990') != (v := f"{m.get('title')}|{m.get('authorName')}"):
            s['a990'] = v; out.append((l_, it))
    return out


def year_waits1331(key, title, authors, errors=None):
    """F1331 (2026-12-24: one HTTP 429 of Wikidata ended the year step for all further e-books of the run, the edition's year stayed although the answer lay in the cache): does the year of this book
    wait for Wikidata? Not when an answer is kept (its own, or that of the same title and author, F815). Without one: when the sources are paused, the budget of the run is used up, or its own
    request failed (errors: how many the sources had before it) - that book was marked as done for 90 days; it is asked again in the next run over the library, five times at most in that case. YEAR_LOOKUPS_PER_RUN=0 = switched off: nothing waits."""
    if not A.YS.ENABLED or not A.YS.LOOKUPS_PER_RUN or not A.YS.surnames(authors) or not title or 'wd' in A.YS.lookup(key, A.year690_titles(title, title.split(':')[0].strip()), authors, live=False)[0]: return False
    return bool(A.YS._STATE.get('stopped')) or not A.YS.budget_left() or errors is not None and len(A.YS._STATE.get('errors') or ()) > errors and int(((_ASKED1230['s'] or {}).get(key.split('_', 1)[-1]) or {}).get('ypn') or 0) < 5


RE_SUB_CD1411 = re.compile(r'(?i)\babr\b|\bcds?\b|\bvol(?:ume|\.)?\s*(?:\w{1,5}|\d+)$')  # 'Physics of the Impossible': 'Cd/abr'

# F1411 review: advertising and edition lines the older checks let through; none of them is on any of the library's 1,989 subtitles ('The Complete Series' ... = a box, never one book)
RE_SUB_AD1411 = re.compile(r"(?i)^with (?:a |an )?new (?:after|fore)?(?:word|introduction|preface|epilogue|chapter|material)|^(?:fully |completely )?(?:revised|updated|expanded)(?:(?:,| and| &) (?:revised|updated|expanded))*(?: edition)?$|\blarge print\b|^as (?:seen|heard) on\b"
                           r"|\b(?:book|novel|read|memoir) of the (?:week|month|year|decade)\b|\bbook club(?: (?:pick|selection|choice|favou?rite))?\W*$|\b(?:book|novel|story|memoir) (?:behind|that inspired) the (?:hit|major|smash|award|netflix|hbo|bbc|oscar|film|movie|motion)"
                           r"|^(?:a )?summary (?:and|&) analysis|^(?:two|three|four|five|six) (?:books|novels) in one$|^the complete (?:trilogy|series|duology|quartet|collection|saga)$")


def hc_sub1411(hc, title, series, lang, authors=(), genres=(), desc='', path='', lid=''):
    """F1411 ('Longitude', 'The Emperor of All Maladies', 'Marie Antoinette', 'Homo Deus' without their subtitle): in its whole life this step never wrote a subtitle - hc_subtitle_fill666 wants the mark of the
    audiobook's cross-check (_cc_ok), which an e-book's match never carries, and it wants Hardcover's title to be ours, while Hardcover mostly keeps 'Longitude: The True Story of ...' in the title, too. hc is the
    accepted match here. The same checks as for a new audiobook (F416, F697); in fiction only what novel_line1411 knows. A genre line of the publisher ('A LitRPG Adventure', kept in the library) counts when it stands behind our title.
    Measured on the audiobooks with Audible's subtitle: non-fiction 220 the same, 27 another edition's wording; genre lines 241 the same, 7 another wording. -> subtitle or ''"""
    ht, hs = (re.sub(r'\s+', ' ', str((hc or {}).get(k) or '')).strip() for k in ('title', 'subtitle')); same = lambda a: A.normalize_title_text(a) == A.normalize_title_text(title or '') != ''
    s = [{'name': x.get('name'), 'sequence': x.get('sequence')} for x in series or [] if x.get('name')]
    out = A.hc_subtitle_fill666({**(hc or {}), '_cc_ok': True}, title, s, lang) or A.hc_title_tail(ht, title, s, lang)
    if out and (RE_SUB_CD1411.search(out) or RE_SUB_AD1411.search(out) or re.fullmatch(r'(?i)by\s+(.+)', out) and any(fold(a) == fold(out[3:]) for a in authors or []) or lang_of(lang) == 'german' and FR.english1401(out) or any(series_key732(x['name']) and series_key732(x['name']) in series_key732(out) for x in s) or not A.library_nonfiction1103(lid) and not FR.novel_line1411(out, [(x['name'], '') for x in s])): out = ''
    if out: return A.hc_sub_ok697(out, {'series': s, 'genres': list(genres or []), 'description': desc}, {'summary': desc}, lang, title, list(authors or []), path) or ''
    if lang_of(lang) != 'english': return ''
    for x in ([f'{title}: {hs}'] if hs and same(ht) else []) + ([ht] if ': ' in ht else []):
        if (g := FR.tagline1410(x, s)) and same(g[0]): return g[1]
    return ''


def worlds1591(lid, authors, lang='english'):
    """{series: (works, works with a number)} of the authors' books in the library, both editions; a franchise ('Star Wars') has its own rules."""
    out = {}
    for (n, la), (_, w) in _WORLD1591.items():
        if la != lang: continue  # the German books have their own names of a series
        ws = {t for a in authors or [] for t in w.get(surname(a), ())}
        if len(ws) >= 3 and not __import__('abs_series').umbrella_series692(n): out[n] = (len(ws), len({t for t in ws if t in _WORLD1591[n, la][0]}))
    return out


def hc_sub_fill1411(lid, key, hc, em, authors, path):
    """The subtitle of the accepted Hardcover book for an e-book without one, through all the checks (hc_step; F1660: from the kept record as well) -> subtitle or ''"""
    title = em.get('title') or ''
    hs = hc_sub1411(hc, title, em.get('series') or [], em.get('language'), authors, em.get('genres') or [], A.strip_rating_block(em.get('description')), path, lid)
    if not hs: return ''
    # F755: the subtitle rules of fields_step733 too (a value they would clear is never written)
    tr_ = title_rules755(title, [(s_.get('name'), s_.get('sequence')) for s_ in em.get('series') or [] if s_.get('name')], authors, em.get('language'), hs)[0]
    hs = '' if 'title' in tr_ else tr_.get('subtitle', hs)
    m8_ = {'title': title, 'language': em.get('language'), 'authorName': ', '.join(authors)}
    tw_ = _same_twin(m8_, _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, path)[0] or hc_twin834(key, m8_)  # the same audiobook as twin_step
    if hs and tw_ and lang_of(em.get('language')) in ('', lang_of(tw_[1]['media']['metadata'].get('language'))) and twin_no_sub835(hs, title, (tw_[1].get('media') or {}).get('metadata') or {}): hs = ''  # F835
    # F972: another book's subtitle (nothing in this book speaks for it), or one that was taken off this book before
    if hs and (d_ := A.strip_rating_block(em.get('description'))) and not MF.sub_backed(hs, d_, *(em.get('genres') or []), *(s_.get('name') for s_ in em.get('series') or []), MF.folder_tail(sys.modules[__name__], path)): hs = ''
    if hs and A.sub_dropped672(key, hs): hs = ''
    return hs if hs and not RE_AUDIO_SUB.search(hs) and not A.sub_repeats667(hs, title, em.get('series')) else ''


def hc_step(lid, iid, st):
    """Stage 2 for one e-book (fresh metadata). -> 'pending' when the year step waits for Wikidata, else None."""
    f_ = full(iid); em = f_['media']['metadata']; key = f"{lid}_{iid}"
    tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if 'lock_all' in tags: return None
    title = em.get('title') or ''; authors = [x.get('name') for x in em.get('authors') or [] if x.get('name')]
    clean_ = clean_search_title(title)
    targets = list(dict.fromkeys(t for t in (title, re.sub(r'\s*\([^)]*\)\s*$', '', title), clean_, title.split(':')[0].strip()) if t))
    _HCF760['failed'] = False
    had_ = (A.HC_CACHE.get(key) or {}).get('id')
    hc, ok, why = hc_match762(key, em, f_.get('path'), targets, clean_)
    if not ok and not _HCF760['failed'] and (na_ := folder_author1431(key, em, f_, tags)) and A.abs_update(iid, key, title, {'authors': [{'name': na_}]}, em, 'first_people1430'):
        logging.info(f"   📚 '{title}': authors {', '.join(authors)} -> {na_} (F1431: the folder's author, and so says Hardcover for this title)")
        st['people'] = st.get('people', 0) + 1; em = dict(em, authors=[{'name': na_}]); authors = [na_]; hc, ok, why = hc_match762(key, em, f_.get('path'), targets, clean_)
    if had_ and not (A.HC_CACHE.get(key) or {}).get('id'): _HC_POP760.add(key)  # F849: the lookup dropped the stored book
    if hc and not ok and not _HCF760['failed'] and (na_ := file_author990(key, em, hc, f_, tags)) and (h2_ := hc_book759(hc['id'])):  # F990; its full record: 1 request
        em2_ = dict(em, authors=[{'name': a} for a in na_]); ok2_, w2_ = hc_same_book(em2_, h2_)
        if not ok2_: ok2_, w2_ = fit762(em2_, h2_, na_)
        if not (ok2_ := ok2_ and series_ours990(em, h2_, na_)): why = f"{why}; the e-book file names {', '.join(na_)} too: the file or the author is wrong"
        if ok2_ and A.abs_update(iid, key, title, {'authors': em2_['authors']}, em, 'file_author990'):
            logging.info(f"   📚 '{title}': authors {', '.join(authors)} -> {', '.join(na_)} (the file and Hardcover's book of this title name them; the folder does not)")
            st['people'] = st.get('people', 0) + 1; em, authors, hc, ok, why = em2_, na_, h2_, True, w2_
    if not ok and not _HCF760['failed']:  # F758: no silent miss
        review758(key, 'hardcover', f"no sure Hardcover match ({('candidate ' + repr(str(hc.get('title'))[:60]) + ': ') if hc else ''}{why})", title)
    elif ok: review758(key, 'hardcover', None)
    if not hc: st['hc_none'] = st.get('hc_none', 0) + 1; return no_hc734(key, iid, em, tags, title, authors, st)
    if not ok:
        logging.info(f"   📕 '{title}': Hardcover '{hc.get('title')}' not taken ({why})")
        if (A.HC_CACHE.get(key) or {}).get('id') == hc.get('id'): A.HC_CACHE.pop(key, None); _HC_POP760.add(key)
        st['hc_rejected'] = st.get('hc_rejected', 0) + 1; return no_hc734(key, iid, em, tags, title, authors, st)
    st['hc_found'] = st.get('hc_found', 0) + 1
    if why.startswith(('F759', 'F762')): st['hc759'] = st.get('hc759', 0) + 1; logging.info(f"   📕 '{title}': Hardcover '{hc.get('title')}' taken ({why})")
    if hc.get('id'): A.HC_CACHE[key] = A.hc_cache_entry(key, hc)
    if len(authors) > 1 and roles_step783(iid, key, title, authors, tags, hc.get('contributions'), st):  # F783
        authors = real_authors783(authors, hc.get('contributions')) or authors; em['authors'] = [{'name': a} for a in authors]
    names_ = [y for x in authors for y in author_list732(x)]  # one name 'Aaron Allston, Michael A. Stackpole' in the file
    if len(names_) > 1 and not {'lock_authors', 'lock_metadata'} & tags and 'authors' not in (A.MANUAL_FIELDS.get(key) or {}) and not A.journal_last(key, 'authors') and core_title(hc.get('title')) == core_title(title) \
            and not _AUDIO_BY750.get(('__folder__', folder_key739(f_.get('path')))) and (na_ := FR.one_too_many1419(names_, [((c or {}).get('author') or {}).get('name') for c in hc.get('contributions') or [] if str((c or {}).get('contribution') or 'Author').strip().lower() in ('author', 'writer', 'co-author')],
                                                         (folder_ref733(f_) or ('',))[0], core_title(title), [x for s_ in em.get('series') or [] for x in _CO1419.get(series_key732(s_.get('name')), ())], person_key871)):  # F1419: only the file's own list
        if A.abs_update(iid, key, title, {'authors': [{'name': a} for a in na_]}, em, 'file_author1419'): logging.info(f"   📕 '{title}': authors {authors} -> {na_} (Hardcover's book names the others only)"); authors = na_; em['authors'] = [{'name': a} for a in na_]
    up = {}
    old = {k: v for k, v in A.parse_rating_block(em.get('description') or '').items() if k == 'Goodreads'}
    base = em.get('description') or ''
    # F755: an empty / unclean text is replaced by isbn_pub_step755 (desc_choice755: file, Hardcover, twin - whole clean texts only)
    nd = A.build_description(base, {'Hardcover': hc}, old, tidy=False)
    if 'lock_description' not in tags and nd and A.normalize_desc(nd) != A.normalize_desc(em.get('description') or ''): up['description'] = nd
    g = ebook_genres752(em.get('genres'))  # F752
    if not g and 'lock_genres' not in tags and (hg := ebook_genres752(hc_genres(hc.get('genre_votes')))): up['genres'] = hg
    # F755: the ISBN (and publisher) come from isbn_pub_step755 right after this step (e-book edition first, audio editions out)
    if not str(em.get('subtitle') or '').strip() and not ({'lock_subtitle', 'lock_title'} & tags):
        if hs := hc_sub_fill1411(lid, key, hc, em, authors, f_.get('path')): up['subtitle'] = hs
    if not {'lock_series', 'lock_metadata'} & tags and 'series' not in (A.MANUAL_FIELDS.get(key) or {}) and (wn_ := FK.named_world1591([hc.get('subtitle'), em.get('subtitle')], [(s_.get('name'),) for s_ in em.get('series') or []], worlds1591(lid, authors, lang_of(em.get('language'))))):  # F1591
        se_ = [{'name': s_.get('name'), 'sequence': s_.get('sequence')} for s_ in em.get('series') or [] if s_.get('name')] + [{'name': wn_, 'sequence': None}]
        if A.without_user_dropped_series(key, se_, em.get('series') or []) == se_ and not taken_off1161(key, series_key732(wn_)): up['series'] = se_
    if up:
        logging.info(f"   📕 '{title}': Hardcover '{hc.get('title')}': {', '.join(sorted(up))}")
        if A.abs_update(iid, key, title, up, em, HC_SOURCE2): st['written'] = st.get('written', 0) + 1
    if year_step766(iid, key, em, tags, f_.get('path'), hc): return None
    if (wait_ := 'lock_year' not in tags) and A.YS._STATE.get('stopped') and year_waits1331(key, title, authors): return 'pending'  # Wikidata blocks (429) and no kept answer: the year waits for a later run
    er_ = len(A.YS._STATE.get('errors') or ())
    A.year690(iid, key, title, dict(em), tags, A.year690_titles(title, title.split(':')[0].strip()), authors, None, hc.get('year'), True, contributions=hc.get('contributions') or [],
              hc_weak=A.hc_weak697(hc, em.get('language')))
    return 'pending' if wait_ and year_waits1331(key, title, authors, er_) else None


def hc_match759(key, em, path, targets, clean_):
    """The e-book's Hardcover book -> (hc or None, ok, why). Unchanged for a book with a cache entry (the search / cache, hc_same_book);
    F759 for a book without one: the sure twin's book first, then the search; when neither passes hc_same_book, the F759 overrides
    (hc_extra759) - the twin's book first, the search hit only when it is the twin's book or the twin's book failed every check."""
    title, authors = em.get('title') or '', [x.get('name') for x in em.get('authors') or [] if x.get('name')]
    cached_ = bool((A.HC_CACHE.get(key) or {}).get('id'))
    twin = twin_hc759(em, path) if authors and not cached_ else None
    if twin and str(twin['id']) in A.wrong849(key, [title], eb_series849(em)): twin = None  # F849
    th_, tw_why = (hc_book759(twin['id']) if twin else None), ''
    if th_ and (w_ := bad849(key, em, th_, path)): logging.info(f"   📕 '{title}': the audiobook twin's Hardcover book not taken ({w_})"); th_ = twin = None  # F849
    if th_:
        ok_, tw_why = hc_same_book(em, th_)
        if ok_ and omnibus759(em, th_): ok_, tw_why = False, 'omnibus / collection on one side only'
        if ok_ and (sp_ := split_twin759(th_['id'], em)): ok_, tw_why = False, f"another e-book '{sp_}' holds this Hardcover book (split edition)"
        if ok_: return th_, True, "F759: the audiobook twin's Hardcover book"
    hc, st_ = A.get_hardcover_data(key, targets, authors, None, em.get('isbn'), lang=lang_of(em.get('language')).capitalize() or None,
                                 abs_title=clean_ or title, ebook=True, own=(em.get('subtitle'), path))
    if st_ == 'blocked': _HCF760['failed'] = True
    why = 'not found'
    if hc:
        ok, why = hc_same_book(em, hc)
        if ok: return hc, True, why
    if cached_: return hc, False, why
    if th_ and 'split edition' not in tw_why and (not hc or hc.get('id') != th_.get('id')):
        ok2, w2 = hc_extra759(em, th_, tw_why, twin)
        if ok2 and (sp_ := split_twin759(th_['id'], em)): ok2, w2 = False, f"another e-book '{sp_}' holds this Hardcover book (split edition)"
        if ok2: return th_, True, f"F759: the audiobook twin's book ({w2})"
        if not hc: return th_, False, w2
        twin = None  # the twin's book failed every check: no counter-evidence against the search hit
    if hc:
        ok2, w2 = hc_extra759(em, hc, why, twin)
        if ok2 and (sp_ := split_twin759(hc['id'], em)): ok2, w2 = False, f"another e-book '{sp_}' holds this Hardcover book (split edition)"
        if ok2: return hc, True, f"F759: {w2}"
        why = w2
    return hc, False, why


# F762 (2026-12-21, the e-books F759 left without a match): Hardcover's own SHELVES instead of the word search - the series of a sibling volume
# that already has its Hardcover book, and the author's book list (one request each, kept for the run). Every book on them passes fit762:
#  - the author matches (a junk e-book author 'Dads' / 'Scourged (Retail)': the author folder's name; an entry with the author in another
#    script only counts on a sibling's series), no comic / summary / web serial, no foreign-language entry, no omnibus on one side only;
#  - 'Volume N' titles: the same series and exactly the same numbers ('Part 5 - ... Volume 12' = 'Ascendance of a Bookworm: Part 5 Volume 12');
#  - named titles: the same title (also behind the series name: 'Beastborne: Dunes of Midnight') and the same number; another number only
#    counts as another numbering scheme when no other book of the shelf has that title and the title is not the series name;
#  - translations: a book with the same number whose editions carry the e-book's title (edition_tie759).
RE_FORMAT762 = re.compile(r'(?i)\b(manga|comics?|graphic novel|coloring|colouring|summary|study guide|workbook|sparknotes|cliffsnotes|sampler|excerpt|web\s*(?:serial|novel)|'
                          r'dramatized|dramatised|screenplay|calendar|art of|artbook|companion|unofficial|box(?:ed)?\s*set|bundle)\b')
RE_LNLABEL762 = re.compile(r'(?i)\blight\s+novels?\b')
RE_VOLWORD762 = re.compile(r'(?i)\b(?:volume|vol|book|part|band|teil|buch|no|nr|light novel|novel|complete)\b\.?')
RE_SETTAIL762 = re.compile(r'(?i)\b(?:book|novel|volume|part|instal?lment|conclusion|novella|band|teil|roman|#)\b[^:]{0,60}?\b(?:trilogy|quartet)\b|'
                           r'\b(?:trilogy|quartet)\b\W{0,3}(?:book|volume|vol\.?|part|band|teil|#)?\s*(?:\d+|one|two|three|four)\b')
RE_STORIES762 = re.compile(r'(?i)\b(?:stor(?:y|ies)|tales|novellas?|essays|poems|erzählungen|geschichten)\b')
RE_SET762 = re.compile(r'(?i)\b(?:omnibus|box(?:ed)?\s*set|trilogy|quartet|saga|series|sammelband|gesamtausgabe|books|volumes|novels)\b|\d\s*(?:[-–&]|to|bis)\s*\d')
_SHELF762 = {}  # this run: ('s', series key) / ('a', author) -> [hc_result]
SHELF_FIELDS762 = "id title subtitle slug rating ratings_count compilation cached_featured_series contributions{ contribution author{ name } }"


def _omni762(title, subtitle, names, rng=False):
    """The omnibus text of one side, or '': '[Parts 1 to 10]' of ONE volume and 'Book 2 of the X Trilogy' / the series' own name are none."""
    t = str(title or '')
    if re.search(r'(?i)\bvol(?:ume)?\b\.?\s*\d', t): t = re.sub(r'(?i)[\[(]\s*(?:parts?|chapters?)\s*\d+\s*(?:to|[-–])\s*\d+\s*[\])]', ' ', t)
    if re.search(r'(?i)\bvol(?:ume)?\b\.?\s*\d+\s*\[complete\]', t): t = re.sub(r'(?i)\[complete\]', ' ', t)
    head, _, tail = t.partition(':')
    tail = f"{tail} {subtitle or ''}"
    for n in names:
        if n: tail = re.sub(re.escape(str(n)), ' ', tail, flags=re.I)
    tail = RE_SETTAIL762.sub(' ', tail)
    m = RE_OMNI759.search(f"{RE_SETTAIL762.sub(' ', head)} : {tail}")
    return (f"{head} : {tail}" if m else '') or ('range' if rng else '')


def _range762(x):
    m = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*', str(x or ''))
    return f"{num(m.group(1))}-{num(m.group(2))}" if m and float(m.group(1)) < float(m.group(2)) else ''


def series_names762(eb, hc=None):
    return [str(s.get('name')) for s in eb.get('series') or [] if s.get('name')] + [str(n) for n, _ in (hc or {}).get('series') or [] if n]


def _keys762(names): return {k for n in names for k in series_keys732(n) if len(k) >= 4}


def split_head762(t, keys):
    """'Beastborne: Dunes of Midnight' / 'Spice and Wolf, Vol. 17: Epilogue' -> ('Dunes of Midnight' / 'Epilogue', head) behind the series
    name; ('', '') when the title does not start with one."""
    t = RE_LN759.sub('', str(t or ''))
    for m in re.finditer(r'\s*:\s*|\s+[-–—]\s+|\s*--\s*|\.\s+(?=[A-ZÄÖÜ])', t):
        h, r = t[:m.start()], t[m.end():].strip()
        k = series_key732(re.sub(r'\d+', ' ', RE_VOLWORD762.sub(' ', h)))
        if r and len(k) >= 4 and k in keys: return r, h
    return '', ''


RE_TAIL762 = re.compile(r'(?i)\b(?:introduction|guide|history|biography|autobiography|life|stories|tales|essays|collection|(?:dark|epic|urban) fantasy)\b')


def _series_word762(x, keys): return series_key732(re.sub(r'\d+', ' ', RE_VOLWORD762.sub(' ', x))) in keys | {''}


def title_forms762(t, keys):
    """-> (forms of the whole title, {form of the part before ':' / ', or': the rest behind it}, forms behind / before the series name)."""
    t = RE_LN759.sub('', str(t or ''))
    t = re.sub(r'(?i)\s*\([^()]*\b(?:book|vol(?:ume)?|band|litrpg)\b[^()]*\).*$', '', t)
    t = re.sub(r'(?i)[,:]?\s*\(?\b(?:(?:fully |newly )?(?:revised|updated|expanded)(?: and (?:updated|expanded|revised))?|\d+(?:st|nd|rd|th) edition)\b.*$', '', t) or t  # 'Origins, Revised and Updated'
    full, heads, part = {_n759(t), _n759(clean_search_title(t))}, {}, set()
    for sep in (r'\s*:\s*', r',\s+or\s+'):
        p_ = re.split(sep, t, maxsplit=1)
        if len(p_) == 2 and p_[0].strip(): heads[_n759(p_[0])] = p_[1].strip()
    rest, h = split_head762(t, keys)
    for _ in range(3):
        if not rest: break
        part |= {_n759(rest), _n759(clean_search_title(rest))}
        r_ = re.split(r'\s*:\s*', rest, maxsplit=1)
        if len(r_) == 2 and tagline762(r_[1], keys): part.add(_n759(r_[0]))
        rest, h = split_head762(rest, keys)
    for m in re.finditer(r'\s+[-–—]\s+|\s*:\s*|\s*,\s*', t):  # 'Duchess of Terra - The Duchy of Terra, Book 2'
        r = t[m.end():]
        if _series_word762(r, keys) and re.search(r'\d', r): part.add(_n759(t[:m.start()])); break
    bad = lambda x: len(x) < 4 or x.isdigit() or _series_word762(x, keys)
    full = {x for x in full if len(x) >= 3}
    return full, {k: v for k, v in heads.items() if len(k) >= 3 and k not in full}, {x for x in part if not bad(x)} - full


def tagline762(tail, keys):
    """The text behind ':' is a shop tagline / genre line / the series' own label, no other book's title."""
    return bool(RE_TAGLINE.search(str(tail or '')) or RE_TAIL762.search(str(tail or '')) or _series_word762(tail, keys))


def whole762(eb_title, eb_sub, hc_title, keys, hc_series=()):
    """Titles that are the same book's: full = full; full = the other's part before ':' when what follows there is no other volume's title
    ('Space Team' / 'Space Team: The Search for Splurt' and 'The Lost Fleet: Beyond the Frontier: Steadfast' / 'The Lost Fleet: Courageous'
    are different books: a series name in front of ':' proves nothing). -> the common forms."""
    ef, eh, _ = title_forms762(eb_title, keys); hf, hh, _ = title_forms762(hc_title, keys)
    for n in [str(n) for n in hc_series if n]:  # 'The Lost Fleet: Beyond the Frontier: Guardian' = Hardcover's series + title
        hf |= {_n759(f"{n}: {hc_title}"), _n759(f"{n.rsplit(':', 1)[-1]}: {hc_title}")}
    if eb_sub: ef = ef | {_n759(f"{eb_title}: {eb_sub}")}
    if len(_words(eb_title)) >= 2: ef = ef | {_n759(f"{n} and {eb_title}") for n in hc_series if n}  # 'The Cursed Child' = 'Harry Potter and the Cursed Child'
    out = ef & hf
    near = lambda a, b: bool(_words(a) and _words(b)) and (_words(a) <= _words(b) or _words(b) <= _words(a))
    for f in ef & set(hh):
        if not _series_word762(f, keys) or tagline762(hh[f], keys) or (eb_sub and near(eb_sub, hh[f])): out.add(f)
    for f in set(eh) & hf:
        if not _series_word762(f, keys) and tagline762(eh[f], keys): out.add(f)
    for f in set(eh) & set(hh):
        if near(eh[f], hh[f]) or (not _series_word762(f, keys) and tagline762(eh[f], keys) and tagline762(hh[f], keys)): out.add(f)
    return out


def vol_sig762(t, keys):
    """The numbers of a 'series + Volume N' title as a tuple, None when it has none ('Part 5 - Avatar of a Goddess Volume 12' -> (5, 12))."""
    t = re.sub(r'\[[^\]]*\]', ' ', RE_LN759.sub('', str(t or '')))
    f = fold(t)
    for n in sorted(keys, key=len, reverse=True):  # digits of the series name itself ('12 Miles Below')
        if re.search(r'\d', n): f = re.sub(r'\s*'.join(map(re.escape, n)), ' ', f)
    return tuple(int(x) for x in re.findall(r'\b\d{1,3}\b', f)) or None


def _positions762(hc): return {num(p) for _, p in hc.get('series') or [] if p is not None and re.fullmatch(r'\d+(?:\.\d+)?', str(p))}


def author_ok762(authors, hc, title):
    """The e-book's author is Hardcover's: match_author; an entry without authors takes its editions'; a short / long first name or one typo
    ('Steve' / 'Stephen Brusatte', 'Yameshita' / 'Yamashita') only under exactly the same title of two words or more."""
    ha = [a for a in hc.get('authors') or [] if a]
    ha += [n for c in hc.get('contributions') or [] if re.search(r'(?i)^\s*(?:editor|edited by|author|contributor)', str(c.get('contribution') or '')) and (n := (c.get('author') or {}).get('name')) and n not in ha]  # 'Heroic Hearts': Jim Butcher edits
    if not ha: ha = list(dict.fromkeys(hc.get('ed_authors') or []))
    if not ha and authors:  # an entry without any author in a Hardcover series the library has from this author ('Shadowed Souls' in 'The Dresden Files')
        surs = {surname(a) for a in authors}
        if any(u in surs for n, p in hc.get('series') or [] if n and p is not None for u, *_ in (_CTX759.get('sib') or {}).get(series_key732(n)) or ()): return True, []
    if not authors or not ha: return False, ha
    if A.match_author(authors, ', '.join(ha)): return True, ha
    if len(_words(title)) >= 2 and _n759(title) in _hc_forms759(hc.get('title')):
        for a in authors:
            for h in ha:
                fa, fh = fold(a).split(), fold(h).split()
                if len(fa) < 2 or len(fh) < 2: continue
                if fa[-1] == fh[-1] and fa[0][:3] == fh[0][:3] and len(fa[0]) > 2: return True, ha
                if fa[0] == fh[0] and difflib.SequenceMatcher(None, ' '.join(fa), ' '.join(fh)).ratio() >= 0.92: return True, ha
    return False, ha


RE_VOLTAIL762 = re.compile(r'(?i)^\s*(?:volume|vol\.?|book|part|band|teil|buch|no\.?|#)\s*(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|eins|zwei|drei|vier|fünf|[ivx]{1,4})\b')


def vol_tail762(eb, hc):
    """Hardcover's 'Dark Screams: Volume Two' for the e-book 'Dark Screams': the volume must be the e-book's number (without one: volume 1)."""
    N_ = {w: i + 1 for ws in ('one two three four five six seven eight nine ten', 'i ii iii iv v vi vii viii ix x', 'eins zwei drei vier fünf') for i, w in enumerate(ws.split())}
    ht, title = str(hc.get('title') or ''), str(eb.get('title') or '')
    tail = next((m for t in (*re.split(r'\s*[:,]\s*|\s+[-–]\s+', ht)[1:], hc.get('subtitle')) if (m := RE_VOLTAIL762.match(str(t or '')))), None)
    if not tail or any(RE_VOLTAIL762.match(t) for t in re.split(r'\s*[:,]\s*|\s+[-–]\s+', title)[1:]) or re.search(r'\d|\b[IVX]{1,4}$', title): return True
    w = tail.group(1).lower(); n = num(w) if w.isdigit() else str(N_.get(w, ''))
    es = {num(s.get('sequence')) for s in eb.get('series') or [] if s.get('sequence')}
    return n in (es or {'1'})


def fit762(eb, hc, authors, shelf=(), sibling=False, twin=None):
    """Is this Hardcover book the e-book? -> (ok, why). sibling: the book is on the Hardcover series of a matched sibling volume. twin:
    the sure audiobook twin holds this very Hardcover book (twin_hc759's dict)."""
    title = str(eb.get('title') or ''); ht = str(hc.get('title') or '')
    au_ok, ha = author_ok762(authors, hc, title)
    if not title or not ht: return False, 'no title'
    # an entry without author on the Hardcover series of a matched sibling ('Unfettered' beside 'Unfettered II'), the title exactly ours
    # - or the sure audiobook twin holds it ('Die Henkerstochter'), or a long title that names the e-book's series ('Die Henkerstochter und der Fluch der Pest')
    if not au_ok and not ha and _n759(title) in _hc_forms759(ht) and (sibling or twin or len(_words(title)) >= 3
            and any(_words(title) & {w for w in _words(str(s.get('name') or '').replace('-', ' ')) if len(w) >= 6} for s in eb.get('series') or [])): au_ok = True
    if not au_ok and not (sibling and ha and not any(re.search(r'[A-Za-z]', a) for a in ha)):
        # the e-book's own ISBN under the same title: Hardcover credits a pen name ('JKSManga' = 'Jack Sherwin')
        # - or title AND subtitle word for word, in the same series at the same number / by the author of a matched volume of the e-book's series
        ns_ = {num(p) for n, p in hc.get('series') or [] if n and p is not None and series_key732(n) in {series_key732(s.get('name')) for s in eb.get('series') or []}}
        # - or an entry credited to nobody (40 authors on its editions) with the same title, series and number: 'From a Certain Point of View' #1
        own_no_ = not hc.get('authors') and len(_words(title)) >= 2 and _n759(title) in _hc_forms759(ht) and any(s.get('sequence') and num(s['sequence']) in
            {num(p) for n, p in hc.get('series') or [] if n and p is not None and series_key732(n) == series_key732(s.get('name'))} for s in eb.get('series') or [])
        pen_ = ha and eb.get('subtitle') and _n759(f"{title}: {eb['subtitle']}") in (_n759(ht), _n759(f"{ht}: {hc.get('subtitle') or ''}")) and len(_words(title)) >= 2 \
            and (ns_ & {num(s.get('sequence')) for s in eb.get('series') or [] if s.get('sequence')} or {fold(h) for h in ha} & set(eb.get('pen762') or ()))
        if not pen_ and not own_no_ and not (hc.get('isbn_hit') and _n759(title) in _hc_forms759(ht) and len(_words(title)) >= 2): return False, 'author differs' if ha else 'the Hardcover entry has no author'
    names = series_names762(eb, hc); keys = _keys762(names)
    text = ' '.join([ht, str(hc.get('subtitle') or ''), *[str(n) for n, _ in hc.get('series') or [] if n]])
    if (m := RE_FORMAT762.search(text)) and not RE_FORMAT762.search(title) and not (RE_LNLABEL762.search(ht) and not RE_FORMAT762.search(ht)): return False, f"other format ('{m.group(0)}')"
    if omnibus759(eb, hc): return False, 'omnibus / collection on one side only'
    if ordinal_differs764(eb, hc): return False, "Hardcover's title counts another book (2nd / second ...)"
    if not twin and not hc.get('isbn_hit') and not vol_tail762(eb, hc): return False, "Hardcover's title names another volume"
    # (Hardcover's main entry under a foreign title - 'Løjtnant Hornblower', 71 ratings, #2: an edition with the e-book's title at the same
    # number goes on to the edition check)
    ed_same_ = any(_n759(t_) == _n759(title) for t_ in hc.get('eds') or []) and {num(s.get('sequence')) for s in eb.get('series') or [] if s.get('sequence')} & _positions762(hc)
    if not ed_same_ and A.hc_foreign697(ht, eb.get('language')) and lang_of(eb.get('language')) == 'english': return False, 'Hardcover entry is a foreign-language edition'
    es = {num(s.get('sequence')) for s in eb.get('series') or [] if re.fullmatch(r'\d+(?:\.\d+)?', str(s.get('sequence') or ''))}
    hp = _positions762(hc); same_no = bool(es & hp); clash = bool(es and hp and not es & hp)
    sg, hs = vol_sig762(title, keys), vol_sig762(ht, keys)
    ew, eh_, ep = title_forms762(title, keys); hw, hh_, hpt = title_forms762(ht, keys)
    if hc.get('subtitle') and series_key732(re.sub(r'\d+', ' ', RE_VOLWORD762.sub(' ', ht))) in keys:  # 'Mountain Man 4' + subtitle 'Well Fed'
        hpt |= {x for x in {_n759(hc['subtitle'])} if len(x) >= 4 and series_key732(x) not in keys}
    is_series = series_key732(re.sub(r'\d+', ' ', RE_VOLWORD762.sub(' ', title))) in keys
    # 'Volume N' titles
    words = lambda t: {w for w in fold(re.sub(r'\d+', ' ', RE_VOLWORD762.sub(' ', RE_LN759.sub('', t)))).split() if len(w) > 2}
    sw = set().union(*[words(n) for n in names]) if names else set()
    if sg and (is_series or re.search(r'(?i)\bvol(?:ume)?\b', title)):
        if clash and not (len(sg) > 1): return False, f"series number {sorted(es)} vs Hardcover {sorted(hp)}"
        in_ser = bool(sw and sw <= words(ht)) or bool(sibling and hp)
        rest_e, rest_h = words(title) - sw, words(ht) - sw
        if in_ser and hs == sg and (not rest_e or not rest_h or rest_e <= rest_h or rest_h <= rest_e): return True, f"the same series and volume {'.'.join(map(str, sg))}"
        if in_ser and not hs and same_no and len(sg) == 1 and num(sg[0]) in hp and not rest_e and not rest_h: return True, f"the same series, Hardcover position {num(sg[0])}"
        if hs != sg: return False, f"volume {sg} vs Hardcover {hs or sorted(hp)}"
    if hc.get('isbn_hit') and is_series and same_no and not sg: return True, "the e-book's ISBN and number, titled like its series"  # "The Dragon's Blade" #3 = 'The Last Guardian'
    whole_ = whole762(title, eb.get('subtitle'), ht, keys, [n for n, _ in hc.get('series') or []]); part_ = (ew & hpt) | (ep & hw) | (ep & hpt)
    if hc.get('isbn_hit') and not clash and not sg and len(_words(title)) >= 3 and _words(title) <= _words(ht): return True, "the e-book's ISBN, all words of the title"
    tn_ = {num(s.get('sequence')) for s in (twin or {}).get('series') or [] if s.get('sequence')}
    if twin and not part_ and ':' in title and len((tail_ := _n759(title.split(':', 1)[1])).split()) >= 2 and tail_ in hw: part_ = {tail_}  # 'Battlefront II: Inferno Squad'
    if twin and not part_ and ':' in ht and len((tail_ := _n759(ht.split(':', 1)[1])).split()) >= 2 and tail_ in ew: part_ = {tail_}  # 'Thrawn Ascendancy: Chaos Rising'
    if not whole_ and not part_ and same_no and not sg and not is_series:
        # exactly our title between Hardcover's colons or behind the series name, at our number of the SAME series ('Life Reset: Conquest' =
        # 'New Era Online' #5, 'Darkblade Savior' = 'Darkblade' #4, 'Guild Mage: Eld')
        sk_ = {series_key732(s.get('name')): num(s.get('sequence')) for s in eb.get('series') or [] if s.get('name') and s.get('sequence')}
        if any(n and p is not None and sk_.get(series_key732(n)) == num(p) for n, p in hc.get('series') or []):
            g_ = [x for x in re.split(r'\s*:\s*', ht) if x.strip()]
            for t_ in dict.fromkeys((title, re.sub(r'\s*:\s*\([^()]*\)\s*$', '', title))):  # 'EvP: (Environment vs. Player)'
                if len(_n759(t_)) >= 3 and (_n759(t_) in {_n759(' '.join(g_[i:j])) for i in range(1, len(g_)) for j in range(i + 1, len(g_) + 1)}
                                            or _n759(ht) in {_n759(f"{n} {t_}") for n in names}): part_ = {_n759(t_)}
    if not whole_ and not part_: return False, 'another title'
    if clash and _n759(title) in _hc_forms759(ht) and lang_of(eb.get('language')) == 'english' and not any(_keys762([n]) & _keys762(series_names762(eb)) for n, p in hc.get('series') or [] if n and p is not None):
        clash = False  # numbered in other series only ('Unfettered' #1 / 'The Riyria Chronicles' #2.4)
    if twin and not sg and not is_series and (not es or es <= tn_): return True, "the audiobook twin's book with the same title"
    if sg and hs and sg != hs and not same_no: return False, f"volume {sg} vs Hardcover {hs}"
    if is_series and es - {'1'} and not same_no: return False, 'the title is the series name, the number is not proved'
    if not clash:
        if whole_ and not (sg and not hs and not same_no and not any(any(c.isdigit() for c in x) for x in whole_)): return True, 'the same title and author'
        return (True, 'the same title behind the series name, the same number') if part_ and same_no else (False, 'the title fits only behind the series name, no number')
    hit = max(whole_ | part_, key=len)
    if is_series or sg or hs or (part_ and not whole_ and len(hit.split()) < 3): return False, f"series number {sorted(es)} vs Hardcover {sorted(hp)}"
    twins_ = [b for b in shelf if b.get('id') != hc.get('id') and author_ok762(authors, b, title)[0] and hit in set().union(*map(set, title_forms762(b.get('title'), keys))) and _positions762(b) - hp]
    if not shelf or twins_: return False, f"series number {sorted(es)} vs Hardcover {sorted(hp)}"
    return True, f"the only book of this title and author on Hardcover, numbered {sorted(hp)} there"


def shelf762(kind, value):
    """Hardcover's books of the series that hold the given sibling books / of the author -> [hc_result] (cached for the run; [] on failure)."""
    k_ = (kind, tuple(sorted(value)))
    if k_ in _SHELF762: return _SHELF762[k_]
    out = {}
    if kind == 't':  # value: titles and ISBNs of the e-book - every book with an edition of that title / ISBN
        isbns = [v for v in value if re.fullmatch(r'\d{12}[\dX]|\d{9}[\dX]', v)]; ti_ = [v for v in value if v not in isbns]
        w_ = [{'title': {'_in': ti_}}] + ([{'isbn_13': {'_in': isbns}}, {'isbn_10': {'_in': isbns}}] if isbns else [])
        d_ = hc_ask760(f"query($w:editions_bool_exp!){{ editions(where:$w, limit:100, order_by:{{users_count:desc}}){{ title isbn_13 isbn_10 contributions{{ contribution author{{ name }} }} book{{ {SHELF_FIELDS762} }} }} }}", {'w': {'_or': w_}})
        for e in (d_ or {}).get('editions') or []:
            b = e.get('book') or {}
            if not b.get('id'): continue
            r = out.setdefault(b['id'], dict(A.hc_result(b, 'title shelf'), eds=[], isbn_hit=False, ed_authors=[]))
            r['eds'].append(e.get('title') or '')
            r['isbn_hit'] = r['isbn_hit'] or bool({e.get('isbn_13'), e.get('isbn_10')} & set(isbns))
            r['ed_authors'] += [n for c in e.get('contributions') or [] if (n := (c.get('author') or {}).get('name')) and not re.search(r'(?i)illustr|translat|narrat|übersetz', str(c.get('contribution') or ''))]
    elif kind == 's':
        d_ = hc_ask760("query($i:[Int!]){ series(where:{book_series:{book_id:{_in:$i}}}, order_by:{books_count:asc}, limit:6){ id name book_series(limit:200, order_by:{position:asc}){ "
                       f"position book{{ {SHELF_FIELDS762} }} }} }} }}", {'i': sorted(value)})
        for s in (d_ or {}).get('series') or []:
            for bs in s.get('book_series') or []:
                b = bs.get('book') or {}
                if not b.get('id'): continue
                r = out.setdefault(b['id'], A.hc_result(b, 'series shelf'))
                pair = (re.sub(r'\s*\([^)]*\)\s*$', '', str(s.get('name') or '')), bs.get('position'))
                if bs.get('position') is not None and pair not in r['series']: r['series'].append(pair)
    else:
        d_ = hc_ask760(f"query($n:[String!]){{ books(where:{{contributions:{{author:{{name:{{_in:$n}}}}}}}}, order_by:{{ratings_count:desc}}, limit:500){{ {SHELF_FIELDS762} }} }}", {'n': sorted(value)})
        for b in (d_ or {}).get('books') or []:
            if b.get('id'): out[b['id']] = A.hc_result(b, 'author shelf')
    if d_ is None: return []  # no answer: asked again for the next book
    _SHELF762[k_] = list(out.values())
    return _SHELF762[k_]


def sib_index762(items_):
    """[(library id, item)] -> {series key: {(author surname, Hardcover id, number, language)}} of the books that have their Hardcover book."""
    out = {}
    for l_, it_ in items_:
        hid = (A.HC_CACHE.get(f"{l_}_{it_['id']}") or {}).get('id')
        m_ = (it_.get('media') or {}).get('metadata') or {}
        if not hid or not m_.get('seriesName') or (A.HC_CACHE.get(f"{l_}_{it_['id']}") or {}).get('eb'): continue  # F1095: the e-book itself is the witness
        surs = {surname(a) for a in author_list732(m_.get('authorName'))}
        for n_, q_ in A.split_series_name(m_.get('seriesName'), lib_series_names732(l_)):
            if n_ and q_: out.setdefault(series_key732(n_), set()).update((s_, hid, num(q_), lang_of(m_.get('language'))) for s_ in surs if s_)
    return out


def neighbours762(em, hc, surs, shelf):
    """A translation numbered differently ('Lichtbringer' #7 = 'The Burning White, Part 2' #5.2) is no half of a split book when the volume
    before it has ANOTHER Hardcover book with a lower place in the same Hardcover series, and the one after it (if any) one with a higher."""
    le, pos = lang_of(em.get('language')), {b['id']: {n: float(p) for n, p in b.get('series') or [] if p is not None and n} for b in shelf}
    here = {n: float(p) for n, p in hc.get('series') or [] if p is not None and n}
    for s in em.get('series') or []:
        q = num(s.get('sequence'))
        if not re.fullmatch(r'\d+', q): continue
        rows = [(int(n), h) for u, h, n, l in (_CTX759.get('sib') or {}).get(series_key732(s.get('name'))) or () if u in surs and l == le and re.fullmatch(r'\d+', n)]
        side = lambda k: [h for n, h in rows if n == int(q) + k]
        rel = lambda h, up: h != hc['id'] and any(n in here and (p > here[n] if up else p < here[n]) for n, p in pos.get(h, {}).items())
        later = [n for n, _ in rows if n > int(q)] or (_CTX759.get('last') or {}).get((series_key732(s.get('name')), le), 0) > int(q)
        if side(-1) and all(rel(h, False) for h in side(-1)) and (all(rel(h, True) for h in side(1)) if side(1) else not later): return True
    return False


def series_due1102(all_, state, faulty=()):
    """F1102 ('Die Henkerstochter und der Teufel von Bamberg' #5, '... das Spiel des Todes' #6): between762 finds a translation only when no volume of its series contradicts. Volume 9 held
    volume 2's Hardcover book until F849 dropped it - after the last search for 5 and 6, and an e-book without a match is not searched again. An unmatched translation whose matched
    neighbours (_CTX759 'sib') are others than at its searches so far (state 'nb', the last five: a neighbour that comes and goes asks for nothing twice), one before and one after it: once more. -> [(library id, item, what the neighbours are now)]"""
    out = []
    for l_, it in all_:
        k, m = f"{l_}_{it['id']}", (it.get('media') or {}).get('metadata') or {}; s_ = state.get(it['id']) or {}; le = lang_of(m.get('language'))
        if not s_.get('t') or k in faulty or (A.HC_CACHE.get(k) or {}).get('id') or le in ('', 'english') or not m.get('seriesName') or re.search(r'\d', str(m.get('title') or '')): continue
        surs = {surname(a) for a in author_list732(m.get('authorName'))}; sig = []
        for n, q in A.split_series_name(m['seriesName'], lib_series_names732(l_)):
            if not re.fullmatch(r'\d+', q := num(q)): continue
            rows = {(v, h) for u, h, v, l in (_CTX759.get('sib') or {}).get(series_key732(n)) or () if u in surs and l == le and re.fullmatch(r'\d+(?:\.\d+)?', v)}
            if any(float(v) < int(q) for v, _ in rows) and any(float(v) > int(q) for v, _ in rows): sig += [f'{v}:{h}' for v, h in sorted(rows, key=lambda x: (float(x[0]), x[1]))]
        if sig and (sig := '|'.join(sig)) not in (s_.get('nb') or ()): out.append((l_, it, sig))
    return out


def between762(em, shelf, sibs, surs):
    """A translation whose German title Hardcover does not know ('Die Henkerstochter und der Teufel von Bamberg' #5 = 'The Werewolf of Bamberg'):
    a volume BEFORE and one AFTER it in the library hold the Hardcover books of exactly their numbers in one Hardcover series and no volume
    of the series contradicts - then the numbering runs in step and the author's book at this number is the volume. -> book or None."""
    le, by = lang_of(em.get('language')), {b['id']: b for b in shelf}
    if le in ('', 'english') or re.search(r'\d', str(em.get('title') or '')): return None
    for s in em.get('series') or []:
        q = num(s.get('sequence'))
        if not re.fullmatch(r'\d+', q): continue
        rows = {(n, h) for u, h, n, l in (_CTX759.get('sib') or {}).get(series_key732(s.get('name'))) or () if u in surs and l == le and re.fullmatch(r'\d+(?:\.\d+)?', n)}
        for name in {n for _, h in rows for n, p in (by.get(h) or {}).get('series') or [] if n and p is not None}:
            at = lambda b: {num(p) for n, p in b.get('series') or [] if n == name and p is not None}
            known = [(n, at(by[h])) for n, h in rows if h in by and at(by[h])]
            if len(known) < 2 or any(n not in p for n, p in known) or not (any(float(n) < int(q) for n, _ in known) and any(float(n) > int(q) for n, _ in known)): continue
            c = [b for b in shelf if b['id'] in sibs and q in at(b) and not _range762(b.get('range')) and not omnibus759(em, b) and not RE_FORMAT762.search(f"{b.get('title')} {b.get('subtitle') or ''}")
                 and author_ok762([a.get('name') for a in em.get('authors') or []], b, '')[0] and not re.search(r'(?i)\bpart\s*\d|\bbook\s*\d', str(b.get('title')))]
            c.sort(key=lambda b: -(b.get('count') or 0))
            if c and (c[0].get('count') or 0) >= 3: return c[0]
    return None


def in_step762(em, shelf, sibs, surs):
    """The volume titled like its series under another count ('Black Rust' #2 after the prequel 'Black Virus' #1 = Hardcover's #1 after #0.5):
    Hardcover's series has ONE book of exactly this title, every other place of the series is held by a matched volume of the library, a
    volume before ours stands before it there and none contradicts the order. -> book or None."""
    by = {b['id']: b for b in shelf}; authors = [a.get('name') for a in em.get('authors') or []]
    for s in em.get('series') or []:
        q = num(s.get('sequence'))
        if not re.fullmatch(r'\d+', q) or series_key732(em.get('title')) != series_key732(s.get('name')): continue
        rows = {(float(n), h) for u, h, n, _ in (_CTX759.get('sib') or {}).get(series_key732(s.get('name'))) or () if u in surs and re.fullmatch(r'\d+(?:\.\d+)?', n)}
        if any(n == int(q) for n, _ in rows): continue
        for name in {n for _, h in rows for n, p in (by.get(h) or {}).get('series') or [] if n and p is not None}:
            at = lambda b: next((float(p) for n, p in b.get('series') or [] if n == name and p is not None), None)
            vols = [b for b in shelf if b['id'] in sibs and at(b) is not None]
            mine = [b for b in vols if _n759(b.get('title')) == _n759(em.get('title')) and author_ok762(authors, b, '')[0] and not omnibus759(em, b)]
            held = [(n, at(by[h])) for n, h in rows if h in by and at(by[h]) is not None]
            if not mine or len({at(b) for b in mine}) != 1 or any(h == b['id'] for b in mine for _, h in rows): continue
            pos = at(mine[0])
            if {at(b) for b in vols} - {pos} - {p for _, p in held}: continue  # a place nobody holds: it could be ours
            if any(n < int(q) for n, _ in held) and all((n < int(q)) == (p < pos) and p != pos for n, p in held): return max(mine, key=lambda b: b.get('count') or 0)
    return None


def last_index762(items_):
    """{(series key, language): highest whole number in the library}."""
    out = {}
    for l_, it_ in items_:
        m_ = (it_.get('media') or {}).get('metadata') or {}
        for n_, q_ in A.split_series_name(m_.get('seriesName'), lib_series_names732(l_)) if m_.get('seriesName') else []:
            if re.fullmatch(r'\d+(?:\.0)?', str(q_ or '')): k_ = (series_key732(n_), lang_of(m_.get('language'))); out[k_] = max(out.get(k_, 0), int(float(q_)))
    return out


def people762(em, path):
    """The e-book's authors, plus the author folder's name when none of them fits it ('Dads', 'Scourged (Retail)', 'jonas': file junk)."""
    au = [x.get('name') for x in em.get('authors') or [] if x.get('name')]
    ref = folder_ref733({'path': path})
    if ref and not re.search(r'(?i)^(?:various|unknown|anthology|diverse)', ref[0]) and not (au and A.match_author(au, ref[0])): au = au + [ref[0]]
    return au


def hc_match762(key, em, path, targets, clean_):
    """hc_match759, then the F762 shelves -> (hc or None, ok, why). A cached book that hc_same_book does not see (an F759 / F762 match) is
    looked up again like a book without one instead of being thrown away."""
    hc, ok, why = hc_match759(key, em, path, targets, clean_)
    if ok or _HCF760['failed']: return hc, ok, why
    old = A.HC_CACHE.get(key)
    if (old or {}).get('id'):
        A.HC_CACHE.pop(key, None)
        try:
            hc2, ok, why2 = hc_match759(key, em, path, targets, clean_)
            if ok:  # (a rated cached entry that fits stays: 'Fate of the Jedi: Vortex' beside the twin's unrated 'Vortex')
                if hc and hc.get('id') == old['id'] != hc2.get('id') and (hc.get('count') or 0) > (hc2.get('count') or 0) and fit762(em, hc, people762(em, path))[0]: return hc, True, 'F762: the cached book fits'
                return hc2, ok, why2
        finally: A.HC_CACHE[key] = old
        if _HCF760['failed']: return hc, False, why
        hc, why = hc2 or hc, why2
    authors = people762(em, path)
    if not authors: return hc, False, why
    if lang_of(em.get('language')) == 'english' and A.hc_foreign697(em.get('title'), 'English') and re.search(r'(?i)\b(?:der|die|das|und|des|dem)\b', str(em.get('title'))): em = dict(em, language='German')  # 'Eragon II - Der Auftrag des Ältesten'
    twin = twin_hc759(em, path)
    pool, sibs = {}, set()
    if hc and hc.get('id'): pool[hc['id']] = hc
    if twin and twin['id'] not in pool and (th_ := hc_book759(twin['id'])): pool[twin['id']] = th_
    if twin and twin['id'] in pool and ordinal_differs764(em, pool[twin['id']]): twin = None  # 'Mountain Man: 2nd Prequel' says nothing about 'Mountain Man Prequel'
    surs = {surname(a) for a in authors}
    ids = {h for s in em.get('series') or [] if s.get('name') and s.get('sequence') for u, h, _, _ in (_CTX759.get('sib') or {}).get(series_key732(s['name'])) or () if u in surs}
    for b in shelf762('s', sorted(ids)[:12]) if ids else []: sibs.add(b['id']); pool.setdefault(b['id'], b)
    by_ = shelf762('a', [v for a in authors[:3] + authors[3:][-1:] for v in name_forms762(a)])
    for b in by_: pool.setdefault(b['id'], b)
    ts_ = {v for t in dict.fromkeys([*targets, em.get('title'), (folder_ref733({'path': path}) or ('', ''))[1]]) if t and len(fold(t)) >= 3
           for v in (t, *([f"{t}: {em['subtitle']}"] if em.get('subtitle') and t == em.get('title') else []), t.replace("'", '’'), t.replace('’', "'"), t.replace(' - ', ': '), t.replace(' & ', ' and '), t.replace(' and ', ' & '), re.sub(r'\b0+(?=\d)', '', t))}
    for b in shelf762('t', [*ts_, *([i_] if (i_ := re.sub(r'[^0-9X]', '', str(em.get('isbn') or '').upper())) and len(i_) in (10, 13) else [])]):
        pool[b['id']] = dict(b, series=(pool.get(b['id']) or b)['series'])  # with its edition titles
    if _HCF760['failed']: return hc, False, why
    bad_ = {i_ for i_, b in pool.items() if bad849(key, em, b, path)}  # F849: another volume of the series
    pool = {i_: b for i_, b in pool.items() if i_ not in bad_}
    if twin and twin['id'] in bad_: twin = None
    if hc and hc.get('id') in bad_: hc = None
    shelf = list(pool.values())
    em = dict(em, pen762={fold(h) for i_ in ids if i_ in pool for h in pool[i_].get('authors') or []})  # the names Hardcover credits the matched volumes to
    hits, whys = [], {}
    # the folder's title when the e-book's carries more ('Forgotten Realms #12: Legacy of the Drow 1 - The Legacy' in '07 - The Legacy')
    ref_ = folder_ref733({'path': path}); ft_ = clean_title733(ref_[1]) if ref_ else ''
    em = dict(em, folder_title=(ref_[1] if ref_ else '').replace(' - ', ': ', 1)); ems = [em]
    PART_ = r'(?i)[,\s]*\b\d\s*(?:of|von)\s*\d\b\s*$'  # 'Stranger in a Strange Land, 1 of 2' (a tape edition's title on the whole novel, folder without it)
    if ft_ and _n759(ft_) != _n759(em.get('title')) and _words(ft_) and _words(ft_) <= _words(em.get('title')) and (not re.search(PART_, str(em.get('title'))) or _n759(re.sub(PART_, '', str(em['title']))) == _n759(ft_)): ems.append(dict(em, title=ft_))
    for em_ in ems:
        for b in shelf:
            ok_, w_ = fit762(em_, b, authors, shelf, b['id'] in sibs, twin if twin and b['id'] == twin['id'] else None)
            if ok_ or em_ is em: whys[b['id']] = w_
            if ok_ and not any(b is h_ for h_, _ in hits): hits.append((b, w_))
        # (an entry with neither author nor rating, titled like somebody's file, waits for the folder title: 'Forgotten Realms:Legend of Drizzt 26:...')
        if any(b.get('authors') or b.get('count') for b, _ in hits): break
    es = {num(s.get('sequence')) for s in em.get('series') or [] if re.fullmatch(r'\d+(?:\.\d+)?', str(s.get('sequence') or ''))}
    if not hits or twin and not any(b['id'] == twin['id'] for b, _ in hits):  # a translation: the same number (the twin's book also without one), an edition with the e-book's title
        near = [b for b in shelf if whys[b['id']] == 'another title' and ((es & _positions762(b)) or (twin and b['id'] == twin['id'] and not re.search(r'\d', str(em.get('title')))))]
        # (the twin's book may be numbered differently: 'Der Hobbit' #0.5 / #1 - edition_tie759 still refuses one half of a split translation)
        near += [b for b in shelf if b not in near and whys[b['id']] == 'another title' and any(edition_fits759(t_, em) for t_ in b.get('eds') or []) and not (es and _positions762(b))]
        near.sort(key=lambda b: (not (twin and b['id'] == twin['id']), b['id'] not in sibs, -(b.get('count') or 0)))
        for b in near[:3] if not hits else [b for b in near if b['id'] == twin['id']]:
            if (ed_ := edition_tie759(em, b)): hits.append((b, f"Hardcover edition '{ed_[:60]}'")); break
    if not hits and lang_of(em.get('language')) == 'german' and hc and hc.get('id') and es and _positions762(hc) and not es & _positions762(hc) and not (twin and twin['id'] != hc['id']) \
            and A.match_author(authors, ', '.join(hc.get('authors') or [])) and not omnibus759(em, hc) and not re.search(r'\d', str(em.get('title'))) and neighbours762(em, hc, surs, shelf) and (ed_ := edition_tie759(em, hc)):
        hits.append((hc, f"Hardcover edition '{ed_[:60]}', the volumes before and after are other books"))
    if not hits and not twin and (bt_ := between762(em, shelf, sibs, surs)): hits.append((bt_, 'the volumes before and after hold the same numbers of this Hardcover series'))
    if not hits and not twin and (st_ := in_step762(em, shelf, sibs, surs)): hits.append((st_, 'titled like the series, every other volume there is another book of the library'))
    if twin and hits and not any(b['id'] == twin['id'] for b, _ in hits):
        tb_ = pool.get(twin['id'])
        # (an entry of exactly this title and author stands: 'Die Nornenkönigin' beside the twin's whole 'To Green Angel Tower')
        # ('the only book ... numbered differently' against the twin: only for a translation - 'Mountain Man Prequel' #0 is not Hardcover's #0.4)
        if tb_: hits = [(b, w_) for b, w_ in hits if w_.startswith(('the same title and author', 'the same series', *(['the only book'] if lang_of(em.get('language')) == 'german' else []))) or _n759(tb_.get('title')) == _n759(b.get('title'))]
        if not hits: return tb_, False, 'the audiobook twin has another Hardcover book'
    for b, w_ in sorted(hits, key=lambda x: (not (twin and x[0]['id'] == twin['id']), not (x[0].get('authors') or x[0].get('count')), not es & _positions762(x[0]), -(x[0].get('count') or 0))):
        if (sp_ := split_twin759(b['id'], em)) and not (w_.startswith(('the same title and author', "the audiobook twin's book with the same title")) and _n759(sp_) not in _hc_forms759(b.get('title'))) \
                and not (_words(sp_) <= _words(b.get('title')) == _words(em.get('title')) and not re.search(r'\d', f"{b.get('title')} {sp_}")):  # two copies of one book: 'Prequel: Mountain Man, #5' + 'Mountain Man Prequel'
            why = f"another e-book '{sp_}' holds this Hardcover book (split edition)"; continue
        full_ = b if b.get('source') not in ('series shelf', 'author shelf', 'title shelf') else hc_book759(b['id'])
        if full_:
            for s in em.get('series') or []:
                if s.get('name') and s.get('sequence'):
                    k_ = series_key732(s['name']); _CTX759.setdefault('gained', set()).add(k_)
                    _CTX759.setdefault('sib', {}).setdefault(k_, set()).update((u, b['id'], num(s['sequence']), lang_of(em.get('language'))) for u in surs if u)
            return full_, True, f"F762: {w_}"
    if not hits and shelf:
        best = max(shelf, key=lambda b: (bool(es & _positions762(b)) and b['id'] in sibs, difflib.SequenceMatcher(None, _n759(em.get('title')), _n759(b.get('title'))).ratio()))
        ev_ = lambda k: sum(1 for b in shelf if b.get('source') == f"{k} shelf")
        proof_ = f"Hardcover's lists read: title{' + ISBN' if em.get('isbn') else ''} {ev_('title')}, series {len(sibs)}, author {len(by_)} books"
        if not hc and difflib.SequenceMatcher(None, _n759(em.get('title')), _n759(best.get('title'))).ratio() < 0.6: return None, False, f"not on Hardcover ({proof_}: none fits)"
        hc = hc or best; why = whys.get(hc['id'], why) if whys.get(hc['id']) != 'another title' else 'another title'
        why = f"{why} ({proof_})"
    return hc, False, why


def name_forms762(a):
    """Spellings Hardcover uses for initials: 'J.R.R. Tolkien' / 'J. R. R. Tolkien' / 'JRR Tolkien'."""
    a = re.sub(r'\s+', ' ', str(a or '')).strip()
    return sorted({x for x in (a, re.sub(r'\.(?=[A-Z]\b)', '. ', a), re.sub(r'(?<=\b[A-Z])\.\s+(?=[A-Z]\.)', '.', a), a.replace('.', '')) if x})


SNAP803 = 'ebook_snapshot.json'  # {item key: {'c': ctime, 's': size, 'p': path, 'm': metadata of the listing}}
_F803 = ('title', 'subtitle', 'authorName', 'seriesName', 'genres', 'description', 'language', 'isbn', 'asin', 'publisher', 'publishedYear')


def _plain803(f, v):
    """A field's value for the comparison (ABS re-writes '<br>' / '&' of a description on its own)."""
    if f == 'genres': return sorted(str(x) for x in v or [])
    s = str(v if v is not None else '')
    if f == 'seriesName': return s.strip().lower()  # F901: ABS finds a series without regard to capitals - another capital is no lost value
    return re.sub(r'\s+', ' ', __import__('html').unescape(re.sub(r'<[^>]+>', ' ', s))).strip() if f == 'description' else s.strip()


_API837 = {'authorName': 'authors', 'seriesName': 'series'}  # listing field -> field of the change journal / the ABS API
_BACK837 = {v: k for k, v in _API837.items()}


def _list837(f, v):
    """An 'authors' / 'series' value of the journal in the form of the ABS listing (A.listing_value folds the case)."""
    if isinstance(v, str) or not v: return v or ''
    return ', '.join(str(x.get('name')) + (f" #{x.get('sequence')}" if f == 'series' and x.get('sequence') not in (None, '') else '') for x in v if isinstance(x, dict) and x.get('name'))


def _locked837(f, tags):
    """The field (listing or API name) is locked by one of the book's (expanded) lock tags - the year's lock is called 'lock_year'."""
    f = _API837.get(f, f)
    return bool(({f'lock_{f}', 'lock_all'} | {'publishedYear': {'lock_year'}, 'subtitle': {'lock_title'}}.get(f, set())) & set(tags))


def _junk837(f, e, good):
    """The write only emptied junk of the file ('0101' as the year) that stood over the good value for a moment - no decision against the good value."""
    v = lambda x: _plain803(_BACK837.get(f, f), _list837(f, x) if f in ('authors', 'series') else x)
    return not e.get('new') and bool(e.get('old')) and e.get('source') != OPF_SOURCE731 and bool(good) and v(e['old']) != v(good)


def tool_values837(since, kept=None):
    """F837: {(item key, listing field): (value in the listing's form, value for the API)} - the tool's last real write of a field after the
    book's kept state was taken. since: {item key: ISO time}; kept: {item key: kept metadata}. Undone writes do not count."""
    out = {}
    if not since: return out
    undone, oldest = A._undone_ids(), min(since.values())
    old1040_ = oldest.encode()
    try: f = open(A.CHANGES_FILE, 'rb')
    except OSError: return out
    with f:
        for line in f:
            t_ = re.search(rb'"ts": "([^"]+)"', line)
            if not t_ or t_.group(1) < old1040_: continue
            try: e = json.loads(line.decode('utf-8', 'replace'))
            except ValueError: continue
            if not isinstance(e, dict) or e.get('dry_run') or e.get('ts', '') < since.get(e.get('key'), '~'): continue
            f_ = _BACK837.get(e.get('field'), e.get('field'))
            if f_ not in _F803 or f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}" in undone: continue
            if 'undo' in str(e.get('source') or ''): out.pop((e['key'], f_), None); continue
            if _junk837(e['field'], e, out[(e['key'], f_)][0] if (e['key'], f_) in out else ((kept or {}).get(e['key']) or {}).get(f_)): continue
            v = e.get('new')
            out[(e['key'], f_)] = (_list837(e['field'], v) if f_ in _API837 else v, v)
    return out


def snapshot803(lid, its, state, dry, st, restore=True):
    """F803 (night to 2026-12-22): the Unraid mover moved 681 e-books from the cache to the array; ABS took the moved files for changed ones and
    read their metadata again - language 'eng', the file's genres / year / title over the cleaned values, 471 books at once. The state of every
    e-book is kept after each run; same path and same size but another ctime = the same file, only moved: the kept values are written back and
    the book is not due again (no Hardcover request). A file of another size is a new file: nothing is restored.
    F837 (2026-12-22: 802 files moved WHILE a run worked; the next run wrote the state from before that run over its results - 131 good values of
    genres, authors, series, years lost): what the tool itself wrote after the kept state always counts more than the kept state."""
    f_ = os.path.join(A.SCRIPT_DIR, SNAP803); snap = A.rw_json(f_, track=False) or {}; n = 0
    if not isinstance(snap, dict): snap = {}
    now_ = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(time.time() - 60))  # the listing was read a little earlier
    gone_ = lambda it, o: o and o.get('p') == it.get('path') and o.get('s') == it.get('size') and o.get('c') != it.get('ctimeMs')
    moved_ = {k: o for it in its for k in [f"{lid}_{it['id']}"] for o in [snap.get(k)] if gone_(it, o)} if restore else {}
    own = tool_values837({k: o.get('t') or '' for k, o in moved_.items()}, {k: o.get('m') or {} for k, o in moved_.items()})
    for it in its:
        key = f"{lid}_{it['id']}"; m = (it.get('media') or {}).get('metadata') or {}; old = snap.get(key)
        cur = {f: m.get(f) for f in _F803}
        if gone_(it, old):
            if not restore: continue  # moved while the run was working: the next run's start writes it back
            keep = {f: v for f, v in (old.get('m') or {}).items() if f in _F803}; api = {}
            tags_ = __import__('abs_series').expand_locks({t.strip() for t in (it.get('media') or {}).get('tags') or [] if isinstance(t, str)})
            for f in _F803:
                if (key, f) not in own: continue
                if _locked837(f, tags_): keep.pop(f, None); continue  # locked after the tool's write: what stands there is your value
                lv, av = own[(key, f)]
                if old.get('t'): keep[f] = lv; api[f] = av
                elif _plain803(f, lv) == _plain803(f, cur.get(f)): keep.pop(f, None)  # a state without its time (before F837): only never over the tool's value
            if keep.get('seriesName'):  # F901 ('The Fall', 2026-12-22 12:03): the kept state names the series as before its object was renamed - the rename is no write on the book
                now_s = own_names869(lid, A.split_series_name(keep['seriesName'], (lib_series_names732(lid) or set()) | {n.lower() for n in A.SERIES_ALIASES.get(lid) or {}}))
                keep['seriesName'] = _list837('series', [{'name': n_, 'sequence': q_} for n_, q_ in now_s])
                if 'seriesName' in api: api['seriesName'] = [{'name': n_, 'sequence': q_ or None} for n_, q_ in now_s]
            want = {f: v for f, v in keep.items() if _plain803(f, v) != _plain803(f, cur.get(f))}
            if want:
                up = {f: v if v is not None else ([] if f == 'genres' else '') for f, v in want.items() if f not in ('authorName', 'seriesName')}
                if want.get('authorName'): up['authors'] = api.get('authorName') or [{'name': a} for a in str(want['authorName']).split(', ') if a]
                if 'seriesName' in want and 'seriesName' in api: up['series'] = api['seriesName'] or []
                elif 'seriesName' in want: up['series'] = [{'name': n_, 'sequence': q_ or None} for n_, q_ in A.split_series_name(want['seriesName'] or '', lib_series_names732(lid))]
                if dry or not up: n += bool(up); continue
                try: ok_ = A.abs_update(it['id'], key, m.get('title'), up, full(it['id'])['media']['metadata'], 'ebook_moved803')
                except Exception as e: logging.warning(f"   📕 '{m.get('title')}': values not written back after the move ({type(e).__name__}: {e}) - again next run"); continue
                if not ok_: continue
                n += 1; m.update(want); cur.update(want)
            if (state.get(it['id']) or {}).get('t'): state[it['id']]['t'] = int(time.time() * 1000) + 5000; st['moved'] = st.get('moved', 0) + 1
        snap[key] = {'c': it.get('ctimeMs'), 's': it.get('size'), 'p': it.get('path'), 'm': cur, 't': now_}
    ids = {f"{lid}_{i['id']}" for i in its}
    if its: snap = {k: v for k, v in snap.items() if not k.startswith(lid + '_') or k in ids}
    if n: st['moved_restored'] = st.get('moved_restored', 0) + n; logging.info(f"   📕 {n} e-books were only moved on the disk (ABS had read their files again): values written back")
    if not dry and not A.DRY_RUN: A.rw_json(f_, snap)


FIX837 = 'ebook_fix837.json'  # marker: the one repair of 2026-12-22 is done


def plan837(lines, by_id):
    """F837, once: (a) a value the tool had set, overwritten by 'ebook_moved803' with the older state, and still standing like that -> the tool's
    value (a description: its text, the ratings of both; a year of which the tool had only removed file junk stays); (b) a Goodreads rating that went with the text through 'ebook_moved803' / the false swap repair (F738) of the same book -> back into
    the block, and what that false repair emptied and nothing filled since. lines: journal entries in order; by_id: {item id: metadata}. -> {item id: {field: value}}; field 'gr' = the Goodreads lines."""
    last, a_, gr, out = {}, {}, {}, {}
    val = lambda f, v: _list837(f, v) if f in ('authors', 'series') else _plain803(f, A.RE_RATING_BLOCK.sub('', str(v or '')) if f == 'description' else v)
    for e in lines:
        k, f, src = e.get('item'), e.get('field'), str(e.get('source') or '')
        if k not in by_id or e.get('dry_run'): continue
        w = last.get((k, f))
        if src == 'ebook_moved803' and f != 'title' and w and val(f, w.get('new')) == val(f, e.get('old')) and not _junk837(f, w, e.get('new')):
            if not (f == 'series' and [clean_series818(x.get('name')) for x in e.get('old') or []] == [x.get('name') for x in e.get('new') or []]): a_[(k, f)] = (e.get('old'), e.get('new'))
        elif f == 'description' and (k, f) in a_ and val(f, e.get('new')) == val(f, a_[(k, f)][1]): pass  # only the ratings changed
        elif f == 'genres' and src == 'ebook_genres825' and (k, f) in a_ and set(e.get('new') or []) < set(a_[(k, f)][0] or []): a_[(k, f)] = (a_[(k, f)][0], e.get('new'))  # refilled with fewer genres than the tool's own list
        else: a_.pop((k, f), None)
        if f == 'title' and src == OPF_SOURCE731: gr.setdefault(k, {})['same'] = same_title837(e.get('old'), e.get('new'))
        if f == 'description':
            g_ = A.parse_rating_block(e.get('old') or '').get('Goodreads'); n_ = 'Goodreads' in A.parse_rating_block(e.get('new') or '')
            if src == 'goodreads779' or n_: gr.pop(k, None) if src == 'goodreads779' else gr.get(k, {}).pop('g', None)
            elif g_ and src in ('ebook_moved803', OPF_SOURCE731): gr.setdefault(k, {}).update(g=g_, src=src)
        last[(k, f)] = e
    for (k, f), (o, n) in a_.items():
        if f == 'genres' and not o or f == 'description' and (not val(f, o) or val(f, o) == val(f, n)): continue  # emptied only for the next step to fill / only the ratings differ
        m = by_id[k]; c = m.get({'authors': 'authorName', 'series': 'seriesName'}.get(f, f))
        if val(f, n) == (c or '') if f in ('authors', 'series') else val(f, n) == val(f, c): out.setdefault(k, {})[f] = o if o is not None else ([] if f in ('genres', 'series') else '')
    for (k, f), e in last.items():  # emptied by the false swap repair and not filled again since (3 books without text and ISBN)
        if e.get('source') != OPF_SOURCE731 or f == 'title' or not gr.get(k, {}).get('same') or not val(f, e.get('old')) or val(f, e.get('new')): continue
        if not val(f, by_id[k].get({'authors': 'authorName', 'series': 'seriesName'}.get(f, f))): out.setdefault(k, {})[f] = e['old']
    for k, g in gr.items():
        if g.get('g') and (g['src'] == 'ebook_moved803' or g.get('same')) and 'Goodreads' not in A.parse_rating_block(by_id[k].get('description') or ''): out.setdefault(k, {})['gr'] = g['g']
    return out


def repair837(all_, dry, st):
    f_ = os.path.join(A.SCRIPT_DIR, FIX837)
    if os.path.exists(f_): return
    lines = []
    with open(A.CHANGES_FILE, encoding='utf-8', errors='replace') as f:
        for line in f:
            t_ = re.search(r'"ts": "([^"]+)"', line)
            if not t_ or t_.group(1) < '2026-12-19': continue
            try: e = json.loads(line)
            except ValueError: continue
            if isinstance(e, dict) and f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}" not in A._undone_ids(): lines.append(e)
    lid_ = {i['id']: (l, i) for l, i in all_}; ok_ = True
    for k, up in plan837(lines, {i: x[1]['media']['metadata'] for i, x in lid_.items()}).items():
        l, it = lid_[k]
        try:
            fm = full(k)['media']; em = fm['metadata']; up = dict(up); g_ = up.pop('gr', None)
            tags = __import__('abs_series').expand_locks({t.strip() for t in fm.get('tags') or [] if isinstance(t, str)})
            if g_ or 'description' in up:
                d_ = up.get('description') or em.get('description') or ''; r_ = {**A.parse_rating_block(d_), **A.parse_rating_block(em.get('description') or '')}
                up['description'] = A.build_description(d_, {}, dict(r_, Goodreads=g_) if g_ else r_)
            up = {f: v for f, v in up.items() if not _locked837(f, tags)}; w_ = {}
            if up and not dry:
                if not A.abs_update(k, f"{l}_{k}", em.get('title'), up, em, 'ebook_fix837', written=w_):
                    ok_ = ok_ and bool(w_.get('_undone')); continue  # not taken by ABS: again next run (undone by you: never)
                for f, v in up.items(): it['media']['metadata'][{'authors': 'authorName', 'series': 'seriesName'}.get(f, f)] = _list837(f, v) if f in ('authors', 'series') else v
            st['fixed837'] = st.get('fixed837', 0) + bool(up)
        except Exception as e: ok_ = False; logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': values not put back ({type(e).__name__}: {e}) - again next run")
    if st.get('fixed837'): logging.info(f"   📕 {st['fixed837']} e-books: values lost to an older kept state put back")
    if ok_ and not dry and not A.DRY_RUN: A.rw_json(f_, {'done': time.strftime('%Y-%m-%d %H:%M'), 'n': st.get('fixed837', 0)})


def sure812(em, am, folder=False):
    """F812 review: same_book() plus what a write into the AUDIOBOOK needs - the author on both sides, no volume number on one side only while the
    title is just the series' name, and a title tail of the audiobook that the e-book has too ('Mistborn: The Well of Ascension' is not the e-book 'Mistborn') - unless both lie in the same Author / Series / NN - Title folder."""
    ok, why = same_book(em, am)
    if not ok: return ok, why
    if not ({surname(a.get('name')) for a in em.get('authors') or []} & {surname(a.get('name')) for a in am.get('authors') or []} - {''}): return False, 'no shared author'
    q = lambda m: {num(s_.get('sequence')) for s_ in m.get('series') or []} - {''}
    names = {fold(s_.get('name')) for m in (em, am) for s_ in m.get('series') or []}
    if bool(q(em)) != bool(q(am)) and core_title(am.get('title')) in names and q(em) | q(am) != {'1'}: return False, 'volume number on one side only'
    tail = str(am.get('title') or '').split(':', 1)[1] if ':' in str(am.get('title') or '') else ''
    if not folder and fold(tail) and not RE_TAGLINE.search(tail) and fold(tail) not in fold(f"{em.get('title') or ''} {em.get('subtitle') or ''}"): return False, f"title tail '{tail.strip()[:40]}' is not the e-book's"
    return True, why


def lost_genres1103(em, am, key, spell, drop):
    """F1103 ('D-Day', 'Toad Triumphant'): a recording without Audible's categories got its genres from the e-book, but 'History' was then dropped as a novel's (F646) and "Children's Books" was
    not known under the audiobooks' name. These two only - the rest of both lists may differ on purpose. -> the audiobook's list with them, where the e-book has them, or None"""
    from abs_series import KIDS845, genre_key as _gk
    cur = [g for g in am.get('genres') or [] if isinstance(g, str)]; out = list(cur); eb = [g for g in em.get('genres') or [] if isinstance(g, str)]
    if (A.GENRE_LADDERS.get(key) or {}): return None
    for n, g in enumerate(eb):
        k = _gk(g); kid = k in KIDS845; have = {_gk(x) for x in out}
        if not (kid or k == 'history' and A.library_nonfiction1103(key.split('_', 1)[0])) or k in have or kid and have & (KIDS845 | {'litrpg'}): continue
        g = spell.get(k := _gk("Children's Audiobooks"), "Children's Audiobooks") if kid else 'History'
        if k in drop or g.lower() in drop or len(out) >= (A.GENRE_MAX or 6): continue
        after = {_gk(x) for x in eb[n + 1:]}; out.insert(next((i for i, x in enumerate(out) if _gk(x) in after), len(out)), g)
    return out if out != cur else None


def plan812(em, am, tags, key, vocab=(), lang_ok=True, year_ok=lambda y: False):
    """The empty fields of the audiobook (metadata am) its e-book twin (em) can fill -> {field: value}."""
    from abs_series import genre_key as _gk
    plain = lambda d: A._plain_text(A.strip_rating_block(d or '')).strip()
    real = lambda gs: [g for g in gs or [] if isinstance(g, str) and re.sub(r'[\W_]+', '', g.lower()) not in JUNK_GENRES812]
    locks = __import__('abs_series').expand_locks({t.strip() for t in tags or [] if isinstance(t, str)}); up = {}
    txt = plain(em.get('description')); tl = lang_of(A.text_language(txt) or ''); el = lang_of(em.get('language')); al = lang_of(am.get('language'))
    lang = al or (el if el and lang_ok and (not tl or tl == el) else '')
    if not al and lang in ('english', 'german') and A.book_lang_allowed(lang.capitalize()): up['language'] = lang.capitalize()
    if len(plain(am.get('description'))) < 100 and len(txt) >= 100 and tl and tl == lang:
        up['description'] = A.build_description(A.strip_rating_block(em.get('description')), {}, A.parse_rating_block(am.get('description') or ''))
    if not real(am.get('genres')):
        # only the library's own genres: raw e-book lists hold 'Hornblower; Horatio (Fictitious Character)', 'Great Britain', 'Novela'
        known, drop, sp_ = A.known_genre_keys() | set(vocab), A.user_dropped(key, 'genres'), dict(vocab)
        if g := list(dict.fromkeys(sp_.get(_gk(g), g) for g in real(em.get('genres')) if _gk(g) in known and _gk(g) not in drop and not re.search(r'[;/]| - ', g)))[:A.GENRE_MAX or 6]: up['genres'] = g
    if up.get('genres') or real(am.get('genres')):  # F1103
        if g := lost_genres1103(em, {'genres': up.get('genres') or am['genres']}, key, dict(vocab), A.user_dropped(key, 'genres') | set(A.GENRE_SERIES_DROPS.get(key) or ())): up['genres'] = g  # what the series check took off does not come back in every run
    if not str(am.get('publishedYear') or '').strip() and str(em.get('publishedYear') or '').strip() and year_ok(em['publishedYear']): up['publishedYear'] = str(em['publishedYear'])
    man = A.MANUAL_FIELDS.get(key) or {}
    return {f: v for f, v in up.items() if 'lock_all' not in locks and f not in man and not {f"lock_{f}", 'lock_year' if f == 'publishedYear' else ''} & locks}


def fill_audio812(audio, ebooks, faulty=(), dry=False, st=None, limit=200, state=None):
    """F812 (user 2026-12-22, new audiobooks without text / genres): a recording Audible does not sell has no text, genres or language there -
    the same book lies in the e-book library with all of it. Fills ONLY empty fields of processed audiobooks from their sure e-book
    twin (sure812: title, author, language, volume); the text must be in the book's language; the year only when it is a verified first publication.
    state (e-book state): only e-books the tool has processed itself. Everything is planned from the listings first - the two items are only
    loaded for a book that gets something (else every run asked for the same ~100 items again)."""
    idx, st = {}, st if st is not None else {}
    sers = lambda x: [{'name': g_.group(1), 'sequence': g_.group(2) or ''} for p_ in str(x or '').split(', ') if p_ and (g_ := re.match(r'(.*?)(?: #([\d.\-]+))?$', p_))]
    lst = lambda m: {**m, 'authors': m.get('authors') or [{'name': x} for x in str(m.get('authorName') or '').split(', ') if x], 'series': m.get('series') if isinstance(m.get('series'), list) else sers(m.get('seriesName'))}
    keys_ = lambda i_, m_: [k_ for k_ in (('__folder__', folder_key739(i_.get('path'))), (core_title(m_.get('title')), surname((m_.get('authorName') or '').split(',')[0]))) if k_[1]]
    for l_, i_ in ebooks:
        if f"{l_}_{i_['id']}" in faulty or state is not None and not (state.get(i_['id']) or {}).get('t'): continue
        for k_ in keys_(i_, (i_.get('media') or {}).get('metadata') or {}): idx.setdefault(k_, []).append((l_, i_))
    cnt = {}  # audiobooks per key: 'Carrie {A}' and 'Carrie {B}' may be the German and the English reading - then the e-book says nothing about the language
    for _, a_ in audio.values():
        for k_ in keys_(a_, (a_.get('media') or {}).get('metadata') or {}): cnt[k_] = cnt.get(k_, 0) + 1
    from abs_series import genre_key as _gk
    vc_ = {}
    for _, a_ in audio.values():
        for g in ((a_.get('media') or {}).get('metadata') or {}).get('genres') or []:
            if isinstance(g, str): d_ = vc_.setdefault(_gk(g), {}); d_[g] = d_.get(g, 0) + 1
    vocab = {g_: max(d_, key=d_.get) for g_, d_ in vc_.items() if sum(d_.values()) >= 20}  # the genres the audiobook library uses, in its spelling
    n, jr = 0, []
    def year_ok(ekey, y):
        if ((state or {}).get(ekey.split('_', 1)[-1]) or {}).get('yp'): return False
        if not jr:
            try: jr.append(load_year_journal())
            except OSError: jr.append({})  # no change log yet
        return year_verified(ekey, y, jr[0])
    for al_, a_ in audio.values():
        key = f"{al_}_{a_['id']}"; m = (a_.get('media') or {}).get('metadata') or {}
        if n >= limit: break
        if (A.RESULTS.get(key) or {}).get('status') in (None, '', 'ignored', 'error'): continue  # never processed yet / not to be touched
        try:
            ks_ = keys_(a_, m); c_ = next((idx[k_] for k_ in ks_ if k_ in idx), [])
            if len({i_['id'] for _, i_ in c_}) != 1: continue
            e_, ekey = c_[0][1], f"{c_[0][0]}_{c_[0][1]['id']}"
            pl_ = lambda em, am, tags: plan812(em, am, tags, key, vocab, all(cnt[k_] == 1 for k_ in ks_), lambda y: year_ok(ekey, y))
            em, am = lst((e_.get('media') or {}).get('metadata') or {}), lst(m)
            if not pl_(em, am, (a_.get('media') or {}).get('tags')): continue
            fo_ = any(k_[0] == '__folder__' and k_ in idx for k_ in ks_); ok, why = sure812(em, am, fo_)
            if ok: ab, eb = full(a_['id']), full(e_['id']); am, em = ab['media']['metadata'], eb['media']['metadata']; ok, why = sure812(em, am, fo_)
            if not ok: logging.info(f"   📖 '{am.get('title')}': the e-book '{em.get('title')}' is not surely the same book ({why}) - nothing taken"); continue
            up = pl_(em, am, ab['media'].get('tags'))
            if not up or dry and not A.DRY_RUN or not A.abs_update(a_['id'], key, am.get('title'), up, am, 'ebook_fill812'): continue
            n += 1; logging.info(f"   📖 '{am.get('title')}': from your e-book: {', '.join(sorted(up))}{' (DRY_RUN, not saved)' if A.DRY_RUN else ''}")
            if up.get('genres'):
                with A.IO_LOCK: A.AUD_GENRES.update(g_ for g_ in up['genres'] if g_ not in (am.get('genres') or []))  # F1332: only what came - the book's own glued line was a known genre from then on ("At Canaan's Edge"); like Hardcover's: the series task never removes them as 'only this book has it'
        except Exception as e: logging.warning(f"   📖 '{m.get('title')}': gaps not filled ({type(e).__name__}: {e})")  # one unreadable item never stops the others
    if n: st['audio_filled'] = n; logging.info(f"📖 {n} audiobook(s) without Audible data got their gaps filled from the e-book")


def save_review755(all_, complete):
    """F755: the review list - entries of the books judged in this run are replaced, all others stay; books gone from the library go."""
    rf_ = os.path.join(A.SCRIPT_DIR, 'ebook_review.json'); live_ = {f"{l_}_{i_['id']}" for l_, i_ in all_}
    old_r = {k_: v_ for k_, v_ in (A.rw_json(rf_) or {}).items() if '|' in k_ and k_ not in _CHECKED755 and (k_.split('|')[0] in live_ or not complete)}
    # F1115 / F1116: every entry (the settled ones too) is judged on the listing of today; open = something you can use
    sf_ = os.path.join(A.SCRIPT_DIR, RL.SETTLED_FILE); was_ = A.rw_json(sf_) or {}
    was_ = {k_: v_ for k_, v_ in was_.items() if k_ not in _CHECKED755 and k_ not in old_r and (k_.split('|')[0] in live_ or not complete)}
    open_, set_, _ = RL.split_ebook({**was_, **old_r, **_REVIEW755}, judge1115({f"{l_}_{i_['id']}": i_ for l_, i_ in all_}))
    A.rw_json(rf_, open_); A.rw_json(sf_, set_)
    if len(set_) != len(was_) or open_ != old_r: logging.info(f"   📕 E-book review list: {len(open_)} open, {len(set_)} settled ({RL.SETTLED_FILE})")


def judge1115(its):
    """F1115 / F1116: settle.ebook() for the entries of these e-books {key: listing item}; a book that is not listed keeps its entry."""
    by = {}
    for k, it in its.items():
        if t := text_key792(((it.get('media') or {}).get('metadata') or {}).get('description')): by.setdefault((k.partition('_')[0], t), []).append(k)
    foreign = foreign1120(its)
    def one(id_, x):
        key, _, kind = id_.partition('|'); it = its.get(key)
        if not it: return None
        m = (it.get('media') or {}).get('metadata') or {}; text = None
        if kind == 'description':
            d = A.strip_rating_block(m.get('description') or ''); p_ = A._plain_text(d).strip(); keys = [k for k in by.get((key.partition('_')[0], text_key792(d)), ()) if k != key]
            text = (desc_ok755(d, m.get('language')), bool(keys and others1115(keys, key, m.get('title'), d, lambda k: its[k]['media']['metadata'])), desc_lang_wrong755(d, m.get('language')), p_)
            if text[0] and not text[1] and foreign(key): return None  # F1120: well written, but the text of another author's book
        if kind == 'cover' and cover_done1121(key, (cover_list1121() or {}).get(key)): return 'gone', 'the picture complained about was replaced'
        return RL.ebook(kind, x, m, matched=bool((A.HC_CACHE.get(key) or {}).get('id')), text=text)
    return one


_FOREIGN1120 = {}  # e-book item key -> the other author's book whose text it carries for sure (again1115 -> isbn_pub_step755)


def foreign1120(its):
    """F1120: key -> settle.foreign_owner() against all listed e-books {key: listing item}; their texts are read on the first question only."""
    md = lambda k: (its[k].get('media') or {}).get('metadata') or {}; bag = {}
    def book(k):
        m = md(k); return (m.get('title'), [n for n, _ in A.split_series_name(m.get('seriesName'), lib_series_names732(k.partition('_')[0]))] if m.get('seriesName') else [],
                           {A.name_key(a) for a in author_list732(m.get('authorName'))} - {''}, RL.plain_words(__import__('html').unescape(A.strip_rating_block(m.get('description') or ''))))
    def ask(key):
        if key not in its: return None
        if not bag: bag.update({k: b for k in its if len((b := book(k))[3]) >= 150})
        return key in bag and RL.foreign_owner(bag[key][3], bag[key], [b for k, b in bag.items() if k != key]) or None
    return ask


def others1115(keys, key, title, desc, meta):
    """others792 for the books that carry the same description as a WHOLE and are another Hardcover book (the Sorcerer's / Philosopher's Stone are one work)."""
    hid = lambda k: (A.HC_CACHE.get(k) or {}).get('id'); p = A._plain_text(A.strip_rating_block(desc or '')); k0 = lambda t: re.sub(r'\W+', '', fold(t))
    return sorted(t for k in keys if (t := meta(k).get('title')) and not (hid(k) and hid(k) == hid(key)) and RL.same_text(p, A._plain_text(A.strip_rating_block(meta(k).get('description') or '')))
                  and not ((k0(t) in k0(title) or k0(title) in k0(t)) and same_volume767(title, t)))


def again1115(all_, state, faulty=(), only=None):
    """F1115 / F1116: books whose entry a rule of today solves, looked at once per rule version, title and text: ('text', ...) = the step of the descriptions,
    ('book', ...) = the whole e-book (its title has changed since Hardcover was asked; '7 1/2' was read as two volume numbers). -> [(what, library id, item)]"""
    rv = {**(A.rw_json(os.path.join(A.SCRIPT_DIR, RL.SETTLED_FILE), track=False) or {}), **(A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_review.json'), track=False) or {})}; out = []
    ids = {}; _FOREIGN1120.clear(); foreign = foreign1120({f"{l_}_{i_['id']}": i_ for l_, i_ in all_})
    for k_, x in rv.items():
        if '|' in k_ and isinstance(x, dict): ids.setdefault(k_.split('|')[0], {})[k_.split('|')[1]] = x
    for l_, it in all_:
        k = f"{l_}_{it['id']}"; s = state.get(it['id']) or {}; e = ids.get(k)
        if not e or not s.get('t') or k in faulty or only is not None and k not in only: continue  # F1333: all_ is the comparison, only the books asked about
        m = (it.get('media') or {}).get('metadata') or {}; d = A.strip_rating_block(m.get('description') or ''); what = ''
        if 'hardcover' in e and not (A.HC_CACHE.get(k) or {}).get('id') and fold(e['hardcover'].get('title')) != fold(m.get('title')): what = 'book'
        elif 'twin' in e and RE_FRACTION1116.search(str(m.get('title') or '')) and 'volume number' in str(e['twin'].get('reason')): what = 'book'
        elif 'description' in e and not desc_ok755(d, m.get('language')) and (audio_sentences820(d, m.get('language')) or own_text1115(d, m.get('language'))): what = 'text'
        elif 'description' in e and desc_ok755(d, m.get('language')) and (o_ := foreign(k)) and o_[1]: what = 'text'; _FOREIGN1120[k] = o_[0]  # F1120
        if what and s.get('d1115') != (v := f"{RULES1115}|{m.get('title')}|{len(d)}"): s['d1115'] = v; out.append((what, l_, it))
    return out


JUNK_GENRES812 = {'audiobook', 'audiobooks', 'hörbuch', 'hörbücher', 'horbuch', 'horbucher', 'general', 'unknown', 'other', 'speech', 'spokenword', 'nonfiction', 'fiction', 'books', 'ebook'}


def veto_due840(lid, it):
    """F840: the shown year is Wikidata's short story / late edition against Hardcover's clear main year (Ender's Game 1977): asked again, once."""
    m = (it.get('media') or {}).get('metadata') or {}; y = str(m.get('publishedYear') or ''); key = f"{lid}_{it['id']}"
    if not y.isdigit() or A.YS.wd_year(A.YS.vol840(A.YS.cached(key)).get('wd'))[0] != int(y): return False
    return bool(A.YS.veto840(int(y), A.eds840(key, m.get('title'), m.get('genres'), m.get('language'), []), (A.YS.cached(key).get('ol') or {}).get('y')))


# ---------------------------------------------------------------- F849: the Hardcover match of another volume (abs_ratings.other_volume849)
HC_SOURCES849 = {'publishedYear': ('book_year', 'year_hc767', 'year_hc_ed840', 'year_series847'), 'genres': ('hardcover_meta', 'ebook_hc725'), 'subtitle': ('hardcover_subtitle', 'ebook_hc725'),
                 'isbn': ('isbn_fill_print', 'ebook_hc725', 'ebook_isbn_pub755'), 'publisher': ('ebook_hc725', 'ebook_isbn_pub755', 'publisher_hc1012')}
TEXT_SOURCES849 = ('ratings', HC_SOURCE2, TWIN_SOURCE, 'ebook_isbn_pub755', 'ebook_fill812')  # writes that can bring Hardcover's text
CARRY849 = ('ebook_moved803', 'genre_series', 'genre_cleanup')  # writes that carry a value on (a moved file, one spelling, another order): no witness for it


def eb_series849(m, lid=None):
    """The book's series pairs, from an item's metadata or from the listing's 'seriesName'."""
    if m.get('series') is not None: return [(x.get('name'), x.get('sequence')) for x in m['series'] or [] if x.get('name')]
    return [(n, q) for n, q in A.split_series_name(m.get('seriesName'), lib_series_names732(lid)) if n] if m.get('seriesName') else []


def index849(pairs):
    """[(library, item)] of all libraries -> A.SIB849 (the witnesses of the check)."""
    A.SIB849.clear()
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}
        for n_, q_ in eb_series849(m, l_):
            A.SIB849.setdefault((l_, n_.strip().lower()), []).append({'key': f"{l_}_{it['id']}", 'num': q_, 'title': m.get('title'), 'lang': A.map_language(m.get('language'))})


def libpos849():
    """{Hardcover id: {series name lower: number}} of the volumes whose title is exactly Hardcover's (stored answers and slugs, no requests): the
    English 'Philosopher's Stone' #1 tells the place of the book the German volumes hold. Two numbers in one series: left out."""
    out = {}
    for (_, n_), rows in A.SIB849.items():
        for r in rows:
            e = A.HC_CACHE.get(r['key']) or {}; q = A.num849(r['num'])
            if e.get('id') and q is not None and A.fold849(r['title']) == A.fold849(A.hc_title849(e)): out.setdefault(str(e['id']), {}).setdefault(n_, set()).add(q)
    return {h: {n: min(q) for n, q in v.items() if len(q) == 1} for h, v in out.items()}


def part1151(key, m, hc, path, lid=None):
    """F1151 for an item's metadata: Hardcover's book is only a part / volume of a work that ours is not -> reason or ''."""
    if (A.OVERRIDES.get(key) or {}).get('hardcover'): return ''
    return A.part1151(hc, [m.get('title')], eb_series849(m, lid), m.get('subtitle'), path, A.map_language(m.get('language')))


def bad849(key, em, b, path=None):
    """A Hardcover answer (hc_result) is another volume than this e-book -> reason or ''."""
    if not b or not b.get('id'): return ''
    if A.same_wrong849(A.wrong849(key, [em.get('title')], eb_series849(em)), b): return 'proven to be another volume of the series before (F849)'
    h_ = {'id': b['id'], 'title': b.get('title'), 'place': {f"hc:{str(n).lower()}": float(p) for n, p in b.get('series') or [] if n and A.num849(p) is not None}}
    return part1151(key, em, h_, path) or A.other_volume849(key, [em.get('title')], A.map_language(em.get('language')), eb_series849(em), h_)


def journal849(keys):
    """{(key, field): [entries, oldest first]} of these books, without the writes you undid."""
    out, und_ = {}, A._undone_ids()
    try: f = open(A.CHANGES_FILE, encoding='utf-8', errors='replace')
    except OSError: return out
    ids = {k.split('_', 1)[1] for k in keys}
    with f:
        for line in f:
            if not any(i in line for i in ids): continue
            try: e = json.loads(line)
            except ValueError: continue
            if isinstance(e, dict) and e.get('key') in keys and not e.get('dry_run') and f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}" not in und_:
                out.setdefault((e['key'], e.get('field')), []).append(e)
    return out


def written849(key, field, cur, rec, jr, gone=()):
    """The value the field had before the wrong Hardcover match wrote cur -> (True, old value), or (False, None) when that is not proven. Proof:
    our journal has a Hardcover write of cur, and the rating line of that time (written in the same run, else the last one before, else the next)
    names the wrong book. Any other source that gave the same value keeps it. gone: values just taken off the audiobook of the same folder (its copy)."""
    es = [e for e in jr.get((key, field)) or [] if str(e.get('ts')) <= str(rec['ts'])]
    ds = [(str(e.get('ts')), m.group(1), e.get('run')) for e in jr.get((key, 'description')) or [] if (m := re.search(r'hardcover\.app/books/([^"?#/\s<]+)', str(e.get('new') or '')))]
    def slug_at(e):
        ts, own_ = str(e.get('ts')), [(t_, s_) for t_, s_, r_ in ds if r_ and r_ == e.get('run')]
        if own_: return next((s_ for t_, s_ in own_ if t_ >= ts), own_[-1][1])
        return next((s_ for t_, s_, _ in reversed(ds) if t_ < ts), ds[0][1] if ds else None)
    s_ = lambda v: str(v if v is not None else '').strip()
    hc_ = lambda e: (e.get('source') in HC_SOURCES849.get(field, ()) and slug_at(e) == rec.get('slug')) or (e.get('source') == TWIN_SOURCE and s_(e.get('new')) in gone)
    free = lambda e: not hc_(e) and e.get('source') not in CARRY849 and e.get('source') != TWIN_SOURCE
    if field == 'genres':
        k_ = lambda g: str(g).strip().lower(); add = lambda e: {k_(g) for g in e.get('new') or []} - {k_(g) for g in e.get('old') or []}
        ours = set().union(*[add(e) for e in es if hc_(e) or e.get('source') == TWIN_SOURCE and add(e) & set(gone)] or [set()]) & ({k_(g) for g in cur or []})
        keep = set().union(*[add(e) for e in es if free(e)] or [set()]) | {k_(g) for g in (es[0].get('old') or [] if es else [])}
        out = [g for g in cur or [] if k_(g) not in ours - keep]
        return (True, out) if len(out) < len(cur or []) else (False, None)
    v, hit = s_(cur), False
    for _ in range(6):  # Hardcover's value may have replaced an earlier one of the same wrong book
        if not v or any(s_(e.get('new')) == v and free(e) for e in es): break
        e = next((e for e in reversed(es) if s_(e.get('new')) == v and s_(e.get('old')) != v and hc_(e)), None)
        # another spelling of the book's own value (ISBN digits, a cleaned publisher) is no value of the other book
        if not e or field == 'publisher' and s_(e.get('old')) or field == 'isbn' and re.sub(r'\W', '', s_(e.get('old'))) == re.sub(r'\W', '', v): break
        v, hit = s_(e.get('old')), True
    return (True, v or None) if hit else (False, None)


def reset849(lid, it, rec, jr, gone, st, dry=False):
    """Takes back what one wrong Hardcover match wrote: its rating line, year, genres, subtitle, ISBN, publisher, its description text. Locks and
    your own values stay. -> {field: value taken off}, or None when the write failed."""
    key = f"{lid}_{it['id']}"; f_ = full(it['id']); em = f_['media']['metadata']; up, off = {}, {}
    tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if 'lock_all' in tags or 'lock_metadata' in tags: return {}
    man = A.MANUAL_FIELDS.get(key) or {}
    if 'lock_description' not in tags and 'description' not in man:
        d = em.get('description') or ''; blk = A.parse_rating_block(d); body = A.strip_rating_block(d); m = re.search(r'hardcover\.app/books/([^"?#/\s<]+)', blk.get('Hardcover') or '')
        cur_ = str((A.HC_CACHE.get(key) or {}).get('slug') or '')
        gone_ = 'Hardcover' in blk and (m.group(1) == rec.get('slug') if m else not cur_ or cur_ == rec.get('slug'))
        txt_ = lambda v: A.fold849(A._plain_text(A.strip_rating_block(str(v or ''))))[:300]
        if rec.get('d') and txt_(d) == rec['d']:  # the text is the wrong book's - and a write of ours brought it: the one before it stands again
            e_ = next((e for e in reversed(jr.get((key, 'description')) or []) if txt_(e.get('new')) == rec['d'] != txt_(e.get('old'))), None)
            if e_ and e_.get('source') in TEXT_SOURCES849: body = A.strip_rating_block(str(e_.get('old') or '')); gone_ = gone_ or 'text'
        if gone_: up['description'] = A.build_description(body, {}, {a: b for a, b in blk.items() if a != 'Hardcover' or gone_ == 'text' and m and m.group(1) != rec.get('slug')}, tidy=False)
    for f in HC_SOURCES849:
        if f'lock_{f}' in tags or f == 'publishedYear' and 'lock_year' in tags or f in man or not em.get(f) or f == 'publishedYear' and A.user_year666(key, em.get(f), False): continue
        ok, v = written849(key, f, em[f], rec, jr, gone.get(f) or ())
        if ok: up[f] = v; off[f] = {str(g).strip().lower() for g in em[f]} - {str(g).strip().lower() for g in v} if f == 'genres' else {str(em[f]).strip()}
    if not up: return {}
    logging.info(f"   📚 '{em.get('title')}': of the other volume's Hardcover book taken off: " + ', '.join('rating line' if f == 'description' else f"{f} {em.get(f)!r} -> {v!r}" for f, v in up.items()))
    wr_ = {}
    if dry and not A.DRY_RUN: return off
    if not A.abs_update(it['id'], key, em.get('title'), up, em, 'hc_sibling849', written=wr_): return {} if wr_.get('_undone') else None  # you undid it: it stays
    st['sibling_reset'] = st.get('sibling_reset', 0) + 1
    if not dry and not A.DRY_RUN:
        for f, v in up.items(): it['media']['metadata'][f] = v
    return off


def sibling_pass849(ebooks, audio, state, dry, st):
    """F849 over the stock (stored answers only, no request): every Hardcover match that is another volume of its series goes, on the audiobook and
    the e-book of the same folder, is remembered as wrong and the book is searched again without it. -> [(library, e-book item)] to search again."""
    if A.HC_WRONG849_FILE not in A._LOADED: A.HC_WRONG849.update({**(A.rw_json(A.HC_WRONG849_FILE) or {}), **A.HC_WRONG849})  # the e-book task started on its own
    pairs = [*audio, *ebooks]; index849(pairs); pos = libpos849(); bad, same = {}, {}
    md = lambda it: (it.get('media') or {}).get('metadata') or {}
    locked = lambda it: bool({'lock_all', 'lock_metadata'} & __import__('abs_series').expand_locks({t.strip() for t in it['media'].get('tags') or [] if isinstance(t, str)}))
    for l_, it in pairs:
        key, m = f"{l_}_{it['id']}", md(it); e = A.HC_CACHE.get(key) or {}
        if fk_ := folder_key739(it.get('path')): same.setdefault((fk_, core_title(m.get('title')), lang_of(m.get('language'))), []).append((l_, it))
        if not e.get('id') or locked(it): continue
        why = part1151(key, m, {'title': A.hc_title849(e), 'place': A.place849(e)}, it.get('path'), l_)  # F1151
        if not why and m.get('seriesName'): why = A.other_volume849(key, [m.get('title')], A.map_language(m.get('language')), eb_series849(m, l_), {'id': e['id'], 'title': A.hc_title849(e), 'place': A.place849(e, pos)}, pos)
        if why: bad[key] = (l_, it, e, why)
    by = {f"{l_}_{it['id']}": (l_, it) for l_, it in pairs}
    # dropped by a lookup since the last pass (it is out of the cache already): its other half is checked too
    left = [(*by[k], {'id': int(h) if h.isdigit() else h, 'slug': r.get('slug'), 't': r.get('h')}, r.get('why')) for k, v in A.HC_WRONG849.items() if k in by and k not in bad for h, r in v.items() if r.get('open')]
    half = {}  # the other halves with their own right match: they may hold copies of the wrong one's values ('Foundation': its ISBN)
    for l_, it, e, why in [*bad.values(), *left]:  # the other half of the pair (audiobook / e-book) is the same book
        for l2, i2 in same.get((folder_key739(it.get('path')), core_title(md(it).get('title')), lang_of(md(it).get('language')))) or []:
            k2 = f"{l2}_{i2['id']}"
            if k2 in bad or i2['id'] == it['id'] or locked(i2) or (A.OVERRIDES.get(k2) or {}).get('hardcover'): continue
            if str((A.HC_CACHE.get(k2) or {}).get('id') or '') == str(e['id']): bad[k2] = (l2, i2, A.HC_CACHE[k2], why)
            elif str(e['id']) not in A.wrong849(k2, [md(i2).get('title')], eb_series849(md(i2), l2)): half[k2] = (l2, i2, e, why)
    recs = []
    for key, (l_, it, e, why) in bad.items():
        logging.info(f"   📚 '{md(it).get('title')}': Hardcover {why} - dropped, searched again without it"); st['sibling_dropped'] = st.get('sibling_dropped', 0) + 1
        A.remember849(key, md(it).get('title'), e['id'], e.get('slug'), why, (A.HC_PREFETCH.get(e['id']) or {}).get('description'), eb_series849(md(it), l_), e.get('t'))
        if dry: recs.append((key, str(e['id']), {'slug': e.get('slug'), 'ts': '9'})); continue
        A.HC_CACHE.pop(key, None); _HC_POP760.add(key)
    for key, (l_, it, e, why) in half.items():
        A.remember849(key, md(it).get('title'), e['id'], e.get('slug'), why, (A.HC_PREFETCH.get(e['id']) or {}).get('description'), eb_series849(md(it), l_), e.get('t'))
        if dry: recs.append((key, str(e['id']), {'slug': e.get('slug'), 'ts': '9'}))
    for k, v in [] if dry else A.HC_WRONG849.items():
        for h, r in v.items():
            if not r.get('open') or k not in by: continue
            if (A.OVERRIDES.get(k) or {}).get('hardcover') or str((A.HC_CACHE.get(k) or {}).get('id') or '') == h: r.pop('open')  # your link / the right book by now
            else: recs.append((k, h, r))
    if not recs: return []
    if not dry: A.rw_json(A.HC_WRONG849_FILE, A.HC_WRONG849)  # before anything is written: a run stopped here goes on next time
    jr, off, again, closed = journal849({k for k, _, _ in recs}), {}, [], []
    for k, v in A.HC_WRONG849.items():  # what an earlier pass took off the audiobook, when the write on its e-book failed then
        if k in by:
            for h, r in v.items():
                for f, x in (r.get('off') or {}).items(): off.setdefault((folder_key739(by[k][1].get('path')) or k, h), {}).setdefault(f, set()).update(x)
    recheck = A.rw_json(A.RECHECK_FILE) or {}; ab_ = {f"{l_}_{it['id']}" for l_, it in audio}
    for key, hid, rec in sorted(recs, key=lambda x: x[0] not in ab_):  # the audiobook first: the e-book holds copies of its values
        l_, it = by[key]; fk_ = (folder_key739(it.get('path')) or key, hid)
        try: o_ = reset849(l_, it, rec, jr, off.get(fk_) or {}, st, dry)
        except Exception as ex: logging.warning(f"   📚 '{md(it).get('title')}': values of the wrong Hardcover book not taken back ({type(ex).__name__}: {ex}) - next run"); continue
        if o_ is None: continue
        for f, v in o_.items(): off.setdefault(fk_, {}).setdefault(f, set()).update(v)
        if dry: continue
        closed.append((key, hid))
        # always through A.HC_WRONG849: saving merges with the file and may put fresh copies of the records there (F849 review: 'open' was taken
        # off an old copy - the book was searched again in every run)
        if o_: (r := A.HC_WRONG849[key][hid])['off'] = {**(r.get('off') or {}), **{f: sorted(v) for f, v in o_.items()}}; A.rw_json(A.HC_WRONG849_FILE, A.HC_WRONG849)  # a run stopped here still knows it for the e-book
        if key in half and not o_: continue
        if key in ab_:
            if not (A.HC_CACHE.get(key) or {}).get('id'):  # not found again in this run already
                if ((A.SOURCE_STATE.get(key) or {}).get('hardcover') or {}).get('why') != 'rating removed by you': A.SOURCE_STATE.setdefault(key, {})['hardcover'] = {'st': 'missing', 'ts': '2020-01-01T00:00:00+00:00'}
                if A.RESULTS.get(key): A.RESULTS[key].pop('hardcover', None)
            recheck[key] = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())  # the whole book once more: year, genres, ISBN by the normal rules
        else:
            state.setdefault(it['id'], {}).pop('iv', None)  # its ISBN / publisher step runs again
            if not (A.HC_CACHE.get(key) or {}).get('id'): state[it['id']]['hv'] = 0; again.append((l_, it))
    if not dry:
        # the records are closed last: stopped in between, the whole book is done once more
        save_hc760(); A.rw_json(A.SOURCE_STATE_FILE, A.SOURCE_STATE); A.rw_json(A.RECHECK_FILE, recheck)
        for k, h in closed: ((A.HC_WRONG849.get(k) or {}).get(h) or {}).pop('open', None)
        A.rw_json(A.HC_WRONG849_FILE, A.HC_WRONG849)
    return again


def _ungated1105(f):
    """However the e-book task ends, the steps after it write to every book again (F1105)."""
    @functools.wraps(f)
    def g(mod, *a, **k):
        try: return f(mod, *a, **k)
        finally: mod.ONLY1105 = None
    return g


def out1105(key):
    """F1105 review: a book nothing is written to while the closing steps run for the new ones: no request and no file is spent on it either, the full run asks."""
    return (o_ := getattr(A, 'ONLY1105', None)) is not None and str(key).split('_')[-1] not in {k.split('_')[-1] for k in o_}


def fresh_keys1105(fresh, audio, by_title, links):
    """F1105: the keys the closing steps may write: the new e-books of this run and their audiobooks (both editions of a work never get two answers)."""
    out = set()
    for l_, it in fresh:
        m, k = (it.get('media') or {}).get('metadata') or {}, f"{l_}_{it['id']}"; out.add(k)
        if t_ := _same_twin(m, audio, by_title, links, it.get('path'))[0] or hc_twin834(k, m): out.add(f"{t_[0]}_{t_[1]['id']}")
    return out


def first_steps1333(fresh, lib_ids, state, faulty, nb, dry, st, complete):
    """F1333 (bench 2026-12-24: 4 of 79 new e-books got their genres, others a text or a Hardcover match only in the next run over the library, hours after the import): what that run asks for the books
    processed before it - F1102 (a volume between two matched ones), F1115 (review entries a rule solves), the genres of the series, F825 and F829 (Audible's categories and text) - at once
    for the new books, after the series & author task. The stock is only compared with; every step notes what it asked, the next run asks nothing twice."""
    ids = {i_['id'] for _, i_ in fresh}; md = lambda i_: (i_.get('media') or {}).get('metadata') or {}
    all_ = lambda: [(l_, i_) for l_ in lib_ids for i_ in items(l_)]
    mine = lambda: [(l_, i_) for l_, i_ in all_() if i_['id'] in ids and f"{l_}_{i_['id']}" not in faulty and (state.get(i_['id']) or {}).get('t')]
    if not (now := mine()): return
    def again(l_, i_):
        if hc_step(l_, i_['id'], st) == 'pending' and not dry: state[i_['id']]['yp'] = True  # F1331
    if A.HARDCOVER_ENABLED and not A.HC_STATE.get('disabled'):
        try:
            _CTX759['sib'] = sib_index762([(l_, i_) for l_ in dict.fromkeys([*A.LIBRARY_IDS, *lib_ids]) for i_ in items(l_)])
            for l_, i_, sig_ in series_due1102(now, state, faulty):
                again(l_, i_)
                if not dry and not _HCF760['failed']: state[i_['id']]['nb'] = [*(state[i_['id']].get('nb') or nb.get(i_['id'], [])), sig_][-5:]
                if (A.HC_CACHE.get(f"{l_}_{i_['id']}") or {}).get('id'): isbn_pub_step755(l_, i_, dry, st)
        except Exception as e: logging.warning(f"   📕 Volumes beside unmatched e-books: check failed ({type(e).__name__}: {e})")
        try:
            for what_, l_, i_ in again1115(all_(), state, faulty, {f"{l_}_{i_['id']}" for l_, i_ in now}):
                if what_ == 'book': again(l_, i_)
                isbn_pub_step755(l_, i_, dry, st)
        except Exception as e: logging.warning(f"   📕 Settled review entries: check failed ({type(e).__name__}: {e})")
    for l_, i_ in mine():
        try: genre_step761(l_, i_, dry, st)
        except Exception as e: logging.warning(f"   📕 '{md(i_).get('title')}': genre step failed ({type(e).__name__}: {e})")
    try: genre_audible825(mine(), state, faulty, dry, st)
    except Exception as e: logging.warning(f"   📕 Genres from Audible: failed ({type(e).__name__}: {e})")
    try: text_audible829(mine(), state, faulty, dry, st)
    except Exception as e: logging.warning(f"   📕 Texts from Audible: failed ({type(e).__name__}: {e})")
    texts_pass940([(l_, i_) for l_ in dict.fromkeys([*A.LIBRARY_IDS, *lib_ids]) for i_ in items(l_)], state, dry, st, only={i_['id'] for _, i_ in now})  # the text of just now, and a tidied one ('The Long Dark Tea-Time of the Soul': without the press review it is too short and takes Hardcover's)
    if not dry: save_review755(all_(), complete)  # what these steps and the search above have settled


def twin_years1333(keys, books, state, dry, st):
    """F1333: the year half of F833 for the new e-books (the subtitle, the series and the rest of the pair are twin_pass1092's): the audiobook's year that is Hardcover's strong first year, too."""
    due = [(k, i_) for l_, i_ in books if (k := f"{l_}_{i_['id']}") in keys and (y_ := twin_hc_year833(k, m_ := i_['media']['metadata'], ask=False)) and y_ != str(m_.get('publishedYear') or '').strip()]
    if not due: return
    if A.HARDCOVER_ENABLED and any((A.HC_CACHE.get(k) or {}).get('id') not in A.HC_PREFETCH for k, _ in due): A.hc_prefetch([k for k, _ in due])  # who translated it
    for k, i_ in due:
        f_ = full(i_['id']); tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)}); na_ = A.HC_STATE.get('no_answer828', 0)
        if 'lock_all' in tags or year_step766(i_['id'], k, f_['media']['metadata'], tags, i_.get('path')): st['year_twin'] = st.get('year_twin', 0) + 1
        elif A.HC_STATE.get('no_answer828', 0) > na_: continue  # no answer: the next run over the library
        if not dry and state.get(i_['id']): state[i_['id']]['ya'] = int(time.time() * 1000)


@_ungated1105
def run_task(mod, lib_ids, state_file, max_books=300, refresh_days=90, dry=False, force_all=False, new_only=False, closing=None):
    """F729: the e-book libraries after the normal run. State {item id: {'t': ms, 'yp': year pending}}: a book is due when it is new,
    changed in ABS since (updatedAt), its year waits, or it is older than refresh_days. -> stats dict.
    F1105: a book in here for the first time gets every step in this run: its own steps, the series & author task (closing), then the passes over the stock. In quick mode (new_only)
    these write only to the new books and their audiobooks, all others serve for comparison."""
    global A
    A = mod
    st, now = {'due': 0, 'done': 0}, int(time.time() * 1000)
    state = _ASKED1230['s'] = A.rw_json(state_file) or {}
    if not new_only and not dry and not A.DRY_RUN and (again_ := A.BR.reopen(A, lambda k: k.split('_', 1)[0] in lib_ids)):
        for k in again_: state[k.split('_', 1)[1]] = {'t': 1}  # F922: held back before - every step once more
        A.rw_json(state_file, state); A.BR.taken(A, again_)
    logging.info(f"   📕 Comparing the e-books with the audiobooks ... (10 - 20 s)")
    due, all_, listed, later1105 = [], [], set(), set()
    audio = {}
    for alid in A.LIBRARY_IDS:
        try:
            for it in items(alid): audio[it['path']] = (alid, it)
        except Exception as e: logging.warning(f"Audiobook library {alid}: listing failed ({type(e).__name__}) - no twins from it")
    by_title = audio_index1092(audio)
    _AUDIO_BY750.clear(); _AUDIO_BY750.update(by_title)  # F758: before the fault check; F885: before the due list too - without its twin a right book was reported and due in every run (10 books, 12 Hardcover requests each)
    year1331 = set()  # F1331: due for their year alone; a step below that wants the whole book takes it out (it notes its question at once - the book would never be looked at for it)
    for lid in lib_ids:
        try: its = items(lid)
        except Exception as e: logging.warning(f"E-book library {lid}: listing failed ({type(e).__name__}) - skipped"); continue
        try: snapshot803(lid, its, state, dry, st)
        except Exception as e: logging.warning(f"   📕 Moved e-books: check failed ({type(e).__name__}: {e})")
        listed.add(lid); all_ += [(lid, it) for it in its]
        for it in its:
            s_ = state.get(it['id']) or {}
            # skipped by an older check, or processed BEFORE the folder check existed (2026-12-20: The Hobbit 'Season of Storms' stayed
            # 'done' from the bulk pass): the OPF repair (F731) tries once
            mm_old_ = s_.get('mm') != MM_VERSION and (s_.get('mm') or folder_mismatch(it) and s_.get('fm') != folder_sig885(it))
            y840_ = not s_.get('y840') and veto_due840(lid, it)
            hc_old_ = s_.get('hv') != HC_VERSION740 and not (A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('id')  # F740: no Hardcover match yet - once more
            if new_only:  # F744 quick mode: only books never processed
                if not s_: due.append((lid, it))
                elif (it.get('updatedAt') or 0) > s_.get('t', 0): later1105.add(it['id'])  # F1105 review: changed in ABS since - the full run's work, the end of this run must not note it as done
                continue
            if (other_ := force_all or not s_ or (it.get('updatedAt') or 0) > s_.get('t', 0) or mm_old_ or hc_old_ or y840_ or now - s_.get('t', 0) > refresh_days * 86400000) or s_.get('yp'):
                due.append((lid, it))
                if not other_: year1331.add(it['id'])
    if st.get('moved') and not dry: A.rw_json(state_file, state)  # F803
    if not new_only and listed == set(lib_ids):
        try: repair837(all_, dry, st)
        except Exception as e: logging.warning(f"   📕 Repair F837 failed ({type(e).__name__}: {e})")
    open803 = {it['id'] for _, it in due} | later1105
    index_hc833(audio.values()); index1240([*audio.values(), *all_])  # F833 / F834, F1240
    _EB_ISBN755.clear(); _REVIEW755.clear(); _CHECKED755.clear(); _EB_INFO792.clear(); _EB_TEXT792.clear(); _EB_FULL1115.clear()
    global _CVSTATE765
    _CVSTATE765 = state
    _PUB_NAMES761.clear(); pn_ = {}
    _PATH766.clear(); _PATH766.update({i_['id']: i_.get('path') for _, i_ in all_}); _EDS766.clear(); open_answers855()
    _COVERLIST763.update(d=A.rw_json(os.path.join(A.SCRIPT_DIR, COVER_CHECK763)) or {}, changed=False, wait=set()); _DROP1564['said'].clear()
    for _, it_ in all_:
        if p_ := re.sub(r'\s+', ' ', str(((it_.get('media') or {}).get('metadata') or {}).get('publisher') or '')).strip():
            pn_.setdefault(pub_key761(p_), {}).setdefault(p_, 0); pn_[pub_key761(p_)][p_] += 1
    for k_, c_ in pn_.items():  # most used first; a tie: the one not written in capitals
        if k_ and len(c_) > 1: _PUB_NAMES761[k_] = max(c_, key=lambda x: (c_[x], x != x.upper() and x[:1].isupper(), x))
    text_ = repl_ = None
    if listed == set(lib_ids):  # wrong copies -> the chain's order list (review.json, export_review); only from complete listings
        ff_ = file_faults(all_, time.strftime('%Y-%m-%d %H:%M'))
        ff_.update(folder_faults758(all_, ff_, time.strftime('%Y-%m-%d %H:%M')))
        try:  # F1000: does the text belong to the book? New files are read here, the stock at the end of a night run
            import ebook_content
            text_ = ebook_content.Check(A, sys.modules[__name__], all_, list(audio.values()), dry)
            try: import ebook_replaced; repl_ = ebook_replaced.Replaced(A, sys.modules[__name__], all_, text_, state, dry); again_ = repl_.begin(); year1331.difference_update(x[1]['id'] for x in again_); due += [x for x in again_ if x[1]['id'] not in {i_['id'] for _, i_ in due}]  # F1131: files the chain has replaced
            except Exception as e: logging.warning(f"   📕 Replaced e-book files: failed ({type(e).__name__}: {e})")
            text_.new(); ff_.update(text_.orders(ff_, time.strftime('%Y-%m-%d %H:%M'))); text_.fans(time.strftime('%Y-%m-%d %H:%M'))  # F1153
        except Exception as e: logging.warning(f"   📕 Text check failed ({type(e).__name__}: {e})")
        old_ = A.rw_json(A.EBOOK_FAULTS_FILE) or {}
        for k_, v_ in ff_.items(): v_['since'] = (old_.get(k_) or {}).get('since') or v_['since']
        if repl_:
            try: repl_.end(ff_, time.strftime('%Y-%m-%d %H:%M'))  # F1131
            except Exception as e: logging.warning(f"   📕 Replaced e-book files: failed ({type(e).__name__}: {e})")
        if not dry: A.rw_json(A.EBOOK_FAULTS_FILE, ff_)
        st['wrong_files'] = len(ff_)
        for k_ in ff_: state.pop(k_.split('_', 1)[-1], None)
        due = [x for x in due if f"{x[0]}_{x[1]['id']}" not in ff_]
        for k_, v_ in ff_.items():
            if k_ not in old_: logging.warning(f"   📕 '{v_['title']}': {v_['reason']} -> download order for the chain")
    faulty_ = set(ff_) if listed == set(lib_ids) else set()
    st['due'] = len(due)
    if not new_only and not dry:
        volumes1174(all_)
        try: lost_covers1174([x for x in all_ if f"{x[0]}_{x[1]['id']}" not in faulty_], state, on_gone=lambda s_: s_.update(cv=[0, 1]))  # F1174
        except Exception as e: logging.warning(f"   📕 Lost covers: check failed ({type(e).__name__}: {e})")
        try: again1030(all_, state, faulty_)
        except Exception as e: logging.warning(f"   📕 Waiting covers: check failed ({type(e).__name__}: {e})")
    try:  # F1180: the lettering on the covers; a new book is judged in its own step (cover_check763), when its title is right
        CT.begin(A, sys.modules[__name__], [*audio.values(), *all_])
        if not new_only and CT.look([x for x in all_ if f"{x[0]}_{x[1]['id']}" not in faulty_], cover_list1121(), state, dry=dry, skip=lambda l_, i_: not (state.get(i_['id']) or {}).get('t')) and not dry and not A.DRY_RUN:
            A.rw_json(os.path.join(A.SCRIPT_DIR, COVER_CHECK763), _COVERLIST763['d'])  # at once: the look is noted, a run stopped before its end would lose what it found
        if not new_only:
            own_ = [(e_['code'] not in ('WRONG', 'LANGUAGE'), k_, i_) for l_, i_ in all_ if isinstance(e_ := cover_list1121().get(k_ := f"{l_}_{i_['id']}"), dict) and e_.get('by') == 'F1180' and k_ not in faulty_]
            _COVERLIST763['wait'] = CT.portion([k_ for _, k_, i_ in sorted(own_, key=lambda x: x[:2]) if cover_list_due954(state.get(i_['id']), k_, i_)], {k_ for no_, k_, _ in own_ if not no_})
            if _COVERLIST763['wait']: logging.info(f"   🖼️ {len(_COVERLIST763['wait'])} listed covers are searched in the next runs ({CT.PER_RUN} per run, {CT.PER_DAY} per day)")
            CT.save(dry)
    except Exception as e: logging.warning(f"   📕 Lettering of the covers: check failed ({type(e).__name__}: {e})")
    # F732: books processed before the series fix get it once (pre-checked on the listing, only proposed changes read the item)
    sweep_ = [] if new_only else [(l_, i_) for l_, i_ in all_ if (state.get(i_['id']) or {}).get('t') and ((state.get(i_['id']) or {}).get('sv') != SERIES_VERSION732
              or (state.get(i_['id']) or {}).get('iv') != ISBN_VERSION755 or cover_list_due954(state.get(i_['id']), f"{l_}_{i_['id']}", i_) or cover_due765(state.get(i_['id'])))
              and f"{l_}_{i_['id']}" not in faulty_]
    # F824: a publisher that is junk under today's rules is looked at again (once per value: a lock or a missing answer never repeats it)
    in_ = {i_['id'] for _, i_ in sweep_}
    for l_, i_ in [] if new_only else all_:
        s8_, m8_ = state.get(i_['id']) or {}, (i_.get('media') or {}).get('metadata') or {}; p8_ = str(m8_.get('publisher') or '')
        if not s8_.get('t') or f"{l_}_{i_['id']}" in faulty_ or not p8_ or s8_.get('pb') == p8_ and not pub_back921(f"{l_}_{i_['id']}", i_, p8_) or 'publisher' in (A.MANUAL_FIELDS.get(f"{l_}_{i_['id']}") or {}): continue
        if publisher_clean755(p8_)[1] != 'unknown' and (not pub_none981(l_, i_) or A.yours981(f"{l_}_{i_['id']}", 'publisher', p8_)) and not foreign_pub824(p8_, m8_.get('isbn')) and pub_catalogue897(p8_) == p8_.strip(): continue  # F897: a catalogue line too
        if not dry: s8_['iv'] = 0; s8_['pb'] = p8_
        if i_['id'] not in in_: sweep_.append((l_, i_))
    in_ = {i_['id'] for _, i_ in sweep_}
    n832_ = 0
    for l_, i_ in [] if new_only else all_:  # F832: the ISBN of the recording - once per ISBN + title, 300 per run (2 Hardcover requests each)
        s8_, m8_ = state.get(i_['id']) or {}, (i_.get('media') or {}).get('metadata') or {}; k8_ = f"{m8_.get('isbn')}|{m8_.get('title')}"
        if n832_ >= 300 or not s8_.get('t') or not m8_.get('isbn') or f"{l_}_{i_['id']}" in faulty_ or s8_.get('ib') == k8_: continue
        tw8_ = ((((_AUDIO_BY750.get(('__folder__', folder_key739(i_.get('path')))) or (0, {}))[1]).get('media') or {}).get('metadata') or {})
        if not recording_isbn832(isbn13_755(m8_['isbn']), m8_.get('publisher'), tw8_.get('isbn'), tw8_.get('publisher')): continue
        n832_ += 1
        if not dry: s8_['iv'] = 0; s8_['ib'] = k8_
        if i_['id'] not in in_: sweep_.append((l_, i_)); in_.add(i_['id'])
    for l_, i_ in [] if new_only else all_:  # F830: ISBN of the other language area / the text of another book / a series label as subtitle - looked at once per ISBN + title
        s8_, m8_ = state.get(i_['id']) or {}, (i_.get('media') or {}).get('metadata') or {}; k8_ = f"{m8_.get('isbn')}|{m8_.get('title')}"
        sb_ = s8_.get('sb') != k8_ and sibling_text1240(m8_.get('description'), m8_.get('title'), eb_series849(m8_, l_))  # F1240, with a note of its own: 'The Lost Sisters' had been looked at for its ISBN ('ib')
        if not s8_.get('t') or f"{l_}_{i_['id']}" in faulty_ or not sb_ and (s8_.get('ib') == k8_ or not (other_market830(isbn13_755(m8_.get('isbn')), m8_.get('language')) or foreign_text830(m8_.get('description'), m8_.get('title'), m8_.get('seriesName') or '') or RE_SUB_LABEL830.fullmatch(str(m8_.get('subtitle') or '').strip()))): continue
        if not dry: s8_['iv'] = 0; s8_['ib'] = k8_; s8_.update({'sb': k8_} if sb_ else {})
        if i_['id'] not in in_: sweep_.append((l_, i_))
    in_ = {i_['id'] for _, i_ in sweep_}  # F827: no year, but the stored Hardcover entry has a sure one
    none827_ = lambda l_, i_: not (y_ := str(i_['media']['metadata'].get('publishedYear') or '').strip()) or A.imprint_open1230(f"{l_}_{i_['id']}", y_)  # F1230
    sweep_ += [(l_, i_) for l_, i_ in ([] if new_only else all_) if i_['id'] not in in_ and (state.get(i_['id']) or {}).get('t') and f"{l_}_{i_['id']}" not in faulty_
               and none827_(l_, i_) and hc_year827(f"{l_}_{i_['id']}", i_['media']['metadata'], ask=False)
               and now - (state.get(i_['id']) or {}).get('ya', 0) > 30 * 86400000]
    try:
        if (ny_ := [k_ for l_, i_ in sweep_ if none827_(l_, i_) and hc_year827(k_ := f"{l_}_{i_['id']}", i_['media']['metadata'], ask=False)]) and A.HARDCOVER_ENABLED: A.hc_prefetch(ny_)  # who translated it (100 books per request)
    except Exception as e: logging.info(f"   📕 Hardcover bulk data failed ({type(e).__name__})")
    # F833: another year than the audiobook of the same Hardcover book
    tw834_ = {}; in_ = {i_['id'] for _, i_ in sweep_}
    for l_, i_ in [] if new_only else all_:  # F834 / F835
        k_, m_, s_ = f"{l_}_{i_['id']}", (i_.get('media') or {}).get('metadata') or {}, state.get(i_['id']) or {}
        if not s_.get('t') or k_ in faulty_ or i_['id'] in in_: continue
        f8_ = _same_twin(m_, audio, by_title, {}, i_.get('path')); h8_ = hc_twin834(k_, m_); t8_ = f8_[0] or h8_
        if not t8_: continue
        a8_ = (t8_[1].get('media') or {}).get('metadata') or {}; n8_ = f"{m_.get('subtitle')}|{m_.get('seriesName')}|{a8_.get('seriesName')}"
        k9_ = f"{t8_[0]}_{t8_[1]['id']}"; r8_ = (A.RESULTS.get(k9_) or {}).get('status')
        if d9_ := twin_differs926(l_, i_, k_, t8_, k9_, 'folder' if f8_[0] and f8_[1] == 'folder' else 'hardcover' if h8_ and t8_[1] is h8_[1] else ''):
            if s_.get('tw') != (n9_ := f'{n8_}|{d9_}'): sweep_.append((l_, i_)); in_.add(i_['id']); tw834_[i_['id']] = n9_
            continue
        if r8_ not in ('ok', 'other_edition'): continue  # twin_step takes nothing from it yet
        if s_.get('tw') != n8_ and (h8_ and f8_[1] != 'folder' and m_.get('seriesName') != a8_.get('seriesName') or r8_ == 'ok' and twin_no_sub835(m_.get('subtitle'), m_.get('title'), a8_)):
            sweep_.append((l_, i_)); in_.add(i_['id']); tw834_[i_['id']] = n8_  # noted when the step really ran
    in_, y833_ = {i_['id'] for _, i_ in sweep_}, set()
    for l_, i_ in [] if new_only else all_:
        k_, m_, s_ = f"{l_}_{i_['id']}", (i_.get('media') or {}).get('metadata') or {}, state.get(i_['id']) or {}
        if not s_.get('t') or k_ in faulty_ or now - s_.get('ya', 0) <= 30 * 86400000: continue
        if (y_ := twin_hc_year833(k_, m_, ask=False)) and y_ != str(m_.get('publishedYear') or '').strip():
            y833_.add(i_['id'])
            if i_['id'] not in in_: sweep_.append((l_, i_))
    try:
        if y833_ and A.HARDCOVER_ENABLED: A.hc_prefetch([f"{l_}_{i_['id']}" for l_, i_ in sweep_ if i_['id'] in y833_])
    except Exception as e: logging.info(f"   📕 Hardcover bulk data failed ({type(e).__name__})")
    # F823: a 'Tie-In' tag on LitRPG goes in the next run, not when the book is due again (up to 90 days)
    from abs_series import tiein_litrpg823; in_ = {i_['id'] for _, i_ in sweep_}
    sweep_ += [(l_, i_) for l_, i_ in ([] if new_only else all_) if i_['id'] not in in_ and (state.get(i_['id']) or {}).get('t') and f"{l_}_{i_['id']}" not in faulty_ and tiein823(i_, tiein_litrpg823)]
    try:  # F990: a Hardcover book refused for its author - does the file name that author too?
        for l_, i_ in [] if new_only else author_due990(all_, state, faulty_):
            year1331.discard(i_['id'])
            if i_['id'] not in {x['id'] for _, x in due}: due.append((l_, i_)); st['due'] += 1
    except Exception as e: logging.warning(f"   📕 Refused Hardcover authors: check failed ({type(e).__name__}: {e})")
    try:  # F1115 / F1116: entries that a rule of today solves
        for what_, l_, i_ in [] if new_only else again1115(all_, state, faulty_):
            year1331.discard(i_['id'])
            if i_['id'] in {x['id'] for _, x in due}: continue
            if what_ == 'book': due.append((l_, i_)); st['due'] += 1; continue
            if not dry: state[i_['id']]['iv'] = 0
            if i_['id'] not in {x['id'] for _, x in sweep_}: sweep_.append((l_, i_))
    except Exception as e: logging.warning(f"   📕 Settled review entries: check failed ({type(e).__name__}: {e})")
    nb1102_ = {k_: v_['nb'] for k_, v_ in state.items() if isinstance(v_, dict) and isinstance(v_.get('nb'), list) and v_['nb']}  # kept when the book is due for another reason
    try:  # F1102: the matched volumes beside an unmatched translation have changed
        if not new_only:
            _CTX759['sib'] = sib_index762([*audio.values(), *all_])
            for l_, i_, sig_ in series_due1102(all_, state, faulty_):
                nb1102_[i_['id']] = [*nb1102_.get(i_['id'], []), sig_][-5:]; year1331.discard(i_['id'])
                if i_['id'] not in {x['id'] for _, x in due}: due.append((l_, i_)); st['due'] += 1
    except Exception as e: logging.warning(f"   📕 Volumes beside unmatched e-books: check failed ({type(e).__name__}: {e})")
    try:  # F826: before anything is searched by author; a corrected book is searched again with its real author in this run
        for l_, i_ in own_authors826(all_, dry, st, state, faulty_):
            open803.add(i_['id']); year1331.discard(i_['id'])
            if not new_only and i_['id'] not in {x['id'] for _, x in due}: due.append((l_, i_)); st['due'] += 1
    except Exception as e: logging.warning(f"   📕 Author lists: check failed ({type(e).__name__}: {e})")
    try:  # F849: before the searches, the twins and the year steps use a match
        if new_only: index849([*audio.values(), *all_])
        else:
            for l_, i_ in sibling_pass849(all_, list(audio.values()), state, dry, st):
                open803.add(i_['id']); year1331.discard(i_['id'])
                if f"{l_}_{i_['id']}" not in faulty_ and i_['id'] not in {x['id'] for _, x in due}: due.append((l_, i_)); st['due'] += 1
            if st.get('sibling_dropped'): index_hc833(audio.values())
    except Exception as e: logging.warning(f"   📚 Hardcover matches against the series: failed ({type(e).__name__}: {e})")
    try: fill_audio812(audio, all_, faulty_, dry, st, state=state)
    except Exception as e: logging.warning(f"   📖 Audiobook gaps from the e-books: failed ({type(e).__name__}: {e})")
    from collections import Counter
    genre_index1092(audio, all_)
    try:
        if not new_only: genre_audible825(all_, state, faulty_, dry, st)  # F825
    except Exception as e: logging.warning(f"   📕 Genres from Audible: failed ({type(e).__name__}: {e})")
    texts_ = lambda new_: texts_pass940([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)] if new_ else [*audio.values(), *all_], state, dry, st, only={i_['id'] for _, i_ in due} if new_ else None, memo=memo940_)
    memo940_ = {}
    try:
        if not new_only:  # F940 - F945
            d940_ = texts_memo940(); memo940_ = d940_['k']; texts_(False)
            if not dry and not A.DRY_RUN: A.rw_json(os.path.join(A.SCRIPT_DIR, TEXTS_FILE940), d940_)
    except Exception as e: logging.warning(f"   📝 Descriptions: check failed ({type(e).__name__}: {e})")
    rules_ = [] if new_only or getattr(A, 'ONLY_ITEMS', None) else rules_due1565(all_, state, faulty_)  # F1565
    why1291_ = '' if new_only or due or sweep_ else passes_due1291() or (f'{len(rules_)} are to be judged by the rules of this version' if rules_ else '')
    if why1291_: logging.info(f"   📕 No e-book is due, all books are checked all the same: {why1291_}")
    if not due and not sweep_ and not why1291_ and not (st.get('genres825') or st.get('texts940')) and (new_only or not any(text_due829(l_, i_, state, faulty_, now) for l_, i_ in all_) and not twins_waiting1092(all_, audio, by_title, state, faulty_)):  # genres written: the rest runs, its end keeps the state (else these books were due again, with Hardcover requests)
        if not dry: A.rw_json(state_file, state); save_review755(all_, listed == set(lib_ids))  # F825: when Audible was asked; F826: its review entries
        if text_ and not new_only: text_.stock()
        logging.info("📕 E-books: nothing due"); return st
    # new books first, then the ones still without a Hardcover match under the current match rules (F761), then the oldest
    due.sort(key=lambda x: (bool((state.get(x[1]['id']) or {}).get('t')), x[1]['id'] in year1331,  # F1331: a book left out for its year keeps its old time - max_books of them (300 on 2026-12-24) would hold every other book back while Wikidata blocks
                            (state.get(x[1]['id']) or {}).get('hv') == HC_VERSION740
                            or bool((A.HC_CACHE.get(f"{x[0]}_{x[1]['id']}") or {}).get('id')), (state.get(x[1]['id']) or {}).get('t', 0)))
    due = due[:max_books]
    logging.info(f"📕 E-books: {st['due']} due, this run {len(due)} (Hardcover + Goodreads only, audiobook twins)")
    links, journal = plan_links(), load_year_journal()
    if not new_only:
        # F877 also before the books: the twin step gives a due e-book the audiobook's year ('Ender's Game': 1977 over the right 1985) and the proof is gone
        try: year_pair_pass877([*audio.values(), *all_], dry, st)
        except Exception as e: logging.warning(f"   📅 Years of both editions: failed ({type(e).__name__}: {e})")
        try: verify_matches771(all_, state, dry, st)
        except Exception as e: logging.warning(f"   📕 Hardcover verification failed ({type(e).__name__}: {e})")
    # F759: the twin's Hardcover book (twin_hc759) and the split-edition guard (split_twin759: language + title core of every matched e-book)
    _CTX759.clear(); _CTX759.update(audio=audio, links=links, idx={}); _YEARJ847.clear()
    for l_, it_ in all_:
        if hid_ := (A.HC_CACHE.get(f"{l_}_{it_['id']}") or {}).get('id'):
            m_ = (it_.get('media') or {}).get('metadata') or {}
            _CTX759['idx'].setdefault(hid_, set()).add((lang_of(m_.get('language')), core_title(m_.get('title'))))
    _CTX759['sib'] = sib_index762([*audio.values(), *all_]); _CTX759['last'] = last_index762([*audio.values(), *all_]); _SHELF762.clear()  # F762
    _AUDIO_BY750.clear(); _AUDIO_BY750.update(by_title); siblings1320(all_, audio.values()); volumes1174(all_)  # F750: the audiobook artwork fallback; F1174: the volume a story stands in
    ctx732 = {'idx': audio_series_index732(list(audio.values())), 'by_title': by_title, 'names858': series_names858(all_, audio.values()),
              'only': only_names732(os.path.join(A.SCRIPT_DIR, 'ebook_only_series.json')),
              'eb_counts': Counter(series_key732(sn) for l_, it_ in all_ for sn, _ in A.split_series_name(((it_.get('media') or {}).get('metadata') or {}).get('seriesName'), lib_series_names732(l_)))}
    _SER_GENRES761.clear(); ebv_ = {}
    for src_, tgt_ in (([(l_, i_) for l_, i_ in audio.values()], _SER_GENRES761), (all_, ebv_)):
        for l_, it_ in src_:
            m_ = (it_.get('media') or {}).get('metadata') or {}
            if m_.get('genres') and m_.get('seriesName'):
                for sn, _ in A.split_series_name(m_.get('seriesName'), lib_series_names732(l_)): tgt_.setdefault(series_key732(ebook_series_name748(sn)), []).append(list(m_['genres']))
    for k_, v_ in ebv_.items():
        if k_ not in _SER_GENRES761: _SER_GENRES761[k_] = v_
    _EB_NAMES741.clear()
    for l_, it_ in all_:
        k9_ = f"{l_}_{it_['id']}"; m9_ = (it_.get('media') or {}).get('metadata') or {}; _EB_INFO792[k9_] = m9_.get('title') or ''
        if t9_ := text_key792(m9_.get('description')): _EB_TEXT792.setdefault((l_, t9_), set()).add(k9_); _EB_FULL1115[k9_] = m9_.get('description') or ''
        if i_ := isbn13_755(((it_.get('media') or {}).get('metadata') or {}).get('isbn')): _EB_ISBN755.setdefault(i_, set()).add(f"{l_}_{it_['id']}")
    try:
        if not new_only: text_audible829(all_, state, faulty_, dry, st)  # F829: after the index of all texts
    except Exception as e: logging.warning(f"   📕 Texts from Audible: failed ({type(e).__name__}: {e})")
    eb_names858(all_)
    closed803 = set(); new1105_ = {it['id'] for _, it in due if not (state.get(it['id']) or {}).get('t')}
    stop799 = False; _YIELD799.update(t=0.0, hit=False)
    for n, (lid, it) in enumerate(due, 1):
        if n > 1 and n % 10 == 1: logging.info(f"📕 E-books: {n - 1}/{len(due)} done")  # F805: the web UI's bar
        if not new_only and n > 40 and (audio_waiting799() or A.embed_waits1330()):  # 40 = about 8 min (10: 2,384 due e-books got 10 per run while the chain imported)
            logging.info(f"📕 E-books: new audiobooks are waiting - the other {len(due) - n + 1} e-books follow next run"); stop799 = True; break
        if A.HARDCOVER_ENABLED and (state.get(it['id']) or {}).get('t') and A.hc_backlog_used():
            logging.info(f"📕 E-books: {A.hc_usage_today()} of {A.HC_DAILY_LIMIT} Hardcover requests used today, the rest is for new books - the other {len(due) - n + 1} follow tomorrow"); break
        if n % 100 == 1:  # F819: in portions - a run stopped early has not asked for all
            try: prefetch819([f"{l_}_{i_['id']}" for l_, i_ in due[n - 1:n + 99]])
            except Exception as e: logging.info(f"   📕 Hardcover bulk data failed ({type(e).__name__}) - asked book by book")
        if A.HARDCOVER_ENABLED and A.HC_STATE.get('disabled'):
            logging.info(f"📕 E-books: Hardcover stopped ({A.HC_STATE['disabled']}) - the other {len(due) - n + 1} books follow next run"); break
        if it['id'] in year1331 and year_waits1331(f"{lid}_{it['id']}", (m0_ := it['media']['metadata']).get('title') or '', author_list732(m0_.get('authorName'))):
            st['year_waits'] = st.get('year_waits', 0) + 1; continue  # F1331: only its year is open and Wikidata still blocks or the budget of the run is used up - no Hardcover request for it
        sig885_ = folder_sig885(it) if folder_mismatch(it) else ''; old885_ = state.get(it['id']) or {}; fixed885_ = False
        try: fields_step733(lid, it, dry, st)  # F733 first: the folder's title / author for file junk (then the twin is found)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': field repair failed ({type(e).__name__}: {e})")
        if (mm_ := folder_mismatch(it)) and repair_from_opf731(lid, it, dry):
            st['opf_repaired'] = st.get('opf_repaired', 0) + 1; mm_ = ''; fixed885_ = True
        if mm_:
            logging.warning(f"   📕 skipped: {mm_} - ABS shows another book's metadata (rescan the item in ABS)")
            review758(f"{lid}_{it['id']}", 'folder', f"{mm_} - nothing taken until it fits", it['media']['metadata'].get('title'))
            st['folder_mismatch'] = st.get('folder_mismatch', 0) + 1
            if not dry: state[it['id']] = {'t': int(time.time() * 1000) + 5000, 'mm': MM_VERSION, 'y840': 1}
            continue
        try: hidden_swap738(lid, it, dry, st)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': OPF check failed ({type(e).__name__}: {e})")
        try:
            yp_only = (state.get(it['id']) or {}).get('yp') and (it.get('updatedAt') or 0) <= state[it['id']].get('t', 0)
            if not yp_only:
                twin_step(lid, it, audio, by_title, links, journal, dry, st)
                series_step732(lid, it, ctx732, dry, st)
                try: cover_check763(lid, it, dry, st, new=not (state.get(it['id']) or {}).get('t'))
                except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': cover check failed ({type(e).__name__}: {e})")
                try: genre_step761(lid, it, dry, st)
                except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': genre step failed ({type(e).__name__}: {e})")
            if A.HARDCOVER_ENABLED: res = hc_step(lid, it['id'], st)
            else: res = None
            ivf_ = int((state.get(it['id']) or {}).get('ivf') or 0)
            try: iv_ok = isbn_pub_step755(lid, it, dry, st, ivf_)  # F755
            except Exception as e:
                iv_ok = False; logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': ISBN / publisher step failed ({type(e).__name__}: {e})")
            if not yp_only:  # F1665: the labels behind hc_step, from the rating line it has just written ('Ascension': 4.4 in the text, 'Hardcover 4.2+' as label; 129 e-books were a turn behind)
                try: it['media']['metadata']['description'] = full(it['id'])['media']['metadata'].get('description'); tags_step752(lid, it, dry, st)  # F752
                except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': tags step failed ({type(e).__name__}: {e})")
            if not yp_only:  # F878 ('The Return of the Shadow', 2026-12-22, a page of text as cover): searched when the Hardcover book and the ISBN are known, not before
                try: cover_step742(lid, it, dry, st)
                except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': cover step failed ({type(e).__name__}: {e})")
        except Exception as e:
            logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': failed ({type(e).__name__}: {e}) - again next run"); continue
        st['done'] += 1; closed803.add(it['id']); ypn_ = int((state.get(it['id']) or {}).get('ypn') or 0)
        if not dry:
            state[it['id']] = {**{k_: v_ for k_ in ('cv', 'cp', 'cf', 'cg', 'cl', 'ag', 'pb', 'ya', 'oa', 'at', 'ib', 'tw', 'tg', 'a990', 'd1115') if (v_ := (state.get(it['id']) or {}).get(k_))}, 't': int(time.time() * 1000) + 5000, 'y840': 1, 'sv': SERIES_VERSION732, 'rv': program1291(), 'hv': 0 if _HCF760['failed'] and not (A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('id') else HC_VERSION740, **({'yp': True, 'ypn': ypn_ + (not A.YS._STATE.get('stopped') and A.YS.budget_left() > 0)} if res == 'pending' else {}),
                               **({'iv': ISBN_VERSION755} if iv_ok else {'ivf': ivf_ + 1})}
            if sig885_: state[it['id']]['fm' if not fixed885_ or old885_.get('fr') == sig885_ else 'fr'] = sig885_  # F885: checked, nothing wrong; a repair that did not stick gets one more try
            if n % 25 == 0:
                # F759 (2026-12-21: 160 e-books matched in runs that were stopped by a deploy lost their cache entry - the state said 'done'
                # with the new 'hv', the cache was only saved at the end of the run): the Hardcover cache is saved with the state
                save_hc760(); A.rw_json(state_file, state)
            if (hid_ := (A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('id')):
                _CTX759.setdefault('idx', {}).setdefault(hid_, set()).add((lang_of(it['media']['metadata'].get('language')), core_title(it['media']['metadata'].get('title'))))
    done_ = {it['id'] for _, it in due}
    for i_ in closed803 & set(nb1102_) if not dry else ():
        if (state.get(i_) or {}).get('hv') == HC_VERSION740: state[i_]['nb'] = nb1102_[i_]  # F1102: searched with these neighbours (an unanswered search: again)
    if not dry and _CTX759.get('gained'):  # F762: a sibling volume found its Hardcover book in this run - the unmatched volumes of that series once more
        for lid, it in due:
            m_ = it['media']['metadata']
            if (state.get(it['id']) or {}).get('hv') == HC_VERSION740 and not (A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('id') and m_.get('seriesName') \
                    and {series_key732(n_) for n_, _ in A.split_series_name(m_['seriesName'], lib_series_names732(lid))} & _CTX759['gained']: state[it['id']]['hv'] = 0
    sw_n_ = 0
    need822_ = [(l_, i_) for l_, i_ in sweep_ if i_['id'] not in done_ and (state.get(i_['id']) or {}).get('iv') != ISBN_VERSION755]  # F822: these ask Hardcover's editions
    pos822_ = {i_['id']: n_ for n_, (_, i_) in enumerate(need822_)}
    for lid, it in sweep_:
        if pos822_.get(it['id'], 1) % 100 == 0 and not stop799:
            try: prefetch819([f"{l_}_{i_['id']}" for l_, i_ in need822_[pos822_[it['id']]:pos822_[it['id']] + 100]], books=False)
            except Exception as e: logging.info(f"   📕 Hardcover bulk data failed ({type(e).__name__}) - asked book by book")
        if stop799 or (not new_only and sw_n_ > 40 and (audio_waiting799() or A.embed_waits1330())): break  # F799, F1330
        if it['id'] in done_: continue
        try: fields_step733(lid, it, dry, st)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': field repair failed ({type(e).__name__}: {e}) - again next run"); continue
        mm2_ = folder_mismatch(it)
        if mm2_ and repair_from_opf731(lid, it, dry): st['opf_repaired'] = st.get('opf_repaired', 0) + 1; mm2_ = ''
        if mm2_:
            review758(f"{lid}_{it['id']}", 'folder', f"{mm2_} - nothing taken until it fits", it['media']['metadata'].get('title')); continue
        review758(f"{lid}_{it['id']}", 'folder', None)
        try: hidden_swap738(lid, it, dry, st)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': OPF check failed ({type(e).__name__}: {e})")
        try:
            twin_step(lid, it, audio, by_title, links, journal, dry, st)  # F743: the audiobook twin's title / authors / series for the whole stock
            if it['id'] in tw834_ and not dry: state[it['id']]['tw'] = tw834_[it['id']]
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': twin step failed ({type(e).__name__}: {e})")
        try: cover_check763(lid, it, dry, st)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': cover check failed ({type(e).__name__}: {e})")
        try: cover_step742(lid, it, dry, st)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': cover step failed ({type(e).__name__}: {e})")
        try: genre_step761(lid, it, dry, st)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': genre step failed ({type(e).__name__}: {e})")
        try: tags_step752(lid, it, dry, st)  # F752
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': tags step failed ({type(e).__name__}: {e})")
        try:
            if series_step732(lid, it, ctx732, dry, st, True): series_step732(lid, it, ctx732, dry, st)  # F1565 review: the whole judgement (F1522, F1527, F858 were left out here, the book counted as judged by this version)
        except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': series fix failed ({type(e).__name__}: {e}) - again next run"); continue
        if (state.get(it['id']) or {}).get('iv') != ISBN_VERSION755:
            ivf_ = int((state.get(it['id']) or {}).get('ivf') or 0)
            try: iv_ok = isbn_pub_step755(lid, it, dry, st, ivf_)  # F755
            except Exception as e:
                iv_ok = False; logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': ISBN / publisher step failed ({type(e).__name__}: {e})")
            if not dry:
                if iv_ok: state.setdefault(it['id'], {})['iv'] = ISBN_VERSION755
                else: state.setdefault(it['id'], {})['ivf'] = ivf_ + 1
        if it['id'] in y833_ or (state.get(it['id']) or {}).get('yp') or none827_(lid, it):  # F827: every book without a year
            open_ = A.imprint_open1230(f"{lid}_{it['id']}", it['media']['metadata'].get('publishedYear'))
            try:
                na_ = A.HC_STATE.get('no_answer828', 0); f7_ = full(it['id']); t7_ = __import__('abs_series').expand_locks({t.strip() for t in f7_['media'].get('tags') or [] if isinstance(t, str)})
                if 'lock_all' in t7_ or year_step766(it['id'], f"{lid}_{it['id']}", f7_['media']['metadata'], t7_, it.get('path')):
                    st['year_twin'] = st.get('year_twin', 0) + 1
                    if not dry:
                        state[it['id']].pop('yp', None)
                        if 'lock_all' in t7_ or it['id'] in y833_ or open_: state[it['id']]['ya'] = now
                elif not dry and not A.HC_STATE.get('disabled'): state[it['id']]['ya'] = now - (29 * 86400000 if A.HC_STATE.get('no_answer828', 0) > na_ else 0)  # F827: refused - not in every run; no answer: tomorrow
            except Exception as e: logging.warning(f"   📕 '{it['media']['metadata'].get('title')}': year step failed ({type(e).__name__}: {e})")
        if not dry: state.setdefault(it['id'], {}).update(sv=SERIES_VERSION732, rv=program1291())
        if (sw_n_ := sw_n_ + 1) % 50 == 0:
            logging.info(f"📕 E-books: {sw_n_}/{len(sweep_)} known books looked through")  # F805
            if not dry: A.rw_json(state_file, state)
    if rules_ and not stop799:
        try: rules_pass1565([x for x in rules_ if x[1]['id'] not in done_ and (dry or (state.get(x[1]['id']) or {}).get('rv') != program1291())], state, ctx732, dry, st)
        except Exception as e: logging.warning(f"   📕 Rules of this version: failed ({type(e).__name__}: {e})")
    if not dry:
        A.rw_json(state_file, state)
        if _COVERLIST763['changed']: A.rw_json(os.path.join(A.SCRIPT_DIR, COVER_CHECK763), _COVERLIST763['d'])
        save_review755(all_, listed == set(lib_ids)); CT.save(dry)  # F1180: the pictures offered in this run
    try:
        if due: texts_(True)  # the books of this run: right already at the import
    except Exception as e: logging.warning(f"   📝 Descriptions: check failed ({type(e).__name__}: {e})")
    fresh_ = [(l_, i_) for l_, i_ in due if i_['id'] in new1105_ & closed803]; ids1105_ = None
    if fresh_:  # F1105
        keys_ = {f"{l_}_{i_['id']}" for l_, i_ in fresh_}
        try: keys_ = fresh_keys1105(fresh_, audio, by_title, links)
        except Exception as e: logging.warning(f"   📕 Audiobooks of the new e-books not found ({type(e).__name__}: {e}) - only the e-books are written")
        A.ONLY1105 = keys_
        logging.info(f"📕 E-books: series, numbers, titles and authors of the {len(fresh_)} new e-books against all books ... (20 - 40 s)")
        name_ = lambda: {f"{l_}_{i_['id']}": i_['media']['metadata'].get('title') for l_ in lib_ids for i_ in items(l_) if i_['id'] in new1105_}
        try:
            before_ = name_()
            if closing: closing()
            after_ = name_()
            for l_, i_ in fresh_:  # 'Shadows of the Empire: Star Wars Legends': Hardcover's book was no sure match until this step had cleaned the title
                k_ = f"{l_}_{i_['id']}"
                if A.HARDCOVER_ENABLED and not A.HC_STATE.get('disabled') and not (A.HC_CACHE.get(k_) or {}).get('id') and after_.get(k_) != before_.get(k_) and hc_step(l_, i_['id'], st) == 'pending' and not dry: state[i_['id']]['yp'] = True
        except Exception as e: logging.warning(f"   📕 Series & author task for the new e-books failed ({type(e).__name__}: {e})")
        try: first_steps1333(fresh_, lib_ids, state, faulty_, nb1102_, dry, st, listed == set(lib_ids))
        except Exception as e: logging.warning(f"   📕 Last steps of the new e-books failed ({type(e).__name__}: {e}) - the next run over the library")
        if new_only: ids1105_ = {k_.split('_', 1)[1] for k_ in keys_}
        else: A.ONLY1105 = None  # the passes of a full run are for every book
    bad1291_ = 0
    if not new_only or fresh_:
        try: series_spelling788([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], st, dry)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Series spelling failed ({type(e).__name__}: {e})")
        try: p847_ = [(l_, i_) for l_ in lib_ids for i_ in items(l_)]; any(not series_years847(p847_, st, dry) for _ in range(3))  # F847: a corrected year is the neighbour of the next one
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Years against the series failed ({type(e).__name__}: {e})")
        logging.info("   📕 Checking series, numbers and titles of all books against the kept answers ... (10 - 20 s)")
        try: own_titles852([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], st, dry)
        except Exception as e: bad1291_ += 1; logging.warning(f"   ⚠️ own series name in titles: {type(e).__name__}: {e}")
        try: fixed_series_pass860([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Fixed series list: failed ({type(e).__name__}: {e})")
        try: MF.run(A, sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st, only=ids1105_)  # F924-F937
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Main fields: failed ({type(e).__name__}: {e})")
        try:  # F1701: the range Hardcover has for a new book ('Legion' #1-3) is asked further down (ebook_numbers863) and kept: the same question a few steps earlier, once for all new ones
            if fresh_ and A.HARDCOVER_ENABLED and not A.HC_STATE.get('disabled') and (h1701_ := [int(h_) for l_, i_ in fresh_ if str(h_ := A.hc_facts(f"{l_}_{i_['id']}").get('id') or '').isdigit()]): hc_series863(h1701_)
        except Exception as e: logging.warning(f"   📕 Series of the new e-books at Hardcover: failed ({type(e).__name__}: {e})")
        try: SP.run(A, sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st, only=ids1105_)  # F1610-F1616
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Series proofs: failed ({type(e).__name__}: {e})")
        try: MF.isbn_volumes1311(A, sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st, only=ids1105_)  # F1311
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 One ISBN on two volumes: failed ({type(e).__name__}: {e})")
        try: audible_series905([(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], [(l_, i_) for l_ in lib_ids for i_ in items(l_)], dry, st)  # before the numbers and the twins: the e-books follow
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Series against Audible: failed ({type(e).__name__}: {e})")
        for l859_ in A.LIBRARY_IDS:
            try: number_pass859(l859_, items(l859_), dry, st)  # the audiobooks first: the e-books take their numbers
            except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Series numbers: failed ({type(e).__name__}: {e})")
        try: ebook_numbers863([(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Series against Hardcover: failed ({type(e).__name__}: {e})")
        try: sub_series1161([(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st, only=set(A.ONLY1105 or ()) if new_only else None)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Missing volumes of a series: failed ({type(e).__name__}: {e})")
        try: series_pass858([(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], ctx732, dry, st)  # fresh lists: series_spelling788 has just renamed series
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Series check: failed ({type(e).__name__}: {e})")
        try: web_pass861([(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Web versions: failed ({type(e).__name__}: {e})")
        all867_ = lambda: [(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)]
        try: user_alias_pass870(all867_(), dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Joined series: failed ({type(e).__name__}: {e})")
        try: first_series_pass1323(all867_(), dry, st, {i_['id'] for l_ in lib_ids for i_ in items(l_) if not (state.get(i_['id']) or {}).get('t')}, new1105_)  # before twin_pass1092: the e-book follows its audiobook
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Series like the other volumes: failed ({type(e).__name__}: {e})")
        try: side_credit_pass868(all867_(), dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Side credits: failed ({type(e).__name__}: {e})")
        try: same_title_pass867(all867_(), dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Same titles: failed ({type(e).__name__}: {e})")
        try: number_pass880(all867_(), dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   🔢 Series numbers: failed ({type(e).__name__}: {e})")
        try: clean_titles_pass879(all867_(), dry, st, new1105_)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Title cleaning: failed ({type(e).__name__}: {e})")
        try: year_pair_pass877(all867_(), dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📅 Years of both editions: failed ({type(e).__name__}: {e})")
        try: publisher_authors_pass904(all867_(), dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Publisher as author: failed ({type(e).__name__}: {e})")
        try: people_pass871([(l_, i_) for l_ in lib_ids for i_ in items(l_)], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Authors / narrators: failed ({type(e).__name__}: {e})")
        try: AN.run(A, sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_) if f"{l_}_{i_['id']}" not in faulty_], dry, st, [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)])  # F1351: after the authors above, whose kept answers name the roles
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Anthologies: failed ({type(e).__name__}: {e})")
        try: author_pass856([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], st, dry)  # F856
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Author order: failed ({type(e).__name__}: {e})")
        try:  # F1092: after every step that writes titles, authors, series or genres of an audiobook in here
            A.genres_late1332()  # F1332: the e-books take the cleaned genres
            a1092_ = {i_['path']: (l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)}; e1092_ = [(l_, i_) for l_ in lib_ids for i_ in items(l_)]; by1092_ = audio_index1092(a1092_)
            _AUDIO_BY750.clear(); _AUDIO_BY750.update(by1092_); index_hc833(a1092_.values()); genre_index1092(a1092_, e1092_)
            twin_pass1092(e1092_, a1092_, by1092_, links, journal, state, faulty_, dry, st)
            if fresh_: twin_years1333({f"{l_}_{i_['id']}" for l_, i_ in fresh_} - faulty_, e1092_, state, dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 E-books like their audiobooks: failed ({type(e).__name__}: {e})")
        try: series_years847([(l_, i_) for l_ in lib_ids for i_ in items(l_)], st, dry)  # F1333: once more ('My Bondage and My Freedom' 2018 -> 1855: the volume after it had its reprint's year until year_pair_pass877 above)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Years against the series failed ({type(e).__name__}: {e})")
        try: genre_pass985([(l_, i_) for l_ in lib_ids for i_ in items(l_) if f"{l_}_{i_['id']}" not in faulty_], dry, st)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Genres of the e-books failed ({type(e).__name__}: {e})")
        try: litrpg_pass846([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], st, dry)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 LitRPG genre failed ({type(e).__name__}: {e})")
        try: MF.nobody1017(A, sys.modules[__name__], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st)  # F1017
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Narrators without a name failed ({type(e).__name__}: {e})")
        try: MF.publishers(A, sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_) if f"{l_}_{i_['id']}" not in faulty_], [(l_, i_) for l_ in A.LIBRARY_IDS for i_ in items(l_)], dry, st, only={i_['id'] for _, i_ in fresh_} if new_only else None)  # F1010 - F1014, before the spelling
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Missing publishers failed ({type(e).__name__}: {e})")
        try: spelling_pass790([(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], st, dry)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📚 Publisher / narrator spelling failed ({type(e).__name__}: {e})")
        if new_only and getattr(getattr(A, 'YO', None), 'ENABLED', False):  # F851 / F1105: in a full run main() has it after this task
            try: origin_task851(list(A.LIBRARY_IDS) + list(lib_ids), dry)
            except Exception as e: bad1291_ += 1; logging.exception(f"Years of the originals failed: {e}"); A.TASK_FAILED.add('years of the originals failed')
    if not new_only or fresh_:
        # F1310: last of all, every title is settled; the closing steps above are the ones that clean it
        try: apple_text.run(sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_)], state, faulty_, dry, st, only={i_['id'] for _, i_ in fresh_} if new_only else None)
        except Exception as e: bad1291_ += 1; logging.warning(f"   📕 Texts from Apple Books: failed ({type(e).__name__}: {e})")
        try: folder_covers.run(A, sys.modules[__name__], [(l_, i_) for l_ in lib_ids for i_ in items(l_) if f"{l_}_{i_['id']}" not in faulty_], state, dry, st, only={i_['id'] for _, i_ in fresh_} if new_only else None)  # F1741
        except Exception as e: logging.warning(f"   🖼️ Covers in the book folders: failed ({type(e).__name__}: {e})")
    if not new_only:
        if not dry and not A.DRY_RUN:
            try:  # F796: the full field check of what ABS holds now
                import stock_check
                if stock_check.due(A, os.path.join(A.SCRIPT_DIR, stock_check.FILE)): stock_check.run(A, sys.modules[__name__], [(l_, i_) for l_ in dict.fromkeys(list(A.LIBRARY_IDS) + list(lib_ids)) for i_ in items(l_)], set(A.LIBRARY_IDS), os.path.join(A.SCRIPT_DIR, stock_check.FILE))
            except Exception as e: logging.warning(f"🔎 Full check failed ({type(e).__name__}: {e})")
    if not dry and not A.DRY_RUN:
        # F803: the state after this run is kept for a move of the files. The spelling passes write after a book was marked done - without this
        # every one of these books was due again (with Hardcover requests) in the next run
        for l_ in listed:
            try:
                its = items(l_)
                for it in its:
                    s_ = state.get(it['id']) or {}
                    if s_.get('t') and it['id'] not in open803 - closed803 and (it.get('updatedAt') or 0) > s_['t']: s_['t'] = int(it['updatedAt']) + 1000
                snapshot803(l_, its, state, dry, st, restore=False)
            except Exception as e: logging.warning(f"   📕 State of the e-books not kept ({type(e).__name__}: {e})")
        A.rw_json(state_file, state)
    if not new_only and not dry and not A.DRY_RUN: passes_done1291(bad1291_)  # F1291: before the files are read, that takes up to half an hour
    if text_ and not new_only: text_.stock()  # F1006
    if _KEEP855['hits']: st['hc_kept'] = _KEEP855['hits']  # F855: requests saved
    logging.info(f"📕 E-books done: {json.dumps(st, ensure_ascii=False)}")
    if new_only and fresh_: st['keys1105'] = sorted(keys_)  # main(): the authors of these books
    return st



# ---------------------------------------------------------------- F755 batch: title / subtitle / description / ISBN / publisher
# User 2026-12-21 (plan points 3-7, approved 'ja go'): the audiobook library's Audible-independent title / subtitle rules, a description
# without any audio reference or ad copy in the book's language, the e-book / print ISBN (never an audio edition's) and the e-book / print
# publisher (never the audiobook publisher). Field scan of 4,857 e-books: 876 without publisher, 117 with an audio publisher, 456 without
# ISBN, 7 broken ISBNs ('0000000000000', 'urn:isbn:...'), 164 without description (46 of them: the twin's text minus its recording
# sentences), 12 'Listen to ...' / 'With Ray Porter narrating' sentences, 5 descriptions in another language than the book.
ISBN_VERSION755 = 792  # state 'iv': the F755 ISBN / publisher / description-language step ran
# Description (two A3 checks, 2026-12-21): cutting single sentences out of the audiobook text left fragments and lost plot (37 of 100
# wrong); a broad word list ('listener', 'narrator', 'voices') also hit plots ('changed class to Listener', the novel's narrator) and
# truncated / junk OPF texts slipped in (12 of 61). Now: WHOLE texts only, a CLEAR audio signal decides (RE_AUDIO755), every candidate
# must be complete (no '...' end, no run-together words, no product-data / download junk), in the book's language and not much shorter
# than the current text. Order: the current text if clean, the e-book file's own OPF text, Hardcover's (sure match), the twin's text
# without its short audio-only paragraphs (credit / quote / note; a long mixed paragraph rejects it). Nothing clean -> unchanged + review.
RE_AUDIO755 = re.compile(
    r"(?i:audio\s*-?books?|\baudio\s+(?:edition|version|production|drama|adaptation|recording)|hörb[uü]ch|hörspiel|hörfassung|hörvergnügen|"
    r"hörgenuss|\bnarrated\s+by\b(?!\s+[^\W\d_]+,\s+who\b)|\bnarration\s+by\b|\bgelesen\s+von\b|\bgesprochen\s+von\b|\bun-?abridged\b|\bungekürzt|audiofile|"
    r"\baudies?\s+award|earphones?\s+award|theme\s+(?:music|tune)|narrator\s+(?:biography|list)|sound\s+design|soundbooth|full[- ]cast\s+"
    r"(?:recording|production|audio|performance|edition|dramati\w+)|cast\s+of\s+voices|listening\s+(?:experience|pleasure|event)|"
    r"happy\s+listening|\bhave\s+listened\b|\b(?:i|you|we)'ve\s+(?:already\s+)?listened\b|already\s+listened|\blisteners\b|running\s+time|"
    r"\blaufzeit\b|listening\s+to\s+this|you'?re\s+listening|available\s+in\s+audio|cast\s+of\s+narrators|designed\s+to\s+match\s+the\s+new\s+look|"
    r"\bleiht\b[^.!?]{0,80}\bstimme\b|\bbooklet\b)|(?<!his )(?<!her )(?<!its )(?<!their )\b[Nn]arrators?\s+[A-Z][a-z]+\s+[A-Z][a-z]+|"
    r"\b[Rr]ead\s+by\s+(?:[A-ZÄÖÜ]|award|acclaimed|the\s+author|none\s+other)|\b[Pp]erformed\s+by\s+[A-Z]|"
    r"\bAudible\b|℗|\(P\)\s*(?:19|20)?\d{0,2}|\b[A-Z][\w&]+\s+Audio\b|\bliest\s+[A-ZÄÖÜ]|\b[Ss]precher(?:in)?\b")
# junk that is no description (the review list) and messy text that is no good REPLACEMENT (markdown, links, bios, review walls)
RE_DESC_JUNK755 = re.compile(r"(?i)^\s*(?:paperback|hardcover|kindle edition|e-?book|mass market)\b[^.]{0,40}\bpages\b|downloaded from|z-lib|libgen|"
                             r"study guide|\bidentifier\s*:|epub verified|not allowed|watch a video|view our feature|\[source\]|_{4,}|^\s*summary\s*:")
RE_DESC_MESSY755 = re.compile(r"(?i)\bwww\.|https?://|\*\*|(?:^|\s)\*(?:\s|$)|editorial review\s*:|\babout the author\b|\|\|")
RE_BLOCK755 = re.compile(r'(<\s*/?\s*(?:p|br|div|li|ul|ol|h[1-6]|blockquote)\b[^>]*>)', re.I)


_NARR755 = {'rx': None}  # the twin's narrator names of the book being judged (set by isbn_pub_step755, cleared after)


def audio_free755(html):
    """True when the text has no clear audio signal (and names none of the twin's narrators: 'Stefan Kaminski leiht Kvothe ...')."""
    p_ = A._plain_text(html or '')
    return not RE_AUDIO755.search(p_) and not (_NARR755['rx'] and _NARR755['rx'].search(p_))


def _letters755(html): return len(re.findall(r'[^\W\d_]', A._plain_text(html or '')))


def desc_complete755(html):
    """No truncated / broken text: not ending in '...' / '…' or mid-word, no run-together sentences ('alive!These'), no junk lines."""
    p_ = A._plain_text(html or '').strip()
    if len(p_) > 200: p_ = re.sub(r"(?<=[.!?…]['’”\"])\s+The [A-Z][\w ]{2,45}$", '', p_)  # the source of the last quote ('... this fascinating tale.\' The Times Literary Supplement')
    if not p_ or re.search(r'[a-z,;:-]\s*$', p_): return False
    if A.cut944(p_): return False  # F944: '... But when you're...'
    if len(re.findall(r'[a-z][.!?][A-Z][a-z]', p_)) >= 2 or RE_DESC_JUNK755.search(p_): return False
    return True


def desc_ok755(html, lang, min_letters=150):
    """A description text good for the e-book: long enough, complete, no audio signal, in the book's language (English / German
    book: clearly that language), no reviews-only / stub / junk text."""
    if _letters755(html) < min_letters or not audio_free755(html) or not desc_complete755(html): return False
    l_ = A.map_language(lang) if lang else None
    if l_ in ('English', 'German') and A.text_language(A._plain_text(html)) != l_: return False
    try:
        if A.description_junk(html) or A.description_is_reviews(html) or A.description_stub(html): return False
    except Exception: return False
    return True


RE_READER1483 = re.compile(r'(?i)^\W*(?:(?:über )?(?:der|die|den) (?:sprecher|vorleser|erzähler)(?:in)?|(?:about )?the narrators?)\s*:')
RE_TELLER1483 = re.compile(r'(?i)^\W*(?:(?:der|die) erzähler(?:in)?|the narrators?)\s*:')  # may be a figure of the novel: only with a word about the recording


def twin_paragraphs755(html):
    """The twin's text without its audio-only paragraphs -> text or '' (rejected). A paragraph with an audio signal goes when it is short
    (< 300 characters: a credit, a theme-tune line, a narrator quote) or a quote / attribution; a LONGER mixed paragraph (plot + recording)
    rejects the whole text (cutting inside it loses plot or leaves fragments). The first kept paragraph must start a sentence."""
    parts, cur = [], ''
    for chunk in RE_BLOCK755.split(str(html or '')):
        if RE_BLOCK755.fullmatch(chunk or ''): parts.append((cur, chunk)); cur = ''
        else: cur += chunk or ''
    parts.append((cur, ''))
    out, dropped, about_ = [], False, False
    for text, tag in parts:
        p_ = A._plain_text(text)
        # ... and the heading may stand on a line of its own ('<p><b>Der Sprecher: </b><br />Der Schauspieler ...</p>', so it is at Audible): the lines below it go with it, to the end of the paragraph or the next empty line
        if about_ and p_.strip(): about_ = bool(re.match(r'(?i)<\s*br', tag)); out.append(('', '' if about_ else tag)); continue
        about_ = False
        # F1483 ('Tintenherz': 'Der Sprecher: ... Rainer Strecker ... entführt seine Zuhörer ... Ulrich Maskes Musik ...'): a paragraph under that heading is all about the reader; one sentence of it without a clear word threw the whole text away
        if RE_READER1483.match(p_) and (not RE_TELLER1483.match(p_) or not audio_free755(text)): dropped, about_ = True, p_.rstrip().endswith(':') and bool(re.match(r'(?i)<\s*br', tag)); out.append(('', '' if about_ else tag)); continue
        if p_ and not audio_free755(text):
            sents_ = [x for x in re.split(r'(?<=[.!?])\s+(?=["“„»\'‘(]?[A-ZÄÖÜ])', p_) if len(x.split()) >= 4]
            if re.match(r'^\s*["“„»\'‘]', p_) or all(not audio_free755(x) for x in sents_):
                dropped = True; out.append(('', tag)); continue
            return ''  # a paragraph with plot AND recording: no cut (plot would be lost or left as a fragment)
        out.append((text, tag))
    if not dropped: return html
    t2 = ''.join(a + b for a, b in out)
    t2 = re.sub(r'(?i)<(p|div|li|blockquote)\b[^>]*>\s*</\1>', '', t2)
    t2 = re.sub(r'(?i)(?:<br\s*/?>\s*){3,}', '<br><br>', t2)
    t2 = re.sub(r'(?i)^(?:\s*<br\s*/?>)+|(?:<br\s*/?>\s*)+$', '', t2).strip()
    first = A._plain_text(t2)[:1]
    return t2 if first and not first.islower() else ''


# review: 'liest' only with 'Band N' ('Anna liest Das Tagebuch der Anne Frank und ...' is plot) - or the twin's narrator reads (checked in the function)
RE_REC820 = re.compile(r"^(?:[A-ZÄÖÜ][\w.'’-]+ ){1,3}liest (?:auch )?Band \d+\b|^(?:Read|READ|Narrated|Performed|Gelesen|Ungekürzt gelesen|Vorgelesen) (?:by|BY|von)\b|"
                       r"^(?:Now )?available on Audible\b|^Audible listeners agree|^(?:An?|The) [\w ]*Audio production\b|^\([Pp]\) ?\d{4}\b|\bungekürzte[rn]? Lesung[.!]$", re.I)


ABBR820 = r'Dr|Mr|Mrs|Ms|St|Prof|Hr|Fr|Jr|Sr|Nr|No|Vol|Bd|vs'


def audio_sentences820(html, lang):
    """F820 (2026-12-22, seven Harry Potter e-books: 'Rufus Beck liest Band 3 von Harry Potter. Natürlich weiß Harry ...'): plot and recording in
    ONE paragraph - only whole sentences about the recording go (at most 40 words each, at most a third of the text, never half a sentence, never
    across a tag). -> text or '' (nothing to cut / the rest is no clean text)."""
    if not html or audio_free755(html): return ''
    out, plain = html, A._plain_text(html)
    for s_ in re.split(r'(?<=[.!?…])\s+(?=["“„»\'‘(]?[A-ZÄÖÜ])', re.sub(r'<[^>]+>', '\n', html).replace('\n', ' \n ')):
        for x in (y.strip() for y in s_.split('\n')):
            if not x or audio_free755(x): continue
            nr_ = _NARR755['rx'].match(x) if _NARR755['rx'] else None
            if not (RE_REC820.search(x) or nr_ and re.match(r' liest\b', x[nr_.end():])) or re.search(r'\b(?:[A-ZÄÖÜ]|' + ABBR820 + r')\.$', x): return ''  # not clearly only the recording / cut at an initial ('narrator R.C. Bray')
            if len(x.split()) > 40 or not re.search(r'[.!?…]["”“»’)]?$', x) or not re.match(r'["“„»\'‘(]?[A-ZÄÖÜ]', x) or out.count(x) != 1: return ''
            i = out.index(x); before = re.sub(r'<[^>]+>\s*$', '\n', out[:i]).rstrip(' ')
            if re.search(r'\b(?:' + ABBR820 + r')\.$', before): return ''  # 'Dr. Smith liest Band 3.': 'Dr.' stayed behind
            if re.match(r'(?i)(?:read|performed)\b', x) and re.search(r"(?i)\b(?:is|was|were|are|has|had|have|tells?|follows?|play|novel|story|book)\b", x): return ''  # 'Performed by Shakespeare's company in 1603, the play was ...'
            if re.match(r"\s*(?:He|She|They|His|Her|Their|Er|Sie|Seine?|Ihre?)\b", out[i + len(x):]): return ''  # 'Read by Ann Lee. She won ...': the next sentence hangs on this one
            if before and not re.search(r'(?:\n|[.!?…]["”“»’)]?)$', before): return ''  # 'Dr. Smith liest ...': the split was no sentence start
            out = out[:i] + out[i + len(x):].lstrip(' ')
    out = re.sub(r'(?i)<(p|div|b|i|em|strong)\b[^>]*>\s*</\1>', '', out); out = re.sub(r'(?i)^(?:\s*<br\s*/?>)+|(?:<br\s*/?>\s*)+$', '', out).strip()
    return out if out != html and desc_ok755(out, lang) and _letters755(out) >= 0.66 * len(re.sub(r'\W', '', plain)) else ''


def open_quote831(h):
    """A quote the cut went through ('"A triumphant close …', "'This is one of Pratchett's best books.") goes with its rest (300 characters at most)."""
    t = re.sub(r'<[^>]+>', lambda m: ' ' * len(m.group(0)), h)
    m = (re.search(r'“[^”“"]*$', t) if '”' in t or '„' not in t else None) or re.search(r'„[^“”]*$', t) or (re.search(r'"[^"]*$', t) if t.count('"') % 2 and not re.search(r'[“„]', t) else None) \
        or re.search(r"(?:(?<=\s)|^)['‘]\s?(?=[A-ZÄÖÜ])(?:(?![\w.!?…,]['’](?!\w)).)*$", t, re.S)
    return h[:m.start()].rstrip() if m and 0 < len(t) - m.start() <= 300 else h


def audio_tail831(html, lang):
    """F831 (check 2026-12-22: seven e-books without a text although the recording has one - its last sentence is '... now available in paperback,
    ebook, and audiobook!'): a recording's text whose first sentence about the recording starts in the last third -> the text up to there, else ''."""
    h = re.sub(r'(?i)</?(?:span|a|font)\b[^>]*>', '', html or ''); n_ = len(re.sub(r'<[^>]+>', '', h))
    if not n_ or audio_free755(h): return ''
    # no sentence end: 'Den 9. Rath-Roman ... liest', 'Dr. Smith', 'R. C. Bray'
    ends = [0] + [m.end() for m in re.finditer(r'[.!?…]["”“»’)]?(?:\s*<[^>]+>)*(?:\s+|$)|</p>|<br\s*/?>', h) if not (m.group(0)[0] == '.' and '<' not in m.group(0) and re.search(r'\b(?:\d{1,3}|[A-ZÄÖÜ]|' + ABBR820 + r')$', h[:m.start()]))]
    if ends[-1] < len(h): ends.append(len(h))
    for a, b in zip(ends, ends[1:]):
        if audio_free755(h[a:b]): continue
        if len(re.sub(r'<[^>]+>', '', h[:a])) < n_ * 0.66: return ''
        out = h[:a].rstrip()
        if re.match(r'(?:\s*<[^>]+>)*\s*[-–—]\s*\w', h[a:b]): out = re.sub(r'(?:\s*<[^/>]+>)*\s*["“„][^"“”„<]{3,300}["”“](?:\s*<[^>]+>)*$', '', out).rstrip()  # a quote whose source line went
        if re.search(r'\b(?:[A-ZÄÖÜ]|' + ABBR820 + r')\.$', re.sub(r'<[^>]+>', '', out)): return ''  # cut at an initial / 'Dr.'
        out = open_quote831(out)
        for t_ in ('i', 'b', 'em', 'strong', 'u', 'li', 'ul', 'ol', 'blockquote', 'p', 'div'):  # tags the cut left open
            out += f'</{t_}>' * max(0, len(re.findall(rf'(?i)<{t_}\b[^>]*>', out)) - len(re.findall(rf'(?i)</{t_}>', out)))
        out = re.sub(r'(?i)<(p|div|b|i|em|strong)\b[^>]*>\s*</\1>', '', out); out = re.sub(r'(?i)(?:<br\s*/?>\s*)+$', '', out).strip()
        return out if desc_ok755(out, lang) else ''
    return ''


RULES1115 = 1  # again1115: raise it when own_text1115 learns something
RE_FRACTION1116 = re.compile(r'\b(\d+)(?:\s+(1/2|1/3|2/3|1/4|3/4)(?![\d/])|\s*([½⅓⅔¼¾]))')


def own_text1115(html, lang):
    """F1115: the book's own text, only its closing lines are about the recording (F831) or advertising (settle.own_tail) -> the text before them, or ''."""
    t = RL.own_tail(html)
    if not t or not desc_ok755(t, lang): t = audio_tail831(html, lang)
    return no_reader1120(t, lang)


def no_reader1120(t, lang):
    """F1120: a shortened text that still ends with sentences about the reader loses them, too - when a full description is left."""
    return r if t and (r := RL.reader_tail(t)) and desc_ok755(r, lang) else t


def desc_choice755(cur, lang, opf='', hc='', twin=''):
    """-> (new description text without rating block or None = keep the current one, reason, review reason or None).
    cur / twin: HTML with or without the rating block; opf: the file's description; hc: Hardcover's plain text."""
    c_ = A.strip_rating_block(cur or '')
    if desc_ok755(c_, lang):
        p_ = A.strip_promo_lead(c_) or c_
        return (p_, 'ad lead removed', None) if A.normalize_desc(p_) != A.normalize_desc(c_) and desc_ok755(p_, lang) else (None, '', None)
    hc_h = ('<p>' + '</p><p>'.join(__import__('html').escape(x.strip()) for x in re.split(r'\n\s*\n', hc) if x.strip()).replace('\n', '<br>') + '</p>') if str(hc or '').strip() else ''
    tw_ = (twin_paragraphs755(A.strip_rating_block(twin)) or audio_tail831(A.strip_rating_block(twin), lang)) if twin else ''  # F831
    # a candidate must not be much shorter than the current text's clean part (a tagline instead of the plot)
    keep_ = _letters755(twin_paragraphs755(c_) or '') if A._plain_text(c_) else 0
    need_ = min(int(keep_ * 0.6), 600)
    for name, cand in (("Hardcover's", hc_h), ("Apple Books'", opf), ("the audiobook's (audio paragraphs out)", tw_)):
        cand = A.strip_rating_block(str(cand or '')).strip()
        if cand and desc_ok755(cand, lang) and _letters755(cand) >= need_ and not RE_DESC_MESSY755.search(A._plain_text(cand)):
            cand = A.strip_promo_lead(cand) or cand
            if A.normalize_desc(cand) == A.normalize_desc(c_): return None, '', None
            why = 'empty' if not A._plain_text(c_) else 'speaks of the audiobook' if not audio_free755(c_) else 'wrong language / junk / incomplete'
            return cand, f"description ({why}) -> {name} text", None
    if c820_ := no_reader1120(audio_sentences820(c_, lang), lang): return c820_, 'description (speaks of the audiobook) -> the own text without those sentences', None  # F820
    if o1115_ := own_text1115(c_, lang): return o1115_, 'description -> the own text without its closing lines (recording / advertising)', None
    p_ = A._plain_text(c_)
    if not p_: return None, '', None  # nothing anywhere: stays empty (Open Library: no_hc734)
    if not audio_free755(c_): return None, '', 'description speaks of the audiobook; no clean text found (file / Hardcover / twin)'
    if (dl_ := desc_lang_wrong755(c_, lang)): return None, '', f"description is {dl_}, the book {A.map_language(lang)}; no text in the book's language found"
    if RE_DESC_JUNK755.search(p_) or A.description_junk(c_) or _letters755(c_) < 40: return None, '', 'description is junk / too short; no clean text found'
    if A.description_stub(c_): return None, '', 'description is only a publisher stub (no plot); no clean text found'
    return None, '', None


def desc_lang_wrong755(desc, lang):
    """'English' / 'German' book whose description text is clearly in another language -> that language, else None."""
    l_ = A.map_language(lang) if lang else None
    if l_ not in ('English', 'German'): return None
    tl = A.text_language(A.strip_rating_block(str(desc or '')))
    return tl if tl and tl != l_ else None


RE_EDITION_CUT755 = re.compile(r'(?i)edition|ausgabe|auflage|unabridged|ungekürzt|narrated|full[- ]cast|dramati|binaural|signature performance')


RE_SUB_PROMO761 = re.compile(r"(?i)\bthat inspired\b|\baudio (?:collection|edition)\b|^(?:the )?(?:#?1 )?(?:new york times |sunday times |international )?bestsell(?:er|ing)\b[^:]{0,40}$")
_LABEL761 = frozenset(('mystery mysteries thriller a an the of in and from der die das des den dem ein eine aus zur zum novel novels book books volume vol band buch teil part roman romane trilogy '
                       'series saga cycle sequence chronicle chronicles universe novella story tale reihe serie zyklus trilogie first second third fourth fifth sixth seventh '
                       'eighth ninth tenth one two three four five six seven eight nine ten i ii iii iv v vi vii viii ix x').split())


# F830 ('Die Elfen' with the subtitle 'Discworld Novel 33'): '<Name> Novel <number>' is always a series label, also when the book is not in that series
RE_SUB_LABEL830 = re.compile(r"(?i)(?:an? |the )?[\w'’.& -]{3,40} (?:novel|roman) (?:no\.? ?|#)?\d{1,3}")
RE_TEXT_TITLE830 = re.compile(r"(?<![A-Z] )\b([A-Z][A-Z'’]+(?: [A-Z'’]+)+) is the (?:first|second|third|fourth|fifth|sixth|final|last) (?:[\w-]+ )?(?:part|book|volume|novel|instal?lment|title|entry)\b")


def foreign_text830(desc, title, series=''):
    """F830 ('In the City of Men' with the text 'SHIP OF MAGIC is the first part of the Liveship Traders'): the text introduces another book by its title in
    capitals and never names this one -> that title, else ''. Only in the opening sentence: 'KAEL STORM is the last dragon rider' is plot, a later
    'ICE STORM is the next book' an ad behind the right text."""
    t = A._plain_text(A.strip_rating_block(desc or '')); m = RE_TEXT_TITLE830.search(t)
    if not m or m.start() > 200 or re.search(r'[a-z]{3}[.!?]\s', t[:m.start()]) or not core_title(title) or RE_OTHER825.search(title): return ''
    o, f = fold(m.group(1)), fold(t)
    return '' if core_title(title) in f or o in fold(title) or o in fold(series) or fold(title) in o else m.group(1)


_SIB1240 = {}  # series key -> [(number, title, description)] of all e-books and audiobooks (run_task)
RE_PREQUEL1240 = re.compile(r"(?i)^\W*(?:in )?this (?:[\w'’-]+ ){0,2}prequel (?:episode|story|novella|novel|adventure|tale)\b")
RE_NTH1240 = re.compile(r"(?i)\bthis (second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth) (?:novel|book|volume|instal?lment)\b")
RE_SET1240 = re.compile(r"(?i)\bcomplete (?:e-?book |digital |boxed |box )?(?:collection|set|bundle) (?:which |that )?(?:includes|contains|features|collects)\b")


def index1240(pairs):
    """[(library, item)] -> _SIB1240"""
    _SIB1240.clear()
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}
        for n_, q_ in eb_series849(m, l_): _SIB1240.setdefault(series_key732(n_), []).append((A.num849(q_), m.get('title') or '', m.get('description') or ''))


def sibling_text1240(desc, title, series):
    """F1240: the text says itself that it is about ANOTHER book of the series -> that title, else ''. series: [(name, number)]. Three proofs, nothing else (volumes of one series always look alike): 'In this prequel episode'
    on the volumes 1-3, with four names (half of all in it) out of the text of the prequel that stands here ('His Dark Materials'); 'This second novel begins' on volume 1, with the text of volume 2 ("Miss Peregrine's Home for Peculiar
    Children"); 'this complete e-book collection which includes: A, B and C' on a single volume that is none of them ('The Lost Sisters')."""
    p = A._plain_text(A.strip_rating_block(desc or '')).strip()
    if not p or not series or not (RE_PREQUEL1240.search(p) or RE_NTH1240.search(p) or RE_SET1240.search(p)): return ''
    names = lambda t: set(re.findall(r"(?<=[a-z,;] )[A-Z][a-zà-ÿ]{4,}", t)); f = fold(p)
    for n_, q_ in series:
        sib = [x for x in _SIB1240.get(series_key732(n_)) or () if x[1] and fold(x[1]) != fold(title)]; q = str(q_ or '').strip(); r_ = re.match(r'(\d+)(?:\.0)?(\s*[-–]\s*\d+)?$', q)
        if r_ and int(r_[1]) >= 1 and RE_PREQUEL1240.search(p) and (fold(title) not in f or fold(title) in fold(n_)):  # a prequel trilogy's own volume 1 names itself
            own = {w for x in (title, n_) for w in str(x).split()}; mine = names(p) - own
            for k, t, d in sib:
                if k is not None and 0 < k < 1 and len(b_ := mine & names(A._plain_text(A.strip_rating_block(d)))) >= 4 and 2 * len(b_) >= len(mine): return t
        if r_ and not r_[2] and (m := RE_NTH1240.search(p)):
            k_ = 2 + 'second third fourth fifth sixth seventh eighth ninth tenth'.split().index(m[1].lower())
            for k, t, d in sib if k_ != int(r_[1]) else ():
                if k == k_ and RL.same_text(p, A._plain_text(A.strip_rating_block(d))): return t
        if (m := RE_SET1240.search(p)) and A.num849(q) is not None and not RE_OMNI759.search(str(title)) and fold(title) not in f:
            in_ = list(dict.fromkeys(t for k, t, _ in sib if k is not None and k != A.num849(q) and len(fold(t)) >= 6 and fold(t) in fold(p[m.end():m.end() + 200])))
            if len(in_) >= 2: return ', '.join(in_)
    return ''


RE_NOVEL_OF1371 = re.compile(r'(?i)((?:eine?\s+|an?\s+)?(?:roman|novel)\s+(?:aus|from|of|in)\s+.+?)\s+(?:von|by)\s+\S.*')


def sub_series761(sub, series):
    """The subtitle only says which series the book is in: 'A Discworld Novel', 'Discworld Novel 33', 'The Black Magician Trilogy', 'Book III
    of the Fitz and the Fool trilogy', 'Discworld: The Witches Collection' (a shop collection). A subtitle with a word of its own stays.
    F1371 ('Die Stadt der Träumenden Bücher': 'ein Roman aus Zamonien von Hildegunst von Mythenmetz', its invented author): the credit behind such a line is no word of its own."""
    if m_ := RE_NOVEL_OF1371.fullmatch(str(sub or '').strip()): sub = m_[1]
    ap_ = lambda x: re.sub('[’‘]', "'", str(x or ''))  # F936: "Old Man's War, Book 5" in the series 'Old Man’s War'
    ws = fold(ap_(sub)).split()
    for n in [ap_(x.get('name')) for x in series or [] if x.get('name')]:
        nw = [w for w in fold(re.sub(r'\s*[(\[].*$', '', n)).split() if w not in ('the', 'a', 'series', 'saga', 'trilogy')]
        if not nw or not set(nw) <= set(ws): continue
        if not [w for w in ws if w not in nw and w not in _LABEL761 and not w.isdigit()]: return True
        if re.match(r'(?i)^' + re.escape(' '.join(nw)) + r'\b', ' '.join(w for w in ws if w != 'the')) and ws[-1] == 'collection' and ':' in str(sub): return True
    return False


RE_TAIL790 = re.compile(r"(?i)\s*(?:\[(?:complete|completed|finished)\]|:\s*a (?:novel|novella|thriller)|"
                        r"(?::|\s[-–—])\s*(?:ein )?(?:(?:fantasy|kriminal|psycho|science[- ]fiction)-?)?(?:roman|thriller|krimi))\s*$")  # F852: 'Echsengötter: Roman'
_GENRE790 = set('a an epic slice of life progression fantasy litrpg gamelit isekai cultivation cozy cosy adventure system apocalypse dungeon core portal romantasy and'.split())


def title_tail790(t, lang=None):
    """F790: 'Malibu Rising: A Novel', '... Volume 13 [Complete]' -> cut; 'Flockbound: A Slice of Life, Progression Fantasy' -> the tail (genre
    words only, two or more) is the subtitle."""
    # review F852: 'New Promises: Roman' - in an English title Roman is a man's name
    if (c := RE_TAIL790.sub('', t)) != t and not (lang_of(lang) == 'english' and re.search(r'(?i)(?:roman|krimi)$', t.strip())): return c
    h, sep, tail = t.rpartition(': ')
    ws = re.findall(r'[a-z]+', tail.lower())
    return (h, tail) if sep and len(ws) >= 3 and set(ws) <= _GENRE790 and {'fantasy', 'litrpg', 'gamelit', 'adventure', 'progression'} & set(ws) else t


def title_rules755(title, series, authors=(), lang=None, subtitle=''):
    """_title_rules755, the same texts answered from memory (F1092: a full run asks for every pair of editions twice)."""
    t_ = lambda x: x if x is None else str(x)
    up, why = _title_rules1092(t_(title), tuple((t_(n), t_(q)) for n, q in series or []), tuple(a for a in authors or [] if a), t_(lang), t_(subtitle)); return dict(up), list(why)


@functools.lru_cache(maxsize=32768)
def _title_rules1092(title, series, authors, lang, subtitle): return _title_rules755(title, series, authors, lang, subtitle)


def _title_rules755(title, series, authors=(), lang=None, subtitle=''):
    """The audiobook library's Audible-independent title / subtitle rules on an e-book -> ({'title': .., 'subtitle': ..} changes, reasons).
    series: [(name, sequence)]. A tagline / genre tail moves to an EMPTY subtitle only (never over a real one); a cut that would leave
    under 2 letters is not made. Every function is the audiobook one (same result on the twin's already clean title: no ping-pong)."""
    t0 = re.sub(r'\s+', ' ', str(title or '')).strip(); s0 = re.sub(r'\s+', ' ', str(subtitle or '')).strip()
    if not t0: return {}, []
    ser = [{'name': n, 'sequence': q} for n, q in series or [] if n]
    au = [a for a in authors or [] if a]
    l_ = A.map_language(lang) if lang else None
    t, s, why = t0, s0, []

    def ok(x): return isinstance(x, str) and len(re.findall(r'[^\W\d_]', x)) >= 2

    def step(name, fn):
        nonlocal t, s
        try: r = fn()
        except Exception as e:
            logging.debug(f"title rule {name} failed on '{t}': {type(e).__name__}: {e}"); return
        if isinstance(r, tuple):
            h_, tag_ = (r + (None, None))[:2]
            if not ok(h_) or h_ == t: return
            if tag_ and not s and isinstance(tag_, str) and ok(tag_): s = tag_.strip()
            elif tag_ and s and fold(tag_) != fold(s): return  # a real subtitle exists: the tagline has no place, the title stays
            t = h_.strip(); why.append(name)
        elif ok(r) and r != t:
            t = r.strip(); why.append(name)
    if s and (sub_series761(s, ser) or RE_SUB_PROMO761.search(s) or RE_SUB_LABEL830.fullmatch(s)): s = ''; why.append('subtitle is a series label / promo')
    # the subtitle first: a cleaned subtitle that equals the title's tagline lets the title lose it in the SAME pass (idempotent)
    if s:
        try: p_ = A.promo_sub667(s, au)
        except Exception: p_ = None
        if p_ is not None and p_ != s: s = p_; why.append('promo subtitle')
    if s:
        try: p2 = A.sub_new647(s, ser, au, None, t)
        except Exception: p2 = None
        if p2 is not None and p2 != s: s = p2.strip(); why.append('shop subtitle')
    step('genre label', lambda: re.sub(r'(?i)(?<=\))\s+(?:LitRPG|GameLit)(?:\s+Series)?\s*$', '', t))  # F824: 'Aces High (Reality Benders Book #6) LitRPG Series'
    step('edition marker', lambda: A.title_edition580(t))
    cut_ = A.title_edition_cut639(t, l_)
    if ok(cut_) and cut_ != t and t.startswith(cut_) and RE_EDITION_CUT755.search(t[len(cut_):]): t = cut_.strip(); why.append('edition note')
    if ser:
        step('own series bracket', lambda: (A.own_bracket651(t, ser) or (None,))[0])  # [1] = an alternative title, no tagline
        step('own number bracket', lambda: A.own_num_bracket654(t, ser))
        step('own volume bracket', lambda: A.own_vol_mid655(t, ser))
        step('own series tail', lambda: A.title_series_tail(t, ser))
        step('zero-padded number', lambda: A.unpad_title_number(t, ser))
        # F797 ('Judicator Jane 08', #8): at the end of the title no volume word is needed when it is the book's own number
        step('zero-padded number', lambda: re.sub(r'(?<=[^\W\d])\s+0+(\d{1,2})$', lambda m: ' ' + m.group(1) if any(num(x['sequence']) == m.group(1) for x in ser) else m.group(0), t))
    step('title twice', lambda: A.dup_head656(t))
    step('KDP keyword title', lambda: A.pipe_title656(t))
    step('capitals', lambda: A.caps_title654(t, l_))
    step('credit / format junk', lambda: A.title_junk667(t, au, ser, l_))
    step('genre tagline', lambda: A.title_tagline579(t, ser))
    step('title tail', lambda: title_tail790(t, l_))
    up = {}
    if t != t0: up['title'] = t
    if s != s0: up['subtitle'] = s
    return up, why


RE_AUDIO_PUB755 = re.compile(r'(?i)\baudio\b|\baudible\b|hörbuch|hoerbuch|hörverlag|hoerverlag|hörspiel|\btantor\b|\bbrilliance\b|recorded books|'
                             r'\bdreamscape\b|soundbooth|graphic ?audio|\boakhill\b|\bbolinda\b|w\.? ?f\.? howes|naxos audio|audiobooks?\b')
RE_PUB_UNKNOWN755 = re.compile(r'(?i)^\s*(?:unknown|n/?a|none|null|-|\?+|publisher|unbekannt|self[- ]?published|epublibre|epub ?bud.*|calibre.*|(?:www\.)?[\w-]+\.(?:cc|ru|to))\s*$|elib\.cc|epubbud'
                                r'|^\s*(?:(?!10-18\s*$)\d[\d\-]{4,}\s*$|\d{8}-|13insurgentes\b)')  # F824: '7-09999', '20211102-dioptra ...', file-share names
# F921 (e-books of 2026-12-23): firms that bind other houses' paperbacks for libraries ('Paw Prints' on The Tommyknockers, 'San Val, Incorporated' on Mortalis) never publish an
# e-book; and words that are no publisher: a converter's program, a file-share name, 'anonymous', the series' own name ('Hell Divers Series, 5')
RE_PUB_NONE921 = re.compile(r'(?i)^\s*(?:(?:san val|paw prints|turtleback|perfection learning|tandem library|demco media)\b.*|baker & taylor, cats|anonymous|not avail(?:able)?\.?|thriller|\* clean text|'
                            r'acrobat distiller\b.*|a cognizant original\b.*|chenjin5\.com\b.*|cj5(?:_\d+)?|.+\bseries, \d+|'
                            r'smashwords\b.*|draft2digital\b.*|publishdrive\b.*|lightning source\b.*|mobileread|netseeker|\[[^\[\]]*\])\s*$')  # F981: distributors, a print shop, file-share names, a catalogue's place
_PUB_NAMES761 = {}  # F761: publisher key -> the spelling most e-books use ('Del-Rey' / 'Del Rey', 'ORION' / 'Orion')


def pub_key761(p): return re.sub(r'^the', '', re.sub(r'[\W_]+|®|™', '', fold(str(p or '').replace('&', ' and ').replace('’', "'"))))


_CITY897 = r"(?:new york(?:,? n\.?y\.?)?|london|oxford|boston|toronto|chicago|philadelphia|san francisco|cambridge|berlin|m(?:ü|ue)nchen|frankfurt(?: am main)?|hamburg|k(?:ö|oe)ln|stuttgart|z(?:ü|ue)rich)"
RE_PUB_CITY897 = re.compile(rf'(?i)^(?:{_CITY897}\s*[:;]\s+)+')  # also 'London ; New York : Routledge' in one go
RE_PUB_ABBR897 = r'\b(?:inc|co|corp|ltd|llc|bros|pub|publ|cie|gmbh|sons|u\.?s\.?a)\.'


def pub_catalogue897(p):
    """F897 (300 books read 2026-12-22): a library catalogue's line ('New York : Little, Brown, 2006.', 'London : Arrow, 1998, c1997') -> the publisher in it; a rights
    note or a web address behind the name goes ('Simon and Schuster Inc. All rights reserved.' keeps its 'Inc.'); a bare web address is no publisher -> ''."""
    x = str(p or '').strip()
    if re.fullmatch(r'(?i)(?:https?://|www\.)\S+', x): return ''
    # F921 (all 942 publishers read 2026-12-23): a shop's catalogue code ('d-Heyne TB', 'A&U - Connelly'), an edition note / date / file-share name behind the name
    x = re.sub(r'^d-(\S.*?)\s+(?:TB|HC)$', r'\1', x); x = re.sub(r'^A&U - \S.*$', 'Allen & Unwin', x)
    x = re.sub(r'(?i)\s*;\s*(?:\d+(?:st|nd|rd|th)|new ed)\s+edition$|\s+(?:19|20)\d\d-\d\d-\d\d$|\s*,\s*elib\.cc$', '', x) or x
    y = re.sub(rf'(?i)({RE_PUB_ABBR897})?[\s,.;]*\ball rights reserved\b.*$', r'\1', x); y = re.sub(r'(?i)\s*\((?:https?://|www\.)[^)]*\)\s*$', '', y)
    c = RE_PUB_CITY897.sub('', y); y2 = re.sub(r'(?i)(?:,\s*\[?(?:c|©|p)?\s*(?:1[89]|20)\d\d\]?)+\s*\.?\s*$', '', c)
    if c != y and y2 == c and y2.endswith('.') and not re.search(rf'(?i){RE_PUB_ABBR897}$', y2): y2 = y2[:-1]  # 'New York : Ballantine Books.'
    return y2.strip() or x


def publisher_clean755(p):
    """A publisher in tidy form (entities, spaces, a '(CD)' tag off) -> (text, kind) with kind 'audio' (an audiobook publisher: wrong on an
    e-book), 'unknown' (a placeholder word) or 'ok'; ('', 'empty') for none."""
    x = re.sub(r'\s+', ' ', __import__('html').unescape(str(p or ''))).strip()
    x = A.PUB_FORMAT_TAG_RE.sub('', x).strip()
    if not x: return '', 'empty'
    if not pub_catalogue897(x): return x, 'unknown'  # F897: a bare web address ('www.royalroad.com') is taken off like a placeholder word
    x = pub_catalogue897(x)
    if RE_PUB_UNKNOWN755.match(x) or RE_PUB_NONE921.match(x) or A.placeholder_publisher(x): return x, 'unknown'
    if RE_AUDIO_PUB755.search(x): return x, 'audio'
    return _PUB_NAMES761.get(pub_key761(x), x), 'ok'


def pub_none981(lid, it):
    """F981 on a listed item (the listing holds names as text)."""
    m = (it.get('media') or {}).get('metadata') or {}; f = lambda k: [x.strip() for x in str(m.get(k) or '').split(', ') if x.strip()]
    return bool(m.get('publisher')) and A.publisher_none981(m['publisher'], {**m, 'series': [n for n, _ in A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid))], 'authors': f('authorName'), 'narrators': f('narratorName')})


def pub_back921(key, it, p):
    """F921: a publisher this tool has replaced stands there again (ABS read the file once more) - looked at again although it was looked at once (F824's 'pb'). Not a locked one, nor when
    you undid a publisher here (it would be asked for in every run). Review: also when another step had filled the emptied one since ('Paw Prints' -> '' -> 'Scribner' -> 'Paw Prints')."""
    j = A.journal_last(key, 'publisher') or {}; tags = {t.strip() for t in (it.get('media') or {}).get('tags') or [] if isinstance(t, str)}
    return bool(j) and not str(j.get('source') or '').startswith(('manual', 'applied:', 'review', 'book_page')) and p != str(j.get('new') or '') and not A._UNDONE_VAL.get((key, 'publisher')) and not {'lock_all', 'lock_publisher', 'lock_metadata'} & __import__('abs_series').expand_locks(tags)


def foreign_pub824(pub, isbn):
    """F824 (check 2026-12-22: 'The Summer Tree', 'Magic Burns', 'Master & Apprentice'): book databases name 'National Geographic Books' for ISBNs of
    other Penguin Random House imprints (same distributor). True = the ISBN is none of National Geographic's own (or there is none to prove it)."""
    return bool(re.match(r'(?i)\s*national geographic books\s*$', str(pub or ''))) and not re.match(r'978(?:1426[23]|07922|087044)', isbn13_755(isbn) or '')


_LAND1413 = (('english', ('9780', '9781', '9798')), ('german', ('9783',)), ('french', ('9782', '97910')), ('spanish', ('97884', '97913')), ('italian', ('97888', '97912')))
def land1413(i): return next((l_ for l_, p in _LAND1413 if str(i or '').startswith(p)), str(i or '')[:5])


_ABROAD1413 = {}  # {publisher key: Counter(country of its numbers)}; filled once per run, emptied by run_task


def abroad1413(pub, isbn):
    """F1413 (import 2026-12-24: the German 'Momo', ISBN 978-3-522-16857-1 = Thienemann, got the Spanish house 'Salamandra' from Hardcover's edition with this number): the kept edition lists know five or more numbers of this house,
    four of five of one country that is neither English nor German, and at most this one of the ISBN's own. Houses at home in several countries ('Egmont', 'HarperCollins') never fit. -> bool"""
    from collections import Counter
    l_ = land1413(isbn13_755(isbn))
    if l_ not in ('english', 'german') or not pub_key761(pub): return False
    if not _ABROAD1413:
        _ABROAD1413[''] = Counter(); seen = set()
        for _, e in kept_editions1011():
            i = isbn13_755(e.get('isbn_13')); p = pub_key761((e.get('publisher') or {}).get('name'))
            if i and p and i not in seen: seen.add(i); _ABROAD1413.setdefault(p, Counter())[land1413(i)] += 1
    c = _ABROAD1413.get(pub_key761(pub)) or Counter(); n = sum(c.values()); top = c.most_common(1)[0] if c else ('english', 0)
    return n >= 5 and top[0] not in ('english', 'german') and top[1] >= 0.8 * n and c[l_] <= 1


def other_market830(i13, lang):
    """F830 (check 2026-12-22: the English 'The Burning Bridge' with cbj's 978-3 ISBN, 'Der Steppenwolf' with Penguin's): the ISBN belongs to an
    edition of the other language area. Pottermore's 978-1-78110 / 78110 numbers are used for every language."""
    i, l_ = str(i13 or ''), A.map_language(lang) if lang else None
    return l_ == 'English' and i.startswith('9783') or l_ == 'German' and bool(re.match(r'978[01](?!78110)', i))


RE_PUB_ENGLISH830 = re.compile(r'(?i)\b(?:springer|palgrave|birkh[äa]user|de gruyter|mouton|taschen|prestel|steidl|hatje cantz|karger|thieme|wiley-vch|peter lang|lit verlag|tredition|epubli|bod|books on demand)\b')


def isbn13_755(v):
    """Any valid ISBN (10 or 13) -> its ISBN-13, else None."""
    n_ = A.normalize_isbn(v)
    if not n_ or not A.isbn_checksum_ok(n_): return None
    if len(n_) == 13: return n_
    core = '978' + n_[:9]
    return core + str((10 - sum((1 if k % 2 == 0 else 3) * int(c) for k, c in enumerate(core)) % 10) % 10)


def isbn10_755(i13):
    if not i13 or not str(i13).startswith('978'): return None
    core = str(i13)[3:12]; c = (11 - sum((10 - k) * int(x) for k, x in enumerate(core)) % 11) % 11
    return core + ('X' if c == 10 else str(c))


def isbn_clean755(v):
    """-> (ISBN-13 or '', state) state: 'empty', 'ok' or 'bad' (no ISBN: all zeros, wrong check digit, an ASIN)."""
    raw = str(v or '').strip()
    if not raw: return '', 'empty'
    raw = re.sub(r'(?i)^\s*(?:urn:)?isbn[:\s]*', '', raw)
    n_ = A.normalize_isbn(raw)
    if n_ and not set(n_) <= {'0'} and A.isbn_checksum_ok(n_) and not A.isbn_bad_reason(n_): return isbn13_755(n_), 'ok'
    return '', 'bad'


def edition_audio755(e):
    """Hardcover edition that is an audiobook (audio length, format 2, or an audiobook publisher)."""
    return bool(e.get('audio_seconds') or e.get('reading_format_id') == 2 or publisher_clean755(((e.get('publisher') or {}).get('name')))[1] == 'audio')


HC_OWN766 = ("query($i13:String!, $i10:String!){ own: editions(where:{_or:[{isbn_13:{_eq:$i13}}, {isbn_10:{_eq:$i10}}]}, limit:5){ book_id book{ title } isbn_13 isbn_10 "
             "audio_seconds reading_format_id publisher{ name } language{ language } } }")  # which book Hardcover knows the e-book's ISBN from


def edition_pick755(eds, lang, taken=lambda i: False, prefer=None):
    """The e-book's ISBN edition among Hardcover's editions of the sure book: an e-book edition (format 4) first, then the twin's print
    ISBN (prefer) when Hardcover lists it as a non-audio edition, then a print edition (format 1; no format only with a real non-audio
    publisher) - always in the book's language with a fitting ISBN group, never one another e-book holds. -> edition or None."""
    l_ = str(lang or '').lower()

    def fits(e):
        i_ = isbn13_755(e.get('isbn_13'))
        if not i_ or taken(i_) or edition_audio755(e) or RE_ISBN_REC832.match(i_) or RE_ISBN_REC1165.match(i_) or not A.isbn_group_fits(i_, lang): return False  # F1165: Hardcover files recordings of Hachette Audio as prints ('Orbit', 9781549174568)
        el = str(((e.get('language') or {}).get('language')) or '').strip().lower()
        if not (el == l_ or (not el and A.ISBN_GROUPS.get(l_))): return False
        f_ = e.get('reading_format_id')
        return f_ in (1, 4) or (f_ in (None, 3) and publisher_clean755(((e.get('publisher') or {}).get('name')))[1] == 'ok')
    ok_ = [e for e in eds or [] if fits(e)]
    return (next((e for e in ok_ if e.get('reading_format_id') == 4), None)
            or next((e for e in ok_ if prefer and isbn13_755(e.get('isbn_13')) == prefer), None)
            or next((e for e in ok_ if e.get('reading_format_id') != 4), None))


def other_title761(a, b):
    """Two titles that are surely two books: no title core inside the other and little in common."""
    x, y = core_title(a), core_title(b)
    return bool(x and y and x not in y and y not in x and not (set(x.split()) & set(y.split()) - {'the', 'a', 'of', 'and', 'der', 'die', 'das'}) and difflib.SequenceMatcher(None, x, y).ratio() < 0.6)


# F832: the number blocks of the recording houses (count over 9,850 books 2026-12-22: no e-book has a number of its own there). An audiobook here often
# carries the PRINT ISBN (filled from Hardcover: 'The Dead Zone' = Signet's, 'Foundation' = Bantam's) - 'the same as the audiobook' alone proves nothing.
RE_ISBN_REC832 = re.compile(r'978(?:14233|14361|14407|14418|14526|14640|14692|14703|14906|14915|15019|15113|15414|159600|159737|16039|16301|16661|16666|17050|17052|19773|19800|38371|38445)|'
                            r'979(?:82001|82121|83319|83491|83504|83508|87650|88555|887466|887477|88905|889178|88927)')
RE_ISBN_PODIUM832 = re.compile(r'978(?:10394|17723|17742)|979(?:83470|88953)')  # Podium: its own e-books ('Podium Publishing') have numbers there too

# F1165 (2026-12-23, 'The Stone Sky' 9781549128318 = Hachette Audio): blocks in which Hardcover's kept editions are recordings only and no e-book here has a number of its own - Macmillan Audio, Simon & Schuster Audio, Listening Library, Recorded Books,
# Tantor, Brilliance, Hachette Audio. These name a print house as the audiobook's publisher ('Orbit'), so neither the twin's publisher nor the twin is needed; Hardcover is asked first as before (a number it knows as a print edition or e-book stays).
# Not: 978140553 (Little, Brown Audio beside Hachette's e-books), 9798212 (Aethon's e-books beside Blackstone's recordings).
RE_ISBN_REC1165 = re.compile(r'978(?:14272|15082|080722|080720|14561|14945|15159|15318|15436|15491|14789|16686|161969|074356)')
# Blackstone's 979-8-8748 is no such block: it also numbers prints and the e-books it sells for other houses ('Warborn', 'Aethon Books, LLC / Blackstone Publishing') - 'Marauder', 'Challenger', 'Germination' keep theirs.


def recording_isbn832(i13, cur_pub, twin_isbn, twin_pub):
    """The e-book's ISBN is the one of its audiobook here, from an audiobook publisher and out of a recording house's number block."""
    if i13 and RE_ISBN_REC1165.match(i13): return True
    if not i13 or i13 != isbn13_755(twin_isbn) or publisher_clean755(twin_pub)[1] != 'audio': return False
    return bool(RE_ISBN_REC832.match(i13) or RE_ISBN_PODIUM832.match(i13) and 'podium' not in str(cur_pub or '').lower())


def isbn_pub755(cur_isbn, cur_pub, eds, lang, taken=lambda i: False, own=None, twin_isbn=None, hc_id=None, title=None, twin_pub=None, none=lambda p: False):
    """The decision of one e-book -> (updates, reasons). eds: Hardcover editions of the SURE book (None = no Hardcover answer: only the
    local repairs); own: Hardcover's edition(s) of the current ISBN. A broken ISBN is replaced or removed; an ISBN of an AUDIO edition is
    replaced or removed; an empty ISBN gets the e-book / print edition's; a good one stays. The publisher: an audio / placeholder / empty
    one becomes the publisher of the e-book's ISBN edition; an audiobook publisher without such an edition is removed (it is the
    recording's); a placeholder word ('Unknown') goes; a real publisher stays."""
    up, why = {}, []
    isb, ist = isbn_clean755(cur_isbn)
    if ist == 'ok' and isb != re.sub(r'[\s-]', '', str(cur_isbn or '')).strip():
        up['isbn'] = isb; why.append(f"ISBN '{cur_isbn}' -> {isb} (tidy)")
    eds_all = list(eds or []) + list(own or [])
    own_ed = next((e for e in eds_all if isb and isb in (isbn13_755(e.get('isbn_13')), isbn13_755(e.get('isbn_10')))), None) if isb else None
    # F830: not when Hardcover lists it as an edition of this book in the book's language, nor for the houses that print English books in the German area
    market_ = ist == 'ok' and other_market830(isb, lang) and not (A.map_language(lang) == 'English' and (RE_PUB_ENGLISH830.search(str(cur_pub or '')) or own_ed in (eds or [])
                                                                  and str(((own_ed or {}).get('language') or {}).get('language') or '').lower() == 'english'))
    asked_ = eds is not None and own is not None
    if own_ed and edition_audio755(own_ed): ist = 'audio'
    # F832 (count 2026-12-22: 289 e-books without a publisher held their recording's ISBN, 246 of them a Podium Audio number): Hardcover answered and
    # knows the number nowhere, the recording from an audiobook publisher here has the same one -> it is the recording's
    elif ist == 'ok' and asked_ and not own_ed and recording_isbn832(isb, cur_pub, twin_isbn, twin_pub): ist = 'audio'
    # F761 (audit: 21 e-books shared an ISBN with another book - 'He Who Fights with Monsters 4' held The Book Thief's): Hardcover lists the
    # ISBN, but only at a book with another title -> it is not this book's (hc_id / title: the e-book's sure Hardcover book)
    elif ist == 'ok' and hc_id and title and own and all(e.get('book_id') != hc_id and other_title761(((e.get('book') or {}).get('title')), title) for e in own):
        ist, own_ed = 'other', None
    if ist == 'ok' and taken(isb) and not (own and any(e.get('book_id') == hc_id for e in own)) and not any(isb in (isbn13_755(e.get('isbn_13')), isbn13_755(e.get('isbn_10'))) for e in eds or []) and eds: ist = 'other'
    if market_ and ist == 'ok' and (A.map_language(lang) == 'English' or eds and edition_pick755(eds, lang, taken, None)): ist = 'other'  # a German book only when its own edition is known
    if ist in ('empty', 'bad', 'audio', 'other'):
        new_ed = edition_pick755(eds, lang, taken, isbn_clean755(twin_isbn)[0] or None) if eds else None
        if new_ed:
            ni = isbn13_755(new_ed.get('isbn_13'))
            up['isbn'] = ni; own_ed = new_ed
            why.append(f"ISBN {('of the audio edition ' + isb) if ist == 'audio' else ('of another book ' + isb) if ist == 'other' else (repr(cur_isbn) + ' broken') if ist == 'bad' else 'empty'} -> {ni} "
                       f"({'e-book' if new_ed.get('reading_format_id') == 4 else 'print'} edition, Hardcover)")
        elif ist in ('bad', 'other') or (ist == 'audio' and eds is not None):
            up['isbn'] = ''; own_ed = None
            why.append(f"ISBN {cur_isbn!r} removed ({'no ISBN' if ist == 'bad' else 'another book' if ist == 'other' else 'the audiobook edition'}; no e-book / print edition found)")
    pub, pk = publisher_clean755(cur_pub)
    if pk == 'ok' and none(pub): pk = 'unknown'  # F981: the book's own series, title or author
    if pk == 'ok' and market_ and ist == 'other' and up.get('isbn'): pk = 'unknown'  # F830: the publisher came with that ISBN
    if pk == 'ok' and foreign_pub824(pub, up.get('isbn') or cur_isbn): pk = 'unknown'
    if pk == 'ok' and pub != str(cur_pub or '').strip(): up['publisher'] = pub; why.append(f"publisher '{cur_pub}' -> '{pub}' (tidy)")
    if pk in ('empty', 'unknown', 'audio') or (pk == 'ok' and A.PRINT_PLACEHOLDER_PUB_RE.search(pub)):
        ep_, ek_ = publisher_clean755(((own_ed or {}).get('publisher') or {}).get('name'))
        if ek_ == 'ok' and foreign_pub824(ep_, (own_ed or {}).get('isbn_13') or (own_ed or {}).get('isbn_10')): ek_ = 'unknown'
        if ek_ == 'ok' and (none(ep_) or abroad1413(ep_, (own_ed or {}).get('isbn_13') or (own_ed or {}).get('isbn_10'))): ek_ = 'unknown'  # F1413
        if ek_ == 'ok' and not (A.PRINT_PLACEHOLDER_PUB_RE.search(ep_) and pk == 'ok') and ep_ != pub:
            up['publisher'] = ep_; why.append(f"publisher {('of the audiobook ' + repr(pub)) if pk == 'audio' else repr(pub) if pub else 'empty'} -> '{ep_}' (the ISBN edition, Hardcover)")
        elif pk in ('audio', 'unknown'):
            up['publisher'] = ''; why.append(f"publisher '{pub}' removed ({'the audiobook publisher' if pk == 'audio' else 'placeholder'})")
    return up, why


_EB_INFO792 = {}  # e-book item key -> title (run_task)
_EB_TEXT792 = {}  # (library, start of the description) -> set of e-book item keys
_EB_FULL1115 = {}  # e-book item key -> its description (run_task)


def text_key792(d):
    t = re.sub(r'\W+', '', A._plain_text(A.strip_rating_block(d or ''))).lower()[:260]
    return t if len(t) >= 80 else ''


def others792(keys, key, title):
    """The other books among these item keys: same library not needed, but a really different title ('Legion: The Many Lives ...' is the same)."""
    k = lambda t: re.sub(r'\W+', '', fold(t))
    return sorted(_EB_INFO792[x] for x in keys if x != key and _EB_INFO792.get(x) and not (k(_EB_INFO792[x]) in k(title) and same_volume767(title, _EB_INFO792[x])
                  or k(title) in k(_EB_INFO792[x]) and same_volume767(title, _EB_INFO792[x])))


_EB_ISBN755 = {}  # ISBN-13 -> set of e-book item keys (filled by run_task: no second e-book gets the same ISBN)
_REVIEW755 = {}   # key -> {title, reason} found in this run (ebook_review.json)
_CHECKED755 = set()  # 'key|kind' judged in this run (their old review entry is replaced)


# F758 (user 2026-12-21: 'wieso werden überhaupt Bücher einfach übersprungen? ... wie soll diese Library je besser werden'): no book is
# skipped silently any more. Every book that does not get the full treatment has an entry in ebook_review.json ('<key>|<kind>': title,
# reason, since) until a later run handles it (the entry goes); a file that is another book goes to the chain's order list.
def review758(key, kind, reason, title=None):
    k_ = f"{key}|{kind}"
    _CHECKED755.add(k_)
    if reason: _REVIEW755[k_] = {'title': title, 'kind': kind, 'reason': reason, 'since': time.strftime('%Y-%m-%d')}
    else: _REVIEW755.pop(k_, None)


def folder_faults758(lib_items, known, now_iso=''):
    """F758: a file whose title is another book than its folder (after F757: not a junk title, not a generic volume folder of the twin) and
    whose own OPF title does not fit the folder either, while the audiobook in the same folder (same author) confirms the folder -> a
    download order for the chain (like file_faults). Without such a twin: a review entry. -> {key: order}."""
    out = {}
    for l_, it in lib_items:
        k_ = f"{l_}_{it['id']}"
        if k_ in known or not (mm_ := folder_mismatch(it)): continue
        m = (it.get('media') or {}).get('metadata') or {}
        ref_ = folder_ref733(it)
        if ref_ and junk_title757(m.get('title'), ref_[0]): continue  # fields_step733 repairs the title (F757)
        tw_ = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
        sur_ = {surname(a) for a in str(m.get('authorName') or '').split(',')} - {''}
        tw_ok = bool(tw_ and sur_ & {surname(a) for a in str(((tw_[1].get('media') or {}).get('metadata') or {}).get('authorName') or '').split(',')})
        o_ = parse_opf731(read_opf731(it['id'])) or {}
        if o_.get('title') and not folder_mismatch({'path': it.get('path'), 'relPath': it.get('relPath'), 'media': {'metadata': {'title': o_['title'], 'authorName': m.get('authorName')}}}):
            continue  # the file is right, ABS shows other metadata: the OPF repair (F731) takes it
        if not tw_ok:
            review758(k_.split('|')[0], 'folder', f"{mm_}; no audiobook in the folder to confirm it - check the file", m.get('title')); continue
        out[k_] = {'item_id': it['id'], 'title': m.get('title'), 'authors': [a for a in str(m.get('authorName') or '').split(', ') if a],
                   'path': it.get('path'), 'media': 'ebook', 'kind': 'ebook_wrong_file', 'since': now_iso,
                   'reason': f"the file is '{str(m.get('title'))[:80]}', the folder (and its audiobook) '{str(it.get('path')).rstrip('/').split('/')[-1][:80]}': load this book's e-book"}
    return out
IV_MAX_FAILS755 = 10  # Hardcover failed this often for a book: the step counts as done without Hardcover (no endless re-sweeps)


def twin_goodreads772(cur_d, twin_d, lang, twin_lang):
    """F772 (31 % of the e-books had no Goodreads rating, 15 % of the audiobooks): Goodreads rates the WORK, not the recording - the sure twin's
    Goodreads line in the same language is the e-book's too. Only for an e-book without one. -> rating dict {'Goodreads': ...} or {}."""
    a, b = A.parse_rating_block(cur_d or ''), A.parse_rating_block(twin_d or '')
    if 'Goodreads' in a or 'Goodreads' not in b or (lang_of(lang) and lang_of(twin_lang) and lang_of(lang) != lang_of(twin_lang)): return {}
    return {'Goodreads': b['Goodreads']}


RE_UPLOAD792 = re.compile(r'(?i)^\W*(?:upped|uploaded|scanned|converted|ripped) by\b[^.]{0,60}\W*$')


def isbn_moved1662(key, old, new):
    _EB_ISBN755.get(old, set()).discard(key)
    if new: _EB_ISBN755.setdefault(new, set()).add(key)


def isbn_pub_step755(lid, it, dry, st, fails=0, kept=None):
    """F755 for one e-book: ISBN + publisher (isbn_pub755) and the description (desc_choice755). Hardcover's editions of the SURE book (the
    e-book's Hardcover id from hc_step) - no id: no ISBN search, only the local repairs. -> False when Hardcover could not be asked.
    kept (F1662): {'item': the book, 'eds': the kept edition list with 'own'}: nobody is asked, nothing noted, nothing written -> the updates."""
    key = f"{lid}_{it['id']}"
    f_ = kept['item'] if kept else full(it['id']); em = f_['media']['metadata']
    locks = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if 'lock_all' in locks: return {} if kept else True
    lang = A.map_language(em.get('language')) or ''
    hid = (A.HC_CACHE.get(key) or {}).get('id')
    cur = isbn13_755(em.get('isbn'))
    eds, own, hdesc, hc_ok = None, None, '', True
    if hid and A.HARDCOVER_ENABLED and fails < IV_MAX_FAILS755:
        hc_ok = False
        if kept or not A.HC_STATE.get('disabled'):
            try:
                data = kept['eds'] if kept else editions766(int(hid))
                if not kept and data is not None and cur and not any(cur in (isbn13_755(e.get('isbn_13')), isbn13_755(e.get('isbn_10'))) for e in data.get('editions') or []):
                    ow_ = hc_ask760(HC_OWN766, {'i13': cur, 'i10': isbn10_755(cur) or '-'})  # not among the book's editions: whose ISBN is it?
                    data = None if ow_ is None else {**data, 'own': ow_.get('own') or []}
            except Exception as e:
                logging.info(f"   📕 '{em.get('title')}': Hardcover editions failed ({type(e).__name__})"); data = None
            if data is not None:
                hc_ok = True
                eds = [e for e in data.get('editions') or [] if isinstance(e, dict)]
                own = [e for e in data.get('own') or [] if isinstance(e, dict)]
                hdesc = str(((data.get('books_by_pk') or {}).get('description')) or '')
    tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
    twm = ((tw[1].get('media') or {}).get('metadata') or {}) if tw else {}
    taken = lambda i_: bool(_EB_ISBN755.get(i_, set()) - {key})
    up, why = isbn_pub755(em.get('isbn'), em.get('publisher'), eds, lang, taken, own, twm.get('isbn'), hid, em.get('title'), twm.get('publisher'), none=lambda p: A.publisher_none981(p, em) and not A.yours981(key, 'publisher', p))
    if cur and other_market830(cur, lang) and 'isbn' in up and up['isbn'] != cur and ('lock_isbn' in locks or not hc_ok):  # F830: Hardcover gave no answer / the ISBN is locked - its publisher stays with it
        up.pop('isbn'); why = [w for w in why if not w.startswith('ISBN ')]
        if publisher_clean755(em.get('publisher'))[1] == 'ok' and up.pop('publisher', None) is not None: why = [w for w in why if not w.startswith('publisher ')]
    # F792 (full check 2026-12-21: one ISBN on 'The Books of Earthsea' AND 'The Fifth Elephant'): a number two books carry stays only on the
    # one whose Hardcover editions name it
    if cur and 'isbn' not in up and hc_ok and (oth_ := others792(_EB_ISBN755.get(cur, set()), key, em.get('title'))) \
       and not any(cur in (isbn13_755(e.get('isbn_13')), isbn13_755(e.get('isbn_10'))) for e in eds or []):
        up['isbn'] = ''; why.append(f"ISBN {cur} removed: also on '{oth_[0]}', and Hardcover does not know it for this book")
    if (as_ := str(em.get('asin') or '').strip()) and not re.fullmatch(r'(?i)B0[A-Z0-9]{8}|\d{9}[\dX]', as_): up['asin'] = ''; why.append(f"'{as_[:12]}...' is no ASIN")
    # the description: whole texts only (desc_choice755); the file's own OPF text is read only when the current text is not clean
    if 'lock_description' not in locks:
        cur_d = em.get('description') or ''
        sib_ = lambda d: sibling_text1240(d, em.get('title'), eb_series849(em))  # F1240
        own830 = lambda d: '' if foreign_text830(d, em.get('title'), ', '.join(x.get('name') or '' for x in em.get('series') or [])) or sib_(d) else d or ''
        if fo_ := _FOREIGN1120.get(key):  # F1120: no source with the other book's text either
            o830_, bad_ = own830, A._plain_text(A.strip_rating_block(cur_d)); own830 = lambda d: '' if RL.same_text(bad_, A._plain_text(A.strip_rating_block(d or ''))) else o830_(d)
        hdesc = own830(hdesc)  # F830: a source can hold the same wrong text
        if cur_d and not own830(cur_d) and (hc_ok or not sib_(cur_d)):  # F1240: a sister volume's text waits for Hardcover's answer, then the right one comes in the same write
            ft_ = foreign_text830(cur_d, em.get('title')) or fo_ or sib_(cur_d)
            why.append(f"text of '{ft_}' removed"); cur_d = up['description'] = A.build_description('', {}, {k: v for k, v in A.parse_rating_block(cur_d).items() if k in ('Hardcover', 'Goodreads')})
        au_ = {fold(a.get('name')) for a in em.get('authors') or []}
        nm_ = [n.strip() for n in str(twm.get('narratorName') or '').split(',') if len(n.strip()) >= 5 and ' ' in n.strip() and fold(n) not in au_]
        _NARR755['rx'] = re.compile(r'\b(?:' + '|'.join(re.escape(n) for n in nm_) + r')\b') if nm_ else None
        try:
            nd_, dwhy, rev = desc_choice755(cur_d, lang, '', hdesc, '')
            if not kept and not nd_ and (rev or not A._plain_text(A.strip_rating_block(cur_d))):  # F770: then Apple Books, then the audiobook's paragraphs
                ap_ = apple_description770(em.get('title'), [a.get('name') for a in em.get('authors') or [] if a.get('name')], lang_of(em.get('language')), em.get('subtitle'), eb_series849(em, lid)) if em.get('authors') else ''
                if ap_ and others792(_EB_TEXT792.get((lid, text_key792(ap_)), set()), key, em.get('title')): ap_ = ''  # F1310: it stands on another volume here
                nd_, dwhy, rev = desc_choice755(cur_d, lang, own830(ap_), hdesc, own830(twm.get('description')))
        finally: _NARR755['rx'] = None
        if not kept: review758(key, 'description', None)
        pt_ = A._plain_text(A.strip_rating_block(cur_d))
        if not nd_ and pt_ and (RE_UPLOAD792.search(pt_) or _letters755(pt_) < 15):  # F792: '3', 'upped by @...': nothing is better than that
            up['description'] = A.build_description('', {}, {k: v for k, v in A.parse_rating_block(cur_d).items() if k in ('Hardcover', 'Goodreads')}); why.append('junk description removed')
        # F792: the same text on two volumes ('The Wandering Inn' 3-7): Hardcover's own text of this book, when it is another one
        elif not nd_ and (tk_ := text_key792(cur_d)) and others1115(_EB_TEXT792.get((lid, tk_), set()) - {key}, key, em.get('title'), cur_d, lambda k: {'title': _EB_INFO792.get(k), 'description': _EB_FULL1115.get(k) or cur_d}):
            hd_, hk_ = desc_choice755('', lang, '', hdesc, '')[0], text_key792(hdesc)
            if hd_ and hk_ and hk_ != tk_ and not _EB_TEXT792.get((lid, hk_), set()) - {key}:
                nd_, dwhy = hd_, "description of another volume -> Hardcover's text"
                if not kept: _EB_TEXT792.setdefault((lid, hk_), set()).add(key)
            else: rev = 'the same description stands on another volume; no text of its own found'
        gr_ = {}
        if tw and twm:
            ab_ = {'title': twm.get('title'), 'subtitle': twm.get('subtitle'), 'language': twm.get('language'), 'authors': [{'name': a} for a in author_list732(twm.get('authorName'))],
                   'series': [{'name': n_, 'sequence': q_} for n_, q_ in A.split_series_name(twm.get('seriesName'), lib_series_names732(tw[0]))] if twm.get('seriesName') else []}
            if same_book(em, ab_)[0] or folder_twin761(em, ab_, (folder_ref733(it) or ('',))[0])[0]: gr_ = twin_goodreads772(cur_d, twm.get('description'), em.get('language'), twm.get('language'))
        if gr_ and not nd_ and A._plain_text(A.strip_rating_block(cur_d)): nd_, dwhy = A.strip_rating_block(cur_d), 'Goodreads rating of the audiobook'
        if nd_:
            old_ = {**{k: v for k, v in A.parse_rating_block(cur_d).items() if k in ('Hardcover', 'Goodreads')}, **gr_}
            built = A.build_description(nd_, {}, old_)
            if built and A.normalize_desc(built) != A.normalize_desc(cur_d): up['description'] = built; why.append(dwhy)
        if rev and not kept: review758(key, 'description', rev, em.get('title'))
    for k_ in [k_ for k_ in up if f"lock_{k_}" in locks or k_ == 'publisher' and k_ in (A.MANUAL_FIELDS.get(key) or {})]: up.pop(k_)
    if kept: return up
    if 'isbn' in up: isbn_moved1662(key, cur, up['isbn'])
    if up:
        logging.info(f"   📕 '{em.get('title')}': {'; '.join(why)}")
        st['isbn_pub'] = st.get('isbn_pub', 0) + 1
        A.abs_update(it['id'], key, em.get('title'), up, em, 'ebook_isbn_pub755')
    return hc_ok



def seed_state(mod, lib_ids, state_file, pending_ids=()):
    """One-off (bulk pass of 2026-12-20 done): every current e-book counts as processed now; pending_ids keep their year due."""
    global A
    A = mod
    now, pend, state = int(time.time() * 1000) + 5000, set(pending_ids), {}
    for lid in lib_ids:
        for it in items(lid): state[it['id']] = {'t': now, **({'yp': True} if it['id'] in pend else {})}
    A.rw_json(state_file, state)
    return len(state)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dry', action='store_true'); ap.add_argument('--limit', type=int, default=300)
    ap.add_argument('--all', action='store_true'); ap.add_argument('--seed', default='', help='file of item ids whose year is still pending')
    a_ = ap.parse_args()
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format='%(asctime)s %(message)s')
    if a_.dry: os.environ['DRY_RUN'] = 'true'
    import abs_ratings as _A
    _A.RESULTS.update(_A.rw_json(_A.RESULTS_FILE)); _A.LAST_WRITTEN.update(_A.rw_json(_A.LAST_WRITTEN_FILE) or {}); _A.MANUAL_FIELDS.update(_A.rw_json(_A.MANUAL_FIELDS_FILE) or {})
    _A.HC_CACHE.update(_A.rw_json(_A.HC_CACHE_FILE) or {}); _A.HC_USAGE.update(_A.rw_json(_A.HC_USAGE_FILE) or {}); _A.YS.load(_A.SCRIPT_DIR)
    ids_ = _A.EBOOK_LIBRARY_IDS
    sf_ = os.path.join(_A.SCRIPT_DIR, 'ebook_state.json')
    if a_.seed is not None and a_.seed != '':
        print(seed_state(_A, ids_, sf_, open(a_.seed).read().split() if os.path.exists(a_.seed) else ()))
    else:
        print(run_task(_A, ids_, sf_, max_books=a_.limit, refresh_days=_A.REFRESH_DAYS, dry=a_.dry, force_all=a_.all))
        _A.rw_json(_A.HC_CACHE_FILE, {**(_A.rw_json(_A.HC_CACHE_FILE) or {}), **_A.HC_CACHE}); _A.rw_json(_A.HC_USAGE_FILE, _A.HC_USAGE); _A.YS.save()


# ---------------------------------------------------------------- F730 e-book-only series -> audiobook gaps
AUDIO_HOSTS730 = {'german': ['api.audible.de'], 'english': ['api.audible.com', 'api.audible.co.uk']}


RE_COMPANION730 = re.compile(r'(?i)\b(guide|journal|index|companion|cookbook|colou?ring|handbook|encyclopedia|atlas|art of)\b|^the world of\b')


def only_series730(path):
    """series_key set of the chain's list ebook_only_series.json (a list of names, of {'series'|'name': ...}, or a dict keyed by name)."""
    from abs_series import series_key
    d = A.rw_json(path, track=False) if os.path.exists(path) else None
    if isinstance(d, dict): d = d.get('series') if isinstance(d.get('series'), list) else list(d)
    out = set()
    for x in d or []:
        n = x if isinstance(x, str) else (x.get('series') or x.get('name') or '') if isinstance(x, dict) else ''
        if n: out.add(series_key(n))
    return out


def ebook_series730(lib_items, audio_series_keys):
    """{(lib, series name): [book dicts like SERIES_BOOKS]} of the series that exist ONLY in the e-book libraries (no audiobook series of
    that name). lib_items: [(lib id, minified listing item)]."""
    from abs_series import series_key
    out = {}
    for lid, it in lib_items:
        m = (it.get('media') or {}).get('metadata') or {}
        for sn, q in A.split_series_name(m.get('seriesName')):
            if not sn or series_key(sn) in audio_series_keys or __import__('abs_series').umbrella_series692(sn): continue
            out.setdefault((lid, sn), []).append({'name': sn, 'num': q, 'title': m.get('title'), 'author': (str(m.get('authorName') or '').split(', ') or [''])[0],
                                                  'lang': lang_of(m.get('language')) or 'english', 'asin': None})
    return out


def find_series_asin730(name, books, host):
    """Audible's series of this e-book series: a catalog search for its volumes (title + first author) whose series name is the same
    (series_key) and whose author matches. -> series ASIN or None (no answer: '' = unknown)."""
    from abs_series import series_key
    for b in sorted(books, key=lambda b: num_of_(b.get('num')))[:3]:
        if not b.get('title') or not b.get('author'): continue
        A.throttle('audible_api', host)
        try:
            r = A.requests.get(f"https://{host}/1.0/catalog/products", params={'title': clean_search_title(b['title']), 'author': b['author'], 'num_results': 20,
                               'response_groups': 'series,contributors,product_attrs'}, headers={'User-Agent': A.FIXED_USER_AGENT, 'Accept': 'application/json'}, timeout=15)
            prods = (r.json().get('products') or []) if r.status_code == 200 else None
        except (A.requests.RequestException, ValueError): prods = None
        if prods is None: return ''
        for p in prods:
            if not A.match_author([b['author']], ', '.join(a_.get('name') or '' for a_ in p.get('authors') or [])): continue
            for s in p.get('series') or []:
                if s.get('asin') and series_key(s.get('title') or '') == series_key(name): return s['asin']
    return None


def num_of_(q):
    try: return float(q)
    except (TypeError, ValueError): return 999.0


def ebook_series_gaps730(mod, ebook_ids, audio_ids, cache, with_novellas=False):
    """F730 (user 2026-12-20 via the chain: 'auch Reihen, die ich als E-Book habe und nicht als Hörbuch, sollen vervollständigt werden -
    am besten soll auch das Audiobook dazu geladen werden'): every volume of an e-book-only series that Audible has as an audiobook in the
    e-books' language is missing - also the volumes held as e-book (the audiobook is wanted). Volumes the audiobook libraries already hold
    (ASIN, or same title by the same author) are no gap. -> report entries like missing_in_series_task ('lib' = the e-book library)."""
    global A
    A = mod
    import missing_series as MS
    from abs_series import series_key, series_variant
    audio_items = [(l, it) for l in audio_ids for it in items(l)]
    audio_keys = {series_key(sn) for _, it in audio_items for sn, _ in A.split_series_name(((it.get('media') or {}).get('metadata') or {}).get('seriesName')) if sn}
    audio_asins = {((it.get('media') or {}).get('metadata') or {}).get('asin') for _, it in audio_items} - {None, ''}
    audio_titles = {(fold(((it.get('media') or {}).get('metadata') or {}).get('title')), surname((((it.get('media') or {}).get('metadata') or {}).get('authorName') or '').split(',')[0])) for _, it in audio_items}
    series = ebook_series730([(l, it) for l in ebook_ids for it in items(l)], audio_keys)
    # the chain's checked list (2026-12-20: of 147 'e-book-only' series 12 were real - the rest were twins with a variant / junk series
    # name): only its series; no list = no e-book series gaps
    allowed = only_series730(os.path.join(A.SCRIPT_DIR, 'ebook_only_series.json'))
    series = {k: v for k, v in series.items() if series_key(k[1]) in allowed}
    out, st = [], {'series': len(series), 'no_audible': 0, 'unknown': 0}
    for (lid, name), books in sorted(series.items()):
        lang = max({b['lang'] for b in books}, key=[b['lang'] for b in books].count)
        hosts = AUDIO_HOSTS730.get(lang)
        if not hosts: continue
        sa, host = None, None
        # F955: these searches ran in every run (8 s, 4 series); the answer is kept as long as Audible's series lists, a new volume asks at once
        k955_, sig_ = f'eb730|{lid}|{name}', sorted(f"{b.get('num')}|{b.get('title')}|{b.get('author')}" for b in books)
        old_ = cache.get(k955_) if isinstance(cache.get(k955_), dict) else {}
        if old_.get('sig') == sig_ and old_.get('hosts') == hosts and 0 <= time.time() - float(old_.get('t') or 0) < A.SERIES_LIST_DAYS * 86400: sa, host = old_.get('sa'), old_.get('host')
        else:
            open_ = False
            for h in hosts:
                sa = find_series_asin730(name, books, h)
                if sa: host = h; break
                open_ = open_ or sa == ''
            if not open_: cache[k955_] = {'t': int(time.time()), 'sig': sig_, 'hosts': list(hosts), 'sa': sa, 'host': host}
            else: cache.pop(k955_, None)  # an unanswered request is no answer
        if not sa: st['unknown' if sa == '' else 'no_audible'] += 1; continue
        members = A.series_members_full(host, sa, cache)
        if not members: continue
        miss = MS.compare([], members, series_variant(name), lang.capitalize(), with_novellas)
        author = books[0].get('author')
        miss = [m for m in miss if m.get('asin') not in audio_asins and (fold(m.get('title')), surname(author)) not in audio_titles
                and not RE_COMPANION730.search(m.get('title') or '')]  # user: no companion books
        if miss:
            out.append({'lib': lid, 'series': name, 'author': author, 'language': lang.capitalize(), 'have': 0, 'have_ebooks': len(books),
                        'store': host.replace('api.', 'www.'), 'ebook_only': True, 'missing': miss})
    st['gaps'] = sum(len(x['missing']) for x in out); st['with_gaps'] = len(out)
    logging.info(f"📚 E-book-only series: {st}")
    return out, st


# F732 (stage 3, 2026-12-20, the chain's list of 322 e-books whose series no audiobook series matches): the e-book's series in the
# spelling of the audiobook series of the same author ('Jack Ryan' -> 'A Jack Ryan Novel (chronological order)', 'Death' -> 'Discworld:
# Death', 'Alcatraz' -> 'Alcatraz versus the Evil Librarians'); the series of the e-book's audiobook twin when it carries another one
# ('Malice' in 'Banished Lands' -> 'The Faithful and the Fallen' #1); junk series from the OPF removed ('Pulitzer Prize Winner',
# 'Library of America', 'avax', the author's name); a single novel that names its own 'series' (no audiobook series, no other e-book in
# it, not on the chain's list of real e-book-only series) loses it
SERIES_SOURCE732 = 'ebook_series732'
SERIES_VERSION732 = 787  # state 'sv': the stage-3 sweep (F733 fields + F736 polish + F743 titles, F732 series, F738 hidden swaps, F743 twin, F742 cover) ran
RE_SERIES_JUNK732 = re.compile(r'(?i)prize|winner|library of america|^new$|^short stor(?:y|ies)$|short stories$|\bepub\b|delphi|^avax$|'
                               r'marvel classics|bibliography|[#\[\]]|\bcollection\s*-|^(?:fiction|novels?|books?|ebooks?|kindle)$')
RE_SERIES_WORDS732 = re.compile(r'\b(series|trilogy|duology|quartet|saga|sequence|cycle|chronicles?|light novels?|novels?|mysteries|'
                                r'mystery|books?|universe|of|and|chronological|publication|reading|order)\b')


RE_WEB861 = re.compile(r'(?i)\s*\((?:web|web ?novel|web version|web serial)\)\s*$')


@text_cache950
def series_key732(n):
    n = re.sub(r'\([^)]*\)', ' ', RE_WEB861.sub(' webversion', str(n or '')))  # F861: the web version is another division of the story, never the book series
    return re.sub(r'\s+', '', RE_SERIES_WORDS732.sub(' ', re.sub(r'\bvs\b', 'versus', fold(n))))


def series_keys732(n):
    """The name's key and the key of its part after the last ':' ('Discworld: Death' -> also 'death')."""
    ks = {series_key732(n)}
    if ':' in str(n or ''): ks.add(series_key732(str(n).rsplit(':', 1)[1]))
    return {k for k in ks if len(k) >= 4}


def author_list732(s):
    """'A and B, C' (listing authorName) -> ['A', 'B', 'C']."""
    return list(_authors1044(str(s or '')))


@functools.lru_cache(maxsize=65536)
def _authors1044(s): return tuple(a.strip() for p in s.split(', ') for a in re.split(r'\s+(?:and|&|und)\s+', p) if a.strip())


def lib_series_names732(lid):
    if lid not in A.LIB_SERIES_NAMES: A.load_series_names(lid)
    return A.LIB_SERIES_NAMES.get(lid)


def audio_series_index732(audio_items):
    """{author surname: {series name: number of audiobooks}} from the audiobook listings [(lib, item)] (names with recording labels left
    out)."""
    out = {}
    for lid, it in audio_items:
        m = (it.get('media') or {}).get('metadata') or {}
        for sn, _ in A.split_series_name(m.get('seriesName'), lib_series_names732(lid)):
            sn = ebook_series_name748(sn)  # F748: 'Harry Potter (Full-Cast Edition)' counts as 'Harry Potter'
            if not sn or RE_AUDIO_SUB.search(sn) or re.search(r'(?i)gesprochen|sprecher', sn): continue
            for s_ in {surname(a) for a in author_list732(m.get('authorName'))}:
                out.setdefault(s_, {})[sn] = out.get(s_, {}).get(sn, 0) + 1
    return out


def _audio_match732(name, surs, idx):
    """The audiobook series (same author) that is this e-book series in another spelling: equal key, equal part after ':', or one key
    containing the other (>= 7 letters). -> name or None (none / two different series)."""
    ks = series_keys732(name)
    if not ks: return None
    hits = {}
    for s_ in surs:
        for an, cnt in (idx.get(s_) or {}).items():
            if __import__('abs_series').umbrella_series692(an): continue  # never the bare franchise ('Star Wars')
            if bool(RE_WEB861.search(str(name or ''))) != bool(RE_WEB861.search(an)): continue  # F861: 'The Wandering Inn (Web)' is not the book series
            # a franchise sub-series only in the same words ('Thrawn' is Legends' Thrawn Trilogy or the canon Thrawn - not guessed)
            if __import__('abs_series').franchise_series692(an) and series_key732(an) != series_key732(name): continue
            aks = series_keys732(an)
            if ks & aks or any(min(len(k), len(a)) >= 7 and (k in a or a in k) for k in ks for a in aks): hits[an] = hits.get(an, 0) + cnt
    if not hits: return None
    same_ = [n for n in hits if n.lower() == str(name).lower()]  # 'Night Angel (Deutsch)' stays itself next to 'Night Angel'
    if same_: return same_[0]
    top = sorted(hits.items(), key=lambda x: (-x[1], x[0]))[0][0]
    return top if all(series_keys732(n) & series_keys732(top) or series_key732(n) == series_key732(top) for n in hits) else None


def _is_author_name732(name, authors):
    f_ = fold(name).split()
    for a in authors:
        fa = fold(' '.join(reversed(str(a).split(', '))) if ',' in str(a) else a).split()
        if f_ == fa or (f_ and fa and f_[-1] == fa[-1] and all(len(t) == 1 for t in f_[:-1]) and len(f_) > 1): return True
    return False


def only_names732(path):
    """The series names on the chain's list ebook_only_series.json (same formats as only_series730)."""
    d = A.rw_json(path, track=False) if os.path.exists(path) else None
    if isinstance(d, dict): d = d.get('series') if isinstance(d.get('series'), list) else list(d)
    return [x if isinstance(x, str) else (x.get('series') or x.get('name') or '') for x in d or [] if isinstance(x, (str, dict))]


_EB_AUTH858 = {}  # e-book series name -> its authors' surnames


def eb_names858(ebooks):
    """Fills _EB_NAMES741 and _EB_AUTH858 from the e-book listings."""
    from collections import Counter
    _EB_NAMES741.clear(); _EB_AUTH858.clear()
    for l_, it in ebooks:
        m = (it.get('media') or {}).get('metadata') or {}
        for sn, _ in A.split_series_name(m.get('seriesName'), lib_series_names732(l_)):
            _EB_NAMES741.setdefault(series_key732(sn), Counter())[sn] += 1; _EB_AUTH858.setdefault(sn, set()).update({surname(a) for a in author_list732(m.get('authorName'))} - {''})


_EB_NAMES741 = {}  # series key -> Counter(e-book series names), filled by run_task


def series_fix732(title, authors, series, idx, eb_counts, twin_series=None, only_series=(), unsure_twin=False, lang='', folder='', folder_no=None):
    """-> (new series [(name, seq)] or None when nothing changes, [reasons]). series: [(name, seq)]; eb_counts: {series key: number of
    e-books carrying it}; twin_series: the series [(name, seq)] of the e-book's sure audiobook twin (None = no twin)."""
    if not series: return None, []
    surs = {surname(x) for a in authors if a for x in author_list732(a)} - {''}
    only_ = {series_key732(n) for n in only_series}
    new, why = [], []
    if twin_series:  # the twin's series wins when none of its series is the e-book's
        tk = set().union(*({series_key732(n)} | series_keys732(n) for n, _ in twin_series))
        if not any(({series_key732(n)} | series_keys732(n)) & tk or _audio_match732(n, surs, idx) in {t for t, _ in twin_series} for n, _ in series):
            return list(twin_series), [f"series {', '.join(n for n, _ in series)} -> the audiobook twin's {', '.join(n for n, _ in twin_series)}"]
    for name, seq in series:
        # F858: a name the author's audiobooks (or the twin) really carry is no junk - 'Woolsey-Ferriday [chronological order]': the twin step wrote it, this one took it off again, every run
        own858_ = any(name in (idx.get(s_) or {}) for s_ in surs) or any(name == n_ for n_, _ in twin_series or [])
        # F1448 ('The Hundred Thousand Kingdoms', 'Inheritance Trilogy [Jemisin]' #1): the author in a bracket tells two series of one name apart, it is no junk; the whole entry with its number was thrown away
        if not own858_ and (m_ := re.fullmatch(r'(.*\w.*?)\s*[(\[]([^()\[\]]+)[)\]]', name)) and surname(m_[2]) in surs and not RE_SERIES_JUNK732.search(m_[1]):
            # review: a series is ONE entry per name in Audiobookshelf - where only another author's books have the bare name, the bracket keeps the two apart
            who_ = {s_ for s_, d_ in idx.items() if any(str(n_).lower() == m_[1].lower() for n_ in d_ or ())} | {s_ for n_, a_ in _EB_AUTH858.items() if n_.lower() == m_[1].lower() for s_ in a_}
            if who_ and not who_ & surs: new.append((name, seq)); continue
            why.append(f"'{name}' -> '{m_[1]}' (the author in brackets)"); name = m_[1]
        if not own858_ and RE_SERIES_JUNK732.search(name) or (_is_author_name732(name, authors) and fold(name) not in fold(title)):
            why.append(f"junk series '{name}' removed"); continue
        if __import__('abs_series').umbrella_series692(name): new.append((name, seq)); continue  # 'Star Wars' next to its sub-series stays
        best = _audio_match732(name, surs, idx)
        # F1323 (raw-import bench 2026-12-24: 'Paladins of Shannara' #1 and 'Shannara' #1 both became 'Shannara (Chronological Order)' #1): another book of this language holds the number in the
        # audiobooks' longer series - it is another count. A name other volumes or the folder have stays; a reading order takes no number over (series_plan counts it from the other volumes)
        if best and best != name and num(seq) and any(t2 != core_title(title) and (not lang or not l2 or l2 == lang) for t2, l2 in (_HELD1323.get(best.lower()) or {}).get(num(seq), ())):
            if fold(name) == fold(folder) or any(t2 != core_title(title) for v in (_HELD1323.get(name.lower()) or {}).values() for t2, _ in v): new.append((name, seq)); continue
            if RE_ORDER818.search(best) or RE_ORDER818.search(name): why.append(f"'{name}' -> audiobook spelling '{best}', without the number of another book"); new.append((best, '')); continue
        # F1644 ('Prelude to Foundation', file: 'Foundation (Publication Order)' #6, folder 'Foundation/01 - ...'): an order the file names and the library's series does not is another count. Its number goes when another volume here has it (above: #6 is
        # 'Foundation's Edge') or the folder of this very series says another one; fill_folder_numbers gives the folder's when the others are counted that way
        if best and best != name and num(seq) and RE_ORDER818.search(name) and not RE_ORDER818.search(best) and folder_no not in (None, '') and num(folder_no) != num(seq) and series_key732(best) == series_key732(folder):
            why.append(f"'{name}' -> audiobook spelling '{best}', without the number of another count"); new.append((best, '')); continue
        if best:
            if best != name: why.append(f"'{name}' -> audiobook spelling '{best}'")
            if (m_ := re.search(r'\s0*(\d+)$', name)) and series_key732(name[:m_.start()]) == series_key732(best): seq = m_.group(1)  # 'Guild Mage 06' #1
            new.append((best, seq)); continue
        # user 2026-12-21 (Phileasson-Saga in 3 spellings): an e-book-only series takes the spelling most e-books of it carry
        c_ = _EB_NAMES741.get(series_key732(name))  # of the same author only: Jemisin's 'Inheritance Trilogy' is not Paolini's 'The Inheritance Cycle'
        if c_: c_ = type(c_)({n_: v_ for n_, v_ in c_.items() if n_ == name or not _EB_AUTH858.get(n_) or _EB_AUTH858[n_] & surs})
        if c_ and (top_ := c_.most_common(1)[0][0]) != name and c_[top_] > c_.get(name, 0):
            why.append(f"'{name}' -> the e-books' spelling '{top_}'"); new.append((top_, seq)); continue
        k_ = series_key732(name)
        if twin_series == [] and k_ and k_ not in only_ and not (k_ in series_key732(title) and k_ != series_key732(core_title(title))):  # Piranesi 'Battlemage Farmer #3': the sure (Audible) twin has no series
            why.append(f"'{name}' removed - the audiobook twin has no series and no audiobook series of the author is it"); continue
        t_ = re.sub(r'(?i)^\s*book\s*\d+\s*-\s*|,?\s*\d+\s+of\s+\d+\s*$', '', str(title or ''))
        t_ = re.split(r'\s*(?::|\s-\s)\s*', t_)[0]
        if num(seq) in ('', '1', '0') and eb_counts.get(k_, 0) <= 1 and k_ and k_ not in only_ and not twin_series and not unsure_twin \
           and (k_ == series_key732(t_) or FP.misspelt1478(name, t_, seq)) and not re.search(r'(?i)\b(?:vol(?:ume)?|book|band|teil|part)\.?\s*\d', str(title or '')):
            why.append(f"single novel '{name}' is no series - removed"); continue
        new.append((name, seq))
    seen_ = {}
    for n, q in new:  # one entry per series (the numbered one)
        if n not in seen_ or (num(q) and not num(seen_[n])): seen_[n] = q
    new = [(n, seen_[n]) for n in dict.fromkeys(n for n, _ in new)]
    new = [(n, clean_number787(q)) for n, q in new]
    odd_ = [q for _, q in series if clean_number787(q) != str(q or '')]
    if odd_: why.append(f"number {', '.join(odd_)} written plainly")  # num() below calls '21.0' and '21' equal: it was never corrected
    if not odd_ and [(n, num(q)) for n, q in new] == [(n, num(q)) for n, q in series]: return None, why
    return new, why


def clean_number787(q):
    """F787 (full check 2026-12-21: 27 e-books with '21.0'): '21.0' -> '21', '03' -> '3'; '2.5', '1-4' and '' stay."""
    q = str(q or '').strip()
    return num(q) if re.fullmatch(r'\d+\.\d*0|0\d+(?:\.\d+)?', q) else q


SMALL788 = {'of', 'the', 'a', 'an', 'and', 'or', 'in', 'on', 'to', 'for', 'by', 'at'}
TEMP788 = ' (merge788)'


def best_spelling788(counts, titles=(), german=False):
    """F788: the right spelling of one series written with different capitals. counts: {spelling: books}. English: fewest capital mistakes
    ('Heroes Of Olympus', 'Artemis fowl', 'ERAGON'), then most books, then the spelling a book title uses; German: the title first (a small
    adjective is right there: 'Die unendliche Geschichte'). None on a tie: nothing is guessed."""
    def bad(n):
        ws, b = n.split(), 0
        for i, w in enumerate(ws):
            c = re.sub(r'^\W+|\W+$', '', w)
            if not c or not c[0].isalpha(): continue
            if len(c) > 3 and c.isupper(): b += 2; continue
            free = i in (0, len(ws) - 1) or ws[i - 1][-1] in ':-–/('
            if c.lower() in SMALL788: b += not free and c[0].isupper()
            elif c.lower() not in ('with', 'from', 'as', 'into'): b += c[0].islower()  # both are used: the books decide
        return b
    caps = lambda n: sum(1 for w in n.split() if len(w) > 3 and w.isupper())
    rank = {n: ((caps(n), -any(n in str(t) for t in titles), -c) if german else (bad(n), -c, -any(n in str(t) for t in titles))) for n, c in counts.items()}
    top = sorted(rank, key=lambda n: rank[n])
    return None if len(top) > 1 and rank[top[0]] == rank[top[1]] else top[0]


RE_ORDER818 = re.compile(r'(?i)\s*[(\[](?:chronological|publication|published|reading)(?:\s+order)?[)\]]$')


def clean_series818(name, titles=()):
    """F818 (reading 2026-12-22: 56 series names of 704 books): shop wording is no part of a series name - 'Animus Series', 'A Hercule Poirot
    Mystery', 'A Jack Ryan Novel (chronological order)', 'Last Kingdom (formerly Saxon Tales)', '86--EIGHTY-SIX'. 'The Stormheart Series' ->
    'Stormheart', but 'The House Witch' when a book is called that. Editions ('Harry Potter (Full-Cast Editions)') and umbrellas stay."""
    n = str(name or '').strip()
    if not n or re.search(r'[(\[][^()\[\]]*(?:cast|narrated|gesprochen|gelesen|dramati|abridged|edition)', n, re.I): return n
    x = re.sub(r'(?i)\s*\(formerly [^()]*\)$', '', RE_ORDER818.sub('', n)).strip()
    if m := re.fullmatch(r'(.+\w) Series', x):
        x = m[1]
        if x.startswith('The ') and len(x) > 7 and not any(str(t or '').lower().startswith(x.lower()) for t in titles): x = x[4:]
    if m := re.fullmatch(r'An? (.+\w) (?:Novel|Mystery|Thriller)s?', x): x = m[1]
    x = re.sub(r'(?<=\w)--(?=\w)', '—', x)
    return x if len(re.sub(r'\W', '', x)) >= 3 and not re.fullmatch(r'(?i)(?:the )?(?:light|web|graphic|book|novel|mystery|short|original|new|main|first|second)', x) else n


def series_small899(name):
    """F899: the small words of an English series name in small letters, like a title's (small_words795); the letter A of a class or rank is none ('Rank A Hunters')."""
    new = __import__('abs_series').small_words795(name).split(' '); old = str(name or '').split(' ')
    return ' '.join(o if o == 'A' and re.fullmatch(r'(?i)rank|class|grade|type|plan|team|level|tier|vitamin|section|group|project', old[i - 1]) else n for i, (o, n) in enumerate(zip(old, new)))


def order_clash818(rows):
    """Two reading orders of one series in ONE library: the same number on two different books -> the names stay apart."""
    seen, own_ = {}, {}
    for _, sn, lid, it, m, _ in rows:
        for s_, q in A.split_series_name(m.get('seriesName'), lib_series_names732(lid)):
            if s_ == sn and q and seen.setdefault((lid, num(q)), fold(m.get('title'))) != fold(m.get('title')): return True
            if s_ == sn and q and own_.setdefault((lid, it['id']), num(q)) != num(q): return True  # review: one book in BOTH orders - a number would be lost
    return False


def aliases818(old, new, lids):
    """Audible's name leads to the new one from now on (else the next sync writes it back); earlier aliases and hidden gaps follow."""
    with A.IO_LOCK:
        for lid, m_ in (A.rw_json(A.SERIES_ALIASES_FILE, track=False) or {}).items():  # another process may have added some
            for k, v in (m_ or {}).items(): A.SERIES_ALIASES.setdefault(lid, {}).setdefault(k, v)
        for lid in lids:
            al = A.SERIES_ALIASES.setdefault(lid, {})
            for k in [k for k, v in al.items() if v == old]: al[k] = new
            al.pop(new, None); al[old] = new
        A.rw_json(A.SERIES_ALIASES_FILE, A.SERIES_ALIASES)
    # review: the series index (rebuilt by the next series task only) still named the old series - Audible's 'Animus' became 'Animus Series' again
    import abs_series as S
    f_ = A.rw_json(A.SERIES_INDEX_FILE, track=False) or {}
    for ix_ in (f_, A.SERIES_INDEX):
        for lid in lids:
            d_ = ix_.get(lid) or {}
            for k, e in list(d_.items()):
                if old not in [e.get('name')] + list(e.get('names') or []): continue
                e['names'] = sorted({new if n == old else n for n in e.get('names') or []}); e['name'] = new if e.get('name') == old else e.get('name')
                if (k2 := f"{','.join(sorted(S.series_variant(new)))}|{S.series_key(new)}") != k and e['names'] == [new]: d_.pop(k); d_.setdefault(k2, e)
    if f_: A.rw_json(A.SERIES_INDEX_FILE, f_)
    # review: the change watch saw 'series was changed outside the script' on every renamed audiobook (92 on 2026-12-22) and checked each one again at all sources
    rx_ = re.compile(r'(^|, )' + re.escape(A.listing_value('series', old)) + r'(?= #|, |$)'); hit_ = False
    with A.IO_LOCK:
        for key, m_ in A.LAST_WRITTEN.items():
            w_ = m_.get('series') if isinstance(m_, dict) and key.split('_')[0] in lids else None
            if isinstance(w_, dict) and (o_ := rx_.sub(lambda m: m.group(1) + A.listing_value('series', new), str(w_.get('ours') or ''))) != w_.get('ours'): w_['ours'] = o_; hit_ = True
    if hit_: A.rw_json(A.LAST_WRITTEN_FILE, A.LAST_WRITTEN)
    p = os.path.join(A.SCRIPT_DIR, 'missing_hidden.json'); hid = A.rw_json(p, track=False) or {}; hs = hid.get('series') if isinstance(hid, dict) else None
    if isinstance(hs, list) and (add := [x.replace(old, new) for x in hs if x == old or str(x).endswith('|' + old)]):
        hid['series'] = hs + [x for x in add if x not in hs]; A.rw_json(p, hid)


def heal_aliases901(names, dry=False):
    """F901: an alias leads to the name the library has NOW. aliases818 follows only its own renames - 'The Bound and the Broken' -> 'The Bound and The Broken'
    stayed in the table after the series was renamed the other way. names: {library: {series names}}. -> [(library, alias, old target, new target | None)]."""
    out = []
    for lid, held in names.items():
        low = {}
        for n in held: low.setdefault(n.lower(), set()).add(n)
        for k, v in list((A.SERIES_ALIASES.get(lid) or {}).items()):
            now = low.get(str(v).lower()) or set()
            if len(now) != 1 or v in now or A.alias_key870(k) in A.USER_ALIAS870: continue
            t = next(iter(now)); out.append((lid, k, v, t if t != k else None))
    for lid, k, v, t in out: logging.info(f"   📚 Series alias '{k}' -> '{v}': " + (f"now '{t}'" if t else 'turned round, the library uses the first one'))
    if out and not dry and not A.DRY_RUN:
        with A.IO_LOCK:
            for lid, m_ in (A.rw_json(A.SERIES_ALIASES_FILE, track=False) or {}).items():  # another process may have added some
                for k, v in (m_ or {}).items(): A.SERIES_ALIASES.setdefault(lid, {}).setdefault(k, v)
            for lid, k, v, t in out:
                al = A.SERIES_ALIASES[lid]
                if t: al[k] = t
                else: al.pop(k, None); al[v] = k
            A.rw_json(A.SERIES_ALIASES_FILE, A.SERIES_ALIASES)
    return out


def series_spelling788(stock, st, dry=False):
    """F788 (user 2026-12-21: 'doppelte reihen mit leicht anderer schreibweise'): ABS compares series names without capitals and drops such a
    change silently - 'ERAGON' -> 'Eragon' was journaled every run and never happened. The series OBJECT is renamed instead; two objects of
    one library are merged (the wrong one gets a temporary name, its books are linked to the right one, ABS removes it when empty).
    stock: [(library id, listed item)] of all libraries -> number of changed series."""
    from collections import Counter
    g, n_ = {}, 0
    for lid, it in stock:
        m = (it.get('media') or {}).get('metadata') or {}; tags = __import__('abs_series').expand_locks({t.strip() for t in (it.get('media') or {}).get('tags') or [] if isinstance(t, str)})
        for sn, _ in A.split_series_name(m.get('seriesName'), lib_series_names732(lid)):
            old_ = sn[:-len(TEMP788)] if sn.endswith(TEMP788) else sn  # left over from a stopped merge
            if old_: g.setdefault(old_.lower(), []).append((old_, sn, lid, it, m, bool({'lock_all', 'lock_series'} & tags)))
    # F818: the names without shop wording join the group of the clean name (same author, no two orders in one library)
    clean_ = {}
    hold821_ = os.path.exists(os.path.join(A.SCRIPT_DIR, 'series_names818.hold'))  # F821: Shelfhound's copy of the gap task must know the new names first
    if hold821_: logging.info("   📚 Series names stay as they are (series_names818.hold)")
    for k, rows in [] if hold821_ else sorted(g.items()):
        best_ = clean_series818(rows[0][0], [r[4].get('title') for r in rows])
        if {lang_of(r[4].get('language')) for r in rows} - {''} == {'english'}: best_ = series_small899(best_)  # F899: 'Heroes Of Olympus', 'Chronicles of The One'
        if best_ != rows[0][0] and not any(r[5] for r in rows): clean_[k] = best_
    if not hold821_:
        try: clean_.update(one_name907(g, clean_, A.SERIES_ALIASES if isinstance(A.SERIES_ALIASES, dict) else {}, A.RESULTS))
        except Exception as e: logging.warning(f"   📚 Series in two spellings: not compared ({type(e).__name__}: {e})")
    dec_ = {}  # review: a rename you undid stays undone (abs_undo.py notes it like an undone merge)
    for f_ in ('merge_decisions.json', 'ebook_merge_decisions.json'):
        d_ = A.rw_json(os.path.join(A.SCRIPT_DIR, f_), track=False)
        if isinstance(d_, dict): dec_.update(d_)
    kept_ = __import__('abs_series').kept_apart
    undone_ = set()  # F899: only undone in ONE library - the other one's new capitals did not count as the better spelling either
    for k, new in clean_.items():
        if any(kept_(dec_, 'series', l_, n_, new) for l_, n_ in {(r[2], r[0]) for r in g[k]}): clean_[k] = None; undone_ |= {k} if new.lower() == k else set(); continue
        k2 = new.lower(); rows = g[k]; there = g.get(k2) if k2 != k else None
        sur = lambda rs: {surname(a) for r in rs for a in author_list732(r[4].get('authorName'))}
        if there and (any(r[5] for r in there) or not sur(there) & sur(rows) or order_clash818(rows + there)):
            logging.info(f"   📚 Series '{rows[0][0]}' keeps its name: '{new}' is there with other books / another order"); clean_[k] = None; continue
        if k2 != k: g[k2] = (there or []) + g.pop(k)
    want_ = {v.lower(): v for v in clean_.values() if v}
    ids = {}
    for k, rows in sorted(g.items()):
        if (len({r[1] for r in rows}) < 2 and k not in want_) or k in undone_ or any(r[5] for r in rows): continue
        if (only_ := getattr(A, 'ONLY1105', None)) is not None and not any(f"{r[2]}_{r[3]['id']}" in only_ for r in rows): continue  # F1105: no new e-book stands in it
        best = want_[k] if k in want_ and {r[0].lower() for r in rows} != {k} else best_spelling788(Counter(r[0] for r in rows), [r[4].get('title') for r in rows], sum(lang_of(r[4].get('language')) in ('de', 'german', 'deutsch') for r in rows) * 2 >= len(rows))
        if best and k in want_ and best.lower() == want_[k].lower(): best = want_[k]  # F899: another capital only
        if not best: logging.info(f"   📚 Series spellings {sorted({r[1] for r in rows})}: no clear one"); continue
        for lid in dict.fromkeys(r[2] for r in rows):
            if lid not in ids:
                try: ids[lid] = ((A.abs_session.get(f"{A.ABS_URL}/api/libraries/{lid}", params={'include': 'filterdata'}, timeout=120).json() or {}).get('filterdata') or {}).get('series') or []
                except Exception as e: logging.info(f"   📚 Series of {lid} not listed ({type(e).__name__})"); ids[lid] = []
            objs = [o for o in ids[lid] if str(o.get('name') or '') in {r[1] for r in rows if r[2] == lid}]
            if not objs or all(o['name'] == best for o in objs): continue
            cnt = Counter(r[1] for r in rows if r[2] == lid)
            keep = sorted(objs, key=lambda o: (o['name'] != best, o['name'].endswith(TEMP788), -cnt[o['name']]))[0]
            logging.info(f"   📚 Series {sorted(o['name'] for o in objs)} -> '{best}'")
            if dry or A.DRY_RUN: n_ += 1; continue
            ok = True
            for o in objs:
                if o is keep: continue
                if not o['name'].endswith(TEMP788) and not _rename788(lid, o, o['name'] + TEMP788, None): ok = False; continue
                was = o['name'] if not o['name'].endswith(TEMP788) else o['name'][:-len(TEMP788)]
                for r in [r for r in rows if r[2] == lid and r[1] in (o['name'], was) and r[1] != keep['name']]:
                    em = full(r[3]['id'])['media']['metadata']; cur = em.get('series') or []
                    if not any(x.get('name') == was + TEMP788 for x in cur): continue
                    new = [{'name': keep['name'] if x.get('name') == was + TEMP788 else x.get('name'), 'sequence': x.get('sequence')} for x in cur]
                    by_ = {}  # review: a book in both spellings is linked once, with its number
                    for x in new:
                        if not (by_.get(x['name']) or {}).get('sequence'): by_[x['name']] = x
                    new = list(by_.values())
                    em['series'] = [dict(x, name=was) if x.get('name') == was + TEMP788 else x for x in cur]
                    ok = bool(A.abs_update(r[3]['id'], f"{lid}_{r[3]['id']}", em.get('title'), {'series': new}, em, 'series_spelling788')) and ok
            if keep['name'] != best: ok = _rename788(lid, keep, best, keep['name']) and ok
            if ok and k in want_:
                for old_ in sorted({r[0] for r in rows if r[2] == lid and r[0] != best}): aliases818(old_, best, [lid])  # another capital only too (F899): older aliases led to 'Heroes Of Olympus', the index named it
            n_ += bool(ok)
    if n_: st['series_spelling'] = n_
    try:  # F901: the names after the renames above
        now_ = {}
        for lid in dict.fromkeys(l for l, _ in stock):
            if A.SERIES_ALIASES.get(lid): now_[lid] = {str(o.get('name')).strip() for o in ((A.abs_session.get(f"{A.ABS_URL}/api/libraries/{lid}", params={'include': 'filterdata'}, timeout=120).json() or {}).get('filterdata') or {}).get('series') or [] if o.get('name')}
        heal_aliases901(now_, dry)
    except Exception as e: logging.info(f"   📚 Series aliases not checked ({type(e).__name__})")
    return n_


def spelling_pass790(stock, st, dry=False):
    """F790: the spelling map from all libraries, then every book whose publisher / narrator is written differently. -> number of books."""
    from collections import Counter
    import abs_series as S
    val = {'publisher': Counter(), 'narrators': Counter()}
    md = lambda it: (it.get('media') or {}).get('metadata') or {}
    for _, it in stock:
        if md(it).get('publisher'): val['publisher'][md(it)['publisher']] += 1
        for n in str(md(it).get('narratorName') or '').split(', '):
            if n: val['narrators'][n] += 1
    m = S.spellings790(val, A.rw_json(A.SPELL790_FILE, track=False) if os.path.exists(A.SPELL790_FILE) else None)
    # F909 review: a name you hold on a book (lock / your own value) is no misspelling - on no book
    held = {S.spell_key790(n) for lid, it in stock if 'narrators' in (A.MANUAL_FIELDS.get(f"{lid}_{it['id']}") or {})
            or 'lock_narrators' in S.expand_locks({t.strip() for t in (it.get('media') or {}).get('tags') or [] if isinstance(t, str)}) for n in str(md(it).get('narratorName') or '').split(', ')}
    m['narrators'] = {k: v for k, v in m['narrators'].items() if k not in held or S.spell_key790(v) == k}
    who_ = {}  # F981 review: a name two or more authors here have as publisher is a house (a list: only its keys count)
    for _, it in stock:
        if md(it).get('publisher') and md(it).get('authorName'): who_.setdefault(S.spell_key790(md(it)['publisher']), set()).add(fold(str(md(it)['authorName']).split(', ')[0]))
    m['houses'] = sorted(k for k, a in who_.items() if k and len(a) > 1)
    if not dry and not A.DRY_RUN: A.rw_json(A.SPELL790_FILE, m); S.set_typos909(m)
    done = 0
    for lid, it in stock:
        ns = [n for n in str(md(it).get('narratorName') or '').split(', ') if n]
        want = S.apply_spellings790({'publisher': md(it).get('publisher'), 'narrators': ns}, m, audio=lid in A.LIBRARY_IDS)
        # F981: no publisher at all - on an audiobook it goes here (Audible's fills the empty field), an e-book gets its ISBN edition's (run_task)
        if lid in A.LIBRARY_IDS and want.get('publisher') and (pub_none981(lid, it) or RE_PUB_NONE921.match(want['publisher'])): want = dict(want, publisher='')
        fields = [f for f, c in (('publisher', md(it).get('publisher')), ('narrators', ns)) if want.get(f) != c and not A.yours981(f"{lid}_{it['id']}", f, c)]
        sub_ = md(it).get('subtitle') and lid in A.LIBRARY_IDS and sub_series761(md(it)['subtitle'], [{'name': n} for n, _ in A.split_series_name(md(it).get('seriesName'), lib_series_names732(lid))])  # F791
        ti_ = S.small_words795(md(it).get('title')) if A.map_language(md(it).get('language') or '') == 'English' else md(it).get('title')  # F795
        if not fields and not sub_ and ti_ == md(it).get('title'): continue
        key = f"{lid}_{it['id']}"
        if dry: done += 1; logging.info(f"   📚 '{md(it).get('title')}': " + (f"subtitle '{md(it)['subtitle']}' removed " if sub_ else '') + (f"title -> '{ti_}' " if ti_ != md(it).get('title') else '') + ', '.join(f"{f} {md(it).get('publisher') if f == 'publisher' else ns} -> {want[f]}" for f in fields)); continue
        f_ = full(it['id']); em = f_['media']['metadata']; tags = S.expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
        cur = {f: em.get(f) for f in fields if f'lock_{f}' not in tags and f not in (A.MANUAL_FIELDS.get(key) or {}) and em.get(f)}
        up = {f: v for f, v in S.apply_spellings790(cur, m, audio=lid in A.LIBRARY_IDS).items() if v != cur[f]}
        if 'publisher' in cur and want['publisher'] == '' and cur['publisher'] == md(it).get('publisher'): up['publisher'] = ''
        if sub_ and em.get('subtitle') and not {'lock_subtitle', 'lock_title'} & tags and 'subtitle' not in (A.MANUAL_FIELDS.get(key) or {}): up['subtitle'] = ''
        if 'lock_title' not in tags and 'title' not in (A.MANUAL_FIELDS.get(key) or {}) and em.get('title') == md(it).get('title') != ti_: up['title'] = ti_
        if up and A.abs_update(it['id'], key, em.get('title'), up, em, 'spelling790'): done += 1
    if done: st['spelling'] = done; logging.info(f"   📚 Publisher / narrator spelling: {done} books")
    return done


def _rename788(lid, obj, new, journal_old):
    try: r = A.abs_session.patch(f"{A.ABS_URL}/api/series/{obj['id']}", json={'name': new}, timeout=60); ok = r.status_code == 200 and (r.json() or {}).get('name') == new
    except Exception as e: ok = False; logging.info(f"   📚 Series '{obj['name']}': not renamed ({type(e).__name__})")
    if ok: A.LIB_SERIES_CASE.get(lid, {})[str(new).strip().lower()] = {str(new).strip()}  # F901
    if ok and journal_old: A.journal_change(f"series:{obj['id']}", '', new, 'series_name', journal_old, new, 'series_spelling788', {'lib': lid})
    return ok


def folder_number858(it):
    m = re.match(r'0*(\d{0,3}(?:\.\d+)?)\s+-\s+', str(it.get('path') or it.get('relPath') or '').rstrip('/').split('/')[-1]); q = m.group(1) if m else None
    return None if q is None else num('0' + q if q.startswith('.') else q or '0')


def twin_numbers858(series, tws, fnum):
    """F858 (whole stock 2026-12-22, user 'series are very important to me'): the e-book has the audiobook's series under another number ('The Last Wish'
    0.5 / 0.1, 'Perfect Shadow' 3.5 / 0) -> the series with the audiobook's number. Not when the e-book's own folder names the e-book's number
    ('Genghis' #3 beside the audiobook 'Genghis' #1: another volume). -> new list or None."""
    # the same name only ('Riyria Universe' is not 'The Riyria Chronicles', though their keys are equal); one name under two numbers says nothing
    tw_ = {}; out = []
    for n, q in tws:
        if num(q): tw_[fold(n)] = q if num(tw_.get(fold(n), q)) == num(q) else ''
    for n, q in series:
        t_ = tw_.get(fold(n)); own_ = fnum is not None and num(q) == fnum or '-' in str(q) and fnum != num(t_)  # a collection (#1-3) only when the folder names the audiobook's number
        out.append((n, t_ if t_ and num(q) != num(t_) and not own_ else q))
    return out if out != list(series) else None


def series_names858(ebooks, audio):
    """{(series key, author's surname): {name: Counter(language)}} - an audiobook counts double: it alone proves the series, of the e-books it takes two.
    By author: 'Inheritance' is Paolini's Cycle and Jemisin's Trilogy; by language: 'Night Angel' and 'Night Angel (Deutsch)'."""
    from collections import Counter
    out = {}
    for w_, rows in ((1, ebooks), (2, audio)):
        for l_, it in rows:
            m = (it.get('media') or {}).get('metadata') or {}
            for n in {ebook_series_name748(n) for n, _ in A.split_series_name(m.get('seriesName'), lib_series_names732(l_))}:
                for s_ in {surname(a) for a in author_list732(m.get('authorName'))}: out.setdefault((series_key732(n), s_), {}).setdefault(n, Counter())[lang_of(m.get('language'))] += w_
    return out


def other_volume1416(ctx, it, name, fnum):
    """F1416 ('Rebuild the World: Alaska' in 'Rebuild the World/01 - ...', cleared as a single novel on 2026-12-22, then volume 3 came): one more e-book in the SAME series folder carries the series with the number of its own folder, and
    that is another number: two volumes are a series. A single book stays without one (your rule)."""
    d = str(it.get('path') or '').rstrip('/').rsplit('/', 1)[0]
    return any(q and q != fnum and i != it.get('id') for i, q in ((ctx.get('dirs1416') or {}).get((d, fold(name))) or {}).items())


def dirs1416(books):
    """{(series folder, folded series name): {item id: number}} of the e-books whose series number is the 'NN - ' of their folder."""
    out = {}
    for l_, it in books:
        if it.get('isMissing') or not (f := folder_number858(it)): continue
        for n, q in A.split_series_name(((it.get('media') or {}).get('metadata') or {}).get('seriesName') or '', lib_series_names732(l_)):
            if num(q) == f: out.setdefault((str(it.get('path') or '').rstrip('/').rsplit('/', 1)[0], fold(n)), {})[it.get('id')] = f
    return out


def folder_series858(lid, it, em, ctx, dry, st, look=False):
    """F858: an e-book without a series in the chain's folder Author/Series/NN - Title ('The Wandering Inn: Volume 5') gets that series and number when at
    least two other e-books or an audiobook of the author carry the series. A lone name ('The Scarlet Pimpernel') proves nothing."""
    parts = str(it.get('path') or '').rstrip('/').split('/'); fnum = folder_number858(it)
    root_ = next((i for i, p_ in enumerate(parts) if p_ in ('ebooks', 'non_fiction_books')), None)
    if root_ is None or len(parts) - root_ != 4 or not fnum: return False
    name = parts[root_ + 2].replace('_ ', ': ').strip(); k_ = series_key732(name); authors = [a.get('name') for a in em.get('authors') or [] if a.get('name')]
    if len(k_) < 4 or RE_WEB861.search(name) or RE_SERIES_JUNK732.search(name) and not RE_ORDER818.search(name): return False  # (Web): web_pass861
    if surname(parts[root_ + 1]) not in {surname(x) for a in authors for x in author_list732(a)}: return False
    key = f"{lid}_{it['id']}"
    if 'series' in (A.MANUAL_FIELDS.get(key) or {}): return False  # you took it off
    if (e_ := A.journal_last(key, 'series')) and e_.get('source') == TWIN_SOURCE and not e_.get('new'): return False  # the twin step took it off: the audiobook has none
    la = lang_of(em.get('language')); c_ = {}
    for a in {surname(x) for a in authors for x in author_list732(a)}:
        for n, by_ in ((ctx.get('names858') or {}).get((k_, a)) or {}).items(): c_[n] = max(c_.get(n, 0), sum(v for l_, v in by_.items() if not la or not l_ or l_ == la))
    near_ = [n for n, v in c_.items() if v == 1 and fold(n) == fold(name)] if not any(v >= 2 for v in c_.values()) and other_volume1416(ctx, it, name, fnum) else []  # F1416
    c_ = {n: v for n, v in c_.items() if v >= 2 or n in near_}
    best = next((n for n in c_ if fold(n) == fold(name)), None) or (next(iter(c_)) if len(c_) == 1 else None)  # two series of one key: only the folder's own name
    if not best or __import__('abs_series').umbrella_series692(best) or best.lower() in A.user_dropped(key, 'series'): return False
    md_ = {'title': em.get('title'), 'authorName': ', '.join(authors), 'language': em.get('language')}
    tw, how = _same_twin(md_, {}, ctx.get('by_title') or {}, {}, it.get('path'))
    if tw and how == 'title':  # 'The Wandering Inn: Volume 5' is not the audiobook 'The Wandering Inn'
        am = (tw[1].get('media') or {}).get('metadata') or {}
        if not same_book({**em, 'series': []}, {**am, 'authors': [{'name': x} for x in author_list732(am.get('authorName'))], 'series': [{'name': n, 'sequence': q} for n, q in A.split_series_name(am.get('seriesName'), lib_series_names732(tw[0]))]})[0]: tw = None
    if tw := tw or hc_twin834(key, md_):  # its audiobook knows better: no series or another number there -> twin_step decides, else the two write against each other in every run
        am = (tw[1].get('media') or {}).get('metadata') or {}
        if not any(series_key732(ebook_series_name748(n)) == k_ and num(q) == fnum for n, q in A.split_series_name(am.get('seriesName'), lib_series_names732(tw[0]))): return False
    if series_fix732(em.get('title'), authors, [(best, fnum)], ctx['idx'], {**ctx['eb_counts'], k_: ctx['eb_counts'].get(k_, 0) + 1} if near_ else ctx['eb_counts'], None, ctx.get('only') or ())[0] is not None: return False  # the next run would take it off or rename it
    if look: return True
    # F1416 review: the import run of the second volume writes to its new books alone (kept_out1105) - the first volume stood without the series until the next run over the library
    o_ = getattr(A, 'ONLY1105', None); in_ = near_ and o_ is not None and key not in o_ and {str(k).split('_')[-1] for k in o_} & set((ctx.get('dirs1416') or {}).get((str(it.get('path') or '').rstrip('/').rsplit('/', 1)[0], fold(name))) or {})
    if in_: A.ONLY1105 = {*o_, key}
    try:
        ok_, up = written1565(it, lid, em.get('title'), {'series': [{'name': best, 'sequence': None if fnum == '0' and not tw else fnum}]}, em, SERIES_SOURCE732)  # F1414: '00 - ' = no number known
        if up: logging.info(f"   📕 '{em.get('title')}': series (none) -> '{best}' #{fnum} (its folder, other volumes carry it)"); st['series'] = st.get('series', 0) + 1
        return ok_ and not dry
    finally:
        if in_: A.ONLY1105 = o_


def bare_title866(key, m, lib, twin=None):
    """F866 ('The High Republic (Phase III)', live 2026-12-22, is 'A Valiant Vow'): Audible's franchise-cleaned title of a verified audiobook whose own title is
    only the series label; None otherwise. twin: (title, authors) of the audiobook in the e-book's folder - an e-book has no Audible title of its own."""
    Q = __import__('abs_series'); r = {'status': 'ok', 'compare': {'Titel': ['', twin[0]]}} if twin and lib not in A.LIBRARY_IDS and {surname(a) for a in twin[1]} & {surname(a) for a in author_list732(m.get('authorName'))} else A.RESULTS.get(key) or {}; at_ = ([*((r.get('compare') or {}).get('Titel') or ()), '', ''])[1]
    if r.get('status') != 'ok' or not at_ or 'title' in (A.MANUAL_FIELDS.get(key) or {}): return None
    ser = [{'name': n, 'sequence': q} for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(lib))]
    if not Q.franchise_bare_title696(m.get('title'), ser, (), ()): return None
    t = Q.franchise_title694(at_, ser, (), None, {'Star Wars: The High Republic'})
    return t if t and t != m.get('title') and not Q.franchise_bare_title696(t, ser, (), ()) else None


def fixed_series_pass860(books, dry, st):
    """F860 (user 2026-12-22): the fixed list of The High Republic / Padmé for the whole stock at once, e-books without an audiobook included. books
    [(library id, item)]; only a book that already stands under Star Wars and names its author, from the listing alone."""
    Q = __import__('abs_series'); ent = lambda L: sorted((x['name'], num(x.get('sequence'))) for x in L); tw_ = {}
    for lib, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; key = f"{lib}_{it['id']}"; au = author_list732(m.get('authorName')); fk_ = folder_key739(it.get('path'))
        # F1479 ('Path of Deceit' came without any series and without a series folder): the fixed list knows title and author; a book under another series stays
        none_ = not m.get('seriesName') and not out1105(key) and bool(Q.franchise_fixed693(m.get('title'), au, m.get('publishedYear')))
        if 'Star Wars' not in str(m.get('seriesName') or '') and not none_ or not au: continue
        try:
            if t866_ := bare_title866(key, m, lib, tw_.get(fk_)):  # F866: the real title first - the fixed list goes by it
                f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
                if em.get('title') == m.get('title') and not {'lock_all', 'lock_title', 'lock_metadata'} & tags and (dry and not A.DRY_RUN or A.abs_update(it['id'], key, em.get('title'), {'title': t866_, **({'subtitle': ''} if A.sub_repeats667(em.get('subtitle'), t866_) and 'lock_subtitle' not in tags and 'subtitle' not in (A.MANUAL_FIELDS.get(key) or {}) else {})}, em, 'bare_title866')):
                    logging.info(f"   📚 '{em.get('title')}' -> '{t866_}' (only the series label; Audible's title of the verified book)"); m = {**m, 'title': t866_}
            if fk_ and lib in A.LIBRARY_IDS: tw_[fk_] = (m.get('title'), au)  # the audiobooks come first
            fx = Q.franchise_fixed693(m.get('title'), au, m.get('publishedYear'))
            if not fx or 'series' in (A.MANUAL_FIELDS.get(key) or {}): continue
            # review: the whole entries, not 'Phase I #2' inside 'Phase I #2.3'
            cur = [{'name': n, 'sequence': q or None} for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(lib))]
            if ent(Q.franchise_fixed_series693(m.get('title'), au, m.get('publishedYear'), cur, [])) == ent(cur): continue
            f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags or not em.get('authors'): continue
            cur = [{'name': x.get('name'), 'sequence': x.get('sequence') or None} for x in em.get('series') or [] if x.get('name')]
            new = Q.franchise_fixed_series693(m.get('title'), em['authors'], em.get('publishedYear'), cur, [])
            if none_ and (cur or not any(x['name'].startswith('Star Wars') for x in new)): continue
            if none_ and A.without_user_dropped_series(key, new := new + [{'name': 'Star Wars', 'sequence': None}], cur) != new: continue
            if ent(new) == ent(cur): continue  # another order alone is no change (F842)
            if dry and not A.DRY_RUN or A.abs_update(it['id'], key, em.get('title'), {'series': new}, em, 'series_fixed860'):
                st['series'] = st.get('series', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series -> {fx[0]} #{fx[1]} (fixed list)")
        except Exception as e: logging.warning(f"   📚 '{m.get('title')}': fixed series list failed ({type(e).__name__}: {e})")  # one book, not all


def web_plan861(rows, ebooks=None):
    """F861: 'The Wandering Inn (Web)/5 - ... Volume 5' is the fifth volume of the WEB version and not the fifth book ('The Last Light'), which the book
    series holds. rows [(id, title, authors, [(series, number)], path)] of all books, ebooks the ids of the e-books (None: all) -> {id: new series}: at least two
    e-books in the author's folder 'X (Web)' make the series 'X (Web)', numbered by the folder; an 'X: Volume 2' elsewhere joins it when another title of
    the author holds that number in X. A title that stands in X outside the web folder ('Fae and Fare') is the book, wherever its file lies."""
    grp, held, books, out = {}, {}, {}, {}
    in_web = lambda i_, path: (ebooks is None or i_ in ebooks) and bool(RE_WEB861.search(_web_folder861(path))) and folder_number858({'path': path})
    for i_, t, au, ser, path in rows:
        web_ = in_web(i_, path)
        if web_ and au: grp.setdefault((surname(au[0]), fold(RE_WEB861.sub('', _web_folder861(path)))), []).append((i_, RE_WEB861.sub('', _web_folder861(path)).replace('_ ', ': ').strip()))
        for n, q in ser:
            for a in au:
                if num(q): held.setdefault((series_key732(n), num(q), surname(a)), set()).add(core_title(t))
                if not web_: books.setdefault((series_key732(n), surname(a)), set()).add(fold(t))
    for (sur, _), hits in grp.items():
        ids = {i_ for i_, _ in hits}; base = hits[0][1]
        if len(ids) < 2 or not sur or len(series_key732(base)) < 4: continue
        web, k_ = f'{base} (Web)', series_key732(base)
        for i_, t, au, ser, path in rows:
            if sur not in {surname(a) for a in au} or ebooks is not None and i_ not in ebooks: continue
            m_ = re.fullmatch(re.escape(fold(base)) + r'\W+vol(?:ume)?\W*0*(\d+)', fold(t))
            if i_ in ids: q_ = None if not m_ and fold(t) in books.get((k_, sur), set()) else folder_number858({'path': path})
            else: q_ = m_[1] if m_ and held.get((k_, m_[1], sur), set()) - {core_title(t)} else None
            if not q_: continue
            new = [(web, q_)] + [(n, q) for n, q in ser if series_key732(n) not in (k_, series_key732(web))]
            if sorted(new) != sorted((n, num(q)) for n, q in ser): out[i_] = new
    return out


def _web_folder861(path):
    parts = str(path or '').rstrip('/').split('/')
    return parts[-2] if len(parts) > 2 else ''


def web_pass861(ebooks, audio, dry, st):
    rows, by = [], {}
    for l_, it in [*ebooks, *audio]:
        m = (it.get('media') or {}).get('metadata') or {}
        rows.append((it['id'], m.get('title') or '', author_list732(m.get('authorName')), [(n, num(q)) for n, q in A.split_series_name(m.get('seriesName'), lib_series_names732(l_))], it.get('path')))
    for l_, it in ebooks: by[it['id']] = l_
    for i_, new in web_plan861(rows, set(by)).items():  # the audiobooks only show which numbers and titles the book series holds
        try:
            key = f"{by[i_]}_{i_}"; f_ = full(i_); em = f_['media']['metadata']; tags = __import__('abs_series').expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            cur = [(x.get('name'), num(x.get('sequence'))) for x in em.get('series') or []]
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags or 'series' in (A.MANUAL_FIELDS.get(key) or {}) or sorted(cur) == sorted(new): continue
            if dry and not A.DRY_RUN or A.abs_update(i_, key, em.get('title'), {'series': [{'name': n, 'sequence': q or None} for n, q in new]}, em, 'series_web861'):
                st['series'] = st.get('series', 0) + 1; logging.info(f"   📕 '{em.get('title')}': series -> {new[0][0]} #{new[0][1]} (web version, not the book series)")
        except Exception as e: logging.warning(f"   📕 Web version '{i_}': failed ({type(e).__name__}: {e})")  # one book, not all


def series_pass858(all_, audio, ctx, dry, st):
    """F858: every run, from the listings alone: the e-books whose series is missing or numbered otherwise than on their audiobook go through the series
    step at once (the step itself judges; it otherwise sees a book only every few weeks)."""
    from collections import Counter
    all_, audio = list(all_), list(audio); tw_ = {}; n = 0
    ctx = {**ctx, 'idx': audio_series_index732(audio), 'names858': series_names858(all_, audio), 'dirs1416': dirs1416(all_)}; eb_names858(all_)
    ctx['eb_counts'] = Counter({k: sum(c.values()) for k, c in _EB_NAMES741.items()})
    by_ = {**(ctx.get('by_title') or {})}
    for l_, it in audio:
        if f_ := folder_key739(it.get('path')): tw_[f_] = (l_, (it.get('media') or {}).get('metadata') or {}); by_[('__folder__', f_)] = (l_, it)
    ctx['by_title'] = by_
    ser_ = lambda l_, m: [(fold(ebook_series_name748(a)), num(q)) for a, q in A.split_series_name(m.get('seriesName'), lib_series_names732(l_))]
    for l_, it in all_:
        m = (it.get('media') or {}).get('metadata') or {}; own = dict(ser_(l_, m)); al, am = tw_.get(folder_key739(it.get('path'))) or (None, None)
        if own and not am and (out1105(it['id']) or not zero1414(it, m, [(a, num(q)) for a, q in A.split_series_name(m.get('seriesName'), lib_series_names732(l_))], f"{l_}_{it['id']}")): continue  # F1414: Hardcover's book is known only after a new book's series step
        if not own and not folder_number858(it): continue
        if own and am and not any(q and k in own and own[k] != q for k, q in ser_(al, am)): continue
        try: n += bool(series_step732(l_, it, ctx, dry, st))
        except Exception as e: logging.warning(f"   📕 '{m.get('title')}': series check failed ({type(e).__name__}: {e})")
    return n


def source_series859(text):
    """'Great Lives; The Romanovs #3' (the comparison of results.json) -> [(name, number)]. A comma belongs to the name ('Have Sword, Will Travel #2'); a
    range stays one ('#5-6'): it is no number of a volume, but it contradicts a '#5'."""
    return [(m.group(1), num(re.sub(r'\s*[-–]\s*', '-', m.group(2) or '').strip())) for x in str(text or '').split('; ') if (m := re.match(r'\s*(.*?)(?:\s+#(\d[\d.,\s–-]*))?\s*$', x)) and m.group(1)]


def same_series859(a, b):
    """The source's series a is the library's b - stricter than series_key732, whose generic words hide real differences: 'Riyria Universe' is not 'The
    Riyria Chronicles', 'Pern Novels' not '[publication order]', 'Discworld' not 'Discworld (Witches)'. A bare name matches ('Threshold' = 'Threshold Universe')."""
    a, b = (A.RE_LANG_TAG723.sub('', str(x or '')).strip() for x in (a, b))
    fr = __import__('abs_series').franchise_series692; fa, fb = fr(a), fr(b)
    if fa and fb and fa[0] == fb[0] == 'sub' and fa[2].lower() == fb[2].lower(): return not any(re.search(r'(?i)\bcanon\b', x) and re.search(r'(?i)\blegends\b', y) for x, y in ((a, b), (b, a)))  # F915: Hardcover's 'Star Wars: X-Wing' = the library's 'Star Wars Legends: X-Wing'
    if not series_key732(a) or series_key732(a) != series_key732(b): return False
    if fold(a) == fold(b): return True
    if any(RE_ORDER818.search(x) or re.search(r'[(\[]', x) for x in (a, b)): return False
    return any(not RE_SERIES_WORDS732.search(re.sub(r'\b(?:of|and)\b', ' ', fold(x))) for x in (a, b))


RE_VOL915 = re.compile(r'(?i)(?:\b(?:book|volume|vol|part|episode|band|buch|teil|folge)\b\.?\s*|#\s*)(\d{1,3}(?:\.\d+)?)(?![\d.,]*\d)|(?<=\s)(\d{1,3})\s*$')


def same_counting915(a, b):
    """same_series859 for a NUMBER of Hardcover: 'Universe' in only one of the names is another counting ('Jack Ryan' #20 is 'Jack Ryan Universe' #29)."""
    u_ = lambda x: bool(re.search(r'(?i)\buniverse\b', str(x)))
    return u_(a) == u_(b) and same_series859(a, b)


def left_alone915(key):
    """You decided this book's series last (web page, review list, by hand) and left it without a number."""
    return str((A.journal_last(key, 'series') or {}).get('source') or '').removeprefix('applied:').startswith(('manual', 'review', 'series_page', 'book_page'))


def twin_number1093(lib, path, title, authors, language, name, number):
    """F1093 ('Roots of Darkness', 2026-12-23: the audiobook's 'Ashen' stayed without a number, the e-book had #2.5): the other edition of this book - same folder, else the only one with
    this title and author, as in _same_twin - holds exactly this number in the same series. From the listings (kept answers); asked only for a number between two volumes."""
    if A.recorder.RECORD_DIR or A.recorder.REPLAY_DIR: return False  # recordings know nothing of these listings
    try:
        au = [{'name': x.get('name') if isinstance(x, dict) else x} for x in authors or []]; fk, who, hit, same = folder_key739(path), (core_title(title), surname((au or [{'name': ''}])[0]['name'])), None, []
        for l_ in A.EBOOK_LIBRARY_IDS if lib in A.LIBRARY_IDS else A.LIBRARY_IDS:
            for it in items(l_):
                m = (it.get('media') or {}).get('metadata') or {}
                if fk and folder_key739(it.get('path')) == fk: hit = (l_, it)
                elif who[0] and who[1] and (core_title(m.get('title')), surname((m.get('authorName') or '').split(',')[0])) == who: same.append((l_, it))
        tw = hit or (same[0] if len(same) == 1 else None)
        if not tw: return False
        own, m = {'title': title, 'authors': au, 'language': language}, twin_md886(tw)
        return (same_book(own, m)[0] or bool(hit) and folder_twin_ok739(own, m)[0]) and any(num(s['sequence']) == number and (series_key732(s['name']) == series_key732(name) or same_series859(s['name'], name)) for s in m['series'])
    except Exception as e: logging.info(f"   📚 '{title}': number of the other edition not looked up ({type(e).__name__}: {e})"); return False


def number_doubt915(name, number, title, subtitle, folder, hc_title, hc_series='', audible=(), seen=0, twin=None, authors=0):
    """F915, one judgement for the book step (hc_number915) and number_pass859 - the second set a run later what the first had refused: does something speak
    against Hardcover's number of this series? Another number in the title, the subtitle or the folder; one between two volumes the folder does not name; another number at
    Audible; a trilogy's volume 4. And while no other volume shows that Hardcover counts like the library (seen): a part of a split volume ('Die Furcht des
    Weisen 1'), another order ('Pern (Chronological Order)'), another title (a translation), a book named like its series ('Four Past Midnight' = #1-4).
    twin(): the other edition holds this number (F1093) - as good as the folder's word. F1389 ('Threshing Day' = The Empyrean #3.5): a number between two volumes also when three or more books here are counted like
    Hardcover, none otherwise (the callers' clash) and the folder is silent: 27 of 27 (all wrong ones had the folder's number); by one author (authors=1), an anthology ('Heroic Hearts') is no volume."""
    nums = lambda t: {num(a or b) for a, b in RE_VOL915.findall(str(t or ''))}; bare = lambda t: fold(re.sub(r'(?i)^the\s+', '', str(t or '')))
    if number == '0' and RE_SHORT1414.search(f'{title} {subtitle}'): return True  # F1414: Hardcover files unnumbered shorts at 0
    if (nums(title) | nums(subtitle)) - {number} or folder != number and (folder is not None or '.' in number and not (seen >= 3 and authors == 1) and not (twin and twin())): return True  # between two volumes every source counts its own way (55 of 63 right)
    if any(str(q or '').strip() and num(q) != number and (series_key732(a) == series_key732(name) or same_series859(a, name)) for a, q in audible): return True
    if (z := next((v for w, v in SIZE905.items() if re.search(rf'(?i)\b{w}$', name)), 0)) and float(number) > z: return True
    split = nums(title) - {num(x) for x in re.findall(r'\d+(?:\.\d+)?', str(hc_title or ''))}
    return not seen and bool(split or RE_ORDER818.search(str(hc_series or '')) or A.title_similarity(title, str(hc_title or '')) < 0.6 or bare(title) == bare(name))


def number_plan859(rows, doubt=None):
    """F859 (user 2026-12-22 'series are very important to me', audiobooks too): a book stands in its series without a number and a source knows it ('The
    Goblin Emperor' = The Chronicles of Osreth #1). rows [(id, [(series, number)], Audible's series, Hardcover's series, (folder number, folder series) or None)] of one library
    -> {id: new series list}. The source must name the SAME series (same_series859; or the series AND number of the chain's folder: 'The Midnight World/02 - ...'),
    Audible and Hardcover must not contradict each other, no other book may hold the number, and where the series' other books are numbered in both places
    the source must count like the library does. Umbrella series and collections most of whose books have no number stay unnumbered; 0 and ranges are no proof.
    doubt(id, series, number, folder's number, seen) (F915): asked for a number that only Hardcover names."""
    Q = __import__('abs_series'); used, clash, out, seen = {}, set(), {}, {}
    for i_, ser, au, hc, fo in rows:
        for n, q in ser:
            k_ = series_key732(n)
            if num(q): used.setdefault(k_, {}).setdefault(num(q), set()).add(i_)
            for src in (au, hc):
                if not num(q) or not any(b for _, b in src): continue
                c_ = {b for a, b in src if b and (series_key732(a) == k_ or same_series859(a, n))}  # F915 review: 'Star Wars: X-Wing' counts for 'Star Wars Legends: X-Wing' here too
                if c_ and num(q) not in c_: clash.add(k_)
                if c_ and src is hc: seen.setdefault(k_, set()).add(i_)
    idx_ = {}  # F950: {series key: [(book, has a number)]} - every open book went through all rows
    for j_, s2_, *_ in rows:
        for a, b in s2_: idx_.setdefault(series_key732(a), []).append((j_, bool(num(b))))
    for i_, ser, au, hc, fo in rows:
        new = list(ser)
        for x, (n, q) in enumerate(ser):
            k_ = series_key732(n)
            if num(q) or not k_ or k_ in clash or Q.umbrella_series692(n): continue
            oth_ = [h_ for j_, h_ in idx_.get(k_, ()) if j_ != i_]
            if len(oth_) >= 2 and 2 * sum(oth_) < len(oth_): continue  # a collection without an order ('The Cosmere'): its few numbers mean nothing
            c_ = {b for a, b in [*au, *hc] if b and same_series859(a, n)}; by_folder = not c_
            if not c_ and fo and fo[0] and len(ser) == 1 and any(b == fo[0] and same_series859(a, fo[1]) for a, b in [*au, *hc]) and not used.get(series_key732(fo[1]), {}).get(fo[0]): c_ = {fo[0]}
            if len(c_) != 1: continue
            b = c_.pop()
            if doubt and not any(a_ == b and same_series859(n_, n) for n_, a_ in au) and not by_folder:  # F915: Hardcover alone
                if not any(b_ == b and same_counting915(a_, n) for a_, b_ in hc) or doubt(i_, n, b, fo[0] if fo and not any(num(q_) == fo[0] for _, q_ in ser) else None, len(seen.get(k_, set()) - {i_})): continue
            if fo and fo[0] and fo[0] != b and fold(fo[1]) == fold(n): continue  # the folder of this series says another number: polish736 / fill_folder_numbers would write that one back
            if re.fullmatch(r'\d+(?:\.\d+)?', b) and float(b) > 0 and not used.get(k_, {}).get(b): new[x] = (n, b); used.setdefault(k_, {}).setdefault(b, set()).add(i_)
        if new != list(ser): out[i_] = new
    return out


HC_SERIES863 = "query($i:[Int!]){ books(where:{id:{_in:$i}}, limit:100){ id title cached_featured_series } }"


def featured863(b):
    """cached_featured_series of a Hardcover book -> 'Name #number' / 'Name' / ''. An omnibus keeps its range ('#1-3', details): no number of a volume. The
    name stays whole: 'Pern (Publication Order)' is another order. Position 0 of a series that is not featured is Hardcover's 'no number'."""
    fs = (b or {}).get('cached_featured_series')
    if isinstance(fs, str):
        try: fs = json.loads(fs)
        except ValueError: fs = None
    s_ = fs.get('series') if isinstance(fs, dict) else None; name = str(s_.get('name') or '').strip() if isinstance(s_, dict) else ''
    if not name: return ''
    rng = re.fullmatch(r'\s*#?(\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?)\s*', str(fs.get('details') or '')); q = rng[1] if rng else num(A.hc_position1414(fs))  # F1414: 0 without a '0' of the librarian is no number
    if q == '0' and not fs.get('featured') or not re.match(r'\d', q): q = ''
    return f'{name} #{q}' if q else name


def key863(i): return 'ser863:' + hashlib.sha1(HC_SERIES863.encode()).hexdigest()[:8] + f':{i}'


def hc_series863(ids):
    """F863: Hardcover's title and series of many books -> ({id: (title, 'Name #number')}, all answered?). Kept per BOOK (20-34 days, a book Hardcover does
    not return 2 days) and only the missing ones are asked, 100 per request: a new e-book costs one small request and not its whole group again; 12 groups
    by id expire together."""
    out, ask, all_ = {}, [], True; key_ = key863
    for i in sorted({int(x) for x in ids if x}):
        d_ = answer_get855(key_(i))
        # F1651 ('Regia Occulta' = Eisenhorn #0): a position 0 kept before F1414 asked for the librarian's own '0' is asked once more ('z' = read since); until Hardcover answers the old one counts
        if d_ is None or d_.get('b') and not d_.get('z') and re.search(r'#0(?:\.0+)?$', str(d_['b'][-1])): ask.append(i)
        if d_ and d_.get('b'): out[i] = tuple(d_['b'])
    for n in range(0, len(ask), 100):
        part = ask[n:n + 100]; d_ = _hc_live855(HC_SERIES863, {'i': part})
        if not isinstance(d_, dict) or not isinstance(d_.get('books'), list): all_ = all_ and all(i in out for i in part); continue  # no answer: nothing kept, asked again next run
        got = {b['id']: [str(b.get('title') or ''), featured863(b)] for b in d_['books'] if isinstance(b, dict) and b.get('id')}
        for i in part:
            answer_put855(key_(i), {'b': got[i], 'z': 1} if i in got else {'b': []}, spread=f'ser863:{i % 12}'); out.pop(i, None)
            if i in got: out[i] = tuple(got[i])
    return out, all_


def ebook_numbers863(ebooks, audio, dry, st):
    """F863 (user 2026-12-22 'series are very important to me'): the e-books WITHOUT an audiobook have no stored comparison - their missing numbers from
    Hardcover by the same rule, and the books whose series differs from Hardcover's as a list for reading (ebook_series_check863.json)."""
    have, by_t, alone = {folder_key739(it.get('path')) for _, it in audio} - {None, ''}, {}, {}
    for l_, it in audio:
        m = (it.get('media') or {}).get('metadata') or {}
        for a in author_list732(m.get('authorName')): by_t.setdefault((core_title(m.get('title')), surname(a)), []).append(_md863(m, l_))
    for l_, it in ebooks:
        if folder_key739(it.get('path')) in have or not (h_ := (A.HC_CACHE.get(f"{l_}_{it['id']}") or {}).get('id')) or not str(h_).isdigit(): continue
        m = (it.get('media') or {}).get('metadata') or {}; em = _md863(m, l_)
        # review: its audiobook may lie in another folder ('Alcatraz Versus the Shattered Lens') - that one decides the series, not Hardcover
        if any(same_book(em, am)[0] for a in author_list732(m.get('authorName')) for am in by_t.get((core_title(m.get('title')), surname(a))) or ()): continue
        alone[f"{l_}_{it['id']}"] = int(h_)
    if not alone: return
    hc_, all_ = hc_series863(alone.values()); hc = {k: hc_[h] for k, h in alone.items() if h in hc_}; todo, done = [], twin_series887(ebooks, audio, dry, st) | umbrella_pass884(ebooks, audio, dry, st) | missing_series865({**audio_series883(audio), **hc}, ebooks, audio, dry, st)
    for l_ in dict.fromkeys(l for l, _ in ebooks): done |= {f'{l_}_{i_}' for i_ in number_pass859(l_, [it for l, it in ebooks if l == l_], dry, st, hc, audio) or ()}
    for l_, it in ebooks:
        key = f"{l_}_{it['id']}"; t_, src = hc.get(key) or ('', ''); m = (it.get('media') or {}).get('metadata') or {}; ours = A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_))
        if key in done: continue
        for n, q in source_series859(src):
            same_ = [num(b) for a, b in ours if series_key732(RE_WEB861.sub('', a)) == series_key732(RE_WEB861.sub('', n))]  # Hardcover has no series of its own for a web version
            if (q and not ours) or (same_ and q and q not in same_) or (ours and not same_): todo.append({'library': l_, 'item': it['id'], 'title': m.get('title'), 'ours': m.get('seriesName') or '', 'hardcover': src, 'hardcover_title': t_, 'path': it.get('relPath')})
    if not dry and all_: A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_series_check863.json'), todo)  # a half answered run keeps the last full list
    logging.info(f"   📕 Series against Hardcover: {len(hc)} of {len(alone)} e-books without an audiobook, {len(todo)} differ (ebook_series_check863.json{'' if all_ else ' kept: Hardcover did not answer everything'})")


def alias1386(books, sp):
    """F1386 ('Homo Deus' stood without a series: Hardcover calls it 'Homo' #2, the library has 'Sapiens' #1, Hardcover's 'Homo' #1): what the library calls a series of Hardcover's. books as in missing_plan865 with
    the language behind, sp {key: Hardcover's [name, number]}. Proof: the author's other books that stand in it have in our series exactly Hardcover's number, none another one, and only one of our series fits. A
    translation has its own name ('Das Geheimnis der Grossen Schwerter'), so the language counts. Measured by taking the series off every book of the stock: 219 of 219 right. -> {(Hardcover's name, surname, language): our name}"""
    num_, bad, Q = {}, set(), __import__('abs_series')
    for k, t, au, ser, la in books:
        s = sp.get(k)
        if not isinstance(s, (list, tuple)) or len(s) < 2 or s[1] is None or not s[0] or not au: continue
        i = (fold(s[0]), surname(au[0]), la)
        for n, q in ser:
            if Q.umbrella_series692(n) or not num(q): continue
            if num(q) == num(s[1]): num_.setdefault(i, {}).setdefault(n, set()).add(core_title(t))
            else: bad.add((i, n))
    return {i: next(iter(c)) for i, v in num_.items() if len(c := [n for n in v if (i, n) not in bad]) == 1}


def missing_plan865(hc, books, alias=None, langs=None, edition=lambda k: False):
    """F865: {key: (series, number or None)} - an e-book without any series gets the one Hardcover names when this library already holds it with another book
    of the same author ('The Treason of Isengard' -> The History of Middle-Earth #7). A single novel stays without (user 2026-12-21). books [(key, title,
    authors, [(series, number)])] of all books; hc {key: (Hardcover's title, 'Name #number')}. The name must be the same (same_series859: 'Riyria Universe' is not
    'The Riyria Chronicles'), a recording label of an audiobook series goes; a number another BOOK holds is not given.
    F1484 ('Tintenblut' = Hardcover's 'Inkspell', 'Tintenwelt' #2, beside 'Tintenherz' here): Hardcover's title is the original's. edition(key): the matched book has an edition called like ours in our language. Such a book gets a
    series only from this library's books in ITS language (by name, or by alias1386 where Hardcover says 'Inkheart'), never the original's. 'split' from edition(key): the translation cut the book in two
    ('Die Nornenkönigin' #3 and 'Der Engelsturm' #4 are Hardcover's 'To Green Angel Tower' #3): the numbers differ, the series comes without one.
    The language counts for a title that is the same, too (taking the series off each volume of the stock: 'Der Engelsturm' got 'Memory, Sorrow & Thorn', 'Düsterer Ruhm' the 'Lightbringer Saga' of the English books, and since the
    German 'Tintenherz' stands here the English 'Inkspell' got 'Tintenwelt'): a name only books in another language carry is none for this one."""
    held, out, world = {}, {}, {}
    for k, t, au, ser in books:
        for n, q in ser:
            for a in au: held.setdefault((series_key732(n), surname(a)), []).append((ebook_series_name748(n), num(q), core_title(t), (langs or {}).get(k, '')))
            if au: world.setdefault(fold(n), {}).setdefault(surname(au[0]), []).append((ebook_series_name748(n), num(q), core_title(t), (langs or {}).get(k, '')))
    for k, t, au, ser in books:
        t_, src = hc.get(k) or ('', '')
        if ser or not src or not au: continue
        if (SP.STATE.get(k) or {}).get('was'): continue  # F1610: taken off with a proof, it would be tried again in every run
        abroad = core_title(t_) != core_title(t) and A.title_similarity(t, t_) < 0.8; la = (langs or {}).get(k, ''); ed_ = la and edition(k) if abroad else True; ours_ = lambda v: [x for x in v if not la or x[3] in (la, '')]
        if not ed_ or A.is_boxset_title(t) or RE_OMNI759.search(t): continue
        if '#' not in src or re.search(r'#\d+(?:\.\d+)?\s*[-–]', src): continue  # no volume of it / an omnibus
        for n, q in source_series859(src)[:1]:
            rows = [x for x in held.get((series_key732(n), surname(au[0]))) or [] if same_series859(n, x[0])]
            rows = ours_(rows) if not abroad or any(x[3] == la for x in rows) else []
            # F883 ('From a Certain Point of View: The Empire Strikes Back'): a shared series - the same full name of four words and more, held with two other authors
            if not rows and not abroad and len(fold(n).split()) >= 4 and len(world.get(fold(n)) or {}) >= 2: rows = ours_(x for v in world[fold(n)].values() for x in v)
            # F1387 ('Biodiversity Conservation' without 'Very Short Introductions' #738): a publisher's series, held under the same full name of three words with books of four or more authors, all numbered
            if not rows and not abroad and len(fold(n).split()) >= 3 and sum(any(x[1] for x in v) for v in (world.get(fold(n)) or {}).values()) >= 4: rows = ours_(x for v in world[fold(n)].values() for x in v)
            if not rows and re.fullmatch(r'\d+', num(q) or '') and (y := (alias or {}).get((fold(n), surname(au[0]), (langs or {}).get(k, '')))):  # F1386
                rows = [x for x in held.get((series_key732(y), surname(au[0]))) or [] if x[0] == ebook_series_name748(y)]
                if ed_ != 'split' and any(x[1] == num(q) and x[2] != core_title(t) for x in rows): continue
                n = y
            names = [x[0] for x in rows]
            if not rows or len(series_key732(n)) < 4: continue
            q = num(q); out[k] = (max(set(names), key=lambda x: (names.count(x), x)), None if q in ('', '0') or ed_ == 'split' or any(x[1] == q and x[2] != core_title(t) for x in rows) else q)
            held.setdefault((series_key732(n), surname(au[0])), []).append((out[k][0], out[k][1] or '', core_title(t), la))  # the next book of this run does not get the same number
    return out


def label_no1524(text, name):
    """The volume a label of the book names: 'What If? Book 1', 'A Memoir (What If?, #1)', 'Book One' -> {'1'}; 'Books 1-3' -> {'1-3'}. Only a piece that is label, series and number and nothing else."""
    t = str(text or ''); out = set()
    for p in dict.fromkeys([t, *re.findall(r'[(\[]([^()\[\]]+)[)\]]', t), *re.split(r'\s*[:()\[\]]\s*|\s[-–—]\s', t)]):
        r = FR._left(p, [(name, '1')]) if p.strip() else None
        if r and not r[0] and r[2] and (r[1] or r[3]): out.add('1')
        out |= {num(a or b) for a, b in RE_VOL915.findall(p)} | {re.sub(r'\s*[-–&]\s*', '-', x) for x in re.findall(r'(?i)\b(?:books?|vol(?:ume|s|\.)*|parts?|bände?)\s*(\d+\s*[-–&]\s*\d+)', p)}
    return out


def first_number1524(k, it, name, rows, sub='', facts=lambda k: {}, hc=()):
    """F1524: who says that the book is number 1 of name -> the sources, or '' (nothing is guessed). Audible (stored comparison), Hardcover (kept facts) unless it counts a volume of ours otherwise ('Foundation' #1 there, #3 here), the folder, the
    subtitle, the title in the file's record, a kept list of the series' volumes that has one of ours under its number (that is where the gap 'volume 1' comes from). Two numbers: none.
    rows: own_first1524's (series, number, core title, language, year, key). hc: (Hardcover's title, 'name #number') of this run."""
    m = (it.get('media') or {}).get('metadata') or {}; title = str(m.get('title') or ''); t = core_title(title); says = {}
    same = lambda a: series_key732(a) == series_key732(name) or same_series859(a, name)
    def add(who, qs):
        for q in qs:
            if q not in ('', '0', None): says.setdefault(q, set()).add(who)
    cmp_ = (A.RESULTS.get(k) or {}).get('compare') or {}; v, tt = ([*(cmp_.get(x) or ()), '', '', ''][:3] for x in ('Reihe', 'Titel'))
    if not tt[1] or core_title(tt[1]) == t: add('Audible', (q for n, q in source_series859(v[1]) if same(n)))
    sp = lambda k_: (lambda x: num(x[1]) if isinstance(x, (list, tuple)) and len(x) > 1 and x[0] and x[1] is not None and same(str(x[0])) else '')((facts(k_) or {}).get('sp'))
    h = (facts(k) or {}).get('id'); b = (answer_get855(key863(h)) or {}).get('b') if str(h or '').isdigit() else None  # what the series pass has kept: 'Four Past Midnight #1-4' has no 'sp'
    hq = {sp(k), *(q for x in (hc[1] if hc else '', b[-1] if b else '') for n, q in source_series859(x) if same(n))}
    add('Hardcover', hq if not any(sp(x[5]) not in ('', x[1]) for x in rows) else hq - {'1'})
    add('folder', [folder_number858(it)]); add('subtitle', label_no1524(sub, name))
    for e in A._members_file_cache().values():
        ms = [(num(x.get('num')), core_title(x['title'])) for x in e.get('members') or [] if isinstance(x, dict) and x.get('title')] if isinstance(e, dict) else []
        if any(x[1] == t for x in ms) and any((x[1], x[2]) in ms for x in rows): add('list of the volumes', (q for q, y in ms if y == t))
    if not says and k.split('_')[0] not in A.LIBRARY_IDS: add('file', label_no1524((file_opf871(it) or {}).get('t'), name))  # opened only when all others are silent, kept afterwards
    # the folder alone, and the book's own text names one of the later volumes: 'Four Past Midnight' in '01 - Four Past Midnight' holds 'The Library Policeman' (#3), it is #1-4
    d = f" {' '.join(FR._k(re.sub(r'<[^>]+>', ' ', str(m.get('description') or ''))))} "
    if set(says) == {'1'} and says['1'] == {'folder'} and any(len(x[2].split()) > 1 and f" {' '.join(FR._k(x[2]))} " in d for x in rows): return ''
    return ', '.join(sorted(says['1'])) if set(says) == {'1'} else ''


def own_first1524(books, facts=lambda k: {}, langs=None, subs=None, years=None, says=lambda k, name, rows: '', ours=()):
    """F1524 ('What If? 10th Anniversary Edition' = 'What If?' without a series beside 'What If? 2' = 'What If?' #2; Hardcover refused the match): a book called exactly like a series of its author whose volumes 2, 3 ... stand in the
    same library without a gap, and only the first is missing, belongs to that series -> {key: (series, '1' or None)}. The number only when a source names it (says: first_number1524), else the series stands without one: with volume 1
    not here yet a later volume of the series' name looks the same ('MaddAddam' #3, 'The Dark Tower' #7, 'Foundation' #3 came out as #1). ours: the books that got their series here without a number - {.., (series, '1')} as soon as a source comes.
    Not with number 1 taken, a gap, another language, a collection (title or subtitle), younger than another volume (years; a first volume is not: all 414 of the stock), or when Hardcover names another series or another number.
    F1525 ('Entropy: A Very Short Introduction', 'Physics'; F659 has it for audiobooks): the subtitle names the collection -> 'Very Short Introductions' without a number (subs: {key: subtitle}; Hardcover's number comes with
    missing_plan865 before this or number_pass859 after it). Only when the library holds the collection."""
    ser_, out, coll = {}, {}, set(); yr_ = lambda k: int(y) if re.fullmatch(r'\d{4}', y := str((years or {}).get(k) or '')) else 0
    for k, t, au, ser in books:
        for n, q in ser:
            if n == 'Very Short Introductions': coll.add(k.split('_')[0])
            for a in {surname(a) for a in au}: ser_.setdefault((k.split('_')[0], series_key732(n), a), []).append((n, num(q) or '', core_title(t), (langs or {}).get(k, ''), yr_(k), k))
    for k, t, au, ser in books:
        wait_ = k in ours and len(ser) == 1 and not num(ser[0][1]) and series_key732(ser[0][0]) == series_key732(t); sub = str((subs or {}).get(k) or '')
        if ser and not wait_ or not au: continue
        if not ser and (A.RE_VSI_SUB659.fullmatch(sub) or re.search(r'(?i):\s*a very short introduction$', t)):
            if k.split('_')[0] in coll: out[k] = ('Very Short Introductions', None)
            continue
        rows = {x for a in au for x in ser_.get((k.split('_')[0], series_key732(t), surname(a))) or () if x[5] != k} if series_key732(t) else set(); no = {x[1] for x in rows}; sp = (facts(k) or {}).get('sp')
        if not rows or A.is_boxset_title(t) or RE_OMNI759.search(t) or A.is_boxset_subtitle(sub) or RE_OMNI759.search(sub) and not re.search(r'(?i)(?:\b(?:book|volume|vol\.?|part|band|teil)\s*|#)(?:1|one|eins)\b', sub) or any(x[2] == core_title(t) or x[3] and x[3] != (langs or {}).get(k, x[3]) for x in rows) or not all(q.isdigit() for q in no) or {int(q) for q in no} != set(range(2, len(no) + 2)): continue
        if isinstance(sp, (list, tuple)) and sp and sp[0] and (not same_series859(sp[0], next(iter(rows))[0]) or len(sp) > 1 and num(sp[1]) not in ('', '1')): continue  # review: or another number in it (a prequel #0.5, 'Conqueror' #5 called like the series)
        if yr_(k) and any(x[4] and x[4] < yr_(k) for x in rows): continue
        names = [x[0] for x in rows]; n = ser[0][0] if wait_ else max(sorted(set(names)), key=names.count); no_ = '1' if says(k, n, rows) else None
        if no_ or not wait_: out[k] = (n, no_)
    one = {k: v for k, v in out.items() if not v[1] or len({core_title(b[1]) for b in books if out.get(b[0]) == v}) == 1}
    return {k: v for k, v in out.items() if k in one} | {k: (v[0], None) for k, v in out.items() if k not in one and k not in ours}


def audio_series883(audio):
    """F883 ('Rubicon', audiobook and e-book: Hardcover's 'History of Rome' #1, #2 and #3 stand in the library): the audiobooks without any series with the one
    their stored Hardcover match names -> {key: (Hardcover's title, 'name #number')} for missing_plan865. No request."""
    out = {}
    for l_, it in audio:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; h = A.HC_CACHE.get(k) or {}; sp = h.get('sp')
        if m.get('seriesName') or it.get('isMissing') or not isinstance(sp, (list, tuple)) or len(sp) < 2 or not sp[0] or sp[1] is None: continue
        out[k] = (str(h.get('t') or m.get('title') or ''), f'{sp[0]} #{num(sp[1])}')
    return out


def umbrella_plan884(books):
    """F884 ('The Last Jedi: Expanded Edition', 'Battlefront: Twilight Company' stood without any series): a Star Wars novel without a series gets the unnumbered
    umbrella (user decision 2026-12-14). books [(key, title, series text, year, description)]. Proof is the franchise's name in the title ('Star Wars: X',
    'X (Star Wars)') or directly before this book's title in its description; 'Star Wars Legends' when that is written there, 'Star Wars' only for a book
    first published 2015 or later (the new canon) - an older one without the word stays without. The name follows FRANCHISE_UMBRELLA_MODE like the
    audiobook run's (franchise_umbrella692) - another one would be taken back there. -> {key: name}"""
    out, Q = {}, __import__('abs_series')
    for k, t, ser, y, desc in books:
        if ser or not t: continue
        text = Q._f692_clean(re.sub(r'<[^>]+>', ' ', __import__('html').unescape(str(desc or '')))); t = Q._f692_clean(t); c = re.sub(r'(?i)[:(,]?\s*(?:the )?(?:expanded|special|illustrated) edition\)?$', '', t).strip()
        own = re.search(r'(?i)^star wars\b\s*(?:legends)?\s*[:\-–—]|\(star wars(?: legends)?\)|:\s*star wars legends$', t)
        said = len(fold(c).split()) >= 2 and re.search(r'(?i)\bstar wars(?: legends)?\s*[:\-–—]*\s*' + re.escape(c) + r'(?!\w)', text)
        if not own and not said: continue
        kind = 'legends' if re.search(r'(?i)star wars[:\s]*legends', f"{t} {said.group(0) if said else ''}") else 'canon' if str(y or '').isdigit() and int(y) >= 2015 else None
        if kind and (n := Q.franchise_umbrella692('Star Wars', kind)): out[k] = n
    return out


def twins883(ebooks, audio):
    """{e-book key: audiobook key} of the e-books without a series - the audiobook twin_step finds. A series for only one of the two does not last: twin_step
    takes it off an e-book whose audiobook has none, and an e-book that is not due would not get its audiobook's for months."""
    out = {}
    for l_, it in ebooks:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"
        if m.get('seriesName') or it.get('isMissing'): continue
        if tw := _same_twin(m, _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, it.get('path'))[0] or hc_twin834(k, m):
            a, b = lang_of(m.get('language')), lang_of(((tw[1].get('media') or {}).get('metadata') or {}).get('language'))
            if not a or not b or a == b: out[k] = f"{tw[0]}_{tw[1].get('id')}"
    return out


def give_series883(k, it, ser, source, dry, st, why, glued=''):
    """Writes ser [(name, number or None)] to a book WITHOUT any series; not over a lock, a value you set, a series you removed or an ignored book. -> True when written."""
    Q = __import__('abs_series'); m = it['media']['metadata']
    locked_ = lambda tags: {'lock_all', 'lock_series', 'lock_metadata'} & Q.expand_locks({x.strip() for x in tags or [] if isinstance(x, str)})
    new = [{'name': n, 'sequence': q or None} for n, q in ser]
    if 'series' in (A.MANUAL_FIELDS.get(k) or {}) or (A.OVERRIDES.get(k) or {}).get('ignore') or A.without_user_dropped_series(k, new, []) != new or locked_(it['media'].get('tags')): return False
    f_ = full(it['id']); em = f_['media']['metadata']
    if locked_(f_['media'].get('tags')) or em.get('series') and not (glued and any(str(s.get('name')).lower() == glued for s in em['series'])): return False
    if not (dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), {'series': new}, em, source)): return False
    m['seriesName'] = ', '.join(f'{n} #{q}' if q else n for n, q in ser)  # number_pass859 right after this sees the number as taken
    st['series'] = st.get('series', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series {m['seriesName']} ({why})")
    return True


def twin_series887(ebooks, audio, dry, st):
    """F887: the e-book takes its audiobook's series when it has none ('The Time Traveler's Guide to Elizabethan England': the audiobook got its series after the
    e-book's last turn) or when two unnumbered series stand glued in one name ('Sanderson Curiosities, The Cosmere' beside the audiobook's 'Sanderson
    Curiosities' and 'The Cosmere'). Under twin_step's conditions and names ('Harry Potter (Narrated by Stephen Fry)' -> 'Harry Potter'). -> keys written; no
    request to a provider."""
    done, by, eb = set(), {f"{l_}_{it['id']}": it for l_, it in audio}, {f"{l_}_{it['id']}": it for l_, it in ebooks}
    twin_ = lambda it: _same_twin(it['media']['metadata'], _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, it.get('path'))
    for e, a in twins883(ebooks, audio).items(): done.add((e, a, ''))
    names = {l_: lib_series_names732(l_) or () for l_ in dict.fromkeys(l for l, _ in [*ebooks, *audio])}
    known = {n for l_ in dict.fromkeys(l for l, _ in audio) for n in names[l_]}
    glued = sorted((n for n in {n for l_ in dict.fromkeys(l for l, _ in ebooks) for n in names[l_]} if n not in known and ', ' in n and any(n[:i] in known and n[i + 2:] in known for i in range(len(n)) if n.startswith(', ', i))), key=lambda n: (-len(n), n))
    for l_, it in ebooks if glued else ():
        m = (it.get('media') or {}).get('metadata') or {}; g = next((n for n in glued if n in str(m.get('seriesName') or '').lower()), '')
        if g and not it.get('isMissing') and (tw := twin_(it)[0]): done.add((f"{l_}_{it['id']}", f"{tw[0]}_{tw[1].get('id')}", g))
    out = set()
    for e, a, g in sorted(done):
        try:
            if a not in by or by[a].get('isMissing') or not (by[a]['media']['metadata']).get('seriesName') or not may_series887(e, eb[e], by[a]['media']['metadata']['seriesName']): continue
            tw, how = twin_(eb[e]); how = how if tw and f"{tw[0]}_{tw[1].get('id')}" == a else 'hardcover'
            am = full(a.split('_', 1)[1])['media']['metadata']; raw = [(s['name'], str(s.get('sequence') or '')) for s in am.get('series') or [] if s.get('name')]
            if not raw: continue
            em = full(eb[e]['id'])['media']['metadata']; own = [s for s in em.get('series') or [] if s.get('name')]
            if g and (not any(s['name'].lower() == g for s in own) or not {x.lower() for x in g.split(', ')} <= {n.lower() for n, _ in raw}): continue
            if bool(RE_OMNI759.search(str(em.get('title') or ''))) != bool(RE_OMNI759.search(str(am.get('title') or ''))): continue  # a collection beside a single volume
            if not twin_fits886({**em, 'series': []} if g else em, am, how, a, (folder_ref733(eb[e]) or ('',))[0]) and not (how == 'hardcover' and (A.RESULTS.get(a) or {}).get('status') in ('ok', 'other_edition')): continue
            l_ = e.split('_', 1)[0]; ser = own_names869(l_, [(ebook_series_name748(n), q) for n, q in raw])
            if give_series883(e, eb[e], ser, 'twin_series887', dry, st, "its audiobook's", glued=g):
                out.add(e)
                if g: A.LIB_SERIES_NAMES.pop(l_, None)  # the glued name may be gone from the library
        except Exception as x: logging.warning(f"   📚 '{eb[e]['media']['metadata'].get('title')}': the audiobook's series failed ({type(x).__name__}: {x})")
    return out


def may_series887(k, it, theirs):
    """False for a book whose series is locked, set by you or (one of theirs, the audiobook's) removed by you - known from the listing, no request for it in every run."""
    tags = __import__('abs_series').expand_locks({x.strip() for x in it['media'].get('tags') or [] if isinstance(x, str)})
    return not ({'lock_all', 'lock_series', 'lock_metadata'} & tags or 'series' in (A.MANUAL_FIELDS.get(k) or {}) or (A.OVERRIDES.get(k) or {}).get('ignore') or any(n in str(theirs).lower() for n in A.user_dropped(k, 'series')))


def umbrella_pass884(ebooks, audio, dry, st):
    """-> keys written (umbrella_plan884); no request. Fiction only: 'Star Wars: The Essential Guide' is no novel (franchise_book692)."""
    Q, by, books, done = __import__('abs_series'), {}, [], set()
    for l_, it in [*audio, *ebooks]:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it; g_ = [Q.genre_key(g) for g in m.get('genres') or [] if isinstance(g, str)]
        # F1705 ('Dark Disciple'): the only word for it is the series Hardcover has for this very book, a label of the whole world ('Star Wars Disney Canon Novel', 'Star Wars Legends') and no series of its own ('Star Wars: Kanan')
        h_ = A.hc_facts(k).get('id'); w_ = fold(re.sub(r'\s*#[\d.\s–-]+$', '', str(((answer_get855(key863(h_)) or {}).get('b') or ['', ''])[-1]))) if str(h_ or '').isdigit() else ''
        m_ = re.fullmatch(r'star wars (?:disney )?(canon|legends)(?: (?:novels?|universe))?', w_)
        if it.get('isMissing') or m.get('seriesName') or '/non_fiction' in str(it.get('path')) or g_ and not Q._FICTION692 & set(g_) or not m_ and not re.search('(?i)star wars', f"{m.get('title')} {m.get('description')} {(hc_ := str(A.hc_facts(k).get('t') or ''))}"): continue
        # F1380 took the banner off the file's title ('Star Wars: Shadow of the Sith'): Hardcover's title of the book still has it
        if m_: books.append((k, f"Star Wars{' Legends' if m_[1] == 'legends' else ''}: {m.get('title')}", '', m.get('publishedYear'), m.get('description'))); continue
        books.append((k, hc_ if re.match('(?i)star wars: ', hc_) and fold(hc_.partition(': ')[2]) == fold(m.get('title')) else m.get('title'), m.get('seriesName'), m.get('publishedYear'), m.get('description')))
    plan = umbrella_plan884(books); pairs = twins883(ebooks, audio) if plan else {}; has_ = lambda k: (by[k]['media']['metadata']).get('seriesName')
    for e, a in pairs.items():  # what proves one edition proves the other; an audiobook with a series of its own decides (twin_step)
        if a not in by or by[a].get('isMissing') or not (n := plan.get(a) or plan.get(e)): continue
        if has_(a): plan.pop(e, None)
        else: plan[a] = plan[e] = n
    for k in sorted(plan, key=lambda k: k in pairs):  # the audiobooks first
        try:
            if k in pairs and pairs[k] in by and not has_(pairs[k]): continue  # its audiobook did not take it
            if give_series883(k, by[k], [(plan[k], None)], 'umbrella884', dry, st, 'the book names it'): done.add(k)
        except Exception as e: logging.warning(f"   📚 '{by[k]['media']['metadata'].get('title')}': umbrella series failed ({type(e).__name__}: {e})")
    return done


HC_SERIES1161 = "query($i:[Int!]){ books(where:{id:{_in:$i}}, limit:100){ id title book_series{ position series{ name } } } }"


def key1161(i): return 'ser1161:' + hashlib.sha1(HC_SERIES1161.encode()).hexdigest()[:8] + f':{i}'


def hc_lists1161(ids):
    """Every series Hardcover has for these books -> {id: (title, [(name, number)])}. Kept per BOOK (as hc_series863): a new book asks for itself, never for the whole list again."""
    out, ask = {}, []
    for i in sorted(set(ids)):
        d_ = answer_get855(key1161(i))
        if d_ is None: ask.append(i)
        elif d_.get('b'): out[i] = (d_['b'][0], [tuple(x) for x in d_['b'][1]])
    for x in range(0, len(ask), 100):
        d_ = _hc_live855(HC_SERIES1161, {'i': ask[x:x + 100]})
        if not isinstance(d_, dict) or not isinstance(d_.get('books'), list): continue  # no answer: nothing kept, asked again next run
        got = {b['id']: [str(b.get('title') or ''), [[str((s_.get('series') or {}).get('name') or ''), num(s_.get('position'))] for s_ in b.get('book_series') or [] if isinstance(s_, dict)]] for b in d_['books'] if isinstance(b, dict) and b.get('id')}
        for i in ask[x:x + 100]:
            answer_put855(key1161(i), {'b': got.get(i) or []}, spread=f'ser1161:{i % 4}')
            if i in got: out[i] = (got[i][0], [tuple(y) for y in got[i][1]])
    return out


# F1742 ('The White Wolf's Son' = 'The Dreamquest Trilogy' #3, its volumes 1 and 2 stand here with the main series only): a name that says how many volumes there are has the lower numbers, too, when ONE volume is here
CLOSED1742 = {'duology': 2, 'dilogy': 2, 'trilogy': 3, 'trilogie': 3, 'quartet': 4, 'tetralogy': 4, 'tetralogie': 4, 'quintet': 5, 'pentalogy': 5}


def closed1742(names, have):
    """-> how many volumes the name says, 0 = it does not say or a volume here has a higher number"""
    n = {CLOSED1742.get((fold(x).split() or [''])[-1], 0) for x in names}
    return max(n) if len(n) == 1 and 0 < max(have, default=0) <= max(n) else 0


def gaps1161(books, behind=False):
    """F1161: the whole numbers missing in a series here (from 1 to its last volume), both editions together. books [(key, title, authors, [(series, number)], language)]
    -> {(series key, surname): ({missing numbers}, {the names it has here}, {the languages of its books})}. A number somebody holds, also as part of a range or by another author of the same series ('X-Wing', 'Jack
    Ryan'), is no gap. Never a web version (Hardcover has no series of its own for it) or a franchise (fixed lists, F692 / F693)."""
    held, all_, out, fr, star = {}, {}, {}, __import__('abs_series').franchise_series692, set()  # star: a franchise book's series ('The Dark Lord Trilogy' beside 'Star Wars Legends': F692 names those). behind (F1390): the number right behind the last volume, too
    for _, t, au, ser, la in books:
        for n, q in ser:
            if not au or not q or RE_WEB861.search(n) or fr(n): continue
            r = re.fullmatch(r'(\d+)(?:\.\d+)?(?:\s*[-–]\s*(\d+))?', str(q).strip()); e = held.setdefault((series_key732(n), surname(au[0])), (set(), set(), {}, set()))
            if r and int(r[2] or r[1]) - int(r[1]) < 60: v = set(range(int(r[1]), int(r[2] or r[1]) + 1)); e[0].update(v); all_.setdefault(fold(n), set()).update(v); e[2].setdefault(num(q), set()).add(core_title(t))
            e[1].add(n); e[3].add(la)
            if any(fr(x) for x, _ in ser): star.add((series_key732(n), surname(au[0])))
    for k, (have, names, by, las) in held.items():
        end = max(have, default=0) + (1 if behind and have else 0)
        if len(by) < 2: end = min(end, closed1742(names, have) if k not in star else 0)  # F1742; never a fourth volume of a trilogy
        if k[0] and (miss := set(range(1, end + 1)) - have - set().union(*(all_.get(fold(n), set()) for n in names))): out[k] = (miss, names, las)
    return out


def taken_off1161(k, skey):
    """The last write of this book's series had the series before or after it, and it is not there now: another rule or you took it off - never added again (else to and fro in every run)."""
    j_ = A.journal_last(k, 'series') or {}
    return any(isinstance(x, dict) and series_key732(x.get('name')) == skey for v in (j_.get('old'), j_.get('new')) if isinstance(v, list) for x in v)


def sub_series1161(ebooks, audio, dry, st, only=None):
    """F1161 (user: series are the most important field; 'Bleak Seasons' stood only in the main series, 'The Books of the Glittering Stone' began with number 2): a volume missing here between the numbers of a series,
    and a book of the same author and language without this series - Hardcover's full list of the book's series names it with exactly the missing number: the series is added LAST, the main series and all others stay.
    Audiobook and e-book of one title together or none of them (twin_step would take it off the one again). Never a box set, a book with a lock, your own series or one that was taken off (user_drops, journal), a franchise
    book, a fourth series; nor when two different books claim the number or Hardcover counts a neighbour otherwise.
    F1390 ('Soldiers Live', #4 behind the three volumes of 'The Books of the Glittering Stone' here): a quick run asks for its new books (only: their keys), one request; a new book may also be the volume right behind the last one. -> keys written"""
    Q, by, books, done = __import__('abs_series'), {}, [], set()
    for l_, it in [*audio, *ebooks]:
        if it.get('isMissing'): continue
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it
        books.append((k, str(m.get('title') or ''), author_list732(m.get('authorName')), A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)), lang_of(m.get('language'))))
    gaps = gaps1161(books); st['gaps1161'] = len(gaps); ask, same, clash = {}, {}, set(); new_ = {b[0] for b in books if only is not None and b[0] in only}
    if only is not None:  # F1390: the series of the new books' authors with a number to give, the next one included
        who = {surname(b[2][0]) for b in books if b[0] in new_ and b[2]}; gaps = {g: v for g, v in gaps1161([b for b in books if b[2] and surname(b[2][0]) in who], True).items() if g[1] in who}
    for k, t, au, ser, la in books:
        if not au: continue
        same.setdefault((core_title(t), surname(au[0]), la), []).append(k); sp = A.hc_facts(k).get('sp')
        for n, q in ser:  # Hardcover's number of a volume we have is another one: it counts otherwise
            if (g := (series_key732(n), surname(au[0]))) in gaps and isinstance(sp, (list, tuple)) and len(sp) > 1 and sp[1] is not None and num(q) and same_counting915(sp[0], n) and num(sp[1]) != num(q): clash.add(g)
        mine = {series_key732(n) for n, _ in ser}
        if A.is_boxset_title(t) or RE_OMNI759.search(t) or len(ser) > 2 or any(Q.franchise_series692(n) for n, _ in ser) or not str(h := A.hc_facts(k).get('id') or '').isdigit(): continue
        if (only is None or k in new_) and any(a == surname(au[0]) and s not in mine and la in gaps[(s, a)][2] for s, a in gaps): ask[k] = int(h)
    if not ask or not A.HARDCOVER_ENABLED: return done
    got, plan, tt = hc_lists1161(ask.values()), {}, {b[0]: b for b in books}
    for k, h in ask.items():
        _, t, au, ser, la = tt[k]; t_, src = got.get(h) or ('', [])
        if not src or core_title(t_) != core_title(t) and A.title_similarity(t, t_) < 0.8: continue
        for g, (miss, names, las) in gaps.items():
            if g in clash or g[1] != surname(au[0]) or la not in las or g[0] in {series_key732(n) for n, _ in ser}: continue
            q = {q for n, q in src if any(same_counting915(n, x) for x in names)}
            if len(q) == 1 and (q := q.pop()).isdigit() and int(q) in miss: plan.setdefault((g, q), set()).add((core_title(t), g[1], la))
    locked_ = lambda tags: {'lock_all', 'lock_series', 'lock_metadata'} & Q.expand_locks({x.strip() for x in tags or [] if isinstance(x, str)}); cur_ = lambda f_: [{'name': s.get('name'), 'sequence': s.get('sequence')} for s in f_['media']['metadata'].get('series') or []]
    for (g, q), who in sorted(plan.items()):
        name_ = sorted(gaps[g][1])[0]; ks = [k for w in sorted(who) for k in same[w]]
        if len({w[0] for w in who}) > 1: logging.info(f"   📚 series '{name_}' #{q}: several books claim it ({sorted({tt[k][1] for k in ks})}), nothing written"); continue
        try:
            todo = []
            for k in ks:
                l_, it = k.split('_', 1)[0], by[k]; near = [n for b in books if b[2] and surname(b[2][0]) == g[1] for n, _ in b[3] if series_key732(n) == g[0]]; here = [n for b in books if b[0].startswith(l_ + '_') and b[2] and surname(b[2][0]) == g[1] for n, _ in b[3] if series_key732(n) == g[0]]
                name = own_names869(l_, [(__import__('collections').Counter(here or near).most_common(1)[0][0], q)])[0][0]; one = [{'name': name, 'sequence': q}]
                if series_key732(name) != g[0] or 'series' in (A.MANUAL_FIELDS.get(k) or {}) or (A.OVERRIDES.get(k) or {}).get('ignore') or A.without_user_dropped_series(k, one, []) != one or taken_off1161(k, g[0]) or locked_(it['media'].get('tags')): break
                f_ = full(it['id'])
                if locked_(f_['media'].get('tags')) or len(cur_(f_)) > 2 or any(series_key732(s['name']) == g[0] for s in cur_(f_)): break
                todo.append((k, it, f_['media']['metadata'], [*cur_(f_), *one], name))
            else:
                for k, it, em, new, name in todo:  # the audiobook first: the e-book also gets it from there
                    if not (dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), {'series': new}, em, 'series_gap1161')): break
                    it['media']['metadata']['seriesName'] = ', '.join(f"{s['name']} #{s['sequence']}" if s['sequence'] else s['name'] for s in new); done.add(k)
                    st['series'] = st.get('series', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series + '{name}' #{q} (Hardcover; the number was missing here between its neighbours)")
        except Exception as e: logging.warning(f"   📚 '{name_}' #{q}: missing volume of a series failed ({type(e).__name__}: {e})")
    return done


def edition1484(k, title, lang):
    """F1484: the kept edition list of the book's Hardcover match has our title in our language: True; 'split' when that language has another title, or ours with another number ('Der Engelsturm' beside
    'Die Nornenkönigin', '... 1' beside '... 2'): the translation came in several volumes. Another title: each of the two has a word the other one lacks ('Das Erbe von Winterfell' beside 'Die Herren von Winterfell' = 'A Game of Thrones':
    one word in common is no proof of one book; 'Tintenwelt 3. Tintentod' only has more words) and they are no two spellings of one. A new translation under another title loses the number, not the series. No request."""
    h = A.hc_facts(k).get('id'); d = answer_get855(eds_key855(h)) if str(h or '').isdigit() else None; t = core_title(title); la = lambda e: (e.get('language') or {}) if isinstance(e.get('language'), dict) else {'language': e.get('language')}
    ts = [str(e.get('title') or '') for e in (d or {}).get('editions') or [] if isinstance(e, dict) and lang_of(la(e).get('language')) == lang and e.get('title')]
    if not t or t not in map(core_title, ts): return False
    big = lambda x: {w for w in FR._k(x) if w not in FR._ART and not w.isdigit()}; no = lambda x: next((w for w in FR._k(x)[-1:] if w.isdigit()), '')
    return 'split' if any(big(x) - big(title) and big(title) - big(x) and A.title_similarity(x, title) < 0.85 or big(x) == big(title) and no(x) and no(title) and no(x) != no(title) for x in ts) else True


def missing_series865(hc, ebooks, audio, dry, st):
    """-> keys written (missing_plan865)."""
    Q, by, books, done, sound = __import__('abs_series'), {}, [], set(), {f"{l_}_{it['id']}" for l_, it in audio}
    for l_, it in [*ebooks, *audio]:
        if it.get('isMissing'): continue  # F883: the entry of a deleted copy held Rubicon's number
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it
        books.append((k, str(m.get('title') or ''), author_list732(m.get('authorName')), A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_))))
    la_ = {f"{l_}_{it['id']}": lang_of(((it.get('media') or {}).get('metadata') or {}).get('language')) for l_, it in [*ebooks, *audio]}
    odd_ = {(series_key732(n), surname(au[0]), la_.get(k, '')) for k, _, au, ser in books if au and isinstance(sp := A.hc_facts(k).get('sp'), (list, tuple)) and len(sp) > 1 and sp[1] is not None for n, q in ser if num(q) and series_key732(n) == series_key732(str(sp[0])) and num(q) != num(sp[1])}

    def ours1484(k):
        """edition1484, and no number either when the folder has another one ('03 - Der Thron der Sieben Königreiche' = 'A Clash of Kings' #2) or another volume in this language stands here with another number than Hardcover's. The same number in the folder
        proves it: '03 - Die Wiederkehr des Königs', beside the older translation 'Die Rückkehr des Königs'."""
        m_ = by[k]['media']['metadata']; e_ = edition1484(k, m_.get('title'), la_.get(k, '')); (n, q), au = (source_series859(hc[k][1]) or [('', '')])[0], author_list732(m_.get('authorName')); f_ = folder_number858(by[k])
        return True if e_ and f_ is not None and f_ == num(q) else 'split' if e_ and (f_ is not None or au and (series_key732(n), surname(au[0]), la_.get(k, '')) in odd_) else e_
    plan = missing_plan865(hc, books, alias1386([(*b, la_.get(b[0], '')) for b in books if b[3]], {b[0]: A.hc_facts(b[0]).get('sp') for b in books if b[3]}), la_, ours1484)
    subs_, years_ = ({k: ((it.get('media') or {}).get('metadata') or {}).get(f_) for k, it in by.items()} for f_ in ('subtitle', 'publishedYear')); A.journal_last('', 'series')
    wait_ = {k for k, _, _, ser in books if len(ser) == 1 and not num(ser[0][1]) and (A._JOURNAL_LAST.get((k, 'series')) or {}).get('source') == 'series_missing865'}
    own_ = own_first1524(books, A.hc_facts, la_, subs_, years_, lambda k, n, rows: first_number1524(k, by[k], n, rows, subs_.get(k), A.hc_facts, hc.get(k) or ()), wait_)
    late_ = {k: own_.pop(k) for k in wait_ & set(own_)}; plan.update({k: v for k, v in own_.items() if k not in plan or not v[1] and plan[k][1] == '1'}); pairs = twins883(ebooks, audio) if plan or late_ else {}  # Hardcover's 1 goes when it counts our volumes otherwise
    for k, a in pairs.items():  # what one edition's source says holds for the other
        if k in own_ and a in own_ and plan[k] == own_[k] and plan[a] == own_[a]: plan[k] = plan[a] = own_[a] if own_[a][1] else own_[k]
    for k, v in late_.items():  # F1524: the number comes later than the series
        if k in pairs: continue  # the audiobook's, by the twin step
        try:
            f_ = full(by[k]['id']); em = f_['media']['metadata']; cur = [(x.get('name'), num(x.get('sequence'))) for x in em.get('series') or []]; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags or 'series' in (A.MANUAL_FIELDS.get(k) or {}) or cur != [(v[0], '')]: continue
            if dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, em.get('title'), {'series': [{'name': v[0], 'sequence': v[1]}]}, em, 'series_number859'):
                done.add(k); by[k]['media']['metadata']['seriesName'] = f'{v[0]} #{v[1]}'; st['numbers859'] = st.get('numbers859', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series number {v[0]} #{v[1]} (a source names it now)")
        except Exception as e: logging.warning(f"   📚 '{by[k]['media']['metadata'].get('title')}': series number failed ({type(e).__name__}: {e})")
    for e, a in pairs.items():  # F883: the e-book in its audiobook's folder has no comparison of its own - it goes with the audiobook
        if a in plan and e in by: plan[e] = plan[a]
    for k in sorted(plan, key=lambda k: k not in sound):
        try:
            (n, q), l_, m = plan[k], k.split('_', 1)[0], by[k]['media']['metadata']
            # its audiobook has no series: twin_step would take this one off again
            if k in pairs and pairs[k] not in done and (not ((by.get(pairs[k]) or {}).get('media') or {}).get('metadata', {}).get('seriesName') or hc_twin834(k, m) or (_CTX759.get('links') or {}).get(by[k].get('path'))): continue
            # the audiobook run removes a series named like the book when no other audiobook holds it (series_cleanup F315)
            if k in sound and A.normalize_title_text(n) == A.normalize_title_text(m.get('title') or '') and not any(b[0] in sound and b[0] != k and any(same_series859(n, x) for x, _ in b[3]) for b in books): continue
            ser = [(own_names869(l_, [(n, q)])[0][0], q)]
            # 'Star Wars: From a Certain Point of View' stands beside the unnumbered 'Star Wars' on its other volumes (F692: the umbrella last)
            if (c_ := Q.franchise_series692(ser[0][0])) and c_[0] == 'sub' and (u_ := Q.franchise_umbrella692(c_[1], 'legends' if Q.legends_banner694(ser[0][0].split(': ')[0]) else 'canon')): ser.append((u_, None))
            if give_series883(k, by[k], ser, 'series_missing865', dry, st, 'its title is the series whose volumes 2 ... are here, or its subtitle the collection' if plan[k] == own_.get(k) else 'Hardcover; the library holds it with this author'): done.add(k)
        except Exception as e: logging.warning(f"   📚 '{by[k]['media']['metadata'].get('title')}': missing series failed ({type(e).__name__}: {e})")
    return done


SAME_FILE867, SIDE_FILE868 = 'same_title867.json', 'side_credit868.json'
RE_SUB867 = re.compile(r'(?i)^(?:an?|the|ein|eine)\s+(?:[\w\'’-]+\s+){0,4}(?:novel|story|roman|thriller|adventure|litrpg|saga|series)\b|\b(?:book|vol(?:ume)?|band|teil|part)\s*\d|\bunabridged\b|\bungek')


def same_title_plan867(rows):
    """F867: {key: (new title, title, subtitle)} - several numbered volumes of one series carry the SAME title and only the subtitle tells them apart
    ('Genghis' + 'Birth of an Empire' / 'Lords of the Bow' / 'Bones of the Hills'): the title takes the subtitle. rows [(key, library, title, subtitle,
    [(series, number)])]; a book retitled before comes with its old title + subtitle."""
    grp, out = {}, {}
    for k, l_, t, sub, ser in rows:
        for n, q in ser:
            if num(q) and fold(t): grp.setdefault((l_, series_key732(n), fold(t)), []).append((k, num(q), t, str(sub or '').strip()))
    for g in grp.values():
        subs = [fold(x[3]) for x in g]
        if len({x[1] for x in g}) < 2 or len(set(subs)) != len(subs) or any(not s_ or RE_SUB867.search(x[3]) for s_, x in zip(subs, g)): continue  # not every volume can be told apart
        for k, _, t, sub in g: out[k] = (f'{t}: {sub}', t, sub)
    # F1105 review ('The Romanovs' #4 + 'The Final Chapter', Audible; the e-book's file has the full title): in non-fiction a later volume called only like its series - the subtitle is its name when Hardcover's
    # own book is called by both. guard867 then keeps the title over Audible's, the twin step brings both editions to it
    late_ = {k: (f'{t}: {sub}', t, str(sub).strip()) for k, l_, t, sub, ser in rows if k not in out and str(sub or '').strip() and A.library_nonfiction1103(l_) and fold(f'{t} {sub}') == fold(str(A.hc_facts(k).get('slug') or '').replace('-', ' '))
             and len(ser) == 1 and series_key732(ser[0][0]) == series_key732(t) and re.fullmatch(r'\d+', num(ser[0][1]) or '') and int(num(ser[0][1])) > 1}
    # F1407 ('Genghis' + 'Bones of the Hills', #3, beside 'Genghis: Birth of an Empire' and 'Genghis: Lords of the Bow'): two or more other volumes are called '<this title>: ...' and Hardcover's book by both
    heads = {}
    for k, l_, t, sub, ser in rows:
        h_ = str(kt_[0] if (kt_ := out.get(k)) else t).partition(': ')
        for n, q in ser if h_[1] else (): heads.setdefault((l_, series_key732(n), fold(h_[0])), set()).add(num(q))
    for k, l_, t, sub, ser in rows:
        if k in out or not str(sub or '').strip() or RE_SUB867.search(str(sub)) or fold(f'{t} {sub}') != fold(A.hc_facts(k).get('t')): continue
        if any(num(q) and series_key732(n) != series_key732(t) and len(heads.get((l_, series_key732(n), fold(t)), set()) - {num(q), ''}) >= 2 for n, q in ser): out[k] = (f'{t}: {str(sub).strip()}', t, str(sub).strip())
    for k, l_, t, sub, ser in rows:  # 'Mistborn' + 'The Final Empire' in the series Mistborn: the series name in front goes (own_titles852 would cut it in the next run)
        if k in out and (r_ := A.own_prefix_title574(out[k][0], [{'name': n} for n, _ in ser])): out[k] = (r_, t, out[k][2])
    return {**out, **late_}


def same_title_pass867(books, dry, st):
    A.journal_last('', 'title')  # loads what you undid
    Q = __import__('abs_series'); path = os.path.join(A.SCRIPT_DIR, SAME_FILE867); kept = A.rw_json(path, track=False) or {}; rows, by = [], {}
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; o_ = kept.get(k) or {}; by[k] = it
        t, sub = (o_['b'], o_['s']) if o_.get('s') and fold(o_.get('t')) == fold(m.get('title')) else (str(m.get('title') or ''), m.get('subtitle'))
        rows.append((k, l_, t, sub, A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_))))
    plan = same_title_plan867(rows); new = {k: {'t': v[0], 'b': v[1], 's': v[2]} for k, v in plan.items()}
    # a retitled book keeps its entry while it has that title (another volume may be missing for a while)
    new.update({k: o_ for k, o_ in kept.items() if k not in new and k in by and fold(o_.get('t')) == fold(by[k]['media']['metadata'].get('title'))})
    if new != kept and not dry and not A.DRY_RUN: A.rw_json(path, new)
    A.SAME_TITLE867.clear(); A.SAME_TITLE867.update(new)
    for k, (t_, b_, s_) in plan.items():
        try:
            f_ = full(by[k]['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            if {'lock_all', 'lock_title', 'lock_subtitle', 'lock_metadata'} & tags or {'title', 'subtitle'} & set(A.MANUAL_FIELDS.get(k) or {}): continue
            has_ = fold(em.get('title')) == fold(t_)  # not ==: abs_update writes small words small ('... of The Bow'), that was a change in every run
            if not has_ and (fold(em.get('title')) != fold(b_) or A.listing_value('title', t_) in A._UNDONE_VAL.get((k, 'title'), ())): continue  # you undid it: the subtitle stays too
            up = {} if has_ else {'title': t_}
            if fold(em.get('subtitle')) == fold(s_) != fold(A.file_tag_subtitle(f_)): up['subtitle'] = ''  # in the audio tags: ABS puts it back at every scan
            if not up: continue
            if dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, em.get('title'), up, em, 'same_title867'):
                st['same_title'] = st.get('same_title', 0) + 1; logging.info(f"   📚 '{em.get('title')}' -> '{t_}' (several volumes of the series had this title)")
        except Exception as e: logging.warning(f"   📚 '{b_}': same title failed ({type(e).__name__}: {e})")


def side_credit_plan868(rows, known=None):
    """F868: {key: authors to drop} - the illustrator / translator of a light novel ('Mitz Vah' on 3 of 22 volumes of Slime) counts as an author on a few
    volumes only: in a series of 5+ volumes whose titles are the series name + a volume number, all by the same author, a further name on less than a third
    of them goes. A real second author (Brandon Sanderson in The Wheel of Time) writes books with titles of their own, leads another book here, or joined late
    (Mike Caliban on 'Casual Farming' 12 and 13 of 13: exactly the last volumes). rows [(key, library, title, authors, [(series, number)])]; known {key: name
    keys} removed before."""
    grp, out, known = {}, {}, known or {}; lead = {}
    for k, l_, t, au, ser in rows:
        if au: lead.setdefault(A.name_key(au[0]), set()).update({(l_, series_key732(n)) for n, _ in ser} or {(l_, k)})
    for k, l_, t, au, ser in rows:
        for n, q in ser:
            if num(q) and au: grp.setdefault((l_, series_key732(n)), []).append((k, au, num(q), bool(fold(n)) and fold(t).startswith(fold(n)) and bool(re.search(r'\d', t[len(n):]))))
    for g_, g in grp.items():
        cnt = {}
        for _, au, *_ in g:
            for a in {A.name_key(x) for x in au}: cnt[a] = cnt.get(a, 0) + 1
        main = max(cnt, key=cnt.get)
        if len(g) < 5 or cnt[main] < 0.9 * len(g) or sum(x[3] for x in g) < 0.8 * len(g): continue
        by_no = sorted((x for x in g if re.fullmatch(r'\d+(?:\.\d+)?', x[2])), key=lambda x: float(x[2]))
        def real_(a):
            if any(s_ != g_[1] for _, s_ in lead.get(a) or ()): return True  # the main author of another series / book
            on = {x[2] for x in g if a in {A.name_key(b) for b in x[1]} | set(known.get(x[0]) or ())}; nos = list(dict.fromkeys(x[2] for x in by_no))
            return bool(on) and on == set(nos[-len(on):])
        for k, au, _, vol in g:
            low = [a for a in au if A.name_key(a) != main and cnt[A.name_key(a)] * 3 < len(g) and not real_(A.name_key(a))]
            if low and vol and any(A.name_key(a) == main for a in au): out[k] = low
    return out


def side_credit_pass868(books, dry, st):
    Q = __import__('abs_series'); rows, by = [], {}
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it
        rows.append((k, l_, str(m.get('title') or ''), author_list732(m.get('authorName')), A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_))))
    old_ = dict(A.SIDE_CREDIT868) or A.rw_json(os.path.join(A.SCRIPT_DIR, SIDE_FILE868), track=False) or {}
    plan = side_credit_plan868(rows, old_); new_ = {k: [A.name_key(a) for a in v] for k, v in plan.items()}
    new_.update({k: v for k, v in old_.items() if k not in new_ and k in by and not set(v) & {A.name_key(a) for a in author_list732(by[k]['media']['metadata'].get('authorName'))}})  # cleaned before: stays known
    A.SIDE_CREDIT868.clear(); A.SIDE_CREDIT868.update(new_)
    if new_ != old_ and not dry and not A.DRY_RUN: A.rw_json(os.path.join(A.SCRIPT_DIR, SIDE_FILE868), new_)
    for k, low in plan.items():
        try:
            f_ = full(by[k]['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            cur = [{'name': a['name']} for a in em.get('authors') or [] if a.get('name')]; new = [a for a in cur if a['name'] not in low]
            if not new or new == cur or {'lock_all', 'lock_authors', 'lock_metadata'} & tags or 'authors' in (A.MANUAL_FIELDS.get(k) or {}): continue
            if dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, em.get('title'), {'authors': new}, em, 'side_credit868'):
                st['side_credit'] = st.get('side_credit', 0) + 1; logging.info(f"   📚 '{em.get('title')}': {', '.join(low)} no author (named on a few volumes of the series only: illustrator / translator)")
        except Exception as e: logging.warning(f"   📚 '{by[k]['media']['metadata'].get('title')}': side credit failed ({type(e).__name__}: {e})")


def stragglers891(books, aliases):
    """F891 ('Rules of Engagement' alone under 'A Jack Ryan Novel' beside 54 books of 'Jack Ryan'; the merge of an earlier run put the alias on the list, the book
    was not read again): {(library, series name, lower): alias target}. Many old entries are out of date ('Emily Wilde' -> 'Emily Wilde Series'): only when the
    library itself holds the target on three or more books and at least three times as often, with one of this book's authors or with the one name inside the
    other (a new series of somebody else may be called like an old alias). A number another title has there, or a book that keeps the old name (lock, your own
    series, undone, removed by you): not merged - with the old name still in the library twin_step would write it back."""
    from collections import Counter
    cnt, held, out = Counter(), {}, {}
    Q = __import__('abs_series'); au, stay = {}, set()
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; ser = [n for n, _ in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)) if n]
        for n in ser: au.setdefault((l_, n.lower()), set()).update(map(A.name_key, author_list732(m.get('authorName'))))
        for n in ser:
            g = str((aliases.get(l_) or {}).get(n) or '').strip()
            if g and ({'lock_all', 'lock_series', 'lock_metadata'} & Q.expand_locks({x.strip() for x in it['media'].get('tags') or [] if isinstance(x, str)}) or 'series' in (A.MANUAL_FIELDS.get(k) or {}) or (A.OVERRIDES.get(k) or {}).get('ignore')
                      or g.lower() in A.user_dropped(k, 'series') or A.listing_value('series', str(m.get('seriesName')).replace(n, g)) in A._UNDONE_VAL.get((k, 'series'), ())): stay.add((l_, n.lower()))
    in_ = lambda a, b: bool(fold(a) and fold(b)) and (f' {fold(a)} ' in f' {fold(b)} ' or f' {fold(b)} ' in f' {fold(a)} ')
    rows = [(l_, m.get('title'), n, num(q)) for l_, it in books for m in [(it.get('media') or {}).get('metadata') or {}] for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)) if n]
    for l_, t, n, q in rows: cnt[(l_, n.lower())] += 1; held.setdefault((l_, n.lower(), q), set()).add(core_title(t))
    for l_, t, n, q in rows:
        g = str((aliases.get(l_) or {}).get(n) or '').strip(); c_ = cnt[(l_, g.lower())]
        if g and g.lower() != n.lower() and c_ >= 3 and c_ >= 3 * cnt[(l_, n.lower())] and (l_, n.lower()) not in stay and (in_(n, g) or au[(l_, n.lower())] & au[(l_, g.lower())]): out.setdefault((l_, n.lower()), (g, []))[1].append(not q or not held.get((l_, g.lower(), q), set()) - {core_title(t)})
    return {k: g for k, (g, ok) in out.items() if all(ok)}


SIZE905 = {'duology': 2, 'dilogy': 2, 'trilogy': 3, 'trilogie': 3, 'quartet': 4, 'tetralogy': 4, 'quintet': 5, 'pentalogy': 5}


def audible_entries905(v):
    """The series column of a result ('Titan #1-2; Other') -> [(name, number)]."""
    return [(m.group(1).strip(), m.group(2) or '') for p in str(v or '').split('; ') if p.strip() and (m := re.match(r'(.*?)(?: #(\S+))?$', p.strip()))]


def audible_series905(books, others, dry, st):
    """All 855 series read on 2026-12-23. F905: Audible calls the recording volumes a-b ('Nova Terra: Titan and Greymane' #1-2, 'Four Past Midnight' #1-4), the library
    has only a, and another book of the library holds a number after a up to b in this series: it is the collection. ('To Green Angel Tower' #3-4 is volume 3 everywhere
    else and nothing stands on 4: stays.) F906: 'The Expansion Wars Trilogy' #7 - a trilogy has no volume 7; Audible's own series and number ('The Unification War
    Trilogy' #1) when it names exactly one. Verified audiobooks only, from stored results. A series you set yourself stays."""
    Q = __import__('abs_series'); held = {}; A.journal_last('', 'series')
    rows = []
    for l_, it in list(books) + list(others):
        m = (it.get('media') or {}).get('metadata') or {}; ser = A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)); rows.append((l_, it, m, ser))
        for s_ in {surname(a) for a in author_list732(m.get('authorName'))}:  # by author: another author's 'Titan' #2 proves nothing
            for n, q in ser: held.setdefault((s_, series_key732(n), num(q)), set()).add(fold(m.get('title')))
    for l_, it, m, ser in rows[:len(books)]:
        k = f"{l_}_{it['id']}"; e_ = A.RESULTS.get(k) or {}; aud = audible_entries905(([*((e_.get('compare') or {}).get('Reihe') or ()), '', ''])[1])
        if e_.get('status') != 'ok' or not aud or not ser or 'series' in (A.MANUAL_FIELDS.get(k) or {}) or A.user_series901(k): continue
        new, why = [], ''; me = {surname(a) for a in author_list732(m.get('authorName'))}; there = lambda n, q: set().union(*(held.get((s_, series_key732(n), num(q)), set()) for s_ in me)) - {fold(m.get('title'))}
        for n, q in ser:
            rg = next((x for x in aud if re.fullmatch(r'\d+-\d+', x[1]) and series_key732(x[0]) == series_key732(n) and x[1].split('-')[0] == num(q)), None)
            size = next((v for w, v in SIZE905.items() if re.search(rf'(?i)\b{w}$', n)), 0)
            if rg:
                a, b = map(int, rg[1].split('-'))
                if 0 < b - a <= 20 and any(there(n, i) for i in range(a + 1, b + 1)): new.append((n, rg[1])); why = 'a collection'; continue
            if size and re.fullmatch(r'\d+', num(q) or '') and int(num(q)) > size and len(aud) == 1 and re.fullmatch(r'\d+', aud[0][1]) and series_key732(aud[0][0]) != series_key732(n) \
                    and not any(Q.umbrella_series692(x) or Q.franchise_series692(x) for x in (n, aud[0][0])):
                c_ = A.canonical_series(l_, aud[0][0], author_list732(m.get('authorName')))[0]
                # not when the library's name of Audible's series is one the book has already (joined on purpose: volume 7 is right then) or another book is that volume
                if not any(series_key732(x) == series_key732(y) for x, _ in ser for y in (c_, aud[0][0])) and not there(c_, aud[0][1]): new.append((c_, aud[0][1])); why = f'the series has {size} volumes'; continue
            new.append((n, q))
        if not why or new == list(ser): continue
        try:
            f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            cur = [(x.get('name'), num(x.get('sequence'))) for x in em.get('series') or [] if x.get('name')]
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags or cur != [(n, num(q)) for n, q in ser]: continue
            up = [{'name': n, 'sequence': q or None} for n, q in new]
            if A.listing_value('series', ', '.join(f"{n} #{q}" if q else n for n, q in new)) in A._UNDONE_VAL.get((k, 'series'), ()): continue
            if dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), {'series': up}, em, 'audible_series905'):
                st['series'] = st.get('series', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series {cur} -> {new} (Audible: {aud}; {why})")
        except Exception as e: logging.warning(f"   📚 '{m.get('title')}': series against Audible failed ({type(e).__name__}: {e})")


def one_name907(g, clean, aliases, results):
    """F907: one series, two spellings that differ in spaces / punctuation only ('Dark Imperium - Warhammer 40,000' in the audiobooks, 'Dark Imperium: Warhammer 40,000' in the
    e-books) -> the target of an alias that is there already, else the name most books have; and a joined word ('GreenTown') whose spaced form stands on books of the
    series at Audible AND at Hardcover -> that form. g: {name, lower: rows}, clean: the names F818 / F899 want already. -> {name, lower: new name}"""
    sq = lambda v: re.sub(r'[\W_]', '', fold(v)); out, by = {}, {}
    for k, rows in g.items(): by.setdefault(sq(k), []).append(k)
    for q, ks in by.items():
        if len(q) < 5 or any(clean.get(k) for k in ks) or any(r[5] or 'series' in (A.MANUAL_FIELDS.get(f"{r[2]}_{r[3]['id']}") or {}) or any(sq(n) == q for n in A.user_series901(f"{r[2]}_{r[3]['id']}")) for k in ks for r in g[k]): continue
        best = None
        for i in (1, 2):  # both sources
            names = {n for k in ks for _, _, l_, it, *_ in g[k] for n, _ in audible_entries905(([*((results.get(f"{l_}_{it['id']}") or {}).get('compare') or {}).get('Reihe', ()), '', '', ''])[i]) if sq(n) == q}
            seen = names if i == 1 else {n for n in seen if n in names}
        if len(ks) == 1 and ' ' not in g[ks[0]][0][0] and re.search(r'[a-z][A-Z]', g[ks[0]][0][0]) and len(seen) == 1 and ' ' in (n := next(iter(seen))) \
                and not any(sq(x) == q and str(v).lower() == ks[0] for al in aliases.values() if isinstance(al, dict) for x, v in al.items() if x != v): best = n  # (an alias led here: joined on purpose)
        elif len(ks) > 1:
            tg = {str(v) for al in aliases.values() if isinstance(al, dict) for x, v in al.items() if sq(x) == q and sq(v) == q and str(v).lower() in ks}
            top = sorted(ks, key=lambda k: -len(g[k]))
            best = next(iter(tg)) if len(tg) == 1 else g[top[0]][0][0] if len(g[top[0]]) > len(g[top[1]]) else None
        for k in ks if best else ():
            if g[k][0][0] != best: out[k] = best
    return out


def user_alias_pass870(books, dry, st):
    """F870 (user 2026-12-22: 'The Midnight Train' belongs to 'The Midnight World'): the series names the user joined, on every book; a missing number from the
    book's own folder when that folder is the series."""
    A.journal_last('', 'series')  # loads what you undid
    Q = __import__('abs_series'); strag = stragglers891(books, A.SERIES_ALIASES if isinstance(A.SERIES_ALIASES, dict) else {})
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; low = str(m.get('seriesName') or '').lower()
        if not any(a.lower() in low for x in A.USER_ALIAS870.items() for a in x) and not any(l2 == l_ and n2 in low and n2 in {n.lower() for n, _ in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_))} for l2, n2 in strag) or 'series' in (A.MANUAL_FIELDS.get(k) or {}): continue
        try:
            f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags: continue
            cur = [(x.get('name'), num(x.get('sequence'))) for x in em.get('series') or [] if x.get('name')]; new = {}
            for n, q in cur:
                t = A.USER_ALIAS870.get(A.alias_key870(n)) or (n if n in A.USER_ALIAS870.values() else None)  # the twin step brought the new name without the number
                if t and not q and series_key732(_web_folder861(it.get('path'))) == series_key732(t): q = folder_number858(it) or ''
                t = t or strag.get((l_, n.lower())); new[t or n] = new.get(t or n) or q
            if list(new.items()) == cur: continue
            if dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), {'series': [{'name': n, 'sequence': q or None} for n, q in new.items()]}, em, 'user_alias870'):
                st['series'] = st.get('series', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series {cur} -> {list(new.items())} (joined by the user)")
        except Exception as e: logging.warning(f"   📚 '{m.get('title')}': joined series failed ({type(e).__name__}: {e})")


HC_BOOK871 = "query($i:[Int!]){ books(where:{id:{_in:$i}}, limit:100){ id title contributions{ contribution author{ name } } } }"
RE_PERSON871 = re.compile(r"[^\W\d_][\w'’.\-]*(?:\s+[^\W\d_][\w'’.\-]*){1,4}")


def hc_books871(ids):
    """F871: {id: [title, [authors]]} of many Hardcover books and whether all were answered - 100 per request, kept per book 20-34 days (as hc_series863).
    F1351: beside it 'r' = [[name, role]] of everybody the record names (answers from before have none); the lists themselves stay authors only."""
    out, ask, all_ = {}, [], True; key_ = lambda i: 'aut871:' + hashlib.sha1(HC_BOOK871.encode()).hexdigest()[:8] + f':{i}'
    for i in sorted({int(x) for x in ids if x}):
        d_ = answer_get855(key_(i))
        if d_ is None: ask.append(i)
        elif d_.get('b'): out[i] = d_['b']
    for n in range(0, len(ask), 100):
        part = ask[n:n + 100]; d_ = _hc_live855(HC_BOOK871, {'i': part})
        if not isinstance(d_, dict) or not isinstance(d_.get('books'), list): all_ = False; break  # no answer: nothing kept, the rest in the next run
        got = {b['id']: [str(b.get('title') or ''), [str((c.get('author') or {}).get('name') or '').strip() for c in b.get('contributions') or [] if isinstance(c, dict) and str(c.get('contribution') or 'author').strip().lower() == 'author']]
               for b in d_['books'] if isinstance(b, dict) and b.get('id')}
        rl_ = {b['id']: AN.roles(b.get('contributions')) for b in d_['books'] if isinstance(b, dict) and b.get('id')}
        for i in part:
            answer_put855(key_(i), {'b': got.get(i) or [], **({'r': rl_[i]} if rl_.get(i) else {})}, spread=f'aut871:{i % 24}')
            if i in got: out[i] = got[i]
    return out, all_


def kept_roles1351(i):
    """The kept answer of hc_books871 for one book -> (authors, [[name, role]] or None = not noted yet), or None. No request."""
    d_ = answer_get855('aut871:' + hashlib.sha1(HC_BOOK871.encode()).hexdigest()[:8] + f':{i}')
    return (d_['b'][1], d_.get('r')) if d_ and d_.get('b') else None


@text_cache950
def person_key871(n):
    """'Tyson, Neil De Grasse' = 'Neil deGrasse Tyson' -> (surname, first letter)."""
    n = __import__('abs_series').RE_DR994.sub('', re.sub(r"['’‘`]|\s*\([^)]*\)", '', str(n or '')).strip())
    if n.count(',') == 1 and not re.search(r'(?i),\s*(?:jr|sr|ph\.?d)', n): n = ' '.join(reversed([x.strip() for x in n.split(',')]))
    w = fold(n).split(); return (w[-1], w[0][0]) if len(w) > 1 else (w[0], '') if w else ('', '')


CO_FILE889, TP_MAX889 = 'co_authors889.json', 25  # {key: {'a': [added names]}}; at most so many title pages are read per run


RE_BY889 = re.compile(r'(?:edit\w*|translat\w*|illustrat\w*|narrat\w*|read|perform\w*|introduc\w*|foreword|afterword|preface|cover\w*|art\w*|design\w*|maps?|photo\w*|select\w*|compil\w*|also|books|novels|titles|works)(?:\s+\w+)?\s+(?:by|von):?\s*$')
RE_ROLE889 = r'(?:illustrat|translat|edit(?:or|ed)|cover|foreword|narrat|introduc|afterword|photograph)\w*\b(?!(?:\s+\w+){0,2}\s+by\b)'


RE_CAPTION889 = re.compile(r'(?is)<(figcaption)\b.*?</\1>|<(\w+)\b[^>]*class="[^"]*caption[^"]*"[^>]*>.*?</\2>')


def title_page889(text, ours, name):
    """F889: the book itself names both as its authors, side by side: 'Mary Ann Shaffer & Annie Barrows', 'By B.T. Narro and Beatrix Grinn', 'Authors Robyn
    Wideman Waldo Rodriguez' -> 1 (name stands behind), -1 (in front), 0 (no). 'V.A. Lewis / Melas Delta' is one person's pen name; 'Translated by X', 'X
    (Illustrator)', 'Edited by A and B', 'Also by A and B' name no authors - but 'A and B Translated by C' and 'A and B Cover design by C' do.
    F911: 'Malala Yousafzai with Christina Lamb' as a line of its own or after the '/' of the library record (in a sentence or a caption 'Kip Thorne with Christopher
    Nolan' is no credit); a page called 'Title Page' with one name under the other ('Honor Road'), when the book has several authors ('About the Authors'): the second
    line may be the pen name or the artist; and the file's own description: 'Tyson and co-author James Trefil'. Pages that name nobody prove nothing."""
    n_ = lambda s: re.sub(r'\s+', ' ', A.fold_accents(str(s or '')).lower().replace('.', ' ')).strip()
    raw, _, desc = str(text or '').partition(DESC889); un = __import__('html').unescape
    raw = RE_CAPTION889.sub(' <p> ', raw)
    b = n_(un(re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)</?(?:p|div|h\d|li|br|td|tr|title|head|body|html|section|header|blockquote|center|hr)\b[^>]*>', ' ¶ ', raw.replace('¶', ' ')))))  # ¶: a new line
    t, x, desc = n_(b.replace('¶', ' ')), re.escape(n_(name)), n_(re.sub(r'<[^>]+>', ' ', un(un(desc))))
    end = rf'(?!\w)(?!\s*[,(\[–-]?\s*{RE_ROLE889})'
    endb = rf'(?!\w)(?![\s¶]*[,(\[–-]?\s*{RE_ROLE889})'
    hit = lambda rx: any(not RE_BY889.search(t[max(0, m.start() - 60):m.start()]) for m in re.finditer(rx, t))
    line = lambda rx: any(not RE_BY889.search(re.sub(r'[\s¶]+', ' ', b[max(0, m.start(1) - 60):m.start(1)])) for m in re.finditer(rx, b))
    def f911(p, q):
        if line(rf'(?:^|¶|/|\bby|\bvon)\s*({p})[\s¶,]+(?:with|mit)[\s¶]+{q}{endb}\s*(?:¶|$)') or line(rf'/\s*({p}),?\s+with\s+{q}{endb}'): return True
        if re.search(r'\b(?:about the|uber die) (?:authors|autoren)\b', t) and line(rf'¶\s*title page[\s¶]+({p})\s*¶[\s¶]*{q}{endb}\s*(?:¶|$)'): return True
        return bool(re.search(rf'(?<!\w){p.split(chr(92) + " ")[-1]}\s*,?\s*(?:&|and|und|with|mit)\s+(?:his |her )?(?:co-?\s?author|[ck]o-?autor|mitautor)(?:in)?\s+{q}(?!\w)', desc))
    for o in ours:
        o = re.escape(n_(o))
        if not o or not x: continue
        if hit(rf'(?<!\w){o}\s*(?:&|and|und)\s*{x}{end}') or hit(rf'\bauthors:?\s*{o}\s*(?:&|and|,)?\s*{x}{end}') or f911(o, x): return 1
        if hit(rf'(?<!\w){x}\s*(?:&|and|und)\s*{o}{end}') or f911(x, o): return -1
    return 0


DESC889 = '<!--dc:description-->'  # behind it: the description of the file's own record


def epub_pages889(z):
    """The first pages in READING order (the order in the zip is any: 'Amelia 2' gave chapters 33, 40, 51 - its title page was not among them) + the description."""
    import posixpath, urllib.parse
    names, opf, pages = z.namelist(), '', []
    try:
        on = next(n for n in names if n.lower().endswith('.opf')); opf = z.read(on).decode('utf-8', 'replace'); man = {}
        at = lambda tag: {k.lower(): v for k, _, v in re.findall(r'([\w-]+)\s*=\s*(["\'])(.*?)\2', tag, re.S)}; un = __import__('html').unescape
        for tag in re.findall(r'<(?:\w+:)?item\b[^>]*>', opf):
            a = at(tag); man[a.get('id')] = posixpath.normpath(posixpath.join(posixpath.dirname(on), urllib.parse.unquote(un(a.get('href') or ''))))
        pages = [n for n in (man.get(at(tag).get('idref')) for tag in re.findall(r'<(?:\w+:)?itemref\b[^>]*>', opf)) if n in names]
    except Exception: pass
    read = lambda n: re.sub(r'(?is)<(style|script)\b.*?</\1>', ' ', z.read(n).decode('utf-8', 'replace'))[:12000]
    return ' <hr/> '.join(read(n) for n in (pages or [n for n in names if re.search(r'(?i)\.x?html?$', n)])[:14]) + DESC889 + str((parse_opf731(opf) or {}).get('description') or '')


def epub_text889(iid):
    """The first pages of the e-book through ABS, or None (unreadable)."""
    import io, zipfile
    try:
        r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/ebook", timeout=180)
        if r.status_code != 200 or not r.content[:2] == b'PK': return None
        return epub_pages889(zipfile.ZipFile(io.BytesIO(r.content)))
    except Exception: return None


def same_person889(a, b):
    """'Erick Thiemke' = 'Eric Thiemke' = 'E. Thiemke', but not 'Jesse' and 'Jonathan Kellerman' (one key in person_key871)."""
    if person_key871(a) != person_key871(b): return False
    first = lambda n: (fold(re.sub(r"['’‘`]", '', n.split(',', 1)[1] if n.count(',') == 1 else n)).split() or [''])[0]
    x, y = first(str(a)), first(str(b)); return x.startswith(y) or y.startswith(x) or difflib.SequenceMatcher(None, x, y).ratio() >= 0.75


def co_authors889(rows, page, proof=lambda k, x, n: False):
    """F889 ('Rama Revealed' without Gentry Lee, 'The Guernsey Literary and Potato Peel Pie Society' without Mary Ann Shaffer): a further author Hardcover names
    for the book, with a second proof: its audiobook has the name, or two other titles of the same series have it together with one of this book's authors, or
    the book's own title page names both. An anthology (more than four authors at Hardcover) stays. rows [(key, title, ours, Hardcover's, the file's, the audiobook's,
    {series}, name keys never to be added)], page(key, ours, name) -> 1 / -1 / 0. -> {key: authors}
    proof(key, name, other volumes that have him) -> bool: F1480, one volume or the book's own description."""
    have, out = {k: list(o) for k, _, o, *_ in rows}, {}; P = person_key871
    def add(k, name, front):
        have[k] = [name, *have[k]] if front else [*have[k], name]; out[k] = have[k]
    for turn in range(4):
        n0 = sum(map(len, have.values())); wait = []
        with_ = {}
        for k, t, _, _, _, _, ser, _ in rows:
            for s in ser:
                for a in have[k]: with_.setdefault((s, P(a)), []).append((core_title(t), {P(x) for x in have[k]}, a))
        for k, t, _, hc, own, au, ser, side in rows:
            if not hc or len(hc) > 4 or not have[k] or not {P(a) for a in have[k]} & {P(a) for a in hc}: continue
            for x in missing_authors871(have[k], hc, hc):
                if A.name_key(x) in side: continue
                mine = {P(a) for a in have[k]}; sib = {c for s in ser for c, z, n in with_.get((s, P(x)), ()) if c != core_title(t) and z & mine and same_person889(n, x)}
                if any(same_person889(a, x) for a in au) or len(sib) >= 2 or proof(k, x, len(sib)): add(k, x, False)
                elif P(x) in {P(a) for a in own or []} or len(have[k]) == 1 and len(hc) == 2: wait.append((k, x))
        if sum(map(len, have.values())) == n0:
            hit = False
            for k, x in wait if turn < 3 else ():
                if d := page(k, have[k], x): add(k, x, d < 0); hit = True
            if not hit: break
    return out


RE_OTHERS1190 = re.compile(r'(?i)(?:also|(?:the |other |more )*(?:books|novels|titles|works|stories))\s+(?:written )?by\b')
RE_ANY_ROLE1190 = re.compile(r'(?:edit|translat|illustrat|narrat|introduc|foreword|afterword|preface|cover|art|design|photo)\w*')


RE_NOCREDIT1190 = re.compile(r'(?i)\b(?:excerpts?|extract|preview|sneak peek|leseprobe|praise for|thanks?|created by|based on|inspired by|characters by|copyright)\b|©')  # a line about another book or another deed; the copyright may be the mother's or the estate's ('Copyright 2008 by Todd McCaffrey and Anne McCaffrey': 'Dragonheart' is his alone)
RE_OWN_LINE1190 = re.compile(r'(?i)\b(?:written|novel|novella|story|thriller|saga|book|volume|roman|band|text|title)\b')


def title_page1190(text, ours, name, title='', others=()):
    """F1190: do the first pages name the further author of the file's record as an author of THIS book? 1 = side by side with 'and' (title_page889, or 'by Jeff Kirkham, Fmr. Army Green
    Beret & Jason Ross'), 2 = lines of their own, he below or behind one of ours (may be a pen name: only for somebody seen elsewhere without him); in front of ours he may be the brand
    ('TOM CLANCY / MARK GREANEY'). 0 = no proof: a page without names (a picture), only we stand there, or he only elsewhere ('INTRODUCTION / Anne McCaffrey' in 'Dragonsblood', the
    brand 'Tom Clancy Commander in Chief', 'V.A. Lewis / Melas Delta', 'Maxime J. Durand (Void Herald)', 'GWENDY'S BUTTON BOX / BY STEPHEN KING AND RICHARD CHIZMAR' in the next volume).
    title: this book's, it must stand close by; others: core titles of the other volumes - a credit beside one of them is that volume's."""
    n_ = lambda s: re.sub(r'\s+', ' ', A.fold_accents(str(s or '')).lower().replace('.', ' ')).strip(); h = __import__('html')
    raw, _, desc = str(text or '').partition(DESC889)
    b = h.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)</?(?:p|div|h\d|li|br|td|tr|title|head|body|html|section|header|blockquote|center|hr)\b[^>]*>', ' ¶ ', RE_CAPTION889.sub(' <p> ', raw).replace('¶', ' '))))
    b = [x for x in (re.sub(r'\s+', ' ', x).strip() for x in b.split('¶')) if x]; x = re.escape(n_(name)); c1 = lambda v: re.sub(r' s\b', 's', v); me = c1(core_title(title)); names = [re.escape(n_(o)) for o in ours if n_(o)]
    if not x or not names: return 0
    if re.search(rf'(?:^|¶)\s*(?:foreword|introduction|preface|afterword|vorwort|nachwort|einleitung)(?!\w)[^¶]{{0,80}}(?:¶[^¶]{{0,80}}){{0,2}}(?:¶|\b(?:by|von)\b)\s*(?:(?:by|von)\s+)?{x}\s*(?:¶|$)', n_(' ¶ '.join(b))): return 0  # 'Foreword / How Gwendy Escaped Oblivion / by Stephen King', beside the praise for 'Gwendy's Button Box by Stephen King and Richard Chizmar'
    has = lambda f, t: bool(t) and f' {t} ' in f' {f} '; sq = lambda f: f.replace(' ', ''); f = [c1(fold(re.sub('[’‘`]', "'", l))) for l in b]; t = []; others = {c1(o) for o in others} - {me, ''}
    other = [not has(x_, me) and any(has(x_, o) for o in others) for x_ in f]; by_ = [bool(re.match(r'(?i)(?:written )?(?:by|von)\b', l)) for l in b]
    if any(re.search(rf'(?:^|¶) ?(?:written )?(?:by|von) {o} ?(?:$|¶)(?! ?(?:(?:&|and|und|with|mit) )?(?:¶ )?{x}(?!\w))(?! ?(?:&|and|und|with|mit)(?!\w))', n_(' ¶ '.join(b))) for o in names): return 0  # 'By Todd McCaffrey / DRAGONSBLOOD / DRAGONHEART': he alone wrote it, or it is a list of works
    def here(i):  # our title (or 'Title Page') stands at most five lines above or two below, no other volume in between ('White / Wasteland / A Post-apocalyptic Saga / ReadyMan Series Two / by ...')
        lo = max([max(0, i - 5), *(q + 1 for q in range(max(0, i - 5), i) if other[q])]); z = f[lo:i + 3]
        return not me or has(' '.join(z), me) or len(sq(me)) > 7 and sq(me) in sq(''.join(z)) or 'title page' in z
    for i, l in enumerate(b):
        if other[i] or by_[i] and (i and other[i - 1] or other[i + 1:i + 2] == [True]) or RE_OTHERS1190.match(l) or RE_NOCREDIT1190.search(l) or len(l) > 200 or not here(i): t.append('…'); continue  # 'Also by Jason Ross, Adam Fullman & Jeff Kirkham' ('Honor Road'); 'By Anne McCaffrey and Todd McCaffrey / DRAGON'S KIN' ('Dragonheart')
        if (m := re.match(r'(?i)(.*?\S)\s+(?:by|von)\s', l)) and not has(c1(fold(re.sub('[’‘`]', "'", m.group(1)))), me) and not RE_OWN_LINE1190.search(m.group(1)) and not RE_ANY_ROLE1190.search(m.group(1).lower()): t.append('…'); continue  # 'Dragon's Kin by Anne and Todd McCaffrey'; a role is judged below
        t.append(l)
    b = n_(' ¶ '.join(t))
    if title_page889(''.join(f'<p>{h.escape(x_)}</p>' for x_ in t) + DESC889 + desc, ours, name): return 1
    end = rf'(?!\w)(?![\s¶]*[,(\[–-]?\s*(?:{RE_ROLE889}|(?:series )?creator|created by))'; near = False
    ok = lambda m: not RE_BY889.search(z := re.sub(r'[\s¶]+', ' ', b[max(0, m.start(1) - 60):m.start(1)])) and not re.search(r'(?:from the \w+|creator|presents|world of)(?: by)?:?\s*$', z)
    for o in names:
        if any(ok(m) and not RE_ANY_ROLE1190.search(m.group(2)) for m in re.finditer(rf'(?<!\w)({o})\s*,((?:\s*[\w\'’-]+){{1,6}})[\s¶]*(?:&|\band\b|\bund\b)[\s¶]*{x}{end}', b)): return 1
        near = near or any(ok(m) for m in re.finditer(rf'(?:^|¶)\s*(?:(?:written )?by\s+|von\s+)?({o})\s*(?:,|¶)[\s¶]*{x}{end}\s*(?=¶|$)', b))
    return 2 if near else 0


def wanted1190(rows):
    """F1190, from the listing alone: {key: [(name, stands in front, is seen without this book's authors too)]} - who stands together with one of this book's authors on at least two other
    titles of the same series, but not here (or not on its audiobook). rows [(key, title, authors, the audiobook's authors, {series: number}, name keys never to be added)]; key None =
    an audiobook, only for comparison. Two titles under one number are one volume (an edition under another title, a translation), a box set is none; anthologies (more than four authors)
    neither count nor get one."""
    P = person_key871; by, seen, out = {}, {}, {}
    for _, t, au, _, ser, _ in rows:
        z = [P(a) for a in au]
        for a in au: seen.setdefault(P(a), []).append(set(z))
        for s in ser if 1 < len(au) < 5 and not A.is_boxset_title(t) else ():
            if not re.fullmatch(r'\d*(?:\.\d+)?', q := num(ser[s])): continue  # '1-3'
            for a in au: by.setdefault(s, {}).setdefault(P(a), []).append((core_title(t), z, a, q))
    for k, t, ours, au, ser, no in rows:
        if k is None or not ours: continue
        base = au if au and {P(a) for a in au} & {P(a) for a in ours} else ours; mine = {P(a) for a in base}
        if len(base) > 3: continue
        for s in sorted(ser):
            for p, v in by.get(s, {}).items():
                if p in mine or any(p == P(n) for n, *_ in out.get(k, ())): continue
                w = [(c, z, a, q) for c, z, a, q in v if c != core_title(t) and not (q and q == num(ser[s])) and set(z) & mine]
                if len({c for c, *_ in w}) < 2 or len({q or c for c, _, _, q in w}) < 2: continue
                name = max(sorted({x[2] for x in w}), key=[x[2] for x in w].count)
                if A.name_key(name) in no: continue
                front = 2 * sum(z.index(p) < min(z.index(q) for q in mine if q in z) for _, z, *_ in w) > len(w)
                out.setdefault(k, []).append((name, front, any(not q & mine for q in seen[p])))
    return out


def file_names1190(o, own, ours, name, title, others):
    """F1190: the file's own record names him as an author, beside one of ours, at most four in all - and it is the record of this book, not of another volume of the series."""
    if not own or len(own) > 4 or not {person_key871(a) for a in own} & {person_key871(a) for a in ours}: return False
    t_ = {core_title(o.get('t')), core_title(str(o.get('t') or '').split(':')[0])} - {''}
    if core_title(title) not in t_ and t_ & others: return False
    return bool(missing_authors871([a for a in ours if person_key871(a) != person_key871(name)], [name], own)) and any(same_person889(a, name) for a in own)


def missing_authors871(ours, hc, own):
    """The names Hardcover AND the file itself give as authors and the library does not ('Rama Revealed': Gentry Lee). One word is a pen name of the author
    ('Thundamoo'), a publisher is no author."""
    from abs_series import _IMPRINT_END649
    have, file_ = {person_key871(a) for a in ours}, {person_key871(a) for a in own}
    return [n for n in dict.fromkeys(hc) if RE_PERSON871.fullmatch(n) and not _IMPRINT_END649.search(n) and person_key871(n) in file_ and person_key871(n) not in have]


MORE1190 = 60  # F1190: files opened beyond OPF_MAX871, the newest e-books first - a new book never waits behind the stock
STOCK1190 = 40  # F1190: a book added in the last 48 h (ebook_content.NEW_H: still on the cache disk) is read at once; of all others at most so many files a run, only in the night window of the text check


def fresh1190(it):
    import ebook_content
    return (it.get('addedAt') or 0) > (time.time() - ebook_content.NEW_H * 3600) * 1000  # not the file's time: the mover and the metadata put into the files change it on the whole stock


def night1190():
    import ebook_content
    return ebook_content.night()


OPF_FILE871, OPF_MAX871 = 'ebook_opf871.json', 100  # what the e-books' own files say; at most so many files are opened per run
_OPF871 = {'d': None, 'new': 0, 'changed': False}


def load_opf871():
    if _OPF871['d'] is None: _OPF871.update(d=A.rw_json(os.path.join(A.SCRIPT_DIR, OPF_FILE871), track=False) or {}, new=0, changed=False)


def file_opf871(it, more=0):
    """{'t': title, 'a': [authors]} of the e-book's own OPF, kept while the file is the same - the stock check asks for hundreds of books in every run. None =
    not known yet (limit of this run - more: files F1190 may open beyond it -, or the file could not be read: again after a day); three vain days = it has none ({'t': '', 'a': []}), again after 30."""
    load_opf871(); sig = [it.get('size'), it.get('mtimeMs')]; e = _OPF871['d'].get(it['id']) or {}
    if e.get('s') != sig: e = {}
    if 'a' in e: return e
    none_ = {'t': '', 'a': []} if e.get('f', 0) >= 3 else None
    if e and time.time() - e['w'] < (30 if none_ else 1) * 86400 or _OPF871['new'] >= OPF_MAX871 + more or out1105(it['id']): return none_
    _OPF871['new'] += 1; _OPF871['changed'] = True; x = read_opf731(it['id'])
    if not x:
        _OPF871['d'][it['id']] = {'s': sig, 'f': e.get('f', 0) + 1, 'w': int(time.time())}
        return {'t': '', 'a': []} if e.get('f', 0) >= 2 else None
    o_ = parse_opf731(x) or {}; e = _OPF871['d'][it['id']] = {'s': sig, 't': str(o_.get('title') or ''), 'a': [str((a.get('name') if isinstance(a, dict) else a) or '') for a in o_.get('authors') or []]}
    return e


def save_opf871(dry, keep=None):
    """After the passes of a run; keep: the item ids of the stock."""
    if _OPF871['d'] is None: return
    if _OPF871['changed'] and not dry and not A.DRY_RUN: A.rw_json(os.path.join(A.SCRIPT_DIR, OPF_FILE871), {k: v for k, v in _OPF871['d'].items() if not keep or k in keep})
    _OPF871.update(d=None, new=0, changed=False)


def file_authors871(it, more=0):
    """The authors of the e-book's own OPF, joined entries split; None = the file is not read yet."""
    if (o_ := file_opf871(it, more) if more else file_opf871(it)) is None: return None
    out = []
    for a in o_['a']:
        for p in re.split(r'\s*(?:;|&|\band\b|\bund\b)\s*', a):
            q = [x.strip() for x in p.split(',')]; out += q if len(q) > 1 and all(len(x.split()) > 1 for x in q) else [p.strip()]
    return [x for x in out if x]


def joined_author872(name, known=()):
    """'Aaron Allston, Michael A. Stackpole' as ONE author -> the persons; None for a single name ('Martin Luther King, Jr.'). Without a comma ('Wolfe Locke
    Mike Caliban') only when both halves are authors of their own in the library (known)."""
    q = [x.strip() for x in str(name or '').split(',')]
    if len(q) > 1: return q if all(len(x.split()) > 1 and RE_PERSON871.fullmatch(x) for x in q) else None
    w = str(name or '').split(); hit = [[a, b] for i in range(2, len(w) - 1) if (a := ' '.join(w[:i])) in known and (b := ' '.join(w[i:])) in known]
    return hit[0] if len(hit) == 1 else None


def split_authors872(authors, own, known=()):
    """F872 ('A Ghost Return' by Dan Abnett carried the nine authors of 'Sabbat War' in one name): the joined name becomes the persons the file itself names,
    all of them when it names none. -> new list or None."""
    out, hit = [], False
    for a in authors:
        q = joined_author872(a, known); hit |= bool(q)
        if q: q = [x for x in q if person_key871(x) in {person_key871(o) for o in own}] or q
        out += q or [a]
    return list(dict.fromkeys(out)) if hit else None


def library_authors872(lib_ids):
    """All author names of the libraries (one request each) - the listing cannot tell one joined name from two authors, and reading every book with several
    authors in full were 500 requests per run."""
    out = set()
    for l_ in lib_ids:
        r_ = A.abs_session.get(f"{A.ABS_URL}/api/libraries/{l_}", params={'include': 'filterdata'}, timeout=120).json() or {}
        out |= {str(a.get('name') or '') for a in (r_.get('filterdata') or {}).get('authors') or [] if isinstance(a, dict)}
    return out - {''}


def file_narrator873(names):
    """F873: the narrator the chain wrote into the file's name ('Das Parfum {Hans Korte}.m4b'); a release group ('{NYC.HarDCorE}') is none."""
    hit = {tuple(x.strip() for x in m[1].split(',')) for n in names or [] if (m := re.search(r'\{([^{}]+)\}\.\w{2,4}$', str(n or '')))}
    if len(hit) != 1: return None
    q = list(next(iter(hit)))
    return q if q and all(len(x.split()) > 1 and RE_PERSON871.fullmatch(x) and not re.search(r'(?i)various|unknown|unbekannt|unabridged|abridged|ungek|gekürzt|\b(?:audio\w*|edition|version|retail|h[oö]rbuch|narrators?)\b', x) for x in q) else None


def better_title875(ours, hc, own):
    """F874 / F875: Hardcover's spelling of the same title, None when ours is fine. 'CATCH-22' -> 'Catch-22'; the article Audible leaves out ('Path of Daggers',
    'Poison Jungle') only when the file has it too - Hardcover alone also writes 'The First King Of Shannara'; 'is' -> 'Is' between capitals. own: a function
    -> the file's title."""
    q = lambda x: re.sub(r'\s+', ' ', str(x or '').replace('’', "'").replace('‘', "'")).strip(); art = lambda x: re.findall(r'\b(?:the|an?|der|die|das)\b', x.lower())
    o, h = q(ours), q(hc)
    if not o or not h or o == h or fold(o) != fold(h): return None
    # F1160 ('11-22-63', Audible's spelling; Hardcover, the cover and the book: '11/22/63'): only the sign between digits differs and the book source has the slash
    slash = lambda x: re.sub(r'(?<=\d)[-–—.:_/](?=\d)', '/', x)
    if re.search(r'\d/\d', h) and slash(o) == slash(h): return h
    if o.isupper(): return h if not h.isupper() and h[:1].isupper() and len(re.sub(r'[^A-Za-z]', '', o)) > 4 else None
    if len(art(h)) > len(art(o)):
        f = q(own())
        if fold(f) != fold(h) or art(f) != art(h): return None
        miss = re.match(r'(?:The|An?|Der|Die|Das) ', h)
        if miss and h[miss.end():].lower().split()[:1] == o.lower().split()[:1] and fold(h[miss.end():]) == fold(o) and art(h)[1:] == art(o): return miss[0] + o  # our capitals stay
        return h if h.lower() == f.lower() and len(re.findall(r'\b[A-Z]', h)) >= len(re.findall(r'\b[A-Z]', o)) and not re.search(r'\b(?:Of|The|And|In) ', h[4:]) else None
    if re.search(r'\bis\b', o) and re.sub(r'\bis\b', 'Is', o) == h: return h
    return None


def year_pair_plan877(rows):
    """F877 ('Chrysalis' 1 = 2004, 'Dual Class 3' = 2000, 'Traitor General' = 2012): a year that neither fits the neighbour volumes nor the other edition
    (audiobook <-> e-book), while the other edition's year fits the neighbours. Neighbours on both sides, or 5+ years apart: 'The Rise of the Dragon' is
    really four years younger than its series. rows [(key, audio, title, author, year, [(series, number)])] -> {key: (year, neighbours)}."""
    twin, ser, out = {}, {}, {}; who = lambda r: (fold(r[2]), surname(r[3] or ''))
    good = [r for r in rows if str(r[4] or '').isdigit() and r[3] and fold(r[2])]
    for r in good:
        twin.setdefault((who(r), bool(r[1])), set()).add(int(r[4]))
        for n, q in r[5]:
            if re.fullmatch(r'\d+(?:\.\d+)?', str(q or '')): ser.setdefault(series_key732(n), []).append((float(q), int(r[4]), fold(r[2])))
    for r in good:
        o_ = twin.get((who(r), not r[1])) or set(); y = int(r[4])
        if len(o_) != 1 or abs((t := next(iter(o_))) - y) < 2: continue
        ne = [(q2 > float(q), y2) for n, q in r[5] if re.fullmatch(r'\d+(?:\.\d+)?', str(q or '')) for q2, y2, t2 in ser[series_key732(n)] if 0 < abs(q2 - float(q)) <= 1.5 and t2 != fold(r[2])]
        if len(ne) < 2: continue
        lo, hi = min(v for _, v in ne), max(v for _, v in ne); off = lambda v: max(lo - v, v - hi, 0)
        if hi - lo <= 4 and off(y) >= 2 and off(t) <= 1 and (len({s for s, _ in ne}) == 2 or abs(t - y) >= 5): out[r[0]] = (str(t), sorted({v for _, v in ne}))
    return out


def year_pair_plan892(rows, ev):
    """F892: audiobook and e-book of one book with two years, or one without ('Echsengötter' audiobook 2022 = Audible's release, e-book and Hardcover 2020; 'Musashi'
    e-book empty, audiobook 1935). Read against the known answers 2026-12-22: Hardcover alone errs ('And the Mountains Echoed' 2012 on 40 editions, really 2013), a
    single edition too ('Jade City' 2016) - so only
    - the audiobook's year when Wikidata or the book search gave it and two editions at Hardcover (Wikidata: one) have it -> the e-book;
    - the e-book's year over the audiobook's when that one is only Audible's release year, later, and the e-book has Hardcover's first year with two editions (or the only
      one), in a numbered series; without a series only ten years apart with five editions ('Catch-22'); one year apart only when hardly an edition has the later one;
    - an empty one from the other under the same proofs. rows as in F877, ev(key) -> (Hardcover's edition years, (Wikidata's year, Open Library's), Audible's year,
    (source, year) of the last change). -> {key: (year, why)}
    Review: fewer than five editions do not carry a year against Wikidata or Open Library naming the one that stands there ('Rise of Empire' / 'Theft of Swords' 2011: the first
    volumes' own years stand in Hardcover's entry of the double volume), nor against another year with more than twice as many ('The Sword of Kaigen' 2018: 2, 2019: 16; 'The Maze
    Cutter' 2021: 2, 2022: 8); a release year Wikidata confirms is no mere release year."""
    from collections import Counter
    pair, out = {}, {}
    for r in rows:
        if r[3] and fold(r[2]): pair.setdefault((fold(r[2]), surname(r[3])), ([], []))[0 if r[1] else 1].append(r)
    for h_, e_ in pair.values():
        if len(h_) != 1 or len(e_) != 1: continue
        h, e = h_[0], e_[0]; hy, ey = str(h[4] or ''), str(e[4] or '')
        if hy == ey or hy and not re.fullmatch(r'\d{4}', hy) or ey and not re.fullmatch(r'\d{4}', ey): continue
        eds, ke, _, _ = ev(e[0]); _, kh, aud, last = ev(h[0]); c = Counter(str(y) for y in eds or ()); kn = [{str(x) for x in v if x} for v in zip(ke or ('', ''), kh or ('', ''))]
        ok = lambda y, cur: c[y] >= 5 or not (cur and cur in kn[0] | kn[1] or any(n > 2 * c[y] for n in c.values()))
        first = min((y for y in c if c[y] >= 2), default=next(iter(c)) if len(c) == 1 else None); wiki = last == ('year_wikidata', hy)
        if wiki and ey and ey < hy and c[ey] >= max(10, 5 * c[hy]): continue  # 'Blood Song': 28 editions of 2011 (published by the author first), one of 2012, Wikidata names the publisher's
        if hy and c[hy] and (wiki or c[hy] >= 2 and last == ('book_year', hy) and ok(hy, ey)): out[e[0]] = (hy, 'Wikidata' if wiki else 'book search and Hardcover')
        elif hy and not ey and first == hy and ok(hy, ''): out[e[0]] = (hy, "Hardcover's first year")
        elif ey and not hy and first == ey and ok(ey, ''): out[h[0]] = (ey, "Hardcover's first year")
        elif hy and ey and str(aud) == hy and last[0] not in ('year_wikidata', 'book_year') and last != ('year_pair877', hy) and hy not in kn[0] and ey < hy and first == ey and ok(ey, hy) and (c[hy] < 2 or int(hy) - int(ey) > 1) and (any(re.fullmatch(r'\d+(?:\.\d+)?', str(q or '')) for _, q in h[5]) or int(hy) - int(ey) >= 10 and c[ey] >= 5): out[h[0]] = (ey, "was Audible's release year")
    return out


def year_pair_plan912(rows, ev):
    """F912 (4,612 pairs compared 2026-12-23: 142 with two years): what F892 leaves open, one witness more needed than the two years themselves.
    - The audiobook's year is only the RECORDING's: Audible's release year, no source names it, the e-book is one to three years older and no source says otherwise
      ('Weaponsmith' 2022 / 2021, 'Victor' 2021 / 2020) -> the audiobook takes the e-book's.
    - The e-book's year is only the FILE's (no write of ours), later than the audiobook's, and no Hardcover edition or Open Library has it, while the audiobook's is proven
      (Wikidata, Hardcover with Open Library) or the book search and Hardcover's first two editions agree on it ('The Willows and Beyond' 2011 / 1996) -> the e-book takes
      the audiobook's. Not on one lone edition ('Assault' 2004: another book's entry, really 2021) nor against another year of many editions ('The Romanovs' 2012: 1, 2016: 13). rows, ev as in F892 -> {key: (year, why)}
    Review: ev's optional fifth value {'hc': years of every Hardcover entry with this id, 'wd': Wikidata was asked, 'tr': not an English original}: 'no source names it' counts only when
    they were asked, and a translation's year is not the first publication. The same author and title under another number of the series, or by another person of the same
    surname, is another book; an e-book older than an earlier volume of its series has a wrong file date."""
    from collections import Counter
    pair, out, vol = {}, {}, {}; top = time.gmtime().tm_year; nums = lambda r: {series_key732(n): float(q) for n, q in r[5] if re.fullmatch(r'\d+(?:\.\d+)?', str(q or ''))}
    for r in rows:
        if re.fullmatch(r'\d{4}', str(r[4] or '')):
            for n, q in nums(r).items(): vol.setdefault(n, {})[q] = min(str(r[4]), vol.get(n, {}).get(q, '9999'))  # the older one of both editions
    for r in rows:
        if r[3] and fold(r[2]): pair.setdefault((fold(r[2]), surname(r[3])), ([], []))[0 if r[1] else 1].append(r)
    for h_, e_ in pair.values():
        if len(h_) != 1 or len(e_) != 1: continue
        h, e = h_[0], e_[0]; hy, ey = str(h[4] or ''), str(e[4] or '')
        if hy == ey or not re.fullmatch(r'\d{4}', hy) or not re.fullmatch(r'\d{4}', ey) or int(ey) > top: continue
        nh, ne = nums(h), nums(e)
        if A.name_key(h[3]) != A.name_key(e[3]) or any(nh[n] != ne[n] for n in nh.keys() & ne.keys()): continue
        ce, ke, _, le, *xe = ev(e[0]); ch, kh, aud, lh, *xh = ev(h[0]); xe, xh = (xe or [{}])[0], (xh or [{}])[0]; c = Counter(str(y) for y in ce or ()) | Counter(str(y) for y in ch or ())
        known = {str(x) for x in (*(ke or ()), *(kh or ())) if x}; hc = {str(x) for x in (*xe.get('hc', ()), *xh.get('hc', ())) if x}
        if ey < hy:
            if xh.get('tr') or xe.get('tr') or not (xh.get('wd', True) or xe.get('wd', True)) or any(y > ey for n, q in nh.items() for q2, y in vol[n].items() if q2 < q): continue
            # ('year_pair877', ey): this rule's own year, turned back by a rescan of ABS
            if str(aud) == hy and int(hy) - int(ey) <= 3 and (lh[0] in ('', 'audible_meta') or lh == ('year_pair877', ey)) and not (known | hc | set(c)) - {ey} and (le[0] == '' or le == ('year_hc767', ey)): out[h[0]] = (ey, "the audiobook had the recording's year")
        elif le[0] == '' and not c[ey] and ey not in known | hc and not known - {hy} and not any(n > 2 * c[hy] for y, n in c.items() if y != hy and n > 1):
            if lh == ('year_wikidata', hy) or lh == ('year_hc_ol', hy) or lh == ('book_year', hy) and c[hy] >= 2 and min(c) == hy or hy in known and c[hy] or lh == ('year_pair877', hy) and c[hy] >= 5 and c[hy] == max(c.values()):  # F916: 'Käpt'n Blaubär' 1999, the e-book's file 2015
                out[e[0]] = (hy, "the e-book had its file's year")
    return out


def early_entry898(rows, ev):
    """F898 (300 books read 2026-12-22): Hardcover's year is its earliest edition, often one advance entry a year too early ('City of Miracles' 2016: 1 edition, 2017: 9;
    'The Winter of the Witch' 2018: 1, 2019: 20). An e-book's year that stands on at most two such entries, with five times as many (five or more) in the very next
    year -> that year. Not when another witness has the present one: the audiobook ('The Lords of the North' 2006, British first), Wikidata, Open Library, or a year not
    from Hardcover (none of our writes: the file's own, 'The Mad Ship' 1998). -> {key: (year, why)}
    F916 (measured 2026-12-23 against 208 books Wikidata knows: 196 right with the later year, 6 with the lone early one): audiobooks too, when their year is Hardcover's
    first one ('book_year': 'War Storm' 2017: 1, 2018: 23; 'The Hod King' 2018: 1, 2019: 9) - one lone entry against eight or more, or against five and Open Library's
    year, then up to three years later ('Timeless' 2015: 1, 2018: 6).
    Review: the editions of one book (same title and surname, or same folder: r[6]) are decided together. One that keeps the early year is a witness for all of them ('The Lords
    of the North' 2006), also an e-book's file or a year of yours; a copy of the audiobook's year goes with it. What Wikidata, Open Library or Audible said about one counts for
    all: a recording is not older than its book. ev's optional fifth value {'wd': Wikidata was asked, 'trl': has a translator (the lone entry may be the original), 'own': locked,
    yours or the original's, 'no': years you undid}. A year of this rule that a rescan of ABS turned back is set again."""
    from collections import Counter
    grp, evs, cand, copy_ = {}, {}, {}, set(); year = lambda r: str(r[4] or '')
    ids = lambda r: [(fold(r[2]), surname(r[3]))] * bool(r[3] and fold(r[2])) + [('__folder__', f) for f in r[6:7] if f]
    for r in rows:
        for i in ids(r): grp.setdefault(i, {})[r[0]] = r
    mates = lambda r: {k: m for i in ids(r) for k, m in grp[i].items() if k != r[0]}
    def get(k):
        if k not in evs: e = ev(k); evs[k] = (*e[:4], e[4] if len(e) > 4 else {})
        return evs[k]
    for r in rows:
        k, y = r[0], year(r)
        if not r[3] or not re.fullmatch(r'\d{4}', y): continue
        eds, _, _, last, x = get(k)
        if x.get('own'): continue
        if not r[1] and last in ((TWIN_SOURCE, y), ('year_pair877', y)): copy_.add(k); continue
        if last[0] not in ('book_year' if r[1] else 'year_hc767', 'year_pair877') or last[0] != 'year_pair877' and last[1] != y: continue
        c = Counter(str(e) for e in eds or ())
        if not 1 <= c[y] <= 2 or min(c) < y: continue
        ms = mates(r); all_ = [get(k), *(get(m) for m in ms)]; kn = [{str(v) for v in q if v} for q in zip(*((e[1] or ('', '')) for e in all_))]
        n = str(int(y) + 1); ol = next(iter(kn[1])) if len(kn[1]) == 1 else ''
        if re.fullmatch(r'\d{4}', ol) and int(y) < int(ol) <= int(y) + 3 and c[ol] == max(c.values()): n = ol
        if (r[1] or int(n) - int(y) > 1) and (c[y] != 1 or c[n] < (5 if ol == n else 8)) or c[n] < max(5, 5 * c[y]): continue
        if last[0] == 'year_pair877' and last[1] != n or n in x.get('no', ()) or int(n) > time.gmtime().tm_year or y in kn[0] | kn[1] or any(re.fullmatch(r'\d{4}', str(e[2] or '')) and str(e[2]) < n for e in all_): continue
        if any(e[4].get('trl') for e in all_) or not (x.get('wd', True) or any(get(m)[4].get('wd', True) for m, q in ms.items() if A.name_key(q[3]) == A.name_key(r[3]))): continue
        cand[k] = (n, f"{c[n]} of Hardcover's editions; {y} is an advance entry", y, ms)
    while stay := [k for k, (n, _, y, ms) in cand.items() if any(year(m) == y and q not in copy_ and (q not in cand or cand[q][0] != n) for q, m in ms.items())]:
        for k in stay: del cand[k]
    out = {k: v[:2] for k, v in cand.items()}
    for n, why, y, ms in cand.values(): out.update({q: (n, why) for q, m in ms.items() if q in copy_ and year(m) == y})
    return out


def two_witnesses919(rows, ev):
    """F919 / F920 (whole stock 2026-12-23): years that two sources contradict, and empty ones Hardcover's editions make clear. rows, ev(key) as in F898, ev for every book.
    'wd': Open Library and Hardcover against Wikidata (year_source.contradicted919: 'Stalingrad' 1999 -> 1998, 'Magic's Price', 'Mortalis').
    'gap': no edition has the present year, it lies five or more after Hardcover's first year with two editions, and Wikidata knows nothing ('The Early Cases of Hercule Poirot'
        2010 -> 1974, 'Merle. Das Steinerne Licht' 2011 -> 2002). A smaller gap is mostly Hardcover's advance entry ('The Secret Garden' 1910, really 1911); not against any later
        year with more than twice as many ('The Book of Lost Tales, Part II' 1983: 5, 1984: 14; 'Dune Messiah' 1965: 2, 1969: 58).
    'file' (F1264): an e-book's year that no step ever wrote or checked, at none of its editions here (it came with the file, mostly a reprint's), with at most a fifth as many editions as Hardcover's first one: that one stands when more
        than half of the dated editions have it ('Das Herz eines Zwerges' 2021 -> 2018: 2 of 3), when it is the most frequent of five or more ('Tom Sawyer als Detektiv' 2009: 3, 1896: 19 of 59), or
        when the imprint of the file (its text is the book's) calls it the first edition ('Das Lächeln der Fortuna' 1999 -> 1997). Against the books Wikidata knows: 71 of 77 / 1,113 of 1,141 / 216 of 219. One lone edition and
        fitting neighbours in the series are right in 25 of 67 only: 'The Willows at Christmas' and 'Merle. Das Gläserne Wort' stay.
    'lone': one lone first edition three or more years before the year most editions have (four or more), and the other edition of the book here has that one
        ('The Year of the Locust' 2018 -> 2023).
    'empty': the most frequent year with five or more editions and at most an eighth of that before it ('The Case-Book of Sherlock Holmes' 1847: 1, 1927: 59; 'The Fragile Threads
        of Power' 2022: 2, 2023: 17), else the first year with three when no later one has more than twice as many. Two editions only with Open Library.
    F1303: 'file' also when Wikidata names the same first year; an Open Library year after the file's own does not stand against it.
    Review (measured against 2,057 books Wikidata knows): where Open Library names another year, Hardcover's first one was wrong 14 times of 14 and the most frequent one 26 of 60
    ('Sapiens': 15 editions of 1967; 'Day' stays 2006) -> left alone. Two first editions are right in 34 of 46, three in 64 of 65. A box set / collection has the volumes' years in
    its entry. 'lone': a book first published by its author, then by a house together with the audiobook, looks the same - so Open Library, or an audiobook's year that is neither
    Audible's release nor Hardcover's again. The caller asks Wikidata and Open Library where they were not asked, and who translated it ('The Samurai and the Prisoner').
    Both editions of a book move together; one with the same year that is locked or yours, or one with a third year, keeps the others where they are. -> {key: (year, why, kind)}"""
    from collections import Counter
    grp, out, copies = {}, {}, {}; year = lambda r: str(r[4] or '').strip(); top = time.gmtime().tm_year
    for r in rows:
        if r[3] and fold(r[2]): grp.setdefault((fold(r[2]), A.name_key(r[3])), []).append(r)
    for g in grp.values():
        evs = {r[0]: ev(r[0]) for r in g}; auds = {int(e[2]) for e in evs.values() if re.fullmatch(r'\d{4}', str(e[2] or ''))}
        known = {int(z) for e in evs.values() for z in (*(e[0] or ()), *((e[4].get('eds') or {}).get('all') or ())) if str(z).isdigit()}  # every Hardcover entry of the book
        for r in g:
            k, y = r[0], year(r); eds, _, _, _, x = evs[k]; ms = [m for m in g if m[0] != k]; theirs = {year(m) for m in ms} - {'', y}
            if y and not re.fullmatch(r'\d{4}', y) or x.get('own') or any(evs[m[0]][4].get('own') and year(m) == y for m in ms): continue
            c = Counter(int(e) for e in eds or () if str(e).isdigit() and 1400 < int(e) <= top)
            if not c: continue
            lo, n = min(c), max(c.values()); best = next(iter(b)) if len(b := {z for z in c if c[z] == n}) == 1 else 0; first = max([v for z, v in c.items() if z > lo] or [0]) <= 2 * c[lo]; t = 0
            wd = {str(v) for q in g for v in evs[q[0]][1][:1] if v}; ol = {int(v) for q in g for v in evs[q[0]][1][1:2] if str(v or '').isdigit()}
            filed = evs[k][3] == ('', '') and not r[1] and y  # F1303: Wikidata names the same first year: it confirms the 'file' rule ('Das Lächeln der Fortuna' stayed 1999 once Wikidata's 1997 was known)
            if wd and not (filed and wd == {str(lo)} and int(y) > lo):
                if wd == {y} and len(ol) == 1 and int(y) not in known | auds and not theirs - {str(min(ol))} and (t := A.YS.contradicted919(int(y), x.get('eds'), min(ol)) or 0): kind, why = 'wd', f"Open Library and {c[t]} of Hardcover's editions, none of {y}"
            elif RE_OMNI759.search(str(r[2])) or any(re.search(r'\d\s*[-–&,]\s*\d', str(q or '')) for _, q in r[5]): continue
            elif not y:
                if best and n >= 5 and sum(v for z, v in c.items() if z < best) * 8 <= n: t = best
                elif first and (c[lo] >= 3 or c[lo] == 2 and ol == {lo}): t = lo
                if theirs - {str(t)} or any(a < t for a in auds): t = 0  # recorded before: it was out
                kind, why = 'empty', f"{c[t]} of Hardcover's editions"
            elif int(y) not in known and int(y) - lo >= 5 and c[lo] >= 2 and first:
                if not theirs - {str(lo)} and not any(a < lo for a in auds): t, kind, why = lo, 'gap', f"Hardcover's first editions; none is of {y}"
            elif evs[k][3] == ('', '') and not r[1] and not any(year(m) == y and evs[m[0]][3] != ('', '') for m in ms) and int(y) - lo >= 2 and (c[int(y)] or int(y) not in known) and 5 * c[int(y)] <= c[lo] and not theirs - {str(lo)} and not any(a < lo for a in auds) and (
                    int(y) - lo >= 3 and c[lo] >= 2 and 2 * c[lo] > sum(c.values()) or lo == best and n >= 5 or min(x.get('print') or [0]) == lo): t, kind, why = lo, 'file', f"Hardcover's first year; {y} is only the file's"
            elif int(y) == lo and c[lo] == 1 and n >= 4 and best - lo >= 3 and theirs == {str(best)} and not x.get('trl') and not any(a < best for a in auds):
                sure = lambda m: evs[m[0]][4].get('own') or m[1] and auds - {best} and evs[m[0]][3] != ('', '') and evs[m[0]][3][1] != str(best)  # a year none of our steps wrote
                if ol == {best} or any(sure(m) for m in ms if year(m) == str(best)): t, kind, why = best, 'lone', f"{n} of Hardcover's editions and the other edition here; {y} is one lone entry"
            ol_ = (set() if wd == {str(t)} else {v for v in ol if v <= int(y)}) if t and kind == 'file' else ol  # F1303: a later year than the file's own is another reprint ('Tom Sawyer als Detektiv' 2009, Open Library 2016)
            if not t or kind != 'wd' and ol_ - {t} or str(t) in x.get('no', ()): continue
            out[k] = (str(t), why, kind)
            if kind in ('wd', 'gap', 'file'): copies.update({m[0]: out[k] for m in ms if year(m) == y})  # its Hardcover entry may have no years of its own
    return {**{k: v for k, v in copies.items() if v[0] not in ev(k)[4].get('no', ())}, **out}


def copyright1374(yr):
    """F1374: the one year of the author's own copyright on the imprint - 0 for a translation, an anthology, an original, 'first published', a renewal or several years. -> (year, year of any copyright)"""
    yr = yr or {}
    if any(yr.get(q) for q in 'xotfn'): return 0, 0
    one = lambda q: int(yr[q][0]) if len(yr.get(q) or ()) == 1 else 0
    return one('c'), one('c') or (0 if yr.get('c') else one('p'))


RE_DRAMA1580 = re.compile(r'(?i)\baudio(?:book)? original\b|\boriginal audio ?drama\b')
RE_NOT_THIS1580 = re.compile(r"(?i)\b(?:(?:authors?|creators?|writers?|narrators?|director|stars?|fans|listeners) (?:of|behind)|(?:sequel|prequel|companion|follow-?up) to|also (?:by|available))\b[^.!?]*")   # another work: 'from the author of the audio original X'
RE_NOVEL1580 = re.compile(r"(?i)\bnoveli[sz](?:ation|ed)\b|\babridged\b|\b(?:adapted|adaptation|based|dramati[sz](?:ed|ation))\b[^.!?]{0,60}\bnovels?\b")   # a novel made of the drama is another text; a drama made of a novel was a book before


def drama1580(text):
    """F1580: does the description call THIS work an original audio drama? -> True / False; None = it names a novel of it or before it (then never, whatever the other edition says)"""
    t = re.sub(r'(?:<[^>]*>|\s)+', ' ', str(text or ''))
    return None if RE_NOVEL1580.search(t) else bool(RE_DRAMA1580.search(RE_NOT_THIS1580.sub(' ', t)))


def drama_plan1580(rows, ev, stay=None):
    """F1580 ('Tempest Breaker', 'Doctor Aphra', 'Tempest Runner'): an original audio drama comes out as a recording, its script as a book a year later. The one case in which the first publication as a BOOK is later than
    the recording: 'no year after Audible's date' (F1107, F1404, F1573) had left the recording's year, and F827 had taken the right one of the e-book's file away (2021 -> 2020, 2022 -> 2021).
    Needed: one of both texts calls it an audio(book) original and a cast reads it (five or more, or 'Full Cast'), not just many readers ('The Testaments') or one ('Blood and Smoke'); the only copyright year of
    the script's own imprint is one or two years after the recording; a second source names that year (Wikidata, Open Library or an edition at Hardcover); no source has another year than these two. Wikidata
    was asked. ev as in year_pair_plan960 + 'cast', 'drama'. -> {key: (year, why, the years weighed and refused)}; stay as there. 'Dooku: Jedi Lost', 'The Battle of Jedha': script and recording of one year, nothing to do."""
    from collections import Counter
    pair, out = {}, {}; int_ = lambda v: int(v) if re.fullmatch(r'\d{4}', str(v or '')) else 0
    for r in rows:
        if r[3] and fold(r[2]): pair.setdefault((fold(r[2]), A.name_key(r[3])), ([], []))[0 if r[1] else 1].append(r)
    for h_, e_ in pair.values():
        if len(h_) != 1 or len(e_) != 1 or not int_(h_[0][4]) or not int_(e_[0][4]): continue
        (hk, hy), (ek, ey) = ((r[0], int_(r[4])) for r in (h_[0], e_[0])); nh, ne = ({series_key732(n): str(q) for n, q in r[5] if q} for r in (h_[0], e_[0]))
        if any(nh[n] != ne[n] for n in nh.keys() & ne.keys()): continue   # two volumes of one name
        H = ev(hk); aud = int_(H.get('aud'))
        if not aud or not H.get('cast'): continue
        E_ = ev(ek); y = copyright1374(E_.get('page'))[1]
        if not aud < y <= min(aud + 2, time.gmtime().tm_year) or {hy, ey} - {aud, y} or not (H.get('drama') or E_.get('drama')) or None in (H.get('drama', 0), E_.get('drama', 0)) or not any(x.get('wd_asked') for x in (H, E_)): continue
        c = Counter(int_(v) for x in (H, E_) for v in x.get('ey') or ()); wd, ol = ({v for x in (H, E_) if (v := int_(x.get(f)))} for f in ('wd', 'ol')); hc = {int_(v) for x in (H, E_) for v in x.get('hc', ())} - {0}
        if (wd | ol) - {y} or not (y in wd | ol or c[y]) or any(v < aud for v in (*c, *hc)): continue
        if any(x.get('own') and cur != y for x, cur in ((H, hy), (E_, ey))) or any(str(y) in x.get('no', ()) for x in (H, E_)): continue
        said = 'Wikidata' if wd else 'Open Library' if ol else "Hardcover's edition"; no = sorted({str(v) for v in (aud, *c, *hc) if v and v != y})
        for k, cur, mate in ((hk, hy, ek), (ek, ey, hk)):
            if cur != y: out[k] = (str(y), f"the script of this audio drama as a book: its imprint and {said}; {aud} is the recording", no)
            elif stay is not None and {hy, ey} != {y} and not ev(k).get('own'): stay[k] = (mate, str(y), False, no)
    return out


def year_pair_plan960(rows, ev, stay=None):
    """F960-F970 (90 books with an audiobook and an e-book of two years read one by one 2026-12-23; each proof counted against the 2,052 books whose first year Wikidata states):
    what the plans before leave open. ev(key) -> {'ey': Hardcover's edition years, 'hc': Hardcover's own years, 'wd': the year Wikidata STATES (not its description's), 'ol', 'aud':
    Audible's release, 'last': (source, year), 'file': a function -> the e-book's year before our first write, 'hid', 'lang', 'tr': translated, 'own': locked / yours, 'mine': set by you, 'no': undone,
    'veto': year -> veto840's answer}. -> {key: (year, why, True when Wikidata is already heard, the years weighed and refused)}. Every other pair stays as it is.
    F960 the e-book's step compared Wikidata's earlier year (the short story, the first instalment) with Hardcover's editions and knew that nobody translated it, the audiobook's did
         not know ('Spinning Silver' 2016 -> 2018, 'The Gunslinger' 1978 -> 1982, 'Exhalation' 2008 -> 2019).
    F961 Wikidata's stated year: Open Library has it too (17 books against Hardcover's main year, 17 right: 'And the Mountains Echoed' 2013, 'The Better Angels of Our Nature' 2011),
         or the e-book's is a later one of one or two editions ('Sovereign' 2008 -> 2006). Not one description's year ('Der nasse Fisch'). The audiobook's gives way only when
         Hardcover's main year is the same and no edition has it ('Der Augensammler' 2009 -> 2010).
    F962 the audiobook's year: no edition has it, five or more and Open Library have the e-book's (8 of 8: 'Chaos' 1986 -> 1987); or no source names it at all ('Five Ways to Forgiveness'
         1989 -> 2017); or it is the recording's / the file's and the e-book's is Hardcover's main one ('The Book of Lost Tales' 2009 -> 1983).
    F963 the audiobook's year is one lone edition's. The e-book's own file and most editions name a later one (125 of 128: 'Awakening' 2021 = the web serial -> 2023), or Open Library and
         four or more (56 of 59: 'Inferno' 2010 -> 2011), or eight or more and the recording's release, even when Open Library repeats the lone one (9 of 10, the tenth was right too:
         'Johannes Cabal the Necromancer' 2008 -> 2009, 'The Romanovs' 2012 -> 2016). Also a lone entry that is all Hardcover has, five or more years before the file's and the
         recording's common year, with nothing at Wikidata and Open Library ('Activation' 2003 -> 2021).
    F964 the e-book's file and Open Library name the same later year and two editions have it (42 of 43: 'Theft of Swords' 2008 = its first volume -> 2011).
    F965 a book is not younger than its recording: the e-book's year is later than Audible's release, which the audiobook has and no source names an earlier one (737 of 750: 'Defiance of the Fall 8' 2023 -> 2022;
         with an earlier edition - 'Sabriel' 1995, recorded 2002, file 2009 - both are wrong and stay).
    F966 the audiobook has only its recording's year; the e-book's file and Hardcover's first year agree on an earlier one ('Dark Imperium' 2021 -> 2017), or Open Library names it.
    F967 the e-book's step took the year of its own file away, which the audiobook has, too: Open Library or Audible with an edition name it ('Livewired' 2014 -> 2020); or the file's year
         is one before the main year of Hardcover, which the recording has ('A Deadly Episode' 2025 -> 2026).
    F968 an empty one: Hardcover's first year in the other edition's entry ('Die Furcht des Weisen 1' 2011), or its file and Hardcover's year ('Hellifax' 2012).
    F969 the year you set at the audiobook goes to its e-book ('Trust').
    F970 the original is here, too: the same Hardcover entry in another language, all copies with Hardcover's first year ('The Naming' 2019 / 2020 = 'Die Ernennung' 2017; 29 of 38
         such books had one year already). The rule for translations: the original's year (all German copies whose original is here have it).
    Review (years known from Wikidata, one side spoiled): F962's 'no source names it' and F966 took the later, right year when Hardcover's main one was an advance entry ('The High Lord' 2003, 'And the
    Mountains Echoed' 2013): three years apart at least / not against Open Library, not on one lone edition ('The Hidden Kingdom'). F965 not on the recording's own lone entry either ('The Road Virus
    Heads North' 1999, recorded 2006), F967 only when an edition has the e-book's year. F968: Wikidata's year only when nobody contradicts it ('Magic's Price', 'Stalingrad'). F970: a first year of one
    lone edition (wrong in 254 of 292) needs a copy whose file or Open Library has it. 'also' holds Wikidata's year, too: your year at the e-book does not flip with it.
    F1374: the author's copyright year with the date of the file; Hardcover's stated year with the imprint; Open Library's year of the recording is no witness."""
    from collections import Counter
    pair, out, ids, evs, seen, top = {}, {}, {}, {}, {}, time.gmtime().tm_year; nums = lambda r: {series_key732(n): float(q) for n, q in r[5] if re.fullmatch(r'\d+(?:\.\d+)?', str(q or ''))}
    def get(k):
        if k not in evs: evs[k] = ev(k)
        return evs[k]
    cnt = lambda *es: __import__('functools').reduce(lambda a, b: a | b, (Counter(int(v) for v in e.get('ey') or () if str(v).isdigit() and 1450 <= int(v) <= top) for e in es))
    int_ = lambda v: int(v) if re.fullmatch(r'\d{4}', str(v or '')) and 1000 < int(v) <= top else 0
    def put(k, y, why, sure=False):
        if y and not get(k).get('own') and str(y) not in get(k).get('no', ()): out[k] = (str(y), why, sure)
    for r in rows:
        if r[3] and fold(r[2]): pair.setdefault((fold(r[2]), surname(r[3])), ([], []))[0 if r[1] else 1].append(r)
        if hid := get(r[0]).get('hid'): ids.setdefault(hid, {}).setdefault(get(r[0]).get('lang') or 'English', []).append(r)
    orig = {}  # F970: Hardcover id -> (language, year) of the original
    for hid, g in ids.items():
        if len(g) < 2: continue
        c = cnt(*(get(r[0]) for rs in g.values() for r in rs)); hit = [(l, int_(rs[0][4])) for l, rs in g.items() if len(rs) > 1 and len({str(r[4]) for r in rs}) == 1 and c and (y := int_(rs[0][4])) == min(c)
                                                                         and (c[y] >= 2 or any(e['last'] in (('', ''), ('year_hc_ol', str(y))) or y in (int_(e.get('ol')), int_(e.get('wd'))) for r in rs for e in [get(r[0])]))]
        if not hit or any(e.get('wd') and e['wd'] != hit[0][1] for rs in g.values() for r in rs for e in [get(r[0])]): continue
        orig[hid] = ({l for l, _ in hit}, hit[0][1])
        for l, rs in g.items():
            for r in rs:
                if int_(r[4]) > hit[0][1]: put(r[0], hit[0][1], f"the first publication, all {hit[0][0]} editions here")
    for h_, e_ in pair.values():
        if len(h_) != 1 or len(e_) != 1 or h_[0][0] in out or e_[0][0] in out: continue
        h, e = h_[0], e_[0]; hk, ek, hy, ey = h[0], e[0], int_(h[4]), int_(e[4]); nh, ne = nums(h), nums(e)
        if hy == ey or h[4] and not hy or e[4] and not ey or A.name_key(h[3]) != A.name_key(e[3]) or any(nh[n] != ne[n] for n in nh.keys() & ne.keys()): continue
        H, E_ = get(hk), get(ek); c = cnt(H, E_); lh, aud, file = H['last'], int_(H.get('aud')), int_(E_['file']()); hc = {int_(v) for x in (H, E_) for v in x.get('hc', ())} - {0}
        wd, ol = ({v for x in (H, E_) if (v := int_(x.get(f)))} for f in ('wd', 'ol')); own_src = lh[0] in ('', 'audible_meta', 'year_pair877')  # no source named it
        most = max(c.values(), default=0); best = next(iter(b)) if len(b := [y for y in c if c[y] == most]) == 1 else 0; main = best if most >= 3 and 2 * most >= sum(c.values()) else 0
        seen[hk] = seen[ek] = {hy, ey, *c, *hc, *ol, *wd}; tr = H.get('tr') or E_.get('tr'); asked = any(x.get('ol_asked') for x in (H, E_))
        if H.get('mine') and hy: put(ek, hy, 'the year you set at the audiobook', True); continue
        if hy and (o := orig.get(H.get('hid'))) and o[0] - {H.get('lang') or 'English'} and o[1] == hy and (not ey or ey > hy): put(ek, hy, f"the first publication, the {'/'.join(sorted(o[0] - {H.get('lang') or 'English'}))} editions here"); continue
        # F1374 ('Way to the North', 'The Chosen': recorded a year after the book; 'Moonfall', 'BuyMort: Bull Market Mayhem': Hardcover's editions are those of the recording's year). One year on the copyright line is not
        # enough (a book of January carries the year before) - but with the date the publisher gave the file it is: 71 of 71 books recorded a year later, 197 of 204 recorded later still; without the file's date 31 of 77
        cp, cp2 = copyright1374(E_.get('page')); wa_ = any(x.get('wd_asked') for x in (H, E_)); late_ = max(hy, ey)
        # review: an edition of the later year beside the recording's own ({2024: 2}, none of 2023) says a book of January that was made ready in December - open
        if cp and cp == min(hy, ey) == file and late_ == aud and late_ - cp <= 3 and wa_ and not tr and wd <= {cp} and not any(y < cp for y in (*c, *ol, *hc)) and (c[cp] or cp in ol | hc or sum(c.values()) <= 1):
            put(hk if hy == aud else ek, cp, f"copyright and date of the e-book's file; {late_} is the recording's year"); continue
        # 'Dungeon Desolation' 2018: Hardcover states the year itself although no edition there has it, and the page has it, too ('Dungeon Calamity', 40 light novels: the same shape, all right)
        if hy and ey > hy and cp2 == hy and hc == {hy} and c and min(c) > hy and wa_ and not tr and wd <= {hy} and ol <= {hy} and (not aud or aud >= hy):
            put(ek, hy, "Hardcover's own year and the copyright line"); continue
        if not hy or not ey:
            k, y, x = (ek, hy, H) if hy else (hk, ey, E_)
            if wd == {y} and ol <= {y} and not x['veto'](y): put(k, y, 'Wikidata', True)
            if wd or tr or not c or ol - {y}: continue
            if min(c) == y and c[y] >= 3 and 2 * c[y] >= most: put(k, y, "Hardcover's first year")
            elif x['last'][0] == '' and hc == {y} and c[y] and c[y] == most and aud > y: put(k, y, "its own file's year and Hardcover's")
            continue
        if E_['last'] == ('year_hc_ed840', str(ey)) and hy in wd and H['veto'](hy) == ey: put(hk, ey, f"{c[ey]} of Hardcover's editions; no edition is of Wikidata's {hy}", True); continue
        if hy in wd:
            if hy in ol or ey > hy and c[ey] < 3 and most < 3: put(ek, hy, 'Wikidata and Open Library' if hy in ol else f"Wikidata; {ey} is a later edition", True)
            continue
        if wd:
            if wd == {ey} and main == ey and not c[hy] and own_src and hy not in ol: put(hk, ey, "Wikidata and most of Hardcover's editions", True)
            continue
        # review of 'The Lords of the North' 2006: 1, 2007: 17 (British first, 2006 is right) and 'Sapiens' (15 editions of 1967): not before Wikidata was asked
        if not any(x.get('wd_asked') for x in (H, E_)): continue
        if hy not in ol and not c[hy] and ey == main and c[ey] >= 5 and ol == {ey}: put(hk, ey, f"Open Library and {c[ey]} of Hardcover's editions; none is of {hy}"); continue
        if abs(hy - ey) >= 3 and ol <= {ey} and hy not in hc and not c[hy] and hy != aud and hc == {ey} and ey == best == min(c) and c[ey] >= 3: put(hk, ey, f"no source names {hy}; Hardcover's first editions"); continue
        if asked and own_src and ol <= {ey} and hy - ey >= 2 and ey == main and c[ey] >= 5 * max(1, c[hy]): put(hk, ey, f"{c[ey]} of Hardcover's editions; {hy} is the recording's or the file's year"); continue
        if tr: continue
        if hy < ey and lh[0] in ('book_year', 'year_hc_ol', 'year_pair877'):
            if c and hy == min(c) and best > hy and (not aud or best <= aud):
                lone = c[hy] == 1
                if best == ey and hy not in ol and (file == ey and most >= (2 if lone else 10) and c[hy] <= 2 or lone and ol == {ey} and most >= 4): put(hk, ey, f"{most} of Hardcover's editions and {'the file of the e-book' if file == ey else 'Open Library'}; {hy} is an early entry"); continue
                if lone and most >= 8 and aud == best and ol <= {hy, best}:
                    for k, y in ((hk, hy), (ek, ey)):
                        if y != best: put(k, best, f"{most} of Hardcover's editions and Audible's release; {hy} is one lone entry")
                    continue
            if dict(c) == {hy: 1} and file == ey == aud and ey - hy >= 5 and not ol and asked: put(hk, ey, f"the e-book's file and the recording; {hy} is all Hardcover has"); continue
            if ol == {ey} == {file} and c[ey] >= 2 and (not aud or ey <= aud): put(hk, ey, f"Open Library, the e-book's file and {c[ey]} editions"); continue
        if aud == hy < ey and (min(c) == hy and (sum(c.values()) > 1 or ey - hy == 1) if c else not hc and ey - hy == 1) and all(y >= hy for y in ol): put(ek, hy, 'the recording came out then'); continue
        if aud == hy and own_src and hy > ey and ol == {hy} and not c[hy] and c[ey] >= 2 and min(c) == ey == file: ol = set()  # F1374 ('Teresa' 2020 / 2021): Open Library's year is the recording's, no witness of its own; 19 e-books have file and two editions of one year and a later one there ('The Girl in the Tower' 2017 / 2018)
        if own_src and ey < hy and hy - ey <= 6:
            if file == ey and ey in hc and hy not in ol and (not c or min(c) == ey and c[ey] == most and sum(c.values()) > 1 and ol <= {ey}):
                if c[hy] > 1 and hy - ey == 1 and not asked: continue  # 'Horns' 2009: 16 advance entries, 2010: 8, 2010 is right - first Open Library has to be asked (year_backfill690)
                put(hk, ey, "the e-book's file and Hardcover's first year; the audiobook had the recording's"); continue
            if aud == hy and hy - ey <= 3 and ol == {ey} and (not c or min(c) >= hy): put(hk, ey, "Open Library; the audiobook had the recording's year"); continue
        if file == hy and E_['last'][0] in ('year_hc767', 'year_pair877') and (hy in ol and sum(c.values()) == 1 or aud == hy and 0 < hy - ey <= 6 and 2 * c[hy] >= c[ey] > 0): put(ek, hy, f"its own file, the audiobook and {'Open Library' if hy in ol else 'its release'}")
        elif ey == file == hy - 1 and not c[ey] and ey not in ol | hc and hy == main == aud: put(ek, hy, f"most of Hardcover's editions and the recording; {ey} was its file's year")
    also = lambda k, y: sorted(str(z) for z in seen.get(k, ()) if z and str(z) != y)
    if stay is not None:  # the edition that has the right year already: {key: (its mate, year, sure, also)}
        for h_, e_ in pair.values():
            for a, b in ((h_, e_), (e_, h_)):
                if len(a) == len(b) == 1 and a[0][0] in out and a[0][0] in seen and b[0][0] not in out and str(b[0][4]) == out[a[0][0]][0] and not get(b[0][0]).get('own'): stay[b[0][0]] = (a[0][0], str(b[0][4]), out[a[0][0]][2], also(b[0][0], str(b[0][4])))
    return {k: (*v, also(k, v[0])) for k, v in out.items()}


_ASKED1230 = {'s': None}  # the state of the running e-book task


def asked1230(iid, key):
    """F1230: the e-book's own steps have run and Hardcover answered (also: it does not know the book). Without a running task: yes (an empty state: no book has been asked)."""
    d = _ASKED1230['s']
    if d is None: return True
    s = d.get(iid) or {}; return bool(s.get('t') and (s.get('hv') or (A.HC_CACHE.get(key) or {}).get('id')) and not s.get('yp') and not s.get('mm'))  # no 'hv': reopened (F922) or seeded, not asked yet


def imprint_plan1107(books, kept, content):
    """F1107: the years the imprints decide (year_imprint.settle) -> {key: {'y', 't', 'e': the e-book's key, 'why'}}, for the e-book and its audiobook together. books = the listings, kept = the state of the
    last run, content = ebook_content.json's books. Only stored answers. Nothing of a book with a wrong or unclear text, a collection, an own year (yours, a lock, the original's F851, undone) at either edition,
    or two e-books that say different things. A year this rule wrote is no witness for itself: the one it replaced counts ('bad', else the journal's old value). While a changed file waits
    to be read its decision stays. F1230: {'y': '', 'open': year, 'top': year} = a year only the imprint had, and the sources say otherwise by now; no source writes a year after 'top'."""
    import year_imprint as YI; from abs_series import expand_locks
    md = lambda it: (it.get('media') or {}).get('metadata') or {}; who = lambda m: (fold(m.get('title')), surname((author_list732(m.get('authorName')) or [''])[0])); fo, by, out, said = {}, {}, {}, {}
    for l_, it in books:
        if (it.get('media') or {}).get('duration'):
            if f_ := folder_key739(it.get('path')): fo.setdefault(f_, []).append((l_, it))
            by.setdefault(who(md(it)), []).append((l_, it))
    at = {f"{l_}_{it['id']}": (l_, it) for l_, it in books}; same = lambda e, m: bool(e) and e.get('t') == A.YO.fold(m.get('title'))
    out.update({q: e for q, e in kept.items() if e.get('own') and q in at and same(e, md(at[q][1])) and str(md(at[q][1]).get('publishedYear') or '').strip() == e['own']})
    def look(l_, it):
        k, m = f"{l_}_{it['id']}", md(it); cur = str(m.get('publishedYear') or '').strip(); j = A.journal_last(k, 'publishedYear') or {}; src, new, old = (str(j.get(x) or '').strip() for x in ('source', 'new', 'old')); e = kept.get(k) or {}
        ours = str(e.get('y') or (new if src == YI.SOURCE else ''))
        own = {'lock_all', 'lock_year', 'lock_publishedYear', 'lock_metadata'} & expand_locks({t.strip() for t in it['media'].get('tags') or [] if isinstance(t, str)}) or 'publishedYear' in (A.MANUAL_FIELDS.get(k) or {}) \
            or A.user_year666(k, cur, False) or src.startswith(('manual', 'applied:', 'review')) and new == cur or A.origin_year851(k, m.get('title'), cur) or src == YI.SOURCE and new == ours and cur not in ('', ours, old)
        # decided before and another year now that none of our steps wrote and that did not stand there before: yours, kept as 'own' (also where the rule had nothing to write)
        yours = cur if same(e, m) and cur and (e.get('own') == cur or e.get('y') and cur not in (e['y'], e.get('bad'), new, old)) else ''
        was = e.get('bad') if 'bad' in e else old if src == YI.SOURCE and new == cur else cur
        h, q = A.hc_facts(k), A.YS.vol840(A.YS.cached(k)); x = A.eds840(k, m.get('title'), m.get('genres'), m.get('language')) or {}
        if yours: out[k] = {'y': '', 't': A.YO.fold(m.get('title')), 'own': cur}
        asked = 'wd' in q and len(q['wd'] or ()) == len(A.YS.cached(k).get('wd') or ())   # review: an entry whose labels are not known yet (vol840) is no 'knows nothing'
        gone = same(e, m) and bool(e.get('gone')) or src == 'year_wikidata' and new == cur and asked and not A.YS.wd_year(q['wd'])[0]
        return {'asked': asked, 'gone': gone, 'x': x, 'q': q, 'src': src, 'k': k, 'm': m, 'now': cur, 'own': bool(own or yours), 'cur': was if ours and cur == ours else cur, 'wd': A.YS.wd_year(q.get('wd'))[0], 'ol': (q.get('ol') or {}).get('y'), 'hc': h.get('y'), 'ey': x.get('ey') or h.get('ey') or [], 'rev': any(YI.RE_REVISED1241.search(str(t or '')) for t in (m.get('title'), m.get('subtitle'), h.get('t'), h.get('slug'), (q.get('ol') or {}).get('t'))),
                'aud': [*(((A.RESULTS.get(k) or {}).get('compare') or {}).get('Jahr') or ()), '', ''][1]}
    vols = {}  # review of F1270: the years of the original the pages of one translated series name, YI.repeated1270
    def volume(m): return [((surname((author_list732(m.get('authorName')) or [''])[0]), series_key732(n)), float(q)) for n, q in A.split_series_name(m.get('seriesName') or '') if re.fullmatch(r'\d+(?:\.\d+)?', str(q or ''))]
    for l_, it in books:
        c = content.get(f"{l_}_{it['id']}") or {}
        if (c.get('yr') or {}).get('t') and c.get('v') == 'right' and (a_ := YI.answer(c['yr'])) and a_[1] == 'first':
            for s, q in volume(md(it)): vols.setdefault(s, {})[q] = a_[0]
    def repeated(k, m): return bool(((content.get(k) or {}).get('yr') or {}).get('t')) and any(s in vols and YI.repeated1270(vols[s]) and q > min(vols[s]) for s, q in volume(m))
    for l_, it in books:
        k, m = f"{l_}_{it['id']}", md(it)
        if (it.get('media') or {}).get('duration') or l_ in A.LIBRARY_IDS: continue
        c = content.get(k) or {}
        if c.get('yv') != YI.VERSION and (kept.get(k, {}).get('y') or kept.get(k, {}).get('open')):  # not for another title, nor against a year that is yours by now
            old_ = {q: e for q, e in kept.items() if e.get('e') == k and q in at}
            if all(same(e, md(at[q][1])) for q, e in old_.items()) and not any([look(*at[q])['own'] for q in old_]): out.update(old_)
            continue
        if not c.get('yr') or c.get('v') != 'right' or repeated(k, m): continue
        tw = fo.get(folder_key739(it.get('path'))) or by.get(who(m)) or []; tw = [t for t in tw if who(md(t[1]))[1] == who(m)[1] or who(md(t[1]))[0] == who(m)[0]]
        if len(tw) > 1: continue
        E_ = [look(l_, it), *(look(*t) for t in tw)]; num = [str(q or '') for x in E_ for _, q in A.split_series_name(x['m'].get('seriesName') or '')]
        if any(x['own'] for x in E_): said.setdefault(E_[-1]['k'], []).append((None, [])); continue
        yr_ = lambda f: [int(x[f]) for x in E_ if re.fullmatch(r'\d{4}', str(x[f] or ''))]
        ey_ = max((x['ey'] for x in E_), key=len)
        r = YI.settle(c['yr'], [int(x['cur']) if re.fullmatch(r'\d{4}', x['cur'] or '') else 0 for x in E_], yr_('wd'), yr_('ol'), yr_('hc'), ey_, min(yr_('aud'), default=0),
                      any(RE_OMNI759.search(str(x['m'].get('title') or '')) or '/' in str(x['m'].get('title') or '') for x in E_) or any(re.search(r'\d\s*[-–&,]\s*\d', q) for q in num), any(x['rev'] for x in E_),
                      asked=any(x['asked'] for x in E_), novelized=any(YI.RE_NOVELIZED1270.search(str(x['m'].get('description') or '')) for x in E_))
        if r and any(y < r[0] for y in yr_('hc')) and YI.foreign1648(c['yr'], r, lang_of(m.get('language')), 'other', yr_('hc'), ey_) \
                and YI.foreign1648(c['yr'], r, lang_of(m.get('language')), lang_of(A.YS.author_lang723((author_list732(m.get('authorName')) or [''])[0], live=A.YS.budget_left() > 0) or ''), yr_('hc'), ey_): r = None  # his language is only asked for when it decides
        if r and any(str(r[0]) in A._UNDONE_VAL.get((x['k'], 'publishedYear'), ()) for x in E_): r = None
        if not any(x['cur'] for x in E_):  # F1230: only the imprint has a year
            S_ = {*yr_('wd'), *yr_('ol'), *yr_('hc'), *(int(v) for v in ey_ if str(v).isdigit() and 1450 <= int(v) <= time.gmtime().tm_year)}
            if r and not S_ and not asked1230(it['id'], k) and not YI.early1230(c['yr']) and not any(x['now'] == str(r[0]) for x in E_): r = None  # the next pass, behind the book's own steps, decides; a year that stands keeps its decision
            if not r: out.update({x['k']: {'y': '', 't': A.YO.fold(x['m'].get('title')), 'e': k, 'open': x['now'], 'top': t_} for x in E_ if x['now'] and (t_ := YI.again1230(c['yr'], x['now'], S_))})
        said.setdefault(E_[-1]['k'], []).append((r, [{'k': x['k'], 'y': str(r[0]), 't': A.YO.fold(x['m'].get('title')), 'e': k, 'why': r[1]} for x in E_] if r else []))
    for v in said.values():
        if len({r and r[0] for r, _ in v}) == 1: out.update({x.pop('k'): x for _, xs in v for x in xs})
    import year_order as YR
    def stays(k, e):  # a neighbour volume that left the library or a lost answer takes no decision back, only Wikidata, another title or year
        x = look(*at[k]) if k in at and e.get('ord') == YR.VERSION and k not in out and same(e, md(at[k][1])) else None
        return x and x['now'] == e['y'] and not x['own'] and not x['wd']
    try: out.update(order_plan1270(books, out, {k: {**c, 'yr': None} if k in at and repeated(k, md(at[k][1])) else c for k, c in content.items()} if any(map(YI.repeated1270, vols.values())) else content, look, lambda it: fo.get(folder_key739(it.get('path'))) or by.get(who(md(it))) or []))
    except Exception as e: logging.warning(f"   📅 Years against the order of their series: failed ({type(e).__name__}: {e})")
    out.update({k: e for k, e in kept.items() if stays(k, e)})
    return out


def order_plan1270(books, done, content, look, mates):
    """F1270 / F1271: the rows of year_order.plan from the stored answers -> decisions in the shape of imprint_plan1107 ('ord': decided here), one per edition, only for books that rule did not decide ('done').
    look = the evidence of one edition (imprint_plan1107), mates = the audiobooks that belong to an e-book. A book without a year that Wikidata was never asked about is asked here (within the budget of the run):
    'The Exiled Earthborn' waited for its next turn in the e-book task. The audiobook's and the e-book's year are decided together."""
    import year_order as YR
    md = lambda it: (it.get('media') or {}).get('metadata') or {}; num = lambda v: [int(v)] if re.fullmatch(r'\d{4}', str(v or '')) and int(v) > 1000 else []; used, rows, keys = set(), [], []
    left = lambda: A.YS.budget_left() > 0
    def row(E_, page, sure, fixed):
        m0 = E_[0]['m']; cur = {y for x in E_ for y in num(x['cur'])}; lang = lang_of(m0.get('language')) or 'english'; ln = any(A.is_light_novel(x['m'].get('genres') or [], publisher=x['m'].get('publisher')) for x in E_)
        ks = [x['k'] for x in E_]; dec = [done[k]['y'] for k in ks if (done.get(k) or {}).get('y')]; origin = any(A.origin_year851(x['k'], x['m'].get('title'), x['cur']) for x in E_); own = any(x['own'] for x in E_)
        fixed = fixed or own or any(k in done and not done[k].get('open') for k in ks)   # F1302: an open year is an empty one, the order may decide it ('The Exiled Earthborn' would have kept 2015)
        if dec: cur = {int(dec[0])}
        if not cur and not fixed and not any({'wd', 'ol'} <= x['q'].keys() for x in E_) and author_list732(m0.get('authorName')):
            q = A.YS.vol840(A.YS.lookup(ks[0], [m0.get('title')], author_list732(m0.get('authorName')), want_ol=True, live=left())[0]); E_[0].update(asked={'wd', 'ol'} <= q.keys(), wd=A.YS.wd_year(q.get('wd'))[0], ol=(q.get('ol') or {}).get('y'), q=q)
        wd, ol, hc = ({y for x in E_ for y in num(x[f])} for f in ('wd', 'ol', 'hc')); ey = max((x['ey'] for x in E_), key=len); aud = min((y for x in E_ for y in num(x['aud'])), default=0)
        weak = not fixed and any(x['asked'] for x in E_) and not wd and (not cur or not cur & {*hc, *(int(v) for v in ey if str(v).isdigit())})
        orig = weak and (lang_of(A.YS.author_lang723((author_list732(m0.get('authorName')) or [''])[0], live=left()) or '') == lang if lang != 'english' else True)
        tr = any(x['x'].get('tr') for x in E_) or any('translat' in str(a).lower() for x in E_ for a in ((A.SOURCE_STATE.get(x['k']) or {}).get('aud') or {}).get('authors_raw') or ()) or lang != 'english' and not orig
        stated = None
        if not cur and not fixed and wd:
            for x in E_:
                y, _, why = A.YS.decide(x['q'].get('wd'), x['hc'], x['q'].get('ol'), aud or None, eds=x['x'])
                if y: stated = (int(y), why); break
        nums = {(series_key732(n), int(float(q))) for x in E_ for n, q in A.split_series_name(x['m'].get('seriesName') or '', lib_series_names732(x['k'].split('_', 1)[0])) if re.fullmatch(r'\d+(?:\.0+)?', str(q or '')) and float(q) > 0}
        if RE_OMNI759.search(str(m0.get('title') or '')) or '/' in str(m0.get('title') or ''): nums = set()
        rows.append({'nums': sorted(nums), 'lang': lang, 'now': cur, 'page': page, 'sure': sure, 'wd': wd, 'ol': ol, 'hc': hc, 'ey': ey, 'aud': aud, 'asked': any(x['asked'] and (cur or {'wd', 'ol'} <= x['q'].keys()) for x in E_), 'ln': ln, 'tr': tr, 'orig': orig, 'stated': stated,
                     'gone': any(x['gone'] for x in E_), 'fixed': fixed, 'known': origin or own or bool(dec)}); keys.append(E_)
    for l_, it in books:
        if md(it) and not (it.get('media') or {}).get('duration') and l_ not in A.LIBRARY_IDS:
            k, m = f"{l_}_{it['id']}", md(it); c = content.get(k) or {}; tw = [t for t in mates(it) if surname((author_list732(md(t[1]).get('authorName')) or [''])[0]) == surname((author_list732(m.get('authorName')) or [''])[0]) or fold(md(t[1]).get('title')) == fold(m.get('title'))]
            twice = any(f"{t[0]}_{t[1]['id']}" in used for t in tw); used.update(f"{t[0]}_{t[1]['id']}" for t in tw)
            row([look(l_, it), *(look(*t) for t in tw)], c.get('yr') if c.get('v') in ('right', 'unclear') else None, c.get('v') == 'right', len(tw) > 1 or twice)
    for l_, it in books:
        if ((it.get('media') or {}).get('duration') or l_ in A.LIBRARY_IDS) and f"{l_}_{it['id']}" not in used: row([look(l_, it)], None, False, False)
    out = {}
    for i, (y, why) in YR.plan(rows).items():
        if any(str(y) in A._UNDONE_VAL.get((x['k'], 'publishedYear'), ()) for x in keys[i]) or any(y > int((done.get(x['k']) or {}).get('top') or 9999) for x in keys[i]): continue   # F1230: nothing later than 'top'
        for x in keys[i]: out[x['k']] = {'y': str(y), 't': A.YO.fold(x['m'].get('title')), 'e': keys[i][0]['k'], 'why': why, 'ord': YR.VERSION, **({'gone': 1} if rows[i]['gone'] else {})}
    return out


def imprint_pass1107(books, dry, st):
    """F1107: writes what imprint_plan1107 decided and keeps it in year_imprint1107.json - also where the right year stands already: no other step moves it (A.imprint_year1107)."""
    import year_imprint as YI
    A.journal_last('', 'publishedYear'); path, by = os.path.join(A.SCRIPT_DIR, YI.FILE), {f"{l_}_{it['id']}": it for l_, it in books}
    kept = dict(A.YEAR_IMPRINT1107) if dry or A.DRY_RUN else A.rw_json(path, track=False) or {}
    plan = imprint_plan1107(books, kept, (A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_content.json'), track=False) or {}).get('books') or {}); new = {}; A.YEAR_IMPRINT1107.clear()  # the gate is shut while the decisions are renewed
    for k, d in plan.items():
        if k not in by: continue
        if not d['y']: new[k] = d; continue  # your year: remembered, not touched
        m = by[k]['media']['metadata']; cur, bad = str(m.get('publishedYear') or '').strip(), {x: kept[k][x] for x in ('bad',) if x in (kept.get(k) or {})}
        if not bad and cur and cur != d['y'] and (j_ := A.journal_last(k, 'publishedYear') or {}).get('source') == YI.SOURCE and str(j_.get('new') or '').strip() == cur: bad = {'bad': str(j_.get('old') or '').strip()}  # F1302: the rule's own 2015 is no witness, it would be back in the next run
        if cur == d['y']: new[k] = {**d, **bad}; continue
        if (kept.get(k) or {}).get('dry') and kept[k]['y'] == d['y']: new[k] = kept[k]; continue  # a dry run planned it at its start
        try:
            f_ = full(by[k]['id']); em = f_['media']['metadata']; old = str(em.get('publishedYear') or '').strip()
            if {'lock_all', 'lock_year', 'lock_publishedYear', 'lock_metadata'} & __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)}) or em.get('title') != m.get('title') or A.user_year666(k, old, False): continue
            if old == d['y'] or dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, em.get('title'), {'publishedYear': d['y']}, em, YI.SOURCE):
                new[k] = {**d, **({} if old == d['y'] else {'bad': old, **({'dry': 1} if dry or A.DRY_RUN else {})}), **bad}
                if old != d['y']: st['year_imprint'] = st.get('year_imprint', 0) + 1; logging.info(f"   📅 '{em.get('title')}': year '{old}' -> '{d['y']}' ({d['why']})")
                if not dry and not A.DRY_RUN: m['publishedYear'] = d['y']
        except Exception as e: logging.warning(f"   📅 '{k}': year of the imprint failed ({type(e).__name__}: {e})")
    if new != kept and not dry and not A.DRY_RUN: A.rw_json(path, new)
    A.YEAR_IMPRINT1107.update(new)


def translated1163(rows, writes):
    """F1163 ('Düsterer Ruhm' 2015 / 2017 = a part of 'The Blood Mirror', 2016): a translation has the year of the original (F723). Hardcover gives both the same number in the same series, the original
    stands here in one or two copies of ONE year that Wikidata or Open Library names too (never the year of a recording alone), and the author writes English (Wikidata, kept) - 'Der Widersacher' of Torsten Weitze is
    the original itself. Of 64 such pairs 62 had the year already. rows [(key, language, author, year, {(series, number)}, {years Wikidata and Open Library say})]; writes(author) -> language. -> {key: (year, why)}"""
    orig, sure, out = {}, set(), {}
    for k, l_, a, y, nums, said in rows:
        if l_ == 'english' and str(y or '').isdigit():
            for p in nums:
                orig.setdefault((surname(a), *p), set()).add(str(y))
                if str(y) in said: sure.add((surname(a), *p))
    for k, l_, a, y, nums, _ in rows:
        if l_ in ('', 'english') or not nums: continue
        ps = [(surname(a), *p) for p in nums if (surname(a), *p) in orig]; ys = set().union(*(orig[p] for p in ps))
        if len(ys) == 1 and sure & set(ps) and str(y or '') not in ys and writes(a) == 'English': out[k] = (next(iter(ys)), 'the year of the original, the same number of the series at Hardcover')
    return out


def year_pair_pass877(books, dry, st):
    try: imprint_pass1107(books, dry, st)  # F1107: first - the plans below leave its books alone
    except Exception as e: logging.warning(f"   📅 Years of the imprints: failed ({type(e).__name__}: {e})")
    A.journal_last('', 'publishedYear'); Q = __import__('abs_series'); path = os.path.join(A.SCRIPT_DIR, 'year_pair877.json'); kept = A.rw_json(path, track=False) or {}; rows, by = [], {}
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it
        if A.is_light_novel(m.get('genres') or [], publisher=m.get('publisher')): continue  # the original's or the translation's year: F851
        rows.append((k, bool((it.get('media') or {}).get('duration')), m.get('title'), (author_list732(m.get('authorName')) or [''])[0], '' if A.imprint_open1230(k, m.get('publishedYear')) else m.get('publishedYear'), A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)), folder_key739(it.get('path'))))
    said_ = {k for k, e in A.YEAR_IMPRINT1107.items() if not e.get('open')}  # F1230
    new = {k: e for k, e in kept.items() if k in by and k not in said_ and str(by[k]['media']['metadata'].get('publishedYear')) == str(e.get('y'))}
    def ev892(k):
        c_, j_ = A.hc_facts(k), A.journal_last(k, 'publishedYear') or {}; v_ = [*(((A.RESULTS.get(k) or {}).get('compare') or {}).get('Jahr') or ()), '', ''][1]
        y_ = A.YS.vol840(A.YS.cached(k)); return c_.get('ey') or [], (A.YS.wd_year(y_.get('wd'))[0], (y_.get('ol') or {}).get('y')), v_, (str(j_.get('source') or ''), str(j_.get('new') or ''))
    read_ = {}; plan, adv = year_pair_plan877(rows), {}; as_ = lambda p_: [(*r[:4], p_[r[0]][0], *r[5:]) if r[0] in p_ else r for r in rows]  # the rows as a plan leaves them: never both editions at once (they would swap)
    locked_ = lambda i_: {'lock_all', 'lock_year', 'lock_publishedYear', 'lock_metadata'} & Q.expand_locks({x.strip() for x in i_['media'].get('tags') or [] if isinstance(x, str)})
    def ev898(k):  # the audiobook's own Hardcover answer has no edition years: those of another entry of the same book (eds840)
        m_ = by[k]['media']['metadata']; _, *rest = ev892(k); y_ = str(m_.get('publishedYear') or ''); s_ = (A.SOURCE_STATE.get(k) or {}).get('aud') or {}
        x_ = {'wd': A.YS.cached(k).get('wd') is not None, 'trl': any('translat' in str(a_).lower() for a_ in s_.get('authors_raw') or ())}
        if rest[2][0] not in ('book_year', 'year_hc767', 'year_pair877', TWIN_SOURCE): return [], *rest, x_  # never moved: a witness only
        e_ = A.eds840(k, m_.get('title'), m_.get('genres'), m_.get('language')) or {}
        own_ = locked_(by[k]) or 'publishedYear' in (A.MANUAL_FIELDS.get(k) or {}) or A.user_year666(k, y_, False) or A.origin_year851(k, m_.get('title'), y_)
        return e_.get('ey') or [], *rest, {**x_, 'trl': x_['trl'] or bool(e_.get('tr')), 'own': bool(own_), 'no': A._UNDONE_VAL.get((k, 'publishedYear'), ())}
    try:  # F898 before F892: else the audiobook took the advance entry's year in the same run. Only when Wikidata was asked ('The Lords of the North' never was: 2006 is right)
        adv = {k: v for k, v in early_entry898(as_(plan), ev898).items() if k not in plan}
    except Exception as e: logging.warning(f"   📅 Advance entries not checked ({type(e).__name__}: {e})")
    try: pair_ = year_pair_plan892(as_({**adv, **plan}), ev892)
    except Exception as e: pair_ = {}; logging.warning(f"   📅 Years of audiobook and e-book not compared ({type(e).__name__}: {e})")
    ids_, weak = {}, set()
    def ev912(k):  # the audiobook's own Hardcover answer often lacks the years that another entry with the same id has
        if not ids_:
            ids_[''] = set()
            for h_ in list(A.HC_CACHE.values()):
                if isinstance(h_, dict) and h_.get('id'): ids_.setdefault(str(h_['id']), set()).update(y_ for y_ in (h_.get('y'), h_.get('yr')) if y_)
        m_, c_, s_ = by[k]['media']['metadata'], A.hc_facts(k), (A.SOURCE_STATE.get(k) or {}).get('aud') or {}; _, *rest = ev892(k); e_ = A.eds840(k, m_.get('title'), m_.get('genres'), m_.get('language')) or {}
        tr_ = lang_of(m_.get('language')) not in ('', 'english') or bool(e_.get('tr')) or any('translat' in str(a_).lower() for a_ in s_.get('authors_raw') or ())
        return c_.get('ey') or e_.get('ey') or [], *rest, {'hc': ids_.get(str(c_.get('id') or ''), ()), 'wd': 'wd' in A.YS.cached(k), 'tr': tr_}
    try:
        p912 = year_pair_plan912(as_({**adv, **pair_, **plan}), ev912); weak = {k for k, v in p912.items() if v[1].startswith('the audiobook')} - pair_.keys() - plan.keys(); pair_ = {**p912, **pair_}
    except Exception as e: logging.warning(f"   📅 Years of audiobook and e-book not compared ({type(e).__name__}: {e})")
    adv = {k: v for k, v in adv.items() if k not in pair_}; plan = {**adv, **pair_, **plan}; old919, also960, stay960 = {}, {}, {}
    try:  # F1163: last word over the plans above - they compare the two German editions with each other
        for k, v in translated1163([(k, lang_of(by[k]['media']['metadata'].get('language')), a, y, MF.hc_pairs991(A, sys.modules[__name__], k), {str(v) for v in ev892(k)[1] if v}) for k, _, t, a, y, _, _ in as_(plan) if a], lambda a: A.YS.author_lang723(a, live=False)).items(): plan[k] = v; adv.pop(k, None)
    except Exception as e: logging.warning(f"   📅 Years of translations not checked ({type(e).__name__}: {e})")
    def ev919(k):
        m_ = by[k]['media']['metadata']; _, *rest = ev892(k); y_ = str(m_.get('publishedYear') or ''); e_ = A.eds840(k, m_.get('title'), m_.get('genres'), m_.get('language')) or {}
        own_ = locked_(by[k]) or 'publishedYear' in (A.MANUAL_FIELDS.get(k) or {}) or rest[2][0].startswith(('manual', 'applied:', 'review')) or A.user_year666(k, y_, False) or A.origin_year851(k, m_.get('title'), y_)
        if e_ and e_.get('tr') is None and (h_ := A.HC_CACHE.get(k) or {}).get('tr919') is not None: e_ = {**e_, 'tr': bool(h_['tr919'])}  # answered in an earlier run
        tr_ = bool(e_.get('tr')) or any('translat' in str(a_).lower() for a_ in ((A.SOURCE_STATE.get(k) or {}).get('aud') or {}).get('authors_raw') or ())
        return e_.get('ey') or [], *rest, {'eds': e_, 'own': bool(own_), 'trl': tr_, 'no': A._UNDONE_VAL.get((k, 'publishedYear'), ()), 'print': (r_.get('yr') or {}).get('r') if (r_ := read_.get(k) or {}).get('v') == 'right' else None}
    try:
        c_ = A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_content.json'), track=False) or {}; read_ = c_.get('books') or {}  # F1264: the first edition the file's imprint names
        plan919 = lambda: {k: v for k, v in two_witnesses919(as_(plan), ev919).items() if k not in plan and not out1105(k)}; p919 = plan919(); md_ = lambda k: by[k]['media']['metadata']
        # review: 'Wikidata knows nothing' only when it and Open Library were asked and answered (2,084 books never were, no new import is); the few candidates are asked here
        open_ = lambda k: not {'wd', 'ol'} <= A.YS.cached(k).keys(); wait_ = [k for k, v in p919.items() if v[2] != 'wd' and open_(k)]
        for k in wait_: A.YS.lookup(k, [md_(k).get('title')], author_list732(md_(k).get('authorName')), want_ol=True, live=A.YS.budget_left() > 0)
        if wait_: p919 = {k: v for k, v in plan919().items() if v[2] == 'wd' or not open_(k)}
        # a German book's entry often names no translator: only an author who writes German
        for k in [k for k, v in p919.items() if v[2] == 'empty' and (l_ := A.map_language(md_(k).get('language')) or 'English') != 'English' and A.YS.author_lang723((author_list732(md_(k).get('authorName')) or [''])[0], live=A.YS.budget_left() > 0) != l_]: del p919[k]
        # who translated it: one request for all of them, once in 30 days (no answer: tomorrow); the books of 2005 and later are asked for by F827
        tr_ = lambda k: (ev919(k)[4]['eds'] or {}).get('tr'); ask_ = [k for k, v in p919.items() if v[2] in ('empty', 'lone') and tr_(k) is None and (h_ := A.hc_facts(k)).get('id') and time.time() - h_.get('tq', 0) > 30 * 86400
                                                                     and (v[2] == 'lone' or by[k]['media'].get('duration') or not hc_year827(k, md_(k), ask=False))]
        if ask_ and A.HARDCOVER_ENABLED and not A.HC_STATE.get('disabled'):
            A.hc_prefetch(ask_)
            for k in ask_:
                A.HC_CACHE[k]['tq'] = int(time.time()) - (0 if A.HC_CACHE[k]['id'] in A.HC_PREFETCH else 29 * 86400)
                if tr_(k) is not None: A.HC_CACHE[k]['tr919'] = int(tr_(k))  # kept: a year ABS takes off again, or a write that failed, needs no second request
        for k in [k for k, v in p919.items() if v[2] in ('empty', 'lone') and (ev919(k)[4]['trl'] or tr_(k) is not False)]: del p919[k]
        for k, (y_, why_, kind_) in p919.items():
            plan[k] = (y_, why_)
            if kind_ != 'wd': adv[k] = plan[k]  # Wikidata's answer still counts when it comes
            old919[k] = next((z for z in (str((A.HC_CACHE.get(k) or {}).get('y') or ''), str(min(ev919(k)[0] or [''])),) if z and z != y_), '')  # what the book's own steps would write into an empty one
    except Exception as e: logging.warning(f"   📅 Years against two witnesses not checked ({type(e).__name__}: {e})")
    def ev960(k):
        m_ = by[k]['media']['metadata']; _, *rest = ev892(k); y_ = str(m_.get('publishedYear') or ''); c_, q_ = A.hc_facts(k), A.YS.vol840(A.YS.cached(k)); e_ = A.eds840(k, m_.get('title'), m_.get('genres'), m_.get('language')) or {}
        wy_, id_ = A.YS.wd_year(q_.get('wd')); mine_ = 'publishedYear' in (A.MANUAL_FIELDS.get(k) or {}) or A.user_year666(k, y_, False) or rest[2][0].startswith('manual') and rest[2][1] == y_
        return {'ey': e_.get('ey') or [], 'hc': [c_.get('y'), c_.get('yr')], 'wd': wy_ if any(w_.get('q') == id_ and wy_ in (w_.get('y') or []) for w_ in q_.get('wd') or [] if isinstance(w_, dict)) else None, 'ol': rest[0][1],
                'aud': rest[1], 'last': rest[2], 'file': lambda: next((str(w_.get('old') or '')[:4] for w_ in year_writes847(k)), y_), 'hid': str(c_.get('id') or ''), 'lang': A.map_language(m_.get('language')) or 'English', 'mine': mine_, 'no': A._UNDONE_VAL.get((k, 'publishedYear'), ()),
                'tr': bool(e_.get('tr')) or any('translat' in str(a_).lower() for a_ in ((A.SOURCE_STATE.get(k) or {}).get('aud') or {}).get('authors_raw') or ()), 'wd_asked': 'wd' in q_, 'ol_asked': 'ol' in q_, 'page': (r_.get('yr') if (r_ := read_.get(k) or {}).get('v') == 'right' else None),
                'cast': len(((A.SOURCE_STATE.get(k) or {}).get('aud') or {}).get('narrators_raw') or ()) >= 5 or 'full cast' in str(m_.get('narratorName') or '').lower(), 'drama': drama1580(m_.get('description')),
                'own': bool(mine_ or locked_(by[k]) or rest[2][0].startswith(('manual', 'applied:', 'review')) or A.origin_year851(k, m_.get('title'), y_)), 'veto': lambda y: A.YS.veto840(y, {**e_, 'tr': False}, rest[0][1])}
    try:  # F1580: before F960 and over the plans above, whose measure is the recording's date
        d1580 = lambda ev_: drama_plan1580(as_(plan), ev_, stay960)
        for k in d1580(lambda k: {**ev960(k), 'wd_asked': True}):   # only the few candidates are asked, within the budget of the run
            if 'wd' not in A.YS.cached(k): A.YS.lookup(k, [by[k]['media']['metadata'].get('title')], author_list732(by[k]['media']['metadata'].get('authorName')), want_ol=True, live=A.YS.budget_left() > 0)
        stay960.clear(); _SCRIPT1580.clear()
        for k, (y_, why_, no_) in d1580(ev960).items():
            plan[k] = adv[k] = (y_, why_); also960[k] = no_
            if str((new.get(k) or {}).get('bad')) == y_: new.pop(k)   # an earlier plan had taken this very year away (F965: 'the recording came out then'): its note would keep one side back for ever, as in F1246
            if k.split('_', 1)[0] in A.LIBRARY_IDS: _SCRIPT1580[k] = int(y_)   # else F1404 in abs_update keeps the e-book ('Doctor Aphra') at the recording's year until the next run
    except Exception as e: logging.warning(f"   📅 Years of audio dramas not checked ({type(e).__name__}: {e})")
    try:
        for k in [k for k in plan if ev960(k)['own']]: del plan[k]  # never written: 'Trust' would look settled with the year F892 wants at the audiobook
        for k, (y_, why_, sure_, no_) in year_pair_plan960(as_(plan), ev960, stay960).items():
            if k in plan: continue
            plan[k] = (y_, why_); also960[k] = no_  # the book's own steps would write one of these again ('The Romanovs': Open Library's 2012 after 2016)
            if not sure_: adv[k] = plan[k]  # Wikidata's answer still counts when it comes
    except Exception as e: logging.warning(f"   📅 Open pairs of years not checked ({type(e).__name__}: {e})")
    try:  # F1246: serial and book ('The Door into Summer'): both editions at once, also where a plan of an earlier run had taken the serial's year over from the other one (its note would hold the wrong year for ever)
        ids1246 = {}; b1246 = {}
        for r in rows:
            if h_ := A.hc_facts(r[0]).get('id'): ids1246.setdefault((str(h_), fold(r[2]), surname(r[3] or '')), []).append(r)
            q_ = A.YS.vol840(A.YS.cached(r[0]))
            if any(isinstance(w_, dict) and w_.get('dy') for w_ in q_.get('wd') or []):
                m_ = by[r[0]]['media']['metadata']; y_ = A.YS.book_date1246(q_['wd'], A.YS.wd_year(q_['wd'])[0], None, (q_.get('ol') or {}).get('y'), A.eds840(r[0], m_.get('title'), m_.get('genres'), m_.get('language')))
                if y_: b1246[r[0]] = y_
        for g in ids1246.values():
            if len(ys_ := {b1246[r[0]] for r in g if r[0] in b1246}) != 1: continue
            y_ = next(iter(ys_))
            for r in g:
                if str(r[4] or '') in (str(y_), str(y_ - 1)) and not ev960(r[0])['own']:
                    if str((new.get(r[0]) or {}).get('bad')) == str(y_): new.pop(r[0])
                    plan.pop(r[0], None)
                    if str(r[4]) != str(y_): plan[r[0]] = (str(y_), "the book's year; the one before is the serial's")
    except Exception as e: logging.warning(f"   📅 Years of serials not checked ({type(e).__name__}: {e})")
    try:  # F1404: an e-book's year after its recording's: the audiobook's, when that one is possible
        yr_ = {r[0]: str(r[4] or '') for r in as_(plan)}
        for r in rows:
            if r[1] or r[0] in plan or not yr_[r[0]].isdigit() or not (rec_ := recorded1404(r[0], by[r[0]].get('path'))) or int(yr_[r[0]]) <= rec_: continue
            tw_ = _AUDIO_BY750[('__folder__', r[6])]; t_ = yr_.get(f"{tw_[0]}_{tw_[1]['id']}") or ''
            # 'not later than' is no year: the audiobook's is taken only when the e-book's own file, Hardcover, Wikidata or Open Library say the same ('Ascension': the file had 2021; "Ringwall's Doom" 2020 / 2018 stays as it is)
            if t_.isdigit() and int(t_) <= rec_ and not (e_ := ev960(r[0]))['own'] and t_ in {str(x) for x in (e_['file'](), *e_['hc'], e_['wd'], e_['ol'])}: plan[r[0]] = (t_, f'the recording is from {rec_}')
    except Exception as e: logging.warning(f"   📅 Years against the recordings not checked ({type(e).__name__}: {e})")
    plan = {k: v for k, v in plan.items() if k not in said_}  # F1107
    for k, (y_, ne) in plan.items():
        if (dry or A.DRY_RUN) and (A.YEAR_PAIR877.get(k) or {}).get('y') == y_: new[k] = A.YEAR_PAIR877[k]; continue  # planned at the start of this run
        if locked_(by[k]) or 'publishedYear' in (A.MANUAL_FIELDS.get(k) or {}): continue  # known from the listing: no request in every run
        try:
            f_ = full(by[k]['id']); em = f_['media']['metadata']; old = str(em.get('publishedYear') or '')
            if old == y_: continue
            if locked_(f_) or 'publishedYear' in (A.MANUAL_FIELDS.get(k) or {}) or A.user_year666(k, old, False): continue
            if (k in new and y_ == str(new[k].get('bad')) and (k in adv or not new[k].get('adv'))) or y_ in A._UNDONE_VAL.get((k, 'publishedYear'), ()) or str((A.journal_last(k, 'publishedYear') or {}).get('source') or '').startswith(('manual', 'applied:', 'review')): continue
            if dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, em.get('title'), {'publishedYear': y_}, em, 'year_pair877'):
                pre_ = '' if k in adv or k in old919 or isinstance(ne, str) and k not in pair_ else "the other edition's; "; new[k] = {'y': y_, 'bad': old or old919.get(k, ''), **({'adv': 1} if k in adv else {}), **({'weak': 1} if k in weak else {}), **({'also': also960[k]} if also960.get(k) else {})}; st['year_pair'] = st.get('year_pair', 0) + 1; logging.info(f"   📅 '{em.get('title')}': year {old} -> {y_} ({pre_}{ne if isinstance(ne, str) else f'the neighbour volumes are from {ne}'})")
        except Exception as e: logging.warning(f"   📅 '{k}': year failed ({type(e).__name__}: {e})")
    for k, (mate_, y_, sure_, no_) in stay960.items():  # F960 review: the steps of the edition that was right do not undo the pair either ('Johannes Cabal the Necromancer': Hardcover and Open Library 2008 at the e-book)
        if k not in plan and k not in said_ and (new.get(mate_) or {}).get('y') == y_: new[k] = {**(new.get(k) or {'y': y_, 'bad': '', **({} if sure_ else {'adv': 1})}), 'also': no_}
    if new != kept and not dry and not A.DRY_RUN: A.rw_json(path, new)
    A.YEAR_PAIR877.clear(); A.YEAR_PAIR877.update(new)


RE_AD879 = re.compile(r'(?i)^(.{4,}?)\s*:\s+(?:sequel to|celebrating)\s.+$')


def own_label902(t, ser, lang):
    """F902: the shop's label '(<own series> <own number>)' behind a German title goes - 'Die Akte Vaterland (Die Gereon-Rath-Romane 4)', 'Die Henkerstochter
    und der Teufel von Bamberg (Die Henkerstochter-Saga 5)'. Only when the book is in exactly that series with exactly that number. -> title or None."""
    m = re.match(r'^(.+?)\s*[(\[]([^()\[\]]+?)[\s,:–-]*\b(?:(?:band|bd\.?|buch|teil|folge)\s*)?#?0*(\d+(?:\.\d+)?)[)\]]$', str(t or '').strip(), re.I)
    if not m or lang_of(lang) not in ('german', 'de', 'deutsch'): return None
    k = lambda n: re.sub(r'(?:romane?|krimis?|saga|reihe|serie|zyklus|trilogie|thriller)$', '', series_key732(n))
    return m[1].rstrip(' -–:,') if len(k(m[2])) > 3 and any(k(n) == k(m[2]) and num(q) == num(m[3]) for n, q in ser) else None


def stuck_digit903(t, folder, ser, sources):
    """F903: a footnote or file digit stuck to the last word ('Leviathan1') - only when Hardcover or the same book in the other library has the title without
    it, no source has it, and neither the folder nor the series is called that ('Mickey7'). -> title or None."""
    m = re.match(r'^(.*[^\W\d_]{3,})(\d{1,2})$', str(t or '').strip()); src = [fold(x) for x in sources if x]
    if not m or fold(t) in src + [fold(folder)] + [fold(n) for n, _ in ser] or fold(m[1]) not in src: return None
    return m[1]


def hyphen1272(t, hc, names):
    """F1272 ('The Peoples of Middle Earth' -> 'The Peoples of Middle-earth'): the hyphen a source lost - Hardcover has the same words with it and the name of the book's own series writes that word so, too. Hardcover
    alone proves nothing ('Zee Locked-In', 'Wolf-Speaker'). -> title or None"""
    w = lambda x: re.findall(r"[^\W_]+(?:-[^\W_]+)+", str(x or '')); low = {x.lower() for n in names for x in w(n)}; a, b = (re.sub(r'\s+', ' ', str(x or '').replace('’', "'")).strip() for x in (t, hc))
    miss = [x for x in w(b) if x not in w(a)]
    if not miss or any(x.lower() not in low for x in miss): return None
    out = a
    for x in miss: out = re.sub(rf"(?<!\w){re.escape(x.replace('-', ' '))}(?!\w)", lambda _: x, out, flags=re.I)
    return out if out == b else None


def clean_title879(t, ser, au, folder, hc, file_t, lang='', others=0, slug='', twin='', named=0):
    """F879 (the user's series, read volume by volume 2026-12-22): what is not the book's title goes - never without a second witness or an own number.
    'X-Wing 09: Starfighters Of Adumar' (folder and Hardcover: 'Starfighters of Adumar'), 'Tom Clancy Code of Honor' (Hardcover: 'Code of Honor', Clancy is no
    author of it), 'The Dragon's Blade' #3 (only the series; Hardcover and the file: 'The Last Guardian'), 'Rise of the Devourer 5 Death Valley', 'The Mad God,
    The Grand Game 10', 'Arcane Kingdom Online: The Fallen City (A LitRPG Adventure, Book 3)', 'Legend of the Arch Magus Adamantite' (two or more other volumes
    without the series name), '...: Sequel to The War of the Worlds', 'Die Rueckkehr der Zwerge 01', 'Three men on the bummel'. ser [(name, number)];
    others: volumes of the series whose title does not hold its name, named: other titles that do; file_t: a function, only asked when needed (reads the file). -> the title or None."""
    Q = __import__('abs_series'); raw = str(t or ''); t0 = t = re.sub(r'\s+', ' ', raw).strip(); hc = re.sub(r'\s*\((?:light )?novel\)$', '', str(hc or '').strip(), flags=re.I)
    real = lambda x: bool(x) and len(fold(x)) > 2 and Q._real_title810(x) and not re.search(r'(?i)\b(?:book|vol(?:ume)?|band|part|teil|season|arc|omnibus|box ?set|collection|trilogy)\b', x)
    nums = {num(q) for _, q in ser} - {''}; names = [n for n, _ in ser if len(series_key732(n)) > 3]; caps_ = lambda x: len(re.findall(r'\b[A-Z]', x)) / max(1, len(x.split()))
    if real(hc) and fold(hc) != fold(t) and f' {fold(hc)} ' in f' {fold(t)} ' and fold(folder) == fold(hc):
        # a number that goes must be this volume's own and the rest more than the series name: 'Blessed Time 2' is not 'Blessed Time'
        gone_ = f' {fold(t)} '.replace(f' {fold(hc)} ', ' ', 1); no_ = {num(x) for x in re.findall(r'\d+', gone_)}
        if no_ <= nums and not (any(series_key732(hc) == series_key732(n) for n in names) if no_ else re.search(r'\b(?:part|teil|ii|iii|iv|vi{0,3}|ix|x)\b', gone_)): return hc
    if (m := re.match(r"Tom Clancy(?:'s)?:?\s+(.+)$", t)) and real(m[1]) and not any('clancy' in fold(a) for a in au) and (fold(m[1]) == fold(hc) or any('jack ryan' in fold(n) for n, _ in ser)): return m[1]
    if nums - {'1', '0'} and any(series_key732(t) == series_key732(n) for n in names):  # only the series as title: the file's own behind it, when Hardcover's book is called that
        h_, sep, r_ = str(file_t() or '').partition(':'); r_ = r_.strip()
        if sep and fold(h_) == fold(t) and real(r_) and (fold(r_) == fold(hc) or fold(re.sub(r'-(?:19|20)\d\d$', '', str(slug or '')).replace('-', ' ')) == fold(r_)): return r_
    if hc and t[:1].islower() and hc[:1].isupper() and fold(hc) == fold(t) and lang_of(lang) == 'english' and caps_(t) >= 0.5: return hc  # 'the Bacta War'
    if (m := re.match(r'^(.+?)\s*\([^()]*\b(?:book|band|vol(?:ume)?\.?)\s*#?0*(\d+(?:\.\d+)?)\)$', t, re.I)) and m[2] in nums and (p_ := m[1].partition(':'))[1] and any(series_key732(p_[0]) == series_key732(n) for n in names) and real(p_[2].strip()): return p_[2].strip()
    # F923 (import 2026-12-23): 'A Fellowship of Tomes & Troth: Adenashire, A Cozy Fantasy Book Series' - the series' own name as a tail; Hardcover's book is called what stands
    # before it. A number in words ('Adenashire, the Second Book') or a collection ('The Complete Series') says something about the book: stays
    h_, sep, r_ = t.partition(': ')
    if sep and real(h_) and fold(h_) == fold(hc) and not re.search(r'(?i)\b(?:one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth|sixth|seventh|last|final|complete|collected|books|novels)\b', r_.partition(',')[2] or r_.partition(':')[2] or r_.partition(' - ')[2]) \
            and any(re.match(rf"(?i)^(?:the\s+)?{w_}(?:\s+(?:series|saga))?(?:\s*[,:–-]\s*[^\d]*\b(?:series|saga|novel|book))?$", r_)
                    for n in names if (w_ := r'[\s\W]+'.join(re.escape(x) for x in re.findall(r"[\w'’]+", re.sub(r'(?i)^the\s+', '', n))))): return h_
    # F1388 ('Ciaphas Cain: Duty Calls', Audible's own title, in 'Ciaphas Cain: Warhammer 40,000'): the first half of the series' name in front; Hardcover's book is called the rest, two or more volumes do without it and none has it
    if sep and others >= 2 and not named and real(r_) and fold(r_) == fold(hc) and any(': ' in n and fold(h_) == fold(n.split(': ')[0]) and fold(h_) not in Q._FRANCH810 for n in names): return r_
    # F1393: "Big Little Truths: Reese's Book Club", "Small Things Like These (Oprah's Book Club)" - an advert ("The Southern Book Club's Guide ..." has nothing behind it); 'Threshing Day (Wing and Claw Collection)' when Hardcover's book is called without
    if (m := re.match(r"^(.+?)\s*(?::|\(|\s[-–—])\s*(?:an?\s+)?(?:[\w.'’&-]+\s+){1,4}book club(?:\s+(?:pick|selection|edition))?\)?$", t, re.I)) and real(m[1]): return m[1]
    if (m := re.match(r'^(.+?)\s*\((?:[^()\d]+\s)?collection\)$', t, re.I)) and real(m[1]) and fold(m[1]) == fold(hc): return m[1]
    # F893: '[Traveling] Merchant Crab (Book 2)' #2 - the volume label behind a title of its own
    if (m := re.match(r'^(.+?)\s*\((?:book|band)\s*#?0*(\d+(?:\.\d+)?)\)$', t, re.I)) and m[2] in nums and not any(series_key732(m[1]) == series_key732(n) for n in names) and real(m[1]): return m[1]
    if (x_ := own_label902(t, ser, lang) or stuck_digit903(t, folder, ser, (hc, twin))) and real(x_): return x_
    for n in names:
        w_ = r'[\s\W]+'.join(re.escape(x) for x in re.findall(r"[\w'’]+", n))
        if (m := re.match(rf'^(?:the\s+)?{w_}\s+0*(\d+(?:\.\d+)?)\s*[:,–-]?\s+(.+)$', t, re.I)) and m[1] in nums and real(m[2]): return m[2]
        if (m := re.match(rf'^(.+?),\s+{w_}\s+(?:book\s+)?0*(\d+(?:\.\d+)?)$', t, re.I)) and m[2] in nums and real(m[1]): return m[1]
        if others >= 2 and (m := re.match(rf'^{w_}\s+([A-Z].+)$', t)) and real(m[1]) and re.match(rf'^{w_}\s*:\s', hc) and fold(hc) == fold(t): return m[1]  # not 'The Maze Runner Files'
    if (m := RE_AD879.match(t)) and real(m[1]): return m[1]
    if (m := A.RE_EDITION1241.search(t)) and len(fold(t[:m.start()])) > 2: return t[:m.start()].strip()  # F1241
    # F1242: 'The Grand Game, Book 1' - volume 1 is called like its series, all others (three or more) have titles of their own without its name, and Hardcover's book has no number either
    if '1' in nums and others >= 3 and not named and (m := re.match(r'^(.{4,}?)\s*[,:–-]?\s*\(?(?:book|volume|vol\.?|band|teil)\s*#?0*(?:1|one|eins)\)?$', t, re.I)) and any(fold(m[1]) == fold(n) and num(q) == '1' for n, q in ser) \
            and fold(m[1]) in (fold(hc), fold(str(slug or '').replace('-', ' '))): return m[1]
    if m := re.match(r'^(.+\D) 0([1-9])$', t): return f'{m[1]} {m[2]}'
    if lang_of(lang) == 'english' and hc and fold(hc) == fold(t) and len(t.split()) >= 3 and re.match('[A-Z]', t) and caps_(t) < 0.35 and caps_(hc) >= 0.5: return hc
    return hyphen1272(t, hc, [n for n, _ in ser]) or (t if t and t != raw else None)  # F1272: 'Terminus ' - blanks at the ends and double ones


def series_titles890(rows):
    """F890: one volume is called unlike its series - 'Part 2 - Apprentice Shrine Maiden Volume 1' beside 'Ascendance of a Bookworm: Part 1, Volume 1', 'Spring
    Log IV' beside 'Spice and Wolf, Vol. 20: Spring Log III', 'Hell Mode, Vol. 4: <the same long subtitle on every volume>' beside 'Hell Mode: Volume 5', 'The
    Cursed Child' beside 'Harry Potter and the Goblet of Fire'. At least three volumes of the series in the library show the form, Hardcover's title of this very
    book gives the numbers and the words. rows [(key, library, title, [(series, number)], Hardcover's title)] -> {key: title}"""
    out, grp = {}, {}
    for k, l_, t, ser, hc in rows:
        for n, q in ser: grp.setdefault((l_, series_key732(n)), []).append((k, re.sub(r'\s+', ' ', str(t or '')).strip(), n, num(q), re.sub(r'(?i)\s*\((?:light )?novel\)', '', str(hc or '')).strip()))
    for g in grp.values():
        n = g[0][2]; forms, w_ = {}, r"[\s\W]+".join(re.escape(x) for x in re.findall(r"[\w'’]+", n))
        if not w_: continue
        for _, t, *_ in g:
            if re.fullmatch(rf'(?i){w_}[:,]? (?:part \d+[:,]? )?vol(?:ume|\.)? \d+', t): forms.setdefault(re.sub(r'(?<= )\d+(?=,|$)', '{}', t[len(n):]), set()).add(t)
        form = max(forms, key=lambda f: len(forms[f]), default='')
        if form and len(forms[form]) >= 3:
            rx = re.compile(rf'(?i){w_}\W+' + (r'part (\d+)\W+' if form.count('{}') == 2 else '') + r'vol(?:ume|\.)? (\d+)(?:\s*[:–-]\s*(.+))?'); hit = {k: m for k, _, _, _, h in g if (m := rx.fullmatch(h))}
            rest = [fold(m[m.lastindex]) for m in hit.values() if m.lastindex == m.re.groups]
            for k, t, _, q, h in g:
                m = hit.get(k); no_ = [x for x in m.groups()[:form.count('{}')]] if m else []
                if not m or re.fullmatch(re.escape(n + form).replace(r'\{\}', r'\d+') + '(?:: .+)?', t) or len(no_) == 1 and no_[0] != q: continue
                have = re.findall(r'\d+', t); r_ = m.groups()[-1] or ''
                if have and (have != no_) or not have and f' {fold(t)} ' not in f' {fold(h)} ': continue
                out[k] = n + form.format(*no_) + (f': {r_}' if r_ and rest.count(fold(r_)) == 1 else '')
        for k, t, _, q, h in g:
            if k in out or not t or not h.lower().endswith(' ' + t.lower()): continue
            p_ = h[:-len(t)]
            if fold(p_) != fold(n) and fold(p_).startswith(fold(n) + ' ') and ':' not in p_ and len({x[1] for x in g if x[1].startswith(p_)}) >= 3: out[k] = h
    now = {r[0]: fold(re.sub(r'(?i)\bvol(?:ume\b|\.)', 'vol', str(r[2] or ''))) for r in rows}
    return {k: v for k, v in out.items() if fold(re.sub(r'(?i)\bvol(?:ume\b|\.)', 'vol', v)) != now[k]}  # other punctuation alone is no reason


def folder_person904(path, pubs):
    """The person the author folder names ('Claudia Gray/Lost Stars {Pierce Cravens}'), '' for a company or no name."""
    p = str(path or '').rstrip('/').split('/'); r_ = next((i for i, x in enumerate(p) if x in ('audiobooks', 'non_fiction_audiobooks', 'ebooks', 'non_fiction_books')), None)
    a = p[r_ + 1].strip() if r_ is not None and len(p) - r_ >= 3 else ''
    return a if RE_PERSON871.fullmatch(a) and not A.company_name691(a, pubs) and not A.RE_COMPANY691.search(a) and A.name_key(a) not in A.NARR_PLACEHOLDERS else ''


def publisher_author904(authors, person, sources):
    """F904 ('Lost Stars': the file names only 'Listening Library', the folder Claudia Gray): the person of the folder, in the spelling of the source that
    confirms it. sources: author lists of the book's Hardcover record and of the same book in the other library. -> [author] or None."""
    if not authors or not person: return None
    hit = [a for s in sources for a in s or [] if person_key871(a) == person_key871(person) and fold(a).split()[:1] == fold(person).split()[:1]]
    return [hit[0]] if hit else None


def publisher_authors_pass904(books, dry, st):
    """F904 over the stock: every author of the book is a publisher (company_name691 with the stock's publishers)."""
    A.journal_last('', 'authors'); Q = __import__('abs_series'); md = lambda it: (it.get('media') or {}).get('metadata') or {}
    pubs = {md(it).get('publisher') for _, it in books} - {None, ''}; side, cand = {}, []
    for l_, it in books:
        au = author_list732(md(it).get('authorName'))
        if au and all(A.RE_COMPANY691.search(a) and A.company_name691(a, pubs) for a in au):
            if folder_person904(it.get('path'), pubs): cand.append((l_, it, au))  # (else nothing to ask Hardcover for)
        elif fk_ := folder_key739(it.get('path')): side[(l_ in A.LIBRARY_IDS, fk_)] = au
    if not cand: return
    ids = {it['id']: int(h) for l_, it, _ in cand if str(h := A.hc_facts(f"{l_}_{it['id']}").get('id') or '').isdigit()}
    hc = hc_books871(ids.values())[0] if ids else {}
    for l_, it, au in cand:
        k = f"{l_}_{it['id']}"; new = publisher_author904(au, folder_person904(it.get('path'), pubs), [(hc.get(ids.get(it['id'])) or ['', []])[1], side.get((l_ not in A.LIBRARY_IDS, folder_key739(it.get('path'))))])
        if not new or 'authors' in (A.MANUAL_FIELDS.get(k) or {}): continue
        f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
        if {'lock_all', 'lock_authors', 'lock_metadata'} & tags or [a.get('name') for a in em.get('authors') or []] != au: continue
        if dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), {'authors': [{'name': n} for n in new]}, em, 'publisher_author904'):
            st['publisher_author'] = st.get('publisher_author', 0) + 1; logging.info(f"   📚 '{em.get('title')}': author {au} -> {new} (the file named only the publisher)")


def clean_titles_pass879(books, dry, st, raw=()):
    # raw (F1382): the e-books whose first run this is
    A.journal_last('', 'title'); Q = __import__('abs_series'); path = os.path.join(A.SCRIPT_DIR, 'clean_title879.json'); kept = A.rw_json(path, track=False) or {}; rows, by, oth, own_ = [], {}, {}, {}
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it; ser = [(n, q) for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)) if n]
        rows.append((k, l_, m, ser))
        for n, _ in ser:
            (oth if series_key732(n) not in series_key732(m.get('title')) else own_).setdefault((l_, series_key732(n)), set()).add(fold(m.get('title')))
    plan = {}; tail_ = {}; siblings1320([(l_, it) for l_, it in books if l_ not in A.LIBRARY_IDS], [(l_, it) for l_, it in books if l_ in A.LIBRARY_IDS]); side_ = {}  # F903: folder -> {audiobook library?: title}
    for k, l_, m, _ in rows:
        if fk_ := folder_key739(by[k].get('path')): side_.setdefault(fk_, {})[l_ in A.LIBRARY_IDS] = m.get('title')
    for k, l_, m, ser in rows:
        hc = A.hc_facts(k)
        try: t_ = clean_title879(m.get('title'), ser, author_list732(m.get('authorName')), folder_title854(by[k]), hc.get('t'), lambda: (file_opf871(by[k]) or {}).get('t') if l_ not in A.LIBRARY_IDS else '',
                                 m.get('language'), max([len(oth.get((l_, series_key732(n))) or ()) for n, _ in ser] or [0]), hc.get('slug'),
                                 (side_.get(folder_key739(by[k].get('path'))) or {}).get(l_ not in A.LIBRARY_IDS) or '', sum(len(own_.get((l_, series_key732(n)), set()) - {fold(m.get('title'))}) for n, _ in ser))
        except Exception as e: logging.debug(f"F879 {k}: {e}"); continue
        try:
            if l_ not in A.LIBRARY_IDS and (r_ := tail1320(l_, by[k], t_ or m.get('title'), ser, str(m.get('subtitle') or '').strip(), hc)):  # F1320, now with Hardcover's book
                t_ = r_['title']
                if r_.get('subtitle'): tail_[k] = r_['subtitle']
        except Exception as e: logging.debug(f"F1320 {k}: {e}")
        if t_ and t_ != m.get('title') and not ((e_ := A.SAME_TITLE867.get(k) or {}).get('s') and fold(t_) in (fold(e_.get('b')), fold(e_['s']))): plan[k] = t_  # F867 built this title: several volumes had the short one
    ids_ = {k: int(h_) for k, l_, _, ser in rows if ser and l_ not in A.LIBRARY_IDS and str(h_ := (A.HC_CACHE.get(k) or {}).get('id') or '').isdigit()}
    t890_ = {}
    try: hc_ = hc_books871(ids_.values())[0]  # kept answers of people_pass871; HC_CACHE holds the title of an edition
    except Exception: hc_ = {}
    for k, t_ in series_titles890([(k, l_, m.get('title'), ser, (hc_.get(ids_.get(k)) or [''])[0] or A.hc_facts(k).get('t')) for k, l_, m, ser in rows]).items():
        if not (A.SAME_TITLE867.get(k) or {}).get('s'): plan[k] = t_; t890_[k] = t_
    try: form_, same_f = FR.forms1382([(k, m.get('title'), ser, m.get('subtitle'), l_ in A.LIBRARY_IDS) for k, l_, m, ser in rows if not RE_OMNI759.search(str(m.get('title') or ''))])  # F1382
    except Exception as e: form_, same_f = {}, set(); logging.debug(f"F1382: {e}")
    for k in same_f:
        if k in t890_: continue
        plan.pop(k, None); tail_.pop(k, None)  # 'Sword Art Online 15: Alicization Invading' lost the name every other volume carries
        if k in form_ and (by[k]['id'] in raw if k.split('_', 1)[0] not in A.LIBRARY_IDS else FR.fresh1382(by[k].get('addedAt'))) and not (A.SAME_TITLE867.get(k) or {}).get('s'):  # 'Spice and Wolf, Vol. 20: Spring Log III' has stood here for long: it stays
            plan[k] = form_[k][0]
            if form_[k][1]: tail_[k] = form_[k][1]
    try:  # F1418
        for k, (t_, s_) in FR.forms1418([(k, plan.get(k) or m.get('title'), ser, l_ in A.LIBRARY_IDS, lang_of(m.get('language')), (hc_.get(ids_.get(k)) or [''])[0] or A.hc_facts(k).get('t')) for k, l_, m, ser in rows if not RE_OMNI759.search(str(m.get('title') or ''))],
                                        {k for k, l_, _, _ in rows if l_ not in A.LIBRARY_IDS and by[k]['id'] in raw}).items():
            if k not in form_ and not (A.SAME_TITLE867.get(k) or {}).get('s'):
                plan[k] = t_; tail_.pop(k, None)
                if s_: tail_[k] = s_
        now_ = {k for k, l_, _, _ in rows if (by[k]['id'] in raw if l_ not in A.LIBRARY_IDS else FR.fresh1382(by[k].get('addedAt')))}  # F1444
        for k, (t_, s_) in FR.forms1444([(k, plan.get(k) or m.get('title'), ser, l_ in A.LIBRARY_IDS, lang_of(m.get('language')), folder_title854(by[k]), A.hc_facts(k).get('t') or (hc_.get(ids_.get(k)) or [''])[0]) for k, l_, m, ser in rows if not RE_OMNI759.search(str(m.get('title') or ''))],
                                        now_).items():
            if k not in form_ and not (A.SAME_TITLE867.get(k) or {}).get('s'):
                plan[k] = t_; tail_.pop(k, None)
                if s_ and k.split('_', 1)[0] not in A.LIBRARY_IDS: tail_[k] = s_
        # review (bench with Hardcover's shelves: 'Town of Strife I' became 'Spice and Wolf, Vol. 8: The Town of Strife I', Hardcover's title from F890, seventeen others are '..., Vol. N'): that title is new as well - F1382's form for it, too
        if n890_ := {k for k in t890_ if k in now_ and k not in form_ and plan.get(k) == t890_[k] and k.split('_', 1)[0] not in A.LIBRARY_IDS}:
            for k, (t_, s_) in FR.forms1382([(k, plan[k] if k in n890_ else m.get('title'), ser, m.get('subtitle'), l_ in A.LIBRARY_IDS) for k, l_, m, ser in rows if not RE_OMNI759.search(str(m.get('title') or ''))])[0].items():
                if k in n890_:
                    plan[k] = t_
                    if s_: tail_[k] = s_
    except Exception as e: logging.warning(f"   📚 Title form of the other volumes: failed ({type(e).__name__}: {e})")
    who_ = lambda m: (fold(m.get('title')), surname((author_list732(m.get('authorName')) or [''])[0]))
    # F890: the audiobook of the same title goes with its e-book ('The Great Cleric' 7, 9-11 have no Hardcover book of their own, only 6 and 8 would have changed)
    same_ = {who_(by[k]['media']['metadata']): t_ for k, t_ in t890_.items() if k.split('_', 1)[0] not in A.LIBRARY_IDS}
    for k, l_, m, _ in rows:
        if l_ in A.LIBRARY_IDS and k not in plan and who_(m) in same_ and not (A.SAME_TITLE867.get(k) or {}).get('s'): plan[k] = same_[who_(m)]
    used_ = {}  # two volumes of a series must not end with the same title
    for k, l_, m, ser in rows:
        for n, q in ser: used_.setdefault((l_, series_key732(n), fold(plan.get(k) or m.get('title'))), set()).add(num(q))
    plan = {k: plan[k] for k, l_, m, ser in rows if k in plan and (fold(plan[k]) == fold(m.get('title')) or not any(len(used_[(l_, series_key732(n), fold(plan[k]))]) > 1 for n, _ in ser))}
    new = {k: e for k, e in kept.items() if k in by and fold(by[k]['media']['metadata'].get('title')) == fold(e.get('t'))}
    fix_ = lambda k: {'lock_all', 'lock_title', 'lock_metadata'} & Q.expand_locks({x.strip() for x in by[k]['media'].get('tags') or [] if isinstance(x, str)}) or 'title' in (A.MANUAL_FIELDS.get(k) or {}) or A.listing_value('title', plan[k]) in A._UNDONE_VAL.get((k, 'title'), ())
    plan = {k: t_ for k, t_ in plan.items() if not fix_(k)}  # from the listing: no request for them in every run, and their e-book stays as well
    def twin_other(k):  # F890: the audiobook in the e-book's folder is called otherwise: twin_step would write that title back
        tw = _AUDIO_BY750.get(('__folder__', folder_key739(by[k].get('path')))) if k in t890_ and k.split('_', 1)[0] not in A.LIBRARY_IDS else None; a = f"{tw[0]}_{tw[1].get('id')}" if tw else ''
        return a in by and fold(plan.get(a) or by[a]['media']['metadata'].get('title')) != fold(plan[k])
    plan = {k: t_ for k, t_ in plan.items() if not twin_other(k)}
    aud_ = {who_(m) for k, l_, m, _ in rows if l_ in A.LIBRARY_IDS and k not in plan}  # the audiobook keeps this title: twin_step would write it back
    for k, t_ in plan.items():
        try:
            l_ = k.split('_', 1)[0]
            if l_ not in A.LIBRARY_IDS and who_(by[k]['media']['metadata']) in aud_: continue
            f_ = full(by[k]['id']); em = f_['media']['metadata']; old = em.get('title'); tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            if old != by[k]['media']['metadata'].get('title'): continue
            if {'lock_all', 'lock_title', 'lock_metadata'} & tags or 'title' in (A.MANUAL_FIELDS.get(k) or {}) or A.listing_value('title', t_) in A._UNDONE_VAL.get((k, 'title'), ()): continue
            up = {'title': t_}
            if tail_.get(k) and t_ == plan[k] and not str(em.get('subtitle') or '').strip() and 'lock_subtitle' not in tags and 'subtitle' not in (A.MANUAL_FIELDS.get(k) or {}) and not A.sub_dropped672(k, tail_[k]): up['subtitle'] = tail_[k]
            if em.get('subtitle') and A.sub_repeats667(em['subtitle'], t_) and 'lock_subtitle' not in tags and 'subtitle' not in (A.MANUAL_FIELDS.get(k) or {}): up['subtitle'] = ''
            if dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, old, up, em, 'clean_title879'):
                new[k] = {'t': t_, 'b': old}; st['clean_title'] = st.get('clean_title', 0) + 1; logging.info(f"   📚 '{old}' -> '{t_}' (series name / label / advert in the title)")
        except Exception as e: logging.warning(f"   📚 '{k}': title cleaning failed ({type(e).__name__}: {e})")
    for k, l_, m, _ in rows:  # F1272: the same blanks in the other one-line fields (abs_update writes none, a file's tags bring them)
        try:
            up = {f: ' '.join(m[f].split()) for f in ('subtitle', 'publisher') if isinstance(m.get(f), str) and m[f] != ' '.join(m[f].split())}; tags = Q.expand_locks({x.strip() for x in by[k]['media'].get('tags') or [] if isinstance(x, str)}) if up else set()
            up = {f: v for f, v in up.items() if not {'lock_all', 'lock_metadata', f'lock_{f}'} & tags and f not in (A.MANUAL_FIELDS.get(k) or {})}
            if up and (dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, m.get('title'), up, full(by[k]['id'])['media']['metadata'], 'clean_title879')): st['clean_title'] = st.get('clean_title', 0) + 1
        except Exception as e: logging.warning(f"   📚 '{k}': blanks failed ({type(e).__name__}: {e})")
    if new != kept and not dry and not A.DRY_RUN: A.rw_json(path, new)
    A.CLEAN_TITLE879.clear(); A.CLEAN_TITLE879.update(new)


def number_plan880(rows):
    """F880: {key: (series, new number or None, why)} - numbers only the whole series shows to be wrong, across audiobooks and e-books:
    1. 'Ascendance of a Bookworm' 1.1, 1.2, 1.3, then 4 ... 33: a part.volume number whose place 1-3 is free, whose next volume counts on from it and whose folder
       says 1, 2, 3 is that volume. 2. 'Elfenkoenigin' #4 beside 'Elfenlied' #4: another book holds the number, the book's folder and Hardcover both say 5 and 5 is
       free. 3. a collected edition on a single volume's number ('The Lord of the Rings' #1 beside 'The Fellowship of the Ring', 'Collected Joe Abercrombie'): none. A volume
       that is called like its series ('Die Zwerge' beside 'The Dwarves') is one only when Hardcover counts it as '#1-3'.
    rows [(key, title, folder number, Hardcover's number, [(series, number)])]."""
    grp, out, ser_ = {}, {}, {x[0]: x[4] for x in rows}
    for k, t, fo, hc, ser in rows:
        for n, q in ser:
            if q := num(q): grp.setdefault(series_key732(n), []).append((k, core_title(t), num(fo), num(hc), n, q, t))
    for sk, g in grp.items():
        at = {}
        for x in g: at.setdefault(x[5], set()).add(x[1])
        parts = {x[5] for x in g if re.fullmatch(r'\d+\.\d+', x[5]) and x[5].startswith('1.')}; m_ = len(parts)
        if m_ >= 2 and parts == {f'1.{i}' for i in range(1, m_ + 1)} and not {str(i) for i in range(1, m_ + 1)} & set(at) and str(m_ + 1) in at and str(m_ + 2) in at and all(x[2] == x[5][2:] for x in g if x[5] in parts and x[2]):
            for x in g:
                if x[5] in parts and x[2]: out[x[0]] = (x[4], x[5][2:], f'volume {m_ + 1} follows')
        for k, c, fo, hc, n, q, t in g:
            if k in out or len(at[q]) < 2: continue
            # F1502: 34 (folder and Hardcover) is the number of 'Thud!' in its other series 'Discworld', not in 'Discworld: Ankh-Morpork City Watch'
            if fo and fo == hc != q and '-' not in fo and not at.get(fo, set()) - {c} and not any(num(b) == fo and series_key732(a) != sk for a, b in ser_[k]): out[k] = (n, fo, f"another book is #{q}; folder and Hardcover say #{fo}")
            elif q == '1' and ('-' in hc if series_key732(t) == sk else re.match(r'(?i)collected\s', t) and (not hc or '-' in hc)) and len(at) >= 3 and any(re.fullmatch(r'\d+', z) and z != '1' for z in at) \
                    and any(series_key732(z) != sk for z in at[q] - {c}): out[k] = (n, None, "a collected edition on another book's number")
    # both editions of a book get the same
    ti = {(series_key732(n), core_title(t), num(q)): out[k] for k, t, _, _, ser in rows if k in out for n, q in ser if n == out[k][0]}
    for k, t, _, _, ser in rows:
        for n, q in ser:
            if k not in out and (v := ti.get((series_key732(n), core_title(t), num(q)))): out[k] = (n, *v[1:])
    return out


def omnibus935(rows):
    """F935 ('The Many Lives of Stephen Leeds' = 'An omnibus collection of Legion, Legion: Skin Deep and Legion: Lies of the Beholder', Audible's Legion #4): the subtitle
    names two or more parts, each called like the series, and the book's own number is the one after them -> the range '1-3', on the other edition too.
    rows [(key, title, subtitle, [(series, number)])] -> as number_plan880."""
    out, ti = {}, {}
    for k, t, s, ser in rows:
        m = re.search(r'(?i).*\b(?:omnibus|collection|containing|contains|collects|includes)\b(?:\s+of\b)?(?:\s+(?:the\s+)?(?:novellas|novels|books))?\s*:?\s+(.+)$', str(s or ''))
        p_ = [x.strip() for x in re.split(r',\s+(?:and\s+)?|\s+(?:and|&)\s+', m[1]) if x.strip()] if m else []
        for n, q in ser if len(p_) >= 2 else ():
            if all(re.match(rf'(?i){re.escape(n)}(?:$|[:\s])', x) for x in p_) and len({fold(x) for x in p_}) == len(p_) and num(q) == str(len(p_) + 1): ti[(series_key732(n), core_title(t), num(q))] = f'1-{len(p_)}'
    for k, t, _, ser in rows:
        for n, q in ser:
            if v := ti.get((series_key732(n), core_title(t), num(q))): out[k] = (n, v, 'the collected parts the subtitle names')
    return out


def omnibus992(rows):
    """F992 (stock reading 2026-12-23): a title made of the titles of its series' volumes ('A / B', 'A & B', 'A, B and C', also behind the series' name) is their omnibus and
    gets their range - every part is a volume with a whole number here and they follow each other. An existing range stays. A number 0 is none for such a book, also when its parts
    have a gap; a real prequel #0 is no combination of titles. rows and result as omnibus935."""
    vol, out = {}, {}
    for _, t, _, ser in rows:
        for n, q in ser:
            q = num(q)
            if re.fullmatch(r'[1-9]\d*', q): vol.setdefault(series_key732(n), {}).setdefault(_n759(t), set()).add(int(q))
    for k, t, _, ser in rows:
        for n, q in ser:
            v, q = vol.get(series_key732(n)) or {}, num(q)
            if len(v) < 2 or re.search(r'\d\s*[-–]\s*\d', str(q)): continue
            for x in dict.fromkeys((t, re.sub(rf'(?i)^{re.escape(n)}\s*(?::|\s[-–])\s*', '', t))):
                hit = None
                for sep in (r'\s*/\s*', r'\s*(?:[,;/+]|\s[-–]\s)\s*(?:(?:and|und|&)\s+)?|\s+(?:and|und|&|\+)\s+'):
                    p = [_n759(y) for y in re.split(sep, x) if y.strip()]
                    if len(p) >= 2 and len(set(p)) == len(p) and all(y in v and len(v[y]) == 1 for y in p): hit = sorted(next(iter(v[y])) for y in p); break
                if hit: break
            if not hit: continue
            if hit == list(range(hit[0], hit[0] + len(hit))): out[k] = (n, f'{hit[0]}-{hit[-1]}', 'the title names these volumes of the series')
            elif q == '0': out[k] = (n, None, 'an omnibus has no number 0')
    return out


def omnibus1088(rows):
    """F1088 ('Dämonenblut / Nachtfeuer / Perlmond', Audible's 'Die Chroniken von Waldsee Trilogie 1-3' as subtitle and #5 as number): Audible's own text names the series and the range, and the
    title has as many parts -> the range, on the other edition too. rows [(key, title, Audible's title and subtitle, [(series, number)])] -> as omnibus935."""
    ti, out = {}, {}
    for _, t, raw, ser in rows:
        p = [x for x in re.split(r'\s+/\s+', str(t)) if x.strip()]
        for n, _ in ser if len(p) >= 2 and raw else ():
            m = re.search(rf'(?i)(?<!\w){re.escape(n)}\W+(?:(?:the|die)\s+)?(?:(?:trilog(?:y|ie)|duolog(?:y|ie)|tetralog(?:y|ie)|quartett?|books?|volumes?|vols?\.?|b(?:and|ände|d\.?)|teile?|parts?)\s+)?(\d{{1,2}})\s*[-–]\s*(\d{{1,2}})(?![\d.])', raw)
            if m and int(m[2]) - int(m[1]) + 1 == len(p): ti[(series_key732(n), fold(t))] = f'{int(m[1])}-{int(m[2])}'
    for k, t, _, ser in rows:
        for n, q in ser:
            if (v := ti.get((series_key732(n), fold(t)))) and num(q) != v: out[k] = (n, v, "the range Audible's subtitle names")
    return out


def other_count1500(rows, said, same, held):
    """F1500 (2026-12-25, 'The Lost Stories' came as Ranger's Apprentice #11, the number of 'The Royal Ranger: A New Beginning'; 12 and 13 stand here, too): two books of one series on ONE number because two sources count it differently.
    Hardcover has The Lost Stories as 11, Audible's list has the thirteen novels as 1 - 13 and The Lost Stories without a number. The source decides that lists EVERY book on the number, gives it to exactly one of them and
    counts at least three other volumes here like the library (one, when only new books would lose the number: a trilogy) and none otherwise; the others get the number it (or another such source) names, else none. Two such sources that give the number to different books: nothing.
    F1501: no source decides and all but one are new books: a new one does not get the number the older book has, unless a source gives it to both or names the new one and does not give it to the older one. All came within NEW_BOOK_DAYS of
    each other (one import run: the order of the files decides nothing, not even when the first of them stops being 'new'): only the one a source names keeps it. A book that lost the number before ('lost') has no claim on it.
    A list that counts our other volumes otherwise (another series with the same title) is no claim of the older book; what it names for the new one still protects that one.
    By author and language (Harry Potter in two languages, two 'Inheritance'). rows [{k, l: audio or e-book, t, la, au, ser: [(series, number)], new, at: added (ms), lost: {series keys}}]; said(row, series) -> {source: number, '' = listed without one};
    same(a, b): one work; held(row, number, loses): not to be touched (yours, an omnibus, a part of a split volume). -> as number_plan880"""
    Q, grp, out = __import__('abs_series'), {}, {}
    for r in rows:
        for n, q in r['ser'] if r['au'] else ():
            if re.fullmatch(r'\d+(?:\.\d+)?', q := num(q)) and series_key732(n) and not Q.umbrella_series692(n) and not Q.franchise_series692(n): grp.setdefault((series_key732(n), r['la'], surname(r['au'][0])), {}).setdefault(q, []).append((r, n))
    for at in grp.values():
        for q, xs in at.items():
            if len({fold(r['t']) for r, _ in xs}) < 2: continue
            works = []
            for x in xs:
                w = [w for w in works if any(same(x[0], y[0]) for y in w)]; works = [w_ for w_ in works if w_ not in w] + [[x, *(y for w_ in w for y in w_)]]
            if not any(sum(any(r['l'] == l for r, _ in w) for w in works) > 1 for l in {r['l'] for r, _ in xs}) or any(held(r, q, False) for r, _ in xs): continue
            of = lambda w: {s: v.pop() for s in {s for r, n in w for s in said(r, n)} if len(v := {said(r, n)[s] for r, n in w if s in said(r, n)}) == 1}
            v_, oth, win, z_ = [of(w) for w in works], [(p, said(r, n)) for p, ys in at.items() if p != q for r, n in ys], set(), [set() for _ in works]
            for s in set.intersection(*map(set, v_)):
                if [v[s] for v in v_].count(q) != 1 or any(a.get(s) and a[s] != p for p, a in oth): continue
                i_ = next(i for i, v in enumerate(v_) if v[s] == q)
                if len({p for p, a in oth if a.get(s) == p}) < (1 if all(r['new'] for i, w in enumerate(works) if i != i_ for r, _ in w) else 3): continue
                win.add(i_); [z.add(v[s]) for z, v in zip(z_, v_) if v[s]]
            if len(win) == 1:
                i_ = win.pop(); ok_ = lambda w, z, h: len(z) == 1 and re.fullmatch(r'\d*[1-9]\d*(?:\.\d+)?|0\.\d+', y := next(iter(z))) and h in (None, q, y) and all(same(a, r) for a, _ in at.get(y, ()) for r, _ in w)
                # its number at that source: never a 0 (= none known), one Hardcover contradicts or one another book here has ('Museum of Wonders': Audible 6.5, Hardcover 7)
                lose = [(w, next(iter(z)) if ok_(w, z, v_[i].get('hardcover')) else None, f"'{works[i_][0][0]['t']}' is #{q} in the list that counts like the library") for i, (w, z) in enumerate(zip(works, z_)) if i != i_]
            elif win: continue
            else:
                live = [w for w in works if not any(series_key732(n) in r.get('lost', ()) for r, n in w)]
                if len(live) < 2: continue
                other_ = {s for s in {s for v in v_ for s in v} if any(a.get(s) and a[s] != p for p, a in oth) and not any(a.get(s) == p for p, a in oth)}; works = live
                v_ = [of(w) for w in works]; named = [i for i, v in enumerate(v_) if q in v.values()]
                said_q, at_ = [i for i in named if any(x == q and s not in other_ for s, x in v_[i].items())], [min(r['at'] for r, _ in w) for w in works]; i_ = at_.index(min(at_))
                if sum(not all(r['new'] for r, _ in w) for w in works) > 1: continue  # two books of the stock
                if any(a - at_[i_] < A.NEW_BOOK_DAYS * 864e5 for i, a in enumerate(at_) if i != i_):
                    if len(named) != 1 or named != said_q: continue  # they came together and no source names the number for exactly one of them
                    i_ = said_q[0]
                o_, has = v_[i_], i_ in said_q
                lose = [(w, None, f"'{works[i_][0][0]['t']}' has #{q}") for i, (w, v) in enumerate(zip(works, v_)) if i != i_ and all(r['new'] for r, _ in w) and (has or q not in v.values()) and not any(v.get(s) == q for s in o_)]
            for w, z, why in lose:
                if not any(held(r, q, True) for r, _ in w): out.update({r['k']: (n, z, why) for r, n in w if r['k'] not in out})
    return out


def number_pass880(books, dry, st, only=None):
    """only (F1500, new audiobooks at the end of their own run): the ids that may be written, for two countings alone."""
    A.journal_last('', 'series'); Q = __import__('abs_series'); path = os.path.join(A.SCRIPT_DIR, 'number880.json'); kept = A.rw_json(path, track=False) or {}; rows, by = [], {}
    def hc_(k, ser, own):
        c = str((((A.RESULTS.get(k) or {}).get('compare') or {}).get('Reihe') or ['', '', ''])[-1]); m = re.search(r'#(\d+(?:\.\d+)?(?:\s*[-–]\s*\d+)?)\s*$', c); sp = (A.HC_CACHE.get(k) or {}).get('sp') or []
        if m and series_key732(c[:m.start()]) in ser: return re.sub(r'\s*–\s*|\s+-\s*|-\s+', '-', m[1])
        if len(sp) > 1 and sp[1] and series_key732(sp[0]) in ser: return str(sp[1])
        if not own: return ''
        c = str(((answer_get855(key863(A.hc_facts(k).get('id'))) or {}).get('b') or ['', ''])[-1]); m = re.search(r'#(\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?)\s*$', re.sub(r'\s*[-–]\s*(?=\d+(?:\.\d+)?\s*$)', '-', c))  # kept answer only, no request
        return m[1] if m and series_key732(c[:m.start()]) in ser else ''
    # the listing glues a series without a number to the next one ('Elfhame, The Stolen Heir Duology #2'); the entry itself knows the name: without it (the library's names did not come) the entry went and the number came back every other run
    names_ = lambda l_, e: (lib_series_names732(l_) or frozenset()) | {str(e['n']).lower()} if isinstance(e, dict) and e.get('n') else lib_series_names732(l_)
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = it; e_ = kept.get(k) or {}
        ser = [(n, (e_['bad'] if e_ and series_key732(n) == series_key732(e_['n']) and num(q) == num(e_['q']) else q)) for n, q in A.split_series_name(m.get('seriesName') or '', names_(l_, e_)) if n]  # as it was: the series is judged as a whole
        fo = re.match(r'0*(\d+(?:\.\d+)?(?:-\d+)?)\s+-\s', str(it.get('path') or '').rstrip('/').split('/')[-1])
        rows.append((k, str(m.get('title') or ''), fo[1] if fo else '', hc_(k, {series_key732(n) for n, _ in ser}, any(num(q) == '1' and series_key732(n) == series_key732(m.get('title')) for n, q in ser)), ser))
    # a book that has the number keeps its entry: Hardcover's kept answer may be gone for a while, then every source would write the old number back
    new = {k: e for k, e in kept.items() if k in by and isinstance(e, dict) and any(series_key732(n) == series_key732(e.get('n')) and num(q) == num(e.get('q')) for n, q in A.split_series_name(by[k]['media']['metadata'].get('seriesName') or '', names_(k.split('_', 1)[0], e)))}
    if only is not None: new = {**{k: e for k, e in kept.items() if k not in by}, **new}  # a library that did not answer in the run of one book loses nothing
    o_ = [(k, t, by[k]['media']['metadata'].get('subtitle'), ser) for k, t, _, _, ser in rows]
    raw_ = lambda k: ' / '.join(str(a_.get(f) or '') for f in ('title_raw', 'subtitle_raw')) if (A.RESULTS.get(k) or {}).get('status') == 'ok' and (a_ := (A.SOURCE_STATE.get(k) or {}).get('aud') or {}) else ''
    p880_ = {**number_plan880(rows), **omnibus992(o_), **omnibus935(o_), **omnibus1088([(k, t, raw_(k), ser) for k, t, _, _, ser in rows])}
    def ser_(k, ser):
        """F1500 sees the numbers the rules above give ('Elfenkönigin' #5, not its old #4 beside 'Elfenlied'); its own cases as they came."""
        e = kept.get(k) or {}; ser = ser if e.get('f') == 1500 or not e else [(n, e.get('q') if series_key732(n) == series_key732(e['n']) and num(q) == num(e['bad']) else q) for n, q in ser]
        return [(n, p880_[k][1] if k in p880_ and series_key732(n) == series_key732(p880_[k][0]) else q) for n, q in ser]
    lists, tags_ = {}, lambda k: Q.expand_locks({x.strip() for x in by[k]['media'].get('tags') or [] if isinstance(x, str)})
    @functools.cache
    def said_(k, n):
        """F1500: what the kept answers say about this book: Audible's own (verified edition), Audible's series lists (by ASIN and by title), Hardcover's number in this series. No request."""
        if not lists:
            lists.update(a={}, t={})
            for c, e in A._members_file_cache().items():
                for x in (e.get('members') or []) if isinstance(e, dict) and str(c).startswith('v2|') else ():
                    for y, d in ((x.get('asin'), lists['a']), *((fold(z), lists['t']) for z in {str(x.get('title') or ''), str(x.get('title') or '').partition(': ')[2]})):
                        if y: d.setdefault(y, {}).setdefault(c.rsplit('|', 1)[-1], set()).add(num(x.get('num')))
        m = by[k]['media']['metadata']; t = str(m.get('title') or ''); a = (A.SOURCE_STATE.get(k) or {}).get('aud') or {}; a = a if (A.RESULTS.get(k) or {}).get('status') == 'ok' and a.get('asin') and a['asin'] == m.get('asin') else {}; v = {}
        for x in (a.get('meta_raw') or {}).get('series') or []: v.setdefault(x.get('asin') or fold(x.get('name')), set()).add(num(x.get('part')))
        for d in (lists['a'].get(m.get('asin')) or {}, *(lists['t'].get(fold(z)) or {} for z in {t, t.partition(': ')[2] if series_key732(t.partition(': ')[0]) == series_key732(n) else t})):
            for s, z in d.items(): v.setdefault(s, set()).update(z)
        h = hc_(k, {series_key732(n)}, True)
        return {**{s: next(iter(z - {''}), '') for s, z in v.items() if len(z - {''}) < 2}, **({'hardcover': num(h)} if h else {})}
    id_ = lambda k: A.hc_facts(k).get('id')
    @functools.cache
    def forms_(t):
        """The whole title and what it may be called alone: 'Red Country' = 'Red Country: A First Law Novel', 'Das Geheimnis der Großen Schwerter 1: Der Drachenbeinthron', 'The Color of Magic' = 'Colour of Magic'."""
        n_ = lambda x: re.sub(r'^(?:the|a|an|der|die|das) (?=.)', '', fold(x)); h, _, z = (b := re.sub(r'\s*[(\[][^)\]]*[)\]]', '', t)).partition(': '); return n_(b) or fold(t), {n_(h), n_(z)} - {''}
    one_ = lambda a, b: a[0] == b[0] or a[0] in b[1] or b[0] in a[1]
    dir_ = functools.cache(lambda k: folder_key739(by[k].get('path')))
    same_ = lambda a, b: one_(forms_(a['t']), forms_(b['t'])) or a['l'] != b['l'] and bool(dir_(a['k'])) and dir_(a['k']) == dir_(b['k']) or bool(id_(a['k'])) and id_(a['k']) == id_(b['k']) or a['la'] == b['la'] and max(A.title_similarity(a['t'], b['t']), A.title_similarity(forms_(a['t'])[0], forms_(b['t'])[0])) >= 0.85
    def held_(r, q, loses):
        k, t = r['k'], r['t']; m = by[k]['media']['metadata']
        if loses: return 'series' in (A.MANUAL_FIELDS.get(k) or {}) or bool((A.OVERRIDES.get(k) or {}).get('ignore') or A.user_series901(k) or left_alone915(k) or {'lock_all', 'lock_series', 'lock_metadata'} & tags_(k)) \
            or q in {num(a or b) for a, b in RE_VOL915.findall(t)}  # 'Overlord, Vol. 1' beside 'Overlord: The Undead King': its own title says that it is the first
        return ' / ' in t or A.is_boxset_title(t) or A.is_boxset_subtitle(m.get('subtitle')) or bool(RE_OMNI759.search(t) or {num(a or b) for a, b in RE_VOL915.findall(t)} - {q}) or edition1484(k, t, r['la']) == 'split'
    r_ = [{'k': k, 'l': k.split('_', 1)[0] in A.LIBRARY_IDS, 't': t, 'la': lang_of(by[k]['media']['metadata'].get('language')), 'au': author_list732(by[k]['media']['metadata'].get('authorName')), 'ser': ser_(k, ser), 'new': FR.fresh1382(by[k].get('addedAt')), 'at': float(by[k].get('addedAt') or 0), 'lost': {series_key732(new[k]['n'])} if k in new and new[k].get('f') == 1500 else ()} for k, t, _, _, ser in rows]
    count_ = other_count1500([r for r in r_ if not by[r['k']].get('isMissing')], lambda r, n: said_(r['k'], n), same_, held_)
    # the number is free again (the other book is gone, has another one or is now the one to lose it): the entry goes, a source may give it back
    for k in [k for k, e in new.items() if e.get('f') == 1500 and k in by and k not in count_]:
        me = next(r for r in r_ if r['k'] == k)
        if not any(series_key732(n) == series_key732(new[k]['n']) and num(q) == num(new[k]['bad']) and not same_(me, r) for r in r_ if r['k'] != k and r['k'] not in count_ for n, q in r['ser']): del new[k]
    # a number a source named stays when that source is silent for a while
    # one entry per book: the second series of the same book does not push the first one out (its number would come back, and so on)
    count_ = {k: v for k, v in count_.items() if (v[1] or not (new.get(k) or {}).get('q')) and series_key732((new.get(k) or {'n': v[0]})['n']) == series_key732(v[0])}
    for k, (n, q, why) in {k: v for k, v in count_.items() if k.split('_', 1)[1] in only and k not in p880_}.items() if only is not None else {**count_, **p880_}.items():
        try:
            f_ = full(by[k]['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags or 'series' in (A.MANUAL_FIELDS.get(k) or {}): continue
            cur = [{'name': x['name'], 'sequence': x.get('sequence')} for x in em.get('series') or [] if x.get('name')]; hit = [x for x in cur if series_key732(x['name']) == series_key732(n)]
            if not hit: continue
            old = (kept.get(k) or {}).get('bad') if num(hit[0]['sequence']) == num(q) else hit[0]['sequence']
            if old is not None: new[k] = {'n': hit[0]['name'], 'q': q, 'bad': old, **({'f': 1500} if count_.get(k) == (n, q, why) else {})}
            if num(hit[0]['sequence']) == num(q): continue
            want = [{**x, 'sequence': q} if x is hit[0] else x for x in cur]
            if A.listing_value('series', want) in A._UNDONE_VAL.get((k, 'series'), ()): new.pop(k, None); continue
            if dry and not A.DRY_RUN or A.abs_update(by[k]['id'], k, em.get('title'), {'series': want}, em, 'number880'):
                st['series'] = st.get('series', 0) + 1; logging.info(f"   🔢 '{em.get('title')}': {n} #{old} -> {'#' + q if q else 'no number'} ({why})")
        except Exception as e: logging.warning(f"   🔢 '{k}': number failed ({type(e).__name__}: {e})")
    if new != kept and not dry and not A.DRY_RUN: A.rw_json(path, new)
    A.NUMBER880.clear(); A.NUMBER880.update(new)


def witness1403(ids, wrong, right, title):
    """F1403: who else says that the author is called right and not wrong? The lettering on the cover of one of the editions (the kept one, else the picture is read now), or two other works by him here and none by
    the other name. ids: the ABS ids of the book's editions. -> the witness in words, or ''"""
    CT._bind(); w_, r_ = f' {CT.fold(wrong)} ', f' {CT.fold(right)} '; said = False
    for i in ids:
        try:
            e = CT.store(); x = e['x'].get((e['i'].get(i) or ['', ''])[1]) or ((d_ := _abs_cover763(i)) and CT.lettering(d_)) or {}
        except Exception: continue
        t = f" {CT.fold(' '.join(str(l_[0]) for l_ in x.get('x') or []))} "
        if w_ in t: return ''
        said = said or r_ in t
    if said: return 'the cover'
    o_ = lambda n: _AUTH1383.get(str(n).lower(), set()) - {core_title(title)}
    return f'{len(o_(right))} other books' if len(o_(right)) >= 2 and not o_(wrong) else ''


def typo_hc1403(targets, authors, book):
    """F1403 ('War of Secrets' by 'Phill Kelly' in file, folder and at Audible; Hardcover: 'Phil Kelly', refused): a Hardcover book of exactly our title whose author is ours but for one letter, and a witness has his form."""
    global A
    A = A or FR.mod(); t_ = fold(book.get('title')); p_ = [(a, b) for a in authors or [] for b in A.hc_authors(book) if b and FR.typo_name1403(a, b)] if t_ and t_ in {fold(t) for t in targets or [] if t} else []
    i_ = str(A.HC_CTX.get('key') or '').partition('_')[2]
    return bool(p_ and i_) and any(A.name_key(a) in A.TYPO1403 or witness1403([i_], a, b, targets[0]) for a, b in p_)


def typo_pass1403(rows, put, dry):
    """F1403 on the stock, beside Hardcover's kept author lists: both editions of the book get the right name. It is kept (author_typo1403.json): the folder and Audible go on saying the other one.
    rows [(library, item, title, Hardcover's title, Hardcover's authors, our authors)] of the e-books"""
    n0 = dict(A.TYPO1403)
    for l_, it, t, ht, theirs, ours in rows:
        if fold(t) != fold(ht) or not (p_ := [(a, b) for a in ours for b in theirs if b not in ours and FR.typo_name1403(a, b)]): continue
        a, b = p_[0]; tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path')))); both = [(l_, it), *([tw] if tw else [])]
        if len(p_) > 1 or not (w := (A.TYPO1403.get(A.name_key(a)) or {}).get('w') or witness1403([x['id'] for _, x in both], a, b, t)): continue
        A.TYPO1403[A.name_key(a)] = {'a': a, 'b': b, 't': t, 'w': w}
        for lib, x in both:
            try:
                au = [y['name'] for y in full(x['id'])['media']['metadata'].get('authors') or [] if y.get('name')]
                if a in au and b not in au: put(x, f"{lib}_{x['id']}", {'authors': [{'name': b if y == a else y} for y in au]}, 'author_typo1403', f"author '{a}' -> '{b}' (Hardcover and {w})")
            except Exception as e: logging.warning(f"   📚 '{t}': author not written ({type(e).__name__}: {e}) - again next run")
    if A.TYPO1403 != n0 and not dry and not A.DRY_RUN: A.rw_json(os.path.join(A.SCRIPT_DIR, 'author_typo1403.json'), dict(A.TYPO1403))


def people_pass871(ebooks, audio, dry, st):
    """F871-F874 on the whole stock, from the listing; only what is written is read in full."""
    Q = __import__('abs_series'); ids, todo = {}, []; eb_ = {f"{l_}_{x_['id']}" for l_, x_ in ebooks}
    def put(it, k, up, src, what):
        f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)}); fld = next(iter(up))
        if {'lock_all', 'lock_metadata', f'lock_{fld}'} & tags or fld in (A.MANUAL_FIELDS.get(k) or {}): return False
        if fld == 'narrators' and em.get('narrators') or fld == 'title' and em.get('title') == up['title']: return False
        if dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), up, em, src):
            st['people'] = st.get('people', 0) + 1; logging.info(f"   📚 '{em.get('title')}': {what}"); return True
        return False
    try: known = library_authors872(dict.fromkeys(l_ for l_, _ in [*ebooks, *audio]))
    except Exception as e: known = set(); logging.warning(f"   📚 Author names of the libraries not listed ({type(e).__name__}) - joined names next run")
    joined = [a for a in known if joined_author872(a, known)]
    for l_, it in [*ebooks, *audio] if joined else ():
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"
        try:
            if not any(a in str(m.get('authorName') or '') for a in joined): continue
            au = [a['name'] for a in full(it['id'])['media']['metadata'].get('authors') or [] if a.get('name')]
            if not any(a in joined for a in au) or (own := file_authors871(it) if k in eb_ else []) is None: continue  # the file is not read yet: next run
            new = split_authors872(au, own, known)
            if new: put(it, k, {'authors': [{'name': a} for a in new]}, 'joined_author872', f'one author entry {au} -> {new}')
        except Exception as e: logging.warning(f"   📚 '{m.get('title')}': author split failed ({type(e).__name__}: {e})")
    for l_, it in audio:
        m = (it.get('media') or {}).get('metadata') or {}
        if m.get('narratorName') or m.get('narrators'): continue
        try:
            n = file_narrator873([(a.get('metadata') or {}).get('filename') for a in full(it['id'])['media'].get('audioFiles') or []])
            if n: put(it, f"{l_}_{it['id']}", {'narrators': n}, 'file_narrator873', f"narrator {', '.join(n)} (named in the file's name)")
        except Exception as e: logging.warning(f"   📚 '{m.get('title')}': narrator failed ({type(e).__name__}: {e})")
    for l_, it in ebooks:
        if str(h_ := (A.HC_CACHE.get(f"{l_}_{it['id']}") or {}).get('id') or '').isdigit(): ids[f"{l_}_{it['id']}"] = int(h_)
    ab_ = {f"{l_}_{x_['id']}": int(h_) for l_, x_ in audio if FR.fresh1382(x_.get('addedAt')) and str(h_ := A.hc_facts(f"{l_}_{x_['id']}").get('id') or '').isdigit()}  # F1480
    hc_, all_ = hc_books871([*ids.values(), *ab_.values()]); caps, open_, same_ = {}, 0, []
    for l_, it in ebooks:
        k = f"{l_}_{it['id']}"; m = (it.get('media') or {}).get('metadata') or {}; t_, au_ = hc_.get(ids.get(k)) or ('', []); ours = author_list732(m.get('authorName')); t = str(m.get('title') or '')
        if not t_: continue
        if core_title(t_) != core_title(t) and A.title_similarity(t, t_) < 0.8: todo.append({'library': l_, 'item': it['id'], 'what': 'title', 'ours': t, 'hardcover': t_, 'path': it.get('relPath')}); continue
        try: n_ = better_title875(t, t_, lambda: (file_opf871(it) or {}).get('t'))
        except Exception: n_ = None
        if n_: caps[(re.sub(r"['’‘]", '', t).lower(), surname(ours[0]) if ours else '')] = n_  # F874 / F875
        same_.append((l_, it, t, au_, ours))
    try: typo_pass1403([(l_, it, t, hc_[ids[f"{l_}_{it['id']}"]][0], au_, ours) for l_, it, t, au_, ours in same_ if au_], put, dry)
    except Exception as e: logging.warning(f"   📚 Misspelled authors: failed ({type(e).__name__}: {e})")
    for l_, it, t, au_, ours in same_:  # after the titles: these open the most files (at most OPF_MAX871 per run)
        if au_ and missing_authors871(ours, au_, au_):  # without the file first: a pen name / publisher opens no file
            try: own = file_authors871(it); add = missing_authors871(ours, au_, own or [])
            except Exception: own, add = None, []
            open_ += own is None
            if add: todo.append({'library': l_, 'item': it['id'], 'what': 'authors', 'title': t, 'ours': ours, 'hardcover': au_, 'add': add, 'path': it.get('relPath')})
        if au_ and ours and not {person_key871(a) for a in ours} & {person_key871(a) for a in au_}: todo.append({'library': l_, 'item': it['id'], 'what': 'other author', 'title': t, 'ours': ours, 'hardcover': au_, 'path': it.get('relPath')})
    for l_, it in [*audio, *ebooks]:
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; t = str(m.get('title') or ''); au = author_list732(m.get('authorName'))
        if n := caps.get((re.sub(r"['’‘]", '', t).lower(), surname(au[0]) if au else '')):
            try:
                if put(it, k, {'title': n}, 'title_spelling875', f"title -> '{n}' (Hardcover's title)"): A.SAME_TITLE867[k] = {**e_, 't': n} if (e_ := A.SAME_TITLE867.get(k) or {}).get('s') else {'t': n, 'b': t, 's': ''}
            except Exception as e: logging.warning(f"   📚 '{t}': title failed ({type(e).__name__}: {e})")
    if not dry and not A.DRY_RUN:
        if A.SAME_TITLE867 != (A.rw_json(os.path.join(A.SCRIPT_DIR, SAME_FILE867), track=False) or {}): A.rw_json(os.path.join(A.SCRIPT_DIR, SAME_FILE867), dict(A.SAME_TITLE867))
        if all_: A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_people_check871.json'), todo)
    try: credits_pass1640(ebooks, audio, {k: hc_[i][1] for k, i in ids.items() if i in hc_}, set(ids), put)  # F1640
    except Exception as e: logging.warning(f"   📚 Translators / illustrators as authors: failed ({type(e).__name__}: {e})")
    try: co_pass889(ebooks, audio, {k: hc_[i][1] for k, i in [*ids.items(), *ab_.items()] if i in hc_}, put, dry)
    except Exception as e: logging.warning(f"   📚 Missing co-authors: failed ({type(e).__name__}: {e})")
    save_opf871(dry, {x_['id'] for _, x_ in ebooks})
    logging.info(f"   📕 Titles and authors against Hardcover: {len(hc_)} of {len(ids)} e-books, {len(todo)} to read (ebook_people_check871.json{'' if all_ else ' kept: not everything answered'}){f', {open_} files still to be looked into' if open_ else ''}")


def credits_pass1640(ebooks, audio, hc, asked, put):
    """F1640 - F1642 (first_credits.py): the further author of a NEW e-book (fresh1190: still on the cache disk) who is its translator / illustrator, or the web name the other volumes stand here without. Before co_pass889. hc: {key: Hardcover's authors of the book},
    asked: the keys that have a Hardcover book - one without its answer waits for the next run (an outage is no 'no'). The pairs of the stock stay as they are; a file that could not be read is noted in the file's record (again after a day)."""
    P = person_key871; md = lambda it: (it.get('media') or {}).get('metadata') or {}; all_ = []
    for l_, it in [*ebooks, *audio]:
        if not it.get('isMissing'): all_.append((f"{l_}_{it['id']}", core_title(md(it).get('title')), author_list732(md(it).get('authorName')), {s for n, _ in A.split_series_name(md(it).get('seriesName') or '', lib_series_names732(l_)) if (s := series_key732(n))}))
    ser_ = {k: s for k, _, _, s in all_}
    for l_, it in ebooks:
        k = f"{l_}_{it['id']}"; m = md(it); au = author_list732(m.get('authorName')); f_ = folder_ref733(it)
        if len(au) < 2 or it.get('isMissing') or not f_ or not fresh1190(it) or out1105(k) or k not in ser_ or k in asked and k not in hc or not any(P(a) == P(f_[0]) for a in au) or A.journal_last(k, 'authors') and (A.journal_last(k, 'authors') or {}).get('source') in ('co_author889', 'first_credits1640') \
                or str(it['media'].get('ebookFormat') or 'epub').lower() != 'epub': continue
        try:
            t = core_title(m.get('title')); oth = [(x, a, s) for x, t2, a, s in all_ if x != k and t2 != t]; fold_ = P(f_[0]); more = [a for a in au if P(a) != fold_]
            kept = lambda n: any({P(n), fold_} <= {P(a) for a in v} for x, v in ((x, a) for x, _, a, _ in all_) if x != k)  # the library has the two together: another volume or the audiobook of this one
            if all(kept(n) for n in more): continue
            load_opf871(); file_opf871(it); e = (_OPF871['d'] or {}).get(it['id'])
            if e is None or time.time() - e.get('tpf', 0) < 86400: continue
            if (text := epub_text889(it['id'])) is None: e['tpf'] = int(time.time()); e['tpn'] = e.get('tpn', 0) + 1; _OPF871['changed'] = True; continue
            gen = [*(m.get('genres') or []), *(g[0] for g in (A.HC_CACHE.get(k) or {}).get('gva') or [] if g)]; mates = {t2: a for x, t2, a, s in all_ if x != k and t2 != t and s & ser_[k]}
            new, why = FC.off1640(au, f_[0], text, lambda rest, n: title_page1190(text, rest, n, m.get('title') or ''), hc.get(k) or (), kept, gen, P), 'the first pages know the others as translator / illustrator'
            if (n_ := FC.handle1641(new or au, f_[0], list(mates.values()), text, lambda n: any(P(a) == P(n) for x, _, v, _ in all_ if x != k for a in v))): new, why = n_, 'a name from the web that the other volumes stand without' + (f', {why}' if new else '')
            if not new and A.HARDCOVER_ENABLED and not A.HC_STATE.get('disabled') and len(mates) >= 2 and any(P(a) == fold_ for a in hc.get(k) or ()) and not any(FC.RE_PICTURES1640.search(str(g)) for g in gen) and FC.silent1642(text, f_[0], more):
                no = [n for n in more if not any(P(a) == P(n) for x, _, v, _ in all_ if x != k for a in v) and not any(P(a) == P(n) for a in hc[k]) and len(n.split()) > 1 and sum(any(P(a) == fold_ for a in v) for v in mates.values()) >= 2 and FC.shelf_role1642(n, [b.get('contributions') for b in shelf762('a', [n])], P)]
                if no: new, why = [a for a in au if a not in no], 'an illustrator / translator on Hardcover, neither the book nor its record there names him'
            if new and put(it, k, {'authors': [{'name': a} for a in new]}, 'first_credits1640', f"authors {', '.join(au)} -> {', '.join(new)} ({why})"): m['authorName'] = ', '.join(new)
        except Exception as x: logging.warning(f"   📚 '{m.get('title')}': credits failed ({type(x).__name__}: {x})")


def removed889(k, name):
    """F889: this name does not come back to this book - you took it off (review list, undo, your own list) or Hardcover credits it here as illustrator / translator."""
    n = A.name_key(name); last = A.journal_last(k, 'authors') or {}; src = str(last.get('source') or ''); has = lambda v: n in {A.name_key((a.get('name') if isinstance(a, dict) else a) or '') for a in v or []}
    if n in {A.name_key(x) for x in A.user_dropped(k, 'authors')} or any(n in map(A.name_key, author_list732(v)) for v in A._UNDONE_VAL.get((k, 'authors'), ())): return True
    return src.startswith(('manual', 'applied:', 'review', 'book_page', 'ebook_roles783', 'first_credits1640')) and isinstance(last.get('new'), list) and not has(last['new'])


def co_pass889(ebooks, audio, hc, put, dry):
    """F889 on the stock: the e-books, then the audiobook of the same book. Title pages read are kept with the file's record (ebook_opf871.json). The audiobook
    decides (twin_step copies its list): what it does not take - a lock, your own list, an error - the e-book does not get either."""
    Q = __import__('abs_series'); ebooks, audio = ([x for x in L if not x[1].get('isMissing')] for L in (ebooks, audio)); A.journal_last('', 'authors')
    ebooks.sort(key=lambda x: -(x[1].get('addedAt') or 0))  # F1190: the title pages of the newest first
    by, rows, tw, read, texts, why = {f"{l_}_{it['id']}": it for l_, it in [*ebooks, *audio]}, [], {}, {}, {}, set(); side, role_, spell = {}, {}, {}
    md = lambda k: (by[k].get('media') or {}).get('metadata') or {}; P = person_key871; au_ = lambda k: author_list732(md(k).get('authorName')); lib = lambda k: k.split('_', 1)[0]
    series = lambda k: A.split_series_name(md(k).get('seriesName') or '', lib_series_names732(lib(k))); ser = lambda k: {s: q for n, q in series(k) if (s := series_key732(n))}
    held = lambda k: bool({'lock_all', 'lock_authors', 'lock_metadata'} & Q.expand_locks({x.strip() for x in by[k]['media'].get('tags') or [] if isinstance(x, str)}) or 'authors' in (A.MANUAL_FIELDS.get(k) or {}) or (A.OVERRIDES.get(k) or {}).get('ignore'))
    for k, v in A.SIDE_CREDIT868.items():
        for s in ser(k) if k in by else (): side.setdefault(s, set()).update(v)
    for k in by:
        for a in au_(k): c_ = spell.setdefault(A.name_key(a), {}); c_[a] = c_.get(a, 0) + 1
    lead = {A.name_key(a[0]) for k in by if (a := au_(k))}
    def role(n):  # an illustrator / translator elsewhere who leads no book here: the library task would take him off again (remove_role_credits)
        if n not in role_: role_[n] = A.name_key(n) not in lead and A.is_role_name(n)
        return role_[n]
    def barred(k, x, both, au):  # taken off, an illustrator elsewhere, or nobody could be written: no title page is read
        if any(removed889(b, x) for b in both) or role(x) and not any(same_person889(a, x) for a in au): return True
        return held(k) and (k not in tw or held(tw[k])) or k in tw and held(tw[k]) and P(x) not in {P(a) for a in au}
    for l_, it in ebooks:
        k = f"{l_}_{it['id']}"; m = md(k); t2, how = _same_twin(m, _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, it.get('path'))
        if not t2 and (t2 := hc_twin834(k, m)): how = 'hardcover'
        if t2 and (a := f"{t2[0]}_{t2[1]['id']}") in by:  # the audiobook twin_step copies from
            le, la = lang_of(m.get('language')), lang_of(md(a).get('language'))
            if (not le or not la or le == la or how == 'folder') and (core_title(md(a).get('title')) == core_title(m.get('title')) or twin_fits886(twin_md886((l_, it)), twin_md886((t2[0], by[a])), how, a, (folder_ref733(it) or ('',))[0])): tw[k] = a
        s_ = ser(k); ours, theirs, au = au_(k), hc.get(k) or [], au_(tw[k]) if k in tw else []; both = [x for x in (k, tw.get(k)) if x]
        no = set().union(*(side.get(s, ()) for s in s_), A.SIDE_CREDIT868.get(k) or ())
        for x in missing_authors871(ours, theirs, theirs):
            if barred(k, x, both, au): no.add(A.name_key(x))
        for b in both:  # taken off by you: the guard lets the audiobook's list through again
            if (e := A.CO_AUTHORS889.get(b)) and any(removed889(c, x) for c in both for x in e['a']): A.CO_AUTHORS889.pop(b)
        rows.append((k, str(m.get('title') or ''), ours, theirs, ((_OPF871['d'] or {}).get(it['id']) or {}).get('a') or [], au, s_, no))
    stock = [0]; wrong = {}
    def may1190(k):
        """The owner's disk rule: may F1190 open this file now?"""
        return str(by[k]['media'].get('ebookFormat') or 'epub').lower() == 'epub' and (fresh1190(by[k]) or stock[0] < STOCK1190 and night1190())
    def opened(k, n): stock[0] += n if not fresh1190(by[k]) else 0
    def known_opf(k): load_opf871(); e = _OPF871['d'].get(by[k]['id']) or {}; return 'a' in e and e.get('s') == [by[k].get('size'), by[k].get('mtimeMs')]
    def wrong_text(k):  # F1000: the file holds another book, its record proves nothing
        if 'd' not in wrong: wrong['d'] = (A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_content.json'), track=False) or {}).get('books') or {}
        return (wrong['d'].get(k) or {}).get('v') == 'wrong'
    def refused783(k, e, n, now, x):
        """Hardcover names him illustrator / foreword of this very book (F783 would take him off again): True / False, kept; None = no answer, asked again in the next two runs, then it stands without."""
        ids_ = list(dict.fromkeys(h for b in (k, tw.get(k)) if b and (h := (A.HC_CACHE.get(b) or {}).get('id'))))
        if not ids_ or not A.HARDCOVER_ENABLED or e['tp'].get(n + '|hc'): return False
        for h_ in ids_:
            r_ = None if A.HC_STATE.get('disabled') else hc_book759(h_)
            if not r_:
                e['hcf'] = e.get('hcf', 0) + 1; _OPF871['changed'] = True
                return None if e['hcf'] < 3 else False
            if x not in (real_authors783([*now, x], r_.get('contributions')) or [x]): return True
        e['tp'][n + '|hc'] = 1; e.pop('hcf', None); _OPF871['changed'] = True; return False
    def text(k, e, who):
        """The first pages, once per run and book; at most TP_MAX889 books for each of the two rules. None = not now."""
        it = by[k]
        if it['id'] in texts: return texts[it['id']]
        if str(it['media'].get('ebookFormat') or 'epub').lower() != 'epub': return None
        if out1105(k) or read.get(who, 0) >= TP_MAX889 or time.time() - e.get('tpf', 0) < (30 if e.get('tpn', 0) >= 3 else 1) * 86400: return None
        read[who] = read.get(who, 0) + 1; x = texts[it['id']] = epub_text889(it['id']); _OPF871['changed'] = True
        if x is None: e['tpf'] = int(time.time()); e['tpn'] = e.get('tpn', 0) + 1
        return x
    def page(k, ours, name):
        if lib(k) in A.LIBRARY_IDS: return 0  # F1480: an audiobook has no title page
        it = by[k]; file_opf871(it); e = (_OPF871['d'] or {}).get(it['id'])
        if e is None or 'a' not in e: return 0
        n = ' '.join(P(name)); old_, n = n, n + '|911'  # read again once under F911
        if n not in e.get('tp', {}):
            if (x := text(k, e, 889)) is None: return 0
            e.setdefault('tp', {})[n] = title_page889(x, ours, name); _OPF871['changed'] = True
            e['tp'].pop(old_, None)
        return e['tp'][n]
    def named1190():
        """F1190: {key: authors} - named by the file and carried by two other volumes, the title page not against him (what it said is kept with the file's record)."""
        cand, new, others = wanted1190([(k, t, ours, au, s_, no) for k, t, ours, _, _, au, s_, no in rows] + [(None, md(k).get('title'), au_(k), [], ser(k), ()) for k in by if k not in mine_]), {}, {}
        for k, t, *_, s_, _ in rows:
            for s in s_: others.setdefault(s, set()).add(core_title(t))
        for k, t, ours, theirs, _, au, s_, no in rows:  # the newest first
            for x, front, alone in cand.get(k, ()):
                now = new.get(k) or (au if au and {P(a) for a in au} & {P(a) for a in ours} else ours); both = [b for b in (k, tw.get(k)) if b]
                if len(now) > 3 or len(theirs) > 4 or barred(k, x, both, au): continue
                if not known_opf(k) and not may1190(k): continue
                n0 = _OPF871['new']
                try: own = file_authors871(by[k], MORE1190)
                except Exception: own = None
                opened(k, _OPF871['new'] - n0); e = (_OPF871['d'] or {}).get(by[k]['id']) or {}; oth = set().union(*(others[s] for s in s_)) - {core_title(t)}
                if not own or not file_names1190(e, own, now, x, t, oth):
                    # F1704 ('Battlemaster' by Plum Parrot): the file's record names the pen name alone, its copyright line the other one, and ALL other volumes stand here by the two. New e-books only; what the page said is kept
                    f_ = folder_ref733(by[k]); vols = {core_title(md(b).get('title')): au_(b) for b in by if s_.keys() & ser(b).keys()}; vols.pop(core_title(t), None); vols = list(vols.values())
                    if e.get('a') is None or len(now) != 1 or not f_ or not fresh1190(by[k]) or len({frozenset(map(P, v)) for v in vols}) != 1: continue
                    n = ' '.join(P(x)) + '|1704'
                    if n not in e.get('tp', {}):
                        if (p := text(k, e, 1190)) is None: continue
                        e.setdefault('tp', {})[n] = int(bool(FC.holder1704(now, f_[0], vols, p))); _OPF871['changed'] = True
                    if e['tp'][n] and not wrong_text(k) and refused783(k, e, n, now, x) is False: new[k] = [x, *now] if front else [*now, x]; why.add(k)
                    continue
                n = ' '.join(P(x)) + '|1190'
                if n not in e.get('tp', {}):
                    if by[k]['id'] not in texts and not may1190(k): continue
                    n0 = read.get(1190, 0); p = text(k, e, 1190); opened(k, read.get(1190, 0) - n0)
                    if p is None: continue
                    e.setdefault('tp', {})[n] = title_page1190(p, now, x, t, oth - s_.keys()); _OPF871['changed'] = True
                if e['tp'][n]:
                    if wrong_text(k) or (no_ := refused783(k, e, n, now, x)) is None: continue
                    if no_: e['tp'][n] = 0; _OPF871['changed'] = True
                v = e['tp'][n]
                if v == 1 or v == 2 and alone: new[k] = [x, *now] if front else [*now, x]; why.add(k)  # a pen name never stands without its owner ('Void Herald', 'Plum Parrot')
        return new
    mine_, plan = {r_[0] for r_ in rows}, {}
    # F1480: a new audiobook without an e-book here ('Rama II', 'Rama Revealed') was in no list at all: they stand in the rows as the other volumes; Hardcover's authors come for the new ones only
    paired_ = set(tw.values())
    alone_ = [(k, str(md(k).get('title') or ''), au_(k), h_ := hc.get(k) or [], [], [], ser(k),
               set().union(*(side.get(s, ()) for s in ser(k)), A.SIDE_CREDIT868.get(k) or ()) | {A.name_key(x) for x in missing_authors871(au_(k), h_, h_) if barred(k, x, (k,), [])} if h_ else set())
              for l_, it in audio if (k := f"{l_}_{it['id']}") not in paired_]
    wrote_ = {}
    for k in by:
        for a in au_(k): wrote_.setdefault(P(a), []).append((core_title(md(k).get('title')), a))
    desc_ = {}
    def proof1480(k, x, n):
        if n: return FP.co_proof1480(x, n, '', ())
        o_ = {t for t, a in wrote_.get(P(x), ()) if same_person889(a, x)} - {core_title(md(k).get('title'))}
        if not o_ or out1105(k): return False
        if k not in desc_:
            try: desc_[k] = str(full(by[k]['id'])['media']['metadata'].get('description') or '')
            except Exception: return False  # no answer: nothing kept, asked again next run
        return FP.co_proof1480(x, 0, desc_[k], o_)
    for turn in range(2):  # once more when F889 has completed another volume of the series
        if turn and not more_: break
        named_ = named1190(); plan.update(named_)
        rows = [(k, t, named_.get(k, o), hc_, own, named_.get(k, au) if k in tw else au, s_, no) for k, t, o, hc_, own, au, s_, no in rows]
        if turn: break
        more_ = co_authors889([*rows, *alone_], page, proof1480); plan.update(more_)
        rows = [(k, t, more_.get(k, o), hc_, own, more_.get(k, au) if k in tw else au, s_, no) for k, t, o, hc_, own, au, s_, no in rows]
    if plan:  # what side_credit_pass868 would take off again in the next run is not written
        new_ = {**plan, **{tw[k]: v for k, v in plan.items() if k in tw}}
        off = side_credit_plan868([(k, lib(k), str(md(k).get('title') or ''), new_.get(k) or au_(k), series(k)) for k in by], A.SIDE_CREDIT868)
        plan = {k: [a for a in v if a not in {*off.get(k, ()), *off.get(tw.get(k), ())} or P(a) in {P(o) for o in au_(k)}] for k, v in plan.items()}
    def write(k, new, src):
        """-> the authors the book has now, None when it does not take them."""
        cur = au_(k); ck = {P(a) for a in cur}; add = [a for a in new if P(a) not in ck]
        if not add: return cur
        if not ck <= {P(a) for a in new} or held(k): return None
        try:
            f_ = [a['name'] for a in full(by[k]['id'])['media']['metadata'].get('authors') or [] if a.get('name')]
            if {P(a) for a in f_} != ck: return None
            sp = lambda n: max(c_, key=c_.get) if (c_ := spell.get(A.name_key(n))) else n  # the library's spelling: author_normalize would change it next
            val = [next((a for a in f_ if P(a) == P(n)), None) or sp(n) for n in new]
            if not put(by[k], k, {'authors': [{'name': a} for a in val]}, 'co_author889', f"authors {', '.join(f_)} -> {', '.join(val)} ({src})"): return None
            A.CO_AUTHORS889[k] = {'a': list(dict.fromkeys([*(A.CO_AUTHORS889.get(k) or {}).get('a', ()), *map(sp, add)])), 't': str(md(k).get('title') or '')}
            by[k]['media']['metadata']['authorName'] = ', '.join(val); return val
        except Exception as x: logging.warning(f"   📚 '{md(k).get('title')}': co-author failed ({type(x).__name__}: {x})"); return None
    for k, new in plan.items():
        src = "the e-book's file and the other volumes of its series" if k in why else 'Hardcover and the book / its series'
        if k in tw:
            if (a := write(tw[k], new, src)) is None: continue
            if {P(x) for x in a} == {P(x) for x in new}: new = a  # its order and spelling: twin_step would copy them in the next run
        write(k, new, src)
    if not dry and not A.DRY_RUN and A.CO_AUTHORS889 != (A.rw_json(os.path.join(A.SCRIPT_DIR, CO_FILE889), track=False) or {}): A.rw_json(os.path.join(A.SCRIPT_DIR, CO_FILE889), dict(A.CO_AUTHORS889))


def _md863(m, lid):
    """Listing metadata in the form same_book reads."""
    return {**m, 'authors': [{'name': a} for a in author_list732(m.get('authorName'))], 'series': [{'name': n, 'sequence': q} for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid))]}


def number_pass859(lib, books, dry, st, hc=None, others=()):
    """-> ids written. hc (F863): {key: (Hardcover's title, series)} of e-books; others [(library, item)]: the audiobooks - their numbers are taken and show how
    the series is counted here, nothing is written to them."""
    Q = __import__('abs_series'); rows, by, done, info = [], {}, set(), {}
    for l_, it in [*((lib, x) for x in books), *others]:
        m = (it.get('media') or {}).get('metadata') or {}; key = f"{l_}_{it['id']}"; t_ = str(m.get('title') or '')
        if not m.get('seriesName'): continue
        cmp_ = (A.RESULTS.get(key) or {}).get('compare') or {}; v, tt = ([*(cmp_.get(k) or ()), '', '', ''][:3] for k in ('Reihe', 'Titel'))
        if hc and key in hc: tt, v = (['', '', x] for x in hc[key])  # F863
        # review: a source found for another book proves nothing; several volumes in one recording ('Dämonenblut / Nachtfeuer / Perlmond', 'Books 1-3') get no
        # number, as in the book step - but they stay in the rows: the numbers they hold are taken
        bt_ = re.sub(r'\((?![^)]*\d\s*[-–&]\s*\d)[^)]*\)', '', t_)  # 'Threshing Day (Wing and Claw Collection)' is one story
        box = ' / ' in t_ or A.is_boxset_title(bt_) or RE_OMNI759.search(bt_) or A.is_boxset_subtitle(m.get('subtitle'))
        src = [[] if box or tt[k] and core_title(tt[k]) != core_title(t_) and A.title_similarity(t_, tt[k]) < 0.6 else source_series859(v[k]) for k in (1, 2)]
        fp = str(it.get('path') or it.get('relPath') or '').rstrip('/').split('/')
        rows.append((it['id'], [(n, num(q)) for n, q in A.split_series_name(m['seriesName'], lib_series_names732(l_))], *src, (folder_number858(it), fp[-2].replace('_ ', ': ') if len(fp) > 1 else '')))
        if l_ == lib: by[it['id']] = it; info[it['id']] = (t_, m.get('subtitle'), tt[2], v[2], src[0], it.get('path'), author_list732(m.get('authorName')), m.get('language'))
    def doubt(i_, n, b, fo, seen):
        if i_ not in info: return False  # a book of another library: nothing is written to it here
        t_, sub, hct, hcs, au, p_, who_, lang_ = info[i_]
        return number_doubt915(n, b, t_, sub, fo, hct, re.sub(r'\s+#\S+$', '', str(hcs or '')), au, seen, lambda: twin_number1093(lib, p_, t_, who_, lang_, n, b), len(who_)) or left_alone915(f'{lib}_{i_}')
    for i_, new in number_plan859(rows, doubt).items():
        if i_ not in by: continue
        key = f"{lib}_{i_}"; want = dict(new)
        if 'series' in (A.MANUAL_FIELDS.get(key) or {}) or len(want) != len(new): continue  # (one series twice on the book: not judged here)
        try:
            f_ = full(i_); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            cur = [(x.get('name'), num(x.get('sequence'))) for x in em.get('series') or []]
            if {'lock_all', 'lock_series', 'lock_metadata'} & tags or sorted(n for n, _ in cur) != sorted(want): continue
            up = [(n, q or want[n]) for n, q in cur]
            if up == cur: continue
            if dry and not A.DRY_RUN or A.abs_update(i_, key, em.get('title'), {'series': [{'name': n, 'sequence': q or None} for n, q in up]}, em, 'series_number859'):
                done.add(i_); st['numbers859'] = st.get('numbers859', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series number {[n + ' #' + q for (n, q), o in zip(up, cur) if q != o[1]]} (Audible / Hardcover, no other book has it)")
        except Exception as e: logging.warning(f"   📚 '{by[i_]['media']['metadata'].get('title')}': series number failed ({type(e).__name__}: {e})")  # one book, not all
    return done


def first_series_pass1323(books, dry, st, raw=(), new=()):
    """F1323 / F1324 (first_run.series_plan): one series under two names, the folder's series, the wider series of all other volumes. An e-book with an audiobook gets the audiobook's (twin_pass1092)."""
    Q = __import__('abs_series'); by, rows = {}, []; lock_ = lambda tags: {'lock_all', 'lock_series', 'lock_metadata'} & Q.expand_locks({x.strip() for x in tags or [] if isinstance(x, str)})
    for l_, it in books:
        if it.get('isMissing'): continue
        m = (it.get('media') or {}).get('metadata') or {}; k = f"{l_}_{it['id']}"; by[k] = (l_, it)
        rows.append(FR.row(k, m.get('title'), author_list732(m.get('authorName')), m.get('language'), A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)), it.get('path') or it.get('relPath'),
                           not out1105(k) and not lock_(it['media'].get('tags')) and 'series' not in (A.MANUAL_FIELDS.get(k) or {}) and not (A.OVERRIDES.get(k) or {}).get('ignore'), A,
                           it['id'] in raw if l_ not in A.LIBRARY_IDS else FR.raw_now(k, it.get('addedAt')), it['id'] in new))
        if l_ not in A.LIBRARY_IDS and not (h_ := A.HC_CACHE.get(k) or {}).get('ro') and h_.get('sp'): rows[-1]['hc'] = h_['sp']  # F1455
    for r in rows:  # F1472: what is new (new: its first look was in this very run, its state is written already); an omnibus has no single number
        l_, it = by[r['k']]; r['fresh'] = it['id'] in raw or it['id'] in new if l_ not in A.LIBRARY_IDS else FR.fresh1382(it.get('addedAt')); r['omni'] = bool(RE_OMNI759.search(str(((it.get('media') or {}).get('metadata') or {}).get('title') or '')))
    plan = FP.more_series(rows, FR.series_plan(rows, Q.umbrella_series692, clean_series818), A.hc_facts, hc_lists1161 if A.HARDCOVER_ENABLED else None, Q.umbrella_series692); plan = FK.file_name1592(rows, plan, A.hc_facts, Q.umbrella_series692, hc_lists1161 if A.HARDCOVER_ENABLED else None); sound = {r['w'] for r in rows if by[r['k']][0] in A.LIBRARY_IDS}
    for r in rows:
        k = r['k']; l_, it = by[k]
        if k not in plan or l_ not in A.LIBRARY_IDS and (r['w'] in sound or _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))): continue
        try:
            new, why = plan[k]; f_ = full(it['id']); em = f_['media']['metadata']; cur = [(s.get('name'), str(s.get('sequence') or '')) for s in em.get('series') or [] if s.get('name')]
            up = [{'name': n, 'sequence': q or None} for n, q in new]; added = [n for n, _ in new if n.lower() not in {x.lower() for x, _ in cur}]
            if sorted(cur) != sorted(r['ser']) or lock_(f_['media'].get('tags')) or A.without_user_dropped_series(k, up, em.get('series') or []) != up or any(taken_off1161(k, series_key732(n)) for n in added): continue
            # the library's series names did not come (outage): two names of the other volumes stay glued ('Riyria Universe, The Rise and Fall') - in the next run
            if any(', ' in n for n in added) and not lib_series_names732(l_): continue
            if dry and not A.DRY_RUN or A.abs_update(it['id'], k, em.get('title'), {'series': up}, em, 'first_series1323'):
                st['series'] = st.get('series', 0) + 1; logging.info(f"   📚 '{em.get('title')}': series {why}")
        except Exception as e: logging.warning(f"   📚 '{k}': series like the other volumes failed ({type(e).__name__}: {e})")


RE_SHORT1414 = re.compile(r'(?i)\bshort stor(?:y|ies)\b|\bkurzgeschichten?\b')


def zero1414(it, em, series, key):
    """F1414 (import 2026-12-24 'The Adventure of Johnnie Waverly: A Short Story' as Hercule Poirot #0): the download chain names a folder '00 - ' when it knows NO number, Audiobookshelf reads a #0 out of it, and Hardcover files
    unnumbered shorts at position 0, too. The #0 goes when the book calls itself a short story, or when Hardcover knows the book without any position and no kept series list of Audible has it at 0 ('Stories of Hope').
    Asked only without an audiobook. A prequel ('Into the Storms: A Hell Divers Prequel', 'The First Confessor' = 0 at Hardcover) keeps it. -> new series list or None"""
    if folder_number858(it) != '0' or not any(num(q) == '0' for _, q in series): return None
    own = f"{em.get('title') or ''} {em.get('subtitle') or ''}"; h = A.hc_facts(key)
    if re.search(r'(?i)\bprequel|\bvorgeschichte', own + ' ' + re.sub(r'<[^>]+>', ' ', str(em.get('description') or ''))): return None
    if not RE_SHORT1414.search(own):
        # what the series pass has kept about the book ('Pern (Chronological Order)' without a number for 'Rescue Run') is newer than a position 0 noted before hc_position1414, and all there is for an old entry
        b = (answer_get855(key863(h['id'])) or {}).get('b') if h.get('id') else None; p = A.place849(h); no_ = bool(b) and not re.search(r'#\d', str(b[-1]))
        if not h.get('id') or not (h.get('t') or b) or (not no_ or any(p.values())) and (p or b and not no_): return None
        t = core_title(em.get('title'))
        if any(num(m.get('num')) == '0' and core_title(m.get('title')) == t for e in A._members_file_cache().values() if isinstance(e, dict) for m in e.get('members') or []): return None
    return [(n, '' if num(q) == '0' else q) for n, q in series]


def subtitle_series1522(series, subtitle):
    """F1522 ('Battleground' #7 of 'The Expansion Wars Trilogy', its file's subtitle 'Unification War Trilogy, Book 1'; F906 has it for audiobooks, from Audible): a trilogy has no volume 7. When the book's own subtitle is nothing but
    ANOTHER series of a fixed size with a number that fits it, that is the series -> (new series, reason) or (None, ''). The number alone proves nothing ('River of Silver' is #4 of 'The Daevabad Trilogy'), nor does another
    series in the subtitle ('Ruins of the Galaxy, Book 5' beside 'Ruins of the Earth' #3)."""
    size = lambda n: next((v for w, v in SIZE905.items() if re.search(rf'(?i)\b{w}$', str(n))), 0); w_ = '|'.join(SIZE905); no_ = r'(?:(?:book|volume|vol\.?|part|band|buch|teil)\s*|#\s*)(\d|one|two|three|four|five)'
    m = re.fullmatch(rf'(?i)(\S.*?\b(?:{w_}))\s*[,:]?\s*\(?{no_}\)?', str(subtitle or '').strip()) or re.fullmatch(rf'(?i){no_}\s+(?:of|in)\s+(?:the\s+)?(\S.*?\b(?:{w_}))', str(subtitle or '').strip())
    if not m: return None, ''
    n, q = (m[1], m[2]) if size(m[1]) else (m[2], m[1]); q = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5'}.get(q.lower(), q); bad = [i for i, (x, p) in enumerate(series) if size(x) and re.fullmatch(r'\d+', num(p) or '') and int(num(p)) > size(x)]
    if len(bad) != 1 or not 1 <= int(q) <= size(n) or any(series_key732(x) == series_key732(n) for x, _ in series): return None, ''
    return [(n, q) if i == bad[0] else x for i, x in enumerate(series)], f"'{series[bad[0]][0]}' has {size(series[bad[0]][0])} volumes, no {num(series[bad[0]][1])}; the file's subtitle: '{n}' #{q}"


def library_name1527(lid, series, authors, names):
    """F1527 (new e-book in "Ranger's Apprentice (chronological order)", which the library has merged into "Ranger's Apprentice" long ago): own_names869 leaves a name the library holds, and here only the new book itself holds it. The old
    merge's name at once, not with series_spelling788 in the next full run: when nobody else has the old one and another book of the author has the new one. names: series_names858 (this book is in it, once)."""
    held = lambda n: max((sum(c.values()) for a in authors for x, c in (names.get((series_key732(n), surname(a))) or {}).items() if x.lower() == n.lower()), default=0); out = {}
    for n, q in series:
        t = A.alias862(lid, n)
        # review: a book with a number of its own in the library's series stands in both orders - the full run leaves the two apart as well (order_clash818)
        if t and t.lower() != n.lower() and held(n) <= 1 <= held(t) and not any(x.lower() == t.lower() and num(p) and num(q) and num(p) != num(q) for x, p in series) and not apart1527(lid, n, t): n = t
        if not out.get(n): out[n] = q
    return list(out.items())


def apart1527(lid, a, b):
    """Review of F1527: you keep the two series apart or have undone their merge (series_spelling788 asks the same files; the alias of the old merge may still be there)."""
    return any(__import__('abs_series').kept_apart(d if isinstance(d := A.rw_json(os.path.join(A.SCRIPT_DIR, f), track=False), dict) else {}, 'series', lid, a, b) for f in ('merge_decisions.json', 'ebook_merge_decisions.json'))


_QUIET1565 = {'on': False}  # F1565 review: language751 reads the FILE of a book without a clear language ('French', none): not after every program change, the array disk sleeps
SECS1565 = 120  # a run over the library spends at most so long on it; the rest follows in the next ones


def rules_due1565(rows, state, faulty=()):
    """F1565 ("Ranger's Apprentice 12: The Royal Ranger", 2026-12-25: the new rule F1526 was live, the finished book was not looked at): the finished e-books whose title, subtitle, series, authors and labels were last judged
    by another program ('rv' = program1291()), the newest first. Nobody has to raise SERIES_VERSION732 for a rule any more; that number stays for steps that ask somebody."""
    fp = program1291()
    return sorted(((l_, i_) for l_, i_ in rows if fp and (s_ := state.get(i_['id']) or {}).get('t') and s_.get('rv') != fp and not i_.get('isMissing') and f"{l_}_{i_['id']}" not in faulty), key=lambda x: -float(x[1].get('addedAt') or 0))


def rules_pass1565(rows, state, ctx, dry, st, seconds=None):
    """F1565: fields_step733 and series_step732 for them, first from the listings: ABS is asked only for a book that would change, Hardcover and the shops never. What the two editions share, Hardcover's fields and the
    numbers are the passes' work, which see every book in every such run anyway. Noted book by book: the next run goes on where this one stopped."""
    t0, fp, n, hit, bad = time.monotonic(), program1291(), 0, 0, 0; limit = SECS1565 if seconds is None else seconds
    for lid, it in rows:
        if time.monotonic() - t0 > limit or n and n % 50 == 0 and (audio_waiting799() or A.embed_waits1330()): break
        n += 1; s_ = state[it['id']]; seen_ = {k: st.get(k, 0) for k in ('fields', 'series', 'tags', 'kept1660')}
        try:
            _QUIET1565['on'] = True
            if not (folder_mismatch(it) or (A.OVERRIDES.get(f"{lid}_{it['id']}") or {}).get('ignore')):  # another book's metadata: F731's work; a book you left out
                fields_step733(lid, it, dry, st)
                if series_step732(lid, it, ctx, dry, st, True): series_step732(lid, it, ctx, dry, st)
                KA.book(sys.modules[__name__], lid, it, dry, st)  # F1660
        except Exception as e:
            bad += 1; net_ = isinstance(e, A.requests.exceptions.RequestException); k_ = 0 if net_ else int((s_.get('rx') or [0, 0])[1]) + 1 if (s_.get('rx') or [0])[0] == fp else 1
            logging.warning(f"   📕 '{((it.get('media') or {}).get('metadata') or {}).get('title')}': rules of this version failed ({type(e).__name__}: {e})" + (' - again next run' if k_ < 3 else ' - for the third time, left alone until the program changes'))
            if net_ and bad >= 5: break  # ABS does not answer: 60 s for each
            if k_ and not dry and not A.DRY_RUN: s_['rx'] = [fp, k_]  # a book that fails every time would call all passes over the library in every run
            if k_ < 3: continue
            bad -= 1
        finally: _QUIET1565['on'] = False
        hit += any(st.get(k, 0) > v for k, v in seen_.items())
        if not dry and not A.DRY_RUN: s_['rv'] = fp; s_.pop('rx', None)
    if rows: logging.info(f"   📕 New program version: titles, series, labels and the kept answers of {n} finished e-books judged once more, {hit} changed, {len(rows) - n + bad} more wait ({time.monotonic() - t0:.0f} s)")
    if hit: st['rules'] = st.get('rules', 0) + hit
    return n


def series_step732(lid, it, ctx, dry, st, look=False):
    """Stage 3 for one e-book (fresh metadata): F732 series fix. ctx: {'idx', 'eb_counts', 'by_title', 'only'}. -> True when written. look (F1565): judged from the listings alone, nothing is asked or written -> would it write?"""
    f_ = {'media': {**it['media'], 'metadata': twin_md886((lid, it))}} if look else full(it['id']); em = f_['media']['metadata']
    locks = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if {'lock_all', 'lock_series'} & locks: return False
    series = [(s.get('name'), str(s.get('sequence') or '')) for s in em.get('series') or [] if s.get('name')]
    if not series: return folder_series858(lid, it, em, ctx, dry, st, look)
    tws = None
    unsure_ = False
    tw = _same_twin({'title': em.get('title'), 'authorName': ', '.join(a.get('name') or '' for a in em.get('authors') or [])}, {}, ctx['by_title'], {}, it.get('path'))[0]
    if tw:
        am = twin_md886(tw) if look else full(tw[1]['id'])['media']['metadata']
        if same_book(em, am)[0]: tws = [(ebook_series_name748(s.get('name')), str(s.get('sequence') or '')) for s in am.get('series') or [] if s.get('name')]
        else:
            # F858: only the number spoke against the audiobook in the SAME folder, and the folder carries the audiobook's number ('.1 - The Last Wish', e-book 0.5)
            fn_ = folder_number858(it); an_ = [{'name': n_, 'sequence': str(x.get('sequence') or '')} for x in am.get('series') or [] if (n_ := ebook_series_name748(x.get('name')))]
            if fn_ is not None and folder_key739(it.get('path')) == folder_key739(tw[1].get('path')) and any(num(x['sequence']) == fn_ and series_key732(x['name']) in {series_key732(n) for n, _ in series} for x in an_) \
                    and same_book({**em, 'series': an_}, am)[0]: tws = [(x['name'], x['sequence']) for x in an_]
            else: unsure_ = True
    new, why = series_fix732(em.get('title'), [a.get('name') for a in em.get('authors') or [] if a.get('name')], series, ctx['idx'],
                             ctx['eb_counts'], tws, ctx['only'], unsure_, lang_of(em.get('language')), folder_series736(it)[0] or '', folder_number858(it))
    if tws and (n_ := twin_numbers858(new or series, tws, folder_number858(it))): new = n_; why = [*why, "number from the audiobook of the same book"]
    if not tw and (n_ := zero1414(it, em, new or series, f"{lid}_{it['id']}")) and not hc_twin834(f"{lid}_{it['id']}", {'title': em.get('title'), 'language': em.get('language'), 'authorName': ', '.join(a.get('name') or '' for a in em.get('authors') or [])}): new = n_; why = [*why, "no number: '00' of the folder only means that none is known"]  # F1414
    own1522 = not tws and (n_ := subtitle_series1522(new or series, em.get('subtitle')))[0]
    if own1522:  # the library's own spelling of it ('The Unification War Trilogy')
        near_ = lambda n: next((v for a in em.get('authors') or [] if (v := (ctx.get('names858') or {}).get((series_key732(n), surname(a.get('name')))))), {})
        new = [(max(sorted(near_(n)), key=lambda x: sum(near_(n)[x].values()), default=n) if (n, q) not in (new or series) else n, q) for n, q in n_[0]]; why = [*why, n_[1]]
    if (n_ := library_name1527(lid, new or series, [a.get('name') for a in em.get('authors') or [] if a.get('name')], ctx.get('names858') or {})) != list(new or series): new = n_; why = [*why, "the library's name of the series (merged earlier)"]
    if new is not None and (n_ := own_names869(lid, new)) != list(new): new = None if n_ == series else n_  # F869: the twin step's names
    if new is None or yours1565(key_ := f"{lid}_{it['id']}", em, ('series',)) or A.without_user_dropped_series(key_, up_ := [{'name': n, 'sequence': q or None} for n, q in new], em.get('series')) != up_: return False
    if look: return True
    up = {'series': [{'name': n, 'sequence': q or None} for n, q in new]}
    # F1522: the subtitle has become the series and says nothing else; the next full run would clear it (sub_series761)
    if own1522 and 'lock_subtitle' not in locks and 'subtitle' not in (A.MANUAL_FIELDS.get(f"{lid}_{it['id']}") or {}): up['subtitle'] = ''
    ok_, up = written1565(it, lid, em.get('title'), up, em, SERIES_SOURCE732)
    if not up: return False
    logging.info(f"   📕 '{em.get('title')}': series {'; '.join(why)}"); st['series'] = st.get('series', 0) + 1
    return ok_ and not dry


# F733 (stage 3, 2026-12-20: 73 e-books with file junk in title / author - '(eng) Naomi Novik - Temeraire 05' titled with the real title
# 'Victory of Eagles' in the AUTHOR field, 'kindle@netgalley.com', 'authors_sort', 'Magic Bites kd-1', 'Night Angel Nemesis
# (9780316554916)', 'CR!HMW3...azw'): the item folder (Author/Series/NN - Title, made by the chain from the audiobook) is the reference.
# A broken title is cleaned when the cleaned title is the folder's, else the folder title is taken; an author that shares no name with
# the author folder (or carries junk) becomes the folder's author. Afterwards the twin / Hardcover steps work on the clean values.
FIELDS_SOURCE733 = 'ebook_fields733'
FIELDS_VERSION733 = 733
RE_BAD_TITLE733 = re.compile(r'(?i)^\(eng\)|microsoft word|\.(?:epub|mobi|azw3?|pdf|rtf|docx?)\b|^cr!|\(v\d[\d.]*\)|\((?:retail|mobi|epub)\)|'
                             r'\(\d{10,13}\)|\s[a-z]{2,4}-\d{1,3}$|\((?:[a-z0-9-]+\.)+(?:cc|com|org|net|ru)\)|\s/\s*ebook\b|\sebook$|'
                             r'[a-z0-9]_[a-z0-9]|^\d+\)\s|,\s*#\d+$|^\d{1,3}(?:\.\d+)?\s*-\s+(?=\S)|#\d+\s*-\s|\s\d{2}\s+-\s|^\[[^\]]{2,60}\]\s*-\s')  # '8 - Monster ...', 'Shannara Saga #13 - Heritage 01 - '
RE_BAD_AUTHOR733 = re.compile(r'(?i)@|\belib\b|^(?:star wars|warhammer[\w ]*|lucasfilm[\w ]*)$|\.(?:cc|com|net|org)\b|microsoft word|authors?_sort|^<?unknown>?$|\(v\d|\[[^\]]*\]|calibre|'
                              r'\(\d{4}\)|\(mobi\)|^star wars$')


def folder_ref733(it):
    """(author, title) from the item folder, or None when the path is no Author/.../Title folder."""
    parts = str(it.get('path') or '').rstrip('/').split('/')
    root_ = next((i for i, p in enumerate(parts) if p in ('ebooks', 'non_fiction_books')), None)
    if root_ is None or len(parts) - root_ < 3: return None
    au = parts[root_ + 1].strip()
    if re.fullmatch(r"[^,]+,\s*[^,]+", au): au = ' '.join(reversed([x.strip() for x in au.split(',', 1)]))  # 'Kal, Ivan' -> 'Ivan Kal'
    # F784: the folder's own spelling. This line made 'R. A. Salvatore' out of the folder 'R.A. Salvatore' - the source of the doubled authors
    t = re.sub(r'^[\d.]+(?:-[\d.]+)? - ', '', parts[-1]).strip()
    t = re.sub(r'_ ', ': ', t).replace('_', ' ').strip()
    return (au, t) if au and t else None


def clean_title733(t):
    t = str(t or '')
    t = re.sub(r'(?i)\s*\((?:v\d[\d.]*|retail|mobi|epub|\d{10,13})\)', '', t)
    t = re.sub(r'(?i)\s*\((?:[a-z0-9-]+\.)+(?:cc|com|org|net|ru)\)', '', t)
    t = re.sub(r'(?i)\s*/\s*ebook\b.*$|\s+ebook$', '', t)
    t = re.sub(r'\s+[a-z]{2,4}-\d{1,3}$', '', t)
    t = re.sub(r'^(?:19|20)\d\d\s+(?=\S)', '', t)  # 'John Grisham - 1991 The Firm'
    t = re.sub(r'^(?:-?\d{1,3}|\[[^\]]{2,60}\])\s*-\s+', '', t)  # '03 - Road of the Patriarch', '[Millennial Mage 02] - Mage'
    t = re.sub(r':\s*(?=\()', ' ', t)
    return re.sub(r'\s+', ' ', t).strip(' -:')


_GROUP1521 = set('the a team staff band orchestra orchester choir chor ensemble symphony philharmonic quartet trio university institute society association church museum academy company sons daughters brothers sisters friends family others more various editors authors'.split())


def two_people1521(name):
    """F1521 ('Frank Verstraete & Céline Broeckaert' as ONE author, the folder has the same two names in one): [each person] when EVERY piece is a full name of its own, else [name]. 'Last, First & Last, First' is turned round,
    'A B, C D and E F' are three. A piece of one word proves nothing and all stays: 'Simon & Schuster', 'Farrar, Straus & Giroux', 'Brian and Deborah Charlesworth', 'Fuse and Mitz Vah' (F783: the folder decides);
    a firm (nobody1430), a group ('Dr. Jane Miller and the Harvard Team', an orchestra) or a phrase ('Institute of Physics') is no person."""
    ps = [p.strip() for p in re.split(r'\s+(?:and|&|und|/)\s+', str(name or ''), flags=re.I)]
    if len(ps) < 2: return [name]
    if all(re.fullmatch(r"[^,\s]+(?: [^,\s]+)?, [^,]{1,30}", p) and len(p.split(', ')[0].split()) + len(p.split(', ')[1].split()) <= 5 for p in ps) and not all(len(x.split()) > 1 for p in ps for x in p.split(', ')): ps = [' '.join(reversed(p.split(', ', 1))) for p in ps]
    else: ps = [x.strip() for p in ps for x in p.split(',') if x.strip()]
    ok = lambda p: RE_PERSON871.fullmatch(p) and not FR.nobody1430(p) and not set(fold(p).replace('.', ' ').split()) & _GROUP1521 and all(w[0].isupper() or w in ('de', 'da', 'del', 'della', 'di', 'du', 'la', 'le', 'van', 'von', 'der', 'den', 'ten', 'ter', 'zu', 'af', 'bin', 'al') for w in p.split()) and not re.fullmatch(r'(?i)(?:jr|sr|ph\.?d|md|ii|iii)\.?', p.split()[-1])
    return list(dict.fromkeys(ps)) if all(map(ok, ps)) else [name]


def _split_authors733(authors):
    """'A;B' -> A, B; '(ed)' / '(Narrator)' / '(science Fiction Author)' notes off; narrators dropped; spacing normalized."""
    out = []
    for a in authors:
        for x in re.split(r'\s*;\s*', str(a or '')):
            if re.search(r'(?i)\(narr|narrator|read by', x): continue
            x = re.sub(r'\s+', ' ', re.sub(r'\s*\((?:ed|eds|editor|[a-z ]*author|as [^)]*)\.?\)', '', x, flags=re.I)).strip()
            if re.fullmatch(r"[^,]{2,40}, [^,]{2,30}", x) and not re.search(r'(?i),\s*(?:jr|sr|phd|md|ii|iii)\.?$', x):
                x = ' '.join(reversed(x.split(', ', 1)))  # 'Anderson, Brian D.' -> 'Brian D. Anderson'
            if x and x not in out: out.append(x)
    return out


def strip_author733(t, author):
    """The author's name off a title: 'X, by H. Rider Haggard', 'Treason - Timothy Zahn', 'Kadrey, Richard - 03 Sandman Slim - Aloha', 'Iain
    Banks - Matter', 'The Kite Runner Khaled Hosseini'."""
    t, sn = str(t or ''), surname(author)
    if not sn: return t
    nm = r'(?:[\w.''’-]+[ ,.]+){0,3}?' + re.escape(sn) + r'(?:,? [\w.]+){0,3}?'
    for p in (rf'(?i),?\s+by\s+{nm}\s*(?=$|\(|:)', rf'(?i)^\s*{nm}\s*[-–:.]\s*', rf'(?i)\s*[-–]\s*{nm}\s*$'):
        t2 = re.sub(p, ' ' if p.startswith('(?i),?') else '', t, count=1).strip()
        if t2 and t2 != t and surname(author) not in fold(t2).split(): return t2.strip(' -:')
    aw = fold(author).replace('.', ' ').split(); tw = t.split()
    t2 = re.sub(r'\s*\(\s*' + re.escape(str(author)) + r'\s*\)', '', t, flags=re.I).strip()
    if t2 != t: return t2
    if aw and len(tw) > len(aw) and fold(' '.join(tw[-len(aw):])).replace('.', ' ').split() == aw: return ' '.join(tw[:-len(aw)]).strip(' -:,')
    if aw and len(tw) > len(aw) and fold(' '.join(tw[:len(aw)])).replace('.', ' ').split() == aw: return ' '.join(tw[len(aw):]).strip(' -:,')  # 'Tom Clancy Red Winter'
    return t


RE_PLACEHOLDER_TITLE757 = re.compile(r'(?i)\((?:working|tentative|untitled|provisional)\s+title\)|^\s*(?:untitled|tba|tbd|unknown|book\s*\d+)\s*$')


def junk_title757(title, author):
    """F757: the title is no title - a glued sentence (a word of 20+ letters with a lower/upper or comma join), the author's name (spaces /
    dots / case ignored) or a placeholder ('(working title)', 'Untitled')."""
    t = str(title or '').strip()
    if not t: return False
    if any(len(w) >= 20 and re.search(r"[a-z][A-Z]|\w,\w|[a-z]['’]s[a-z]", w) for w in t.split()): return True
    sq_ = lambda x: re.sub(r'[\W_]+', '', fold(x))
    if author and sq_(t) == sq_(author): return True
    return bool(RE_PLACEHOLDER_TITLE757.search(t))


RE_RETAIL783 = re.compile(r'(?i)\((?:retail|epub|mobi|azw3?|v\d[\d.]*)\)')  # 'Scourged (Retail)' in the author field


def fields_fix733(title, authors, ref):
    """-> ({'title': ..., 'authors': [...]} with only the changed fields, [reasons]). ref: folder_ref733(). An author is replaced by the
    folder's only when it is broken (junk, the folder author in another word order, or a title in the author field) - a real
    co-author or another credit stays."""
    if not ref: return {}, []
    fa, ft = ref
    up, why = {}, []
    fw, tw_ = set(fold(fa).replace('.', ' ').split()), _words(ft) | _words(title)
    fs = surname(fa)
    t_bad = bool(title and (RE_BAD_TITLE733.search(title) or set(fold(title).split()) == fw
                            or (fs and len(fs) > 2 and fs in fold(title).split() and fs not in fold(ft).split())))
    # F757 (user 2026-12-21: "DavidGemmell'sfirstnovel,Legend,waspublishedin1984" on 'The King Beyond the Gate', 'Ursula K. Leguin' on
    # 'Planet of Exile', 'Mole Hunt (working title)' on 'A Traitor in Skyhold'): a title that is a glued sentence, the author's name in
    # another spelling or a placeholder is no title - the folder's (made by the chain from the audiobook) takes its place
    if title and not (_words(title) & _words(ft)) and (junk_title757(title, fa) or any(_words(a) and _words(a) <= _words(ft) for a in authors or [])):
        up['title'] = ft; why.append(f"title '{title[:50]}' -> '{ft}' (no title: glued text / author name / placeholder / title in the author field)")
        t_bad = False
    if t_bad:
        c_ = clean_title733(strip_author733(clean_title733(title), fa))
        cw_, fw_t = _words(c_), _words(ft)
        if c_ and not RE_BAD_TITLE733.search(c_) and (core_title(c_) == core_title(ft) or (cw_ and cw_ <= fw_t)): new_t = c_
        elif fs not in fold(ft).split(): new_t = ft  # the folder title is clean (no author name in it)
        else: new_t = c_ if c_ and not RE_BAD_TITLE733.search(c_) and fs not in fold(c_).split() else title
        if new_t != title: up['title'] = new_t; why.append(f"title '{title[:50]}' -> '{new_t}' (file junk / author in the title)")
    norm_, new_a, broken_ = _split_authors733(authors), [], False
    # F783: 'Fuse and Mitz Vah' as ONE author, the folder says 'Fuse': two people (a pen name like 'X and Y' is the folder's own name)
    key_ = __import__('abs_series').author_key
    norm_ = list(dict.fromkeys(x for a in norm_ for x in ((lambda ps: ps if len(ps) > 1 and key_(fa) in map(key_, ps) else two_people1521(a))([q.strip() for q in re.split(r'\s+(?:and|&|und)\s+', a) if q.strip()]))))
    for a in norm_:
        aw = set(fold(a).replace('.', ' ').split()); aw_ = _words(a)
        if RE_BAD_AUTHOR733.search(a) or RE_RETAIL783.search(a) or (len(norm_) == 1 and len(aw) == 1 and len(fw) > 1 and not aw & fw and fold(a) not in fold(fa)) or (aw == fw and fold(a).replace('.', ' ').split() != fold(fa).replace('.', ' ').split()) or (aw_ and aw_ <= tw_ and not aw & fw) or re.search(r'\s-\s.*\d', a):
            broken_ = True; a = fa
        if a not in new_a: new_a.append(a)
    if not norm_: new_a, broken_ = [fa], True
    if (broken_ or new_a != authors) and new_a != authors and not ('_' in fa or ' - ' in fa):
        up['authors'] = new_a; why.append(f"author {authors} -> {new_a} (folder '{fa}')")
    return up, why


# F736 (review round 1, 2026-12-20, 40 random e-books): 'To Sleep in a Sea of Stars' year 0101 (calibre's empty date), 'Beneath the Dragoneye
# Moons: Mandate of Heaven' #1 in the folder '11 - Mandate of Heaven', 'Time's Divide (The Chronos Files Book 3)', 'Azarinth Healer Book
# Seven: A LitRPG Adventure'. The folder (made by the chain from the audiobook) is again the guard.
RE_SERIES_PAREN736 = re.compile(r'(?i)\s*\((?=[^()]*\b(?:book|vol(?:ume)?|series|saga|sextet|quartet|trilogy|cycle|chronicles?|novel|#\s*\d)\b)[^()]{2,80}\)\s*$')


def folder_series736(it):
    """(series folder name, volume number) of 'Author/Series/NN - Title', else (None, None)."""
    parts = str(it.get('path') or '').rstrip('/').split('/')
    root_ = next((i for i, p in enumerate(parts) if p in ('ebooks', 'non_fiction_books')), None)
    if root_ is None or len(parts) - root_ < 4: return None, None
    m_ = re.match(r'^(\d+(?:\.\d+)?) - ', parts[-1])
    return parts[-2], (num(m_.group(1)) if m_ else None)


def polish736(title, year, series, it, ref):
    """-> ({'title'?, 'publishedYear'?, 'series'?}, [reasons]). series: [(name, seq)]."""
    up, why = {}, []
    y = str(year or '').strip()
    if y and (not re.fullmatch(r'\d{4}', y) or not 1000 <= int(y) <= int(time.strftime('%Y')) + 1):
        up['publishedYear'] = ''; why.append(f"year '{y}' is no year - cleared (the year step fills it)")
    if ref and title and (t743 := title_rules743(title, series, it, ref)):
        up['title'] = t743[0]; why.append(f"title '{title[:60]}' -> '{t743[0]}' ({t743[1]})"); title = t743[0]
    if ref and title:
        t2 = RE_SERIES_PAREN736.sub('', clean_search_title(title)).strip(' -:')
        sw_ = set().union(*(_words(n) for n, _ in series or [])) if series else set()
        if (mp_ := re.search(r'\s*\(([^()]{2,80})\)\s*$', t2)) and len(_words(mp_.group(1)) & sw_) >= 2: t2 = t2[:mp_.start()].strip(' -:')  # '(The Thursday Murder Club 2)'
        if t2 and t2 != title and not RE_BAD_TITLE733.search(t2) and (core_title(t2) == core_title(ref[1]) or _words(t2) == _words(ref[1])):  # never a shorter title ('Azarinth Healer: Book Two')
            up['title'] = t2; why.append(f"title '{title[:60]}' -> '{t2}' (series label / shop tagline)")
    fs_, fn_ = folder_series736(it)
    # 'Mushoku Tensei: Jobless Reincarnation' (the series name only) in '... Vol. 26': the folder's title with the volume
    if ref and title and fn_ and 'title' not in up and any(fold(title) == fold(n) for n, _ in series or []) and '(' not in ref[1] \
       and re.search(r'\d', ref[1]) and _words(title) < _words(ref[1]) | {fold(fn_)} and not re.search(r'\d', title):
        up['title'] = ref[1]; why.append(f"title '{title[:60]}' -> '{ref[1]}' (the series name only - the folder's volume title)")
    # F738 (review round 2): 'Warhammer 40k - Gaunt's Ghosts 12' / 'Threadbare Volume 3' (series + the folder's number, no title) and a bare
    # franchise ('Star Wars') get the folder's title
    sw2_ = set().union(*(_words(n) for n, _ in series or [])) if series else set()
    tn_ = re.findall(r'(?<![\d.])0*(\d{1,3})(?![\d.])', title or '')
    rest_ = (_words(title) - sw2_ - {'warhammer', '40k', 'vol', 'volume', 'book', 'band', 'teil', 'part'}) if title else {'x'}
    gain_ = _words(ref[1]) - sw2_ - _words(title) - {'litrpg', 'gamelit', 'isekai', 'progression', 'fantasy', 'adventure', 'romantic', 'humorous', 'edition',
                                                       'movie', 'tie', 'light', 'novel', 'vol', 'volume', 'book', 'one', 'two', 'three', 'four', 'five',
                                                       'six', 'seven', 'eight', 'nine', 'ten', 'epic', 'cultivation', 'series'}
    # F1320 ('Black Summoner: Volume 1' in 'The Bound Demon - Black Summoner, Volume 1' became 'The Bound Demon'): three or more volumes of the series are called '<series>: Volume N' - that is its form
    form_ = any(len(e_[1]) >= 3 for n, _ in series or [] if (e_ := _SIB1320.get((it.get('libraryId'), series_key732(n))))) and re.search(r'(?i)\bvol(?:ume|\.)?\s*\d+$', title or '')
    if ref and title and 'title' not in up and not form_ and gain_ and surname(ref[0]) not in fold(ref[1]).split() and ', The' not in ref[1] and (
            (fn_ and sw2_ and not rest_ and tn_ and num(tn_[-1]) == fn_ and '(' not in ref[1]) or __import__('abs_series').umbrella_series692(title)):
        up['title'] = ref[1]; why.append(f"title '{title[:60]}' -> '{ref[1]}' (series / franchise and number only - the folder's title)")
    t_ = up.get('title', title)
    fits_ = bool(ref and t_ and (core_title(t_) == core_title(ref[1]) or (_words(t_) and (_words(t_) <= _words(ref[1]) or _words(ref[1]) <= _words(t_)))))  # 'Half the World' in '01 - Half a King': no
    if fs_ and fn_ and fn_ != '0' and series and fits_:  # F1414: '00 - ' names no number, it neither takes one away nor brings the 0 back in every run ('Rescue Run' in 'Pern/00 - ...')
        new = [(n, fn_ if fold(n) == fold(fs_) and num(q) != fn_ and not SP.range_from(q, fn_) and series_key732(n) not in MF.NO_NUMBER else q) for n, q in series]  # the same series ONLY ('The Witcher' is not '... (Publication order)')
        if new != series:
            up['series'] = new; why.append(f"series number -> #{fn_} (folder '{fs_}/{fn_:>02} - ...')")
    return up, why


_HELD1323 = {}  # F1323: series name -> {number: {(title, language)}} of both libraries
_SIB1320 = {}  # F1320: (library, series key) -> (titles without the series' name, titles '<series>: Volume N') of the listing


_TITLES1320 = {}  # F1320: series folder -> {item id: title}
_SUBS1477 = {}  # F1477: (library, series key) -> {item id: (title, subtitle)}
_FOLD1380 = {}  # F1380: series folder -> {item id: the title in the folder name}
_READS1405 = {}  # F1405: narrator (lower case) -> the author lists of the audiobooks he reads
_CO1419 = {}  # F1419: series key -> [(title, author keys)] of its volumes, both editions
_AUTH1383 = {}  # F1383: author (lower case) -> the works by this name, both editions together
_WORLD1591 = {}  # F1591: (series, language) -> ({titles with a number}, {author's surname: {titles}})
_YEARS1596 = {}  # F1596: (series, language) -> {whole number: {(title, year)}} of both libraries
_MATES1323 = {}  # F1323: series folder of the e-books -> {title: language}


def series_dir1323(it):
    p = str(it.get('path') or '').rstrip('/').split('/'); r_ = next((i for i, x in enumerate(p) if x in ('ebooks', 'non_fiction_books')), None)
    return '/'.join(p[r_:-1]).lower() if r_ is not None and len(p) - r_ >= 4 else None


def siblings1320(books, audio=()):
    _WORLD1591.clear(); _YEARS1596.clear(); _CO1419.clear(); _ABROAD1413.clear(); _SIB1320.clear(); _HELD1323.clear(); _MATES1323.clear(); _TITLES1320.clear(); _FOLD1380.clear(); _SUBS1477.clear(); _AUTH1383.clear(); _READS1405.clear()
    for l_, it in audio:
        m = (it.get('media') or {}).get('metadata') or {}
        for n in {x.strip().lower() for x in str(m.get('narratorName') or '').split(',')} - {''}: _READS1405.setdefault(n, []).append(author_list732(m.get('authorName')))
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}
        if d_ := series_dir1323(it): _TITLES1320.setdefault(d_, {})[it.get('id')] = str(m.get('title') or ''); _FOLD1380.setdefault(d_, {})[it.get('id')] = folder_title854(it)
        if (d_ := series_dir1323(it)) and m.get('language'): _MATES1323.setdefault(d_, {})[fold(m.get('title'))] = A.map_language(m['language']) or ''
    for l_, it in [*books, *audio]:
        m = (it.get('media') or {}).get('metadata') or {}
        for a in author_list732(m.get('authorName')): _AUTH1383.setdefault(a.lower(), set()).add(core_title(m.get('title')))
        for n, _ in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)): _CO1419.setdefault(series_key732(n), []).append((core_title(m.get('title')), {person_key871(a) for a in author_list732(m.get('authorName'))}))
        for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)):
            w_ = _WORLD1591.setdefault((n, lang_of(m.get('language'))), (set(), {})); t_, y_ = core_title(m.get('title')), str(m.get('publishedYear') or '').strip()
            if num(q): w_[0].add(t_)
            for a in author_list732(m.get('authorName')): w_[1].setdefault(surname(a), set()).add(t_)
            if re.fullmatch(r'\d+', num(q)) and re.fullmatch(r'1[4-9]\d\d|20\d\d', y_): _YEARS1596.setdefault((n.lower(), lang_of(m.get('language'))), {}).setdefault(int(num(q)), set()).add((t_, int(y_)))
        for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)): _HELD1323.setdefault(n.lower(), {}).setdefault(num(q), set()).add((core_title(m.get('title')), lang_of(m.get('language'))))
    for l_, it in books:
        m = (it.get('media') or {}).get('metadata') or {}; t = str(m.get('title') or '')
        for n, _ in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)):
            if not (k := series_key732(n)): continue
            _SUBS1477.setdefault((l_, k), {})[it.get('id')] = (t, str(m.get('subtitle') or ''))
            e = _SIB1320.setdefault((l_, k), (set(), set()))
            if k not in series_key732(t): e[0].add(fold(t))
            elif re.fullmatch(r'(?i)' + r'[\s\W]+'.join(re.escape(x) for x in re.findall(r"[\w'’]+", n)) + r'\W+(?:book|band|vol(?:ume)?\.?)\s*\d+', t): e[1].add(fold(t))


def tail1320(lid, it, title, series, sub='', hc=None):
    """F1320 for one e-book: only one without an audiobook (that one's title is taken over by twin_step). -> {'title', 'subtitle'?} or {}"""
    if _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path')))) or any(A.TITLE_OWNERS.get((l_, A.normalize_title_text(title or ''))) for l_ in A.LIBRARY_IDS): return {}
    fs_, _ = folder_series736(it); h = hc or {}
    # 'Star Wars The High Republic Escape from Valo' (a folder name): the title behind the franchise's names is one of the fixed list, by its author - the franchise rule numbers it in the same run
    if (m := re.match(r'(?i)^(?:star wars\W+)?(?:the high republic\W+)(.+)$', title or '')) and __import__('abs_series').franchise_fixed693(m[1], author_list732(((it.get('media') or {}).get('metadata') or {}).get('authorName')) or ['?'], None): return {'title': m[1]}
    r = FR.title1320(title, series, folder_title854(it), h.get('t') or '', h.get('sp') or (), max([len((_SIB1320.get((lid, series_key732(n))) or ((),))[0]) for n, _ in series or [] if n] or [0]), fs_ or '',
                     [t for i, t in (_TITLES1320.get(series_dir1323(it)) or {}).items() if i != it.get('id')], [t for i, t in (_FOLD1380.get(series_dir1323(it)) or {}).items() if i != it.get('id')],
                     author_list732(((it.get('media') or {}).get('metadata') or {}).get('authorName')), hc is None)
    t = r[0] if r else str(title or ''); ft_ = folder_title854(it); mine = core_title(((it.get('media') or {}).get('metadata') or {}).get('title'))
    # F1474 / F1476 / F1477; the first and the last only at the first look at a new file
    if hc is None and (x := FP.series_title1474(t, series or [], ft_)): r = (x, '')
    elif hc is None and (x := FP.sister_sub1477(t, series or [], [v for n, _ in series or [] for i, v in (_SUBS1477.get((lid, series_key732(n))) or {}).items() if i != it.get('id') and core_title(v[0]) != mine])): r = (x[0], (r[1] if r else '') or x[1])
    elif x := FP.article1476(t, ft_, h.get('t')): r = (x[0], (r[1] if r else '') or x[1])
    return {} if not r else {'title': r[0], **({'subtitle': r[1]} if r[1] and sub == '' else {})}


def audio_people1430(it):
    """F1431: (narrators, authors) of the audiobook in the same folder - ((), ()) without one. Its narrator in the e-book's author field ('Catherine Taber' on 'Queen's Hope') is no author; its author may be the folder's."""
    m = (((_AUDIO_BY750.get(('__folder__', folder_key739(it.get('path')))) or (0, {}))[1]).get('media') or {}).get('metadata') or {}
    return [x.strip() for x in str(m.get('narratorName') or '').split(',') if x.strip()], author_list732(m.get('authorName'))


def file_sub1412(sub, title, authors, series, lang, lid):
    """F1412: a subtitle that came with the file and is none: another language, a label, or in fiction the title of another book of the author ('Eragon' on 'The Fork, the Witch, and the Worm'). -> bool"""
    if FR.foreign_sub1412(sub, lang_of(lang)) or FR.label_sub1412(sub, series): return True
    c = core_title(sub); return bool(c) and ':' not in str(sub) and c != core_title(title) and A.library_fiction756(lid) and any(c in _AUTH1383.get(str(a).lower(), ()) for a in authors or [])


def lost_line1440(it, title, series):
    """F1440 ('Casual Farming 8', 'The King's Curse', 'Mimic & Me 5'): before F1410 the publisher's genre line cut off an e-book's title was thrown away. The journal still has the title it stood in: the line comes back as the subtitle, once - any entry of
    the journal for the subtitle (this write too, or a rule that took one off) and any value of yours end it. Not beside an audiobook (twin_step's own search: folder, plan, title, Hardcover's book): that one's subtitle decides.
    Review: the old title must be this book's ('100th Run - Book Five: A Regressor's LitRPG Adventure' stood on what is 'Engineer's Odyssey' today: another book's file). -> line or ''"""
    lid = it.get('libraryId'); key = f"{lid}_{it.get('id')}"
    if A.journal_last(key, 'subtitle') or key not in A._LINE1440 or 'subtitle' in (A.MANUAL_FIELDS.get(key) or {}) or _same_twin(md_ := (it.get('media') or {}).get('metadata') or {}, _CTX759.get('audio') or {}, _AUDIO_BY750, _CTX759.get('links') or {}, it.get('path'))[0] or hc_twin834(key, md_): return ''
    if not {w for w in FR._k(title) if not FR._num(w) and w not in FR._LABEL} <= set(FR._k(A._LINE1440[key])): return ''
    g = FR.tagline1410(A._LINE1440[key], [{'name': n, 'sequence': q} for n, q in series or []])
    if A._UNDONE_VAL.get((key, 'subtitle')): return ''  # an undone write leaves no last entry in the journal: you decided about the subtitle, whatever stood in it
    return g[1] if g and A.normalize_title_text(g[1]) not in A.normalize_title_text(title) else ''


def junk_language1590(language, title, desc, series, it):
    """F1590 for one e-book whose text said nothing (language751 came first): a code that is none of the languages we know ('ar-SA', 'UND', empty; a real 'Spanish' stays). What we wrote ourselves - Hardcover's text and number - proves nothing. -> (language, why) or None"""
    if A.map_language(language) in set(A.LANGUAGE_MAP.values()): return None
    k = f"{it.get('libraryId')}_{it.get('id')}"; m = (it.get('media') or {}).get('metadata') or {}; own = core_title(title); L = lambda x: x if x in ('English', 'German') else None
    mates = [l for n, _ in series or [] for l in {t: l for v in (_HELD1323.get(str(n).lower()) or {}).values() for t, l in v if t != own}.values()] + [l for t, l in (_MATES1323.get(series_dir1323(it)) or {}).items() if t != fold(title)]
    r = FK.e_language1590(title, L(A.text_language(A._plain_text(A.strip_rating_block(desc or '')))) if desc and not A.journal_last(k, 'description') else None, [str(l).capitalize() for l in mates if l],
                          m.get('isbn') if not A.journal_last(k, 'isbn') else None, L(A.search_lang_hint680(title, None)))
    return r if r and A.book_lang_allowed(r[0]) else None


def _fields_all733(title, authors, year, series, it, language=False, genres=None, desc=None, subtitle=None):
    ref = folder_ref733(it)
    p_ = FR.people1396(authors, ref[0]) if ref else None  # F1396
    n_ = None if p_ or not ref else FR.people1430(authors, (), ref[0], (au_ := audio_people1430(it))[0], title or '', [n for n, _ in series or [] if n], au_[1], ref[1])  # F1430 / F1431
    up, why = fields_fix733(title, p_ or n_ and n_[0] or authors, ref)
    if n_ and n_[0]: up.setdefault('authors', n_[0]); why = why + n_[2]
    if p_ and 'authors' not in up: up['authors'] = p_; why = why + [f"author {list(authors)} -> {p_} (the folder's '{ref[0]}' among them)"]
    if ref and (a_ := FR.typo1383(up.get('authors') or authors, ref[0], lambda n: len(_AUTH1383.get(str(n).lower(), set()) - {core_title(title)}))): up['authors'] = a_; why = why + [f"authors {list(authors)} -> {a_} (a letter wrong in the file; the folder and the other books)"]  # F1383
    if ref and (a_ := FR.reader1405(cur_ := up.get('authors') or authors, ref[0], lambda n: _READS1405.get(str(n).lower(), ()), lambda n: _AUTH1383.get(str(n).lower(), set()) - {core_title(title)})): up['authors'] = a_; why = why + [f"authors {list(cur_)} -> {a_} (the narrator of other authors' audiobooks)"]  # F1405
    up2, why2 = polish736(up.get('title', title), year, series, it, ref)
    if 'title' in up2: up['title'] = up2.pop('title')
    up.update(up2)
    if language is not False and (l_ := language751(language, it.get('id'), title, desc)):  # F751
        up['language'] = l_; why2 = why2 + [f"language '{language}' -> '{l_}'"]
    elif language is not False and not str(language or '').strip() and len(ls_ := _MATES1323.get(series_dir1323(it), {})) >= 3 and len(set(ls_.values())) == 1 and (l_ := next(iter(ls_.values()))):
        # F1323 ('Ahren' in 'Der dreizehnte Paladin': no language and no readable text - the English audiobook 'Ahren' became its twin): three or more volumes in its folder, all in one language
        up['language'] = l_; why2 = why2 + [f"language (empty) -> '{l_}' (all other volumes of its folder)"]
    elif language is not False and (l_ := junk_language1590(language, title, desc, series, it)): up['language'] = l_[0]; why2 = why2 + [f"language '{language or ''}' -> '{l_[0]}' ({l_[1]})"]  # F1590
    if genres is not None and (g_ := [x for x in ebook_genres752(codes_here1373(genres, it.get('libraryId'))) if not A.genre_blocked756(x, it.get('libraryId'))]) != list(genres) and (g_ or genres):  # F752: audiobook vocabulary, no doubles; F756
        up['genres'] = g_; why2 = why2 + [f"genres {list(genres)[:6]} -> {g_}"]
    if subtitle and not A.journal_last(f"{it.get('libraryId')}_{it.get('id')}", 'subtitle') and file_sub1412(subtitle, title, up.get('authors') or authors, up.get('series') or series, up.get('language') or language or '', it.get('libraryId')):
        subtitle = up['subtitle'] = ''; why2 = why2 + ['subtitle removed (another language, series label or another book of the author)']  # F1412
    if subtitle == '' and 'title' in up and (g_ := FR.tagline1410(title, [{'name': n, 'sequence': q} for n, q in up.get('series') or series or []])) and A.normalize_title_text(g_[1]) not in A.normalize_title_text(up['title']) \
            and not _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path')))): subtitle = up['subtitle'] = g_[1]; why2 = why2 + [f"subtitle '{g_[1]}' (from the file's title)"]  # F1410
    if subtitle == '' and (l_ := lost_line1440(it, up.get('title', title), up.get('series') or series)): subtitle = up['subtitle'] = l_; why2 = why2 + [f"subtitle '{l_}' (cut off the title in an earlier run)"]  # F1440
    if subtitle is not None:  # F755: the audiobook library's Audible-independent title / subtitle rules
        tr_, w_ = title_rules755(up.get('title', title), series, up.get('authors') or authors, language if language is not False else None, subtitle)
        if tr_.get('title'): up['title'] = tr_['title']
        if 'subtitle' in tr_: up['subtitle'] = tr_['subtitle']
        if tr_: why2 = why2 + [f"title rules ({', '.join(w_)})"]
        if r_ := tail1320(it.get('libraryId'), it, up.get('title', title), up.get('series') or series, up.get('subtitle', subtitle)):  # F1320
            up.update(r_); why2 = why2 + [f"title -> '{r_['title']}' (series label / genre words behind it)"]
    return up, why + why2


def twin_md886(tw):
    """The audiobook's metadata from its listing entry in the form of a full item (authors and series as lists)."""
    m = (tw[1].get('media') or {}).get('metadata') or {}
    return {**m, 'authors': [{'name': a} for a in str(m.get('authorName') or '').split(', ') if a], 'series': [{'name': n, 'sequence': q or None} for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(tw[0]))]}


def twin_fits886(em, am, how, akey, folder=''):
    """twin_step's own conditions, without a file read: the audiobook's state allows it and it is the same book. how: _same_twin's."""
    if (A.RESULTS.get(akey) or {}).get('status') not in ('ok', 'other_edition') and not (how == 'folder' and (A.RESULTS.get(akey) or {}).get('status') in ('not_found', 'no_ratings_yet')): return False
    return same_book(MF.credited(A, em, am, akey), am)[0] or how == 'folder' and (folder_twin_ok739(em, am)[0] or folder_twin761(em, am, folder)[0])


def twin_back886(lid, it, em, up):
    """F886 ('The Goblin Emperor': the folder's #1 against the audiobook's series without a number; 'Berserk of Gluttony': the authors in another order): the
    fields among series / authors of the folder repair up that the twin step would turn back to what stands there now - written and taken back in every run.
    A repair the audiobook does not undo stays: with a wrong author on both it is no longer the same book for twin_step, the folder's author lasts."""
    tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
    if not tw or not {'series', 'authors'} & set(up): return []
    am = twin_md886(tw); akey = f"{tw[0]}_{tw[1].get('id')}"
    fixed = {**em, **{k: v for k, v in up.items() if k == 'title'}, **({'authors': [{'name': a} for a in up['authors']]} if 'authors' in up else {}),
             **({'series': [{'name': n, 'sequence': q or None} for n, q in up['series']]} if 'series' in up else {})}
    if not twin_fits886(fixed, am, 'folder', akey, (folder_ref733(it) or ('',))[0]): return []
    # without the audiobook's item (F914): only a number the e-book HAS is kept for a fresh audiobook - the folder's '01 - The Goblin Emperor' would be written now and taken off after two days
    back = ebook_updates(fixed, am, akey, {}, lid)[0]
    val = lambda k, v: [str((x.get('name') if isinstance(x, dict) else x) or '') for x in v or []] if k == 'authors' else sorted((str(x.get('name')), str(x.get('sequence') or '')) for x in v or [])
    return [k for k in ('series', 'authors') if k in up and k in back and val(k, back[k]) == val(k, em.get(k))]


def written1565(it, lid, title, up, em, source):
    """F1565 review ('The Lost Stories' in '11 - The Lost Stories': "series number -> #11" in the log of every look, abs_update refuses it, the listing got the number all the same and the series step judged from it): abs_update, but -> (its answer,
    the fields that were really written)."""
    w_ = {}; ok_ = A.abs_update(it['id'], f"{lid}_{it['id']}", title, up, em, source, written=w_)
    return bool(ok_), {k: v for k, v in w_.items() if not str(k).startswith('_')}


def yours1565(key, em, fields):
    """F1565 review: the fields among these whose present value is your own (web page, review list, by hand). They were looked at when the book was due (90 days), now after every program change: your title 'Dune' is not to be asked about each time."""
    man_ = A.MANUAL_FIELDS.get(key) or {}; return {f for f in fields if f in man_ or A.yours981(key, f, em.get(f))}


def fields_step733(lid, it, dry, st):
    """Stage 0 for one e-book: F733 title / author repair from the folder + F736 polish (year, series label, folder number). Updates the
    listing item. -> True when written."""
    m = (it.get('media') or {}).get('metadata') or {}
    # F783: 'Fuse and Mitz Vah' was split for this first look only, so the one stored name was never repaired
    up, why = _fields_all733(m.get('title'), [a for a in str(m.get('authorName') or '').split(', ') if a], m.get('publishedYear'),
                             A.split_series_name(m.get('seriesName'), lib_series_names732(lid)), it, m.get('language'), m.get('genres'), m.get('description'), m.get('subtitle') or '')
    if not up: return False
    f_ = full(it['id']); em = f_['media']['metadata']
    locks = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if 'lock_all' in locks: return False
    up, why = _fields_all733(em.get('title'), [a.get('name') for a in em.get('authors') or [] if a.get('name')], em.get('publishedYear'),
                             [(s.get('name'), str(s.get('sequence') or '')) for s in em.get('series') or [] if s.get('name')], it, em.get('language'), em.get('genres'), em.get('description'),
                             None if {'lock_title', 'lock_subtitle'} & locks else (em.get('subtitle') or ''))  # F755: the pair moves together or not at all
    # F797: a clean title that is exactly the audiobook's is right - the folder's form ('The Archer of Beast Woods' for 'The Faraway Paladin:
    # Volume 2') was written and taken back by the twin step in every run
    tw_ = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
    if 'title' in up and tw_ and em.get('title') == ((tw_[1].get('media') or {}).get('metadata') or {}).get('title') and not RE_BAD_TITLE733.search(em.get('title') or ''):
        up = {k: v for k, v in up.items() if k not in ('title', 'subtitle')}
    for k_ in twin_back886(lid, it, em, up): up.pop(k_)  # F886
    up = {k: v for k, v in up.items() if f"lock_{k}" not in locks and not (k == 'publishedYear' and 'lock_year' in locks)}
    if 'authors' in up and ('authors' in (A.MANUAL_FIELDS.get(f"{lid}_{it['id']}") or {}) or A.yours981(f"{lid}_{it['id']}", 'authors', em.get('authors'))): up.pop('authors')  # F1430 review: you chose them
    own_ = yours1565(f"{lid}_{it['id']}", em, ('title', 'subtitle', 'series', 'publishedYear', 'language'))
    if own_ & {'title', 'subtitle'}: own_ |= {'title', 'subtitle'}  # F755: the pair moves together or not at all
    up = {k: v for k, v in up.items() if k not in own_}
    if not up: return False
    if 'authors' in up: up['authors'] = [{'name': a} for a in up['authors']]
    if 'series' in up: up['series'] = [{'name': n, 'sequence': q or None} for n, q in up['series']]
    ok_, up = written1565(it, lid, em.get('title'), up, em, FIELDS_SOURCE733)
    if not up: return False  # F922: ABS keeps the old values; refused: nothing has changed, no line
    logging.info(f"   📕 '{em.get('title')}': {'; '.join(why)}")
    st['fields'] = st.get('fields', 0) + 1; ok_ = ok_ and not dry
    m.update({k: v for k, v in (('title', up.get('title')), ('authorName', ', '.join(a['name'] for a in up.get('authors') or []))) if v})
    if 'series' in up: m['seriesName'] = ', '.join(s['name'] + (f" #{s['sequence']}" if s.get('sequence') else '') for s in up['series'])
    return ok_


# F734 (stage 4, 2026-12-20: 866 e-books without a sure Hardcover match, 505 without a description): the first-publication year step
# (Wikidata / Open Library, F690) runs for them too, and an EMPTY description comes from Open Library (the work's description) - identity
# only (no ratings), sure match only (title core + author surname + language), at most OL_PER_RUN live requests per run, answers cached.
# (Google Books was tried first: without an own API key its shared daily quota is used up - HTTP 429 on the first request.)
OL_SEARCH, OL_BASE = 'https://openlibrary.org/search.json', 'https://openlibrary.org'
DESC_SOURCE734 = 'ebook_ol734'
OL_PER_RUN, OL_GAP, OL_DAYS = 200, 3.0, 60
_OL734 = {'live': 0, 'last': 0.0, 'stopped': None, 'cache': None}


def ol_pick734(docs, title, authors, lang):
    """The sure Open Library work of the book -> its key ('/works/OL..W') or None."""
    ct, surs = core_title(clean_search_title(title)), {surname(x) for a in authors for x in author_list732(a)} - {''}
    for d in docs or []:
        vt = core_title(d.get('title'))
        if not ct or not vt or (vt != ct and difflib.SequenceMatcher(None, vt, ct).ratio() < 0.92): continue
        if not surs & {surname(a) for a in d.get('author_name') or []}: continue
        ls = {lang_of(x) for x in d.get('language') or []} - {''}
        if lang and ls and lang not in ls: continue
        if d.get('key'): return d['key']
    return None


def ol_text734(w):
    d = w.get('description') if isinstance(w, dict) else None
    d = d.get('value') if isinstance(d, dict) else d
    d = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(d or ''))).strip()
    d = re.split(r'\s-{3,}\s|\s\*\*\s|\(\[source\]', d)[0].strip()  # OL appends '----------' link lists / sources
    return d if len(d) >= 80 and not RE_AUDIO_TEXT.search(d) else None


def _ol_get734(url, params=None):
    if _OL734['stopped'] or _OL734['live'] >= OL_PER_RUN: return None, False
    import requests
    wait = OL_GAP - (time.time() - _OL734['last'])
    if wait > 0: time.sleep(wait)
    _OL734['live'] += 1
    try:
        r = requests.get(url, params=params, headers={'User-Agent': 'abs-ratings/1.0 (audiobook metadata tool)'}, timeout=30)
    except requests.RequestException as e_:
        logging.info(f"        ℹ️ Open Library: no answer ({type(e_).__name__}) - asked again later"); return None, False
    finally: _OL734['last'] = time.time()
    if r.status_code in (403, 429) or r.status_code >= 500:
        _OL734['stopped'] = f"HTTP {r.status_code}"; logging.info(f"        ℹ️ Open Library descriptions paused for this run (HTTP {r.status_code})")
        return None, False
    try: return (r.json() if r.status_code == 200 else None), True
    except ValueError: return None, False


def ol_description734(key, title, authors, lang):
    if _OL734['cache'] is None: _OL734['cache'] = A.rw_json(os.path.join(A.SCRIPT_DIR, 'ol_desc_cache734.json'), track=False) or {}
    cache = _OL734['cache']
    e = cache.get(key)
    if e and time.time() - e.get('ts', 0) < OL_DAYS * 86400: return e.get('desc')
    s_, ok = _ol_get734(OL_SEARCH, {'title': clean_search_title(title) or title, 'author': surname(authors[0]) if authors else '',
                                    'fields': 'key,title,author_name,language', 'limit': 10})
    if not ok: return None
    wk = ol_pick734((s_ or {}).get('docs'), title, authors, lang)
    d = None
    if wk:
        w, ok = _ol_get734(f"{OL_BASE}{wk}.json")
        if not ok: return None
        d = ol_text734(w)
    cache[key] = {'ts': int(time.time()), 'desc': d, 'work': wk}
    A.rw_json(os.path.join(A.SCRIPT_DIR, 'ol_desc_cache734.json'), cache)
    return d


def no_hc734(key, iid, em, tags, title, authors, st):
    """An e-book without a sure Hardcover match: empty description from Open Library, the year from Wikidata / Open Library."""
    if 'lock_description' not in tags and not A.strip_rating_block(em.get('description') or '').strip() and title and authors:
        d = ol_description734(key, title, authors, lang_of(em.get("language")))
        if d:
            nd = A.build_description(d, {}, A.parse_rating_block(em.get('description') or ''))
            if nd and A.abs_update(iid, key, title, {"description": nd}, em, DESC_SOURCE734):
                logging.info(f"   📕 '{title}': description from Open Library"); st["ol_desc"] = st.get("ol_desc", 0) + 1
    if year_step766(iid, key, em, tags, _PATH766.get(iid)): return None
    if (wait_ := 'lock_year' not in tags) and A.YS._STATE.get('stopped') and year_waits1331(key, title, authors): return 'pending'
    er_ = len(A.YS._STATE.get('errors') or ())
    A.year690(iid, key, title, dict(em), tags, A.year690_titles(title, title.split(':')[0].strip()), authors, None, None, True)
    return 'pending' if wait_ and year_waits1331(key, title, authors, er_) else None


# F735 (stage 4, user 2026-12-20: 'mit goodreads dann natürlich auch wieder nur langsam in dem drip mode und dann die problembücher
# zuerst'): the Goodreads background mode takes every second turn an e-book without a Goodreads line - books without a sure Hardcover
# match first, then the others; a miss is asked again after GR_EBOOK_RETRY_DAYS. Same pace / daily cap / block pauses as the audiobooks.
GR_SOURCE735 = 'ebook_gr735'
GR_EBOOK_RETRY_DAYS = 60
_GR735 = {'list': None, 'at': 0.0}


def _gr_state_file735(): return os.path.join(A.SCRIPT_DIR, 'ebook_gr_state.json')


def gr_next_due735(skip=()):
    """The next e-book key ('lib_item') for Goodreads, or None. The listing is reloaded at most hourly."""
    if not getattr(A, 'EBOOK_LIBRARY_IDS', None): return None
    if _GR735['list'] is None or time.time() - _GR735['at'] > 3600:
        lst = []
        for lid in A.EBOOK_LIBRARY_IDS:
            try: lst += [(lid, it) for it in items(lid)]
            except Exception as e: logging.info(f"   📕 Goodreads: e-book library {lid} not listed ({type(e).__name__})")
        _GR735.update(list=lst, at=time.time())
    st = A.rw_json(_gr_state_file735(), track=False) or {}
    best = None
    for lid, it in _GR735['list']:
        key = f"{lid}_{it['id']}"
        if key in skip: continue
        d = ((it.get('media') or {}).get('metadata') or {}).get('description') or ''
        if 'Goodreads' in A.parse_rating_block(d): continue
        e = st.get(key) or {}
        if e.get('ts') and time.time() - e['ts'] < GR_EBOOK_RETRY_DAYS * 86400: continue
        rank = (0 if not (A.HC_CACHE.get(key) or {}).get('id') else 1, 0 if not e else 1, e.get('ts', 0))
        if best is None or rank < best[0]: best = (rank, key)
    return best[1] if best else None


def gr_ebook_step735(key):
    """One e-book's Goodreads lookup (sure match by the tool's page check) -> True when it was worked (also a miss), False = skip it."""
    lid, iid = key.split('_', 1)
    f_ = full(iid); em = f_['media']['metadata']
    tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if {'lock_all', 'lock_description'} & tags: return False
    cur = em.get('description') or ''
    if 'Goodreads' in A.parse_rating_block(cur): return False
    title = em.get('title') or ''; authors = [a.get('name') for a in em.get('authors') or [] if a.get('name')]
    if not title or not authors: return False
    logging.info(f"📕 Goodreads (e-book): '{title}' - {', '.join(authors)}", extra={'now': True})
    hc_ = A.HC_CACHE.get(key) or {}
    hc_gids = A.hc_fetch_gr_ids(hc_['id']) if hc_.get('id') and not A.GR_STATE['blocked'] else []
    A.GR_CTX['series'] = [(s.get('name'), s.get('sequence')) for s in em.get('series') or [] if s.get('name') and s.get('sequence')]
    A.GR_CTX['manual'] = None
    gr, status = A.get_goodreads_data(em.get('isbn'), clean_search_title(title) or title, authors, authors[0], A.GR_CACHE.get(key), hc_gids)
    if status in ('blocked', 'deferred', 'disabled'): return True  # asked again later (a block pauses the mode)
    st = A.rw_json(_gr_state_file735(), track=False) or {}
    st[key] = {'ts': int(time.time()), 'st': 'found' if gr else status}
    A.rw_json(_gr_state_file735(), st)
    if not gr: logging.info("      -> ℹ️ No Goodreads match"); return True
    if gr.get('url') and not A.DRY_RUN: A.GR_CACHE[key] = gr['url']
    nd = A.build_description(cur, {'Goodreads': gr}, A.parse_rating_block(cur), tidy=False)
    if A.normalize_desc(nd) != A.normalize_desc(cur) and A.abs_update(iid, key, title, {'description': nd}, em, GR_SOURCE735):
        logging.info("      -> ✅ Goodreads line written")
        for _, it in _GR735['list'] or []:
            if it['id'] == iid: it.setdefault('media', {}).setdefault('metadata', {})['description'] = nd
    return True


# F738 (review round 2, 2026-12-21; the chain checked 'Throne of Glass': the file is right, ABS shows 'The Assassin and the Empire: A
# Throne of Glass Novella'): a swap the word check of folder_mismatch cannot see because the other book's title shares words with the
# folder. Prefilter on the listing, then the file's OWN OPF decides: when the OPF title is the folder's book and not the ABS title, the
# F731 repair takes the OPF's data. (Same OPF title as ABS = the file itself is another book or a title variant: never touched here.)
def same_title837(t, ot, series=()):
    """F837 (2026-12-22: 'The Ascension' <-> 'Mark of the Crijik 5: The Ascension: A LitRPG Adventure' swapped in every run, 9 books, and lost their
    Goodreads rating each time): one title is a whole part of the other one between ':' / ' - ' = the same book, no swap. Words in brackets
    ('Sunrise on the Reaping (The Hunger Games)'), a name in series ('Chapterhouse: Dune') and a bare 'Volume 3' name no book."""
    k = lambda x: fold(re.sub(r"['’‘`]", '', str(x or '')))
    split = lambda x: [k(p_) for p_ in re.split(r'\s*:\s*|\s+[-–—]\s+', re.sub(r'\s*[(\[][^()\[\]]*[)\]]', '', str(x or '')))]
    no_ = {k(x) for x in series} | {''}
    a, b = k(t), k(ot)
    if not a or not b: return False
    if a == b: return True
    # the FIRST part alone is often only the series ('Mistborn' in 'Mistborn: The Final Empire') - it does not make two volumes one book
    in_ = lambda x, y: x in split(y)[1:] and x != split(y)[0] and x not in no_ and not re.fullmatch(r'(?:vol|volume|book|part|band|teil|buch) ?(?:\d+|[ivx]+|one|two|three)?', x)
    return in_(a, ot) or in_(b, t)


def hidden738(it):
    m = (it.get('media') or {}).get('metadata') or {}; t = m.get('title') or ''; ref = folder_ref733(it)
    if not ref or not t or folder_mismatch(it) or series_folder885(it): return False  # F885: a folder that names only the series says nothing about the title ('Chrysalis 6' in the file wiped the cleaned book)
    ft, at = fold(ref[1]), fold(t)
    if core_title(t) == core_title(ref[1]) or at.startswith(ft) or at.endswith(ft): return False
    return not (_words(t) <= _words(ref[1]) or _words(ref[1]) <= _words(core_title(t)))


_LABEL1740 = {'volume', 'vol', 'book', 'part', 'band', 'teil', 'buch'}


def fits1740(t, *refs):
    """Review of F1740: does the title of today say nothing that is not in refs (file's title, folder ...)? No strange word (one slip of the pen is none) and its volume numbers in the same order in ONE of them:
    'Part 5, Volume 2' is not 'Part 2, Volume 5', 'The Tyrant Baru Cormorant' not 'The Traitor Baru Cormorant', the bare name of the series ('The Wandering Inn' in '19 - Couriers Outbound') no volume of it, a title in another
    script nothing we can read. refs: the file's title, the book's folder, then the wider ones. -> (fits, its numbers)"""
    k = lambda x: fold(re.sub(r"['’‘`]", '', str(x or ''))); no = dict(A._NUMW675)
    nums = lambda x: [n for b, w in zip(['', *k(x).split()], k(x).split()) if (n := str(int(w)) if w.isdigit() else b in _LABEL1740 and no.get(w) or len(w) > 1 and str(A.roman_int(w.upper()) or ''))]
    inside = lambda a, b: (lambda i: all(x in i for x in a))(iter(b))
    word = lambda x: {w for a, w in zip(['', *k(x).split()], k(x).split()) if w in _words(w) and not nums(f'{a} {w}'.strip() if a in _LABEL1740 else w)}; ref = set().union(*map(word, refs)); mine = nums(t)
    return all(w in _LABEL1740 or w in ref or difflib.get_close_matches(w, ref, 1, 0.85) for w in word(t)) and any(inside(mine, nums(r)) for r in refs) and bool(mine or word(t) & word(' '.join(map(str, refs[:2])))) and (bool(word(t)) or not re.search(r'[^\W\d_a-zA-Z\u00c0-\u024f]', str(t))), mine


def own_title1740(key, t, ot, it=None):
    """F1740 ('Ascendance of a Bookworm: Part 5, Volume 2', the file and the folder say 'Part 5 - Avatar of a Goddess Volume 2'): the title of today is our own work and the journal knows the file's title
    as one it had before: no other book's metadata. The repair would have put the file's title back and emptied year, genres, subtitle and series ('The Faraway Paladin 1', 2026-12-22; 31 books in a dry run).
    Review: the journal alone is no proof - ABS may show another volume whose title we once wrote here (a twin's, or a swap somebody else put right), so today's title must also fit the file or the folder (`fits1740`).
    Without a line in the journal (a new id, a lost file): the same volume numbers and no word that file and folders do not have."""
    A.journal_last(key, 'title'); e = A._TITLES1740.get(key)
    p = str((it or {}).get('path') or '').rstrip('/').split('/')[-3:]; ser = ((it or {}).get('media') or {}).get('metadata', {}).get('seriesName') or ''
    if it and (g := fits1740(t, ot, p[-1], *p[:-1]))[0] and g[1] and g[1] == fits1740(ot, ot)[1]: return True
    return bool(e) and fold(e[0]) == fold(t) and any(fold(x) == fold(ot) or _words(x) and _words(x) == _words(ot) for x in e[1]) and (not it or fits1740(t, ot, p[-1], *p[:-1], re.sub(r'#\S+', '', ser))[0])


def hidden_swap738(lid, it, dry, st):
    if not hidden738(it): return False
    t = it['media']['metadata'].get('title') or ''; ref = folder_ref733(it)
    o = parse_opf731(read_opf731(it['id'])); ot = o.get('title') or ''
    if not ot or fold(ot) == fold(t) or _words(ot) == _words(t) or core_title(ot) == core_title(t): return False
    if fold(t).startswith(fold(ot)) or fold(t).endswith(fold(ot)): return False  # 'Star Wars: Thrawn' = OPF 'Thrawn'
    if own_title1740(f"{lid}_{it['id']}", t, ot, it): return False
    au_ = ((it['media']['metadata']).get('authorName') or '').split(', ')  # the same words by another author ('Awakening') = another book
    if same_title837(t, ot, [x['name'] for x in o.get('series') or []]) and (not o.get('authors') or not any(au_) or any(same_author761(x, y) for x in o['authors'] for y in au_)): return False
    if not (core_title(ot) == core_title(ref[1]) or _words(ref[1]) <= _words(ot) or _words(ot) <= _words(ref[1])): return False
    ok_ = repair_from_opf731(lid, it, dry)
    if ok_: st['hidden_swap'] = st.get('hidden_swap', 0) + 1
    return ok_


# F761 (full audit 2026-12-21, 4,872 e-books: 36 e-books not matched with the audiobook in their OWN folder, 65 more left out because the
# audiobook had no rating yet): the folder is made by the chain from that audiobook - what still speaks against it is only spelling.
def _name_keys761(a):
    """Comparable forms of an author name: its words sorted (Isshiki Ichika = Ichika Isshiki), without titles / 'aka ...' / notes."""
    a = re.sub(r'(?i)\s+(?:aka|a\.k\.a\.)\s.*$|\([^)]*\)?|,?\s+(?:ph\.?d|m\.?d|jr|sr)\.?$', '', str(a or '')).replace('’', "'")
    return sorted(w for w in re.findall(r"[^\W_]+", fold(a.replace("'", ''))) if w)


def same_author761(a, b):
    """Two spellings of ONE person: the same words in another order, joined words (RavensDagger), one inside the other (Nevil Shute
    Norway), or one typing slip in a 2+ word name (Yameshita / Yamashita). Never only a shared surname."""
    x, y = _name_keys761(a), _name_keys761(b)
    if not x or not y: return False
    if x == y or ''.join(re.findall(r'[^\W_]+', fold(str(a).replace('’', "'").replace("'", '')))) == ''.join(re.findall(r'[^\W_]+', fold(str(b).replace('’', "'").replace("'", '')))): return True
    s_, l_ = (set(x), set(y)) if len(x) <= len(y) else (set(y), set(x))
    if len(s_) >= 2 and s_ <= l_: return True
    return len(x) >= 2 and len(x) == len(y) and len(set(x) & set(y)) >= len(x) - 1 and difflib.SequenceMatcher(None, ' '.join(x), ' '.join(y)).ratio() >= 0.9


def _title_wo_labels761(t):
    """A title without what is no volume number: '[Parts 1 to 10]', ', 1 of 2', '½' = '1/2', ': 17 Turbulent Tales', ': 40 Years ...'."""
    t = str(t or '').replace('½', ' 1/2')
    w_ = {w: str(i) for i, w in enumerate('one two three four five six seven eight nine ten eleven twelve'.split(), 1)}
    t = re.sub(r'(?i)\b(volume|book|part)\s+(' + '|'.join(w_) + r')\b', lambda m: f"{m.group(1)} {w_[m.group(2).lower()]}", t)
    t = re.sub(r'\s*\[[^\]]*\]|,?\s*\b\d+\s+of\s+\d+\b|(?<=\d)\s+1/2\b', ' ', t)
    return re.sub(r'\s+', ' ', re.sub(r'(?<=:)(\s*)\d+(?=\s+[^\W\d_]{4,})', r'\1', t)).strip()


def folder_twin761(eb, ab, folder=''):
    """The audiobook in the e-book's own folder, after same_book and folder_twin_ok739 said no. -> (ok, why). Needs the SAME person as
    author - or an author field that names nobody of the folder (file junk: 'jonas', 'Dads', 'Scourged (Retail)') while the folder author
    is the audiobook's - and a title that carries the audiobook's title: equal without labels, or the audiobook's own volume name at the
    end of a series string ('Forgotten Realms:Legend of Drizzt 26:Companions Codex 02:Rise of the King'). A number that says another
    volume of the same series still wins ('Melody of Mana 5' in the folder of #1)."""
    le, la = lang_of(eb.get('language')), lang_of(ab.get('language'))
    if le and la and le != la: return False, f"language {le} vs {la}"
    ea = [x for a in eb.get('authors') or [] for x in author_list732(a.get('name'))]; aa = [x for a in ab.get('authors') or [] for x in author_list732(a.get('name'))]
    if not aa: return False, 'the audiobook has no author'
    au_ok = any(same_author761(x, y) or (surname(x) and surname(x) == surname(y)) for x in ea for y in aa)
    if not au_ok:
        fa_ok = bool(folder) and any(same_author761(folder, y) for y in aa)
        fw_ = set(_name_keys761(folder)) | {w for y in aa for w in _name_keys761(y)}
        junk_ = all(not (set(_name_keys761(x)) & fw_) and (len(_name_keys761(x)) < 2 or re.search(r'(?i)[(\d]|retail', x)
                    or fold(re.sub(r'\(.*$', '', x)).strip() == fold(core_title(eb.get('title')))) for x in ea)
        if not (fa_ok and junk_): return False, 'no shared author'
    te, ta = _title_wo_labels761(eb.get('title')), _title_wo_labels761(ab.get('title'))
    ce, ca = fold(te), fold(ta)
    if not ce or not ca: return False, 'no title'
    nums_ = lambda t: [str(int(x)) for x in re.findall(r'(?<![\d.])(\d{1,3})(?![\d.]|[^\W\d_])', t)]
    names_ = {series_key732(s_.get('name')) for s_ in ab.get('series') or [] if s_.get('name')}
    tail_ = fold(re.split(r':|\s-\s', te)[-1])
    if tail_ == ca and len(ca) >= 4 and series_key732(ab.get('title')) not in names_: return True, "the audiobook's volume name after the series labels"
    if series_key732(ab.get('title')) not in names_ and re.fullmatch(re.escape(ca) + r'\s+0*\d{1,3}', ce): return True, "the audiobook's volume name with a file number"
    if nums_(te) == nums_(ta) and (ce == ca or ce.startswith(ca) or ca.startswith(ce) or core_title(te) == core_title(ta)): return True, 'the audiobook in the same folder (same title and numbers)'
    we, wa = ce.split(), ca.split()
    if nums_(ta) and nums_(te) == nums_(ta) and set(wa) <= set(we): return True, 'the audiobook in the same folder (same numbers, longer title)'
    vol_ = re.match(r'(.*?\b(?:vol(?:ume)?|book|band|part)\b\.?\s*\d+)', ta, re.I)
    if vol_ and ce.startswith(fold(vol_.group(1))): return True, 'the audiobook in the same folder (same volume)'
    return False, 'title or volume number differs'


def folder_twin_ok739(eb, ab):
    """The audiobook in the e-book's folder is its twin although the titles differ (the OPF title of the file is another form: 'Otherland'
    for 'City of Golden Shadow'): a shared author surname and the same language are still required."""
    ae = {surname(x) for a in eb.get('authors') or [] for x in author_list732(a.get('name'))} - {''}
    aa = {surname(x) for a in ab.get('authors') or [] for x in author_list732(a.get('name'))} - {''}
    if ae and aa and not ae & aa: return False, 'no shared author'
    le, la = lang_of(eb.get('language')), lang_of(ab.get('language'))
    if le and la and le != la: return False, f"language {le} vs {la}"
    if not _nums_ok739(eb, ab): return False, "a volume number of the e-book's title is not the audiobook's"
    # review round 3 ('Thrawn: Treason' #3 in the folder of 'Thrawn' #1): the same series with another number -> the OPF decides (F739b)
    an_ = {series_key732(s.get('name')): num(s.get('sequence')) for s in ab.get('series') or [] if s.get('name')}
    if any(an_.get(series_key732(s.get('name'))) and num(s.get('sequence')) and an_[series_key732(s.get('name'))] != num(s.get('sequence'))
           for s in eb.get('series') or [] if s.get('name')): return False, "the series volume number is not the audiobook's"
    return True, 'the audiobook in the same folder'


def _nums_ok739(eb, ab):
    """Every volume number in the e-book's title is one of the twin's (title, subtitle, series numbers) - 'Melody of Mana 5' in the
    folder of 'Melody of Mana' #1 is another volume (a wrong file for the chain), never relabelled. Not counted: years (4 digits),
    '13th' / '40k', numbers of a series NAME ('12 Miles Below')."""
    nums_ = lambda t: {int(x) for x in re.findall(r'(?<![\d.])(\d{1,3})(?![\d.]|[^\W\d_])', str(t or ''))}
    names_ = set().union(*(nums_(s.get('name')) for s in (eb.get('series') or []) + (ab.get('series') or []))) if (eb.get('series') or ab.get('series')) else set()
    tw_ = nums_(ab.get('title')) | nums_(ab.get('subtitle')) | {int(float(num(s.get('sequence')))) for s in ab.get('series') or []
                                                                 if re.fullmatch(r'\d+(?:\.\d+)?', num(s.get('sequence')))}
    return not (nums_(eb.get('title')) - tw_ - names_)


def _hc_sub_match740(eb, hc, title, authors):
    """F740 (review round 4, 142 'no sure match' in the catch-up log): Hardcover holds the full title with its subtitle ('Cosmology: A Very
    Short Introduction', 'Livewired: The Inside Story...') or the e-book carries a series / author head ('Book of the Dead: Awakening',
    'Tom Clancy Red Winter') - the same title core and the same author are a sure match."""
    if not authors or not hc.get('authors') or not A.match_author(authors, ', '.join(hc.get('authors') or [])): return False
    ht = core_title(hc.get('title'))
    if not ht or len(ht) < 4: return False
    cands = {core_title(title), core_title(strip_author733(title, authors[0]))}
    if ':' in str(title or ''):
        head, tail = str(title).split(':', 1)
        if any(fold(head) == fold(s.get('name')) or series_key732(head) == series_key732(s.get('name')) for s in eb.get('series') or []):
            cands.add(core_title(tail))
    return ht in cands - {''}


# F743 (user 2026-12-21: 'allein in den ersten 3 Reihen haufenweise Fehler bei den E-Book-Titeln ... nicht ständig die Reihe vorne dran'):
# title rules for e-books (mostly those without an audiobook twin - the twin's title wins in twin_step): ISBN as title, the series name in
# front ('Die Phileasson Saga - Himmelsturm', 'Arcane Kingdom Online: Death Match', '[Phileasson-Saga 01] • Elfenkrieg', 'Die Chroniken
# von Azuhr. Die Weiße Königin'), a bare leading number ('03 Siege of Darkness'), quotes around the title, the folder's casing
# ('Three men on the bummel'). The folder title (made by the chain from the audiobook / its pick) is the guard each time.
def label1526(head, tail, hk, ft):
    """F1526 ("Ranger's Apprentice 12: The Royal Ranger", #11 here, folder 'The Royal Ranger - A New Beginning'): '<own series> <number>' in front is a label, the publisher's number may be another one than ours; the folder must
    confirm the rest. Beyond title_rules743's fits_: the rest is the first part of the folder's title (then that title, whole: the audiobook's), or the folder's title without the recording's note behind it ('... (Full-Cast Edition)').
    A folder that has the label itself is no witness against it ('Dungeon Life 3 - An Isekai LitRPG', 'Blessed Time 2 Coda'). 'Hell Difficulty Tutorial 7: A LitRPG Adventure' in the folder of volume 1 says nothing of the kind: another volume's file. -> title or None"""
    tail = tail.strip(' -:'); nq = lambda x: fold(re.sub("['’]", '', x)); same = lambda a, b: bool(_words(a)) and nq(a) == nq(b)
    if not (m := re.fullmatch(r'(.*\D)\s*#?\d{1,3}(?:\.\d+)?\s*', head)) or series_key732(m[1]) != hk or series_key732(tail) == hk or __import__('abs_series').franchise_series692(head): return None
    f = re.sub(r'(?i)\s*\([^()]*\b(?:edition|narrated|read by|gelesen)\b[^()]*\)$', '', ft)
    if same(tail, f): return tail
    first, sep, rest = re.sub(r'\s+[-–]\s+', ': ', f, count=1).partition(': ')
    if not sep or len(_words(tail)) < 2 or not same(tail, first) or not _words(rest): return None
    # review: a label behind the title in the folder's name is no part of it ('The Royal Ranger - Ranger's Apprentice, Book 12', '... - A Novel')
    return tail if FR.genre_like(rest) or series_key732(rest) == hk or fold(m[1]) in fold(rest) or re.search(r'(?i)\b(?:book|vol(?:ume)?|band|teil|part)\.?\s*\d|\bun(?:abridged|gekürzt)', rest) else f'{first}: {rest}'


def title_rules743(title, series, it, ref):
    """-> (new title, reason) or None."""
    t, ft = str(title or '').strip(), ref[1]
    fits_ = lambda x: bool(x) and (core_title(x) == core_title(ft) or fold(x).replace(' ', '') == fold(ft).replace(' ', '')
                                   or (_words(x) and _words(x) == _words(ft)))
    if re.fullmatch(r'(?i)[\dX-]{9,17}(?:\s*\(\w\))?', t) and not re.fullmatch(r'[\d\s-]+', ft):
        return ft, 'an ISBN was the title - the folder title'
    if len(t) > 2 and t[0] in '"“„\'' and t[-1] in '"”“\'' and fits_(t[1:-1].strip()):
        return t[1:-1].strip(), 'quotes around the title'
    fs_, _ = folder_series736(it)
    heads_ = [n for n, _ in series or [] if n] + ([fs_] if fs_ else [])
    m_ = re.match(r'^\s*\[([^\]]{2,80})\]\s*[-–•:.]?\s*(.+)$', t)  # '[Phileasson-Saga 01] • Elfenkrieg'
    if m_ and fits_(m_.group(2)): return m_.group(2).strip(), 'the series label in front'
    cuts_ = [(t[:s.start()], t[s.end():]) for s in re.finditer(r'\s*(?:[:.•]|\s[-–])\s+|\s*[:•]\s*', t)][:6]  # every separator, left to right
    for h in heads_:
        hk = series_key732(h)
        for head_, tail_ in cuts_:
            if hk and head_.strip() and not __import__('abs_series').franchise_series692(head_) and series_key732(re.sub(r'\s*\d+(?:\.\d+)?\s*$', '', head_)) == hk and fits_(tail_.strip()):
                return FP.own_no1475(tail_.strip(' -:'), series, ft), 'the series name in front'
            if hk and (x := label1526(head_, tail_, hk, ft)): return x, 'series and number in front'
    m_ = re.match(r'^\d{1,3}\s+(?=\D)(.+)$', t)  # '03 Siege of Darkness', '6 SystemShift'
    if m_ and not re.search(r'\d', ft[:3]) and fits_(m_.group(1)):
        return (m_.group(1) if fold(m_.group(1)) == fold(ft) else ft), 'a volume number in front'
    if t != ft and t.lower() == ft.lower() and sum(w[:1].isupper() for w in ft.split()) >= sum(w[:1].isupper() for w in t.split()) + 2:  # 'Three men on the bummel' (not 'Upon The')
        return ft, "the folder's spelling"
    return None


# F742 (user 2026-12-21: 'bitte auch schauen dass ebooks in zukunft automatisch gescheite cover bekommen'): an e-book without a cover or
# with a tiny one (< 500 px on the long side - 50 without, ~4 % tiny in a sample) gets a PORTRAIT cover from Open Library (by its ISBN,
# else the sure Open Library work's cover); never an audiobook's square cover. The old cover is backed up (abs_set_cover replace).
COVER_SOURCE742 = 'ebook_cover742'
COVER_MIN742 = 500


def image_size742(b):
    """(width, height) of a jpg / png / webp from its header, or None."""
    import struct
    b = bytes(b or b'')
    if b[:8] == b'\x89PNG\r\n\x1a\n' and len(b) >= 24: return struct.unpack('>II', b[16:24])
    if b[:2] == b'\xff\xd8':
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xFF: i += 1; continue
            if b[i + 1] in (0xC0, 0xC1, 0xC2): h, w = struct.unpack('>HH', b[i + 5:i + 9]); return w, h
            i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP' and b[12:16] == b'VP8 ' and len(b) >= 30:
        w, h = struct.unpack('<HH', b[26:30]); return w & 0x3fff, h & 0x3fff
    return None


def cover_ok742(size):
    return bool(size) and max(size) >= COVER_MIN742 and size[1] > size[0] * 1.15


def _ol_cover742(url):
    """The image behind an Open Library cover URL when it is a good portrait cover, else None."""
    import requests
    if _OL734['stopped'] or _OL734['live'] >= OL_PER_RUN: return None
    wait = OL_GAP - (time.time() - _OL734['last'])
    if wait > 0: time.sleep(wait)
    _OL734['live'] += 1
    try: r = requests.get(url, headers={'User-Agent': 'abs-ratings/1.0 (audiobook metadata tool)'}, timeout=60)
    except requests.RequestException: return None
    finally: _OL734['last'] = time.time()
    if r.status_code in (403, 429): _OL734['stopped'] = f"HTTP {r.status_code}"; return None
    return url if r.status_code == 200 and cover_ok742(image_size742(r.content)) else None


# F750 (user 2026-12-21: 'es gibt viele bücher die richtige mist cover haben ... text auf weiß' / 'lieber ein cover mit nur 500px höhe das
# nach etwas aussieht als hochauflösender mist'): a sample of 150 showed calibre title pages (510x680 text on white) and pattern
# placeholders. The cover is BAD when missing, tiny, not portrait, or 'text-like' (one colour fills most of it, few colours). A bad cover is
# replaced from, in this order: Apple Books (the publisher's e-book cover, sure match by title + author), Hardcover, Open Library (both
# only when the candidate itself is no text-like / blank image), and at last the audiobook twin's artwork as a portrait (blurred backdrop).
# A decent cover is never swapped for resolution.
_AUDIO_BY750 = {}  # by_title of run_task (folder keys -> audiobook twin), for the artwork fallback
_AUDIO_GENRES752 = set()  # genre keys the audiobook library uses (run_task) - the e-book genre vocabulary
_AUDIO_GENRE_NAMES755 = {}  # F755: genre key -> the audiobook library's most used spelling ('cyberpunk' -> 'Cyberpunk')
_APPLE750 = {'live': 0, 'last': 0.0, 'stopped': None}
APPLE_PER_RUN, APPLE_GAP = 300, 3.5


def _img750(data):
    try:
        from PIL import Image
        import io
        return Image.open(io.BytesIO(data)).convert('RGB')
    except Exception: return None


def text_like750(data):
    """True for a title page / placeholder: one colour fills >= 60 % and the picture has <= 40 colours (Pillow; False without it)."""
    im = _img750(data)
    if im is None: return False
    from collections import Counter
    sm_ = im.resize((48, 72)); px = [sm_.getpixel((x, y)) for y in range(72) for x in range(48)]
    dom = max(Counter((p[0] // 48, p[1] // 48, p[2] // 48) for p in px).values()) / len(px)  # coarse: a gradient counts as one colour
    cols = len({(p[0] // 32, p[1] // 32, p[2] // 32) for p in px})
    return dom >= 0.6 and cols <= 40 and not emblem1564(im)


def plain1564(rows, ink):
    """F1564 review: one flat colour, no hole, no dent: a triangle, a corner, a disc, a slanted panel is a made page's decoration like the bar, nothing drawn (the default covers of the shops have such a triangle). rows: {y: [first x, last x]}."""
    n, area = sum(ink.values()), sum(b - a + 1 for a, b in rows.values())
    if max(ink.values()) < 0.85 * n or n < 0.97 * area: return False
    def side(k, sg):  # the outline pulled straight on one side -> how much it adds
        O, P = sorted((y, sg * v[k]) for y, v in rows.items()), []; under = lambda L: sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(L, L[1:]))
        for q in O:
            while len(P) > 1 and (P[-1][0] - P[-2][0]) * (q[1] - P[-2][1]) - (P[-1][1] - P[-2][1]) * (q[0] - P[-2][0]) >= 0: P.pop()
            P.append(q)
        return under(P) - under(O)
    return side(1, 1) + side(0, -1) <= 0.06 * area


def emblem1564(im):
    """F1564 (2026-12-25, the publisher's covers of The Lord of the Rings - black, a gold and green emblem, white letters - were thrown away as 'text-like', 'The Return of the King' kept a shop's own picture): is
    something DRAWN on this plain ground? Every title page and placeholder met so far (Otherland, Do No Harm, Daughter of the Forest, 'image not available', the penguin alone, Goodreads' g, an empty frame) has a light
    ground: those are never excused, 'What If?' neither. On a dark or coloured one: a connected shape of a third of the width, a third of the height or a quarter of both ('The Books of Earthsea', thin gold lines), that is no row of letters, no frame, bar or panel, with lettering
    beside it (a mark alone is no cover). A design of letters only ('The Dawn of Everything') stays text-like: nothing tells it from a made page."""
    from collections import Counter
    W, H = (160, 240) if im.height > im.width * 1.15 else (200, 200); d = im.convert('RGB').resize((W, H), 4).tobytes(); px = [d[i:i + 3] for i in range(0, len(d), 3)]  # 4 = box filter
    key = lambda p: (p[0] // 32, p[1] // 32, p[2] // 32); top = Counter(map(key, px)).most_common(1)[0][0]; g = [p for p in px if key(p) == top]
    bg = [sorted(p[c] for p in g)[len(g) // 2] for c in range(3)]
    if min(bg) >= 160: return False
    on = bytearray(max(abs(p[0] - bg[0]), abs(p[1] - bg[1]), abs(p[2] - bg[2])) > 45 for p in px); S = []  # S: (top, width, height, how full its rows are from end to end) of every connected shape
    for i in range(W * H):
        if not on[i]: continue
        on[i] = 0; todo, rows, ink = [i], {}, Counter()
        while todo:
            j = todo.pop(); y, x = divmod(j, W); ink[px[j][0] // 48, px[j][1] // 48, px[j][2] // 48] += 1; a = rows.setdefault(y, [x, x]); a[0] = min(a[0], x); a[1] = max(a[1], x)
            for k in (v * W + u for v in range(max(0, y - 1), min(H, y + 2)) for u in range(max(0, x - 1), min(W, x + 2))):
                if on[k]: on[k] = 0; todo.append(k)
        w, h = max(b for _, b in rows.values()) - min(a for a, _ in rows.values()) + 1, max(rows) - min(rows) + 1
        S.append((min(rows) / H, w / W, h / H, sum(b - a + 1 for a, b in rows.values()) / (w * h) if not (w >= 0.12 * W and h >= 0.15 * H and plain1564(rows, ink)) else 1))
    if sum(0.008 <= h <= 0.2 and w <= 0.3 for _, w, h, _ in S) < 6: return False
    letter = lambda s: s[2] < 0.3 and any(t is not s and abs(t[2] - s[2]) <= 0.2 * s[2] and abs(t[0] - s[0]) <= 0.2 * s[2] and t[1] >= 0.4 * s[1] for t in S)  # another one as high beside it
    return any((h >= 0.15 and w >= 0.33 or h >= 0.22 and w >= 0.24 or h >= 0.3 and w >= 0.12) and f < (0.8 if w > 0.9 else 0.93) and not (w > 0.9 and h > 0.9) and not letter(s) for s in S for _, w, h, f in (s,))


def cover_bad750(data):
    sz = image_size742(data)
    if not sz: return 'unreadable'
    if sz[1] > sz[0] * 1.15 and (v_ := cover_verdict853(data)) in PLACEHOLDER1170: return v_  # F1030 / F1170: a drawing, no cover - also a small one (a 'tiny' cover of the file may be taken)
    if max(sz) < COVER_MIN742: return 'tiny'
    if not sz[1] > sz[0] * 1.15: return 'not portrait'
    if text_like750(data): return 'text-like'
    return ''


def _get750(url, params=None, gap_state=None, gap=0.0, per_run=None):
    import requests
    if gap_state is not None:
        if gap_state['stopped'] or gap_state['live'] >= (per_run or APPLE_PER_RUN): return None
        w = gap - (time.time() - gap_state['last'])
        if w > 0: time.sleep(w)
        gap_state['live'] += 1
    try: r = requests.get(url, params=params, headers={'User-Agent': 'abs-ratings/1.0 (audiobook metadata tool)'}, timeout=40)
    except requests.RequestException: return None
    finally:
        if gap_state is not None: gap_state['last'] = time.time()
    if r.status_code in (403, 429) and gap_state is not None: gap_state['stopped'] = f"HTTP {r.status_code}"
    return r if r.status_code == 200 else None


def same_tail768(title, track):
    """The shop title's part after ':' is only a tagline / label ('A Novel', 'Book One of ...', 'An Isekai LitRPG', '(Series Book 2)') or is
    in the e-book's title too - a real tail names another volume."""
    tr_ = re.sub(r'\s*[(\[][^()\[\]]*[)\]]\s*$', '', str(track or ''))
    if ':' not in tr_: return True
    tail = fold(tr_.split(':', 1)[1]).strip()
    if not tail or tail in fold(title): return True
    return bool(re.search(r'(?i)\b(?:novels?|novella|roman|memoir|thriller|story|stories|tale|litrpg|gamelit|romance|mystery|adventure|edition|anniversary|book (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)|volume|classics?|the original|a true)\b', tail))


def same_volume767(a, b):
    """Both titles carry the same volume numbers (1 - 3 digits, zeros off; a year or no number at all is fine)."""
    n_ = lambda t: {int(x) for x in re.findall(r'(?<![\d.])(\d{1,3})(?![\d.]*\d|[^\W\d_])', str(t or ''))}
    return n_(a) == n_(b)


def edition_title_fits767(e, em):
    """The Hardcover edition carries the e-book's own title (its cover shows it): equal, one inside the other, or 0.85 similar - and the
    same volume numbers when both have some. Hardcover's language field alone let a French 'La Vie secrète des arbres' through."""
    t_, o_ = core_title(e.get('title')), core_title(em.get('title'))
    if not t_ or not o_: return False
    na, nb = [{int(x) for x in re.findall(r'(?<![\d.])(\d{1,3})(?![\d.]*\d|[^\W\d_])', str(x_ or ''))} for x_ in (e.get('title'), em.get('title'))]
    if na and nb and na != nb: return False
    return t_ == o_ or difflib.SequenceMatcher(None, t_, o_).ratio() >= 0.85 or (len(min(t_, o_, key=len)) >= 5 and re.search(r'\b' + re.escape(min(t_, o_, key=len)) + r'\b', max(t_, o_, key=len)) is not None)


_APPLEHITS770 = {}  # (title, first author, language) -> entries of this run


RE_COMIC778 = re.compile(r'(?i)\bgraphic novels?\b|\bmanga\b|\bcomics?\b|\bcomic[- ]?(?:book|adaption|adaptation)\b')


RE_OWNCOMIC780 = re.compile(r'(?i)^white sand\b')  # user 2026-12-21: these comics stay in the e-book library - their comic cover is the right one


def comic_of778(title, name, genres=(), desc=''):
    """F778: the shop entry / edition is the COMIC version of the novel ('Prodigy: The Graphic Novel', 'The Midnight Library' drawn by Fred
    Fordham) - its cover and text are not the novel's. Not when the e-book itself is called so. F1691: nor is the edition retold for children ('Unbroken (The Young Adult Adaptation)')."""
    if CT.RE_YOUNG_NAME1691.search(str(name or '')) and not CT.RE_YOUNG_NAME1691.search(str(title or '')): return True
    if RE_COMIC778.search(str(title or '')) or RE_OWNCOMIC780.search(str(title or '')): return False
    return bool(RE_COMIC778.search(str(name or '')) or any(RE_COMIC778.search(str(g)) for g in genres or []) or re.search(r'(?i)\bgraphic novel\b', str(desc or '')))


def apple_raw1310(title, authors, lang, store='', room=lambda: True):
    """F1310: Apple's whole answer for this e-book, asked once per run (covers, F770 texts and the F1310 step share it) -> (answered, [entry]). A time-out, HTTP 403 / 429 or a used-up limit is no answer.
    room(): False = the caller's own budget is used up, only an answer that is already here counts."""
    k_ = ('raw', title, authors[0], lang, store)
    if k_ in _APPLEHITS770: return True, _APPLEHITS770[k_]
    if not store and (r_ := _APPLE853.get(('ebook', title, authors[0], lang))) is not None: return True, r_
    if not room(): return False, []
    r = _get750('https://itunes.apple.com/search', {'term': f"{clean_search_title(title) or title} {authors[0]}", 'media': 'ebook', 'entity': 'ebook',
                                                     'limit': 10, 'country': store or ('de' if lang == 'german' else 'us')}, _APPLE750, APPLE_GAP)
    try: res = r.json().get('results') if r is not None else None
    except (ValueError, AttributeError): res = None
    if not isinstance(res, list): return False, []
    _APPLEHITS770[k_] = [x for x in res if isinstance(x, dict)]
    return True, _APPLEHITS770[k_]


def apple_hits770(title, authors, lang, store=''):
    """Apple Books entries that surely are this book: title core, author surname, no foreign tail / volume number / language -> [entry]."""
    ct = core_title(clean_search_title(title)); surs = {surname(x) for a in authors for x in author_list732(a)} - {''}
    if not ct or not surs: return []
    k_ = (title, authors[0], lang, store)
    if k_ in _APPLEHITS770: return _APPLEHITS770[k_]
    ok, res = apple_raw1310(title, authors, lang, store)
    if not ok: return []
    out = []
    for x in res:
        tt = core_title(x.get('trackName'))
        if not tt or (tt != ct and difflib.SequenceMatcher(None, tt, ct).ratio() < 0.92 and not front1181(x.get('trackName'), tt, ct)): continue
        if CT.another_work(x.get('trackName'), title, authors, ''): continue  # F1181
        if not surs & {surname(a) for a in re.split(r'\s*(?:,|&| and | und )\s*', str(x.get('artistName') or ''))}: continue
        if not same_tail768(title, x.get('trackName')): continue  # 'Genghis: Lords of the Bow' for 'Genghis'
        if not same_volume767(title, x.get('trackName')): continue  # 'Mushoku Tensei ... Vol. 17' for volume 4
        if comic_of778(title, x.get('trackName'), x.get('genres'), x.get('description')): continue
        dl_ = A.text_language(str(x.get('description') or ''))  # Apple names no language: an Italian 'Tanequil' / 'Isaac Newton'
        if lang and (lang_of(dl_) != lang if dl_ else _letters755(x.get('description')) > 200): continue  # also a text in no language we know (Spanish 'Pachinko')
        out.append(x)
    out.sort(key=lambda x: len({surname(a) for a in re.split(r'\s*(?:,|&| and | und )\s*', str(x.get('artistName') or ''))} - surs))  # F1181: 'Mark Haddon & Simon Stephens' is the stage play: after the entries of our authors alone
    _APPLEHITS770[k_] = out
    return out


def front1181(name, tt, ct):
    """F1181 ('Return of the Thief' was taken for 'The Thief', whose e-book then showed volume 6): what stands before the title is a label with its own mark ('Artemis Fowl - The Arctic Incident') or
    only a number, not the beginning of another title."""
    if not tt.endswith(' ' + ct): return False
    front = tt[:-len(ct)].strip()
    if re.fullmatch(r'(?:(?:the|a|an|der|die|das|book|volume|vol|band|teil|\d+)\s*)+', front): return True
    return any(core_title(p) == ct for p in re.split(r'\s+[-–—|•]\s+|\s*[|•,)]\s*|\.\s+', str(name or ''))[1:])


def foreign_art1181(url, lang):
    """F1181: Apple names many pictures by their ISBN; '9788835708483.jpg' is an Italian edition, whatever its text says."""
    m = re.search(r'/(97[89]\d{10})[^/]*$', re.sub(r'/\d+x\d+bb\.(?:jpg|png)$', '', str(url or '')))
    return bool(m and lang) and not A.isbn_group_fits(m.group(1), lang.capitalize())


RE_ISBN_ART1697 = re.compile(r'/97[89]\d{10}[^/]*$')  # Apple names a publisher's picture by its ISBN; a reprinter's is 'cover.png'
RE_DRAWN_ART1697 = re.compile(r'(?i)chatgpt[ _-]?image|dall[·_-]?e[ _-]|midjourney')  # 'ChatGPT_Image_Mar_29_2025....png' ('Lord Hornblower')
_ART1697 = {'url': ''}  # the address of the last picture taken


def isbn_art1697(url): return bool(RE_ISBN_ART1697.search(re.sub(r'/\d+x\d+bb\.(?:jpg|png)$', '', str(url or ''))))


def apple_cover750(title, authors, lang, bad=lambda d_: False, store='', isbn=False):
    """The publisher's cover from Apple Books (sure match: apple_hits770) -> (url, bytes) or None. bad (F1181): not this picture, the next entry's then. store (F1697): another country's shop. Review: a publisher's picture (named by
    its ISBN) goes before a reprinter's of the same title ('White Fang': the first of 11 was the Oxford Text Archive's form); isbn: only such ones."""
    surs = {surname(x) for a in authors for x in author_list732(a)}; more_ = lambda x: len({surname(a) for a in re.split(r'\s*(?:,|&| and | und )\s*', str(x.get('artistName') or ''))} - surs)
    hits = [x for x in apple_hits770(title, authors, lang, store) if not RE_DRAWN_ART1697.search(str(x.get('artworkUrl100') or ''))]
    hits = sorted((x for x in hits if not isbn or isbn_art1697(x.get('artworkUrl100'))), key=lambda x: (more_(x), not isbn_art1697(x.get('artworkUrl100'))))
    for x in hits[:2] if store else hits:
        u = re.sub(r'/\d+x\d+bb\.(?:jpg|png)$', '/3000x3000bb.jpg', str(x.get('artworkUrl100') or ''))
        if re.search(r'(?i)/coverArt\.', u) or foreign_art1181(u, lang): continue  # Apple's own generated placeholder (title on a plain background)
        im = _get750(u) if u else None
        if im is not None and (why_ := cover_bad750(im.content)): drop1564(im.content, 'Apple Books', why_); _PLAIN1696.extend([(im.content, 'Apple Books')] if why_ == 'text-like' else []); continue  # F1564, F1696
        if im is not None and not bad(im.content): _ART1697['url'] = u; return u, im.content
    return None


RE_SHOP770 = re.compile(r"(?i)\b(?:this (?:book|ebook|e-book|edition|title) (?:has been|is|was|contains|includes|features)|digitally|formatted|public domain|table of contents|illustrated edition|"
                        r"complete (?:works|collection)|free (?:audio|ebook)|summary of|study guide|analysis of|unofficial|box(?:ed)? set|this is a reproduction|classics? (?:edition|collection|library)|vorliegende (?:übersetzung|ausgabe)|gemeinfrei|erste auflage|neu überarbeitet\w*|originalgetreu\w*|inhaltsverzeichnis)\b")


def apple_clean770(d_, lang, cut=True):
    """Apple's description without its own notes (DRM) and without the praise / backlist blocks at its end -> HTML or '' (no good description). cut=False: only the notes."""
    d_ = re.sub(r'(?i)<(?!/?(?:p|br|b|i|em|strong)\b)[^>]*>', ' ', d_)
    if '<' not in d_: d_ = '<p>' + re.sub(r'\n\s*\n', '</p><p>', d_).replace('\n', '<br>') + '</p>'
    d_ = re.sub(r"(?i)<(p|b|i|em|strong)\b[^>]*>\s*(?:at the publisher[’']s request,?\s*)?[^<]*?\b(?:DRM|digital rights management)\b[^<]*</\1>", '', d_)
    d_ = re.sub(r"(?i)(?:at the publisher[’']s request,?\s*)?[^.<>]*\b(?:sold|provided|available)\s+without\s+(?:digital rights management|DRM)\b[^.<>]*\.?", '', d_)
    if not cut: return d_
    # praise / backlist blocks at the end ('... — Library Journal', 'Witches Abroad Lords and Ladies') make it look cut off: they go
    for _ in range(12):
        if desc_ok755(d_, lang.capitalize() if lang else None): return d_
        m_ = re.search(r'(?is)(?:<br\s*/?>|<p\b[^>]*>)(?:(?!<br\s*/?>|<p\b).)*$', d_)
        if not m_ or m_.start() == 0 or _letters755(d_[:m_.start()]) < 250: break
        d_ = re.sub(r'(?i)(?:\s|<br\s*/?>)+$', '', d_[:m_.start()])
    return ''


def apple_description770(title, authors, lang, sub='', series=()):
    """F770: the publisher's description on Apple Books for a book whose own text speaks of the audiobook / is missing and Hardcover has none -> HTML or ''. Since F1310 with its matching and its checks of the
    text (apple_text.find): this step had only the surname and any tail with 'story' / 'novel' (another Haddon's 'The Curious Incident', 'Tower: The Lost Story of Anna', a text of 'Books 1-6') and wrote first."""
    return apple_text.find(sys.modules[__name__], {'title': title or '', 'sub': sub or '', 'authors': authors, 'series': list(series), 'lang': lang}, lambda: True)[1] if title and authors and lang else ''


def _candidate_ok750(url):
    r = _get750(url)
    if r is not None and (why_ := cover_bad750(r.content)): drop1564(r.content, 'edition', why_); return None  # F1564
    return (url, r.content) if r is not None else None


def portrait_from_square750(data):
    """The audiobook artwork as a 2:3 portrait: the picture in the middle, a blurred, darkened copy of it filling the backdrop -> jpg bytes."""
    im = _img750(data)
    if im is None or cover_verdict853(data, im) in WRONG853: return None  # F1030: a drawing or a page is no artwork
    if im.height > im.width * 1.15: return None  # F1171: a book cover on an audiobook (often this e-book's own) is no artwork: its middle would be cut out of it
    from PIL import ImageFilter, ImageEnhance
    import io
    W, H = 1000, 1500
    side = min(im.size); im = im.crop(((im.width - side) // 2, (im.height - side) // 2, (im.width + side) // 2, (im.height + side) // 2))
    bg = ImageEnhance.Brightness(im.resize((H, H)).crop(((H - W) // 2, 0, (H + W) // 2, H)).filter(ImageFilter.GaussianBlur(40))).enhance(0.6)
    bg.paste(im.resize((W, W)), (0, (H - W) // 2))
    out = io.BytesIO(); bg.save(out, 'JPEG', quality=90)
    return out.getvalue()


def set_cover_bytes750(iid, key, title, data, source, replace):
    """Upload a cover file (the old one backed up first, like abs_set_cover) -> True when ABS took it."""
    if replace and A.brake922(key, title, {'cover': ('(cover)', f'(file {source})')}, source): return False
    if A.DRY_RUN: A.journal_change(iid, key, title, 'cover', '(dry run)', f'(file {source})', source); return True
    old = None
    if replace:
        try:
            rb = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=60)
            if rb.status_code != 404:  # F853 review: 404 = the file is gone, nothing to keep (the error page was kept as the 'old cover'); any other error stops here
                if rb.status_code != 200 or not rb.content: raise OSError(f"HTTP {rb.status_code}")
                os.makedirs(os.path.join(A.SCRIPT_DIR, 'cover_backup'), exist_ok=True)
                old = os.path.join(A.SCRIPT_DIR, 'cover_backup', f"{iid}_{A.RUN_ID}.{A.image_ext(rb.content)}")
                if not os.path.exists(old):
                    with open(old, 'wb') as f: f.write(rb.content)
        except Exception as e:
            logging.warning(f"        ⚠️ Old cover of '{title}' could not be backed up ({e}): cover NOT replaced"); return False
    try:
        r = A.abs_session.post(f"{A.ABS_URL}/api/items/{iid}/cover", files={'cover': ('cover.jpg', data, 'image/jpeg')}, headers={'Content-Type': None}, timeout=120)
        ok_ = r.status_code == 200 and bool((r.json() or {}).get('success'))
    except Exception: ok_ = False
    if ok_:
        A.journal_change(iid, key, title, 'cover', old, f'(file {source})', source)
        (_CVSTATE765.get(iid) or {}).pop('cg', None)  # F1174
    return ok_


# F763 (user 2026-12-21: 3 wrong covers in Artorian's Archives; all 4,872 covers looked at): ABS had kept ANOTHER book's picture on items
# whose metadata was repaired after a mix-up ('Acme' with 'His Dark Materials'), while the e-book file holds the right one. Now
#  - a NEW e-book: the picture ABS shows must be the file's own cover (compared once), else the file's cover is set;
#  - ebook_cover_check.json {'<lib>_<item>': {'code', 'why'}} (from a visual check): the listed covers are replaced - the file's own cover
#    first (unless it is the one complained about), then Apple Books, Hardcover, the audiobook artwork; the picture complained about is
#    never set again. Handled entries leave the list; nothing better found -> review list.
COVER_CHECK763 = 'ebook_cover_check.json'
_COVERLIST763 = {'d': None, 'changed': False}


def isbn_known763(isbn, hid):
    """Hardcover lists this ISBN at the e-book's own sure book."""
    i13 = isbn13_755(isbn)
    if not hid or not i13: return False
    d_ = hc_ask760('query($id:Int!, $i:[String!]!, $j:[String!]!){ editions(where:{book_id:{_eq:$id}, _or:[{isbn_13:{_in:$i}}, {isbn_10:{_in:$j}}]}, limit:1){ id } }',
                   {'id': int(hid), 'i': [i13 or '-'], 'j': [isbn10_755(i13) or '-']}) if i13 else None
    return bool((d_ or {}).get('editions'))


def dhash763(data):
    """256-bit difference hash of a picture, None when unreadable."""
    im = _img750(data)
    if im is None: return None
    p_ = list(im.convert('L').resize((17, 16)).getdata())
    return sum(1 << (r * 16 + c) for r in range(16) for c in range(16) if p_[r * 17 + c] > p_[r * 17 + c + 1])


def same_picture763(a, b, limit=48):
    x, y = dhash763(a), dhash763(b)
    return x is not None and y is not None and bin(x ^ y).count('1') <= limit


def epub_cover763(content):
    """The cover picture inside an EPUB (OPF meta 'cover' / 'cover-image' / an image named cover) -> bytes or None."""
    import io, zipfile, posixpath, urllib.parse
    try:
        z = zipfile.ZipFile(io.BytesIO(content)); names = z.namelist()
        opf = next((n for n in names if n.lower().endswith('.opf')), None)
        if not opf: return None
        t = z.read(opf).decode('utf-8', 'replace'); items_ = []
        for tag in re.findall(r'<(?:\w+:)?item\b[^>]*>', t): items_.append(dict((k.lower(), v) for k, v in re.findall(r'([\w:-]+)\s*=\s*["\']([^"\']*)', tag)))
        cid = None
        for tag in re.findall(r'<(?:\w+:)?meta\b[^>]*>', t):
            g = dict((k.lower(), v) for k, v in re.findall(r'([\w:-]+)\s*=\s*["\']([^"\']*)', tag))
            if g.get('name', '').lower() == 'cover': cid = g.get('content'); break
        img = lambda g: g.get('media-type', '').startswith('image/') and 'svg' not in g.get('media-type', '')
        c = next((g for g in items_ if cid and cid in (g.get('id'), g.get('href')) and img(g)), None) or next((g for g in items_ if 'cover-image' in g.get('properties', '') and img(g)), None) \
            or next((g for g in items_ if img(g) and re.search(r'(?i)cover', g.get('id', '') + ' ' + posixpath.basename(g.get('href', '')))), None)
        if not c: return None
        n_ = posixpath.normpath(posixpath.join(posixpath.dirname(opf), urllib.parse.unquote(c.get('href', ''))))
        return z.read(n_) if n_ in names else None
    except Exception: return None


def _abs_cover763(iid):
    r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=60)
    return r.content if r.status_code == 200 else None


def _file_cover763(iid):
    r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/ebook", timeout=180)
    return epub_cover763(r.content) if r.status_code == 200 and r.content[:2] == b'PK' else None


# F765 (user 2026-12-21: 'laufend versucht werden, Cover im richtigen Format zu finden ... gerne auch aus besseren Quellen ... von Kindle?'):
# the Kindle edition's own cover (Hardcover names the Kindle ASIN of the sure book's e-book edition; Amazon's image server has it in full
# size, 1600 x 2560) is asked first, then Apple Books, then the pictures of ALL Hardcover editions in the book's language. A cover of the
# wrong FORMAT (squat like 600 x 800 = cut off top and bottom, square, over-tall) or under 500 px is replaced when a right one is found; else it is
# asked again after 7, 30, 90 days (state 'cv': [time, tries]).
AMZ_GAP765, AMZ_PER_RUN765 = 1.0, 6000
LOWRES766 = 900  # user 2026-12-21 'gerne auch niedrige Auflösungen durch bessere Cover ersetzen': under this height a clearly larger one is looked for
_AMZ765 = {'live': 0, 'last': 0.0, 'stopped': None}
CV_DAYS765 = (7, 30, 90)
RATIO765 = (1.38, 1.75)


def cover_due765(s_):
    """A cover searched in vain (or only the audiobook artwork) is due again: 7, 30, then every 90 days."""
    cv = (s_ or {}).get('cv')
    return bool(cv and cv[1] and time.time() - cv[0] >= CV_DAYS765[min(cv[1], len(CV_DAYS765)) - 1] * 86400)


def again1030(all_, state, faulty=(), cap=1500):
    """F1030: an e-book cover searched for its format ('cut off') waits up to 90 days, and nobody looks at the picture meanwhile - calibre's placeholder
    (590 x 750) is one of them. Each waiting cover is looked at once ('cp': 2 since F1170), a placeholder is due at once."""
    n = 0; t0 = time.monotonic()
    for l_, i_ in all_:
        s_ = state.get(i_['id']) or {}; cv = s_.get('cv')
        if cv and cv[1] and s_.get('cp') != 2 and not shown_cover857(i_.get('media')) and volume_of1174(l_, i_): s_.update(cp=2, cv=[0, 1]); continue  # F1174: the volume counts now: once at once
        if not cv or not cv[1] or s_.get('cp') == 2 or cover_due765(s_) or f"{l_}_{i_['id']}" in faulty or not shown_cover857(i_.get('media')): continue
        if {'lock_all', 'lock_cover'} & __import__('abs_series').expand_locks(A.item_tags(i_)): continue
        if s_.get('cp') and not str(i_['media'].get('coverPath')).startswith('/metadata/'): s_['cp'] = 2; continue  # in the book's folder: looked at before, no second read from the array
        if n >= cap or time.monotonic() - t0 > WAIT_SECS1174: break  # once for the stock (1,383 on 2026-12-23), then only what waits newly
        n += 1
        try: r = A.abs_session.get(f"{A.ABS_URL}/api/items/{i_['id']}/cover", params={'raw': 1}, timeout=60)
        except Exception: continue
        if r.status_code != 200: continue
        s_['cp'] = 2
        if cover_bad750(r.content) in PLACEHOLDER1170 or photo1172(r.content): s_['cv'] = [0, 1]  # time 0: cover_step742 counts its tries from the start
    if n > 20: logging.info(f"   📕 {n} waiting e-book covers looked at once more ({time.monotonic() - t0:.0f} s)")
    return n


# F1174 (user 2026-12-23: 'Blood of the Fold', 'Soul of the Fire', 'Die Stadt der Träumenden Bücher', 'Eragon 2' show no picture): ABS names a cover.jpg at the import that it never
# wrote (the item's folder is unchanged since then). It answers 404; every step took that for a failed request and left the book alone, and the path counted as 'has a cover'.
LOST_DAYS1174, LOST_SECS1174, WAIT_SECS1174 = 7, 15, 25  # seconds a run spends on them: audiobooks and e-books 15 each, waiting covers 25 (1,361 after the deploy: spread over a few runs)


def gone1174(r):
    """ABS itself says 404 for a picture (plain text 'Not Found'). A page (text/html) comes from a proxy or an unknown route: no answer."""
    return r.status_code == 404 and 'html' not in str((getattr(r, 'headers', None) or {}).get('Content-Type') or '').lower()


def cover_file_gone1174(iid):
    """ABS answers 404 for the picture: the file is not there. Any other answer or none: not known -> False. Only the head of the answer is read."""
    r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=60, stream=True)
    try: return gone1174(r)
    finally: getattr(r, 'close', lambda: None)()


def lost_covers1174(rows, state, cap=1500, on_gone=None):
    """Every cover ABS keeps itself (/metadata/..., never the array) is asked for once a week ('cf'; 'ts' = the last look at an audiobook's), one known to be lost ('cg') in every full run. A lost one is due at once. -> new ones."""
    n, bad, t0, out, now = 0, 0, time.monotonic(), [], int(time.time())
    todo = [(l_, i_) for l_, i_ in rows if isinstance(state.get(i_['id']), dict) and shown_cover857(i_.get('media')) and str(i_['media'].get('coverPath')).startswith('/metadata/')
            and not i_.get('isMissing') and (state[i_['id']].get('cg') or now - max(state[i_['id']].get('cf') or 0, state[i_['id']].get('ts') or 0) >= LOST_DAYS1174 * 86400)]
    for l_, i_ in sorted(todo, key=lambda x: (not state[x[1]['id']].get('cg'), state[x[1]['id']].get('cf') or 0)):
        if n >= cap or bad >= 3 or time.monotonic() - t0 > LOST_SECS1174: break
        s_ = state[i_['id']]; n += 1
        try: gone = cover_file_gone1174(i_['id'])
        except Exception: bad += 1; continue
        bad = 0
        if gone and not s_.get('cg'): out.append(i_); continue
        s_['cf'] = now  # a lost one is searched already: its usual waits
        if not gone: s_.pop('cg', None)
    if len(out) > 10 and len(out) > 0.02 * n:  # the folder /metadata is not there (a mount, a restore): nothing is marked, asked again in the next run
        logging.warning(f"   🖼️ ABS finds no file for {len(out)} of {n} covers - its /metadata folder seems to be missing, nothing is changed"); return []
    for i_ in out:
        s_ = state[i_['id']]; s_.update(cf=now, cg=1); logging.info(f"   🖼️ '{(i_['media'].get('metadata') or {}).get('title')}': ABS names a cover, but the file does not exist - a new one is searched")
        on_gone(s_) if on_gone else None
    return [i_['id'] for i_ in out]


def no_cover1174(iid, media):
    """Has the book no picture to show? (path empty, a file ABS cannot show, or the file is lost)"""
    return not shown_cover857(media) or bool((_CVSTATE765.get(iid) or {}).get('cg') or (_ACSTATE1174.get(iid) or {}).get('v') in ('missing', 'broken'))


_ACSTATE1174 = {}  # the audiobooks' cover state of this run (audio_covers853)
_VOLUMES1174 = {}  # (series, author's surname, language) -> [(from, to, library id, item)]: the e-books that hold several numbers of a series


def volumes1174(rows):
    """'Four Past Midnight' #1-4."""
    _VOLUMES1174.clear()
    for l_, i_ in rows:
        m = (i_.get('media') or {}).get('metadata') or {}
        for sn, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)):
            g = re.fullmatch(r'\s*(\d+)\s*[-–]\s*(\d+)\s*', str(q or ''))
            if g and int(g.group(1)) < int(g.group(2)): _VOLUMES1174.setdefault((series_key732(sn), surname((author_list732(m.get('authorName')) or [''])[0]), lang_of(m.get('language'))), []).append((int(g.group(1)), int(g.group(2)), l_, i_))


def volume_of1174(lid, it):
    """The ONE e-book whose numbers hold this book's number in the same series (same author, same language) -> item or None: 'The Library Policeman' #3 -> 'Four Past Midnight' #1-4."""
    m = (it.get('media') or {}).get('metadata') or {}; au = surname((author_list732(m.get('authorName')) or [''])[0]); la = lang_of(m.get('language')); out = {}
    for sn, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid)) if au and la else ():
        if re.fullmatch(r'\s*\d+(?:\.0+)?\s*', str(q or '')): out.update({v[3]['id']: v[3] for v in _VOLUMES1174.get((series_key732(sn), au, la), []) if v[0] <= float(q) <= v[1] and v[3]['id'] != it.get('id')})
    return next(iter(out.values())) if len(out) == 1 else None


def cover_format765(data):
    """'' for a cover in book format (height 1.38 - 1.75 x width, 500+ px high), else what is wrong."""
    sz = image_size742(data)
    if not sz: return 'unreadable'
    r_ = sz[1] / max(sz[0], 1)
    if r_ < 1.15: return 'square'
    if r_ < RATIO765[0]: return 'cut off (squat format)'
    if r_ > RATIO765[1]: return 'too narrow'
    return 'tiny' if sz[1] < 500 else ''


SQUAT774 = 1.48  # user 2026-12-21 ('A Conjuring of Ravens', 800 x 1113 = 1.39, letters cut off on three sides): real book covers are 1.5 - 1.6


def cover_ratio774(data):
    sz = image_size742(data) or (1, 0)
    return sz[1] / max(sz[0], 1)


def look_alike776(a, b):
    """The same picture for the eye, also where dhash is unsure (large even areas: 'A Scanner Darkly'): grey 32 x 48 thumbnails correlate."""
    try:
        import io
        from PIL import Image
        v = [list(Image.open(io.BytesIO(x)).convert('L').resize((32, 48)).getdata()) for x in (a, b)]
    except Exception: return False
    v = [[p - sum(x) / len(x) for p in x] for x in v]; n = (sum(p * p for p in v[0]) * sum(p * p for p in v[1])) ** 0.5
    return n > 0 and sum(p * q for p, q in zip(*v)) / n >= 0.93


def photo1172(data):
    """F1172 (e-book 'Isaac Newton', 304 x 500: a photo of the book on a grey table): a full rectangle on an even ground, 7 % and more of it free on all four sides, and nothing
    outside the rectangle - a designed cover has lettering or lines there ('Die Gefährten', 'The Nickel Boys'). 9,800 covers of the stock: this one only (full to 0.95, the next 0.88)."""
    im = _img750(data)
    if im is None or im.height <= im.width * 1.15: return False
    W, H = 150, 200; px = im.resize((W, H), 4).load()  # 4 = box filter
    ring = [px[x, y] for x in range(W) for y in (*range(12), *range(188, H))] + [px[x, y] for y in range(12, 188) for x in (*range(10), *range(140, W))]
    bg = tuple(sorted(p[c] for p in ring)[len(ring) // 2] for c in range(3)); off = lambda p: max(abs(a - b) for a, b in zip(p, bg)) > 40
    if sum(map(off, ring)) > 0.02 * len(ring): return False
    on = [[off(px[x, y]) for x in range(W)] for y in range(H)]
    ys, xs = [y for y in range(H) if sum(on[y]) > 30], [x for x in range(W) if sum(on[y][x] for y in range(H)) > 40]
    if not ys or not xs: return False
    inside = sum(on[y][x] for y in range(ys[0], ys[-1] + 1) for x in range(xs[0], xs[-1] + 1))
    around = sum(on[y][x] for y in range(max(ys[0] - 2, 0), min(ys[-1] + 3, H)) for x in range(max(xs[0] - 2, 0), min(xs[-1] + 3, W)))
    return inside >= 0.92 * (ys[-1] - ys[0] + 1) * (xs[-1] - xs[0] + 1) and sum(map(sum, on)) - around <= 5


def cover_good765(data): return bool(data) and not cover_format765(data) and not text_like750(data) and cover_verdict853(data) not in PLACEHOLDER1170 and not photo1172(data)


_PLAIN1696 = []  # F1696: publishers' pictures of the present search thrown away only because they are plain [(bytes, source)]
_DROP1564 = {'why': {}, 'said': set()}  # F1564: offers of the present search thrown away for their look {md5: (source, reason)}; the books of this run that have their line


def drop1564(data, src, why=''):
    """F1564: an offered picture is thrown away: remembered with its reason (nobody saw for days that the right cover of 'The Fellowship of the Ring' was offered and dropped). -> None"""
    if data:
        sz = image_size742(data); why = why or cover_bad750(data) or cover_format765(data) or ('photo of a book' if photo1172(data) else 'not good enough')
        _DROP1564['why'].setdefault(CT.md5(data), f"{src}{' %d x %d' % sz if sz else ''}: {why}")


def dropped1564(em):
    """One line per book and run about them."""
    w = list(_DROP1564['why'].values()); _DROP1564['why'].clear(); k = f"{em.get('title')}|{em.get('authorName') or [a.get('name') for a in em.get('authors') or []]}"
    if not w or k in _DROP1564['said']: return
    _DROP1564['said'].add(k); logging.info(f"   🖼️ '{em.get('title')}': {len(w)} cover{'s' if len(w) > 1 else ''} offered, not taken ({'; '.join(w[:4])}{'; ...' if len(w) > 4 else ''})")


def amazon_cover765(asin):
    """The Kindle cover of an ASIN: full size, else the 500 px one -> bytes or None (Amazon answers a 43-byte dot when it has none)."""
    if not re.fullmatch(r'B0[0-9A-Z]{8}', str(asin or '')): return None
    return _amazon_picture1697(asin)


def _amazon_picture1697(asin):
    for v_ in ('.01.MAIN._SCRM_.jpg', '.01._SCLZZZZZZZ_.jpg'):
        r = _get750(f"https://m.media-amazon.com/images/P/{asin}{v_}", None, _AMZ765, AMZ_GAP765, AMZ_PER_RUN765)
        if r is not None and len(r.content) > 5000 and image_size742(r.content): return r.content
    return None


_EDS766 = {}  # Hardcover book id -> answer of HC_EDITIONS766 (this run)
HC_EDITIONS766 = ("query($id:Int!){ books_by_pk(id:$id){ description } editions(where:{book_id:{_eq:$id}}, order_by:{users_count:desc_nulls_last}, limit:60){ "
                  "isbn_13 isbn_10 asin title audio_seconds reading_format_id users_count publisher{ name } language{ language } image{ url width height } } }")


HC_EDITIONS819 = ("query($ids:[Int!]){ books(where:{id:{_in:$ids}}){ id description editions(order_by:{users_count:desc_nulls_last}, limit:60){ "
                  "isbn_13 isbn_10 asin title audio_seconds reading_format_id users_count publisher{ name } language{ language } image{ url width height } } } }")


def prefetch819(keys, n_ed=10, books=True):
    """F819 (user 2026-12-22 'the runs take too long' + 5,000 requests a day later): the known Hardcover books of the next e-books in bulk - the
    book data 100 per request, the edition lists 10 per request - instead of two requests per book. What is missing here is asked singly as before."""
    if not A.HARDCOVER_ENABLED or A.HC_STATE.get('disabled'): return 0
    ids = sorted({int(i) for k in keys if (i := (A.HC_CACHE.get(k) or {}).get('id'))})
    if books and any(i not in A.HC_PREFETCH for i in ids): A.hc_prefetch(keys)
    for i in ids:
        if i not in _EDS766 and (k_ := answer_get855(eds_key855(i))) is not None: _EDS766[i] = k_  # F855
    todo = [i for i in ids if i not in _EDS766]
    for a in range(0, len(todo), n_ed):
        d_ = hc_ask760(HC_EDITIONS819, {'ids': todo[a:a + n_ed]})
        if d_ is None: break
        for b in d_.get('books') or []:
            if isinstance(b, dict) and b.get('id') and isinstance(b.get('editions'), list): _EDS766[int(b['id'])] = {'books_by_pk': {'description': b.get('description')}, 'editions': b['editions']}; answer_put855(eds_key855(b['id']), _EDS766[int(b['id'])])
    return len(ids)


def editions766(hid):
    """All data of the sure book's editions, asked once per run -> dict or None (Hardcover did not answer)."""
    if hid not in _EDS766:
        d_ = answer_get855(eds_key855(hid))  # F855
        if d_ is None:
            d_ = hc_ask760(HC_EDITIONS766, {'id': int(hid)})
            if d_ is None: return None
            answer_put855(eds_key855(hid), d_)
        _EDS766[hid] = d_
    return _EDS766[hid]


def best_cover765(em, hid, bad=lambda d_: False, like=None):
    """_best_cover765 and, F1564, a line about what was offered and thrown away."""
    _DROP1564['why'].clear()
    _PLAIN1696.clear()
    try: return _best_cover765(em, hid, bad, like)
    finally: dropped1564(em)


def edition_fits765(em, hid, lang):
    """-> f(edition of Hardcover): it shows the e-book's title, in its language; without a language the ISBN group (or, for Kindle, the title alone) decides."""
    el = lambda e: lang_of(str(((e.get('language') or {}).get('language')) or ''))
    grp = lambda e: A.isbn_group_fits(isbn13_755(e.get('isbn_13')) or isbn13_755(e.get('isbn_10')) or '', (lang or 'english').capitalize()) if (e.get('isbn_13') or e.get('isbn_10')) else None
    names_ = [a.get('name') for a in em.get('authors') or [] if a.get('name')]
    return lambda e: edition_title_fits767(e, em) and not CT.another_work(e.get('title'), em.get('title'), names_, hid) and not comic_of778(em.get('title'), f"{e.get('title') or ''} {e.get('subtitle') or ''}") and grp(e) is not False and (el(e) == lang or (not el(e) and (grp(e) or str(e.get('asin') or '').startswith('B0'))))


WORSE1696 = ('WRONG', 'LANG', 'LANGUAGE', 'DEFAULT', 'PLAIN', 'REPRINT')  # what a publisher's plain design is better than; not a small, cut off or square picture of the right book
PRINTS1697 = 4  # print editions whose picture is asked for at Amazon, per search


def more_covers1697(em, hid, bad, worse=False):
    """F1697 (2026-12-25: 71 covers stood on the list of bad ones, most of them searched in vain: 'Homo Deus' showed the Slovene edition although Hardcover knows eleven English print editions by number; its own pictures of them are 500 px
    high or missing): further sources, only for a cover on that list and only after Kindle, Apple Books and Hardcover had nothing or a small picture (better1697), in the waits of F954 (1, 7, 30, 90 days) and the portions of F1563. At most 13 requests a book, none at Hardcover (its editions are here already):
     1. Apple Books in the British shop (English books): 1 search, its first 2 pictures;
     2. Amazon's picture of the print editions of the sure Hardcover book in our language, by ISBN-10: the 4 with the most readers (1 - 2 requests each), until one is 1200 px high; the highest one that is good;
     3. Open Library: 1 search, 1 picture (the edition with exactly this title in our language).
    worse (F1696, 'Apollo 13': the Polish cover stayed because Apple's own picture, 1852 x 2758, is plain): another edition's, another book's or a made page stands there now: then the publisher's plain design is better, if its
    ground is no light one (text on white is what must go) and title and author can be read. Every picture goes through the gate (F1181), and the title must be readable on it. -> (bytes, source) or (None, '')"""
    lang = lang_of(em.get('language')); authors = [a.get('name') for a in em.get('authors') or [] if a.get('name')]
    if not em.get('title') or not authors or not lang or not CT.able(): return None, ''
    _DROP1564['why'].clear(); plain = list(_PLAIN1696); bad_ = CT.gate(em, hid, bad); pics = []
    def good(c, src): return bool(c) and (cover_good765(c) or drop1564(c, src) is not None) and not bad_(c) and (CT.shows(c, em) or drop1564(c, src, 'the title cannot be read on it') is not None)
    try:
        if lang == 'english':
            try: ap = apple_cover750(em['title'], authors, lang, lambda d_: not good(d_, 'Apple Books (gb)'), store='gb')
            except Exception: ap = None
            if ap: return ap[1], 'Apple Books (gb)'
        eds = [e for e in (_EDS766.get(int(hid)) or {}).get("editions") or [] if isinstance(e, dict) and not e.get("audio_seconds") and e.get("reading_format_id") != 2] if hid else []  # asked by _best_cover765
        fits = edition_fits765(em, hid, lang); nums = list(dict.fromkeys(i for e in eds if fits(e) and (i := isbn10_755(isbn13_755(e.get('isbn_13')) or isbn13_755(e.get('isbn_10'))))))
        for i in nums[:PRINTS1697]:
            if good(c := _amazon_picture1697(i), 'Amazon (print)'): pics.append(c)
            if pics and image_size742(pics[-1])[1] >= 1200: break
        if pics: return max(pics, key=lambda c: min(image_size742(c)[1], 1600)), 'print edition (Amazon)'
        try: c = open_library853({'title': em['title'], 'sub': em.get('subtitle'), 'authors': authors, 'lang': lang, 'series': [(s.get('name') or '', s.get('sequence')) for s in em.get('series') or [] if isinstance(s, dict)]})[1]
        except Exception: c = None
        if good(c, 'Open Library'): return c, 'Open Library'
        for c, src in plain + _PLAIN1696 if worse else ():
            if not dark1696(c) or cover_format765(c) or image_size742(c)[1] < 1000 or cover_verdict853(c) in WRONG853 or bad_(c) or not CT.shows(c, em) or not CT.signed1696(c, em): continue
            return c, f'{src} (plain design)'
        return None, ''
    finally: dropped1564(em)


def better1697(em, hid, bad, c, src, worse=False):
    """Review of F1697: what _best_cover765 found is kept only when nothing clearly better can be had. A small picture ('Ahsoka': 326 x 500 of a Hardcover edition was taken although Amazon has the print edition with 2100 px): the further
    sources are asked, too. A reprinter's picture from Apple beside other entries of the title ('Lord Hornblower'): the British shop's is taken when a publisher's ISBN is its name (Penguin)."""
    size = lambda d: min((image_size742(d) or (0, 0))[1], 1600); lang = lang_of(em.get('language')); authors = [a.get('name') for a in em.get('authors') or [] if a.get('name')]
    if c and src == 'Apple Books' and lang == 'english' and not isbn_art1697(_ART1697['url']) and len(apple_hits770(em.get('title'), authors, lang)) > 1 and CT.able():
        bad_ = CT.gate(em, hid, bad); ok_ = lambda d: cover_good765(d) and size(d) >= min(size(c), 1000) and not bad_(d) and CT.shows(d, em)
        try: ap = apple_cover750(em['title'], authors, lang, lambda d_: not ok_(d_), store='gb', isbn=True)
        except Exception: ap = None
        if ap: return ap[1], 'Apple Books (gb)'
    if c and size(c) >= LOWRES766: return c, src
    d, s_ = more_covers1697(em, hid, bad, worse=worse and not c)
    return (d, s_) if d and (not c or size(d) > 1.3 * size(c)) else (c, src)


def dark1696(data):
    """The ground of a plain picture (its most frequent colour) is not light."""
    from collections import Counter
    im = _img750(data)
    if im is None: return False
    px = list(im.resize((48, 72), 4).getdata()); k = Counter((p[0] // 32, p[1] // 32, p[2] // 32) for p in px).most_common(1)[0][0]
    return min(k) * 32 + 16 < 160


def cut1695(data):
    """F1695: the cover without the white it was pasted on -> JPEG bytes or None (CT.frame1695: no design has one)."""
    im = _img750(data); box = im is not None and CT.frame1695(im)
    if not box: return None
    out = __import__('io').BytesIO(); im.crop(box).save(out, 'JPEG', quality=95, subsampling=0); return out.getvalue()


def _best_cover765(em, hid, bad, like):
    """The best right-format cover of the SURE book -> (bytes, source) or (None, ''). bad(data): the picture must not be this one.
    F776 like: the present cover, right book but small / cut off - the SAME design in a better version goes first ('After the Funeral': Apple's
    first hit was a cheap reprint, the right design lay on Hardcover with 1734 px)"""
    lang = lang_of(em.get('language')); eds = []; bad = CT.gate(em, hid, bad)  # F1181: every picture offered is read first
    if hid:
        d_ = editions766(int(hid))
        eds = [e for e in (d_ or {}).get('editions') or [] if isinstance(e, dict) and not e.get('audio_seconds') and e.get('reading_format_id') != 2]
    fits = edition_fits765(em, hid, lang)
    small = None
    good = lambda c, src='edition': bool(c) and (cover_good765(c) or drop1564(c, src) is not None) and not bad(c)  # F1564
    kin_ = [amazon_cover765(e.get('asin')) for e in [e for e in eds if fits(e) and e.get('reading_format_id') in (4, None)][:4]]
    big_ = sorted([e['image'] for e in eds if fits(e) and (e.get('image') or {}).get('url') and (e['image'].get('height') or 0) >= LOWRES766
                   and RATIO765[0] <= e['image']['height'] / max(e['image'].get('width') or 1, 1) <= RATIO765[1]], key=lambda i: -min(i['height'], 1600))[:4]
    known_ = {i_['url'] for e in eds if (e.get('isbn_13') or e.get('isbn_10') or e.get('asin')) and (i_ := e.get('image') or {}).get('url')}; big_.sort(key=lambda i: i['url'] not in known_)  # F1181: an entry without any number is somebody's own ('Solo Leveling': the Korean cover as English)
    if like:
        for c_ in kin_:
            if good(c_, 'Kindle') and image_size742(c_)[1] >= 800 and same_picture763(c_, like): return c_, 'Kindle (Amazon)'
        for i in big_:
            c_ = (_candidate_ok750(i['url']) or (0, None))[1]
            if good(c_) and same_picture763(c_, like): return c_, 'Hardcover edition'
    for c_ in kin_:
        if good(c_, 'Kindle'):
            if image_size742(c_)[1] >= 800: return c_, 'Kindle (Amazon)'
            small = small or (c_, 'Kindle (Amazon, 500 px)')
    authors = [a.get('name') for a in em.get('authors') or [] if a.get('name')]
    try: ap = apple_cover750(em.get('title'), authors, lang, bad)
    except Exception: ap = None
    if ap and good(ap[1], 'Apple Books'):
        # several shop entries for one title = reprints among them: a large cover of a known edition is surer
        if len(apple_hits770(em.get('title'), authors, lang)) > 1 and not (like and same_picture763(ap[1], like)):
            for i in big_:
                c_ = (_candidate_ok750(i['url']) or (0, None))[1]
                if good(c_): return c_, 'Hardcover edition'
        return ap[1], 'Apple Books'
    im_ = [(e['image'], e) for e in eds if fits(e) and (e.get('image') or {}).get('url')]
    im_ = [(i, e) for i, e in im_ if RATIO765[0] <= (i.get('height') or 0) / max(i.get('width') or 1, 1) <= RATIO765[1] and (i.get('height') or 0) >= 500]
    for i, e in sorted(im_, key=lambda x: (x[0]['url'] not in known_, -(min(x[0].get('height') or 0, 1600))))[:3]:
        c_ = _candidate_ok750(i['url'])
        if c_ and good(c_[1]):
            if (i.get('height') or 0) > (image_size742(small[0])[1] if small else 0): return c_[1], 'Hardcover edition'
    return small or (None, '')


def shown_cover857(media):
    """F857 (2026-12-22: 'Heart-Shaped Box' cover.xhtml, 'Hitler' cover.gif - a blank cell in ABS): ABS delivers only jpg, png and webp covers and answers
    an error for every other file; the cover steps took that for a failed request and left the book for ever. -> does the book have a cover ABS shows?"""
    p_ = str((media or {}).get('coverPath') or '').strip(); x_ = re.search(r'\.(\w{2,5})$', p_)
    return bool(p_ and x_) and (x_.group(1).lower() in ('jpg', 'jpeg', 'png', 'webp'))


LOOKS1564 = 2  # 2: F1696 / F1697 (more sources, the publisher's plain design). F1564: raise it when a filter of the offers learns something: every listed cover searched in vain is due once more (31 on 2026-12-25; 1,408 of the 1,416 other waiting ones, 'cv', were due by the 31st anyway)


def cover_list_sig954(key, it):
    """What the search went by: the entry, the Hardcover book, the audiobook in the same folder (its artwork is a source) and the size of the item (a replaced file)."""
    ent, tw = (_COVERLIST763['d'] or {}).get(key), _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
    return f"{json.dumps(ent, sort_keys=True, ensure_ascii=False)}|{(A.HC_CACHE.get(key) or {}).get('id')}|{tw[1].get('id') if tw else ''}|{it.get('size') or ''}|{LOOKS1564}"


def cover_list_due954(s_, key, it):
    """F954 (2026-12-23: 24 books on the list of bad covers cost every run 60 s - the whole EPUB, Apple Books every 3.5 s, the Kindle and Hardcover pictures - and
    nothing was found): a listed cover searched in vain is due again after 1, 7, 30, then every 90 days; at once when its entry, its Hardcover book, its file or its audiobook changes."""
    if key not in (_COVERLIST763['d'] or {}) or key in (_COVERLIST763.get('wait') or ()): return False
    if cover_done1121(key, _COVERLIST763['d'][key]): return True
    cl = (s_ or {}).get('cl') or [0, 0, '']
    return cl[2] != cover_list_sig954(key, it) or time.time() - cl[0] >= CL_DAYS954[min(max(cl[1], 1), len(CL_DAYS954)) - 1] * 86400


CL_DAYS954 = (1, 7, 30, 90)


def cover_list1121():
    if _COVERLIST763['d'] is None: _COVERLIST763['d'] = A.rw_json(os.path.join(A.SCRIPT_DIR, COVER_CHECK763)) or {}
    return _COVERLIST763['d']


def cover_done1121(key, ent):
    """F1121 (The Books of Earthsea, looked at on 2026-12-23: 'WRONG: The Fifth Elephant' stood on the list for two days, but the tool had set the right picture on
    12-21 at 23:27; the list was saved without that): a WRONG entry is answered when cover_check763 has set another cover since. An entry with 'ts' (UTC) is only answered by a later
    write; without one (the check of 2026-12-21) by any. Whoever complains about a picture set by the tool has to give a 'ts'."""
    if not isinstance(ent, dict) or ent.get('code') != 'WRONG': return False
    j = A.journal_last(key, 'cover') or {}
    return j.get('source') == 'ebook_cover763' and bool(j.get('new')) and str(j.get('ts') or '') > str(ent.get('ts') or '')


def cover_off1121(iid, key, title, data):
    """F1121: a surely wrong cover, nothing to put in its place: taken off, kept in cover_backup (undo sets it again). -> the backup's path or None."""
    if A.brake922(key, title, {'cover': ('(cover)', None)}, 'ebook_cover763') or A.DRY_RUN: return None
    try:
        os.makedirs(os.path.join(A.SCRIPT_DIR, 'cover_backup'), exist_ok=True)
        old = os.path.join(A.SCRIPT_DIR, 'cover_backup', f"{iid}_{A.RUN_ID}.{A.image_ext(data)}")
        if not os.path.exists(old):
            with open(old, 'wb') as f: f.write(data)
        r = A.abs_session.delete(f"{A.ABS_URL}/api/items/{iid}/cover", timeout=60)
        if r.status_code != 200: raise OSError(f'HTTP {r.status_code}')
    except Exception as e: logging.warning(f"        ⚠️ Wrong cover of '{title}' not taken off ({e})"); return None
    A.journal_change(iid, key, title, 'cover', old, None, 'ebook_cover763')
    return old


def cover_was1121(key):
    """The picture taken off this book (bytes) or None: no source may bring it back."""
    p = str(((cover_list1121() or {}).get(key) or {}).get('was') or '')
    try:
        with open(p, 'rb') as f: return f.read()
    except OSError: return None


def cover_check763(lid, it, dry, st, new=False):
    """F763 for one e-book (see above). -> True when a cover was set, None when nothing was to do."""
    iid = it['id']; key = f"{lid}_{iid}"
    ent = cover_list1121().get(key)
    if ent and cover_done1121(key, ent):
        logging.info(f"   📕 '{((it.get('media') or {}).get('metadata') or {}).get('title')}': the wrong cover was replaced before - off the list (F1121)")
        if not dry: _COVERLIST763['d'].pop(key, None); _COVERLIST763['changed'] = True
        review758(key, 'cover', None); return None
    if not ent and not new or ent and key in (_COVERLIST763.get('wait') or ()): return None  # F1180: its turn comes in a later run
    f_ = full(iid); em = f_['media']['metadata']; title = em.get('title')
    locks = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if {'lock_all', 'lock_cover'} & locks: return None
    has_ = shown_cover857(f_['media']); cur = _abs_cover763(iid) if has_ else None
    if has_ and cur is None:
        if not cover_file_gone1174(iid): return False
        has_ = False  # F1174: ABS names a file that is not there
    was_ = cover_was1121(key) if ent else None  # F1121
    if was_ and has_ and not same_picture763(cur, was_):  # another cover since (yours, or the cover step's): done
        if not dry: _COVERLIST763['d'].pop(key, None); _COVERLIST763['changed'] = True
        review758(key, 'cover', None); return None
    if has_ and cur:  # F1180: is a new book's picture right, is the entry still about this picture?
        e0_ = ent; ent = CT.at_book(key, it, em, cur, _COVERLIST763['d'], new, _CVSTATE765)
        if ent is not e0_: _COVERLIST763['changed'] = True
        if not ent and e0_: review758(key, 'cover', None)
        if not ent and not new: return None
    cur = cur or was_
    if has_ and A.BR.waits(A, key, 'ebook_cover763', 'cover'): return False  # F922: the listed covers are looked at in every run
    if ent and ent['code'] == 'FRAME':  # F1695: nothing is searched, the white is cut off
        d_ = cut1695(cur) if has_ and cur else None
        if d_: logging.info(f"   📕 '{title}': white round the cover cut off (%d x %d -> %d x %d)" % (*image_size742(cur), *image_size742(d_)))
        ok_ = bool(d_) and set_cover_bytes750(iid, key, title, d_, 'ebook_cover763', True)
        if (ok_ or not d_) and not dry: _COVERLIST763['d'].pop(key, None); _COVERLIST763['changed'] = True; review758(key, 'cover', None)
        if ok_: st['cover_cut'] = st.get('cover_cut', 0) + 1
        return ok_ and not dry
    # F1180: 'told' = found by the tool; 'soft_' = by the lettering alone, nobody looked at it: then only a picture that surely is better takes its place, else the present one stays
    told = bool(ent and ent.get('by') == 'F1180'); soft_ = told and ent.get('why') != CT.LISTED
    if soft_ and not CT.able(): return False
    own = _file_cover763(iid); hid_ = (A.HC_CACHE.get(key) or {}).get('id')
    if own and CT.gate(em, hid_, lambda d_: False, strict=False)(own): own = None  # F1181
    if own and soft_ and not CT.shows(own, em): own = None
    kin_ = bool(ent and ent['code'] in CT.SAME_DESIGN)  # the right cover, only a bad picture of it: the same design is welcome
    # F1561: only an 'eBook' label is wrong with it: what takes its place shows the title, is as large (1000 px are enough) and no squatter one - also the file's own cover
    cs_ = image_size742(cur) or (0, 0); less_ = lambda d_: bool(ent and cur and ent['code'] == 'LABEL') and ((image_size742(d_) or (0, 0))[1] < min(cs_[1], 1000) or cover_ratio774(d_) < SQUAT774 <= cover_ratio774(cur) or not CT.shows(d_, em))
    if own and less_(own): own = None
    def worse_(d_):
        if no_ := less_(d_): drop1564(d_, 'offer', "smaller, squatter or without the title, the label stays")
        elif no_ := bool(kin_ and cur and (image_size742(d_) or (0, 0))[1] < min(0.8 * cs_[1], 1000)): drop1564(d_, 'offer', 'clearly smaller than the present one')  # review: the right cover with a flaw stays before a 500 px one of another edition
        elif no_ := bool(kin_ and cur and ent['code'] != 'LABEL' and (h_ := (image_size742(d_) or (0, 0))[1]) < min(1.3 * cs_[1], LOWRES766) and not same_picture763(d_, cur)):
            drop1564(d_, 'offer', 'another edition, as small as the present one')  # 'Clear and Present Danger': one worn scan of 500 px for another
        return no_
    def put(data, src):
        logging.info(f"   📕 '{title}': cover {'(' + ent['code'] + ': ' + str(ent.get('why'))[:80] + ') ' if ent else 'is another picture than the file has '}-> {src}")
        st['cover_fixed'] = st.get('cover_fixed', 0) + 1
        ok_ = set_cover_bytes750(iid, key, title, data, 'ebook_cover763', has_)
        if ok_ and ent and not dry: _COVERLIST763['d'].pop(key, None); _COVERLIST763['changed'] = True; review758(key, 'cover', None)
        return ok_ and not dry
    fine = lambda d_: bool(d_) and not cover_bad750(d_) and not (cur and same_picture763(d_, cur))
    if fine(own) and (not ent or (ent['code'] in ('WRONG', 'AUDIO', 'SQUARE') and not cover_format765(own))): return put(own, "the e-book file's own cover")
    if not ent: return None
    # review: the English volume has the foreign one's drawing ('Mushoku Tensei 4'): our title, which the present picture does not show, tells them apart
    ours_ = lambda d_: ent['code'] in ('LANG', 'LANGUAGE') and CT.ours1697(d_, cur, em)
    bad_ = lambda d_: worse_(d_) or bool(cur and (d_ == cur or not kin_ and (same_picture763(d_, cur) or look_alike776(d_, cur)) and not ours_(d_)))
    c_, src_ = best_cover765(em, hid_, bad=bad_, like=cur if kin_ else None)
    if c_ or not fine(own) or cover_format765(own): c_, src_ = better1697(em, hid_, bad_, c_, src_, worse=ent['code'] in WORSE1696)  # F1697
    if c_: return put(c_, src_)
    if fine(own) or (own and ent['code'] in ('WRONG', 'AUDIO', 'SQUARE') and cover_format765(own) in ('', 'tiny') and (image_size742(own) or (0, 0))[1] >= 350 and not (cur and same_picture763(own, cur))):
        return put(own, "the e-book file's own cover")
    # a small file cover of the right book beats another book's picture and the audiobook artwork (user: 'lieber ein Cover mit nur 500px Höhe')
    if own and cover_bad750(own) == 'tiny' and (image_size742(own) or (0, 0))[1] >= 350 and not (cur and same_picture763(own, cur)): return put(own, "the e-book file's own (small) cover")
    tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path')))) or hc_twin834(key, (it.get('media') or {}).get('metadata') or {})  # F1121: also in another folder, when it is the same Hardcover book
    if tw and ent['code'] in ('WRONG', 'BROKEN', 'DEFAULT') and (ra := _abs_cover763(tw[1]['id'])) and min(image_size742(ra) or (0,)) >= 500 and (pt := portrait_from_square750(ra)) \
            and not (cur and same_picture763(pt, cur)) and (not soft_ or CT.shows(pt, em)):
        if not dry: _CVSTATE765.setdefault(iid, {})['cv'] = [int(time.time()), 1, 'artwork']
        return put(pt, 'the audiobook artwork as a portrait')
    all_ = not _HCF760['failed'] and not _APPLE750['stopped'] and not _AMZ765['stopped']
    # F1121: another book's picture is worse than none. Only the very picture complained about: no cover written since the complaint (without 'ts': none written at all);
    # once: when ABS takes the same picture from the file again it stays, and the entry is shown
    j_ = A.journal_last(key, 'cover') or {}; same_ = str(j_.get('ts') or '') <= str(ent.get('ts') or '')
    if ent['code'] == 'WRONG' and not ent.get('was') and has_ and cur and all_ and not dry and same_ and (not told or CT.confirmed(cur, em)) and (old_ := cover_off1121(iid, key, title, cur)):
        logging.info(f"   📕 '{title}': cover (WRONG: {str(ent.get('why'))[:80]}) taken off, nothing right found yet"); st['cover_off'] = st.get('cover_off', 0) + 1
        ent = _COVERLIST763['d'][key] = {**ent, 'was': old_, 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(time.time() + 1))}; _COVERLIST763['changed'] = True; has_ = False
    off_ = f'; {RL.TAKEN_OFF}' if ent.get('was') and not has_ else ''
    review758(key, 'cover', f"cover {ent['code']}: {ent.get('why')}; no better one found (file, Apple Books, Hardcover, Amazon, Open Library, audiobook){off_}", title)
    if has_ and cur and (d_ := cut1695(cur)) and set_cover_bytes750(iid, key, title, d_, 'ebook_cover763', True):  # F1695 ('Lord Hornblower': a reprint's cover in a white frame): nothing better, so at least without the frame; the entry stays, for the new picture
        logging.info(f"   📕 '{title}': white round the cover cut off, a better one is still searched")
        if not dry and not A.DRY_RUN: ent = _COVERLIST763['d'][key] = {**ent, **({'h': CT.md5(d_)} if ent.get('h') else {}), 'ts': time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(time.time() + 1))}; _COVERLIST763['changed'] = True; st['cover_cut'] = st.get('cover_cut', 0) + 1
    if not dry and not _HCF760['failed'] and not _APPLE750['stopped']:  # F954: all sources answered
        s_ = _CVSTATE765.setdefault(iid, {}); sig_ = cover_list_sig954(key, it); cl = s_.get('cl') or [0, 0, '']
        s_['cl'] = [int(time.time()), cl[1] + 1 if cl[2] == sig_ else 1, sig_]
    return False


_CVSTATE765 = {}  # the run's e-book state (run_task): 'cv' = [last cover search, tries]


def settled1174(key, had):
    """The book has got a cover: no longer lost. An entry 'there is no picture' of ebook_cover_check.json (PLAIN / BROKEN) is answered when there was none before."""
    (_CVSTATE765.get(key.split('_', 1)[-1]) or {}).pop('cg', None)
    if not had and ((cover_list1121() or {}).get(key) or {}).get('code') in ('PLAIN', 'BROKEN'): _COVERLIST763['d'].pop(key); _COVERLIST763['changed'] = True; review758(key, 'cover', None)


def cover_step742(lid, it, dry, st):
    """F742 / F745 / F750: a bad e-book cover -> a good portrait one. -> True when a cover was set."""
    iid = it['id']; key = f"{lid}_{iid}"
    has_ = shown_cover857(it.get('media'))
    why_, soft_ = 'no cover', False
    cv_ = (_CVSTATE765.get(iid) or {}).get('cv') or [0, 0]
    if cv_[1] and time.time() - cv_[0] < CV_DAYS765[min(cv_[1], len(CV_DAYS765)) - 1] * 86400: return False  # asked before: again later
    if has_:
        try:
            rb = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=60)
            if gone1174(rb): has_ = False  # F1174: ABS names a file that is not there = no cover
            elif rb.status_code != 200: return False
        except Exception: return False
        if not has_ and not dry: _CVSTATE765.setdefault(iid, {})['cg'] = 1
    if has_:
        try:
            sz_ = image_size742(rb.content) or (0, 0)
            why_ = cover_bad750(rb.content) or cover_format765(rb.content) or ('photo of a book' if photo1172(rb.content) else '') or ('audiobook artwork' if len(cv_) > 2 else '') or ('low resolution' if sz_[1] < LOWRES766 else '') or ('slightly cut off' if cover_ratio774(rb.content) < SQUAT774 else '')
            soft_ = why_ and not cover_bad750(rb.content)  # only the format / size is wrong: a found cover must be the right format; else it stays
            if not why_:
                if not dry and cv_[1]: _CVSTATE765[iid].pop('cv', None)  # found meanwhile: else it is 'due again' in every run
                return False  # F786: 'unreadable' = the cover file is no picture ('Heart-Shaped Box': cover.xhtml) and is replaced; a decent cover stays (never swapped for resolution alone)
        except Exception: return False
    if not cv_[0]: cv_ = [0, 0]  # F1030: again1030 opened the wait of a placeholder
    f_ = full(iid); em = f_['media']['metadata']
    locks = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if {'lock_all', 'lock_cover'} & locks: return False
    if ((cover_list1121() or {}).get(key) or {}).get('was'): return False  # F1121: cover_check763 searches it and knows the picture that must not come back
    if has_ and A.BR.waits(A, key, COVER_SOURCE742, 'cover'): return False  # F922: no search for a cover that waits ('cv' stays due: else asked in every run)
    got, src = None, ''
    c_, src_ = best_cover765(em, (A.HC_CACHE.get(key) or {}).get('id'), bad=lambda d_: bool(has_ and (why_ in ('text-like', *PLACEHOLDER1170) and same_picture763(d_, rb.content)
                              or why_ in ('low resolution', 'tiny') and (image_size742(d_) or (0, 0))[1] < 1.3 * sz_[1]
                              # a slightly squat cover only gives way to one in the full book format that is about as large
                              or why_ == 'slightly cut off' and (cover_ratio774(d_) < SQUAT774 or (image_size742(d_) or (0, 0))[1] < 0.85 * sz_[1]))),
                              like=rb.content if has_ and soft_ and why_ != 'audiobook artwork' else None)
    if c_:
        logging.info(f"   📕 '{em.get('title')}': {why_} cover -> {src_} cover"); st['cover'] = st.get('cover', 0) + 1; st[f'cover {src_}'] = st.get(f'cover {src_}', 0) + 1
        ok_ = set_cover_bytes750(iid, key, em.get('title'), c_, COVER_SOURCE742, has_) and not dry
        if ok_ and not dry: _CVSTATE765.setdefault(iid, {}).pop('cv', None); settled1174(key, has_)
        return ok_
    if not dry and not _HCF760['failed']: _CVSTATE765.setdefault(iid, {})['cv'] = [int(time.time()) - (0 if soft_ or cv_[1] else 6 * 86400), cv_[1] + 1] + cv_[2:]  # F878: no real cover at all: once more tomorrow
    if soft_: return False
    if not got and (hid_ := (A.HC_CACHE.get(key) or {}).get('id')) and not A.HC_STATE.get('disabled'):
        try:
            d_ = A.hc_query('query($id:Int!){ books(where:{id:{_eq:$id}}, limit:1){ image { url width height } } }', {'id': hid_})
            im_ = (((d_ or {}).get('books') or [{}])[0] or {}).get('image') or {}
            if im_.get('url') and cover_ok742((int(im_.get('width') or 0), int(im_.get('height') or 0))): got = _candidate_ok750(im_['url']); got = None if got and CT.gate(em, hid_, lambda d_: False, strict=has_)(got[1]) else got; src = 'Hardcover'
        except Exception: pass
    isbn = re.sub(r'[^\dX]', '', str(em.get('isbn') or '').upper())
    if not got and len(isbn) in (10, 13) and isbn_known763(isbn, (A.HC_CACHE.get(key) or {}).get('id')) and (u_ := _ol_cover742(f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg?default=false")):
        got = _candidate_ok750(u_); got = None if got and CT.gate(em, (A.HC_CACHE.get(key) or {}).get('id'), lambda d_: False, strict=has_)(got[1]) else got; src = 'Open Library'  # F1181
    dropped1564(em)  # F1564: also what these two offered
    if not got and why_ != 'text-like':  # the artwork fallback only for a missing / tiny / square cover (a text-like one may be a real cover)
        tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
        if tw:
            try:
                ra = A.abs_session.get(f"{A.ABS_URL}/api/items/{tw[1]['id']}/cover", params={'raw': 1}, timeout=60)
                sz = image_size742(ra.content) if ra.status_code == 200 else None
                if sz and min(sz) >= 500 and (pt := portrait_from_square750(ra.content)):
                    logging.info(f"   📕 '{em.get('title')}': {why_} cover -> the audiobook artwork as a portrait")
                    if not dry: _CVSTATE765.setdefault(iid, {})['cv'] = [int(time.time()), 1, 'artwork']
                    st['cover'] = st.get('cover', 0) + 1
                    ok_ = set_cover_bytes750(iid, key, em.get('title'), pt, COVER_SOURCE742, has_) and not dry
                    if ok_: settled1174(key, has_)
                    return ok_
            except Exception: pass
        if (not has_ or why_ in PLACEHOLDER1170) and (vo_ := volume_of1174(lid, it)):  # F1174: no audiobook of its own: the picture of the volume the story stands in, a real one is looked for later
            try: d_ = _abs_cover763(vo_['id'])
            except Exception: d_ = None
            if d_ and cover_good765(d_) and not cover_bad750(d_) and len((_CVSTATE765.get(vo_['id']) or {}).get('cv') or ()) < 3:
                logging.info(f"   📕 '{em.get('title')}': {why_} cover -> the cover of the volume '{vo_['media']['metadata'].get('title')}'")
                if not dry: _CVSTATE765.setdefault(iid, {})['cv'] = [int(time.time()), 1, 'artwork']
                st['cover'] = st.get('cover', 0) + 1
                ok_ = set_cover_bytes750(iid, key, em.get('title'), d_, COVER_SOURCE742, has_) and not dry
                if ok_: settled1174(key, has_)
                return ok_
    if not got: return False
    logging.info(f"   📕 '{em.get('title')}': {why_} cover -> {src} cover")
    st['cover'] = st.get('cover', 0) + 1
    ok_ = bool(A.abs_set_cover(iid, key, em.get('title'), got[0], COVER_SOURCE742, replace=has_)) and not dry
    if ok_: settled1174(key, has_)
    return ok_


# F853 (user 2026-12-22, 'Die Verwandlung' + a look at the 84 audiobooks without an Audible cover): a book imported without an Audible edition
# keeps whatever picture ABS finds, mostly the first image of the bundled EPUB - a map ('The Demon Spirit'), a contents page ('Transcendence'),
# a title page ('Emperor Mage'), calibre's placeholder ('Immortalis'), a video thumbnail ('Stalingrad'), 200 px ('Orphans of the Sky').
# After every run the covers of the audiobooks are looked at, new books first, each picture once (its hash is remembered):
#  - missing or no cover at all -> any sure cover of the work: the square audiobook cover from Apple (title AND author exact, same language),
#    else Apple Books, the e-book of the same work, Open Library (portrait);
#  - a real cover that is tiny or a small one on white borders -> the same sources, only when clearly better;
#  - every other cover stays, square or portrait. Audible's cover of a verified edition stays (only a broken file is replaced) and still wins later;
#  - 'ebook_cover_check.json' may name audiobooks too ('<lib>_<item>': {'code', 'why'}) - what no detector sees (another work's title page).
#    code 'READER' (F1032): the cover names another reader - replaced by our recording's, the e-book's or Open Library's, never by a third reader's.
# Never touched: lock_cover / lock_all, a cover you undid, a cover set by hand. Nothing found -> asked again after 7, 30, 90 days; a source that
# did not answer does not count as a search.
# The detectors, measured on 4,680 audiobook and 5,100 e-book covers: landscape and calibre's placeholder hit no good cover, the page rule only two
# more real title pages, white borders only covers that really have them. text_like750 is NOT used (202 good Audible covers); a rule for ePubLibre's
# leather binding does not exist (one book).
COVER_SOURCE853 = 'audio_cover853'
STATE853 = 'audio_cover_state.json'
BLANK853 = b'P6 1 1 255\n\xff\xff\xff'  # one pixel: can Pillow open pictures here?
LOOK853, BROKEN853, SEARCH853 = 80, 600, 25  # per run: pictures looked at, Audible covers opened once, books searched (Apple: 1 - 2 requests each)
REPEAT1047 = 3  # F1047: of these, books searched in vain before - a run by day takes only so many, one at night (00 - 06 h) all of the 25 (3 - 5 s each: 115 s of a run)
def night1047(now=None): return time.localtime(now).tm_hour < 6  # with the scheduled run at 00:05 (00 / 06 / 12 / 18 h: none starts at 02 - 05 h); no disk is read here
TIME853 = 240  # seconds of searching per run, the rest waits for the next one
_DEAD853 = {}  # host -> failures in a row: after two it is not asked again in this run (each time-out costs 40 s)
_IMG853 = {'live': 0, 'last': 0.0, 'stopped': None}
_APPLE853 = {}  # (entity, title, author, store) -> entries of this run
RE_EDITION853 = re.compile(r'(?i)\s*[(\[](?:un)?(?:abridged|gek(?:ü|ue)rzt(?:e lesung|e fassung|e ausgabe)?)(?: edition)?[)\]]')
WRONG853 = ('missing', 'broken', 'landscape', 'page of text', 'calibre placeholder', 'default picture')


# F1030 (user 2026-12-23, 'I, Claudius'): calibre before 0.8 drew other books (brown, teal, sand, blue); the colour rule below knows the later drawing
# only, so the picture counted as a real 'portrait' and as a decent e-book cover. Its middle (without title and version line) as 16 x 16 grey values;
# the nearest of 9,824 covers of the stock is 46 grey steps away on average, the limit is 14.
CALIBRE1030 = '`i_*6@&Et-y?xF9|NsC0^DIw9-T(U3vYo~M|NsC0^D0b2uF1QFf04ZZ|NsC0@+3q#DsM@GdylsN|NZ~}^DA&fE^SYRcZQ?3kE;Lw^C@INENM-NbAFq1cbxzK^C@>gDrQQJaCE0}mz4JZ^Cx3KCt*gCZfdA-dX?M%^CVtACTT>LYGbH*m5;ms^CM+BBxFCFY-FE{jdr5{^CC<$B3(SDZ)udEdxC}h^B+$!AXGWAaBPyMdUkl=^ByxR9!xg7a&C#1jcIPT@)#;3978h3add^6pJHZ^?-(m28b>d;aCC8Yo>EeZ-iLm8Z*6U&mX(ZpteVO1'


# F1170 (user 2026-12-23, 'Scarlett': the EPUB beside the m4b held the start picture of 'OverDrive ReaderWorks'; it passed as a real portrait cover, so only a SQUARE one was searched
# and the e-book's good cover was never asked): the default pictures of programs that make e-books. The whole picture as 12 x 16 RGB values.
# (height / width from, to; values; limit) - another picture is added here, after a look at the whole stock.
DEFAULTS1170 = ((1.28, 1.39, '2oo;}7BUSRHW(y3DlI)GJx4ZBOe91&4l57~CkqWJ4GAI#3l}gA7&0s}Lq9!7R7z1?Y;|jQdwYeBVRL;HFB=LZ3J4+y93?qIL{mvhR6Q{{YGGt*S6OLPQE_TuZ*Xx^U}+5~5e_H~A0##^Co(fGI72f#WGyg)I3;6LBvE59bY53SOHvv$ED<dcS72~zY;{&sTvS3rY-UZBiaU;uQEZ4~OjtfyT3;|hLmD(1a(IHfy}+!jufW2<z`(T3%DASao1mYQp^Y)7rl*>opk8cV3Kc6287~waFCil@DJCH@H7g%7P!Atd6BZ{M9wZ7J8w(-}3>hpA8!!$WFclsz6&)%Q9wibSA`1~02n`Vl6dem86bvH_3>YX58Y&MPDi0ef5+5uN9v==F6bTU%0uL7k7#0m84GbX+5E~&89v~7SA{Qno7AGebB_I<X8W0*93>y^=9Sjd04G$d*7$6lMCle<y7%ev%H9#IXKp-nE7$P7NAs!MO8V?y44i*^@DJc&-I1xuf5mQeTURD=qQXN_^8A=)zL>(A87ZflS5+f21I57`QK@43`4r^Qwcw!QNQWbPA7-bz9SsEEl7#Bbm6)zMMJ~RzfMha+F40T})f@lziQxkkE7jGOGWEvV-8yiX&7d90YLN^RuP7H2a40>e@gl7(lRTO|N7<C^TYaJb47#U6%7CIFbJTnVYLkMJ132<8qd|(ZMOAdD<5@{0<UlkQp6%|Di5;71F', 14),)  # ReaderWorks 510 x 680
PLACEHOLDER1170 = ('calibre placeholder', 'default picture')  # the verdicts that mean 'no cover at all' although there is a portrait picture


def default_picture1170(im):
    """The picture is the default one of a program, no cover of a book."""
    w, h = im.size; b = None
    for lo, hi, fp_, lim in DEFAULTS1170:
        if not lo < h / max(w, 1) < hi: continue
        b = b or im.convert('RGB').resize((12, 16), 4).tobytes()
        if sum(abs(x - y) for x, y in zip(b, __import__('base64').b85decode(fp_))) / len(b) <= lim: return True
    return False


def calibre_old1030(im):
    """The placeholder calibre 0.7 made for a book without a cover."""
    w, h = im.size
    if not 1.15 < h / max(w, 1) < 1.45: return False
    a = im.convert('L').crop((int(w * .03), int(h * .22), int(w * .97), int(h * .85))).resize((16, 16), 4).tobytes()
    return sum(abs(x - y) for x, y in zip(a, __import__('base64').b85decode(CALIBRE1030))) / 256 <= 14


def cover_verdict853(data, im=None):
    """'' for a real cover (square or portrait), a WRONG853 word when the picture is none, 'tiny' / 'white borders' for a poor one."""
    sz = image_size742(data)
    if sz and sz[0] * sz[1] > 60e6: return ''  # a huge scan: not unpacked (memory; Pillow refuses it and it counted as broken)
    im = im or _img750(data)
    if im is None: return 'broken'
    w, h = im.size
    if w > h * 1.12: return 'landscape'  # a map, a video thumbnail, a double page
    if calibre_old1030(im): return 'calibre placeholder'
    if default_picture1170(im): return 'default picture'
    s = im.resize((60, max(1, round(60 * h / w))), 4); px = list(s.getdata())  # 4 = box filter
    white = sum(min(p) >= 232 for p in px) / len(px)
    if h > w * 1.15 and white >= 0.7 and not any(max(p) - min(p) >= 36 for p in px): return 'page of text'  # black on white without one spot of colour
    if h > w * 1.15 and white >= 0.45:  # calibre's books: blue, orange, green, magenta side by side on white
        a, n = im.resize((60, 80)).load(), 0
        for y in range(20, 60):
            seq = ''
            for x in range(60):
                r, g, b = a[x, y]
                c = 'b' if b >= max(r, g) and b - r > 90 and g > r else 'g' if g >= max(r, b) and g - max(r, b) > 90 else 'm' if min(b, r) > g + 90 else 'o' if r >= max(g, b) and r - b > 90 and g > b + 60 else ''
                if c and not seq.endswith(c): seq += c
            n += seq == 'bogm'
        if n >= 10: return 'calibre placeholder'
    if h < 400 if h > w * 1.15 else min(w, h) < 300: return 'tiny'
    return 'white borders' if white_borders853(im) else ''


def white_borders853(im, any_colour=False):
    """A portrait cover pasted on a white square ('Bloodlands', 'Carrie'): a full rectangle, 1.2+ times as high as wide, nothing around it.
    any_colour (for candidates only, it also hits some designs with a frame): bars in any colour ('Lieutenant Hornblower' on black)."""
    w, h = im.size
    if h > w * 1.15: return False
    H = max(1, round(120 * h / w)); a = im.resize((120, H)).load(); W = 120
    bg = a[0, 0]; same = lambda x, y: max(abs(p - q) for p, q in zip(a[x, y], bg)) <= 14
    if not all(same(x, y) and (any_colour or min(a[x, y]) >= 235) for x in (0, W - 1) for y in (0, H - 1)): return False
    col = lambda x, y0=0, y1=H: sum(same(x, y) for y in range(y0, y1)) / max(y1 - y0, 1)
    row = lambda y, x0=0, x1=W: sum(same(x, y) for x in range(x0, x1)) / max(x1 - x0, 1)
    l, r, t, b = 0, W - 1, 0, H - 1
    while l < r and col(l) >= 0.99: l += 1
    while r > l and col(r) >= 0.99: r -= 1
    while t < b and row(t) >= 0.99: t += 1
    while b > t and row(b) >= 0.99: b -= 1
    if r - l < 10 or b - t < 1.2 * (r - l) or r - l + 1 > 0.9 * W: return False
    ed = sorted(1 - min(f(i, lo, hi + 1), f(j, lo, hi + 1)) for f, i, j, lo, hi in ((col, l, l + 1, t, b), (col, r, r - 1, t, b), (row, t, t + 1, l, r), (row, b, b - 1, l, r)))
    return ed[1] >= 0.9 and ed[0] >= 0.3


def _ask853(url, params, state, gap, cap):
    """-> (answered, response or None): a 404 is an answer, a time-out / limit / server error is none."""
    import requests
    host = url.split('/')[2]
    if state['stopped'] or state['live'] >= cap or _DEAD853.get(host, 0) >= 2: return False, None
    w = gap - (time.time() - state['last'])
    if w > 0: time.sleep(w)
    state['live'] += 1
    try: r = requests.get(url, params=params, headers={'User-Agent': 'abs-ratings/1.0 (audiobook metadata tool)'}, timeout=40)
    except requests.RequestException: _DEAD853[host] = _DEAD853.get(host, 0) + 1; return False, None
    finally: state['last'] = time.time()
    _DEAD853[host] = _DEAD853.get(host, 0) + 1 if r.status_code >= 500 else 0
    if r.status_code in (403, 429): state['stopped'] = f"HTTP {r.status_code}"
    return r.status_code in (200, 404), r if r.status_code == 200 else None


def _name853(n):
    """'R.A. Salvatore' = 'R. A. Salvatore', 'Stephen R. Donaldson' = 'Stephen Donaldson' -> comparable form."""
    p = fold(re.sub(r'(?<=\w)\.(?=\w)', '. ', str(n or ''))).split()
    return ''.join(x for i, x in enumerate(p) if len(x) > 1 or not any(len(y) > 1 for y in p[:i]))


# what a shop may add to the series name ('The DemonWars Saga, Book 2'); any other word names another book ('Dune: Dune Messiah')
SER_WORDS853 = frozenset('star wars legends saga series serie reihe zyklus cycle trilogy trilogie chronicles chronicle novel novels roman book books buch volume vol band teil part of in and und from no number one two three four five six seven eight nine ten'.split())


def same_work853(b, name, artist):
    """The shop entry is this book: the author's full name and the exact title. b: {'title', 'sub', 'authors', 'series': [(name, number)]}.
    What the shop adds must be a tagline, the book's own subtitle or its series - never another volume."""
    if not {_name853(a) for a in b['authors']} & {_name853(a) for a in re.split(r'\s*(?:,|&|;| and | und )\s*', str(artist or ''))} - {''}: return False
    sers = [fold(n) for n, _ in b['series']]
    # a title in another script folds to nothing (or to its number): compared as written
    f2 = lambda t: re.findall(r'\w+', str(t or '').casefold()) if re.search(r'[^\W\d_\x00-\u024f\u1e00-\u1eff]', str(t or '')) or not fold(t) else re.sub(r'\band\b', '', fold(str(t or '').replace('&', ' and '))).split()
    if not f2(b['title']): return False
    t = RE_EDITION853.sub('', str(name or '')).strip()
    for p in re.findall(r'[(\[]([^()\[\]]*)[)\]]', t):  # '(X-Wing, Book 4)': only the own series
        if re.search(r'\b(?:series|saga|trilogy|reihe)$', fold(p)): continue  # 'Orphans of the Sky (The Future History Series)'; the numbers are compared below
        c = re.sub(r'\b(?:book|vol(?:ume)?|band|teil|series|novel|star wars|legends)\b|\b\d+\b', ' ', fold(p)).split()
        if c and not any(set(c) <= set(s.split()) for s in sers): return False
    w_ = {w: str(i) for i, w in enumerate(('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'), 1)}
    n_ = lambda x: {int(q) for q in re.findall(r'(?<![\d.])(\d{1,3})(?![\d.]*\d|[^\W\d_])', re.sub(r'(?i)\b(book|volume|part)\s+(one|two|three|four|five|six|seven|eight|nine|ten)\b', lambda g: f'{g.group(1)} {w_[g.group(2).lower()]}', str(x or '')))}
    own = n_(b['title']); num_ = {int(float(q)) for _, q in b['series'] if re.fullmatch(r'\d+(?:\.0+)?', str(q or ''))}
    if own - n_(t) or n_(t) - own - n_(b['sub']) - num_: return False
    t = re.sub(r'\s*[(\[][^()\[\]]*[)\]]', '', t).strip()
    if f2(t) == f2(b['title']): return True
    parts = [p for p in re.split(r'\s*:\s*|\s+[-–—]\s+', t) if p]
    i = next((i for i, p in enumerate(parts) if f2(p) == f2(b['title'])), None)
    if i is None: return False
    mine = f"{b['title']} {b['sub'] or ''}"
    in_ser = lambda p, s: bool(s) and f' {s} ' in f' {p} ' and all(w.isdigit() or w in SER_WORDS853 for w in f' {p} '.replace(f' {s} ', ' ', 1).split())
    ok = lambda p: f' {fold(p)} ' in f' {fold(mine)} ' or fold(p) in ('star wars', 'star wars legends', 'legends') or any(in_ser(fold(p), s) for s in sers)
    # in front of the title only the series; behind it also a tagline ('A Novel') or the shop's longer form of the own subtitle
    return all(ok(p) for p in parts[:i]) and all(ok(p) or same_tail768(mine, 'x: ' + p) for p in parts[i + 1:])


def apple_entries853(b, entity):
    """Apple's entries of this book ('audiobook' / 'ebook') -> (answered, [entry]). Title, author and the language of the text must fit."""
    q = clean_search_title(b['title']) or b['title']; k = (entity, b['title'], b['authors'][0], b['lang'])
    if k not in _APPLE853:
        ok, r = _ask853('https://itunes.apple.com/search', {'term': f"{q} {b['authors'][0]}", 'media': entity, 'entity': entity, 'limit': 25, 'country': 'de' if b['lang'] == 'german' else 'us'}, _APPLE750, APPLE_GAP, APPLE_PER_RUN)
        try: res = r.json().get('results') if r is not None else []
        except (ValueError, AttributeError): ok = False
        if not ok: return False, []
        _APPLE853[k] = [x for x in res or [] if isinstance(x, dict)]
    out = []
    for x in _APPLE853[k]:
        n = x.get('collectionName') if entity == 'audiobook' else x.get('trackName'); d = str(x.get('description') or '')
        if not same_work853(b, n, x.get('artistName')) or comic_of778(b['title'], n, x.get('genres') or [x.get('primaryGenreName')], d): continue
        if lang_of(A.text_language(d)) != b['lang']: continue  # Apple names no language; a text too short to tell is no sure match
        out.append(x)
    return True, sorted(out, key=lambda x: bool(re.search(r'(?i)[(\[](?:abridged|gek(?:ü|ue)rzt)', str(x.get('collectionName') or ''))))


def twin_cover853(b, path, twins):
    """The cover of the e-book in the same folder (F1171: or of the same Hardcover book) -> bytes or None."""
    t = (twins() or {}).get(folder_key739(path))
    if not t and b.get('hid'):  # F1171: in another folder: the ONE e-book of the same Hardcover book, no other volume, no collection beside a single book
        t = twins().get(('__hc__', b['hid'])) or None; o_ = str((((t or {}).get('media') or {}).get('metadata') or {}).get('title') or '')
        if t and (not same_volume767(b['title'], o_) or bool(RE_OMNI759.search(b['title'])) != bool(RE_OMNI759.search(o_))): t = None
    m = ((t or {}).get('media') or {}).get('metadata') or {}
    if not t or t.get('__no1171') or not (t.get('media') or {}).get('coverPath') or core_title(m.get('title')) != core_title(b['title']) or lang_of(m.get('language')) != b['lang']: return None
    if not {_name853(a) for a in author_list732(m.get('authorName'))} & {_name853(a) for a in b['authors']}: return None
    return _abs_cover763(t['id'])


SMALL1171 = 500  # an audiobook's book cover is small below this width


def small_portrait1171(data, twin):
    """F1171 (user 2026-12-23: 'rather 500 px that look like something than high-resolution rubbish'): the audiobook has only a book cover narrower than 500 px and no square one
    was found: does the e-book show the SAME design, a good picture and 1.3 times as high? Another design never: its size proves nothing ('The Happy Return': 245 x 400 clean, the
    e-book's 2870 x 4397 a skewed photo of a paperback). It stays portrait as it is - ABS puts the blurred picture at the sides itself (F896)."""
    (w, h), im = image_size742(data) or (0, 0), _img750(twin) if twin else None
    if im is None or not 0 < w < SMALL1171 or not cover_good765(twin) or cover_bad750(twin) or cover_verdict853(twin, im) or im.height < 1.3 * h: return False
    return same_picture763(twin, data) or look_alike776(twin, data)


def open_library853(b):
    """The edition with exactly this title in the book's language on Open Library -> (answered, image bytes or None)."""
    lc = {'german': 'ger', 'english': 'eng'}.get(b['lang'])
    if not lc: return True, None
    ok, r = _ask853(OL_SEARCH, {'title': b['title'], 'author': b['authors'][0], 'language': lc, 'limit': 5, 'fields': 'key,title,author_name,editions,editions.title,editions.subtitle,editions.language,editions.cover_i'}, _OL734, OL_GAP, OL_PER_RUN)
    try: docs = r.json().get('docs') if r is not None else []
    except (ValueError, AttributeError): ok = False
    if not ok: return False, None
    for d in docs or []:
        for e in ((d.get('editions') or {}).get('docs') or []):
            if not e.get('cover_i') or lc not in (e.get('language') or []) or not same_work853(b, e.get('title'), ', '.join(d.get('author_name') or [])) \
                    or comic_of778(b['title'], f"{e.get('title')}: {e.get('subtitle') or ''}"): continue
            ok, r = _ask853(f"https://covers.openlibrary.org/b/id/{int(e['cover_i'])}-L.jpg", {'default': 'false'}, _OL734, OL_GAP, OL_PER_RUN)
            return ok, r.content if r is not None else None
    return True, None


WORDS1061 = frozenset('audio audiobook audiobooks book books publishing publisher publishers publications press media studio studios group verlag independently published public domain unabridged unknown none and'.split())


def _house1061(p):
    """'Naxos Audio Books Ltd.' = 'Naxos AudioBooks', 'Simon and Schuster' = 'Simon & Schuster'."""
    p = re.sub(r'\baudio book', 'audiobook', re.sub(r'\band\b', ' ', fold(p)))
    return ' '.join(re.sub(r'\b(?:inc|llc|ltd|limited|gmbh|corp|corporation)\b', ' ', p).split())


def _label1061(c):
    """Whose recording it is: '© 1950 HarperCollins ℗ 2010 Naxos' -> ' 2010 Naxos' (the © part is the text's owner, the same for every recording). Without ℗ the whole line."""
    m = re.search(r'(?i)(?:℗|\(p\))\s*(?:(?:©|\(c\))\s*)?((?:(?!©|\(c\)).)+)', str(c or ''))
    return m.group(1) if m else str(c or '')


def ours1061(b, hits):
    """F1061 ('Kidnapped', read by Mark Smith: 20 recordings at Apple, one names him - its picture is lettering only, so the next entry's was taken: Nicholas Rowe's face):
    -> f(x): True = our recording, False = another one, None = it cannot be told. An entry that names no reader is taken for ours only when it is the one recording that
    can be ours, or the one of our publisher; with several it is a guess."""
    said = {id(x): recording896(b, x) for x in hits}; open_ = [x for x in hits if said[id(x)] is None]; pub = _house1061(b.get('pub'))
    if pub in {_house1061(a) for a in b['authors']} or len(pub) < 3 or not set(pub.split()) - WORDS1061: pub = ''  # the author owns the text of every recording; 'Audio' is no name
    own = [x for x in open_ if pub and f' {pub} ' in f" {_house1061(_label1061(x.get('copyright')))} "]
    sure = open_ if len(open_) == 1 and True not in said.values() else own if len(own) == 1 and True not in said.values() else []
    return lambda x: True if said[id(x)] or any(x is y for y in sure) else said[id(x)]


def one_picture1061(pic, hits):
    """Entries that name no reader show one and the same real picture: one product listed twice (as in square_cover896). Lettering proves nothing."""
    first = None
    for x in hits:
        ok, d = pic(x)
        if not ok or not d or _img750(d) is None or text_like750(d) or first and not (d == first or same_picture763(first, d) and look_alike776(first, d)): return False
        first = first or d
    return True


# F1070 ('Red Rabbit' read by Scott Brick got the picture 'Read by Dennis Boutsikaris', 'Mostly Harmless' read by Douglas Adams Martin Freeman's, 'Orphans of the Sky'
# Graham Halstead's): Apple had ONE entry, it named nobody, so it counted as ours. Audible names the reader of nearly every recording - it is asked first.
READERS1070, KEEP1070, NEAR1070, WAIT1070 = 'audio_readers1070.json', 60 * 86400, 45, 3 * 86400  # its answers are kept for 60 days; days between two shops' dates of one recording; a book without a real cover waits so long for a silent Audible
_HEARD1070 = {}  # 'host|title|author' -> {'t': epoch, 'p': [{'n' readers, 'a' authors, 'h' publisher, 'd' date, 'r' seconds}]}


def recordings1070(b):
    """Audible's recordings of this book in its language -> (answered, [as in _HEARD1070]). One request; a second one only when .com names no recording and .co.uk may."""
    q = lambda t: str(t or '').replace('\u2019', "'").replace('\u2018', "'"); title = q(b['title']); out = []  # 'Jo\u2019s Boys' = 'Jo's Boys'
    for host in AUDIO_HOSTS730.get(b['lang'], []):
        k = f"{host}|{b['title']}|{b['authors'][0]}"; e = _HEARD1070.get(k)
        if not isinstance(e, dict) or not isinstance(e.get('p'), list) or not all(isinstance(p, dict) and isinstance(p.get('n'), list) for p in e['p']) or not 0 <= time.time() - float(e.get('t') or 0) < KEEP1070:
            if _DEAD853.get(host, 0) >= 2: return False, []
            prods, code = audible_search1070(title, b['authors'][0], host, 50)  # 'Kidnapped' has 45: our reader may stand behind the first 20
            if prods is None: _DEAD853[host] = 2 if code in (403, 429) else _DEAD853.get(host, 0) + (not 400 <= code < 500); return False, []  # 400 / 404: this question, not the shop
            _DEAD853[host] = 0; prods = [{**p, 'title': q(p.get('title'))} for p in prods if isinstance(p, dict)]; names = lambda p, f: [str(x['name']) for x in p.get(f) or [] if isinstance(x, dict) and x.get('name')]
            sure = {id(p) for p in catalog_books825(prods, title, b['authors'][0], b['lang'], b['sub'] or '', b['series'])}
            # the title rule of Apple's entry counts too: what lets their picture in must let their reader in
            hits = [p for p in prods if id(p) in sure or lang_of(p.get('language')) == b['lang'] and same_work853({**b, 'title': title}, p['title'], ', '.join(names(p, 'authors')))]
            e = _HEARD1070[k] = {'t': int(time.time()), 'p': [{'n': names(p, 'narrators'), 'a': names(p, 'authors'), 'h': p.get('publisher_name'), 'd': p.get('release_date'), 'r': int(p.get('runtime_length_min') or 0) * 60} for p in hits]}
        out = [p for p in e['p'] if A.narr_keys(p.get('n'))]
        if out: break
    return True, out


def heard1070(b, xs):
    """Apple's entries xs (one recording) name no reader: ours? -> (Audible answered, True ours / False another reader's / None it cannot be told).
    Only our reader there, or nothing: ours - but not when no publisher fits and the dates are far apart ('Red Rabbit': two months). Other readers too: ours only when
    publisher and date fit our recording better than theirs. Only others: ours when the entry is our publisher's and not theirs, or when the one other recording has our
    length to 0.5 % and is this entry's: one reader under two names (Nadia May = Wanda McCaddon). Two readers of one text come that close in 2 - 3 % of the pairs."""
    if not [n for n in b.get('narr') or [] if A.narr_keys([n]) and not A.names_no_person691([], [n], [b.get('pub')])]: return True, True  # we do not know our reader either
    ok, recs = recordings1070(b)
    if not ok: return False, None
    text_ = {_house1061(a) for a in b['authors']}  # the author owns the text, not the recording
    house = lambda p: frozenset() if _house1061(p) in text_ else frozenset(w for w in re.sub(r'^[\d ]*audio verlag\b', 'dav', _house1061(p)).split()  # 'Der Audio Verlag': nothing was left of it
                                                                          if not w.isdigit() and w not in ('by', 'digital', *WORDS1061))
    same = lambda x, y: bool(x and y) and (x <= y or y <= x)
    labels = [house(re.sub(r'\b(?:19|20)\d\d\b', ' ', _label1061(x.get('copyright')))) for x in xs]
    def day(d):
        try: return time.mktime(time.strptime(str(d or '')[:10], '%Y-%m-%d')) / 86400
        except (ValueError, OverflowError): return None
    def apart(p): return min((abs(a - c) for x in xs if (a := day(x.get('releaseDate'))) is not None and (c := day(p.get('d'))) is not None), default=None)
    near = lambda p: (d := apart(p)) is not None and d <= NEAR1070
    fits = lambda ps: max((any(same(l, house(p.get('h'))) for l in labels) + near(p) for p in ps), default=0)
    # another reader = no name in common, whatever the length (F882 compares names in every spelling the tool knows)
    other = lambda p: A.foreign_recording882(1e6, b['narr'], {'narrators_raw': p['n'], 'authors_raw': p.get('a'), 'runtime_sec': 1, 'meta_raw': {'publisher': p.get('h')}}, b['authors'])
    theirs = [p for p in recs if other(p)]; mine = [p for p in recs if not any(p is y for y in theirs)]
    if not theirs: return True, None if mine and not fits(mine) and all(apart(p) is not None for p in mine) else True
    if mine: return True, fits(mine) > fits(theirs)
    pub = house(b.get('pub'))
    if any(same(pub, l) for l in labels) and not any(same(pub, house(p.get('h'))) for p in theirs): return True, True
    dur, one = float(b.get('dur') or 0), len({frozenset(A.narr_keys(p['n'])) for p in theirs}) == 1
    return True, bool(one and dur and any(p.get('r') and abs(dur - p['r']) <= 0.005 * p['r'] and fits([p]) for p in theirs))


def reader_proven1260(key, m, narr, dur):
    """Audible's product of this very book (its ASIN, its length to 2 %) names one of our readers."""
    a = (A.SOURCE_STATE.get(key) or {}).get('aud') or {}; r = float(a.get('runtime_sec') or 0)
    return bool(m.get('asin') and a.get('asin') == m['asin'] and A.narr_keys(narr) & A.narr_keys(a.get('narrators_raw')) and r and dur and abs(float(dur) - r) <= 0.02 * r)


def cover_is_right1260(key, m, b, why):
    """F1260: the cover names another reader than the book - is it OUR reader who is wrong? Only asked when Audible does not prove him: its recording by the reader on the cover has our length to 1 %, none by
    ours has. -> (Audible answered, True = the cover stays)"""
    if reader_proven1260(key, m, b['narr'], b.get('dur')): return True, False
    ok, recs = recordings1070(b); dur = float(b.get('dur') or 0); said = CT._k((re.match(r'reader: (.*?), the book has ', why or '') or ('', ''))[1])
    long_ = [p for p in recs if p.get('r') and dur and abs(dur - p['r']) <= 0.01 * p['r']]; mine = A.narr_keys(b['narr'])
    return ok, bool(said) and not any(A.narr_keys(p['n']) & mine for p in long_) and any(len(w := CT._k(n.split()[-1])) > 2 and CT._near(w, said) >= 0.75 for p in long_ for n in p['n'] if n.strip())


def find_cover853(b, path, twins, bad=lambda d: False, bars=True):
    """_find_cover853 and, F1564, a line about what was offered and thrown away."""
    _DROP1564['why'].clear()
    try: return _find_cover853(b, path, twins, bad, bars)
    finally: dropped1564({'title': b.get('title'), 'authorName': ', '.join(b.get('authors') or [])})


def _find_cover853(b, path, twins, bad, bars):
    """-> (bytes or None, source, all sources answered). bad(data): not this picture (the present one, or not clearly better than it).
    bars: a small cover between two bars is taken when there is nothing else (never instead of a real cover)."""
    fine = lambda d: bool(d) and not cover_verdict853(d) and not bad(d)
    portrait = lambda d, src='Apple Books': fine(d) and (not (why_ := cover_format765(d) or cover_bad750(d)) or drop1564(d, src, why_) is not None)  # F1564
    all_ok, last, strange, late, got = True, None, [], None, {}
    def pic(x):
        """-> (answered, bytes or None); each picture is asked for once."""
        u = re.sub(r'/\d+x\d+bb\.(?:jpg|png)$', '/2400x2400bb.jpg', str(x.get('artworkUrl100') or ''))
        if not u or re.search(r'(?i)/coverArt\.', u): return True, None  # Apple's own generated placeholder
        if u not in got: ok_, r_ = _ask853(u, None, _IMG853, 0, 200); got[u] = ok_, r_.content if r_ is not None else None  # 404: Apple has no such picture - an answer, else the book is asked again in every run
        return got[u]
    for entity, good, src in (('audiobook', lambda d: fine(d) and 0.9 <= cover_ratio774(d) <= 1.1, 'Apple (audiobook)'), ('ebook', portrait, 'Apple Books')):
        ok, hits = apple_entries853(b, entity); all_ok &= ok; plain = None; own = lambda x: True
        if entity == 'audiobook' and b.get('narr') is not None:
            hits = [x for x in hits if not drama1032(b, x)]; whose = own = ours1061(b, hits); hits.sort(key=lambda x: {True: 0, None: 1}.get(whose(x), 2))  # F1032: our reader first, a radio play never
            twice = [x for x in hits if whose(x) is None]
            if 1 < len(twice) <= 4 and whose(hits[0]) is None and one_picture1061(pic, twice): own = lambda x: whose(x) is not False  # one recording listed twice
            all_ok &= all(v[0] for v in got.values())
            if by_ := [x for x in hits if own(x) is True and recording896(b, x) is None]:  # F1070: ours only because nothing speaks against it
                ok_, ours = heard1070(b, by_)
                if not ok_:
                    b['mute'] = True
                    if not (bars and b.get('waited')): return None, '', False  # not decided: the whole search again in the next run; after WAIT1070 it cannot be told (ours = None)
                if ours is not True: was_ = own; own = lambda x: ours if any(x is y for y in by_) else was_(x)
        others = any(own(x) is not True for x in hits)
        for x in hits[:4]:
            other_ = own(x) is not True
            if other_ and not bars: continue  # F896: a real cover is not replaced by another recording's
            ok, d = pic(x)
            if not ok: all_ok = False
            if d is None or not good(d): continue
            poor = white_borders853(_img750(d), True)
            if other_: strange.append((own(x) is False, poor or text_like750(d), len(strange), d)); continue  # F1032: another reader's cover only when nothing else is found
            if poor: last = last or (d, src); continue
            if not text_like750(d): return d, src, True
            plain = plain or d  # a plain design only when no entry has a picture
        if plain and (others or late): late = late or (plain, src); continue  # F1061: ours is lettering only and there are other recordings: a real book cover first, then ours, never theirs
        if plain: return plain, src, True
    if portrait(d := twin_cover853(b, path, twins), 'e-book'): return d, 'the e-book of the same work', True
    ok, d = open_library853(b)
    if portrait(d, 'Open Library'): return d, 'Open Library', True
    if late and all_ok and ok: return (*late, True)
    if last and bars and all_ok and ok: return (*last, True)
    return (min(strange)[3], OTHER1032, True) if strange and all_ok and ok else (None, '', all_ok and ok)  # one that names nobody before one that names another, a picture before lettering


def cover_writes853():
    """Our cover writes of the journal: {item id: [epoch]}, the items where one of this rule was undone by you, and those whose newest cover you
    chose in the web UI."""
    from datetime import datetime
    w, undone, mine, ids = {}, set(), set(), A._undone_ids()
    try:
        for l in A.journal_lines(A.CHANGES_FILE, '"cover"'):
            try: e = json.loads(l)
            except ValueError: continue
            if not isinstance(e, dict) or e.get('field') != 'cover' or e.get('dry_run'): continue
            if e.get('source') == COVER_SOURCE853 and f"{e.get('run')}|{e.get('item')}|cover|{e.get('ts')}" in ids: undone.add(e.get('item'))
            if str(e.get('source') or '').startswith(('applied:', 'manual', 'review', 'book_page')): mine.add(e.get('item')); continue  # you chose it in the web UI
            if not e.get('cover_move'): mine.discard(e.get('item'))  # the same picture copied out of the book folder is still yours
            try: w.setdefault(e.get('item'), []).append(datetime.fromisoformat(str(e.get('ts'))).timestamp())
            except ValueError: pass
    except OSError: pass
    return w, undone, mine


def by_hand853(it, modified, writes, known, h):
    """The picture was set by hand: its file is more than an hour younger than the import (or changed since the last look) and no write of ours
    fits its time. Without a file time only a book of the last day is surely the import's picture."""
    added = float(it.get('addedAt') or 0) / 1000
    try: t = __import__('email.utils').utils.parsedate_to_datetime(modified).timestamp()
    except (TypeError, ValueError): return time.time() - added > 86400
    if any(abs(t - x) <= 300 for x in writes.get(it['id']) or []): return False
    return t > added + 3600 or bool(known and known != h)


# F896 (user 2026-12-22): 'many audiobooks show a book cover with blur left and right (Audiobookshelf puts it around every portrait cover); a real
# audiobook cover would be great, and always rather dark or blurred at the sides than plain white'. Measured on 4,716 audiobooks: 47 portrait covers,
# 15 book covers on white side bars, most of them Audible's own picture. Both: Apple's square cover of the same recording; without one the white
# bars become dark and blurred, a portrait cover stays as it is.
_NAME896 = r"(?:(?:[A-ZÀ-ÖØ-Þ]\.\s*)+|[A-ZÀ-ÖØ-Þ][\w'’-]+\s+)(?:(?:[A-ZÀ-ÖØ-Þ]\.|[A-ZÀ-ÖØ-Þ][\w'’-]+|von|van|de|der|la|le)\s+){0,2}[A-ZÀ-ÖØ-Þ][\w'’-]+"
RE_NARR896 = re.compile(rf"(?:(?:[Rr]ead|READ|[Nn]arrated|NARRATED|[Pp]erformed|[Vv]oiced|[Gg]elesen|[Gg]esprochen|[Vv]orgelesen)\s+(?:by|BY|von)|[Ll]esung\s+(?:mit|von)|(?:[Nn]arrator|[Rr]eader|[Ss]precher(?:in)?)\s*:|[Ee]s\s+liest)\s*:?\s+({_NAME896})")
RE_DRAMA896 = re.compile(r'(?i)dramati[sz]|full[- ]cast|h(?:ö|oe)rspiel|radio (?:play|drama)')


def _says896(text, name):
    """The full name stands in the text: 'R. C. Bray' = 'RC Bray', 'George R. Guidall' = 'George Guidall'."""
    f = lambda t: re.sub(r'\b(\w) (?=\w\b)', r'\1', fold(re.sub(r'(?<=\w)\.(?=\w)', '. ', str(t or '')))); g = lambda t: re.sub(r'(?<=\w\w )\w (?=\w\w)', '', f(t))
    return any(len(n.split()) > 1 and f' {n} ' in f' {t} ' for n, t in ((f(name), f(text)), (g(name), g(text))))


OTHER1032 = "Apple (another reader's audiobook)"
def md5_1032(d): return __import__('hashlib').md5(d).hexdigest()[:16]  # as 'h' of the state file


def drama1032(b, x):
    """F1032 ('I, Claudius', read by Nelson Runger, got the BBC radio play's cover): Apple's entry x is a dramatisation, our book is a reading. An entry that names our
    narrator as its reader is ours ('... read by Nelson Runger. Dramatised by the BBC in 1976')."""
    t = f"{x.get('collectionName') or ''}. {A._plain_text(str(x.get('description') or ''))}"
    return bool(RE_DRAMA896.search(t)) and not RE_DRAMA896.search(f"{b['title']} {b['sub'] or ''} {' '.join(b['narr'] or [])}") and not any(_says896(y, z) for y in RE_NARR896.findall(t) for z in b['narr'] or [])


def recording896(b, x):
    """Is Apple's entry x our recording? True: it names our narrator. False: a radio play (or none, when ours is one), an abridged edition, another
    narrator. None: it does not say."""
    n = str(x.get('collectionName') or ''); d = A._plain_text(str(x.get('description') or '')); t = f'{n}. {d}'
    if re.search(r'(?i)(?<!un-)(?<!un )\b(?:abridged|gek(?:ü|ue)rzte[nrs]?)\b', t): return False
    if bool(RE_DRAMA896.search(t)) != bool(RE_DRAMA896.search(f"{b['title']} {b['sub'] or ''} {' '.join(b['narr'])}")): return False
    au = {_name853(a) for a in b['authors']}; mine = [y for y in b['narr'] if _name853(y) not in au and not RE_DRAMA896.search(y)]
    if any(_says896(t, y) for y in mine): return True
    if len(mine) < len(b['narr']) and re.search(r'(?i)\b(?:(?:read|narrated|performed) by (?:the )?author|(?:gelesen vom|autorenlesung|vom autor (?:selbst )?gelesen))\b', t): return True
    said = [y for y in RE_NARR896.findall(t) if not re.search(r'(?i)\b(?:award|winn(?:er|ing)|best\w*|stars?|cast|narrators?|actors?|actress|authors?)\b', y)]
    if any(_says896(y, z) for y in said for z in b['narr']): return True
    return False if said and b['narr'] else None


def side_bars896(im):
    """The book cover between two white side bars -> (left, top, right, bottom), else None. A design that is white itself ('Weathering With You',
    'Lonesome Dove') is none: white must not run into the picture along its sides, and the box must have the shape of a book."""
    w, h = im.size
    if h > w * 1.1 or w > h * 1.1: return None
    p = im.convert('RGB').resize((300, 300)).load(); wh = lambda x, y: min(p[x, y]) >= 236
    col = lambda x: sum(wh(x, y) for y in range(8, 292)) / 284
    a = next((x for x in range(3, 150) if col(x) < 0.9), 0); b = next((x for x in range(296, 150, -1) if col(x) < 0.9), 299)
    if a < 22 or 299 - b < 22 or abs(a - (299 - b)) > 9 or 300 / (b - a) < 1.35: return None
    if any(not wh(x, y) for x in (*range(3, a - 3), *range(b + 4, 297)) for y in range(3, 297)): return None  # something stands in the bars
    if min(sum(not wh(x, y) for x in xs for y in range(8, 292)) / (len(xs) * 284) for xs in (range(a + 2, a + 6), range(b - 5, b - 1))) < 0.8: return None
    for x in (a + 5, b - 5):
        n = 0
        for y in range(3, 297):
            n = n + 1 if wh(x, y) else 0
            if n > 15: return None
    return round((a + 1) * w / 300), 0, round(b * w / 300), h


def light_bands1653(im):
    """F1653 (user: 'rather dark than white bars'; 'Life 3.0' and 'Revenge of the Sith' as Audible serves them): a cover a little wider than high, filled up to a square with an empty white or cream strip above AND below it
    -> (left, top, right, bottom) of the picture, else None. Strips of one light colour, as high as each other, nothing printed in them, and an edge as straight as a ruler from side to side: a light design has lettering or a drawing
    at that place ('The Remains of the Day', 'Humble Pi'), a frame has sides, too ('The Curious Incident of the Dog in the Night-Time': the frame belongs to the design). 4,927 audiobook covers: 4 hits, all real; the next has 0.47 at its better edge."""
    w, h = im.size
    if h > w * 1.1 or w > h * 1.1: return None
    p = im.convert('RGB').resize((300, 300), 4).load(); bg = p[150, 1]; off = lambda x, y: max(abs(i - j) for i, j in zip(p[x, y], bg))
    if min(bg) < 200: return None
    even = lambda y: all(off(x, y) <= 16 for x in range(300))
    a = next((y for y in range(76) if not even(y)), 76); b = next((y for y in range(76) if not even(299 - y)), 76)
    if not 4 <= min(a, b) or max(a, b) > 75 or abs(a - b) > 2: return None
    # the row behind the edge itself (a scaled picture mixes it with the strip): everywhere another colour, at one edge at least clearly so
    share = lambda y, lim: sum(off(x, y) > lim for x in range(300)) / 300; e = (a + 1, 298 - b)
    top, bot = round((a + 1) * h / 300), round((299 - b) * h / 300)
    if bot - top > w: return None  # higher than wide without its strips: no square could take it whole
    return (0, top, w, bot) if min(share(y, 9) for y in e) >= 0.97 and max(share(y, 40) for y in e) >= 0.95 else None


def dark_bars896(data):
    """The same picture with dark, blurred bars instead of the white ones (F1653: also above and below) -> JPEG bytes or None."""
    im = _img750(data); box = im is not None and side_bars896(im); band = None if im is None or box else light_bands1653(im)
    if not box and not band: return None
    from PIL import Image, ImageEnhance, ImageFilter
    if band:
        c = im.convert('RGB').crop(band); S = c.width; g = ImageEnhance.Brightness(c.resize((S, S)).filter(ImageFilter.GaussianBlur(S / 28))).enhance(0.55); g.paste(c, (0, (S - c.height) // 2))
        out = __import__('io').BytesIO(); g.save(out, 'JPEG', quality=93); return out.getvalue()
    c = im.convert('RGB').crop(box); S = c.height; g = c.resize((S, round(S * S / c.width))); y = (g.height - S) // 2
    g = ImageEnhance.Brightness(g.crop((0, y, S, y + S)).filter(ImageFilter.GaussianBlur(S / 28))).enhance(0.55); g.paste(c, ((S - c.width) // 2, 0))
    out = __import__('io').BytesIO(); g.save(out, 'JPEG', quality=93); return out.getvalue()


def side_strips913(im):
    """F913 (user 2026-12-22: 'a book cover with blur left and right - a real audiobook cover if there is one'; 69 of 4,732 found 2026-12-23, mostly Audible's own
    picture): a book cover between two bars of any kind, plain or blurred. A straight step from the very top to the very bottom at the same distance on both sides,
    and calmer outside than inside; a frame drawn inside the picture ('Foundryside') does not reach the edges."""
    from PIL import Image, ImageChops
    w, h = im.size
    if h > w * 1.1 or w > h * 1.1: return False
    g = im.convert('L').resize((300, 300)); at = lambda a, d: ImageChops.difference(a, ImageChops.offset(a, -d, 0)); box = 4
    step = ImageChops.lighter(at(g, 1), ImageChops.offset(at(g, 2), 1, 0)).point(lambda v: 255 if v > 9 else 0)  # a step between a column and its right neighbour
    share = lambda y0, y1, im_=step: [v / 255 for v in im_.crop((0, y0, 300, y1)).resize((300, 1), box).getdata()]
    al, top, bot = share(4, 296), share(1, 9), share(291, 299)
    fine = ImageChops.difference(g, ImageChops.offset(g, 0, -1)).crop((0, 5, 300, 295)).resize((300, 1), box).getdata()
    for b in range(18, 90):
        L, R = range(b - 2, b + 2), range(297 - b, 301 - b); m = lambda v, c: max(v[i] for i in c)
        if min(m(al, L), m(al, R)) < 0.7 or min(m(top, L), m(top, R), m(bot, L), m(bot, R)) < 0.6: continue
        out = [*range(4, b - 4), *range(303 - b, 296)]; inn = range(b + 5, 295 - b)
        if max(al[i] for i in out) < 0.35 and sum(fine[i] for i in out) / len(out) < 0.5 * sum(fine[i] for i in inn) / len(inn): return True
    return False


def cover_verdict896(data):
    sz = image_size742(data)
    if sz and sz[0] * sz[1] > 60e6: return ''  # a huge scan is not unpacked (see cover_verdict853)
    im = _img750(data); v = cover_verdict853(data, im)  # unpacked once: 600 covers a run
    if v and v != 'white borders': return v
    return 'white bars' if side_bars896(im) or light_bands1653(im) else v or ('portrait' if im.size[1] > im.size[0] * 1.15 else 'side bars' if side_strips913(im) or CT.bars1699(im) else '')


def square_cover896(b, cur, no=(), bad=lambda d: False):
    """Apple's square cover of this RECORDING -> (bytes or None, all answered). Sure when the entry names our narrator. An entry that names nobody counts
    only when it is the only one ('The Great Gatsby' has a dozen recordings) and nothing speaks against it: a book without an Audible edition whose
    narrator we know is mostly a recording the shops do not have (Geoffrey Howard's 'Hornblower') - theirs is another one; and where one entry shows
    our present picture, that one is ours and the others are not."""
    ok, hits = apple_entries853(b, 'audiobook'); own, rest = [], []
    for x in hits:
        r = recording896(b, x)
        if r is not False: (own if r else rest).append(x)
    def pic(x):
        u = re.sub(r'/\d+x\d+bb\.(?:jpg|png)$', '/2400x2400bb.jpg', str(x.get('artworkUrl100') or ''))
        if not u or re.search(r'(?i)/coverArt\.', u): return True, None
        ok_, r = _ask853(u, None, _IMG853, 0, 200)
        return ok_, r.content if r is not None else None
    def good(d):
        sz = image_size742(d) or (0, 0)
        return min(sz) >= 600 and 0.95 <= cover_ratio774(d) <= 1.05 and not cover_verdict896(d) and not white_borders853(_img750(d), True) and not (cur and same_picture763(d, cur)) and md5_1032(d) not in no and not bad(d)
    plain = None
    for x in own[:4]:
        ok_, d = pic(x); ok &= ok_
        if d and good(d):
            if not text_like750(d): return d, True
            plain = plain or d  # a plain design only when no other entry has a picture
    if plain and cur and cover_verdict896(cur) == 'side bars' and not text_like750(cur): plain = None  # review of F1699: a book's real cover, if between bars, stays before mere lettering
    if plain and cur and cover_verdict896(cur) == 'portrait' and not text_like750(cur) and any(recording896(b, x) is not True and not drama1032(b, x) for x in hits): plain = None  # F1061: the book's real cover stays before our lettering, as in find_cover853
    if plain or own or not ok or len(rest) > 4 or b['narr'] and not b.get('aud'): return (plain if ok else None), ok
    got = []
    for x in rest:
        ok_, d = pic(x); ok &= ok_
        if d and not any(d == y or same_picture763(d, y) for y in got): got.append(d)  # the same product is often listed twice
    if not ok or len(got) != 1 or not good(got[0]): return None, ok
    if text_like750(got[0]) and cur and cover_verdict896(cur) == 'side bars' and not text_like750(cur): return None, ok  # as above
    ok, ours = heard1070(b, rest)  # F1070
    return (got[0] if ours is True else None), ok


def audio_covers853(mod, lib_ids, ebook_lib_ids=(), dry=False, only=()):
    """F853 after the books of a run (before the metadata are embedded). only: keys '<lib>_<item>' of a single-book run. -> counts."""
    global A
    A = mod
    if A.recorder.RECORD_DIR or A.recorder.REPLAY_DIR: return {}  # recordings know nothing of these requests
    if _img750(BLANK853) is None: logging.warning("   🖼️ Audiobook covers not checked: Pillow is missing"); return {}  # every cover would count as broken
    _DROP1564['said'].clear(); _DEAD853.clear(); t0 = time.monotonic(); heard_ = os.path.join(A.SCRIPT_DIR, READERS1070); kept_ = A.rw_json(heard_); _HEARD1070.clear()
    _HEARD1070.update({k_: v_ for k_, v_ in (kept_ if isinstance(kept_, dict) else {}).items() if isinstance(v_, dict) and isinstance(v_.get('t'), (int, float)) and time.time() - v_['t'] < KEEP1070}); n_heard = dict(_HEARD1070)
    st, path_, list_ = {}, os.path.join(A.SCRIPT_DIR, STATE853), os.path.join(A.SCRIPT_DIR, COVER_CHECK763)
    state, listed, now = A.rw_json(path_) or {}, A.rw_json(list_) or {}, time.time()
    state = {k_: v_ for k_, v_ in state.items() if isinstance(v_, dict)} if isinstance(state, dict) else {}
    listed = {k_: v_ for k_, v_ in listed.items() if isinstance(v_, dict)} if isinstance(listed, dict) else {}
    def unlist(key):  # read again: the list may have got new entries while this run searched
        listed.pop(key, None); d_ = A.rw_json(list_)
        if isinstance(d_, dict) and key in d_ and not dry: d_.pop(key); A.rw_json(list_, d_)
    if only:
        rows = []
        for k in only:
            if k.partition('_')[0] not in lib_ids: continue
            try: rows.append((k.partition('_')[0], full(k.partition('_')[2])))
            except Exception: continue  # the book is gone
    else: rows = [(l_, i_) for l_ in lib_ids for i_ in items(l_)]
    rows = [(l_, i_) for l_, i_ in rows if isinstance(i_, dict) and i_.get('id') and not i_.get('isMissing')]
    try:  # F1180: the lettering; what is bad goes on the list and is searched below
        CT.begin(A, sys.modules[__name__], [*rows, *((l_, i_) for l_ in [*(lib_ids if only else ()), *ebook_lib_ids] for i_ in items(l_))]); bad_ = CT.look(rows, listed, audio=True, dry=dry, only=only)
        if bad_ and not dry: d_ = A.rw_json(list_); A.rw_json(list_, {**(d_ if isinstance(d_, dict) else {}), **bad_})
    except Exception as e: logging.warning(f"   🖼️ Lettering of the covers: check failed ({type(e).__name__}: {e})")
    lock_ = __import__('abs_series').expand_locks; todo, look, opened = [], 0, 0
    sig_ = lambda i_: f"{i_.get('updatedAt')}|{(i_.get('media') or {}).get('coverPath')}"
    twins_, est_ = {}, A.rw_json(os.path.join(A.SCRIPT_DIR, 'ebook_state.json')) or {}
    def twins():
        """The e-books by folder and, F1171, by Hardcover book ('__hc__', id): None when two have it."""
        if not twins_:
            twins_[None] = None; ff_ = A.rw_json(A.EBOOK_FAULTS_FILE) or {}
            for l_ in ebook_lib_ids:
                try:
                    for i_ in items(l_):
                        k_ = f"{l_}_{i_['id']}"
                        # no source for a cover: the audiobook's artwork as a portrait, a picture somebody complained about, the file of another book
                        if len((est_.get(i_['id']) or {}).get('cv') or ()) > 2 or k_ in listed or k_ in ff_ or i_.get('isMissing'): i_ = {**i_, '__no1171': 1}
                        if fk_ := folder_key739(i_.get('path')): twins_[fk_] = i_
                        if hid_ := (A.HC_CACHE.get(k_) or {}).get('id'): twins_[('__hc__', str(hid_))] = None if ('__hc__', str(hid_)) in twins_ else i_
                except Exception as e: logging.warning(f"   🖼️ E-book library {l_}: listing failed ({type(e).__name__})")
        return twins_
    def book_(lid, it):
        m_ = (it.get('media') or {}).get('metadata') or {}
        return {'title': str(m_.get('title') or '').strip(), 'authors': author_list732(m_.get('authorName')), 'lang': lang_of(m_.get('language')), 'hid': str((A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('id') or '')}
    def twin1171(lid, it, data):
        try: return small_portrait1171(data, twin_cover853(book_(lid, it), it.get('path'), twins))
        except Exception: return False
    if not only and not dry:  # F1174: a lost file is looked at (and then searched) at once
        for i_ in lost_covers1174([x for x in rows if (state.get(x[1]['id']) or {}).get('v') not in ('missing', 'broken')], state): state[i_] = {k_: v_ for k_, v_ in state[i_].items() if k_ in ('no', 'cf', 'cg')}
    # new books first, then the portraits a new rule wants to see (F1170: LOOK853 per run, 'Scarlett' stood last), then by the time of the last look: the stock comes in portions
    again_1170 = lambda i: (state.get(i) or {}).get('v') == 'portrait' and state[i].get('cp') != 2
    # F1653: Audible's covers that only the new rule wants to see stand last, a new picture never waits behind them
    again_1653 = lambda i: (s_ := state.get(i) or {}).get('w') == 2 and s_.get('tb') != 1 and bool(s_.get('a')) and s_['a'] == str(A.COVER_STATE.get(i) or '')
    rows.sort(key=lambda x: (x[1]['id'] in state, not again_1170(x[1]['id']), again_1653(x[1]['id']), (state.get(x[1]['id']) or {}).get('ts', 0), -float(x[1].get('addedAt') or 0)))
    for lid, it in rows:
        iid, key, md = it['id'], f"{lid}_{it['id']}", it.get('media') or {}; m = md.get('metadata') or {}; s = dict(state.get(iid) or {})
        if {'lock_all', 'lock_cover'} & lock_(A.item_tags(it)): continue
        no_ = {'no': s['no']} if s.get('no') else {}  # F1032: pictures a list entry rejected - never taken again
        tok = str(A.COVER_STATE.get(iid) or ''); aud = bool(m.get('asin') and tok.split('@')[0] == m['asin']); b9_ = CT.barred1699(iid) and not s.get('b9')  # F1699: looked at before there was the rule: once more
        if not shown_cover857(md): s.update(v='missing', h='', ts=int(now)); s.pop('m', None)
        elif aud and key not in listed:
            if s.get('v') and s.get('a') == tok and s.get('w') == 2: s['tb'] = 1  # its fault is known ('side bars', 'another reader'), so are its searches: not opened, nothing forgotten
            if s.get('a') != tok or s.get('w') != 2 or s.get('tb') != 1 or b9_:  # F1653: every one of Audible's covers is opened once more, BROKEN853 a run
                if opened >= BROKEN853 or time.monotonic() - t0 > 90: continue
                opened += 1
                try: r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=60)
                except Exception: continue
                if r.status_code != 200 and not gone1174(r): continue  # 404: ABS names a file that is gone
                v_ = cover_verdict896(r.content) if r.status_code == 200 else 'broken'
                if v_ not in ('broken', 'white bars', 'side bars', 'default picture'): state[iid] = {'a': tok, 'w': 2, 'tb': 1, 'ts': int(now), **no_, **({'b9': 1} if b9_ or s.get('b9') else {})}; continue
                h = __import__('hashlib').md5(r.content).hexdigest()[:16]; same_ = v_ == 'broken' or s.get('h') == h
                s = {'v': v_, 'ts': int(now), **{k_: s[k_] for k_ in ('t', 'n', 'q', 'q0', 'm', 'cr') if same_ and k_ in s}}
                # white bars: remembered with the picture (set by hand, undone, waiting for its next search) - else opened again in every run
                if v_ in ('white bars', 'side bars', 'default picture'): s.update(a=tok, w=2, tb=1, h=h, lm=r.headers.get('Last-Modified'), b9=1)
            elif not s.get('v'): continue
        elif s.get('sig') != sig_(it) or 'v' not in s or s.get('w') != 2 or s['v'] == 'portrait' and s.get('cp') != 2 or s['v'] == '' and s.get('tb') != 1 or b9_:  # F1030 / F1170 / F1653 ('The Boy in the Striped Pajamas', no ASIN): looked at once more
            if look >= LOOK853: continue
            look += 1
            try: r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/cover", params={'raw': 1}, timeout=60)
            except Exception: continue
            if r.status_code != 200 and not gone1174(r): continue
            h = __import__('hashlib').md5(r.content).hexdigest()[:16] if r.status_code == 200 else 'none'
            if s.get('h') != h or s.get('w') != 2 or s.get('v') == 'portrait' and s.get('cp') != 2 or s.get('v') == '' and s.get('tb') != 1 or b9_:
                o_, v_ = s, cover_verdict896(r.content) if h != 'none' else 'broken'
                s = {'was': o_.get('h') if o_.get('h') != h else o_.get('was'), 'h': h, 'v': v_, 'lm': r.headers.get('Last-Modified'), **({'lh': o_['lh']} if o_.get('lh') else {})}
                if o_.get('h') == h: s.update({k_: o_[k_] for k_ in ('m', 'cr', *(('t', 'n', 'q', 'q0') if o_.get('v') == v_ else ())) if k_ in o_})
                if v_ == 'portrait' and s.get('n') and o_.get('h') == h and o_.get('cp') != 2 and (image_size742(r.content) or (0, 0))[0] < SMALL1171 and twin1171(lid, it, r.content):
                    s.pop('t', None); s.pop('n')  # F1171: searched before the e-book's cover counted: once more at once
            s.update(sig=sig_(it), ts=int(now), w=2, cp=2, tb=1)
            if b9_: s['b9'] = 1
        s.pop('a', None) if not aud else None; s.update(no_)
        if key in listed and s.get('h'):  # the entry is about the picture of the first look: another one (yours, Audible's) is not judged by it
            if 'lh' not in s: s.pop('t', None); s.pop('n', None); s.pop('q', None); s.pop('q0', None)  # F1032: a new entry is searched at once, not after the wait of the last search (q: nor as a repeat, F1047)
            if s.setdefault('lh', s['h']) != s['h']: unlist(key); s.pop('lh')
        else: s.pop('lh', None)
        state[iid] = s
        if (s.get('v') or key in listed) and not s.get('m'): todo.append((lid, it, s))
    writes = None
    due = lambda s: not s.get('n') or now - s.get('t', 0) >= CV_DAYS765[min(s['n'], len(CV_DAYS765)) - 1] * 86400
    todo = [x for x in todo if due(x[2])]
    # what has no cover at all goes before a small one; one that got no answer goes to the end
    todo.sort(key=lambda x: (x[2].get('q', 0), x[2].get('v') not in WRONG853 and f"{x[0]}_{x[1]['id']}" not in listed, -float(x[1].get('addedAt') or 0)))
    n = 0; none_ = []; again_ = lambda s: bool(s.get('n') or s.get('q')); rep_ = SEARCH853 if only or night1047() else REPEAT1047
    n_old = sum(again_(x[2]) for x in todo); n_run = min(SEARCH853, len(todo) - n_old + min(n_old, rep_))
    if n_run > 2: logging.info(f"🖼️ Audiobook covers: searching a better picture for up to {n_run} books, about {n_run * 5} s ({len(todo) - n_run} more wait for the next runs)")
    for lid, it, s in todo:
        if n >= SEARCH853 or again_(s) and rep_ <= 0 or time.monotonic() - t0 > TIME853: st['later'] = st.get('later', 0) + 1; continue
        iid, key = it['id'], f"{lid}_{it['id']}"; md = it['media']; m = md.get('metadata') or {}; ent = listed.get(key); why = (ent or {}).get('why') or s.get('v')
        has = shown_cover857(md); wrong = bool(ent) or s.get('v') in WRONG853
        if not (A.UPDATE_COVERS if has else A.FILL_COVERS): continue
        if writes is None: writes = cover_writes853()
        if iid in writes[1] or A.cover_undone(key): continue
        if key in A.COVER_RETRY and now - s.setdefault('cr', int(now)) < 86400: state[iid] = s; continue  # Audible's own cover is on its way (F516): one day
        if has and not ent and (iid in writes[2] or 'lm' in s and by_hand853(it, s['lm'], writes[0], s.get('was'), s.get('h'))):
            s['m'] = 1; st['by hand'] = st.get('by hand', 0) + 1
            logging.info(f"   🖼️ '{m.get('title')}': cover {why}, but it was set by hand - it stays"); continue
        b = {'title': str(m.get('title') or '').strip(), 'sub': m.get('subtitle'), 'authors': author_list732(m.get('authorName')), 'lang': lang_of(m.get('language')), 'narr': [n for n in re.split(r'\s*,\s*', str(m.get('narratorName') or '')) if n], 'pub': m.get('publisher'), 'dur': md.get('duration'), 'waited': now - s.get('q0', now) >= WAIT1070,
             'hid': str((A.HC_CACHE.get(key) or {}).get('id') or ''), 'aud': bool(m.get('asin') and str(A.COVER_STATE.get(iid) or '').split('@')[0] == m['asin']),
             'series': A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid))}
        if not b['title'] or not b['authors'] or not b['lang'] or has and A.BR.waits(A, key, COVER_SOURCE853, 'cover'): continue  # F922: no search for a cover that waits
        cur = None
        if has and s.get('v') != 'broken':
            try: cur = _abs_cover763(iid)
            except Exception: cur = None
            if cur is None: continue
            if s.get('h') and __import__('hashlib').md5(cur).hexdigest()[:16] != s['h']: s.pop('sig', None); s.pop('a', None); state[iid] = s; continue  # changed since our look: judged anew in the next run
        cs = image_size742(cur) or (0, 0); n += 1; rep_ -= again_(s)
        no = s.get('no') or []
        bad = lambda d: md5_1032(d) in no or bool(cur) and ((same_picture763(d, cur) or look_alike776(d, cur)) if wrong or s.get('v') == 'another reader' else (image_size742(d) or (0, 0))[1] < (1.3 * cs[1] if s.get('v') == 'tiny' else min(0.8 * cs[1], 1000)))
        told = bool(ent and ent.get('by') == 'F1180'); soft_ = told and ent.get('why') != CT.LISTED; kin_ = told and ent.get('code') in CT.SAME_DESIGN  # F1180 as in cover_check763
        if soft_ and not CT.able(): continue
        # the right cover, only a bad picture of it: the same design is welcome, a smaller one or a book cover in place of a square one is not
        if kin_: bad = lambda d: md5_1032(d) in no or d == cur or (image_size742(d) or (0, 0))[1] < min(0.8 * cs[1], 1000) or 0.9 <= cover_ratio774(cur) <= 1.1 and not 0.9 <= cover_ratio774(d) <= 1.1 \
            or ent.get('code') == 'BARS' and (text_like750(d) and not text_like750(cur) or bool(cover_verdict896(d)))  # review of F1699: neither mere lettering nor a picture with bars again (Apple has 'A Fire Upon the Deep', 'Sabriel' and 'Hannibal Rising' with white ones in place of the dark)
        whose_ = told and ent.get('code') == 'READER' and cur
        if whose_ and CT.verdict(cur, CT.book_of(m, b['hid'], True)) is None:  # our reader has been put right (or taken off) since: nothing is wrong with the picture any more
            unlist(key); s.pop('lh', None); state[iid] = s; logging.info(f"   🖼️ '{b['title']}': the cover names the book's reader now - it stays"); continue
        if whose_:  # F1260: a square cover stays until there is another square one; a book cover ('Master of the Senate') gives way to one without the reader
            bad = lambda d: md5_1032(d) in no or d == cur or (not 0.9 <= cover_ratio774(d) <= 1.1 or same_picture763(d, cur) or look_alike776(d, cur) if 0.9 <= cover_ratio774(cur) <= 1.1 else (image_size742(d) or (0, 0))[1] < min(0.7 * cs[1], 1000))
        theirs_ = []; gate_ = CT.gate(m, (A.HC_CACHE.get(key) or {}).get('id'), lambda d: False, audio=True, strict=False, readers=theirs_); bad0_ = bad; bad = lambda d: bad0_(d) or gate_(d) or soft_ and not CT.shows(d, m)  # F1181
        try:
            ok, stay_ = cover_is_right1260(key, m, b, why) if whose_ else (True, False)
            if stay_ or not ok:
                data, src = None, ''
                if stay_: logging.info(f"   🖼️ '{b['title']}': the cover stays, Audible's recording by its reader is as long as ours - the book's reader is probably wrong ({why})")
            elif not wrong and s.get('v') in ('portrait', 'white bars', 'white borders', 'side bars'):
                data, ok = square_cover896(b, cur, no, gate_); src = 'Apple (audiobook)'
                if not data and ok and s['v'] == 'white borders': data, src, ok = find_cover853(b, it.get('path'), twins, bad, bars=False)
                if not data and ok and s['v'] == 'portrait' and cs[0] < SMALL1171 and small_portrait1171(cur, d_ := twin_cover853(b, it.get('path'), twins)) and md5_1032(d_) not in no: data, src = d_, 'the e-book of the same work'  # F1171
                if not data and ok and s['v'] not in ('portrait', 'side bars'): data, src = dark_bars896(cur), 'the same picture with dark bars'
            else:
                data, src, ok = find_cover853(b, it.get('path'), twins, bad, bars=wrong and (ent or {}).get('code') != 'READER' and not told)  # F1032: 'READER' = the book is right, only the reader is another's: no other reader's cover for it
                if not data and ok and theirs_ and wrong and not told and (ent or {}).get('code') != 'READER': data, src = min(theirs_, key=lambda d: not 0.9 <= cover_ratio774(d) <= 1.1), OTHER1032  # F1260: better than no cover, a default picture or another book's
                if not data and ok and not wrong and cur and s.get('v') != 'another reader': data, src = dark_bars896(cur), 'the same picture with dark bars'  # tiny and on white bars
        except Exception as e: logging.warning(f"   🖼️ '{b['title']}': cover search failed ({type(e).__name__}: {e})"); s['q'] = int(now); continue
        if data:
            logging.info(f"   🖼️ '{b['title']}': cover {why} -> {src}{' (DRY_RUN)' if dry else ''}")
            if not set_cover_bytes750(iid, key, b['title'], data, COVER_SOURCE853, has): s['q'] = int(now); continue
            st['set'] = st.get('set', 0) + 1; A.stats['cover_added'] += 1
            if dry: continue
            tok = str(A.COVER_STATE.get(iid) or '')
            with A.IO_LOCK:
                A.COVERS_SET.add(iid); A.OUR_WRITTEN.add(key)  # cover.png -> cover.jpg is no 'manual update' in the next run
                if (s.get('v') in ('white bars', 'side bars', 'default picture') or told) and b['aud'] and tok != A.cover_token(m['asin']):  # '@small' / a plain ASIN: Audible's own (white) picture came again and again
                    tok = A.COVER_STATE[iid] = A.cover_token(m['asin']); A.rw_json(A.COVER_STATE_FILE, A.COVER_STATE)
                if s.get('v') == 'broken' and A.COVER_STATE.pop(iid, None): A.rw_json(A.COVER_STATE_FILE, A.COVER_STATE)  # Audible's comes again when the book is next processed
            if key in listed: unlist(key)
            # a portrait (Apple Books, Open Library) or tiny picture is only the second best: the square one is looked for again after 7, 30, 90 days
            v_ = cover_verdict896(data); v_ = 'another reader' if src == OTHER1032 else v_ if v_ in ('portrait', 'tiny', 'side bars') else ''  # F1032: that one too
            no = [x for x in dict.fromkeys([*no, *([md5_1032(cur)] if ent and cur else [])]) if x != md5_1032(data)][-6:]
            state[iid] = {'h': __import__('hashlib').md5(data).hexdigest()[:16], 'v': v_, 'w': 2, 'tb': 1, 'cp': 2, 'ts': int(now), **({'no': no} if no else {}), **({'t': int(now), 'n': 1} if v_ else {}), **({'a': tok} if (s.get('v') in ('white bars', 'side bars', 'default picture') or v_ == 'another reader') and tok else {})}
        elif not ok:  # again in the next run; q0: since when Audible has been silent for this book (F1070)
            s['q'] = int(now); st['no answer'] = st.get('no answer', 0) + 1
            if b.get('mute'): s.setdefault('q0', int(now))
            else: s.pop('q0', None)
        else:
            s.pop('q', None); s.pop('q0', None); s.update(t=int(now), n=int(s.get('n') or 0) + 1); none_.append(f"{b['title']} ({why})")
        if not dry: A.rw_json(path_, state)
        if not dry and _HEARD1070 != n_heard: A.rw_json(heard_, _HEARD1070); n_heard = dict(_HEARD1070)
    if none_: st['not found'] = len(none_); logging.info(f"   🖼️ No better cover found, searched again later: {'; '.join(none_)}")
    if not dry:
        if not only:
            live = {i_['id'] for _, i_ in rows}
            for k_ in [k_ for k_ in state if k_ not in live and now - (state[k_] or {}).get('ts', 0) > 30 * 86400]: state.pop(k_)
        A.rw_json(path_, state)
    _ACSTATE1174.clear(); _ACSTATE1174.update(state)
    CT.save(dry)
    if st or look: logging.info(f"🖼️ Audiobook covers: {look} looked at{', ' + ', '.join(f'{k_} {v_}' for k_, v_ in st.items()) if st else ''}")
    return st


# F748 (continuous review 2026-12-21: audiobook series 'Harry Potter (Full-Cast Edition)', 'Harry Potter (Narrated by Stephen Fry)', 'Harry
# Potter - Gesprochen von Rufus Beck' keep the RECORDINGS apart in the audiobook library): an e-book takes the series name without the
# recording label
RE_REC_LABEL748 = re.compile(r'(?i)\s*(?:\((?=[^)]*\b(?:narrat\w*|full[- ]cast|read by|gelesen|gesprochen|sprecher|dramati[sz]\w*|unabridged|'
                             r'ungekürzt|hörspiel|audio)\b)[^)]*\)|\s[-–]\s+(?:gesprochen|gelesen|read|narrated)\b.*)$')


def ebook_series_name748(name):
    n = RE_REC_LABEL748.sub('', str(name or '')).strip()
    return n or str(name or '')


# F751 (user 2026-12-21: 'bei den filtern sprachen ... da sollte es nur English und German geben'): the language field reads exactly
# 'English' or 'German' like the audiobook library ('en', 'eng', 'EN-US', 'en-GB', 'deu', 'de-DE' ...). A value that is neither (e.g. 'ar-SA',
# 'nl', 'pol', 'und', 'Ελληνικά' from the file - every one of 35 checked e-books was English or German text) is decided by the book's TEXT.
_LANG751 = {}
SW751 = {'English': 'the and of to was that it his he with you not for', 'German': 'der die und das nicht ist sie ich mit sich ein zu',
         'Spanish': 'el la que los las por con una para', 'French': 'le les et des une est pas que dans', 'Dutch': 'het een van niet zijn dat ik je',
         'Portuguese': 'não que uma com para os as do da', 'Polish': 'nie się jest że na do to jak', 'Swedish': 'och att det är inte som på för'}
SW751 = {k: set(v.split()) for k, v in SW751.items()}


def text_language751(iid):
    """The language of the e-book's text (stop words of 60k characters) -> 'English' / 'German' / other name, or '' (no EPUB / unclear)."""
    if iid in _LANG751: return _LANG751[iid]
    if _QUIET1565['on']: return ''  # not noted: a step that may ask still does
    import io, zipfile
    out = ''
    try:
        r = A.abs_session.get(f"{A.ABS_URL}/api/items/{iid}/ebook", timeout=180)
        if r.status_code == 200 and r.content[:2] == b'PK':
            z = zipfile.ZipFile(io.BytesIO(r.content)); txt = ''
            for n in sorted(z.namelist(), key=lambda n: -z.getinfo(n).file_size):
                if n.lower().endswith(('.html', '.xhtml', '.htm')): txt += re.sub(r'<[^>]+>', ' ', z.read(n).decode('utf-8', 'replace'))
                if len(txt) > 60000: break
            w = re.findall(r'[a-zäöüßéèàçñãõąęłńśźżå]+', txt.lower())
            sc = {k: sum(1 for x in w if x in s) for k, s in SW751.items()}
            top = max(sc, key=sc.get)
            if w and sc[top] >= 0.08 * len(w) and sc[top] >= 2 * max([v for k, v in sc.items() if k != top] or [0]): out = top
    except Exception: out = ''
    _LANG751[iid] = out
    return out


def language_doubt794(lang, title, desc):
    """F794 (full check 2026-12-21: 'The Burning Bridge' and 'His Dark Materials' stood as German, their text is English; 'Eragon II - Der
    Auftrag des Ältesten' as English): the description's clear language, or the title's when there is no text, is not the field's."""
    d_ = A.text_language(A._plain_text(A.strip_rating_block(desc or '')))
    if d_: return d_ in ('English', 'German') and d_ != lang
    w_ = set(re.findall(r'[a-zäöüß]+', str(title or '').lower())); de_, en_ = len(w_ & A._DE_TITLE_WORDS680 - {'die', 'an', 'in'}), len(w_ & A._EN_TITLE_WORDS680 - {'die', 'an', 'in', 'a'})
    return (de_ > 0 and not en_ and lang == 'English') or (en_ > 0 and not de_ and lang == 'German')


def language751(lang, iid, title='', desc=''):
    """-> 'English' / 'German' for the field, or None (leave it)."""
    m_ = A.map_language(lang) if lang else None
    if m_ in ('English', 'German') and iid and language_doubt794(m_, title, desc) and (t_ := text_language751(iid)) in ('English', 'German'):
        return t_ if t_ != lang else None  # F794: in doubt the book's text decides
    if m_ in ('English', 'German'): return m_ if lang != m_ else None
    t_ = text_language751(iid) if iid else ''
    # the text decides; a real other language keeps its English name ('Spanish'), never a code
    if t_: return t_ if t_ != lang else None
    return None  # no readable text: an unclear code stays (never guessed from a possibly wrong code)


# F752 (continuous review 2026-12-21, field scan of 4,845 e-books): 231 e-books carried the audiobook genre "Children's Audiobooks" (from
# the twin), 32 junk genres ('Fiction', 'General', 'sf_fantasy', 'Pern (Imaginary place) - Fiction', 'Fiction / Science Fiction / ...',
# 'Literature & Fiction|Science Fiction & Fantasy'); 25 descriptions spoke of the audiobook. An e-book's genres are cleaned (the audio word
# off, junk out), and a sentence about the recording leaves the description text.
RE_GENRE_JUNK752 = re.compile(r'(?i)^(?:kindle|unread|to-read|e-?books?|general|fiction|non-?fiction|adult|audiobooks?|literature|novels?|'
                              r'book|books|fantasy fiction|star wars\b.*|\w+_\w+)$|[;|/]|\s-\s|--|\((?:imaginary|fictitious)|\b(?:fiction|literature);')
RE_REC_SENTENCE752 = re.compile(r'(?i)[^.!?<>]*\b(?:audiobooks?|audio book|narrated by|read by|performed by|listening|unabridged|'
                                r'hörbuch|gelesen von|ungekürzt)\b[^.!?<>]*[.!?]?')


# F1373: the book trade's subject codes (BISAC) a publisher writes into the file: only the parts that are sure; 'FIC000000' and 'JUV000000' say nothing
_BISAC1373 = {'SCI': 'Science', 'HIS': 'History', 'BIO': 'Biographies & Memoirs', 'PHI': 'Philosophy', 'PSY': 'Psychology', 'MAT': 'Mathematics', 'FIC009': 'Fantasy', 'FIC014': 'Historical Fiction', 'FIC015': 'Horror',
              'FIC019': 'Literary Fiction', 'FIC022': 'Mystery', 'FIC027': 'Romance', 'FIC028': 'Science Fiction', 'FIC031': 'Thriller', 'SCI004': 'Astronomy', 'SCI015': 'Cosmology', 'SCI055': 'Physics'}


def bisac1373(g):
    """F1373 ('The Cosmic Landscape': 'SCI015000' was cleared as junk, the book had no genre): -> the genres of a subject code, [] when it names none, None when it is no code."""
    m = re.fullmatch(r'([A-Z]{3})(\d{3})\d{3}', str(g or '').strip())
    return [x for x in (_BISAC1373.get(m[1]), _BISAC1373.get(m[1] + m[2])) if x] if m else None


def codes_here1373(genres, lid):
    """Review of F1373: a subject code of the other kind says nothing here - 'HIS027110' on a novel in the fiction library ('History' may stand there since F756, but a code beside 'FIC014000' would put it on every
    historical novel), 'FIC...' in the non-fiction library."""
    fic, nf = A.library_fiction756(lid), A.library_nonfiction1103(lid)
    return [g for g in genres or [] if bisac1373(g) is None or not (nf if str(g).strip().startswith('FIC') else fic)]


def ebook_genres752(genres, fallback=()):
    """User 2026-12-21 ('die Genres bei den E-Books ... so verarbeitet wie bei den Audiobooks, nur Sinnvolles, keine Dopplungen'): the
    e-book's genres in the audiobook library's vocabulary - every name in its canonical spelling (canonical_genre: 'Sci-Fi' -> 'Science
    Fiction', 'GameLit' -> 'LitRPG', 'Thrillers' -> 'Thriller'), only names the library knows (Audible genres + synonym table), the audio
    word off ("Children's Audiobooks" -> "Children's"), junk out, one entry per genre, at most GENRE_MAX. fallback: the twin's / Hardcover's
    genres when nothing usable is left."""
    from abs_series import canonical_genre as cg_, genre_key as gk_
    # user 2026-12-21 ('weit weg von meiner audio library'): ONLY the genres the audiobook library uses (not every Audible category ever seen)
    known = set(_AUDIO_GENRES752) or A.known_genre_keys()
    out, keys = [], set()
    codes_ = [bisac1373(x) for x in genres or []]
    for g in [y for x, b_ in zip(genres or [], codes_) for y in ([x] if b_ is None else b_)] + ['\x00'] + list(fallback or []):
        if g == '\x00':
            if out: break
            continue
        g0 = str(g or '').strip()
        if not g0 or RE_GENRE_JUNK752.search(g0): continue
        g1 = re.sub(r"(?i)\s*\baudio\s*books?\b|\s*\bhörbücher\b|\s*\bhörbuch\b", '', g0).strip(' -&,')
        pick = None
        for cand in ([g1, g0] if g1 != g0 else [g0]):
            c_ = cg_(cand) if cand else None
            # F755: our own e-book form ("Children's Books" of "Children's Audiobooks") counts as the audiobook genre it came from (it was dropped
            # by the next pass and re-added by the twin: a write ping-pong, and lost on books without a twin)
            if c_ and (gk_(c_) in known or gk_(re.sub(r'(?i)\bbooks\b', 'Audiobooks', c_)) in known) and not RE_GENRE_JUNK752.search(c_):
                pick = re.sub(r'(?i)\baudio\s*books?\b|\bhörbücher\b', 'Books', _AUDIO_GENRE_NAMES755.get(gk_(c_), c_)); break  # "Children's Audiobooks" -> "Children's Books"; F755: the audiobook library's spelling
        if pick and gk_(pick) not in keys: out.append(pick); keys.add(gk_(pick))
    from abs_series import kids_litrpg845
    out = kids_litrpg845(out)  # F845
    return out[:A.GENRE_MAX] if A.GENRE_MAX else out


def ebook_description752(desc):
    """The description without sentences about the recording (the rating block untouched) -> new text or None."""
    d = str(desc or '')
    if not RE_AUDIO_TEXT.search(A.strip_rating_block(d)): return None
    text = A.RB.without(d)  # F1623: the text may stand in front of the block
    t2 = re.sub(r'\s{2,}', ' ', RE_REC_SENTENCE752.sub('', text)).strip()
    if len(re.sub(r'<[^>]+>', '', t2)) < 60: return None  # nothing real left: keep it
    return A.RB.join(t2, (A.RB.cut(d) or ('', ''))[1], A.RB.side(d)) if t2 != text else None


# F752 tags (user 2026-12-21 'das gleiche gilt für Tags'): the e-books had no tags at all. Like the audiobooks: theme tags ('Dragons',
# 'Time Travel') from the audiobook twin (never its 'Audible x+' / 'Full Cast' - the recording's), else Hardcover's voted themes; the
# 'Hardcover 4.0+ / 4.2+ / 4.4+' level from the e-book's own Hardcover line (50+ ratings, highest level only); lock_* tags stay.
RE_HC_LINE752 = re.compile(r'Hardcover \((\d+)\):(?:<br\s*/?>|\s)*(?:<a\b[^>]*>[^<]*</a>|\S*)\s*\S*\s*([\d.]+) / 5 - (?:Rating|Bewertung)')


def ebook_tags752(cur, twin_tags, desc, hc_votes=None, genres=()):
    from abs_series import HC_RATING_TAGS, tiein_litrpg823
    keep = [t for t in cur or [] if isinstance(t, str) and t.startswith('lock_')]
    if twin_tags is not None:
        themes = [t for t in twin_tags if isinstance(t, str) and not t.startswith('lock_') and not re.match(r'(?i)^(audible|hardcover)\s+\d', t)
                  and t != 'Full Cast']
    else:
        themes = A.hc_fill_theme_tags([], hc_votes) if hc_votes else []
    themes = [t for t in themes if not tiein_litrpg823(t, genres)]
    h_ = RE_HC_LINE752.search(str(desc or ''))
    best = max((l for l in HC_RATING_TAGS if h_ and int(h_.group(1)) >= 50 and float(h_.group(2)) >= l), default=None)
    return list(dict.fromkeys(keep + themes + ([f'Hardcover {best}+'] if best else [])))


_SER_GENRES761 = {}  # series key -> [genres of each volume] (audiobooks first, e-books where no audiobook has the series), filled by run_task


def series_genres761(series, vols=None):
    """F761 (355 e-books without a genre, 319 of them volumes without an audiobook): the genres the other volumes of the book's series share
    (60 %+ of the volumes that have genres), the most common first - like the audiobook library fills a volume from its series."""
    from collections import Counter
    for n in series or []:
        vs = [v for v in (_SER_GENRES761 if vols is None else vols).get(series_key732(n)) or [] if v]
        if not vs: continue
        c = Counter(g for v in vs for g in dict.fromkeys(v))
        out = [g for g, k in c.most_common() if k >= 0.6 * len(vs)]
        if out: return out[:A.GENRE_MAX] if A.GENRE_MAX else out
    return []


RE_SUB_AD854 = re.compile(r"(?i)a kaplan\b.*\bclassic|an? complete (?:[\w'-]+ ){0,4}series|the (?:definitive|complete) audio collection|the complete manga collection")


def folder_title854(it):
    """The title part of the import chain's folder name ('04 - The Gods of War {Paul Blake}')."""
    f = re.sub(r'\s*\{[^{}]*\}\s*$', '', str(it.get('path') or it.get('relPath') or '').rstrip('/').split('/')[-1])
    return re.sub(r'^\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?\s+-\s+', '', f).strip()


def label_title854(t, ser, authors, ft):
    """F854 (new imports 2026-12-22, the user found bad titles again): the import's file title stands as the title - 'Conn Iggulden - Emperor - 4 The
    Gods of War' (its e-book twin took it over), 'Arcane Kingdom Online: The Chosen: LitRPG Adventure Series, Book 1', 'Nordwärts: Die Phileasson
    Saga Band 1 - Roman (Die Phileasson-Saga)'. -> the title of its own or None. Author, series and number in front go only when the rest IS the
    title of the folder; a label behind only with the word series / saga or the own series name, and the own number."""
    Q = __import__('abs_series'); k_ = lambda x: re.sub(r'[\W_]+', '', re.sub(r'^(?:the|a|an|der|die|das)\s+', '', fold(x))); t0 = t
    names = {series_key732(x['name']) for x in ser} - {''}; nums = {num(x.get('sequence')) for x in ser} - {''}
    if m := re.match(r'^(.{2,}?)\s*:\s+([^:]+?),?\s+(?:book|band|buch|teil|volume|vol\.?)\s+#?0*(\d+(?:\.\d+)?)\b[^:]*$', t, re.I):
        own_ = series_key732(m.group(2)) in names
        if m.group(3) in nums and Q._real_title810(m.group(1)) and series_key732(m.group(1)) not in names and (own_ or re.search(r'(?i)\b(?:series|saga|reihe)$', m.group(2))): t = m.group(1).strip()
    f_ = k_(ft)
    if len(f_) > 3 and f_ != k_(t):
        parts = [x.strip() for x in re.split(r'\s+[-–—]\s+|:\s+', t)]
        for i in range(1, len(parts)):
            head, rest = parts[:i], re.split(r'\s+[-–—]\s+|:\s+', t, maxsplit=i)[-1].strip(); rest = m.group(1) if (m := re.match(r'^0*\d{1,3}\s+([^\W\d_].+)$', rest)) and k_(rest) != f_ else rest
            if k_(rest) == f_ and Q._real_title810(rest) and not Q.RE_LOOSE852.match(rest) and all(series_key732(h) in names or k_(h) in {k_(a) for a in authors} or re.fullmatch(r'\d{1,3}', h) for h in head) \
                    and not any(Q._ser_key810(h) in Q._KEEP852 for h in head) and not (len(head) == 1 and k_(head[0]) in {k_(a) for a in authors}):  # 'Anne Frank: The Diary of a Young Girl'
                t = rest; break
        if len(parts) == 2 and k_(parts[0]) == f_ and series_key732(parts[1]) in names and series_key732(parts[0]) not in names and Q._real_title810(parts[0]): t = parts[0]  # 'Into the Labyrinth: Mage Errant' #1
    return t if t != t0 else None


def own_titles852(pairs, st, dry):
    """F852 (reference check 2026-12-22: 9 audiobooks and 7 e-books 'Die Phileasson-Saga - Totenmeer', 'Legend of the Arch Magus: Havoc'): the
    own series name in front of the title goes in the whole stock, not only when a book is checked again. With a dash: the rule for new books
    (abs_series.own_title810). With a colon: e-books only, and only a prefix that is the series name and stands on two or more volumes of it
    with a title of their own behind it, or two or more volumes do without it (a lone 'Dune: House Atreides' can be the real title; a franchise name stays)."""
    Q = __import__('abs_series'); rows = []
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}; ser = [{'name': n, 'sequence': q} for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)) if n]
        if ser or RE_SUB_AD854.fullmatch(str(m.get('subtitle') or '').strip()): rows.append((l_, it, m, ser))
    def colon_(m, ser):
        h_, sep, r_ = str(m.get('title') or '').partition(':'); h_, r_ = h_.strip(), r_.strip()
        if not sep or not Q._real_title810(r_) or Q.franchise_series692(h_) or re.search(r'(?i)\b(?:book|band|buch|teil|volume|vol|part|folge|episode)\b\.?\s*[#\d]', r_): return None
        k_ = series_key732(h_)
        if A.own_prefix_title574(m.get('title'), ser) != r_: return None  # the audiobooks' own rule for the same titles: "Publisher's Pack 2", 'Books 1-3', 'Term 1', a tagline are no title
        return (k_, r_) if k_ and any(series_key732(s_['name']) == k_ for s_ in ser) and Q._ser_key810(h_) not in Q._KEEP852 | Q._FRANCH810 else None
    def want_(l_, it, m, ser):
        t = str(m.get('title') or ''); c_ = colon_(m, ser) if l_ not in A.LIBRARY_IDS else None
        t_ = x_ if isinstance(x_ := title_tail790(t, m.get('language')), str) else t  # 'Die Chroniken von Azuhr – Der träumende Krieger: Roman'
        lt_ = label_title854(t_, ser, author_list732(m.get('authorName')), folder_title854(it)); t_ = lt_ or t_  # F854
        # Audible's title as in the per-book step: what it calls the book is not cut there, so not here
        aud_ = (((A.RESULTS.get(f"{l_}_{it['id']}") or {}).get('compare') or {}).get('Titel') or [])[1:2] if l_ in A.LIBRARY_IDS else []
        new = Q.own_title810(t_, ser, None, aud_[0] if aud_ else None) or lt_
        if l_ in A.LIBRARY_IDS and not new and aud_:  # F1790: 'The Dragon's Blade, Vol. 1' + 'The Reborn King' - the title is the series' name
            hc_ = (((A.RESULTS.get(f"{l_}_{it['id']}") or {}).get('compare') or {}).get('Titel') or [])[2:3]
            # Audible's own subtitle is kept with its facts ('Veiled Intentions, Volume 2': the book has none, Hardcover was not found) - of this very product only
            f1790_ = (A.SOURCE_STATE.get(f"{l_}_{it['id']}") or {}).get('aud') or {}; f1790_ = f1790_ if f1790_.get('asin') and f1790_['asin'] == m.get('asin') else {}
            new = next((x_ for s_ in (f1790_.get('subtitle_raw'), m.get('subtitle')) if (x_ := Q.bare_title1790(t_, ser, f1790_.get('title_raw') or aud_[0], folder_title854(it), s_, hc_[0] if hc_ else None))), None)
        # 'The Romanovs: The Final Chapter' beside 'Peter the Great', 'Nicholas and Alexandra': in non-fiction the words in front of the colon are the title itself, only two volumes that carry them make them a label
        return c_[1] if not new and c_ and len((pre_ if A.library_nonfiction1103(l_) else n_).get((l_, c_[0])) or ()) >= 2 else new
    n_, pre_, au_ = {}, {}, None
    for l_, it, m, ser in rows:
        if l_ not in A.LIBRARY_IDS and (c_ := colon_(m, ser)):
            for x_ in (n_, pre_): x_.setdefault((l_, c_[0]), set()).add(fold(c_[1]))
    # review: once the prefix is gone from the other volumes, a new one ('Guild Mage: ...' #8) stands alone with it - two or more volumes without the series name are the same proof
    for l_, it, m, ser in rows:
        for x in ser if l_ not in A.LIBRARY_IDS else ():
            if (k_ := series_key732(x['name'])) and k_ not in series_key732(m.get('title')): n_.setdefault((l_, k_), set()).add(fold(m.get('title')))
    plan_ = {(l_, it['id']): x for l_, it, m, ser in rows if (x := want_(l_, it, m, ser))}; used_ = {}
    for l_, it, m, ser in rows:  # title -> the volumes of a series that (would) carry it, per library; the same volume twice is one
        for x in ser: used_.setdefault((l_, series_key732(x['name']), fold(plan_.get((l_, it['id'])) or m.get('title'))), set()).add(num(x.get('sequence')))
    who_ = lambda m: (fold(m.get('title')), surname((author_list732(m.get('authorName')) or [''])[0]))
    for l_, it, m, ser in sorted(rows, key=lambda r: r[0] not in A.LIBRARY_IDS):  # the audiobooks first: their titles after the pass count for the e-books
        t = str(m.get('title') or ''); new = plan_.get((l_, it['id']))
        if new and any(len(used_[(l_, series_key732(x['name']), fold(new))]) > 1 for x in ser): new = None  # 'Neon Genesis Evangelion: ANIMA, Vol. 2' ... 'Vol. 5' would all be 'Neon Genesis Evangelion'
        if new and l_ not in A.LIBRARY_IDS:  # the audiobook keeps this title (your lock, your own value): twin_step would write it back in every run
            if au_ is None: au_ = {who_(x) for a_, _, x, _ in rows if a_ in A.LIBRARY_IDS}
            if who_(m) in au_: new = None
        ad_ = bool(RE_SUB_AD854.fullmatch(str(m.get('subtitle') or '').strip()))
        if not new and not ad_: continue
        new = new or t; key = f"{l_}_{it['id']}"
        man_ = A.MANUAL_FIELDS.get(key) or {}
        if new == t and not ad_ or 'title' in man_ and new != t: continue
        f_ = full(it['id']); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
        if em.get('title') != t or {'lock_all', 'lock_title', 'lock_metadata'} & tags: continue
        up = {'title': new} if new != t else {}; A.CARRY1398[key] = len((pre_.get((l_, c_[0])) or set()) - {fold(c_[1])}) if l_ not in A.LIBRARY_IDS and (c_ := colon_(m, ser)) else 0
        if (new != t and fold(Q.vol_cut1790(em.get('subtitle'))) == fold(new) or RE_SUB_AD854.fullmatch(str(em.get('subtitle') or '').strip()) or fold(em.get('subtitle') or '') in ('roman', 'thriller', 'novel', 'a novel', 'kriminalroman', 'psychothriller')) and 'lock_subtitle' not in tags and 'subtitle' not in man_: up['subtitle'] = ''
        if not up: continue
        if dry and not A.DRY_RUN or A.abs_update(it['id'], key, t, up, em, 'own_title852'):
            m['title'] = new; m['subtitle'] = up.get('subtitle', m.get('subtitle')); st['own_title'] = st.get('own_title', 0) + 1; logging.info(f"   📚 '{t}': title -> '{new}' (series / author / label is no part of it)" if new != t else f"   📚 '{t}': subtitle '{em.get('subtitle') if A.DRY_RUN else ''}' removed (advertising)")


def author_plan856(rows):
    """F856 (new imports 2026-12-22): one author list per series and one spelling per person. rows [(lib, id, author list, series names, folder's author,
    e-book?)] -> {(lib, id): new list}. ORDER ('Tracy Hickman, Margaret Weis' on 2 of 4 Dragonlance Chronicles): the order most volumes with the SAME
    authors carry, when it leads with the folder's author (then main_author_first leaves it alone, F659) or, for e-books, is three times as frequent; a tie
    goes to the folder's author. SPELLING ('Michael John Sisa' in the folder of 'Michael Sisa', 'Richard Feynman' beside 'Richard P. Feynman'): the folder
    author's own form when another book carries it and only a middle name differs. Nobody is added or removed.
    F918 ('Valor', Legend of the Arch Magus #3, 2026-12-23: 'M Sisa', the 21 other volumes 'Michael Sisa'): a first name of initials only becomes the full form when exactly
    one author of the stock with this surname and these initials shares a series with him and stands on more books OF THAT SERIES (review: he may sign one series with initials and
    others in full). 'J.N. Chaney' has no full form in his series. An audiobook only takes its folder's form: Audible's would come back in the next run."""
    from collections import Counter
    out = {}; cnt = Counter(a for r in rows for a in r[2]); parts = lambda a: re.findall(r"[^\W\d_]+", fold(a)); in918, by918 = {}, {}
    n918 = Counter((s_, a) for r in rows for s_ in {series_key732(x) for x in r[3]} - {''} for a in set(r[2]))
    for r in rows:
        for a in r[2]: in918.setdefault(a, set()).update({series_key732(s_) for s_ in r[3]} - {''})
    for a in cnt: by918.setdefault((parts(a) or [''])[-1], []).append(a)
    for l_, i_, au, ser, fo, eb, *_ in rows:
        f_ = parts(fo); new = []
        for a in au:  # F864: 'Robert Galbraith aka J.K. Rowling' - both sources name only the first. Only for a name that is known here (folder / other books); 'Aka' may be a real name
            b = re.sub(r'(?<=\w)[\s,]+\(?(?:aka|AKA|a\.k\.a\.|A\.K\.A\.)\s+\S.*$', '', a)
            if b != a and not (fold(b) == fold(fo) or cnt[b]): b = a
            if b not in new: new.append(b)
        next_au, au = au, list(new)
        for n, a in enumerate(au):
            w = parts(a)
            if len(w) > 1 and all(len(x) == 1 for x in w[:-1]):  # F918
                full_ = [x for x in by918[w[-1]] if len(p_ := parts(x)) > 1 and len(p_[0]) > 1 and ''.join(q[0] for q in p_[:-1]).startswith(''.join(w[:-1])) and (len(w) == 2 or len(w) == len(p_)) and in918[a] & in918[x]]
                if len(full_) == 1 and full_[0] not in new and (eb or fold(full_[0]) == fold(fo)) and all(n918[(s_, full_[0])] > n918[(s_, a)] for s_ in in918[a] & in918[full_[0]]): new[n] = full_[0]
                continue
            if fold(a) == fold(fo) or len(f_) < 2 or len(w) < 2 or (w[0], w[-1]) != (f_[0], f_[-1]) or len(w[0]) < 3 or min(len(w), len(f_)) != 2: continue
            c_ = [x for x in cnt if parts(x) == f_ and x not in au and cnt[x] >= cnt[a]]
            if c_: new[n] = max(c_, key=lambda x: cnt[x])
        if new != list(next_au): out[(l_, i_)] = new
    grp = {}
    for r in rows:
        au = out.get((r[0], r[1])) or list(r[2])
        if len(au) > 1:
            for s_ in r[3]: grp.setdefault((series_key732(s_), tuple(sorted(au))), []).append((r, tuple(au)))
    # F1375 ('Why Does E=MC² ...': Jeff Forshaw first, 'The Quantum Universe' and 'Black Holes' Brian Cox): a book without a series goes like the other books of the same authors - two others at least, all in
    # one order, and that leads with the folder's author
    alone_ = {}
    for r in rows:
        if len(r[2]) > 1: alone_.setdefault(tuple(sorted(r[2])), []).append(r)
    for v in alone_.values():
        for r in v:
            o_ = {tuple(x[2]) for x in v if (x[4], x[6:]) != (r[4], r[6:])}; n_ = {x[6:] for x in v if x[6:] != r[6:]}
            if not r[3] and (r[0], r[1]) not in out and len(n_) >= 2 and len(o_) == 1 and (b_ := next(iter(o_))) != tuple(r[2]) and parts(r[4]) and parts(b_[0]) == parts(r[4]): out[(r[0], r[1])] = list(b_)
    for (s_, _), v in grp.items():
        c_ = Counter(o for _, o in v)
        if not s_ or len(c_) < 2: continue
        for r, o in v:
            # an audiobook: spelled exactly like the folder, else folder_lead659 does not see him and Audible's first author comes back in the next run
            lead = lambda x: bool(parts(x[0])) and parts(x[0]) == parts(r[4]) and (r[5] or A.name_key(x[0]) == A.name_key(r[4])); best = max(c_, key=lambda x: (c_[x], lead(x)))
            if best == o or c_[best] < c_[o] or c_[best] == c_[o] and not lead(best): continue
            if lead(best) or r[5] and c_[best] >= 3 * c_[o]: out[(r[0], r[1])] = list(best)
    return out


LINKS_FILE1375 = 'author_links1375.json'  # {book: the order its authors were linked in again}


def loose1375(key, it, au, links, days=3):
    """F1375 (2026-12-24: 'Ace in the Hole', 'Why Does E=MC² and Why Should We Care?'; 105 of 665 books with co-authors): ABS sorts the authors by the time of their link, and a scan makes all links of a new book
    in the same millisecond - then the order ABS gives is chance: the full check of 15:35:17 read 'Brian Cox, Jeff Forshaw', the listing 16 seconds later the other way round, and every rule that looked at a
    good moment left the book alone. ABS does not say when it linked. So a book is linked again once (abs_author_order: one after the other) when we never wrote its authors and it is new, or our own run once
    read another order than the listing has now."""
    if len(au) < 2 or sorted(links.get(key) or ()) == sorted(au) or A.journal_last(key, 'authors'): return False
    c_ = author_list732(str((((A.RESULTS.get(key) or {}).get('compare') or {}).get('Autor') or [''])[0] or ''))
    return c_ != au and sorted(c_) == sorted(au) or time.time() * 1000 - (it.get('addedAt') or 0) < days * 86400000


def relink_repair1375(st):
    """F1375 review: the books whose authors were being linked again when a run was stopped, or whose co-authors ABS did not take: put back. The note (A.relink_note1375) holds the order before and after. Only a book that
    has the first authors of that order and no others is touched - anything else was changed since. Journaled when the change was not, or when the loss was."""
    for key, e in list((A.rw_json(os.path.join(A.SCRIPT_DIR, A.RELINK_FILE1375), track=False) or {}).items()):
        cur, new, age = e.get('cur') or [], e.get('new') or [], time.time() - (e.get('ts') or 0)
        if age < 600: continue  # another process (web UI) may be writing it right now
        try:
            now = [a.get('name') for a in full(e['id'])['media']['metadata'].get('authors') or [] if isinstance(a, dict)]
            if now and now == new[:len(now)] and new:
                if len(now) < len(new) and (n_ := A.link_authors1375(e['id'], new, len(now))) < len(new): logging.warning(f"   📚 '{e.get('t')}': the co-authors {new[n_:]} could not be linked again - next run"); continue
                lost = [str((x.get('name') if isinstance(x, dict) else x) or '') for x in (A.journal_last(key, 'authors') or {}).get('new') or []]; old = lost if len(lost) < len(new) and lost == new[:len(lost)] and lost else [] if lost == new else cur
                if old and old != new: A.journal_change(e['id'], key, e.get('t'), 'authors', [{'name': a} for a in old], [{'name': a} for a in new], 'author_relink1375')
                if len(now) < len(new): st['relinked1375'] = st.get('relinked1375', 0) + 1; logging.info(f"   📚 '{e.get('t')}': co-authors {new[len(now):]} linked again (the last run was stopped in between)")
        except Exception as x:
            logging.warning(f"   📚 '{e.get('t')}': authors not checked ({type(x).__name__}: {x})")
            if age < 30 * 86400: continue  # a book that is gone: the note goes after a month
        A.relink_note1375(key)


def folder_first1402(rows, loose, skip=()):
    """F1402 ('Why Does E=MC² and Why Should We Care?', folder 'Brian Cox', ABS: Jeff Forshaw first; two live runs left it alone): a loose book (loose1375: its order is chance) goes with the folder's author first, when he
    is one of its authors. F1375 only linked again what led with him already, and asked the other books of the two for ONE order - chance as well. The order that most FIRMLY linked volumes of its series with the same
    authors carry decides before the folder (a tie does not). rows as in author_plan856, skip: books whose order has another proof. -> {(lib, id): new list}"""
    from collections import Counter
    c_ = {}; ks = lambda r: [(s_, tuple(sorted(r[2]))) for s_ in {series_key732(x) for x in r[3]} - {''}]
    for r in rows:
        if len(r[2]) > 1 and (r[0], r[1]) not in loose:
            for k in ks(r): c_.setdefault(k, Counter())[tuple(r[2])] += 1
    out = {}
    for r in rows:
        k = (r[0], r[1])
        if k not in loose or k in skip or any(len(t := c_[s_].most_common(2)) == 1 or t[0][1] > t[1][1] for s_ in ks(r) if s_ in c_): continue
        n = next((n for n, a in enumerate(r[2]) if r[4] and A.name_key(a) == A.name_key(r[4])), 0)
        if n: out[k] = [r[2][n], *r[2][:n], *r[2][n + 1:]]
    return out


def author_pass856(pairs, st, dry):
    Q = __import__('abs_series'); rows, by, twins = [], {}, {}
    keys_ = lambda it, m, au: [k_ for k_ in (folder_key739(it.get('path')), (core_title(m.get('title')), frozenset(map(_name853, au)))) if k_]
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}; au = author_list732(m.get('authorName'))
        if not au: continue
        if l_ in A.LIBRARY_IDS:
            for k_ in keys_(it, m, au): twins.setdefault(k_, []).append(m)
        rel = str(it.get('relPath') or '').strip('/').split('/')
        rows.append((l_, it['id'], au, [n_ for n_, _ in A.split_series_name(m.get('seriesName'), lib_series_names732(l_))], rel[0] if len(rel) > 1 else '', l_ not in A.LIBRARY_IDS, core_title(m.get('title')))); by[(l_, it['id'])] = (it, m, au)
    plan_ = author_plan856(rows); A.journal_last('', 'authors')  # loads what you undid: abs_author_order only looks it up
    if not dry and not A.DRY_RUN: relink_repair1375(st)
    links_ = A.rw_json(os.path.join(A.SCRIPT_DIR, LINKS_FILE1375), track=False) or {}
    loose_ = {k_ for k_, (it, m, au) in by.items() if loose1375(f'{k_[0]}_{k_[1]}', it, au, links_)}
    lead_ = {(r[0], r[1]) for r in rows if r[4] and fold(r[2][0]) == fold(r[4])}
    first_ = folder_first1402(rows, loose_, {k_ for k_ in loose_ if f'{k_[0]}_{k_[1]}' in A.CO_AUTHORS889})  # F889: the title page's order
    left_ = lambda k_, why, log=logging.info: k_ in loose_ and log(f"   📚 '{by[k_][1].get('title')}': authors {by[k_][2]} not linked again (their order is ABS's chance): {why}")  # F1402: a loose book is never left alone in silence
    for k_ in sorted(loose_ - lead_ - set(first_) - set(plan_)): left_(k_, "the folder's author is none of them, or the series / title page has this order", logging.debug)
    for (l_, i_), new in sorted({**{k_: by[k_][2] for k_ in loose_ & lead_}, **first_, **plan_}.items(), key=lambda x: x[0][0] not in A.LIBRARY_IDS):  # the audiobooks first
        it, m, au = by[(l_, i_)]; key = f"{l_}_{i_}"; firm = (l_, i_) in loose_
        if new == au and not firm: continue
        if 'authors' in (A.MANUAL_FIELDS.get(key) or {}): left_((l_, i_), 'your own value', logging.debug); continue
        if l_ not in A.LIBRARY_IDS and (tw_ := next((twins[k_] for k_ in keys_(it, m, au) if k_ in twins), None)) and all(author_list732(x.get('authorName')) != new for x in tw_): left_((l_, i_), f"the audiobook has {tw_[0].get('authorName')!r}"); continue  # the audiobook keeps its list (lock, your own value, another folder): twin_step would copy it back in every run
        try:
            f_ = full(i_); em = f_['media']['metadata']; tags = Q.expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
            cur = [a.get('name') for a in em.get('authors') or [] if isinstance(a, dict)]
            if {'lock_all', 'lock_authors', 'lock_metadata'} & tags: left_((l_, i_), 'locked', logging.debug); continue
            if sorted(cur) != sorted(au) or cur != au and (f_.get('updatedAt') or 0) > (it.get('updatedAt') or f_.get('updatedAt') or 0): left_((l_, i_), f'changed since the listing was read ({cur})'); continue  # changed since the listing was read (by you in ABS?): the next run looks at what stands there then
            if cur != au: firm = True  # F1375: the listing and the book itself name two orders (it was left alone for that: 'Ace in the Hole')
            if sorted(cur) == sorted(new):
                ok = dry and not A.DRY_RUN or A.abs_author_order(i_, key, em.get('title'), cur, new, 'author_order856', **({'firm': True} if firm else {}))
                if not ok: left_((l_, i_), f'you undid {new}' if A.listing_value('authors', new) in A._UNDONE_VAL.get((key, 'authors'), ()) else f'{new} held back (brake, F1101) or not taken by ABS')
                if ok and firm and not dry and not A.DRY_RUN: links_[key] = list(new); A.rw_json(os.path.join(A.SCRIPT_DIR, LINKS_FILE1375), links_)  # at once: a stopped run does not write them all again
                if cur == new == au:
                    if ok: st['links1375'] = st.get('links1375', 0) + 1; logging.info(f"   📚 '{em.get('title')}': authors {new} linked again one after the other (the order stays, ABS had it by chance)")
                    continue
            else: ok = dry and not A.DRY_RUN or A.abs_update(i_, key, em.get('title'), {'authors': [{'name': a} for a in new]}, em, 'author_spelling856')
        except Exception as e: logging.warning(f"   📚 '{m.get('title')}': authors not written ({type(e).__name__}: {e}) - again next run"); continue
        if ok:
            m['authorName'] = ', '.join(new); st['authors856'] = st.get('authors856', 0) + 1; logging.info(f"   📚 '{em.get('title')}': authors {au} -> {new} (as on the other volumes / the author's folder)")


def litrpg_pass846(pairs, st, dry):
    """F846: 'LitRPG' on the books whose own title named it (A.litrpg_known846), and on the other half of an audiobook / e-book pair in the same
    folder. Books without any genre wait for the genre steps (a lone 'LitRPG' would keep them away)."""
    pairs = [(l_, it, (it.get('media') or {}).get('metadata') or {}) for l_, it in pairs if A.library_fiction756(l_)]
    known = {id(it) for l_, it, m in pairs if A.litrpg_known846(f"{l_}_{it['id']}", m.get('title'), m.get('subtitle'))}
    folders = {f_ for l_, it, m in pairs if id(it) in known and (f_ := folder_key739(it.get('path')))}
    for l_, it, m in pairs:
        g = m.get('genres') or []
        if not g or any(str(x).lower() == 'litrpg' for x in g) or id(it) not in known and folder_key739(it.get('path')) not in folders: continue
        key = f"{l_}_{it['id']}"
        if A.litrpg_refused846(key) or 'genres' in (A.MANUAL_FIELDS.get(key) or {}): continue  # your decision
        f_ = full(it['id']); em = f_['media']['metadata']; g = em.get('genres') or []
        tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
        if {'lock_all', 'lock_genres', 'lock_metadata'} & tags or not g or any(str(x).lower() == 'litrpg' for x in g): continue
        n_ = A.with_litrpg846(g)
        if dry and not A.DRY_RUN or A.abs_update(it['id'], key, em.get('title'), {'genres': n_}, em, 'litrpg846'):
            A._LITRPG846[key] = True; m['genres'] = n_; st['litrpg'] = st.get('litrpg', 0) + 1; logging.info(f"   📚 '{em.get('title')}': genre LitRPG (named by the book's own title)")


_BIO985 = {'biography', 'biographyautobiography', 'autobiography', 'memoir', 'memoirs', 'biographymemoir', 'autobiographymemoir'}


def votes_genres985(votes):
    """F985: Hardcover's votes with the e-book step's own thresholds (hc_genres / F666b: 3+ votes, 20 % of the top genre, 10+ votes in all), the spellings of one genre added up ('Sci-fi' 2 + 'Science
    Fiction' 1), and a main genre among them. Review: the first version took two votes, or one vote plus the author's other books - the user wants genres of Hardcover only with enough votes."""
    from collections import Counter
    from abs_series import canonical_genre as cg, genre_key as gk, MAIN_GENRES
    c, total = Counter(), 0
    for v in votes or []:
        try: t, n = re.sub(r'^\W+|\W+$', '', str(v[0])), int(v[1] or 0)
        except (TypeError, ValueError, IndexError): continue
        total += n
        if t and not RE_JUNK_GENRE.match(t): c['Biographies & Memoirs' if gk(t) in _BIO985 else cg(A.apply_genre_rules(A.de_genre_en(t)) or t) or t] += n
    if not c or total < A.HC_CONFIRM666B_TOTAL: return []
    out = [g for g, n in c.most_common() if n >= A.HC_CONFIRM666B_MIN and n >= A.HC_CONFIRM666B_SHARE * max(c.values())]
    return out if any(gk(g) in MAIN_GENRES | {'biographiesmemoirs', 'crimefiction'} for g in out) else []


_AUD1450 = {}  # F1450: run id -> {series key: [(audiobook key, number, authors)]} of the audiobook libraries


def audience_others1450(key, series, authors, own=()):
    """F1450: Audible's ladders of the other numbered volumes (audiobooks) of the book's series; series = [(name, number)]. The book step asks for a new audiobook, the e-book steps for an e-book. A volume's children's
    shelf the series step refuted (its mark, AUDIBLE_NAMED1451) does not count for a book without shelves of its own (own); one that has some is judged on what Audible says alone, as in audience_wrong1450 (review:
    'Unwholly' lost the genre in the book step only, because 'Unsouled' had). -> ([{volume: (ladders, by the same author?)} per series], [the ladders of other editions of this very volume])"""
    import abs_series as S
    if (idx := _AUD1450.get(A.RUN_ID)) is None:
        idx = {}
        try:
            for l_ in A.LIBRARY_IDS:
                for it in items(l_):
                    m = (it.get('media') or {}).get('metadata') or {}; au = {S.author_key(a) for a in author_list732(m.get('authorName'))}
                    for n, q in A.split_series_name(m.get('seriesName') or '', lib_series_names732(l_)):
                        if n and str(q or '').strip(): idx.setdefault(S.series_key(n), []).append((f"{l_}_{it['id']}", num(q), au, S.strict1450(n)))
        except Exception as e: idx = {}; logging.debug(f"   F1450: listing not readable ({type(e).__name__}: {e}) - no new proof in this run")  # kept: not asked again for each of 400 e-books
        _AUD1450.clear(); _AUD1450[A.RUN_ID] = idx
    mine = {S.author_key(a) for a in authors or [] if a}; groups, same = {}, []
    def lads(k_):
        L = A.GENRE_LADDERS.get(k_); L = (L.get('ladders') if isinstance(L, dict) else L) or []
        off = S.AUDIBLE_NAMED1451 and not any(S.shelves1450(own)[:3]) and A.GENRE_SERIES_DROPS.get(S.AUD1450_PREFIX + k_); return [l_ for l_ in L if not (off and l_ and S.GENRE_TOP.get(str(l_[0] or '').strip()) == "Children's Audiobooks")]
    for n, q in series or ():
        for k_, q_, au, n_ in idx.get(S.series_key(n), ()) if n and str(q or '').strip() else ():
            if k_ == key: continue
            if q_ == num(q): same += [lads(k_)] if mine & au else []
            elif mine & au or n_ == S.strict1450(n): groups.setdefault(S.series_key(n), {})[k_] = lads(k_), bool(mine & au)
    return list(groups.values()), same


def audience_now1450(key, own, series, authors, votes=None):
    """F1450 before anything is written: audience_judge1450 of one book. votes: the list or a function giving it (votes1167 reads the whole cache). No listing: no new proof,
    but the series task's mark holds while the shelves are the ones it judged."""
    import abs_series as S
    k, t, a, _ = S.shelves1450(own)
    if (k or t or a) and (not S.AUDIBLE_NAMED1451 or not k or not t and (k > 1 or not a)): return set()  # nothing to decide: the listing is not read
    try:
        groups, same = audience_others1450(key, series, authors, own); L = A.GENRE_LADDERS.get(key)
        if not _AUD1450.get(A.RUN_ID): return S.audience_marks1450(A.GENRE_SERIES_DROPS, key, own) if ((L.get('ladders') if isinstance(L, dict) else L) or []) == (own or []) else set()
        return S.audience_judge1450(own, groups, votes() if callable(votes) else votes, same)
    except Exception as e: logging.debug(f"   F1450: {key}: {type(e).__name__}: {e}"); return set()



RE_COLLECTION1461 = re.compile(r'(?i)\b(?:collections?|collected|library|classics|editions?|sammlung|bibliothek|gesamtausgabe|werke|works)\b')


def form_fill1460(key, m, lid, cur, ok):
    """F1460: a book with nothing but its form ('Light Novel') gets what most volumes of its series tell, else Hardcover's readers by their own thresholds (votes_genres985); the form stays. A volume with only a form counts
    for nothing, two others are needed. F1461 ('The Yoru Sumino Collection': eight novels that share only their author, 'Fantasy' on three of them; 'Ripping Someone Open Only Makes Them Bleed' is none): a series named
    after its author or called a collection holds separate books: only the genres a reader of this very book names, too. -> (genres, where from) or ([], '')"""
    import abs_series as S
    gk = S.genre_key; votes = (A.HC_CACHE.get(key) or {}).get('gva'); au = [n for a in author_list732(m.get('authorName')) for n in {fold(a), surname(a)} if len(n) >= 5]  # 'Sanderson Curiosities': the surname alone, too
    tell = lambda g: gk(g) not in S.FORMS1460 | S.PLACES1245 | S.AUDIENCE_GENRES | S.KIDS845 | S.GENERIC_GENRES; tells = lambda gs: any(map(tell, gs)); own = {gk(g) for g in cur}
    lead = lambda gs: sorted(gs, key=lambda g: g != next(filter(tell, gs)))  # what it tells stands first: 'Light Novel' is on every volume, 'Fantasy' perhaps on nine of ten
    def named():
        out = set()
        for v in votes or []:
            try: t, n = str(v[0]), int(v[1] or 0)
            except (TypeError, ValueError, IndexError): continue
            if n > 0: out |= {gk(t), gk(S.canonical_genre(A.apply_genre_rules(A.de_genre_en(t)) or t) or t)}
        return out
    for n, _ in sorted(A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid)), key=lambda x: not x[1]):
        k = series_key732(n); vs = [v for v in _SER_GENRES761.get(k) or () if v and not S.only_forms1460(v)]
        if len(vs) < 2: continue
        g = [x for x in ok(series_genres761([n], {k: vs})) if gk(x) not in S.FORMS1460 or gk(x) in own]
        if S.RE_PUB_COLLECTION659.match(n) or RE_COLLECTION1461.search(n) or any(f' {a} ' in f' {fold(n)} ' for a in au): n_ = named(); g = [x for x in g if gk(x) in n_ | own]
        if tells(g): return lead(g), 'of its series, the form stays'
    g = ok(votes_genres985(votes)); return (lead(g), "Hardcover's readers, the form stays") if tells(g) else ([], '')


def genre_pass985(books, dry, st):
    """F985 (2026-12-23: 21 e-books without a genre, 18 of them processed and emptied afterwards when ABS read the file again): every e-book of the stock in every run, from the listing, no request outside. An empty
    one: the audiobook of its folder, the other volumes of its series, Hardcover's stored votes. Two names of one genre become one (F983); what the series check took off the audiobook (F984) goes here too."""
    import abs_series as S
    md = lambda it: (it.get('media') or {}).get('metadata') or {}; done = 0; lone = {k[len(S.LONE984_PREFIX):]: set(v) for k, v in A.GENRE_SERIES_DROPS.items() if str(k).startswith(S.LONE984_PREFIX)}
    aud_ = S.KIDS845 | {'youngadult'}; gk_ = lambda gs: {S.genre_key(g) for g in gs or [] if isinstance(g, str)}; votes_ = None
    for lid, it in books:
        m, key = md(it), f"{lid}_{it['id']}"; cur = list(m.get('genres') or []); tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path')))); why = ''
        if tw and (core_title(md(tw[1]).get('title')) != core_title(m.get('title')) or lang_of(md(tw[1]).get('language')) != lang_of(m.get('language'))): tw = None
        if cur and not S.only_places1245(cur):
            off = lone.get(f"{tw[0]}_{tw[1]['id']}", set()) if tw else set()
            if tw and gk_(cur) & aud_:  # F1450: the mark of its audiobook. Not while that has the genre itself (you undid the removal): twin_pass1092 would bring it back in every run
                ak_ = f"{tw[0]}_{tw[1]['id']}"; am_ = S.audience_marks1450(A.GENRE_SERIES_DROPS, ak_, A.GENRE_LADDERS.get(ak_)); have_ = gk_(md(tw[1]).get('genres'))
                off = off | {g for g in am_ if not have_ & (S.KIDS845 if g == 'childrensaudiobooks' else {g})}
            elif gk_(cur) & aud_ and not _same_twin(m, {}, _AUDIO_BY750, {}, it.get('path'))[0] and not hc_twin834(key, m):
                # F1454: a volume without an audiobook, lent by the series or from its file. Not with an audiobook in another folder: the twin step gives it that one's genres
                votes_ = A.votes1167() if votes_ is None else votes_
                off = off | audience_now1450(key, [], A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid)), author_list732(m.get('authorName')), votes_.get(key))
            if 'childrensaudiobooks' in off: off = off | S.KIDS845  # the e-book's own name: "Children's Books"
            new = [S.canonical_genre(g) if S.genre_key(g) in S.RENAMED983 else g for g in cur if isinstance(g, str) and S.genre_key(g) not in off]
            new = [g for g in dict.fromkeys(new) if not (S.genre_key(g) in ('education', 'biographicalfiction') and A.genre_blocked756(g, lid))]; why = 'one name per genre / like its audiobook'
            if off & {'fantasy', 'historicalthriller', 'historicalmystery'} and not any(S.genre_key(g) == 'historicalfiction' for g in new) and any(S.genre_key(g) == 'historicalfiction' for g in md(tw[1]).get('genres') or []): new = ['Historical Fiction', *new]  # F1016
        else:
            drop = A.user_dropped(key, 'genres'); ok = lambda gs: [x for x in ebook_genres752(gs) if not A.genre_blocked756(x, lid) and S.genre_key(x) not in drop and x.lower() not in drop]
            tg = md(tw[1]).get('genres') if tw else None; new, why = ok(tg), 'of its audiobook'
            if not new and tg: continue  # a non-fiction book in the fiction library ('On Writing'): its genres may not stand here, nothing else is guessed
            if not new:  # two volumes or more with genres; the web version ('The Wandering Inn (Web)': one volume with genres) counts like the books after that
                ns_ = [n for n, _ in sorted(A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid)), key=lambda x: not x[1])]; ns_ += [w for n in ns_ if (w := RE_WEB861.sub('', n).strip()) and w != n]
                new, why = ok(series_genres761([n for n in ns_ if len(_SER_GENRES761.get(series_key732(n)) or ()) >= 2])), 'of its series'
            if not new and (j_ := A.journal_last(key, 'genres') or {}).get('source') == 'ebook_fields733' and not j_.get('new'):  # F1373: what the clean-up took off the file was a subject code
                new, why = ok([g for g in codes_here1373(j_.get('old'), lid) if bisac1373(g)]), "the file's subject code"
            if not new: new, why = ok(votes_genres985((A.HC_CACHE.get(key) or {}).get('gva'))), "Hardcover's readers"
            if not tw and why != "Hardcover's readers" and gk_(new) & aud_:  # F1454: lent now, taken off in the next run
                votes_ = A.votes1167() if votes_ is None else votes_; off = audience_now1450(key, [], A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid)), author_list732(m.get('authorName')), votes_.get(key))
                new = [g for g in new if S.genre_key(g) not in (off | S.KIDS845 if 'childrensaudiobooks' in off else off)] or new
        if S.only_forms1460(new) and not _same_twin(m, {}, _AUDIO_BY750, {}, it.get('path'))[0] and not hc_twin834(key, m):  # F1460; one with an audiobook follows that (twin_pass1092, its own series fill)
            drop = A.user_dropped(key, 'genres'); got, w_ = form_fill1460(key, m, lid, new, lambda gs: [x for x in ebook_genres752(gs) if not A.genre_blocked756(x, lid) and S.genre_key(x) not in drop and x.lower() not in drop])
            if gk_(got) & aud_:  # F1454, as above
                votes_ = A.votes1167() if votes_ is None else votes_; off = audience_now1450(key, [], A.split_series_name(m.get('seriesName') or '', lib_series_names732(lid)), author_list732(m.get('authorName')), votes_.get(key))
                got = [g for g in got if S.genre_key(g) not in (off | S.KIDS845 if 'childrensaudiobooks' in off else off)]
            if got: keep_ = [g for g in new if S.genre_key(g) not in gk_(got)]; new = [*(got[:max(1, A.GENRE_MAX - len(keep_))] if A.GENRE_MAX else got), *keep_]; why = w_
        new = S.places_last1245(new)
        if not new or new == cur or 'genres' in (A.MANUAL_FIELDS.get(key) or {}) or cur and A.yours981(key, 'genres', cur): continue
        f_ = full(it['id']); em = f_['media']['metadata']; tags = S.expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
        if {'lock_all', 'lock_genres', 'lock_metadata'} & tags or list(em.get('genres') or []) != cur: continue
        if dry and not A.DRY_RUN or A.abs_update(it['id'], key, em.get('title'), {'genres': new}, em, 'ebook_genres985'):
            m['genres'] = new; done += 1; logging.info(f"   📕 '{em.get('title')}': genres {cur} -> {new} ({why})")
    if done: st['genres985'] = done
    return done


_YEARJ847 = {}  # book key -> its year writes (load_year_journal, without the ones you undid), read at most once per run


def year_writes847(key):
    if not _YEARJ847:
        und_ = A._undone_ids(); _YEARJ847['_'] = []
        try: j_ = load_year_journal()
        except OSError: j_ = {}  # no journal yet
        for k_, v_ in j_.items(): _YEARJ847[k_] = [e for e in v_ if f"{e.get('run')}|{e.get('item')}|{e.get('field')}|{e.get('ts')}" not in und_]
    return _YEARJ847.get(key) or []


def before847(key, cur):
    """The year the book had before Hardcover raised it to cur (also when a move of the file wrote cur back later); a year put right that ABS read
    from the file again: the corrected one. Not the old value of a move (F803): that is only the file's year."""
    for e in reversed(year_writes847(key)):
        if e.get('source') == 'year_hc767' and str(e.get('new')) == cur: return e.get('old')
        if e.get('source') == 'year_series847' and str(e.get('old')) == cur: return e.get('new')
    return None


def series_years847(pairs, st, dry):
    """F847: the e-books whose year does not lie between their neighbour volumes (year_source.series_year847; stored Hardcover answers only, no
    requests). A proven year (Wikidata, your own, a lock) is never touched; light novels carry the original's or the translation's year: left alone."""
    ser_, by = {}, {}
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}; by[it['id']] = (l_, it, m)
        for n_, q_ in A.split_series_name(m.get('seriesName'), lib_series_names732(l_)):
            if re.fullmatch(r'\d+(\.\d+)?', str(q_ or '').strip()): ser_.setdefault((l_, series_key732(n_)), {}).setdefault(float(q_), []).append(it['id'])
    yr = lambda ids: min([int(y) for i in ids if str(y := by[i][2].get('publishedYear') or '').isdigit()] or [0])
    hits = {}
    for vols in ser_.values():
        ks = sorted(vols)
        for a, b, c in zip(ks, ks[1:], ks[2:]):
            for i in vols[b]:
                l_, it, m = by[i]; key = f"{l_}_{i}"; h = A.HC_CACHE.get(key) or {}; cur = str(m.get('publishedYear') or '')
                if A.is_light_novel(m.get('genres') or []) or not cur: continue
                bf = before847(key, cur) if b == int(b) else None  # a novella ('2.5') often comes out after the next volume
                if r := A.YS.series_year847(cur, yr(vols[a]), yr(vols[c]), h.get('y'), h.get('ey'), bf): hits.setdefault(i, set()).add(r)
    for i, (l_, it, m) in by.items():  # F848: without a neighbour as witness only a clear majority of the editions
        h = A.HC_CACHE.get(f"{l_}_{i}") or {}
        if i not in hits and h.get('ey') and not A.is_light_novel(m.get('genres') or []) and (r := A.YS.first_edition_year848(m.get('publishedYear'), h.get('y'), h['ey'], (A.YS.cached(f"{l_}_{i}").get('ol') or {}).get('y'))): hits[i] = {r}
    done = 0
    for i, rs in hits.items():
        l_, it, m = by[i]; key = f"{l_}_{i}"; cur = str(m.get('publishedYear'))
        if len({r[0] for r in rs}) != 1: continue  # two series, two answers: unclear
        y_, why = min(rs); em = (f_ := full(i))['media']['metadata']
        tags = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
        if {'lock_all', 'lock_year', 'lock_publishedYear'} & tags or 'publishedYear' in (A.MANUAL_FIELDS.get(key) or {}) or str(em.get('publishedYear')) != cur: continue
        if A.user_year666(key, cur, False) or A.imprint_year1107(key, em.get('title'), cur) or str((A.journal_last(key, 'publishedYear') or {}).get('source') or '').startswith((*YEAR_OK_SOURCES, TWIN_SOURCE, 'year_pair877')): continue
        # proven without a write of ours (the year was right already), or Wikidata knows the book: the year steps decide (they would write it back)
        if any(x.get('y') for x in A.YS.cached(key).get('wd') or [] if isinstance(x, dict)) or twin_year766(em, it.get('path'))[0] == cur: continue
        if dry and not A.DRY_RUN or A.abs_update(i, key, em.get('title'), {'publishedYear': y_}, em, 'year_series847'):
            done += 1; st['year_series'] = st.get('year_series', 0) + 1; m['publishedYear'] = y_; logging.info(f"   📕 '{em.get('title')}': year '{cur}' -> '{y_}' ({why})")
    return done


def origin_series851(pairs):
    """{series name: books} of the translated light-novel series (year_origin.decide's input), audiobooks and e-books together. A series counts when
    a quarter of its books are light novels (genre or publisher: one volume of an English series carried a light-novel publisher by mistake)."""
    from collections import Counter
    ser = {}
    for l_, it in pairs:
        m = (it.get('media') or {}).get('metadata') or {}; key = f"{l_}_{it['id']}"
        if lang_of(m.get('language')) not in ('', 'english'): continue  # a German edition is cut and counted differently
        ln = A.is_light_novel(m.get('genres') or [], publisher=m.get('publisher')); h = A.HC_CACHE.get(key) or {}
        aud = ((A.RESULTS.get(key) or {}).get('compare') or {}).get('Jahr') or []
        b = {'key': key, 'id': it['id'], 'title': m.get('title') or '', 'year': m.get('publishedYear'), 'isbn': m.get('isbn'), 'ln': ln, 'audio': bool((it.get('media') or {}).get('duration')),
             'authors': [a.strip() for a in str(m.get('authorName') or '').split(',') if a.strip()], 'more': [*(h.get('ey') or []), *aud[1:2]]}
        for n_, q_ in A.split_series_name(m.get('seriesName'), lib_series_names732(l_)):
            if n_ and str(q_ or '').strip(): ser.setdefault(A.YO.skey(n_), []).append((n_, dict(b, seq=str(q_).strip())))
    return {Counter(n for n, _ in v).most_common(1)[0][0]: [b for _, b in v] for k, v in ser.items() if k and sum(b['ln'] for _, b in v) * 4 >= len(v)}


def origin_task851(lib_ids, dry, pairs=None):
    """F851: publishedYear of translated light novels = the original's first book publication (year_origin.py). Asks for one series per run, decides
    over the stored lists, keeps the decisions for the year steps of the next runs (abs_ratings.origin_year851). -> number of changes."""
    if not A.YO.ENABLED: return 0
    pairs = [(l_, i_) for l_ in dict.fromkeys(lib_ids) for i_ in items(l_)] if pairs is None else pairs
    series = origin_series851(pairs); A.YO.refresh({n: b for n, b in series.items() if not all(out1105(x['key']) for x in b)})  # F1105 review: a quick run asks for the series of its new books only
    dec, open_ = {}, []
    for name, books in sorted(series.items()):
        e = A.YO.DATA['series'].get(A.YO.skey(name)) or {}
        if not e.get('ts'): open_.append(name); continue
        got, why = A.YO.decide(name, books, e.get('pages'))
        if why != e.get('why'): e['why'] = why; A.YO._DIRTY[0] = True
        for b in books:
            if b['key'] in got: dec.setdefault(b['key'], (b, name, []))[2].append(got[b['key']])
    years = {k: {'y': ys[0][0], 't': A.YO.fold(b['title']), 's': name, 'n': ys[0][1]} for k, (b, name, ys) in dec.items() if len({y for y, _ in ys}) == 1}  # two series, two answers: unclear
    if years != A.YO.DATA['years']: A.YO.DATA['years'] = years; A.YO._DIRTY[0] = True
    n = 0; from abs_series import expand_locks
    for k, d in years.items():
        b = dec[k][0]; cur = str(b['year'] or '').strip()
        if cur == d['y'] or A.origin_year851(k, b['title'], cur) != d['y']: continue
        f_ = full(b['id']); em = f_['media']['metadata']; tags = expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)}); cur = str(em.get('publishedYear') or '').strip()
        if {'lock_all', 'lock_year', 'lock_publishedYear'} & tags or cur == d['y'] or A.origin_year851(k, em.get('title'), cur) != d['y']: continue
        if dry and not A.DRY_RUN or A.abs_update(b['id'], k, em.get('title'), {'publishedYear': d['y']}, em, 'year_origin851'):
            n += 1; logging.info(f"   📅 '{em.get('title')}': year '{cur}' -> '{d['y']}' (first publication of the original, volume {d['n']} of '{d['s']}')")
    A.YO.save()
    logging.info(f"📅 Originals of translated light novels: {len(series)} series, {len(years)} volumes with a proven year, {n} changed" + (f"; {len(open_)} series not asked yet" if open_ else ''))
    return n


def genre_step761(lid, it, dry, st):
    """An e-book without genres takes its series' shared genres. Umbrella series without a number ('The Cosmere') come last."""
    m = (it.get('media') or {}).get('metadata') or {}
    if m.get('genres'): return False
    f_ = full(it['id']); em = f_['media']['metadata']; key = f"{lid}_{it['id']}"
    locks = __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)})
    if em.get('genres') or {'lock_all', 'lock_genres'} & locks: return False
    ser = sorted([s for s in em.get('series') or [] if s.get('name')], key=lambda s: not s.get('sequence'))
    g = [x for x in ebook_genres752(series_genres761([s['name'] for s in ser])) if not A.genre_blocked756(x, lid)]
    if not g: return False
    logging.info(f"   📕 '{em.get('title')}': genres of the series '{ser[0]['name']}': {g}")
    st['series_genres'] = st.get('series_genres', 0) + 1
    ok_ = bool(A.abs_update(it['id'], key, em.get('title'), {'genres': g}, em, 'ebook_series_genres761')) and not dry
    m['genres'] = g
    return ok_


RE_OTHER825 = re.compile(r'(?i)\b(?:summary|zusammenfassung|workbook|arbeitsbuch|study guide|key takeaways|conversation starters|box(?:ed)? ?set|omnibus|sammelband|gesamtausgabe|'
                         r'complete (?:series|collection|trilogy|saga)|(?:books?|volumes?|vols?\.?|parts?|b[äa]nde?|teile?)\s*\d+\s*(?:-|–|to|bis|&|and|und)\s*\d+)\b')
RE_LABEL825 = re.compile(r'(?i)^(?:an?|eine?)\b.*\b(?:novel|novella|roman|memoir|thriller|litrpg|gamelit|fantasy|adventure|romance|mystery|story|stories|tale)\b|'
                         r'^(?:roman|novel|memoir|thriller)$|\b(?:litrpg|gamelit)(?: (?:adventure|series|novel))?$|\bedition$')


def tail825(t):
    """The title's part after the first ':' without mere labels ('A Novel', 'Revised Edition', 'A LitRPG Adventure'), folded."""
    t = re.sub(r'\s*\([^()]*\)\s*$', '', _title_wo_labels761(t))
    return fold(' '.join(x for x in t.split(':')[1:] if not RE_LABEL825.search(x.strip())))


def catalog_books825(prods, title, author, lang, subtitle='', series=()):
    """The products that surely are this e-book. core_title() cuts at ':' - so the part behind it decides too ('Star Wars: Thrawn' is not 'Star Wars:
    Lost Stars'), and a title that is only the series' name needs the volume number. No summary, no collection, no other person of that surname."""
    ser_ = [(str(n or ''), num(q)) for n, q in series or []]; te, out = tail825(title), []
    for p in prods:
        if not isinstance(p, dict): continue
        t_, sub_ = str(p.get('title') or ''), str(p.get('subtitle') or '')
        if not core_title(t_) or core_title(t_) != core_title(title) or not same_volume767(_title_wo_labels761(title), _title_wo_labels761(t_)) or lang_of(p.get('language')) != lang: continue
        if not any(same_author761(author, n) or len(fold(author).split()) == 1 and surname(author) == surname(n) for a in p.get('authors') or [] if (n := (a or {}).get('name'))): continue
        if RE_OTHER825.search(f"{t_} | {sub_}") and not RE_OTHER825.search(f"{title} | {subtitle or ''}"): continue
        tp, ps_ = tail825(t_), [(str(x.get('title') or ''), num(x.get('sequence'))) for x in p.get('series') or [] if isinstance(x, dict)]
        if te and te.replace(' ', '') != tp.replace(' ', '') and (tp or f' {te} ' not in f' {fold(sub_)} '): continue
        own_ = [(n, q) for n, q in ser_ if series_key732(n) == series_key732(core_title(title))]; pown_ = [(n, q) for n, q in ps_ if series_key732(n) == series_key732(core_title(title))]
        if not te and (own_ or pown_ or __import__('abs_series').umbrella_series692(title)):
            if tp and tp not in fold(subtitle): continue
            if ({q for _, q in own_} - {''} or {'1'}) != ({q for _, q in pown_} - {''} or {'1'}): continue
        if not te and not tp and fold(sub_) and fold(sub_) not in fold(subtitle) and not RE_LABEL825.search(sub_.strip()) \
                and any(series_key732(n) == series_key732(n2) and q and q2 and q != q2 for n, q in ser_ for n2, q2 in ps_): continue  # 'Genghis' #3 is not 'Genghis: Birth of an Empire' #1
        out.append((p, tp if not te and tp not in fold(subtitle) else ''))
    if len({x for _, x in out} - {''}) > 1: out = [(p, x) for p, x in out if not x]  # several books 'Title: ...' and the e-book does not say which
    return [p for p, _ in sorted(out, key=lambda x: bool(x[1]))]


def audible_books829(title, author, lang, host, subtitle='', series=()):
    """Audible's products of the SAME book (catalog_books825) -> (products, answered). answered False = no usable answer (network, 429, 5xx, no
    product list): asked again next run."""
    prods, _ = audible_search1070(title, author, host)
    return ([], False) if prods is None else (catalog_books825(prods, title, author, lang, subtitle, series), True)


def audible_search1070(title, author, host, limit=20):
    """Audible's catalogue search -> (products or None without a usable answer, HTTP code or 0)."""
    A.throttle('audible_api', host)
    try:
        r = A.requests.get(f"https://{host}/1.0/catalog/products", params={'title': clean_search_title(title), 'author': author, 'num_results': limit, 'response_groups': A.AUDIBLE_API_GROUPS},
                           headers={'User-Agent': A.FIXED_USER_AGENT, 'Accept': 'application/json'}, timeout=20)
        if r.status_code != 200: return None, r.status_code
        prods = r.json().get('products')
    except (A.requests.RequestException, ValueError, AttributeError): return None, 0
    return (prods if isinstance(prods, list) else None), 200


RE_FAITH1335 = re.compile(r'(?i)relig|christ|kirche|church|\bgod|\bgott|\bgött|bib(?:le|el)|bibli(?:cal|sch)|spirit|\bfaith|glaube|theolog|jesus|juda|jew|jüd|islam|muslim|buddh|\bzen\b|hindu|occult|okkult|demon|dämon|angel|engel|satan|teufel|devil|saint|heilige|priest|pfarrer|mönch|monk|nonne|nun\b|kloster|monaster|amish|supernatural|paranormal|myth|soul|seele|prayer|gebet|papst|pope|vatic|vatik')


def no_faith1335(ladders, raw, votes, *texts):
    """F1335 ('Der Richter und sein Henker', a crime novel: Audible.de files it under 'Literatur & Belletristik > Klassiker' and, by mistake, under 'Religion > Christentum' and '> Religiöse Studien'; the e-book became
    'Christianity', 'Religious Studies'): Audible's religion categories go when Audible files the book as fiction, too, and everybody else contradicts: Hardcover's readers name a genre of that fiction shelf and none of these, the title
    and the text nothing of faith, church or the supernatural. Without votes nobody contradicts: they stay. raw = every ladder Audible gave: one fiction shelf beside three others had been dropped as a cross-listing
    (nf_majority656), it is back then. -> the ladders"""
    from abs_series import canonical_genre as cg, fiction_ladder646 as fl, genre_key as gk
    faith = [l for l in ladders if l and l[0] == 'Religion & Spirituality']; fic = [l for l in raw if l and fl(l)]; rest = [l for l in fic if len(l) > 1 and l not in ladders] + [l for l in ladders if l not in faith]
    v_ = [str(v[0]) for v in votes or [] if isinstance(v, (list, tuple)) and v and v[0]]
    if not faith or not {gk(cg(x) or x) for x in v_} & {gk(cg(x) or x) for l in fic for x in l[1:]} - {''} or RE_FAITH1335.search(' | '.join([*v_, *(str(t or '') for t in texts)])): return ladders
    return rest


def audible_genres825(title, author, lang, host, domain, subtitle='', series=(), votes=(), text=''):
    """Audible's genres of the SAME book for an e-book -> (genres, answered). Only the category names are used, nothing else of the recording. votes, text (F1335): Hardcover's votes and the e-book's own text."""
    from abs_series import rebuild_genres
    prods, ok = audible_books829(title, author, lang, host, subtitle, series)
    for p in prods:
        lads = ((A.audible_result(p, p.get('asin'), domain) or {}).get('meta_raw') or {}).get('ladders') or []
        lads = no_faith1335(lads, [[A.map_genre(x.get('name'), domain) or '' for x in l_.get('ladder') or [] if isinstance(x, dict)] for l_ in p.get('category_ladders') or [] if isinstance(l_, dict)], votes, title, subtitle, *(n for n, _ in series or ()), text)
        off = audience_now1450('', lads, series, [author], votes)  # F1450: the children's shelf of one volume
        if g := [x for x in rebuild_genres([], lads, A.GENRE_MAX or 6, off or None) or [] if isinstance(x, str)]: return g, ok
    return [], ok


RE_ADAPTED829 = re.compile(r'(?i)\b(?:adapted|adaptation|retold|modern(?:ized)? (?:english|language|readers?)|dramati[sz]ed|radio (?:play|drama))\b')
RE_REC829 = re.compile(r"(?i)\s*[^.!?<>]*\b(?:concludes?|includes?|included|features?|featured|accompan\w+|follows)\b[^.!?<>]*\b(?:the|this) (?:recording|audio(?: edition)?)[.!](?=\s*(?:<|$))")


# ---------------------------------------------------------------- F942 - F945 over the stock (review of 9,977 books 2026-12-23): the steps above see a book when it is due
# (every 90 days) and an e-book's text only once per rule version - 'Fourth Wing', 'Shield Hero 3 + 4', 'Stranger in a Strange Land' (Spanish) kept their text while the
# other edition in the same folder had the right one. Every full run looks at all texts of the listings; no request but for a book that gets a text.
def hc_kept942(key):
    """Hardcover's text of the matched book from the kept answers (F855) - never a request. -> HTML or ''."""
    hid = A.hc_facts(key).get('id'); d_ = answer_get855(eds_key855(hid)) if hid else None
    t = str(((d_ or {}).get('books_by_pk') or {}).get('description') or '').strip()
    if not t: return ''
    return (t if re.search(r'(?i)<(?:p|br)\b', t) else '<p>' + '</p><p>'.join(__import__('html').escape(x.strip(), quote=False) for x in re.split(r'\n\s*\n', t) if x.strip()).replace('\n', '<br>') + '</p>')


def lost_chars943(html, others, vocab):
    """F943 ('fianc\ufffde'): a word with one lost letter is repaired when the other texts of this book - or else the whole library - know exactly one word that fits."""
    def fix(m):
        w = m.group(0); rx = re.compile(re.escape(w).replace('\ufffd', r'[^\W\d_a-zA-Z]'))
        for ws in ({x for o in others for x in re.findall(r'\w+', A._plain_text(o or ''))}, vocab()):
            if len(c_ := {x for x in ws if rx.fullmatch(x)}) == 1: return c_.pop()
        return w
    return re.sub(r'\b[^\W\d_]{2,}\ufffd[^\W\d_]*', fix, html) if '\ufffd' in (html or '') else html


def limit944(cur, src):
    """An e-book file's text of 880 - 1000 characters that stops with '...' was cut at the shop's length limit ('... in the skies above us as it is...', '... path
    through extraordinary...'): the other text is a version of the same one (it begins alike) and does not end that sentence at the same place. 'Daemon' ('... anything
    Sebeck could have imagined...') against a text of its own is a cliffhanger."""
    t = A._plain_text(cur); a_, b_ = (re.sub(r'\W+', '', x).lower()[:40] for x in (t, A._plain_text(src)))
    if not 880 <= len(t) <= 1000 or not re.search(r'\w\.\.\.$', t): return False
    if re.search(r'\bas it is\.\.\.$', t): return True
    if a_ != b_: return False
    return not re.search(r'\W+'.join(map(re.escape, re.findall(r'\w+', t)[-3:])) + r'\W*(?:$|[.!?…])', A._plain_text(src))


def trim944(html, lang):
    """The own text without the sentence the length limit cut ('And the Mountains Echoed': '... moving from Kabul, to Paris,...') -> HTML or ''."""
    h = re.sub(r'(?i)(?:\s*\.\s?\.\s?\.|…)?(?:\s|</?\w[^>]*>)*$', '', html or '')
    ends = [m.end() for m in re.finditer(r'[.!?…]["”’\')]?(?=\s|<|["“]?[A-ZÄÖÜ])|</p>|<br\s*/?>', h) if not re.search(r'\b(?:[A-ZÄÖÜ]|' + ABBR820 + r')\.$', h[:m.end()])]
    if not ends: return ''
    out = open_quote831(re.sub(r'(?i)(?:\s|<br\s*/?>|<(?:p|b|i|em|strong)>)+$', '', h[:ends[-1]]))
    for t_ in ('i', 'b', 'em', 'strong', 'u', 'li', 'ul', 'ol', 'blockquote', 'p', 'div'):  # tags the cut left open
        out += f'</{t_}>' * max(0, len(re.findall(rf'(?i)<{t_}\b[^>]*>', out)) - len(re.findall(rf'(?i)</{t_}>', out)))
    return out if _letters755(out) >= max(300, 0.6 * _letters755(html)) and re.search(r'[.!?…]["”’\')]?$', A._plain_text(out)) and not A.fault942(out, lang) else ''


def audio_edges942(html, lang):
    """A recording's text whose short first / last paragraphs speak of the recording ('Fourth Wing': 'Now with three bonus chapters read by Teddy
    Hamilton. Re-download the title now ...', the award list with 'Audible Best Books') -> the paragraphs between them, else ''."""
    ps = [x for x in re.split(r'(?i)(?<=</p>)', html) if A._plain_text(x)]; n_ = _letters755(html)
    bad = lambda x: not audio_free755(x) and (len(A._plain_text(x)) <= 300 or A._plain_text(x).count('•') >= 4)
    for _ in range(3):
        if len(ps) > 2 and bad(ps[0]): ps = ps[1:]
        if len(ps) > 2 and bad(ps[-1]): ps = ps[:-1]
    out = ''.join(ps).strip()
    return out if _letters755(out) >= 0.5 * n_ and desc_ok755(out, lang) else ''


RE_LEAD1372 = re.compile(r'(?i)^\s*(?:<p>\s*)?<(b|strong)>(?=[^<]{0,120}\b(?:on audio|unabridged|audiobook)\b)[^<]{10,120}</\1>\s*(?:<br\s*/?>\s*)*(?=<|\w)')  # 'UR': '<b>FIRST TIME ON AUDIO...An Unabridged Novella Unavailable In Any Collection! </b>' before the text


def text_from942(cur, lang, ebook, sources, why='', taken=lambda t: False):
    """A better text for a faulty one -> (text, reason) or (None, ''). cur without the rating block; sources: HTML texts, best first; why: a fault the caller knows."""
    n_ = _letters755(cur); f_ = why or A.fault942(cur, lang); audio_ = ebook and not audio_free755(cur)
    short_ = not f_ and (n_ < 150 or bool(A.description_junk(cur)) or A.description_stub(cur))
    for s_ in sources:
        s_ = A.RE_RATING_BLOCK.sub('', s_ or '').strip()
        if ebook and s_:
            s_ = RE_LEAD1372.sub('', s_)
            # F1372 ('Little Women': 'gives listeners a glimpse into early 19th-century America'): the only word about a recording - the printed text says readers
            if 'listeners' in s_ and audio_free755(r_ := re.sub(r'\blisteners\b', 'readers', s_)) and not RE_SPOKEN942.search(A._plain_text(r_)): s_ = r_
            r_ = RE_RIGHTS942P.sub('', s_)  # the first cut that leaves no word about the listening ('Blood of the Mantis': listeners' quotes stayed behind the paragraph cut)
            s_ = next((c_ for f8_ in (twin_paragraphs755, lambda h: audio_tail831(h, lang), lambda h: audio_edges942(h, lang)) if (c_ := f8_(r_)) and not RE_SPOKEN942.search(A._plain_text(c_))), '')
        w_ = f_ or 'short' if f_ or short_ else 'cut' if s_ and (A.continues944(cur, s_) or ebook and limit944(cur, s_)) else 'audio' if audio_ else ''
        if not w_ or not s_: continue
        m_ = _letters755(s_); t_ = A._plain_text(s_)
        # cut at the length limit behind a whole sentence ('... in the way of his vengeance...'): only a text that is not shorter
        need_ = 0.75 if A.cut944(cur) or A.continues944(cur, s_) else 1
        if m_ < {'cut': max(150, need_ * n_), 'short': max(150, 3.3 * n_), 'audio': max(150, 0.6 * n_)}.get(w_, 150): continue
        l_ = A.map_language(lang) if lang else None
        if _letters755(re.sub(r'["“][^"“”]{0,300}["”]', ' ', t_)) < 120: continue  # only praise ('London': a wall of quotes)
        if A.fault942(s_, lang) or A.continues944(s_, cur) or not desc_complete755(s_) or '\ufffd' in t_ or RE_DESC_MESSY755.search(t_) or l_ in ('English', 'German') and A.text_language(t_) != l_ \
                or A.description_junk(s_) or A.description_stub(s_) or A.description_is_reviews(s_) or ebook and not desc_ok755(s_, lang) or taken(s_): continue
        # another text that is no longer: the own one without its cut sentence says as much ('Talking to Strangers', 'Into Thin Air')
        if w_ == 'cut' and m_ < 1.25 * n_ and not A.continues944(cur, s_) and (o_ := trim944(cur, lang)) and (not ebook or audio_free755(o_)): return o_, w_
        s_ = A.strip_promo_lead(s_) or s_
        return s_, w_
    return None, ''


# F1210: a text that sells the production of the recording ('Harry Potter ... Full-Cast') belongs to this recording, whatever the volumes share
RE_PRODUCTION1210 = re.compile(r'(?i)\bfull[- ]cast\b|\bdolby\b|\bsound design\b|\bstarring\b|\bperformed by\b|\bheadphones\b')
RE_BUNDLE1210 = re.compile(r'(?i)\bincludes the (?:\w+[- ])?(?:novellas?|novels|stories|books)\b|\bpublished together\b|\bin one volume\b|\bomnibus\b|\bthree novels\b')


def words1210(html): return re.findall(r'\w+', A._plain_text(html or '').lower())


def common1210(a, b, run=6):
    """The positions of the words of a that stand in b too, in runs of `run` words or more."""
    return {i for m in __import__('difflib').SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size >= run for i in range(m.a, m.a + m.size)}


def series_text1210(cur, mates, cand, names=()):
    """F1210 (2026-12-23; audiobooks 'Death's End', 'Shadows of Self', 'Of Kings and Killers', e-books 'A Hero's Choice', 'Crucible of Sundered Loyalties'): the publisher puts one text in front of (and
    behind) the text of every volume. cand = the clean text of the other edition of this book, mates = the texts of other volumes that begin like cur, names = their titles. True when cand is better:
    - it is what is left of cur without the shared part: 95 % of it stand in cur, and at most 10 % of cur stand neither in it nor in the other volume, or
    - nearly half of cur (45 %) is the other volume's, and cand has at least 70 % as many words as the rest of cur. Only the same opening is not enough ('The Gryphon Chronicles': a quarter), nor is a
      teaser of three lines ('The Queen of Attolia').
    Never when cur sells the production of the recording, cand is a bundle's text or names another volume cur does not ('Legion': the e-book holds all three), or cand is a series text itself."""
    a, c = words1210(cur), words1210(cand)
    if not a or not c or RE_PRODUCTION1210.search(A._plain_text(cur)) or RE_BUNDLE1210.search(A._plain_text(cand)): return False
    pc, pa = (' ' + ' '.join(x) + ' ' for x in (c, a))
    if any((n := ' '.join(w for w in words1210(t) if w not in ('the', 'a', 'an'))) and len(n) >= 5 and f' {n} ' in pc and f' {n} ' not in pa for t in names): return False
    with_, both = common1210(a, c, 4), common1210(c, a, 4)
    for m in mates:
        w = words1210(m); sh = common1210(a, w)
        if len(sh) < 60 or len(common1210(c, w)) >= 0.45 * len(c): continue
        if len(both) >= 0.95 * len(c) and len(a) - len(with_ | sh) <= 0.1 * len(a) or len(sh) >= 0.45 * len(a) and len(c) >= 0.7 * (len(a) - len(sh)): return True
    return False


def texts_memo940():
    """{book: fingerprint of everything its text was judged by} of the books texts_pass940 had nothing to do for (25 s -> a few seconds per run). Another code or month = all anew."""
    v_ = __import__('hashlib').sha1()
    for f_ in (A.__file__, __file__):
        with open(f_, 'rb') as x: v_.update(x.read())
    v_ = v_.hexdigest()[:12] + time.strftime('%Y%m'); d_ = A.rw_json(os.path.join(A.SCRIPT_DIR, TEXTS_FILE940), track=False)
    return d_ if isinstance(d_, dict) and d_.get('v') == v_ and isinstance(d_.get('k'), dict) else {'v': v_, 'k': {}}


TEXTS_FILE940 = 'descriptions_checked.json'


def texts_pass940(all_, state, dry=False, st=None, only=None, limit=400, memo=None):
    """F940 - F945 over the listings all_ [(library, item)] of both kinds. A text with a fault takes the whole text of the other edition in the same
    folder or the kept Hardcover text; without one it stays and is only tidied. A good candidate has none of the faults itself: no run changes it back.
    memo: texts_memo940; only a book with nothing to do goes in, never one whose write was held back, refused or undone."""
    memo = memo if memo is not None else {}; norm_ = {}
    st = st if st is not None else {}; n, locks_, voc_ = 0, __import__('abs_series').expand_locks, []
    m_ = lambda i: (i.get('media') or {}).get('metadata') or {}; eb_ = lambda l: l not in A.LIBRARY_IDS
    body, press_ = {}, set(); tw_, head_ = {}, {}
    norm = lambda t: re.sub(r'\W+', '', A._plain_text(t)).lower(); k_ = lambda t: re.sub(r'\W+', '', fold(t))
    tkey = lambda m: (core_title(m.get('title')), surname(str(m.get('authorName') or '').split(',')[0]), lang_of(m.get('language')))  # 'Lieutenant Hornblower' lies in two differently named series folders
    other = lambda a, b: not (k_(a) in k_(b) or k_(b) in k_(a)) or not same_volume767(a, b)  # really another book
    alike = lambda a, b: a == b or abs(len(a) - len(b)) <= 0.1 * len(a) and __import__('difflib').SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.95  # 'Shield Hero 17': the text of volume 1 + '--Page 4 of cover.'
    def note(key, l_, i_):
        norm_[key] = t_ = norm(body[key])
        if len(t_) >= 80: head_.setdefault(t_[:260], {})[key] = (eb_(l_), m_(i_).get('title') or '', t_)
    for l_, i_ in all_:
        key = f"{l_}_{i_['id']}"; body[key] = A.RE_RATING_BLOCK.sub('', m_(i_).get('description') or '')
        if A.shop_parts942(body[key]) and A.fault942(body[key]) == 'press': press_.add(key)
        if fk_ := folder_key739(i_.get('path')): tw_.setdefault((eb_(l_), fk_), []).append((key, i_))
        if (tk9_ := tkey(m_(i_)))[0]: tw_.setdefault((eb_(l_), tk9_), []).append((key, i_))
        note(key, l_, i_)
    first_, md_, full0_ = {h: dict(v) for h, v in head_.items()}, {f"{l_}_{i_['id']}": m_(i_) for l_, i_ in all_}, dict(body)  # F1210: as the run found them - of two volumes with one text both are judged
    nums_ = lambda k: {(re.sub(r'\s*\(web\)$', '', n_.lower()), str(q_)) for n_, q_ in A.split_series_name(md_[k].get('seriesName') or '', lib_series_names732(k.partition('_')[0])) if q_}
    def mates1210(key, text):
        t_ = norm(text); a_ = fold(str(md_[key].get('authorName') or '').split(',')[0])
        return [q_ for q_, (_, t, _) in first_.get(t_[:260], {}).items() if q_ != key and other(md_[key].get('title') or '', t) and fold(str(md_[q_].get('authorName') or '').split(',')[0]) == a_ and not nums_(q_) & nums_(key)] if len(t_) >= 260 else []
    def vocab():
        if not voc_:
            c_ = __import__('collections').Counter(w for b in body.values() if '\ufffd' not in b for w in re.findall(r'\w*[^\W\d_a-zA-Z]\w*', b)); voc_.append({w for w, x in c_.items() if x >= 3})
        return voc_[0]
    for l_, i_ in all_:
        key, m = f"{l_}_{i_['id']}", m_(i_); e_ = eb_(l_); cur = body[key]
        if only is not None and i_['id'] not in only: continue
        if n >= limit: break
        if e_ and not (state.get(i_['id']) or {}).get('t') or not e_ and (A.RESULTS.get(key) or {}).get('status') in (None, '', 'ignored', 'error'): continue  # never processed / not to be touched
        if {'lock_all', 'lock_description', 'lock_metadata'} & locks_({t.strip() for t in (i_.get('media') or {}).get('tags') or [] if isinstance(t, str)}) or 'description' in (A.MANUAL_FIELDS.get(key) or {}): continue
        try:
            if len(cur) > A.LONG940: continue
            title = m.get('title') or ''; tl_ = tw_.get((not e_, folder_key739(i_.get('path')))) or (tw_.get((not e_, tkey(m)), []) if len(tw_.get((e_, tkey(m)), [])) == 1 else []); tk_, ti_ = tl_[0] if len(tl_) == 1 else (None, {})
            if tk_ and not same_volume767(title, m_(ti_).get('title')): tk_, ti_ = None, {}
            hc_ = hc_kept942(key); same_ = lambda k: sorted((x[1], x[2]) for q_, x in head_.get(norm_.get(k, '')[:260], {}).items() if q_ != k)
            sig_ = '' if '\ufffd' in cur else __import__('hashlib').sha1(repr((cur, title, m.get('language'), m.get('authorName'), tk_, body.get(tk_), m_(ti_).get('narratorName'), hc_, same_(key), same_(tk_))).encode('utf-8', 'replace')).hexdigest()[:12]
            if sig_ and memo.get(key) == sig_: continue
            def plan(cur):
                mine_ = norm(cur); shared = [t for q_, (x, t, n9_) in head_.get(mine_[:260], {}).items() if q_ != key and x == e_ and other(title, t) and alike(mine_, n9_)]
                # the text names this book, or speaks of the recording of every volume ('Harry Potter ... Full-Cast'): it stays
                why = 'shared' if shared and len(k_(title)) >= 4 and k_(core_title(title)) not in k_(A._plain_text(cur)) and (e_ or audio_free755(cur)) else ''
                taken = lambda t: (n8_ := norm(t)) == mine_ or any(q_ != key and other(title, t_) and alike(n8_, n9_) for q_, (_, t_, n9_) in head_.get(n8_[:260], {}).items())
                src_ = [A.desc_tidy940(x) for x in ('' if tk_ in press_ else body.get(tk_) or '', hc_) if x and A.fault942(x) != 'press']
                if e_:
                    au_ = {fold(a) for a in author_list732(m.get('authorName'))}; nm_ = [n_ for x in str(m_(ti_).get('narratorName') or '').split(',') if len(n_ := x.strip()) >= 5 and ' ' in n_ and fold(n_) not in au_]
                    _NARR755['rx'] = re.compile(r'\b(?:' + '|'.join(map(re.escape, nm_)) + r')\b') if nm_ else None
                try:
                    # 'Taking listeners from the early eighteenth century to today' (The World as We Know It): the only word about a recording - the printed text says readers
                    r_ = A.RE_RATING_BLOCK.sub('', re.sub(r'\blisteners\b', 'readers', cur)) if e_ and not why and 'listeners' in cur and not A.fault942(cur, m.get('language')) else ''
                    new, w_ = (r_, 'audio') if r_ and audio_free755(r_) and not RE_SPOKEN942.search(A._plain_text(r_)) else text_from942(cur, m.get('language'), e_, src_, why, taken)
                    if not new and not why and tk_ and (mt_ := [q_ for q_ in mates1210(key, cur) if eb_(q_.partition('_')[0]) == e_]) and not mates1210(key, body[tk_]):  # F1210
                        s8_, _ = text_from942(cur, m.get('language'), e_, [A.desc_tidy940(body[tk_])], 'series', taken)
                        if s8_ and series_text1210(cur, [full0_[q_] for q_ in mt_], s8_, [md_[q_].get('title') or '' for q_ in mt_]): new, w_ = s8_, 'series'
                    if not new and e_ and (a_ := RE_RIGHTS942P.sub('', A.RE_RATING_BLOCK.sub('', cur))) != cur and _letters755(a_) >= 150: new, w_ = a_, 'audio'  # '©2019 X (P)2019 Y' alone
                    if not new and e_ and (a_ := audio_sentences820(cur, m.get('language'))): new, w_ = a_, 'audio'
                    if not new and e_ and (a_ := note1165(cur)): new, w_ = a_, 'audio'
                finally: _NARR755['rx'] = None
                return (new, w_) if new else (lost_chars943(A.desc_tidy940(cur), src_, vocab), '')
            def full_(t, d):  # the rating block stays letter for letter where it stands
                t = A.build_description(t, {}, {}); b_ = A.RB.cut(d)
                return A.RB.join(t, b_[1], A.RB.side(d) or A.RATING_POSITION) if b_ else t
            letters_ = lambda t: (A.normalize_desc(t), A.open_tags940(t or '') == (t or ''))  # F1372: '&lt;i&gt;' and '<i>' are one for normalize_desc - 'The Martyr' showed its tags for good
            new, why = plan(cur)
            if not (new or '').strip() or letters_(new) == letters_(cur) or letters_(full_(new, m.get('description'))) == letters_(m.get('description')):
                if sig_: memo[key] = sig_
                continue
            f_ = full(i_['id']); em = f_['media']['metadata']  # the listing can be older than the last write
            if (c2_ := A.RE_RATING_BLOCK.sub('', em.get('description') or '')) != cur: new, why = plan(c2_)
            if {'lock_all', 'lock_description', 'lock_metadata'} & locks_({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)}): continue
            nd_ = full_(new, em.get('description'))
            if letters_(nd_) == letters_(em.get('description')) or dry and not A.DRY_RUN or A.undone_before(key, 'description', nd_): continue
            if not A.abs_update(i_['id'], key, title, {'description': nd_}, em, 'desc_source942' if why else 'desc_tidy940'): continue
            if (why == 'series' or not why and A.series_text1210(key, cur)) and not e_ and not A.DRY_RUN:  # tidied by a later rule it is still the e-book's text
                f10_ = os.path.join(A.SCRIPT_DIR, 'series_text1210.json'); new_ = {**(A.rw_json(f10_, track=False) or {}), **A.SERIES_TEXT1210, key: A.text_mark1210(A.RE_RATING_BLOCK.sub('', nd_))}
                A.SERIES_TEXT1210.update(new_); A.rw_json(f10_, new_)
            n += 1; m['description'] = nd_; head_.get(norm(cur)[:260], {}).pop(key, None); body[key] = A.RE_RATING_BLOCK.sub('', nd_); note(key, l_, i_)
            logging.info(f"   📝 '{title}': description " + (f"({why}) -> the text of the other edition / Hardcover" if why else 'tidied') + (' (DRY_RUN, not saved)' if A.DRY_RUN else ''))
        except Exception as e: logging.warning(f"   📝 '{m.get('title')}': description not checked ({type(e).__name__}: {e})")  # one unreadable item never stops the others
    if n: st['texts940'] = st.get('texts940', 0) + n
    return n


RE_NOTE1165 = re.compile(r"(?:Note:\s*)?If you are experiencing audio (?:glitches|issues|problems)\b.{0,160}|Please note:\s*This is a vintage recording\b.{0,160}|READ BY (?!(?:MILLIONS|THOUSANDS|HUNDREDS|EVERYONE|ALL|MORE|OVER|GENERATIONS|READERS|FANS|CHILDREN|KIDS|YOUNG|MEN|WOMEN|PEOPLE)\b)(?:(?:ACTOR|ACTRESS|AUTHOR|THE AUTHOR,?) )?[A-Z][A-Z.'’ -]{4,40}")


def note1165(html):
    """F1165 (e-books 'Hallowed Bones': 'Note: If you are experiencing audio glitches, please delete and redownload the novel ...', 'The Last Hero': 'Please note: This is a vintage recording ...',
    'Demon Copperhead': 'READ BY ACTOR CHARLIE THURSTON'): a paragraph of its own that speaks only of the recording goes; a sentence inside a paragraph never. -> text or '' (nothing to take off)"""
    out = re.sub(r'(?is)<p\b[^>]*>(?:(?!</p>).)*</p>', lambda m: '' if RE_NOTE1165.fullmatch(re.sub(r'\s+', ' ', A._plain_text(m[0])).strip()) else m[0], html or '')
    return out.strip() if out != (html or '') and _letters755(out) >= 150 else ''


RE_RIGHTS942P = re.compile(r'(?i)(?:\s|<br\s*/?>)*(?:©|\(c\)|copyright)?\s*(?:19|20)\d\d\s[^<℗]{0,120}(?:℗|\(P\))\s*(?:19|20)\d\d[^<]{0,120}(?=\s*(?:</p>)?\s*$)|(?:\s|<br\s*/?>)*(?:℗|\(P\))\s*(?:19|20)\d\d[^<]{0,120}(?=\s*(?:</p>)?\s*$)|(?:\s|<br\s*/?>)*©\s*(?:19|20)\d\d by [^<.]{3,60}\.?(?=\s*(?:</p>)?\s*$)')
# a recording's text that speaks of the listening without the clear words of RE_AUDIO755: no candidate for an e-book ('distinct with masterful accents', 'if you do listen to the other books')
RE_SPOKEN942 = re.compile(r'(?i)\b(?:accents|narrat(?:or|ion)s?|voice (?:acting|actors?|work)|if you (?:do )?listen|listen(?:er|ed) to)\b')


def audible_text829(prods, lang, title=''):
    """The publisher's summary of the first of these products that is a clean text without the recording (desc_choice755: audio paragraphs and
    narrator names out, the book's language, no stub) -> HTML or ''. No adapted edition ('The Great Gatsby': 'THIS EDITION ... adapts the language');
    a computer-read product (anyone can publish one) only when no other has a text."""
    vv_ = lambda p: any('virtual voice' in str((x or {}).get('name')).lower() for x in p.get('narrators') or [])
    for p in sorted(prods, key=vv_):
        if RE_ADAPTED829.search(f"{p.get('title')} | {p.get('subtitle')}") and not RE_ADAPTED829.search(title or ''): continue
        nm_ = [n for x in p.get('narrators') or [] if isinstance(x, dict) and len(n := str(x.get('name') or '').strip()) >= 5 and ' ' in n and fold(n) not in {fold((a or {}).get('name')) for a in p.get('authors') or []}]
        _NARR755['rx'] = re.compile(r'\b(?:' + '|'.join(re.escape(n) for n in nm_) + r')\b') if nm_ else None
        try: t = desc_choice755('', lang, '', '', once829(RE_REC829.sub('', A.strip_runtime_tail(A.strip_promo_lead(p.get('publisher_summary') or '')) or '')))[0]
        finally: _NARR755['rx'] = None
        if t: return t
    return ''


def once829(html):
    """'<p>X</p> <p>X</p>' ('Toad Triumphant': Audible's text twice in a row) -> once."""
    m = re.fullmatch(r'(?s)\s*(<p>.{80,}</p>)\s*\1\s*', html or '')
    return m.group(1) if m else html


def text_due829(lid, it, state, faulty, now, days=60):
    """A processed e-book without any text that Audible was not asked for in the last days."""
    m, s_ = (it.get('media') or {}).get('metadata') or {}, state.get(it['id']) or {}
    return not A._plain_text(A.strip_rating_block(m.get('description') or '')).strip() and s_.get('sv') == SERIES_VERSION732 and s_.get('iv') == ISBN_VERSION755 \
        and f"{lid}_{it['id']}" not in faulty and now - s_.get('at', 0) >= days * 86400000 and lang_of(m.get('language')) in AUDIO_HOSTS730 and bool(m.get('title') and author_list732(m.get('authorName')))


def text_audible829(all_, state, faulty, dry, st, limit=60, days=60):
    """F829 (count 2026-12-22: 143 e-books without a text - the file, Hardcover and Apple Books have none and there is no audiobook of it here):
    the publisher's text of the SAME book at Audible. Only an empty text of a processed book, nothing longer is ever replaced."""
    now, n, bad = int(time.time() * 1000), 0, 0
    empty = lambda d: not A._plain_text(A.strip_rating_block(d or '')).strip()
    for lid, it in all_:
        if n >= limit or bad >= 3: break
        m, s_, key = (it.get('media') or {}).get('metadata') or {}, state.get(it['id']) or {}, f"{lid}_{it['id']}"
        if not text_due829(lid, it, state, faulty, now, days): continue
        lang = lang_of(m.get('language')); author = author_list732(m['authorName'])[0]
        n += 1
        try:
            prods, ok = audible_books829(m['title'], author, lang, AUDIO_HOSTS730[lang][0], m.get('subtitle') or '', A.split_series_name(m['seriesName'], lib_series_names732(lid)) if m.get('seriesName') else [])
            if not ok: bad += 1; continue
            bad, t = 0, audible_text829(prods, m.get('language'), f"{m['title']} | {m.get('subtitle') or ''}")
            if foreign_text830(t, m['title'], m.get('seriesName') or '') or sibling_text1240(t, m['title'], eb_series849(m, lid)): t = ''
            if t and others792(_EB_TEXT792.get((lid, text_key792(t)), set()), key, m.get('title')): t = ''  # the text of another volume
            if t:
                f_ = full(it['id']); em = f_['media']['metadata']
                locks = __import__('abs_series').expand_locks({x.strip() for x in f_['media'].get('tags') or [] if isinstance(x, str)})
                if not empty(em.get('description')) or {'lock_all', 'lock_description'} & locks or 'description' in (A.MANUAL_FIELDS.get(key) or {}): t = ''
                elif dry and not A.DRY_RUN: pass
                else:
                    d_ = A.build_description(t, {}, {k: v for k, v in A.parse_rating_block(em.get('description') or '').items() if k in ('Hardcover', 'Goodreads')})
                    if not A.abs_update(it['id'], key, em.get('title'), {'description': d_}, em, 'ebook_text829', written=(w_ := {})):
                        if not w_.get('_undone'): continue
                        t = ''
                    elif not A.DRY_RUN: m['description'] = d_; _EB_TEXT792.setdefault((lid, text_key792(t)), set()).add(key); review758(key, 'description', None)
            if t: st['text829'] = st.get('text829', 0) + 1; logging.info(f"   📕 '{m.get('title')}': description (empty) -> the publisher's text of the same book at Audible")
        except Exception as e: logging.warning(f"   📕 '{m.get('title')}': text not checked ({type(e).__name__}: {e})"); continue
        if not dry: s_['at'] = now


def genre_audible825(all_, state, faulty, dry, st, limit=60, days=60):
    """F825 (count 2026-12-22: 148 e-books without a genre - no audiobook of the book here, 1 or 2 votes on Hardcover): Audible files the same book
    under its categories. Only books this version has processed (their audiobook twin and their series came first) and that still have none."""
    now, n, bad = int(time.time() * 1000), 0, 0
    for lid, it in all_:
        if n >= limit or bad >= 3: break
        m, s_ = (it.get('media') or {}).get('metadata') or {}, state.get(it['id']) or {}
        if m.get('genres') or s_.get('sv') != SERIES_VERSION732 or f"{lid}_{it['id']}" in faulty or now - s_.get('ag', 0) < days * 86400000: continue
        lang = lang_of(m.get('language')); author = (author_list732(m.get('authorName')) or [''])[0]
        if lang not in AUDIO_HOSTS730 or not m.get('title') or not author: continue
        n += 1
        try: g, ok = audible_genres825(m['title'], author, lang, AUDIO_HOSTS730[lang][0], 'www.audible.de' if lang == 'german' else 'www.audible.com', m.get('subtitle') or '',
                                       A.split_series_name(m['seriesName'], lib_series_names732(lid)) if m.get('seriesName') else [],
                                       (A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('gva') if A.library_fiction756(lid) else (), A.strip_rating_block(m.get('description') or ''))
        except Exception as e: logging.warning(f"   📕 '{m.get('title')}': Audible's answer not readable ({type(e).__name__}: {e})"); continue  # one book never stops the others
        if not ok: bad += 1; continue
        bad = 0
        drop_ = A.user_dropped(f"{lid}_{it['id']}", 'genres')  # F128
        g = [x for x in ebook_genres752(g) if not A.genre_blocked756(x, lid) and __import__('abs_series').genre_key(x) not in drop_ and x.lower() not in drop_]
        try:
            if g:
                f_ = full(it['id']); em = f_['media']['metadata']
                if em.get('genres') or {'lock_all', 'lock_genres'} & __import__('abs_series').expand_locks({t.strip() for t in f_['media'].get('tags') or [] if isinstance(t, str)}): g = []
                elif dry and not A.DRY_RUN: pass
                elif not A.abs_update(it['id'], f"{lid}_{it['id']}", em.get('title'), {'genres': g}, em, 'ebook_genres825', written=(w_ := {})):
                    if not w_.get('_undone'): continue  # ABS did not take it: again next run
                    g = []
                elif not dry: m['genres'] = g
            if g: st['genres825'] = st.get('genres825', 0) + 1; logging.info(f"   📕 '{m.get('title')}': genres from Audible's categories: {g}")
        except Exception as e: logging.warning(f"   📕 '{m.get('title')}': genres not written ({type(e).__name__}: {e})"); continue
        if not dry: s_['ag'] = now


def tiein823(it, rule):
    md = it.get('media') or {}; t = [x for x in md.get('tags') or [] if isinstance(x, str)]
    return not {'lock_all', 'lock_tags'} & set(t) and any(rule(x, (md.get('metadata') or {}).get('genres')) for x in t)


def tags_step752(lid, it, dry, st):
    m = (it.get('media') or {}).get('metadata') or {}
    cur = [t for t in (it.get('media') or {}).get('tags') or [] if isinstance(t, str)]
    if {'lock_all', 'lock_tags'} & set(cur): return False
    tw = _AUDIO_BY750.get(('__folder__', folder_key739(it.get('path'))))
    twin_tags = [t for t in (tw[1].get('media') or {}).get('tags') or []] if tw else None
    new = ebook_tags752(cur, twin_tags, m.get('description'), (A.HC_CACHE.get(f"{lid}_{it['id']}") or {}).get('gv'), m.get('genres'))
    if new == cur: return False
    f_ = full(it['id']); em = f_['media']['metadata']
    if not A.abs_update(it['id'], f"{lid}_{it['id']}", m.get('title'), {}, em, 'ebook_tags752', tags=new, old_tags=cur): return False  # F1661: undone by you, held by the brake: no line and no count, the listing keeps what ABS has
    logging.info(f"   📕 '{m.get('title')}': tags {cur} -> {new}"); st['tags'] = st.get('tags', 0) + 1; it.setdefault('media', {})['tags'] = new
    return not dry
