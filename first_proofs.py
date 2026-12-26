"""F1470 - F1485 (2026-12-25, 293 fresh books of the raw-import bench, the ones that were still wrong after their first run): proofs the tool already had in its hands and did not use. Pure rules, no request, no write; the
callers are abs_ratings (first_people1430), ebook_meta (tail1320, title_rules743, series_fix732, co_pass889, fixed_series_pass860, first_series_pass1323). Without a proof every function answers "nothing"."""
import re
import first_run as FR
import first_credits as FC  # F1643

_k, _q, _f, _num, _real = FR._k, FR._q, FR._f, FR._num, FR._real
_KIND1474 = {'trilogy', 'trilogie', 'duology', 'dilogie', 'tetralogy', 'tetralogie', 'quartet', 'quintet', 'cycle', 'zyklus', 'chronicles', 'chroniken', 'novels', 'books', 'romane', 'reihe', 'series', 'saga', 'serie'}
_LITTLE = {'the', 'a', 'an', 'der', 'die', 'das', 'ein', 'eine'}
_bare = lambda x: [w for w in _k(x) if w not in _LITTLE and w not in _KIND1474]


# ------------------------------------------------------------------------------------------------ people
def label_series2030(title, folder, no, series, key, held):
    """F2030 ('Ella 14 - Ella und das Abenteuer im Wald' in 'Ella/14 - ...' with the file's series 'Parvela Reihe' #21; 'Breathless Magic (Star-Crossed Book 6.5)' without any series): the file's own title and the folder of the import chain name the same
    series AND number, only the series field says something else or nothing. The title is cut in the same step and nobody could know it afterwards. A series of the file that another e-book has (held(name) > 0) stays beside it.
    A light novel in its folder without a series ('I'm the Evil Lord ...!, Vol. 7') is the same. -> the new list or None"""
    no = re.sub(r'\.0$', '', str(no or '')).lstrip('0') if '.' not in str(no or '') or str(no).endswith('.0') else str(no)
    if not no or not re.fullmatch(r'\d{0,3}(?:\.\d+)?', no) or len(key(folder)) < 4 or any(key(n) == key(folder) for n, _ in series or []): return None
    words = [w for w in re.split(r'[\W_]+', str(folder).lower()) if w]
    if words and words[-1] in ('series', 'reihe', 'saga') and len(words) > 1: words = words[:-1]
    t = re.sub(r'[’\']', "'", str(title or '').lower()); words = [re.escape(w) for w in words]
    hit = re.search(r"(?<!\w)" + r"[\W_]+".join(words) + r"(?:\W+(?:series|reihe|saga))?\W+(?:(?:book|band|buch|teil|vol|volume|bd|nr|no)\W+)?0*" + re.escape(no) + r"(?![\w]|\.\d|\s*(?:[-–—&+]|bis|to|and|und)\s*\d)", t)  # review: 'World End Book 1-3' is the omnibus
    return [(n, q) for n, q in series or [] if held(n) > 0] + [(folder, no)] if hit else None


def same_name2026(a, b):
    """F2026 review: two names of one series: only case, articles, a bracket ('(Publication Order)', '(New Series)'), a sign and the shop's words 'Series' / 'A ... Novel' differ. 'Saga', 'Cycle', 'Trilogy' are content: 'Riftwar Saga' (four books) is a part of
    'Riftwar Cycle', and its volumes 1 to 4 have the same numbers in both."""
    def k(n):
        n = re.sub(r"[®™'’`]", '', re.sub(r'\s*[\[(][^\[\]()]*[\])]', '', str(n or '').lower()))
        return [w for w in re.findall(r'[^\W_]+', n) if w not in ('the', 'a', 'an', 'der', 'die', 'das', 'series', 'serie', 'reihe', 'novel', 'novels', 'mystery', 'mysteries', 'thriller', 'thrillers')]
    return bool(k(a)) and k(a) == k(b)


