"""F1111 - F1119 (user 2026-12-23: 'die Prüfliste soll nur enthalten, was sehr, sehr wahrscheinlich richtig ist, aber nicht 100 % sicher'):
what the tool can decide, or what nobody can decide, is no question for the user. Pure rules on the library listing and the kept answers: no
request, no audio, no writes to ABS. A settled entry is not deleted (F758: nothing is skipped silently): audiobooks keep it in review_queue.json
with the status 'noted' (re-checked in every run, open again when the rule no longer holds), e-books in ebook_review_settled.json."""
import difflib
import re
import unicodedata

NOTED = 'noted'
SETTLED_FILE = 'ebook_review_settled.json'
TAKEN_OFF = 'the wrong picture was taken off'  # F1121
PAST_END = 'past the end'  # F1140: candidate of a 'chapters' entry, with the time of the file: a decision about an older file does not hide it
SAME_LIST_S = 3    # chapter starts of the book and of Audible's list (constant)
FEW_CHAPTERS = 5   # with so few starts the share at the pauses proves nothing; a long list that misses the pauses stays a question (F122)
SAME_LENGTH_S = 15  # file and Audible's list: a chapter can be off by that at most (constant)


def fold(s): return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', str(s or '').replace('ß', 'ss')).encode('ascii', 'ignore').decode().lower()).strip('-')


def _words(s): return re.findall(r'\w+', str(s or '').lower())


def series_tail(aud):
    """F1112 (Die Phileasson-Saga - Himmelsturm): the title behind '<series> - ' when the part before it names a series of this very product, else ''."""
    m = re.match(r'^(.{4,}?)\s+[-–—]\s+(\S.*)$', str((aud or {}).get('title_raw') or ''))
    if not m: return ''
    head = f" {' '.join(_words(m.group(1).replace('-', ' ')))} "
    if re.fullmatch(r'(?i)(?:(?:band|teil|folge|buch|book|vol(?:ume|\.)?|part|episode)\s*)?[\divxlc.]+', m.group(2).strip()): return ''  # 'Saga - Band 5' names no book
    names = [' '.join(_words(str(s.get('name') or '').replace('-', ' '))) for s in ((aud.get('meta_raw') or {}).get('series') or []) if isinstance(s, dict)]
    return m.group(2).strip() if any(len(n) >= 4 and f' {n} ' in head for n in names) else ''


def hardcover(x, kept, aud):
    """F1112: an open 'hardcover' entry -> (reason, ask Hardcover again?) or None. kept = the book's stored Hardcover entry, aud = its Audible product."""
    slug, why = str(x.get('candidate') or '').rstrip('/').rsplit('/', 1)[-1], str(x.get('reason') or '')
    if not slug: return None
    if (kept or {}).get('slug') == slug: return 'the book has this Hardcover book now', False
    if 'other number of the same series' in why or 'other volume' in why: return 'refused: Hardcover\'s book is another volume of the series', False
    if 'author ✓' in why and (t := fold(series_tail(aud))) and re.sub(r'-(?:19|20)\d\d$', '', slug) == t:
        return "the same title behind the series name, the same author: taken with the next Hardcover answer", True
    return None


def whole_text(status, dur):
    """F1360: the chain has read the whole text of the book in THIS file. Its answer stays for good since 2026-12-24 and carries the length of the file it read ('dur', seconds): a
    length more than 0.5 % away is another file (the same limit as in the chain's status_keep.py). An answer without a length counts as before."""
    if not (isinstance(status, dict) and status.get('status') == 'complete' and dur): return False
    d = status.get('dur'); return not (isinstance(d, (int, float)) and d > 0) or abs(d - dur) <= 0.005 * d


def proven_complete(x, dur, status, known=()):
    """F1120 (The Magicians' Guild, chain status 'complete' since 2026-12-23: the whole text of the e-book is read in the file): 'incomplete' / 'too_long' is
    answered. The chain dropped its status with the order (until F1360), so the length of the proven file stays on the entry ('proved', known = the lengths on the
    book's entries): another file is a question again. -> that length or None."""
    if x.get('kind') not in ('incomplete', 'too_long') or not dur: return None
    if whole_text(status, dur): return round(dur)
    return next((p for p in known if isinstance(p, (int, float)) and abs(p - dur) <= 2), None)


