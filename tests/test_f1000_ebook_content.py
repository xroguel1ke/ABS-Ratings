"""F1000-F1006: does the text of an e-book belong to the book? (ebook_content.py) All books and texts here are made up."""
import io, os, random, sys, time, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_meta as E, ebook_content as C
from test_f828_review_package13 import _World, _it, _state

FILL = 'the old road went down to the water and nobody asked where it would end because the evening was long and the lamps were lit again'.split()


def epub(title, author, names=(), front=None, pages=8, words=700, html_title=None, opf='Whatever The Record Says', extra=None, isbn='', drm=False, opf_au=()):
    rnd = random.Random(title); out = {}
    front = [title, 'by', author, f'Copyright © 2011 {author}', f'ISBN {isbn}' if isbn else 'All rights reserved.'] if front is None else front
    out['t.xhtml'] = ''.join(f'<p>{x}</p>' for x in front)
    for i in range(pages):
        w = [rnd.choice(FILL) for _ in range(words)]
        for n in names: w[rnd.randrange(words)] = n
        out[f'c{i}.xhtml'] = f'<h2>Chapter {i + 1}</h2><p>{" ".join(w)}</p>'
    out.update(extra or {})
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('x/content.opf', f'<package><metadata><dc:title>{opf}</dc:title>' + ''.join(f'<dc:creator opf:role="aut">{a}</dc:creator>' for a in opf_au) + '</metadata><manifest>' + ''.join(f'<item id="i{j}" href="{n}"/>' for j, n in enumerate(out)) + '</manifest><spine>' + ''.join(f'<itemref idref="i{j}"/>' for j in range(len(out))) + '</spine></package>')
        if drm: z.writestr('META-INF/encryption.xml', '<encryption><EncryptedData/></encryption>')
        for n, x in out.items(): z.writestr('x/' + n, os.urandom(3000) if drm else f'<html><head><title>{title if html_title is None else html_title}</title><style>p{{}}</style></head><body>{x}</body></html>')
    b.seek(0); return b


def book(i, t, au='Ada Quill', ser=(), d='', **kw): return {**dict(id=i, t=t, sub='', ser=list(ser), au=[au], d=d, lang='English', isbn=None, tw='', folder=''), **kw}


GUNS = book('g', 'The Guns of Tolmarra/Force Nine from Tolmarra', 'Alec Strand', [('Guns of Tolmarra', '0')], 'Keith Mallor and Andreas Stavrou land on Tolmarra. Captain Jensen waits in Kerynth for Dusko Millan.')
FORCE = book('f', 'Force Nine from Tolmarra', 'Alec Strand', [('Guns of Tolmarra', '2')], 'Keith Mallor and Andreas Stavrou are dropped over Zenica, where Neretvan partisans hold out.')
ONE = book('s1', 'The Glass Harbour', ser=[('Saltmarsh', '1')], d='Ilvane Torrick finds the Glasswright of Pellucid Quay.')
TWO = book('s2', 'The Iron Tide', ser=[('Saltmarsh', '2')], d='Ilvane Torrick sails against Captain Morrowgast and the Ferrymen.')
WEB7, WEB8 = (book(f'w{n}', f'The Slow Cleric: Volume {n}', 'Bo Lion', [('The Slow Cleric', str(n))], 'Luciel walks to Neldahl.') for n in (7, 8))
OTHER = book('o', 'A Quiet Orchard', 'Nell Farrow', d='Marguerite Dunmoor keeps bees in Ashcombe.')
LIB = C.Library([GUNS, FORCE, ONE, TWO, WEB7, WEB8, OTHER])
judge = lambda b, *a, **k: C.judge(C.read(epub(*a, **k)), b, LIB)


def test_the_case_text_of_another_book_by_the_same_author():
    r = judge(GUNS, 'Air Marshal Down', 'Alec Strand', ['Smith', 'Jagger', 'Philpott']); assert r['v'] == 'wrong' and "'Air Marshal Down'" in r['why']
    # a place name of the description in the other thriller proves nothing
    assert judge(GUNS, 'Air Marshal Down', 'Alec Strand', ['Smith', 'Kerynth'], words=3000)['v'] == 'wrong'


def test_another_author_with_the_words_of_the_title():  # 'Fight Club 3'
    b = book('c', 'Boxing Night 3', 'Chad Pallant', [('Boxing Night', '3')])
    r = judge(b, 'Hard Mercy', 'x', front=['Copyright © October 2019, Bianca Sommers', 'All Rights Reserved', 'Hard Mercy', 'The Harbour Boxing Night Book 3', 'Bianca Sommers'], html_title='')
    assert r['v'] == 'wrong' and 'Bianca Sommers' in r['why']


def test_another_volume():
    r = judge(TWO, 'The Glass Harbour', 'Ada Quill', ['Ilvane', 'Torrick']); assert r['v'] == 'wrong' and 'The Glass Harbour' in r['why']
    r = judge(WEB7, 'The Slow Cleric: Volume 8', 'Bo Lion', ['Luciel']); assert r['v'] == 'wrong' and 'volume 8, not 7' in r['why']
    k = dict(front=['The Slow Cleric', 'Book Eight', 'Bo Lion']); assert judge(WEB7, 'x', 'Bo Lion', ['Luciel'], html_title='The Slow Cleric, Vol. 8', **k)['v'] == 'wrong' and judge(WEB7, 'x', 'Bo Lion', ['Luciel'], html_title='', **k)['v'] == 'unclear'   # F1133: one proof is none
    assert judge(WEB8, 'The Slow Cleric: Volume 8', 'Bo Lion', ['Luciel'])['v'] == 'right'


def _leftover(opf, n=2, front=('Contents', 'Cover')):
    """Volume 7 whose HTML titles say 'Volume 5' on n of 9 pages (a left-over of the publisher)."""
    f = epub('x', 'Bo Lion', ['Luciel'], front=list(front), html_title='The Slow Cleric', opf=opf); z = zipfile.ZipFile(f); b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as o:
        for i, x in enumerate(z.namelist()): t = z.read(x); o.writestr(x, t.replace(b'<title>The Slow Cleric<', b'<title>The Slow Cleric, Vol. 5<') if 0 < i <= n else t)
    b.seek(0); return C.read(b)