def library_count2026(aud, mine, library, names, members, title):
    """F2026 ('Dragongirl': Audible has it in 'Dragonriders of Pern (New Series)' #22, 'Pern Novels [chronological order]' #8 and 'Pern Novels [publication order]' #21; the library calls that last count 'Pern'): a new book joins the library's series
    when Audible's own list of its series gives three or more of the library's volumes exactly the numbers they have here, and hardly any another, AND the two names are the same but for the shop's words (same_name2026).
    Of Audible's other series of the book one goes only when its name has the library's in it and two or more volumes here are in its list without having it: another count nobody uses here. The book's own sub-series ('The Empire Trilogy') stays.
    aud = Audible's series of the book ([{name, part, asin}]), mine = its series field, library = {series: [(ASIN, number, title)]} of the author, names = all series names of the library (lower case), members(asin) -> [(ASIN, number, title)] or None
    -> (Audible's series under the library's names, the field without Audible's other counts, the reason) or None"""
    q = lambda x: re.sub(r'\.0$', '', str(x or '').strip()); low = lambda x: str(x or '').strip().lower()
    lib = {s: b for s, b in library.items() if sum(bool(a and q(n)) for a, n, _ in b) >= 3}
    if not lib or any(low(x.get('name')) in names for x in mine or []): return None
    hits, lists = {}, {}
    def list_(x):
        if x['asin'] not in lists: lists[x['asin']] = {a: q(n) for a, n, *_ in members(x['asin']) or [] if q(n)}
        return lists[x['asin']]
    for x in aud:
        if not (q(x.get('part')) and x.get('asin')) or low(x.get('name')) in names: continue
        for s, b in lib.items():
            if not same_name2026(x.get('name'), s): continue
            both = [list_(x)[a] == q(n) for a, n, _ in b if a in list_(x) and q(n)]
            if sum(both) >= 3 and both.count(False) * 10 <= sum(both) and not any(q(n) == q(x['part']) and low(t) != low(title) for _, n, t in b): hits[s, q(x['part'])] = (x['name'], sum(both))
    if len(hits) != 1: return None
    (s, n), (was, k) = next(iter(hits.items())); here = {a for a, _, _ in lib[s] if a}
    other = lambda x: same_name2026(x.get('name'), s) or bool(x.get('asin') and re.search(r'(?<!\w)' + re.escape(low(s)) + r'(?!\w)', low(x.get('name'))) and len(here & set(list_(x))) >= 2)
    gone = {low(x.get('name')) for x in aud if low(x.get('name')) not in names and other(x)}
    return ([{'name': s, 'part': n}, *(x for x in aud if low(x.get('name')) not in gone | {low(s)})], [x for x in mine or [] if low(x.get('name')) not in gone],
            f"Audible's '{was}' #{n} is the library's '{s}': {k} volumes here have the number of that list")


def file_roles2024(authors, bare, aud, key):
    """F2024: who the file credits as translator, illustrator or for a foreword, while others stand there without a role, is no author, when Audible's list is the same people without the roles. Editors stay (F678: they are a collection's authors).
    authors = as in the file, bare = without the roles, aud = Audible's names, key = name_key -> (bare, aud) without them"""
    ro = {key(b) for a, b in zip(authors, bare) if isinstance(a, str) and re.search(r'(?i)\s[-–—]\s*(?:translat|übersetz|illustrat|foreword|afterword|introduction|vorwort|nachwort)\w*$', a)}
    ro -= {key(a) for a in authors if isinstance(a, str)}  # review: who stands there without the role, too, is an author
    if not ro or all(key(b) in ro for b in bare) or sorted(map(key, bare)) != sorted(map(key, aud)): return bare, aud
    return [x for x in bare if key(x) not in ro], [x for x in aud if key(x) not in ro]


def any_language2025(title, narrators):
    """F2025 ('Drachenhaut' by Kevin McLaughlin, 'Schwarzlicht'): one or a few words without any function word name no language, and the English stores have nothing. With a narrator to compare (author, runtime and language are checked as well) the
    German store is asked, too; 'Behind the Mask' is English. -> bool"""
    ws = re.findall(r"[a-zäöüß']+", str(title or '').lower())
    return bool(narrators) and bool(ws) and len(''.join(ws)) >= 4 and not set(ws) & {'the', 'and', 'of', 'a', 'an', 'to', 'on', 'for', 'with', 'is', 'my', 'your', 'how', 'what', 'from', 'book', 'volume', 'by', 'at', 'i', 'you', 'we', 'not', 'no'}


def parent1912(hc_name, hc_no, series):
    """F1912 ('Magic Tides & Magic Claims', 'Kate Daniels: Wilmington Years' #1-2, got the year of 'Magic Strikes', 'Kate Daniels' #3, which has our title among its alternative ones): the caller knows that only an alternative title
    fits. Hardcover's series is the main series of ours or a part of it, and its number is none of ours: another book. The same series is hc_series_check's case, also when ours has no number there.
    Review: a franchise (umbrella_series692) counts everything its own way: 'Allies' ('Star Wars Legends: Fate of the Jedi' #5) is 'Star Wars Legends' #0 there, 'The Rising Storm' ('Star Wars' #5) 'Star Wars: The High Republic' #7. -> bool"""
    try: h = float(hc_no)
    except (TypeError, ValueError): return False
    a = _k(hc_name); seen = False; wide = __import__('abs_series').umbrella_series692
    if not a or wide(str(hc_name)) or any(_k(n) == a and not re.search(r'\d', str(q or '')) for n, q in series or []): return False
    for n, q in series or []:
        b = _k(n); x, y = _k(str(n or '').split(': ')[0]), _k(str(hc_name or '').split(': ')[0]); r = [float(v) for v in re.findall(r'\d+(?:\.\d+)?', str(q or ''))]
        if not b or not r or wide(str(n)): continue
        if r[0] <= h <= r[-1]: return False
        seen = seen or a != b and (x == a or y == b)
    return seen


