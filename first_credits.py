"""F1640 - F1645 (2026-12-25, set frisch6, 300 fresh books): who stands in the author field of a new e-book and is no author of it, and series names of the file that are another count or a cut name.
Pure rules; callers: ebook_meta (people_pass871 -> credits_pass1640, series_fix732), first_proofs.more_series, abs_ratings (book step)."""
import html, re, unicodedata
import first_run as FR

_DAY = r'(?: \d{4})?(?: ?[-–] ?(?:\d{4})?)?'
# the deed in front of the name: 'Translated from the Dutch by X', 'Cover art by X', 'Illustrations copyright © 2019 by X', 'nach der Übers. v. X', 'Aus dem Englischen von X', 'Deutsch von X'; between deed and 'by' at most six words, no other line
_DEED = {'translator': r'(?:translat(?:ed|ion)|rendered into english|ubersetz(?:t|ung)|ubers|ubertragen|ubertragung|(?:ins deutsche|deutsch)|aus dem (?:\w+ )?\w+(?:ischen|englischen))',
         'illustrator': r'(?:illustrat(?:ed|ions?|or)|(?:cover|jacket|interior|title page) (?:and \w+ )?(?:art(?:work)?|illustrations?|design|painting|images?)|artwork|drawings|illustriert|illustrationen|(?:umschlag|titel|cover)(?:illustration(?:en)?|gestaltung|bild|zeichnung|design)|zeichnungen)',
         'foreword': r'(?:foreword|introduction|introduced|afterword|preface|vorwort|nachwort|einleitung)'}
_OF = {'translator': r'(?:translator|ubersetzer(?:in)?|trans)', 'illustrator': r'(?:illustrator(?:in)?|cover artist|artist)', 'foreword': r'(?:writer of (?:foreword|introduction|afterword|preface|added commentary))'}
# words between the deed and 'by': not 'Translation of the novel by X', 'Cover based on the characters by X' - there X is who wrote it
_GAP = r'(?: (?!(?:of|des|based|novel|story|stories|roman|works?|text)\b)[^\s¶,;|]+){0,6}?'
# a line '... by X' that says none of these lets him write or edit: 'Edited by A and X', 'The Long Night by X'
RE_NO_PEN1640 = re.compile(r'translat|illustrat|cover|jacket|\bart\b|artwork|design|draw|\bmaps?\b|photo|paint|image|picture|fore ?word|introduc|afterword|preface|\bnotes?\b|ubersetz|\bubers|ubertrag|deutsch|aus dem|umschlag|titel|zeichn|bild|karte|gestalt|vorwort|nachwort|einleitung|lektor|typeset|layout|format|proof|copy ?-?edit|narrat|gelesen')
RE_PICTURES1640 = re.compile(r'(?i)\b(?:comics?|manga|graphic|picture ?books?|juvenile|children|kinder\w*|bilderb\w*)\b')