def test_f1133_another_number_on_a_few_pages_is_a_leftover():
    for opf in ('The Slow Cleric, Vol. 7: Mist', 'Whatever', ''): assert C.judge(d := _leftover(opf), WEB7, LIB)['v'] == 'unclear' and C.judge(C.unpack(C.pack(d)), WEB7, LIB)['v'] == 'unclear', opf
    page = ('The Slow Cleric, Vol. 5', 'Bo Lion'); assert C.judge(_leftover('Whatever', 9), WEB7, LIB)['v'] == 'unclear' and C.judge(_leftover('The Slow Cleric, Vol. 7: Mist', 9), WEB7, LIB)['v'] == 'unclear'          # all pages; against the file's own record
    assert C.judge(_leftover('Whatever', 0, page), WEB7, LIB)['v'] == 'unclear' and C.judge(_leftover('Whatever', 9, page), WEB7, LIB)['v'] == 'wrong'                   # the title page alone; both
    far = {**WEB7, 'd': 'Ermengar and Tosk and Wilbrand and Yselda walk to Neldahl.'}; assert [C.judge(_leftover('The Slow Cleric: Volume 7', 9, page), b, LIB)['v'] for b in (WEB7, far)] == ['unclear', 'wrong']   # our title in the record: the names decide
    assert C.judge(_leftover('Whatever', 2, ('The Slow Cleric, Vol. 7', 'Bo Lion')), WEB7, LIB)['v'] == 'right'


def test_f1133_record_of_ours_in_a_clear_other_book():
    for b, a in ((GUNS, ('Air Marshal Down', 'Alec Strand', ['Smith', 'Jagger', 'Philpott'])), (TWO, ('The Glass Harbour', 'Ada Quill', ['Ilvane', 'Torrick'])), (OTHER, ('Other Winter Song', 'Kurt Aldane', ['Bjarne']))): assert judge(b, *a, opf=b['t'])['v'] == 'wrong', b['t']


def test_f1133_a_rank_in_a_motto_is_no_title_page():  # 'Sabbat Martyr': 'Warmaster Slaydo, to an aide', a volume called 'The Warmaster' in the series
    ours = book('m7', 'Halo Pilgrim', 'Dan Abner', [('Grey Company', '7')], 'Colonel Imre and the Lord General lead Tavik and Ruen to Marrow.'); lord = book('m14', 'The Lord General', 'Dan Abner', [('Grey Company', '14')], 'Colonel Imre and Tavik wait for Wessel and Oriol on Urdesk.'); L = C.Library([ours, lord])
    k = dict(html_title='4-Title-Page'); motto = ['ONE', 'The brink of midnight', '— Lord General Slade, to an aide, before Balgard', 'Copyright © Dan Abner', '‘Bad day coming!’ the man cried.']; j = lambda f, **o: C.judge(C.read(epub('x', 'x', ['Imre', 'Ruen', 'Marrow'], front=f, **{**k, **o})), ours, L)['v']
    for f in (motto, ['Lord General Slade had come by the northern road.', 'Dan Abner'], ['The Lord General', 'Copyright held by nobody'], ['The Lord General', 'Dan Abner']):
        for o in ('Halo Pilgrim', 'x'): assert j(f, opf=o) != 'wrong', (f, o)
    for o in ('Halo Pilgrim', 'x'): assert C.judge(C.read(epub('The Lord General', 'Dan Abner', ['Imre', 'Wessel', 'Oriol', 'Urdesk'], opf=o)), ours, L)['v'] == 'wrong'   # the real one, whatever its record says


def test_f1133_record_of_ours_against_one_witness():
    two = {**TWO, 'd': 'Ilvane Torrick sails away.'}; k = dict(front=['The Glass Harbour', 'Ada Quill'], html_title=''); assert judge(two, 'x', 'x', ['Ilvane', 'Torrick'], **k)['v'] == 'unclear' and judge(two, 'The Glass Harbour', 'x', ['Ilvane', 'Torrick'], front=k['front'])['v'] == 'wrong' and judge(two, 'The Glass Harbour', 'x', ['Ilvane', 'Torrick'], front=k['front'], opf='The Iron Tide')['v'] == 'unclear'
    b = {**ONE, 'd': 'Ilvane Torrick finds the Glasswright of Pellucid Quay with Omrud, Zelkin, Harrow, Vintner and Quessel.'}; k = dict(front=['Lamplight Fever', 'by', 'Ada Quill'], html_title='', words=3000)
    assert judge(b, 'x', 'x', ['Omrud'], **k)['v'] == 'unclear' and judge(b, 'Lamplight Fever', 'x', ['Omrud'], front=k['front'], words=3000)['v'] == 'wrong' and judge(b, 'x', 'x', opf='The Glass Harbour', **k)['v'] == 'wrong'


def test_volume_1_is_not_volume_18(): assert C.has('clericvolume1', 'slowclericvolume1') and not C.has('clericvolume1', 'slowclericvolume18') and C.key('Slow Cleric, Vol. 5') == C.key('Slow Cleric Volume 5')


@pytest.mark.parametrize('b, a, k', [
    (ONE, ('The Glass Harbour', 'Ada Quill'), {}),
    (ONE, ('Der Glashafen', 'Ada Quill', ['Ilvane', 'Pellucid']), {}),                                                              # a translation: the names
    (ONE, ('x', 'x', ['Ilvane', 'Pellucid']), dict(front=['Begin'], html_title='Microsoft Word - final')),                            # names nothing itself
    ({**ONE, 'isbn': '978-0-306-40615-7'}, ('Quillwork', 'Ada Quill'), dict(isbn='9780306406157')),                                 # its ISBN
    (TWO, ('The Iron Tide', 'Ada Quill'), dict(front=['The Iron Tide', 'Ada Quill', 'Also by Ada Quill', 'The Glass Harbour', 'A Quiet Orchard'])),
    (book('e', 'Elspeth', d='A young woman in Hartfield.'), ('Works 4', 'x', ['Elspeth']), dict(front=['Begin'])),                    # the title is the heroine
    (book('t', 'Terminal', 'Pete Cline', d='Murdo wakes up.'), ('The Islet', 'x'), dict(front=['A KAV PRESS Book', 'TERMINAL © 2020', 'by Pete Cline'])),   # a left-over HTML title
])
def test_right_books(b, a, k): r = judge(b, *a, **k); assert r['v'] == 'right', r