def reader1911(authors, narrators, folder, wrote, read, title, hc, aud=(), text=''):
    """F1911 ('Am Abend des Mordes' by 'Håkan Nesser, Dietmar Bär', read by Dietmar Bär; 23 raw imports of the journal, all right): one author too many in a new audiobook's file, and he is its reader. He goes when the author folder is
    another one of the authors who does not read here, and in the library he has written nothing else but reads at least two other books. A co-author who reads himself has written elsewhere or reads nothing else ('Stephen J. Dubner').
    Review: only somebody behind the folder's author goes, never the first name ('Gary Sinise, Marcus Brotherton', read by Sinise, in a folder of the co-writer), and nobody whom the book's text names in one breath with him ('by A and B').
    Proof (owner's check of 'The Angel of Rome': Edoardo Ballerini wrote it with Jess Walter and reads it; Audible and Hardcover both name him): hc, Hardcover's record of this very title (not 'The Angel of Rome: And Other Stories'), rated,
    names the folder's author and not him in any part of an author, and Audible's list (aud), when there is one, does not name him either. No record, no answer: he stays.
    wrote / read: name -> number of the library's books, this one is in both; text: the description. -> the authors or None"""
    if not hc or not hc.get('count') or _k(hc.get('title')) != _k(title): return None
    said = {tuple(_k(x)) for x in [*(hc.get('authors') or []), *(((c or {}).get('author') or {}).get('name') for c in hc.get('contributions') or [] if str((c or {}).get('contribution') or 'Author').lower() != 'narrator')] if x}; told = {tuple(_k(x)) for x in aud or [] if x}
    if tuple(_k(folder)) not in said: return None
    said |= told
    a = [str(x).strip() for x in authors or [] if str(x or '').strip()]; rk = {tuple(_k(x)) for x in narrators or [] if x}; f = tuple(_k(folder))
    if len(a) < 2 or not f or f in rk or f != tuple(_k(a[0])): return None
    w = ' '.join(_k(re.sub(r'<[^>]+>', ' ', str(text or '').replace('&amp;', '&')).replace('&', ' and '))); one = ' '.join(f)
    pair = lambda x: any(f' {p} {c} {q} ' in f' {w} ' for p, q in ((one, ' '.join(_k(x))), (' '.join(_k(x)), one)) for c in ('and', 'und', 'with', 'mit'))
    left = [x for x in a if not (tuple(_k(x)) in rk and wrote(x) <= 1 and read(x) >= 3 and tuple(_k(x)) not in said and not pair(x))]
    return left if len(left) < len(a) else None


def swapped1471(authors, narrators, folder, writes=lambda n: 0, reads=lambda n: 0):
    """F1471 ('The Saga of Tanya the Evil, Vol. 10' in 'Carlo Zen/': the file says author 'Erin Rieman', narrator 'Carlo Zen'): the two fields are swapped. The folder's author stands as the narrator and not as an author, whoever
    stands as the author has written nothing here, and the library knows one of the two in his real part: the folder's as an author or the other one as a reader. Journal: 13 of 13 such files were swapped.
    An author who reads his own book stands in both fields; two who write together (Ann Druyan reads, Carl Sagan is the author) have books of their own. -> (authors, narrators) or None"""
    a, n = [str(x).strip() for x in authors or [] if str(x or '').strip()], [str(x).strip() for x in narrators or [] if str(x or '').strip()]; f = _k(folder)
    if not a or len(n) != 1 or len(f) < 1 or _k(n[0]) != f or any(FR.akin1430(x, folder) for x in a) or any(writes(x) for x in a) or not (writes(folder) or any(reads(x) for x in a)): return None
    # 'Harper Audio' as the author of a book Neil Gaiman wrote and reads: a firm is no reader (people1430 has put the folder's author in), and a folder author who reads books here needs the other one known as a reader
    if any(FR.nobody1430(x, True) for x in a) or reads(folder) and not any(reads(x) for x in a): return None
    return [folder], a