def audio(x, md, asin, kept, names_alike, proved=None):
    """F1113 / F1114: why an entry of the audiobook list is no question for the user, or None. md = the book's listing metadata (series = [(name,
    number)]), asin = its ASIN now or in the last result, kept = its stored Hardcover entry."""
    kind, cand, why = x.get('kind'), str(x.get('candidate') or ''), str(x.get('reason') or '')
    if proved: return 'the file is complete: the whole text of the book is read in it (checked by the audiobook chain)'
    if kind == 'chapters' and cand in ('no chapters', 'a single chapter') and not asin:
        return 'no Audible product of this recording is known, so nobody has its chapters: looked for again with every search for its ASIN'
    if kind == 'duplicate_file':
        return 'only the listing of ABS is wrong (one file listed twice); the file is fine and is counted once here'
    if kind == 'asin' and re.match(r'ASIN belongs to another .*no safe replacement was found', why):
        return 'known: the ASIN is of another recording, Audible does not sell this one; nothing is taken from it'
    if kind == 'series' and why.startswith('Hardcover lists this series, Audible has none'):
        return 'a series only Hardcover names, with no other volume here: not taken'
    if kind == 'series' and (m := re.match(r'^folder (\S+) / Audible #', cand)):
        sp = (kept or {}).get('sp') or []
        try: same = len(sp) == 2 and sp[1] is not None and float(sp[1]) == float(m.group(1))
        except (TypeError, ValueError): same = False
        if same and any(q and re.fullmatch(r'\d+(?:\.\d+)?', str(q)) and float(q) == float(m.group(1)) and names_alike(n, sp[0]) for n, q in md.get('series') or []):
            return f"#{m.group(1)} is right: the book folder, ABS and Hardcover agree, Audible counts otherwise"
    return None


def audible_list(chs, aud, dur):
    """F1113 (Dragonflight, The Collectors: 'its chapters sit at only 0 % of its pauses'): the book's chapters ARE Audible's list of this ASIN (at most 5
    chapters, every start within 3 s) and the file is as long as that list (15 s): a chapter is off by some seconds at most, nobody can
    place it better by hand - no question."""
    a = [c for c in ((aud or [None])[0] or [])]
    if not dur or not 2 <= len(a) <= FEW_CHAPTERS or len(a) != len(chs or []): return False
    try:
        return abs(max(float(c[0]) + float(c[1]) for c in a) - float(dur)) <= SAME_LENGTH_S and \
            all(abs(float(c[0]) - float(o.get('start') or 0)) <= SAME_LIST_S for c, o in zip(a, chs))
    except (TypeError, ValueError, IndexError): return False


def same_text(a, b):
    """F1115: the same description as a WHOLE ('The Weirkey Chronicles': only the first lines, about the series, are the same)."""
    wa, wb = _words(a), _words(b)
    return bool(wa and wb) and (wa == wb or difflib.SequenceMatcher(None, wa, wb, autojunk=False).ratio() >= 0.9)


RE_OWN_TAIL = re.compile(r'(?is)<(p|div|br|b|strong)\b[^>]*>(?:\s*<[^>]+>)*\s*(?:A Note from (?:the )?Author\b|Other (?:[A-Z]\w+ )?books by [A-Z])')


def own_tail(html):
    """F1115 (Field of Dishonor: 'A Note from Author David Weber' about the narrator; The Alloy of Law: 'Other Tor books by ...'): the text before the
    publisher's closing block, open tags closed; '' when there is none."""
    h = str(html or ''); m = RE_OWN_TAIL.search(h)
    if not m: return ''
    return _closed(h[:m.start()].rstrip())


def _closed(out):
    for t in ('i', 'b', 'em', 'strong', 'u', 'p', 'div'):
        out += f'</{t}>' * max(0, len(re.findall(rf'(?i)<{t}\b[^>]*>', out)) - len(re.findall(rf'(?i)</{t}>', out)))
    return re.sub(r'(?i)<(p|div|b|i|em|strong)\b[^>]*>\s*</\1>', '', out).strip()


RE_READER = re.compile(r'\b[A-ZÄÖÜ][\w-]+ [A-ZÄÖÜ][\w-]+ liest\b|\b[Ww]ith [A-Z][\w.-]+ (?:[A-Z][\w.-]+ )?[A-Z][\w-]+ narrating\b')
RE_SENTENCE = re.compile(r'(?<=[.!?…])["”“»’)]?(?:\s*<[^>]+>)*\s+(?=["“„»\'‘(]?[A-ZÄÖÜ<])|(?:</p>|<br\s*/?>)\s*')