@pytest.mark.parametrize('b, a, k', [
    (book('u', 'Freiheit', d=''), ('Liberty Road', 'Ada Quill'), {}),                                                  # another title, no description: perhaps the same book
    (book('u', 'Selected Poems', d='Quiet verse.'), ('Lines at Night', 'Ada Quill'), {}),
    (book('u', 'Picture Tale', d='Bobo and Lulu and Zazu and Kiki.'), ('Another Thing', 'Nell Farrow'), dict(pages=1, words=50)),  # hardly any text
    (book('u', 'Harbour Tales Collection', d='', ser=[('Saltmarsh', '1-2')]), ('The Glass Harbour', 'Ada Quill'), {}),   # a collection opens with its first part
])
def test_in_doubt_no_verdict(b, a, k): assert judge(b, *a, **k)['v'] != 'wrong'


def test_sequel_line_and_series_name():
    assert judge(FORCE, 'x', 'y', ['Sam'], front=['THUNDER', 'OVER KERYNTH:', "A Sequel to Alec Strand's", 'Force Nine from Tolmarra'], html_title="Thunder over Kerynth: A Sequel to Alec Strand's Force Nine from Tolmarra")['ev']['title'] == ''
    st = book('n1', 'Star Crew', ser=[('Star Crew Saga', '1')], d='Cal Carver meets Loren.'); nana = book('n5', 'The Cannons of Nana Joan', ser=[('Star Crew Saga', '5')], d='Cal Carver and Loren meet Nana Joan of the Symmorium.')
    d = C.read(epub('x', 'Ada Quill', ['Cal', 'Loren', 'Carver'], front=['STAR CREW', 'by', 'Ada Quill'], html_title='')); assert C.judge(d, nana, C.Library([st, nana]))['v'] == 'unclear'


def test_omnibus_parts():
    part = lambda t: f'<h1>{t}</h1><p>once more</p>'
    both, one = (C.read(epub('Tolmarra', 'Alec Strand', ['Mallor'], extra={f'p{i}.xhtml': part(t) for i, t in enumerate(ts)})) for ts in (['The Guns of Tolmarra', 'Force Nine from Tolmarra'], ['The Guns of Tolmarra']))
    assert C.missing_parts(both, GUNS, LIB) == [] and C.missing_parts(one, GUNS, LIB) == ['Force Nine from Tolmarra']
    box = book('b', 'Saltmarsh Collection', ser=[('Saltmarsh', '1-2')]); assert C.missing_parts(C.read(epub('S', 'Ada Quill', extra={'p.xhtml': part('The Iron Tide')})), box, LIB) == ['The Glass Harbour'] and not C.missing_parts(both, ONE, LIB)


def test_unreadable_and_bombs():
    for f in (io.BytesIO(b'%PDF-1.4'), epub('A', 'B', drm=True)):
        with pytest.raises(C.Unreadable): C.read(f)
    t = time.time()  # pages that would make a careless pattern crawl
    d = C.read(epub('A Tale', 'B C', extra={'a.xhtml': '<' * 400000, 'b.xhtml': '<!--' * 200000, 'c.xhtml': '<h1>' * 100000, 'd.xhtml': '<svg ' * 100000})); assert d['n'] and time.time() - t < 15
    assert C.read(epub('A Tale', 'B C', pages=1, extra={'z.xhtml': 'word ' * 4_000_000}))['n'] <= C.MAX_DOC


def test_digest_gives_the_same_verdict():
    d = C.read(epub('Air Marshal Down', 'Alec Strand', ['Smith', 'Jagger'])); poor = {**GUNS, 'd': '', 'tw': ''}
    assert C.judge(d, poor, LIB)['v'] == 'unclear'
    p = C.pack(d); assert len(p) < 40000 and C.judge(C.unpack(p), GUNS, LIB)['v'] == 'wrong' and C.judge(C.unpack(p), poor, LIB)['v'] == 'unclear'


# ---- the run
class Abs:
    """ABS answers with files; whole or in ranges."""
    def __init__(self): self.files, self.asked, self.status, self.ranges = {}, [], 200, True
    def get(self, url, headers=None, **kw):
        i = url.split('/')[-2]; b = self.files[i]; self.asked.append((i, (headers or {}).get('Range')))
        class R:
            status_code, content, headers = self.status, b, {}
            def close(self): pass
            def __enter__(self): return self
            def __exit__(self, *a): pass
        if (rg := (headers or {}).get('Range')) and self.ranges:
            x, y = map(int, rg[6:].split('-')); R.status_code, R.content, R.headers = 206, b[x:y + 1], {'Content-Range': f'bytes {x}-{y}/{len(b)}'}
        return R()


NOW = int(time.time() * 1000)


@pytest.fixture
def w(monkeypatch, tmp_path):
    def it(i, t, au, desc, days=0, **m):
        x = _it(i, t, au); x[1].update(path=f'/data/media/books/ebooks/{au}/{t}', size=1000, mtimeMs=NOW - days * 86400000, addedAt=NOW - days * 86400000); x[1]['media']['ebookFormat'] = 'epub'
        x[1]['media']['metadata'].update(language='English', genres=['Fantasy'], publishedYear='2000', description=desc, **m); return x
    W = _World(monkeypatch, tmp_path, [it('new', 'The Glass Harbour', 'Ada Quill', ONE['d']), it('bad', 'A Quiet Orchard', 'Nell Farrow', 'Marguerite Dunmoor keeps bees in Ashcombe with Osric Penhallow.'), it('old', 'The Iron Tide', 'Ada Quill', TWO['d'], 90)], {})
    W.abs = Abs(); W.abs.files = {'new': epub('The Glass Harbour', 'Ada Quill').read(), 'old': epub('The Iron Tide', 'Ada Quill').read(), 'bad': epub('Other Winter Song', 'Kurt Aldane', ['Bjarne']).read()}
    full = W.full; monkeypatch.setattr(E, 'full', lambda i: (f := full(i), f['media'].update(ebookFile={'metadata': {'size': len(W.abs.files[i]), 'mtimeMs': W.its[i]['mtimeMs']}}))[0])
    monkeypatch.setattr(A, 'abs_session', W.abs); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['L']); monkeypatch.setattr(A, 'ONLY_ITEMS', None); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'OVERRIDES', {}); monkeypatch.setattr(A, 'LIB_SERIES_NAMES', {'L': set()})
    monkeypatch.setattr(C, 'night', lambda now=None: False); monkeypatch.setattr(E, 'read_opf731', lambda i: ''); monkeypatch.setattr(C, 'MODE', 'auto'); _state(tmp_path, ('new', 'bad', 'old'))
    W.read = lambda: [i for i, r in W.abs.asked]; W.json = lambda n: A.rw_json(str(tmp_path / n)) or {}; W.go = lambda **k: (W.abs.asked.clear(), W.run(**k))[1]; W.mp = monkeypatch
    return W