# in front of a name: another deed than writing the book ('Translated by Ken Liu', 'mit einem Vorwort von ...', 'read by ...'; Hardcover credits many of them without a role), or another book's author ('for fans of ...')
_DEED1480 = re.compile(r'(?:\b(?:translat|introduc|edit|illustrat|narrat|read\b|perform|abridg|foreword|preface|afterword|adapt|u?e?bersetz|u?e?bertrag|vorwort|nachwort|einleit|einfue?hr|herausgegeben|illustriert|gelesen|gesprochen)\w*(?: \w+){0,3} (?:by|from|von)|\b(?:fans|readers) (?:of|von))(?: \w+){0,5} $')


def co_proof1480(name, sibs, desc, others):
    """F1480 ('Rama II' without Gentry Lee: 'The Garden of Rama' has both; 'Cosmic Queries' without Neil deGrasse Tyson, whom its own description names): Hardcover credits a further Author of this very book. Second proof: ONE other
    volume of its series carries him beside one of its authors (F889 wanted two), or the book's description names him in full and he has another book here. Whole stock: 23 of 23 and 76 of 76 have him; without
    either only 21 of 45. sibs: such volumes, others: his other titles here. -> bool"""
    w = _k(name); d = f" {' '.join(_k(re.sub(r'<[^>]+>', ' ', str(desc or ''))))} "
    if sibs >= 1: return True
    n = f" {' '.join(w)} "; at = [i for i in range(len(d)) if d.startswith(n, i)] if others and len(w) >= 2 else []
    return bool(at) and not any(_DEED1480.search(d[:i + 1]) for i in at)


# ------------------------------------------------------------------------------------------------ titles
def series_title1474(t, ser, folder):
    """F1474 ("The Night's Dawn Trilogy", #2 of "Night's Dawn" in '02 - The Neutronium Alchemist'): F1397's rule for a title that is the series' name and the word for its kind. From #2 on, one whole number: the omnibus
    ("The Dragon's Blade Trilogy", #1-3) is called like that itself. A folder called like the series says nothing. -> title or None"""
    f = str(folder or '').strip(); b = _bare(t)
    if not b or not _real(f) or FR._numbered(f) or not set(_k(t)) & _KIND1474 or _bare(f) == b: return None
    return f if any(_bare(n) == b and _q(q).isdigit() and int(_q(q)) >= 2 for n, q in ser) and not any(set(_bare(n)) <= set(_k(f)) for n, _ in ser) else None


def own_no1475(tail, ser, folder):
    """F1475 ('Der Herr Der Ringe. 1. Die Gefährten' -> '1. Die Gefährten'): behind the series' name stood the book's own number; the folder has the title without it. -> title"""
    m = re.match(r'^(\d{1,3})\s*(?:[.:)]|\s[-–—])\s*(\D.*)$', str(tail or '').strip())
    return m[2].strip() if m and _q(m[1]) in {_q(q) for _, q in ser} and _k(m[2]) == _k(folder) and _real(m[2]) else tail


def article1476(t, folder, hc):
    """F1476 ('Plantagenets: The Warrior Kings Who Invented England' in 'Dan Jones/The Plantagenets', Hardcover: 'The Plantagenets: The Warrior Kings and Queens Who Made England'): F1380, but the file lost the article. The
    folder and Hardcover's title have it. -> (title, subtitle) or None"""
    h, sep, tail = str(t or '').partition(': '); f = str(folder or '').strip(); fk = _k(f)
    if not sep or len(fk) < 2 or fk[0] not in _LITTLE or _k(h) != fk[1:] or _k(str(hc or '').split(': ')[0]) != fk or not _real(tail) or re.search(r'\d', tail) or FR._numbered(tail): return None
    return f, tail.strip()


def sister_sub1477(t, ser, mates):
    """F1477 ('Silverborn: The Mystery of Morrigan Crow' beside 'Wundersmith' + 'The Calling of Morrigan Crow', 'Hollowpox' + 'The Hunt for Morrigan Crow'): two other volumes of the series have the same formula as their SUBTITLE,
    and none has it behind a colon in the title (a folder name has ' - ' instead). The formula: the last two words or more, one of them a name or word of four letters. The series' own name in front is F1381's and own_title852's case.
    mates [(title, subtitle)] -> (title, subtitle) or None"""
    h, sep, tail = str(t or '').partition(': ') if ': ' in str(t or '') else str(t or '').partition(' - '); w = _k(tail); little = FR._ART | {'novel', 'roman', 'story'}
    if not sep or re.search(r': | - |\d', tail) or not _real(h) or not _real(tail) or len(w) < 3 or FR._numbered(tail) or FR._numbered(h) or any(_bare(n) == _bare(h) or not set(_bare(h)) - set(_bare(n)) for n, _ in ser): return None
    end = lambda x: next((i for i in range(min(len(w), len(x)), 0, -1) if w[-i:] == x[-i:]), 0); ok = lambda x: (i := end(_k(x))) >= 2 and len([y for y in w[-i:] if len(y) >= 4 and y not in little]) >= 1
    vols = {tuple(_k(a)) for a, s in mates if s and ': ' not in str(a) and ok(s)}
    return (h.strip(), tail.strip()) if len(vols) >= 2 and not any(': ' in str(a) and ok(str(a).split(': ', 1)[1]) for a, _ in mates) else None