def _flat(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', str(s or '').translate({0xdf: 'ss', 0xf8: 'o', 0xd8: 'o', 0x142: 'l', 0x141: 'l'})) if not unicodedata.combining(c))  # as fold_accents: the program itself is not imported a second time
    return re.sub(r'\s+', ' ', s.lower().replace('.', ' ')).strip()


def lines1640(text):
    """The first pages (ebook_meta.epub_text889) as one line of folded text, '¶' = a new line; the file's own description is no title page."""
    raw = str(text or '').partition('<!--dc:description-->')[0]
    b = re.sub(r'(?i)</?(?:p|div|h\d|li|br|td|tr|title|head|body|html|section|header|blockquote|center|hr)\b[^>]*>', ' ¶ ', raw.replace('¶', ' '))
    return re.sub(r'(?:¶ ?)+', '¶ ', _flat(html.unescape(re.sub(r'<[^>]+>', ' ', b))))


def deed1640(text, name):
    """F1640 ('Alice im Wunderland' by 'Lewis Carroll, Antonie Zimmermann'; the file calls both 'aut', its first page 'nach der Übers. v. Antonie Zimmermann'): what the first pages say this person did, when it is nothing but a translation, pictures or a
    foreword. The library record counts, too ('Kawahara, Reki, author | abec, 1985- illustrator'). One line that lets him write ('Written and illustrated by X', 'by X', 'X, author', his name alone on a line, 'A and X') -> ''. -> role or ''"""
    b = lines1640(text) if '<' in str(text) else _flat(text); w = _flat(name).split()
    if not w or len(''.join(w)) < 4: return ''
    x = re.escape(' '.join(w)); inv = rf'{re.escape(w[-1])}, {re.escape(" ".join(w[:-1]))}' if len(w) > 1 else x; end = r'(?![\w-])' + ('' if len(w) > 1 else r'(?= ?(?:[¶,;:()|/&]|and\b|und\b|$))'); got, seen = set(), []
    for role, deed in _DEED.items():
        for m in re.finditer(rf'(?<!\w){deed}{_GAP}(?: ¶)?(?: ?:| (?:by|von|v|durch))(?: ¶)? (?:[^¶;|/]{{2,40}}?(?: and| &| und|,) )?({x}){end}', b):
            if re.search(r'(?:written|story|stories|text|words|novel|told|created|erzahlt|geschrieben|geschichte)(?: ?,| and| &| und)+ $', b[max(0, m.start() - 25):m.start()]): return ''  # 'Written and illustrated by X'
            got.add(role); seen.append(m.span(1))
    for role, of in _OF.items():
        for m in re.finditer(rf'(?<!\w)({x}|{inv}),?{_DAY},? \(?{of}\b', b): got.add(role); seen.append(m.span(1))
    if not got: return ''
    for m in re.finditer(rf'(?<!\w)(?:{x}|{inv}){end}', b):
        if any(a <= m.start() < z for a, z in seen): continue
        pre, post = b[max(0, m.start() - 40):m.start()], b[m.end():m.end() + 30]
        if re.match(rf',?{_DAY},? \(?(?:co-?)?(?:author|autor|verfasser|editor|herausgeber|hrsg)', post) or re.search(r'(?:^|¶|\bwritten|\bnovel|\bstory|\bbook|\broman|\btext|\bwords|\bauthors?) ?(?:by|von|:) (?:¶ )?$', pre) or re.search(r'¶ $|^$', pre) and re.match(r' ?(?:¶|$)', post) \
                or re.search(r'(?<!\w)(?:text )?(?:copyright )?© ?\d{4} (?:by )?$', pre) and 'illustrat' not in pre: return ''
        line = b[b.rfind('¶', 0, m.start()) + 1:m.start()]; by = list(re.finditer(r'(?<!\w)(?:by|von) ', line))
        if by and len(line) - by[-1].end() <= 60 and not RE_NO_PEN1640.search(line[max(0, by[-1].start() - 60):]): return ''
    return min(got, key=list(_DEED).index)


def off1640(names, folder, text, page=lambda rest, name: 0, hc=(), kept=lambda n: False, genres=(), key=lambda n: _flat(n)):
    """F1640: the authors without those the first pages know only by another deed (deed1640). Never the folder's author, never the last one, nobody Hardcover's record of this book credits as author (hc) or whom another book of this author here has as
    co-author (kept). The artist of a comic, a picture or children's book may be half of it ('The Gruffalo': the genres say so): he stays, a translator does not. page(rest, name): title_page1190, side by side as authors = stays. -> new list or None"""
    fw = {key(folder)}; out = list(names)
    if len(out) < 2 or not any(key(n) in fw for n in out): return None
    for n in names:
        if key(n) in fw or key(n) in {key(h) for h in hc or ()} or kept(n): continue
        r = deed1640(text, n)
        if not r or r != 'translator' and any(RE_PICTURES1640.search(str(g)) for g in genres or ()): continue
        rest = [a for a in out if a != n]
        if page(rest, n): continue
        out = rest
    return out if len(out) < len(names) else None


def handle1641(names, folder, mates, text, known=lambda n: False):
    """F1641 ('Duskbound 1' by 'D.E. Sherman, EmergencyComplaints', volumes 2 and 3 stand here by D.E. Sherman alone): the writer's name on the web, ONE word, beside the folder's author with his full name. The owner keeps both where the library
    has both; a new volume follows the others: two or more other volumes of its series are by the folder's author, none names the other one, nor does any page of this book ('Casual Farming' by a guest called 'Actus' would). No text = no answer: both stay.
    known(name): he stands as an author at another book here ('Actus', 'pirateaba'): that is a writer, not the other name of this one.
    mates: the author lists of the series' other volumes. -> new list or None"""
    k = lambda n: re.sub(r'\W', '', _flat(n)); fw = k(folder); out = [n for n in names if k(n) == fw or not re.fullmatch(r'[^\s,]{5,}', str(n).strip()) or known(n)]
    off = [n for n in names if n not in out]
    if not off or len(str(folder).split()) < 2 or not any(k(n) == fw for n in out) or not text: return None
    m = [{k(a) for a in v} for v in mates if any(k(a) == fw for a in v)]
    if len(m) < 2 or len(m) < len(mates) or any(k(n) in v for v in m for n in off): return None
    b = re.sub(r'[^\w¶]', '', lines1640(text)); return None if any(k(n) in b for n in off) or fw not in b else out


RE_PART1704 = re.compile(r'\b(?:illustrat|translat|übersetz|cover|jacket|art\b|artwork|artist|maps?\b|design|photo|foreword|afterword|introduction|preface|vorwort|nachwort|drawings|pictures|narrat|recording|edited|editor|excerpt)')


def holder1704(names, folder, mates, text):
    """F1704 ('Battlemaster' by 'Plum Parrot', the ten other volumes stand here as 'MC Gallup, Plum Parrot'): the pen name on the cover, the real name in the copyright line ('© 2024 by Miles C. Gallup'). The owner keeps both names; a new volume gets them like
    the others. Everything has to be there: only the folder's author on the book, two or more other volumes of its series and ALL of them by the same two, and this book's own copyright line gives the rights to the second one and to nobody else
    ('Honor Road' beside volumes by Kirkham and Ross names other holders). Initials count ('MC' = 'Miles C.'). mates: the author lists of the other volumes. -> the list of the others or None"""
    k = lambda n: re.sub(r'\W', '', _flat(n)); fw = k(folder)
    if [k(n) for n in names] != [fw] or len(mates) < 2 or len({frozenset(map(k, v)) for v in mates}) != 1 or len(mates[0]) != 2 or fw not in map(k, mates[0]): return None
    other = next(n for n in mates[0] if k(n) != fw); w = _flat(other).split()
    if len(w) < 2: return None
    raw = other.replace('.', ' ').split(); ini = [c for r_, f in zip(raw[:-1], w[:-1]) for c in (f if r_.isupper() and len(r_) <= 3 else [f])]  # 'MC' -> m, c; 'Miles' stays a word
    b = re.sub(r'\(c\) ', '© ', lines1640(text)); held = []
    for y in re.finditer(r'(?:©|\(c\)|copyright)[ ©,]*(?:(?:19|20)\d\d[ ,]*)+(?:by )?([^¶]{3,60}?) ?(?:¶|,|all rights|$)', b):
        # the rights to a part of the book ('Illustrations copyright © 2012 by ...', 'Cover art ¶ © 2012 ...', '© 2012 ..., illustrator') are not the rights to the text: such a line proves nothing
        *_, up, pre = ['', *b[:y.start()].split('¶')]; up = up.strip() if not pre.strip() else ''  # the line above only when it is a heading ('Cover art'), not 'Cover design by J Caleb Design'
        if RE_PART1704.search(pre) or len(up.split()) <= 3 and RE_PART1704.search(up) or RE_PART1704.search(b[y.end(1):].split('¶')[0][:25].split('all rights')[0]): continue
        if not re.search(r'\b(?:publish|press|books|inc|llc|ltd|media|house|design|illustrat)', y[1]): held.append(y[1].split())
    if re.search(rf"(?:©|copyright)[ ©,\d]*(?:by )?{re.escape(' '.join(_flat(folder).split()))}(?!\w)", b): return None  # the folder's author holds rights himself ('Text © Isuna Hasekura 2012'): two people
    def he(h):
        if len(h) < 2 or h[-1] != w[-1]: return False
        return len(h) - 1 >= 1 and h[0][0] == ini[0][0] and all(a == b or (len(a) == 1 or len(b) == 1) and a[0] == b[0] for a, b in zip(h[:-1], ini))
    if not held or not all(he(h) for h in held): return None
    form = [tuple(v) for v in mates]; return list(max(sorted(set(form)), key=form.count))


# what Hardcover calls people who made pictures or translated (its 5,789 kept book records, 2026-12-25). 'Contributor' - the second most common of all - is a writer's story in an anthology as well as a cover: it proves nothing, nor do 'Editor', 'Introduction', 'Adapter', 'Creator'
RE_NO_WRITER1642 = re.compile(r'illustrat|cover|artist|penciller|inker|colou?rist|letterer|design|translat')


def shelf_role1642(name, shelf, key):
    """F1642: what Hardcover's own shelf of this person says: [(contributions of one book)]. An illustrator / translator / designer in five or more books, anything else (author, editor, 'Contributor') in at most one of ten -> the role, else ''. No answer (outage) = an empty shelf = ''."""
    no = yes = 0; roles = {}
    for cs in shelf or ():
        r = {str((c or {}).get('contribution') or 'Author').strip().lower() for c in cs or () if key(((c or {}).get('author') or {}).get('name')) == key(name)} - {'narrator'}
        if any(not RE_NO_WRITER1642.search(x) for x in r): yes += 1
        elif r: no += 1; x = min(r); roles[x] = roles.get(x, 0) + 1
    return max(roles, key=roles.get) if no >= 5 and yes * 10 <= no + yes else ''


def silent1642(text, folder, more):
    """F1642: do the first pages name the folder's author (they are pages that name people) and nowhere, not even by the surname, any of the others?"""
    b = f' {re.sub(r"[^a-z0-9]+", " ", lines1640(text))} '; w = lambda n: re.sub(r'[^a-z0-9]+', ' ', _flat(n)).split()
    return bool(w(folder)) and f" {' '.join(w(folder))} " in b and all(w(n) and f' {w(n)[-1]} ' not in b for n in more)


def cut_name1643(x, y):
    """F1643 ('War of the Spider' #5 in the folder "R.A. Salvatore's War of the Spider Queen", file of a shop that cuts the name): x is the beginning of y (y without its owner), two words of its own or more, one or two words short."""
    y = re.sub(r"^\S(?:.{0,38}?)['’]s?\s+(?=\S+\s+\S)", '', str(y)) if re.match(r"(?i)^.{2,40}?['’]s?\s+\S", str(y)) else str(y); a, b = FR._w(x), FR._w(y)
    if a[:1] and a[0] in ('the', 'a', 'an') and b[:1] != a[:1]: a = a[1:]
    return len([w for w in a if w not in FR._ART and w not in ('of', 'and', 'in', 'to', 'der', 'die', 'das', 'und')]) >= 2 and 1 <= len(b) - len(a) <= 2 and b[:len(a)] == a and not any(re.search(r'\d', w) for w in b[len(a):])


def too_many1645(series, aud, size, own=lambda n, z: False):
    """F1645 ('No Quarter': Audible 'The Unification War Trilogy' #2, the file's 'The Expansion Wars Trilogy' #8 stayed beside it, F1321: 'the folder's own count'): a trilogy has no volume 8. One above the size stays: the fourth book of a trilogy is common ('The Bartimaeus Trilogy' #4, 'Night Angel Trilogy' #4), and Audible's entry may be the world around it. The entry goes when Audible's series of this recording, with a whole
    number, stands beside it, and the library itself does not count that way (own(name, size): a finished book here stands above the size, joined on purpose). size(name) -> 3 or 0. -> new list or None"""
    big = lambda s: bool((z := size(str(s.get('name') or ''))) and re.fullmatch(r'\d+(?:\.0+)?', q := str(s.get('sequence') or '').strip()) and float(q) > z + 1)
    at = {str(a.get('name') or '').lower() for a in aud or () if re.fullmatch(r'\d+', str(a.get('sequence') or '').strip())}
    if not any(str(s.get('name') or '').lower() in at and not big(s) and str(s.get('sequence') or '').strip() for s in series): return None
    out = [s for s in series if not big(s) or str(s.get('name') or '').lower() in at or own(s['name'], size(s['name']))]
    return out if len(out) < len(series) else None