def test_run_new_books_once_order_and_review_gone_with_the_next_file(w):
    w.go(new_only=True); assert sorted(set(w.read())) == ['bad', 'new']
    o = w.json('faults.json'); assert list(o) == ['L_bad'] and o['L_bad']['kind'] == 'ebook_wrong_file' and o['L_bad']['media'] == 'ebook' and "Other Winter Song" in o['L_bad']['reason']
    assert 'Other Winter Song' in w.json('ebook_review.json')['L_bad|text']['reason']
    w.go(); assert not w.read() and list(w.json('faults.json')) == ['L_bad']                                     # each file once; the finding stays
    w.its['new']['mtimeMs'] += 5000; f = E.full; w.mp.setattr(E, 'full', lambda i: (x := f(i), x['media']['ebookFile']['metadata'].update(mtimeMs=NOW))[0])
    w.go(); assert not w.read()                                                                                  # only the folder was touched
    w.abs.files['bad'] = epub('A Quiet Orchard', 'Nell Farrow').read(); w.its['bad'].update(size=2000)
    w.go(); assert w.read() == ['bad'] and not w.json('faults.json') and 'L_bad|text' not in w.json('ebook_review.json')


def test_run_lock_takes_the_order_away(w): w.its['bad']['media']['tags'] = ['lock_all']; w.go(); assert not w.json('faults.json') and 'L_bad|text' not in w.json('ebook_review.json')


def test_run_description_comes_later(w):  # the digest asks the question, only the file itself answers 'wrong'
    d = w.its['bad']['media']['metadata']; full, d['description'], d['authorName'] = d['description'], '', 'Kurt Aldane'; w.go(); assert 'bad' in w.read() and not w.json('faults.json')
    d['description'] = full; w.abs.status = 500; w.go(); assert w.read() == ['bad'] and not w.json('faults.json')   # not delivered: no order
    w.abs.status = 200; w.go(); assert not w.read()                                                                                                  # tomorrow
    s = w.json(C.FILE); s['books']['L_bad']['w'] = 0; A.rw_json(str(w.tmp / C.FILE), s); w.go(); assert w.read() == ['bad'] and list(w.json('faults.json')) == ['L_bad']; w.go(); assert not w.read()


def test_stock_only_at_night_limited_and_never_in_an_import_run(w):
    w.go(); w.mp.setattr(C, 'night', lambda now=None: True); w.mp.setattr(A, 'ONLY_ITEMS', {'x'}); w.go(); assert not w.read()
    w.mp.setattr(A, 'ONLY_ITEMS', None); w.mp.setattr(C, 'PER_NIGHT', 0); w.go(); assert not w.read()
    w.mp.setattr(C, 'PER_NIGHT', 1500); w.go(new_only=True); assert not w.read()
    w.go(); assert w.read() == ['old'] and w.json(C.FILE)['night']['n'] == 1; w.go(); assert not w.read()


def test_f1133_judged_again_from_the_digest_and_the_order_goes(w):
    m = w.its['bad']['media']['metadata']; m.update(title='The Slow Cleric: Volume 7', authorName='Bo Lion', seriesName='The Slow Cleric #7', description='Luciel walks to Neldahl.'); d = _leftover('')
    w.go(); s = w.json(C.FILE); s['books']['L_bad'].update(v='wrong', why='volume 5, not 7', m='0123456789:2', dg=C.pack(d)); s['tries'] = {w.its['bad']['path']: [s['books']['L_bad']['p']]}; A.rw_json(str(w.tmp / C.FILE), s)
    w.go(); s = w.json(C.FILE); assert not w.read() and s['books']['L_bad']['v'] == 'unclear' and not s['tries'][w.its['bad']['path']] and not w.json('faults.json') and 'L_bad|text' not in w.json('ebook_review.json')
    w.go(); assert not w.read() and w.json(C.FILE) == s


def _stock1132(w, n, secs=0):
    """A pass over n files that are not read for real; each takes secs. -> (Check, clock)"""
    its = []
    for i in range(n): x = {**w.its['old'], 'id': f's{i:03}', 'path': f'/data/s{i:03}'}; its.append(('L', x))
    c = C.Check(A, E, its, [], False); clock = [NOW / 1000]; w.mp.setattr(C, 'MODE', 'all'); w.mp.setattr(C, 'PER_NIGHT', 1500); w.mp.setattr(C.time, 'time', lambda: clock[0])
    def look(k):
        clock[0] += secs; c.books[k] = {'s': c.sig(c.items[k][1]), 'ver': C.VERSION, 'yv': C.YI.VERSION, 'mv': C.SEVERAL, 'nv': C.YI.NAMES, 'o': 1, 'nw': 1, 'v': 'wrong' if k.endswith('7') else 'right'}; c.changed = True
        if k == getattr(c, 'dies', None): raise KeyboardInterrupt
    c.look = look; return c, clock


def test_f1132_stock_state_is_kept_on_the_way(w):
    c, _ = _stock1132(w, 260); c.st['night'] = {'d': C.time.strftime('%Y-%m-%d'), 'n': 30}; c.dies = 'L_s230'
    with pytest.raises(KeyboardInterrupt): c.stock()                                   # the container is stopped in the middle
    s = w.json(C.FILE); assert len(s['books']) == 200 and s['night']['n'] == 230
    c, _ = _stock1132(w, 260); seen = []; look = c.look; c.look = lambda k: (seen.append(k), look(k)); c.stock(); assert len(seen) == 60 and seen[0] == 'L_s200' and w.json(C.FILE)['night']['n'] == 290