_SOUND1478 = [set(x) for x in ('iy', 'ck', 'cz', 'sz', 'kq', 'fv', 'vw', 'uv')]


def misspelt1478(name, title, q):
    """F1478 ('Cryptonomicon' with the series 'Criptonomicón' #1, the Spanish edition's): the name of a single novel's 'series' is its title with one letter different, none more ('Dungeoneers' #1 of 'Dungeoneer' is a series); the caller knows that nobody else has the series. Two letters that languages
    write for one sound: 'Awakened' #1 of 'Awakener', 'Dragonborn' #1 of 'Dragonworn' are series whose next volumes are not here yet. -> bool"""
    a, b = _k(name), _k(re.split(r'\s*:\s+', str(title or ''))[0]); d = [(x, y) for x, y in zip(a, b) if x != y]
    return _q(q) in ('', '0', '1') and len(a) == len(b) and len(d) == 1 and len(d[0][0]) == len(d[0][1]) >= 7 and [set(z) for z in zip(*d[0]) if z[0] != z[1]] in [[x] for x in _SOUND1478]


def other_name1485(targets, title, series, alts=()):
    """F1485 ('Rebuild the World: Maine' got Hardcover's 'Rebuild the World: Alaska', score 0.90, and lost it again in the next run): both are '<own series>: <name>' and the names have no word in common - two volumes. Only a
    name says so: a number or label ('Book 2', 'Volume Two') is the volume check's, 'A LitRPG Adventure' a tagline. None of our titles and no alternative title of Hardcover's (or the title of the edition that was asked for by its number) may be the other's name. -> bool"""
    import abs_series as Q
    own = {' '.join(_bare(n)) for n, *_ in series or [] if n and not Q.franchise_series692(n)} - {''}; big = lambda x: {w for w in _k(x) if w not in FR._ART and len(w) > 2}
    def name(x):
        p = str(x or '').split(': '); return p[1].strip() if len(p) > 1 and ' '.join(_bare(p[0])) in own else ''
    real = lambda x: bool(x) and _real(x) and not FR._numbered(x) and not re.search(r'\d', x) and not FR.genre_like(x) and not Q.franchise_series692(x) \
        and not set(_k(x)) & {'novel', 'roman', 'edition', 'ausgabe', 'novella', 'series', 'saga', 'litrpg', 'gamelit', 'complete', 'collection', 'stories', 'chronicles', 'final'}
    h, ours = name(title), [y for x in targets or [] if (y := name(x))]
    # one of the two may hold the other further behind ('Star Wars: The High Republic: Into the Light'), our own title may stand among the targets without the series
    if str(title or '').count(': ') != 1 or not real(h) or not ours or not all(map(real, ours)) or any(big(h) & big(str(x).partition(': ')[2] or x) - set().union(*(set(o.split()) for o in own)) for x in targets if x): return False
    # one name written differently ('Defence' / 'Defense', 'Star Fall' / 'Starfall') is no other name
    if any(__import__('difflib').SequenceMatcher(None, ''.join(_k(h)), ''.join(_k(o)), autojunk=False).ratio() >= 0.75 for o in ours): return False
    return not any(_k(a) in [_k(x) for x in [*targets, *ours]] for a in alts or ())


