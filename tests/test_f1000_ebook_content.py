"""F1000-F1006: does the text of an e-book belong to the book? (ebook_content.py) All books and texts here are made up."""
import io, os, random, sys, time, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_meta as E, ebook_content as C
from test_f828_review_package13 import _World, _it, _state

FILL = 'the old road went down to the water and nobody asked where it would end because the evening was long and the lamps were lit again'.split()


def epub(title, author, names=(), front=None, pages=8, words=700, html_title=None, opf='Whatever The Record Says', extra=None, isbn='', drm=False):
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
        z.writestr('x/content.opf', f'<package><metadata><dc:title>{opf}</dc:title></metadata><manifest>' + ''.join(f'<item id="i{j}" href="{n}"/>' for j, n in enumerate(out)) + '</manifest><spine>' + ''.join(f'<itemref idref="i{j}"/>' for j in range(len(out))) + '</spine></package>')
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
    assert judge(WEB7, 'x', 'Bo Lion', ['Luciel'], front=['The Slow Cleric', 'Book Eight'], html_title='')['v'] == 'wrong'
    assert judge(WEB8, 'The Slow Cleric: Volume 8', 'Bo Lion', ['Luciel'])['v'] == 'right'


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