def test_f1132_stock_says_how_far_it_is(w, caplog):
    said = lambda: [r.getMessage() for r in caplog.records if 'files read' in r.getMessage() and 'left' in r.getMessage()]; caplog.set_level('INFO')
    c, _ = _stock1132(w, 250); c.stock(); assert [m.split(': ')[1].split(' files')[0] for m in said()] == ['100 of 250', '200 of 250']
    caplog.clear(); (w.tmp / C.FILE).unlink(); c, _ = _stock1132(w, 50, 6); c.stock(); m = said(); assert len(m) == 4 and '10 of 50 files read, 4 min left (measured), so far: 9 right / 0 unclear / 1 wrong' in m[0]
    caplog.clear(); (w.tmp / C.FILE).unlink(); c, _ = _stock1132(w, 40, 6); c.new(); assert c.count is not None and not said()   # new files of an import run


def test_switches(w):
    w.mp.setattr(C, 'MODE', 'off'); w.go(); assert not w.read() and not w.json('faults.json')
    w.mp.setattr(C, 'MODE', 'all'); w.go(); assert set(w.read()) == {'new', 'bad', 'old'}


def test_dry_run_keeps_nothing(w): w.mp.setattr(A, 'DRY_RUN', True); w.go(dry=True); assert not w.json(C.FILE) and not w.json('faults.json')


def test_abs_does_not_deliver(w):
    w.abs.status = 500; w.go(); n = len(w.read()); assert n and not w.json('faults.json'); w.go(); assert not w.read()  # again after a day
    s = w.json(C.FILE); [e.update(w=0, f=2) for e in s['books'].values()]; A.rw_json(str(w.tmp / C.FILE), s); w.go(); assert w.read() and 'L_new|unreadable' in w.json('ebook_review.json')


def test_big_file_in_ranges(w):
    w.abs.files['big'] = b = epub('The Glass Harbour', 'Ada Quill', extra={'p.jpg': 'x'}).read(); noise = io.BytesIO(b)
    with zipfile.ZipFile(noise, 'a') as z: z.writestr('pic.jpg', os.urandom(9_000_000))
    w.abs.files['big'] = noise.getvalue(); d = C.read(C.fetch(A, 'big', 9_000_000)); got = sum(int(r[6:].split('-')[1]) - int(r[6:].split('-')[0]) for _, r in w.abs.asked if r)
    assert d['titles'].most_common(1)[0][0] == 'The Glass Harbour' and got < 3_000_000
    w.abs.ranges = False; assert C.read(C.fetch(A, 'big', 9_000_000))['n'] == d['n']


def test_a_wave_of_written_files_waits_for_the_night(w):
    s = {'books': {}}; x = w.its['new']
    for i in range(12): w.its[f'n{i}'] = {**x, 'id': f'n{i}', 'path': x['path'] + str(i), 'size': 5000 + i}; w.abs.files[f'n{i}'] = w.abs.files['new']; s['books'][f'L_n{i}'] = {'s': [1, 1], 'p': [1, 1], 'ver': C.VERSION, 'v': 'right'}
    A.rw_json(str(w.tmp / C.FILE), s); w.go(); assert set(w.read()) == {'new', 'bad'}


# ---- review of package 62
NAMES = 'Quarbel, Zintow, Marfeld, Ossipor and Trellinga praise it.'


def test_own_title_there_is_never_wrong():  # 29 of 125 right books: author under a pen name and a description whose names are not in the book
    b = {**ONE, 'au': ['Xaver Quolm'], 'd': NAMES}; assert judge(b, 'The Glass Harbour', 'Ada Quill')['v'] != 'wrong'
    d = C.read(epub('x', 'y', front=['Copyright © 2020 by Emma Nikolas', 'Ice Harbour'], html_title='', extra={'z.xhtml': '<p>Thank you for reading The Glass Harbour.</p>'})); assert C.judge(d, {**b, 'd': ''}, LIB)['v'] != 'wrong'


def test_real_name_on_the_copyright_line():  # the title page is a picture, 'Delemhach' = 'Copyright © Emilie Nikota', no description yet
    b = book('p', 'The House Wizard', 'Delemhard'); front = ['Copyright © 2020 by Emma Nikolas', 'All rights reserved']
    assert judge(b, 'x', 'y', front=front, html_title='')['v'] == 'unclear'
    assert judge({**b, 'd': NAMES}, 'x', 'y', front=front, html_title='')['v'] == 'wrong'
    assert judge(b, 'x', 'y', front=['Hard Mercy', 'Emma Nikolas'], html_title='', extra={'0.xhtml': '<p>Copyright © 2020 by Emma Nikolas</p>'})['v'] == 'wrong'


@pytest.mark.parametrize('line', ['Cover art copyright © 2019 by Jane Dorfman', 'Translation copyright © 2012 by Hugo Brandt', 'Foreword copyright © 2001 by Mary Oster', 'Edited by / by Mary Oster', 'An excerpt from The Winter Palace / © 2020 Jane Dorfman'])
def test_other_people_are_no_author(line): assert judge(book('p', 'The House Wizard', 'Delemhard', d=NAMES), 'x', 'y', front=line.split(' / '), html_title='')['v'] != 'wrong'


@pytest.mark.parametrize('au, text', [('Theodor Dostojewski', 'Theodor Dostoyevsky'), ('Matthew Stover', 'Matthew Woodring Stower'), ('Hans Müller', 'Hans Mueller')])
def test_author_spelt_otherwise(au, text): assert judge(book('p', 'The House Wizard', au), 'Wizard at Home', text)['v'] != 'wrong'


def test_excerpt_and_original_title_are_no_title_page():
    for front in (['An excerpt from', 'The Glass Harbour', 'by Ada Quill'], ['Originaltitel:', 'The Glass Harbour', '© Ada Quill']):
        assert judge({**TWO, 'd': ''}, 'x', 'Ada Quill', front=front, html_title='')['v'] != 'wrong'
    assert judge(WEB7, 'x', 'Bo Lion', ['Luciel'], front=['Coming soon: The Slow Cleric: Volume 8'], html_title='')['v'] != 'wrong'