# ------------------------------------------------------------------------------------------------ series beside the other volumes
def folder_named1860(r, ser, carry, key, umbrella, held, counted, book=lambda: None):
    """F1860 (set frisch9, 3 of 175 new e-books: 'Dragonheart' with the file's 'Pern Pass 3' #4 in 'Pern/20 - ...', 'Sailing to Sarantium' with 'Kay Historical' #4 in 'Sarantine Mosaic/01 - ...', 'The Measure of the Magic' with
    'Shannara' #10 in 'Legends of Shannara/02 - ...'): the file has the numbering of the person who made it. The folder of the import chain and Hardcover's series of this very book name the same
    series AND the same number: the book gets it. (Not always two witnesses: for a missing volume the chain takes the number from Hardcover itself; for the e-book of an audiobook it is the audiobook's.)
    Review: a series of the file goes only when no other book here has it AND Hardcover's list of this very book (book(): kept answer of hc_lists1161) has neither its name nor another series with its number - the first volume of a real
    part ('Harper Hall of Pern' #1 in 'Pern/3 - Dragonsong') looks the same (as in F1592). No list: it stays.
    Hardcover may call it otherwise when it counts four or more of the library's volumes exactly like the library ('Dragonriders of Pern'); then the library must have the folder's name already.
    Measured on the stock: folder and Hardcover agree on 3,486 books, the library has that series on all of them and the number on 3,479; of 24 series of raw files that nobody else had none is in the library today.
    New e-books only (r['hc']). -> (series, reason) or None"""
    sp, no, fs = r.get('hc'), _q(r['no']), str(r['fs'] or '').strip()
    if not r.get('fresh') or not isinstance(sp, (list, tuple)) or len(sp) < 2 or sp[1] is None or not no or not _f(no) or not key(fs) or umbrella(fs) or r.get('omni') or _q(f'{float(sp[1]):g}') != no: return None
    if any(key(n) == key(fs) for n, _ in ser): return None
    names, alien, nos = {}, set(), {}
    for v in carry.values():
        for w, bs in v.items():
            for b, _ in bs:
                if w == r['w'] or b['raw']: continue
                for n, q in b['ser']:
                    if key(n) != key(fs): continue
                    if b['au'] & r['au']: names[n] = names.get(n, 0) + 1
                    else: alien.add(n)
                    nos.setdefault(n, set()).add(_q(q))
    # review: a volume by another author ('The Redemption of Time' of "The Remembrance of Earth's Past", Hardcover and the folder without 'The') takes the one name the library has, never a second spelling
    if not names and alien:
        if len(alien) > 1: return None
        names = {n: 1 for n in alien}
    y = max(sorted(names), key=names.get) if names else ''
    if key(sp[0]) != key(fs):
        if not y: return None
        yes, bad = counted(y.lower(), str(sp[0]).lower()); yes, bad = yes - {r['w']}, bad - {r['w']}
        if len(yes) < 4 or 10 * len(bad) > len(yes) + len(bad): return None
    if not y:
        if re.search(r'[_\[\](){}]', fs): return None  # a folder's way of writing it, no name
        y = fs.replace(' - ', ': ') if ': ' in str(sp[0]) else fs  # review: a folder cannot have the colon ('Star Wars - Thrawn Ascendancy')
        if y.lower() != str(sp[0]).lower() and re.search(r'[:?*"<>|/\\]| - |\.$', f'{sp[0]} {y}'): return None  # other signs it had to leave out: the name is not known
    if not names and re.fullmatch(r'(?i)' + re.escape(str(sp[0])) + r'\s+(?:book )?series', y): y = y[:len(str(sp[0]))]  # F2031 ('Nightlord Series' of the folder, Hardcover 'Nightlord')
    if umbrella(y) or held(y, no, r): return None
    if nos.get(y) == {''}: no = ''  # review: a series that stands without numbers here ('The Cosmere') gets none
    off = [(n, _q(q)) for n, q in ser if not any(w != r['w'] for w in carry.get(n.lower()) or ())]; l = book() if off else None
    off = [n for n, q in off if l and l[1] and not any(set(key(n)) <= set(key(m)) or key(m) and set(key(m)) <= set(key(n)) and key(m) not in (key(fs), key(sp[0])) or q and _q(p) == q and q != no for m, p in l[1])]
    return [(n, q) for n, q in ser if n not in off] + [(y, no)], f"+ '{y}'{no and ' #' + no} (the folder and Hardcover{f', the file' + chr(39) + 's ' + ', '.join(off) + ' goes' if off else ''})"