def reader_tail(html):
    """F1120 (Die Wiederkehr des Königs: 'Gert Heidenreich liest auch den dritten Teil ... Er erzählt von Frodo ...' stood after the cut; The Infinite Extent:
    'With Ray Porter narrating, ...'): the text before the first sentence of its second half that names the reader, open tags closed; '' when there is none."""
    h = str(html or ''); m = RE_READER.search(h, len(h) // 2)
    if not m: return ''
    at = max([x.end() for x in RE_SENTENCE.finditer(h, 0, m.start())] or [0])
    return _closed(h[:at].rstrip()) if at >= len(h) // 3 else ''


def plain_words(html): return ' '.join(_words(re.sub(r'<[^>]+>', ' ', str(html or ''))))


def foreign_owner(text, own, others):
    """F1120 (A Dream of Wings & Flame by Cale Plamann with 'The twelfth Discworld novel -- It seemed an easy job', the text of Witches Abroad): -> (the other
    book's title, sure?) when a book of ANOTHER author carries this very text, else None. Sure = the text names that book's title or series and never this one's.
    own / others = (title, series names, {author keys}, text as lower-case words with one blank between: plain_words()), [the same of the other books]."""
    w = text.split(); t = text
    if len(w) < 30: return None
    probes = [' '.join(w[int(len(w) * p):][:7]) for p in (0.3, 0.45, 0.6, 0.75)]
    names = lambda b: [n for v in (b[0], *b[1]) if len(n := ' '.join(_words(v))) >= 5]
    for b in others:
        if not own[2] or not b[2] or own[2] & b[2]: continue
        if sum(p in b[3] for p in probes) < 3: continue
        z = b[3].split(); run = {tuple(z[i:i + 5]) for i in range(len(z) - 4)}
        if sum(tuple(w[i:i + 5]) in run for i in range(len(w) - 4)) < 0.8 * (len(w) - 4): continue
        said = lambda v: any(f' {n} ' in f' {t} ' for n in v)
        return b[0], said(names(b)) and not said(names(own))
    return None


def ebook(kind, x, md, *, matched, text=None):
    """F1115 / F1116: an entry of the e-book list -> ('gone', why) = no longer true, (NOTED, why) = nothing to decide, None = stays. md = listing metadata,
    matched = the book has a Hardcover book, text = (fine, shared, wrong language, plain text) of the description now."""
    why = str(x.get('reason') or '')
    if kind == 'hardcover':
        if matched: return 'gone', 'the book has a Hardcover book now'
        return NOTED, 'no sure Hardcover book: none is taken, asked again when the book is due'
    if kind == 'twin': return NOTED, 'the audiobook is another book or volume: nothing is taken from it'
    if kind == 'cover' and TAKEN_OFF in why: return NOTED, 'the wrong picture is gone, a right one is searched again by itself (F954)'
    if kind == 'cover' and 'cover WRONG' not in why: return NOTED, 'no better picture anywhere: searched again by itself (F954)'
    if kind == 'description' and text:
        fine, shared, foreign, plain = text
        if not plain: return 'gone', 'the text is gone'
        if fine and not shared: return 'gone', 'the text of today is fine'
        if foreign: return None
        return NOTED, 'one text for several volumes, no source has another' if shared else 'no source has a better text; the text of today stays'
    return None


def split_ebook(entries, judge):
    """-> (open entries, settled entries, [(id, status, why)]). judge(id, entry) = ebook()'s answer. Nothing else is changed."""
    open_, settled, log = {}, {}, []
    for k, x in entries.items():
        r = judge(k, x) if isinstance(x, dict) else None
        if not r: open_[k] = {a: b for a, b in x.items() if a != NOTED} if isinstance(x, dict) else x; continue
        log.append((k, *r))
        if r[0] == NOTED: settled[k] = {**x, NOTED: r[1]}
    return open_, settled, log


def attested_series(x, aud):
    """F1117 (And Another Thing... in Hitchhiker's Guide): Audible's product of this very book names the series with this number - a volume by another author
    is no question. aud = [(series, number)]."""
    n = lambda s: ' '.join(_words(s))
    num = lambda q: (re.findall(r'\d+(?:\.\d+)?', str(q or '')) or [''])[0]
    return any(n(s) and n(s) == n(x.get('series')) and num(q) == num(x.get('sequence')) for s, q in aud or [])


def two_volumes(a, b, pa, pb):
    """F1117 (So I'm a Spider, So What? 10 and 14, both 463 min): two files of the same length are no copy when their titles carry other volume numbers and
    Audible lists each one's own ASIN with exactly that length (2 min). pa / pb = (asin, series, runtime in seconds)."""
    num = lambda r: re.findall(r'\d+', str(r.get('title') or ''))
    fits = lambda r, p: bool(p and r.get('asin') and p[0] == r['asin'] and len(p) > 2 and p[2] and abs(float(p[2]) - float(r['duration'])) <= 120)
    return a.get('asin') != b.get('asin') and bool(num(a) and num(b)) and num(a) != num(b) and fits(a, pa) and fits(b, pb)


def attested_audience(field, value, ladders, unnamed, theme, key):
    """F1117: Audible's own categories of THIS product name the audience / the film tie-in: F626 (the user's rule) keeps it, so there is no question."""
    lads = [l for l in ladders or [] if l]
    if not lads: return False
    if field == 'genres': return key(value) not in unnamed(lads) and key(value) in unnamed([['?']])
    names = [n if isinstance(n, str) else (n or {}).get('name') or '' for l in lads for n in l or []]
    return any(key(theme(n) or '') == key(value) for n in names if n)