def test_uk_and_us_title_of_one_author():  # the audiobook in the library has the US title, the e-book the UK one: most names of the description are there
    uk = book('uk', 'All Fires Loose', 'Max Hastler', d='Zhurov, Rosevall, Churwell and Lenigrod in a war told by Hastler.'); us = book('us', 'Furnace', 'Max Hastler', d='Berlin burned. Zhurov and the Pacific campaign of Nimroth, Yamasho and Halsing.')
    d = C.read(epub('Furnace', 'Max Hastler', ['Zhurov', 'Rosevall', 'Churwell'], words=2000)); assert C.judge(d, uk, C.Library([uk, us]))['v'] != 'wrong'
    ev, he = (book(i, t, a, [('Short Intros', n)]) for i, t, a, n in (('e', 'Evolution', 'Bea Wald', '100'), ('h', 'Mankind', 'Ben Wold', '142')))
    d = C.read(epub('Human Evolution', 'Ben Wold')); assert C.judge(d, he, C.Library([ev, he]))['v'] != 'wrong'   # 'Evolution' is not 'Human Evolution'


def test_only_the_names_of_the_series_is_counted_as_unclear():
    r = judge(TWO, 'x', 'Ada Quill', ['Ilvane', 'Torrick'], front=['Begin'], html_title=''); assert r['v'] == 'unclear' and 'another volume' in r['why']
    assert judge(TWO, 'x', 'Ada Quill', ['Ilvane', 'Torrick', 'Morrowgast'], front=['Begin'], html_title='')['v'] == 'right'
    assert judge(TWO, 'x', 'Ada Quill', ['Ilvane'], front=['Book Two: The Iron Tide'], html_title='')['v'] == 'right'


def test_omnibus_part_under_its_other_title():  # 'His Dark Materials': 'Northern Lights' is 'The Golden Compass'
    box = book('b', 'Saltmarsh Collection', ser=[('Saltmarsh', '1-2')]); f = lambda names: C.missing_parts(C.read(epub('S', 'Ada Quill', names, extra={'p.xhtml': '<h1>The Iron Tide</h1>', 'q.xhtml': '<h1>The Crystal Port</h1>'})), box, LIB)
    assert f(['Pellucid']) == [] and f([]) == ['The Glass Harbour']


def test_run_no_endless_orders(w):
    sub = lambda: w.json('ebook_review.json')['L_bad|text']['reason']
    w.go(); n0 = 1
    for n in range(2, 6):
        w.abs.files['bad'] = epub(f'Other Song {n}', 'Kurt Aldane', ['Bjarne'], pages=8 + n).read(); w.its['bad'].update(size=1000 + n)
        w.go(); assert bool(w.json('faults.json')) == (n <= C.MAX_TRIES), n; assert ('no further download' in sub()) == (n > C.MAX_TRIES)
    w.go(); assert not w.json('faults.json')
    w.abs.files['bad'] = epub('A Quiet Orchard', 'Nell Farrow').read(); w.its['bad'].update(size=77); w.go(); assert not w.json(C.FILE)['tries'] and 'L_bad|text' not in w.json('ebook_review.json')


def test_shipped(): assert ' ebook_content.py ' in open('Dockerfile').read() and ' ebook_content.py ' in open('.github/workflows/docker.yml').read()


def test_f1031_same_book_under_another_title():
    a = book('q1', 'The Early Cases of Inspector Quorn', 'Ada Quill', [('Inspector Quorn', '43')], 'Quorn, Ilvane, Torrick and Bessamy.'); b = book('q2', "Quorn’s Early Cases", 'Ada Quill', [('Inspector Quorn', '38')], 'Eighteen stories.')
    assert C.same_title(a, b) and C.same_title(b, a)
    lib = C.Library([a, b]); r = C.judge(C.read(epub("Quorn’s Early Cases", 'Ada Quill', ['Smith'])), a, lib); assert r['v'] == 'right', r
    for t, au in (("Quorn's Late Cases", 'Ada Quill'), ("Quorn's Early Cases 2", 'Ada Quill'), ('Early Cases Two', 'Ada Quill'), ("Quorn's Early Cases", 'Bo Lion'), ('Quorn', 'Ada Quill'), ("Quorn's Cases", 'Ada Quill')):
        assert not C.same_title(a, book('x', t, au, [('Inspector Quorn', '1')])), t


def test_f1031_different_books_with_the_same_words():
    """Read in the stock: two parallel series, and a collection with one of its parts."""
    s = lambda a, ta, sa, b, tb, sb: C.same_title(book('x1', ta, a, sa), book('x2', tb, b, sb))
    assert not s('Ada Quill', 'Of Dawn and Darkness', [('The Old Empire: Sea', '2')], 'Ada Quill', 'Of Darkness and Dawn', [('The Old Empire: Shade', '2')])
    assert not s('Ada Quill', 'Nova Orbis: Greycoat', [('The Colossus', '2')], 'Ada Quill', 'Nova Orbis: Colossus and Greycoat', [('The Colossus', '1-2')])


def test_f1031_recording_label_is_no_other_series():
    a = book('h1', "Quorn and the Philosopher's Lamp", 'Ada Quill', [('Quorn', '1')], 'Quorn, Ilvane, Torrick and Bessamy.')
    b = book('h2', "Quorn and the Sorcerer's Lamp", 'Ada Quill', [('Quorn (Full-Cast Editions)', '1')], 'Ulgrath, Pellmore and Zandrake.')
    assert C.judge(C.read(epub("Quorn and the Sorcerer's Lamp", 'Ada Quill', ['Smith'])), a, C.Library([a, b]))['v'] != 'wrong'