def more_series(rows, plan, facts=lambda k: {}, lists=None, umbrella=lambda n: False):
    """What first_run.series_plan leaves (rows: its rows after it ran, 'w' = the work; plan: its answer {key: (series, reason)}). facts(key): Hardcover's short facts ('id', 'sp' = [series, number]), lists(ids) -> {id: (title, [(series, number)])}:
    every series Hardcover has for the books, asked only for F1482. No number is given that another book of the series holds; a book whose own first run is not over proves nothing.
    F1473 ('Insurrection' by Thomas M. Reid: 'War of the Spider Queen' #2 in the folder "R.A. Salvatore's War of the Spider Queen", whose other volumes have that name, each by another author): the name with its owner in front.
    F1643 (new books): the same for a name the file has cut ('War of the Spider' #5), when no other book here is called that.
    F1472 ('Straken', #20 of 'Shannara', in 'High Druid of Shannara/03 - ...'): every other volume of the folder has the folder's series, each with its folder's number: the number is that of this folder.
    New books only ('fresh'): 'The Lord of the Rings' and 'Collected Joe Abercrombie' in '01 - ...' stand without a number on purpose. A number the book's own series has already is no second one ('Amplitude', 'Dimension Space' #3 in
    'Multiverse Space/03 - ...'). A series of its own that stands without its number ('Amplitude' again): the folder's may be that one's.
    Two books in one folder with the same number, or one that holds two volumes ('Titan and Greymane'): none. Taking the number off each volume of the stock: 6,696 came back right, none wrong.
    F1481 ('Dragondrums', #3 of 'Harper Hall of Pern', without 'Pern' #6: 1 - 2 - 3 are 3 - 4 - 6 there, no distance holds, F1324): all other volumes of its series are in the wider one, and Hardcover gives the number - its list
    ('Dragonriders of Pern') counts four or more of the library's volumes exactly as the library does and at most one in ten differently.
    F1482 ("On Blue's Waters" without 'Solar Cycle'): all other volumes of its series carry an UNNUMBERED wider series and Hardcover's list of this very book names it. Without Hardcover nothing ('The Frugal Wizard's Handbook' is no
    Cosmere book though all other 'Secret Projects' are). -> {key: (new series, reason)}, plan included"""
    carry, dirs, out, ask = {}, {}, dict(plan), {}
    for r in rows:
        for n, q in r['ser']: carry.setdefault(n.lower(), {}).setdefault(r['w'], []).append((r, _q(q)))
        if r['dir']: dirs.setdefault(r['dir'], {}).setdefault(r['w'], []).append(r)
    key = lambda n: [w for w in FR._w(re.sub(r'\s*\([^()]*\)\s*$', '', str(n))) if w not in FR._ART and w not in ('series', 'saga', 'reihe', 'light', 'novel')]
    ripe = lambda d, r, f=lambda x: x: {w: v for w, v in d.items() if w != r['w'] and any(not f(x)['raw'] for x in v)}
    others = lambda n, r: ripe(carry.get(n.lower()) or {}, r, lambda x: x[0]); no_of = lambda b, n: next((_q(q) for m, q in b['ser'] if m.lower() == n.lower()), None)
    # series_plan makes one work of two books with the same folder and number (audiobook and e-book); within ONE library those are two books: 'The Maid's War' in '03 - ' beside 'Poisonwell' #3
    twin = lambda b, r: b['k'] != r['k'] and b['k'].split('_')[0] == r['k'].split('_')[0] and b['t'] != r['t']
    held = lambda n, q, r: any(p == q and (w != r['w'] or twin(b, r)) for w, v in (carry.get(n.lower()) or {}).items() for b, p in v); lang = lambda a, b: not a['la'] or not b['la'] or a['la'] == b['la']
    def several(r, y, no):
        """'Titan and Greymane' (#1-2 in '01 - ...'): the title joins two names, and one of them is another volume here, or the folder goes on with the number after the next."""
        ws = r['t'].split()
        if not r.get('two'): return False
        if any(q != no and b['t'] and b['t'] != r['t'] and set(b['t'].split()) - FR._ART <= set(ws) and not set(b['t'].split()) - FR._ART <= set(key(y)) for v in (carry.get(y.lower()) or {}).values() for b, q in v): return True
        ns = {_f(b['no']) for v in dirs[r['dir']].values() for b in v if b['k'].split('_')[0] == r['k'].split('_')[0] and b['no']} - {None}
        return _f(no) + 1 not in ns and _f(no) + 2 in ns
    owner = lambda y, x: bool((m := re.match(r"(?i)^(.{2,40}?['’]s?)\s+(\S.*)$", str(y))) and key(m[2]) and key(m[2]) == key(x) != key(y)); counts = {}

    def counted(u, h):
        """How Hardcover's series h counts the library's volumes of u: (the same number, another number) in works."""
        if (u, h) not in counts:
            yes, no = set(), set()
            for w, v in (carry.get(u) or {}).items():
                for b, q in v:
                    sp = (facts(b['k']) or {}).get('sp')
                    if q and isinstance(sp, (list, tuple)) and len(sp) > 1 and sp[1] is not None and str(sp[0]).lower() == h and not b['raw']: (yes if _q(f'{float(sp[1]):g}') == q else no).add(w)
            counts[u, h] = (yes, no - yes)
        return counts[u, h]
    for r in rows:
        ser, why = [(n, str(q or '')) for n, q in (plan[r['k']][0] if r['k'] in plan else r['ser'])], []
        if not r['fix'] or not ser or not r['au'] or r.get('rg') or any(umbrella(n) for n, _ in ser): continue
        if x := folder_named1860(r, ser, carry, key, umbrella, held, counted, lambda: (lists([int(i_)]) or {}).get(int(i_)) if lists and str(i_ := (facts(r['k']) or {}).get('id') or '').isdigit() else None): ser, w_ = x; why.append(w_)
        have = lambda n: next((i for i, (m, _) in enumerate(ser) if m.lower() == n.lower()), None); no = _q(r['no'])
        mates = [b for v in ripe(dirs.get(r['dir']) or {}, r).values() for b in v if not b['raw']] if r['dir'] else []
        ys = {n.lower(): n for b in mates for n, _ in b['ser'] if key(n) and key(n) == key(r['fs']) and not umbrella(n)}
        if len({b['w'] for b in mates}) >= 2 and len(ys) == 1 and no and _f(no) and all(no_of(b, y_ := next(iter(ys))) and lang(b, r) for b in mates):
            y = ys[y_]; i = have(y); free = not held(y, no, r) and not any(twin(b, r) and _q(b['no']) == no for b in (dirs[r['dir']].get(r['w']) or []))
            j = next((j for j, (x, q) in enumerate(ser) if _q(q) == no and (owner(y, x) or r.get('fresh') and FC.cut_name1643(x, y) and not any(w != r['w'] for w in carry.get(x.lower()) or ())) and not others(x, r)), None)
            if i is None and j is not None and free: why.append(f"'{ser[j][0]}' -> '{y}' (the name of every other volume in the folder)"); ser[j] = (y, no)
            elif free and r.get('fresh') and key(r['t']) != key(y) and not r.get('omni') and not several(r, y, no) and not any(_q(q) == no for _, q in ser) and not (isinstance(sp := (facts(r['k']) or {}).get('sp'), (list, tuple)) and len(sp) > 1 and sp[1] is not None and key(sp[0]) == key(y) and _q(f'{float(sp[1]):g}') != no) \
                    and (i is not None and not _q(ser[i][1]) or i is None and all(_q(q) for _, q in ser) and all(b['au'] & r['au'] for b in mates) and not any(set(key(y)) <= set(key(n)) and not others(n, r) for n, _ in ser)) \
                    and all(no_of(b, y) == _q(b['no']) for b in mates):
                if i is None: ser.append((y, no))
                else: ser[i] = (ser[i][0], no)
                why.append(f"'{y}' #{no} (the folder's number, as on every other volume in it)")
        for s, qs in list(ser):
            os_ = others(s, r)
            if len(os_) < 2 or not any(b['au'] & r['au'] for v in os_.values() for b, _ in v) or not any(lang(b, r) for v in os_.values() for b, _ in v): continue
            for u in sorted(set.intersection(*({n.lower() for b, _ in v for n, _ in b['ser']} for v in os_.values())) - {s.lower()}):
                i = have(u); name = next(n for v in os_.values() for b, _ in v for n, _ in b['ser'] if n.lower() == u)
                if i is not None and _q(ser[i][1]) or umbrella(name) or key(name) == key(s) or not set(others(name, r)) - set(os_): continue
                nos = {no_of(b, u) for v in os_.values() for b, _ in v} - {None}; f = facts(r['k']) or {}; sp = f.get('sp')
                if '' not in nos:
                    if not isinstance(sp, (list, tuple)) or len(sp) < 2 or sp[1] is None or key(sp[0]) == key(s) or _f(f'{float(sp[1]):g}') in (None, 0.0): continue
                    p = f'{float(sp[1]):g}'; yes, bad = counted(u, str(sp[0]).lower()); yes, bad = yes - {r['w']}, bad - {r['w']}
                    if len(yes) < 4 or 10 * len(bad) > len(yes) + len(bad) or held(u, p, r): continue
                    if i is None: ser.append((name, p))
                    else: ser[i] = (ser[i][0], p)
                    why.append(f"+ '{name}' #{p} (every other volume of '{s}'; Hardcover's number, it counts {len(yes)} volumes here the same way)")
                elif nos == {''} and i is None and lists and str(f.get('id') or '').isdigit(): ask[r['k']] = (r, s, name, int(f['id']))
        if why: out[r['k']] = (ser, '; '.join([*([plan[r['k']][1]] if r['k'] in plan else []), *why]))
    got = lists(sorted({x[3] for x in ask.values()})) if ask else {}
    for k, (r, s, u, h) in ask.items():
        if any(key(n) == key(u) for n, _ in (got.get(h) or ('', ()))[1]):
            ser = [(n, str(q or '')) for n, q in (out[k][0] if k in out else r['ser'])] + [(u, '')]
            out[k] = (ser, '; '.join([*([out[k][1]] if k in out else []), f"+ '{u}' (every other volume of '{s}', and Hardcover's list of this book)"]))
    return out