def test_f1031_a_new_version_takes_a_false_order_back(w):
    """'wrong' is read again at once whatever its age, fresh 'unclear' ones too (12: no wave of written files); an old 'unclear' waits for the night, a 'right' one stays."""
    w.go(); x = w.its['new']; s = w.json(C.FILE); w.its['new'].update(mtimeMs=NOW - 10 * 86400000, addedAt=NOW - 10 * 86400000)
    s['books']['L_new'] = {'s': C.Check.sig(x), 'p': [1, 1], 'ver': C.VERSION - 1, 'v': 'wrong', 'm': 'x:1', 'why': 'names itself otherwise'}; s['tries'][x['path']] = [[1, 1]]
    s['books']['L_old'] = {'s': C.Check.sig(w.its['old']), 'p': [1, 1], 'ver': C.VERSION - 1, 'v': 'unclear'}
    for i in range(12):
        y = w.its[f'n{i}'] = {**x, 'id': f'n{i}', 'path': x['path'] + str(i), 'mtimeMs': NOW, 'addedAt': NOW}; w.abs.files[f'n{i}'] = w.abs.files['new']
        s['books'][f'L_n{i}'] = {'s': C.Check.sig(y), 'p': [1, 1], 'ver': C.VERSION - 1, 'v': 'unclear' if i else 'right'}
    A.rw_json(str(w.tmp / C.FILE), s); A.rw_json(str(w.tmp / 'faults.json'), {**w.json('faults.json'), 'L_new': {'kind': 'ebook_wrong_file', 'since': '2026-12-23'}})
    w.go(); s = w.json(C.FILE); assert set(w.read()) == {'new', *(f'n{i}' for i in range(1, 12))} and s['books']['L_new']['v'] == 'right' and x['path'] not in s['tries']
    assert list(w.json('faults.json')) == ['L_bad'] and 'L_new|text' not in w.json('ebook_review.json')
    w.go(); assert not w.read()


# ---- second review (package 90)
KING = book('k3', 'Die Heimkehr der Wellen', 'J. T. Rolken', [('Herr der Inseln', '3')], 'Froda und Aragost ziehen nach Mordun, wo Sauren wartet. Gondal steht vor dem Fall.', lang='German')
HOB = book('k0', 'Der Habbit', 'J. T. Rolken', [('Mittelwelt', '1')], 'Bilbor Beutlin zieht mit dreizehn Zwergen zum Drachen Smaugor.', lang='German')


@pytest.mark.parametrize('opf', ['Die Rückkehr der Wellen', 'Die Heimkehr der Wellen', ''])
def test_another_translation_of_the_title_and_the_name_of_the_publisher(opf):
    """Tolkien, 'Die Wiederkehr des Königs' = 'Die Rückkehr des Königs' (Krege): the imprint line 'Hobbit Presse' beside '© Tolkien Estate' was taken for the title page of 'Der Hobbit'."""
    L = C.Library([KING, HOB]); front = ['J. T. ROLKEN', 'DER', 'HERR DER INSELN', 'Dritter Teil:', 'DIE RÜCKKEHR DER WELLEN', 'Aus dem Englischen übersetzt', 'von Wolf Krag', 'Habbit Presse', 'www.habbitpresse.de', '© Rolken Estate Limited 1955, 1966', '© 1970, 2012 by Buchhandlung Nachfolger']
    d = C.read(epub('x', 'x', ['Froda', 'Aragost', 'Sauren', 'Habbit'], front=front, html_title='Der Herr der Inseln. Bd. 3 - Die Rückkehr der Wellen', opf=opf))
    for x in (d, C.unpack(C.pack(d))): assert C.judge(x, KING, L)['v'] != 'wrong'
    assert C.judge(C.read(epub('Der Habbit', 'J. T. Rolken', ['Bilbor', 'Beutlin', 'Smaugor'], opf=opf)), KING, L)['v'] == 'wrong'   # the other book itself


@pytest.mark.parametrize('front', [['ALEC STRAND’S', 'AIR MARSHAL ONE IS DOWN', 'JOHN DENHOLM', 'HarperFiction'], ['Air Marshal One is Down', 'Alec Strand', 'and', 'John Denholm'], ['AIR MARSHAL', 'ONE IS DOWN', 'by John Denholm', 'based on an outline by', 'ALEC STRAND']])
@pytest.mark.parametrize('ours', [GUNS, FORCE])
@pytest.mark.parametrize('titles', ['', 'Air Marshal One is Down'])
def test_the_case_as_it_was(front, ours, titles):
    if front[0].endswith('S') and not titles: return   # no title page 'title, author' and no HTML title: too little for an order (before F1133, too)
    """Title and author in the file's record right, a long thriller of the same author in it: 120 x 'Air Marshal One', no 'Tolmarra'; a first name of the description stands in it three times (that alone made it 'unclear')."""
    body = {f'b{i}.xhtml': '<p>' + ' '.join((FILL * 9 + ['Air', 'Marshal', 'One', 'Smith', 'Philpott', 'President', 'Zagreb']) * 2) + (' Keith' if i < 3 else '') + '</p>' for i in range(60)}
    d = C.read(epub('x', 'x', front=front, html_title=titles, opf=ours['t'], pages=2, extra=body)); assert d['key'].count('airmarshalone') >= 120 and 'tolmarra' not in d['key'].split('|', 1)[1]
    r = C.judge(d, ours, LIB); assert r['v'] == 'wrong', r


def test_the_chain_hears_of_it_in_the_same_run():
    s = open('abs_ratings.py', encoding='utf-8').read(); parts = s.split('ebook_meta.run_task(sys_')[1:]; assert len(parts) == 2 and all('export_review()' in x[:900].split('save_source_caches')[0] for x in parts)


def test_a_false_order_is_judged_before_the_others(w):
    w.go(); s = w.json(C.FILE); b = s['books']; seen = []; f = C.judge; w.mp.setattr(C, 'judge', lambda d, k, l: (seen.append(k['t']), f(d, k, l))[1])
    for k in b: b[k].update(m='old', dg=C.pack(C.read(epub(w.its[k[2:]]['media']['metadata']['title'], 'x'))), v='wrong' if k == 'L_bad' else 'unclear')
    s['books'] = dict(sorted(b.items(), key=lambda x: x[0] == 'L_bad')); A.rw_json(str(w.tmp / C.FILE), s); w.go(); assert seen[0] == 'A Quiet Orchard'


WAR = book('af', 'Aftershock', 'Chet Wenling', [('Space Feud', '')], 'Norrin Wexley and her son Temmik reach Akivar, where Sinjar Rathos and Jasmer Emari hunt Admiral Sloanne.')


def test_another_book_of_the_same_title():
    """'Aftermath' (Chuck Wendig): first page 'Aftermath / by William Frank Diedrich', the record written by a tool names our title and author."""
    L = C.Library([WAR, GUNS, FORCE, ONE, TWO, OTHER]); k = dict(html_title='Unknown', opf='Aftershock', opf_au=['Chet Wenling'], words=3000); j = lambda f, names=(), b=WAR, **o: C.judge(C.read(epub('x', 'x', names, front=f, **{**k, **o})), b, L)
    page = ['Aftershock', 'by Walter Frank Dietmar', 'Changing Press', '© copyright 2020', 'Aftershock by Walter Frank Dietmar', '© Copyright 2020 Walter Frank Dietmar and', 'Changing Press']
    for f in (page, ['Aftershock by Walter Frank Dietmar', 'Copyright 2020 Walter Frank Dietmar'], ['Walter Frank Dietmar', 'AFTERSHOCK', 'Copyright 2020 Walter Frank Dietmar']): r = j(f); assert r['v'] == 'wrong' and 'Walter Frank Dietmar' in r['why'], (f, r)
    assert j(page, ['Norrin', 'Temmik'])['v'] != 'wrong' and j([*page, 'Chet Wenling'])['v'] != 'wrong' and j(page, b={**WAR, 'd': 'Norrin Wexley reaches Akivar.'})['v'] != 'wrong'   # some of our people; our author; too few names to prove anything
    assert j(['Aftershock', 'All rights reserved', 'Copyright © 2020 by Walter Frank Dietmar'])['v'] == 'unclear'                                                                 # a pen name


def _series(t, q, opf, au=('Ichiro Isshin',), names=('Karvel', 'Mistra'), author='Ichiro Isshin', ser='Hunger of Garlund', **k):
    b = book('v', t, author, [(ser, q)], 'Karvel meets Mistra.'); o = [book(f'v{i}', x, author, [(ser, str(n))], f'Karvel and Mistra, part {i}.') for i, (x, n) in enumerate((('The Winter Gate', 8), (f'{ser}: Volume 9', 9)))]
    return C.judge(C.read(epub('x', 'x', names, front=['Cover'], html_title='', opf=opf, opf_au=au, **k)), b, C.Library([b, *o]))


@pytest.mark.parametrize('t, q, opf, au', [('Hunger of Garlund (Light Novel) Vol. 1', '1', 'Hunger of Garlund (Light Novel) Vol. 1', ['Isshin, Ichiro']), ('Hunger of Garlund: Volume 1', '1', 'Hunger of Garlund (Light Novel) Vol. 1', ['Ichiro Isshin']),
    ('Hunger of Garlund: Volume 3 Primus', '3.1', 'Hunger of Garlund - Volume 03.1 - The Lord of the Rust: Primus', ['Ichiro Isshin']), ('The Endless Code', '3', 'Hunger of Garlund 03, Endless Code 0786856289', ['Ichiro Isshin']),
    ('Hunger of Garlund: Volume 3 Primus', '3.1', 'Hunger of Garlund: Volume 3 Primus', ['Ichiro Isshin']), ('Victory Day', '3', 'Ichiro Isshin', ['Victory Day']), ('The Endless Code', '3', 'The Endless Code', ['Ichiro Isshin', 'Some Artist'])])
def test_its_own_record_and_the_names_of_the_series(t, q, opf, au): r = _series(t, q, opf, au); assert r['v'] == 'right' and 'own record' in r['why'], r


@pytest.mark.parametrize('t, q, opf, au', [('The Endless Code', '3', 'Hunger of Garlund', ['Ichiro Isshin']), ('The Endless Code', '3', 'Untitled', ['Ichiro Isshin']), ('The Endless Code', '3', '0316246689 (S)', ['Ichiro Isshin']), ('The Endless Code', '3', 'Endless Code (working title)', ['Ichiro Isshin']),
    ('The Endless Code', '3', 'The Endless Code', ['Somebody Else']), ('The Endless Code', '3', 'The Endless Code', []), ('Hunger of Garlund', '1', 'Hunger of Garlund', ['Ichiro Isshin'])])
def test_a_record_that_proves_nothing(t, q, opf, au): r = _series(t, q, opf, au); assert r['v'] == 'unclear' and 'record' not in r['why'], r


@pytest.mark.parametrize('t, q, opf', [('The Endless Code', '3', 'The Winter Gate'), ('The Endless Code', '3', 'Hunger of Garlund, Vol. 9'), ('Hunger of Garlund: Volume 1', '1', 'Hunger of Garlund: Volume 18')])
def test_the_record_names_another_volume(t, q, opf): r = _series(t, q, opf); assert r['v'] == 'unclear' and opf in r['why'], r


def test_only_the_record_and_nothing_else(): assert _series('The Endless Code', '3', 'The Endless Code', names=())['v'] == 'unclear'


def test_unclear_ones_are_read_once_more_for_their_record(w):
    w.go(); s = w.json(C.FILE); e = s['books']; assert e['L_bad']['o'] == 1
    w.mp.setattr(C, 'night', lambda now=None: True); w.go(); s = w.json(C.FILE); e = s['books']; w.go(); assert not w.read()
    e['L_old'].update(v='unclear', why='x', dg=None); e['L_old'].pop('o', None); s['night'] = {}; A.rw_json(str(w.tmp / C.FILE), s); w.go(new_only=True); assert not w.read()
    w.go(); assert w.read() == ['old'] and w.json(C.FILE)['books']['L_old']['v'] == 'right' and w.json(C.FILE)['night']['n'] == 1; w.go(); assert not w.read()


def test_a_book_that_stays_unclear_is_not_read_every_night(w):
    w.its['old']['media']['metadata'].update(title='Nowhere Named', description=''); w.its['old']['path'] = '/data/media/books/ebooks/Ada Quill/Nowhere Named'; w.mp.setattr(C, 'night', lambda now=None: True); w.go(); assert w.json(C.FILE)['books']['L_old']['v'] == 'unclear'; w.go(); w.go(); assert not w.read()
