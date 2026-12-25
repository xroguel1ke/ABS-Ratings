"""F1290: a single volume whose file holds several complete books. All books and texts here are made up; the letters are what the rule counts."""
import io, json, os, random, sys, time, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_content as C
from test_f1000_ebook_content import FILL, book, w   # noqa: F401 (w: a library in memory)

AU = 'Jack Hargrove'
DE = 'der alte Weg ging hinunter an das Wasser und niemand fragte wo er enden würde weil der Abend lang war und die Lampen wieder brannten'.split()


def text(n, seed, words=FILL):
    """n letters of nothing."""
    r = random.Random(seed); out = []; size = 0
    while size < n: x = r.choice(words); out.append(x); size += len(x) + 1
    return ' '.join(out)


def novel(title, size=150_000, n=12, first=1, page=(), kinds=(), label='Chapter {}', words=FILL, heads=True, author=True):
    """[(label in the contents, page)] of one novel: its title page (lines), other front matter, n chapters."""
    out = [('Title Page', ''.join(f'<p>{x}</p>' for x in page))] if page else []
    out += [(k, f'<p>{title}</p><p>{AU}</p>' if k == 'Title Page' and title and author else f'<p>{k}</p><p>{text(200, k)}</p>') for k in kinds]   # F1540: a title page names title and author, as those of 'The Liam Devlin Novels' do
    for i in range(first, first + n): x = label.format(i); out.append((x, (f'<h2>{x}</h2>' if heads else '') + f'<p>{text(size // n, f"{title}{i}", words)}</p>'))
    return title, out


def epub(parts, toc='nested', opf='Whatever The Record Says', au=AU, before=(), after=(), one_page=False):
    """parts: novels or (title, pages) -> the file. toc: nested / flat / titles / none; one_page: a whole novel is one page with anchors."""
    pages, nav = {}, []
    def add(x): n = f'p{len(pages)}.xhtml'; pages[n] = x; return n
    for x, p in before: nav.append((1, x, add(p)))
    for title, ps in parts:
        if one_page: n = add(''.join(f'<div id="a{i}">{p}</div>' for i, (_, p) in enumerate(ps))); at = [f'{n}#a{i}' for i in range(len(ps))]
        else: at = [add(p) for _, p in ps]
        if title: nav.append((1, title, at[0]))
        if toc != 'titles' or not title: nav += [(2 if title and toc == 'nested' else 1, x, a) for (x, _), a in zip(ps, at)]
    for x, p in after: nav.append((1, x, add(p)))
    ncx, dep = '', 0
    for d, x, a in nav: ncx += '</navPoint>' * (dep - d + 1) + f'<navPoint><navLabel><text>{x}</text></navLabel><content src="{a}"/>'; dep = d
    ncx += '</navPoint>' * dep; b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('x/content.opf', f'<package><metadata><dc:title>{opf}</dc:title><dc:creator>{au}</dc:creator></metadata><manifest>' + ''.join(f'<item id="i{j}" href="{n}"/>' for j, n in enumerate(pages)) + '</manifest><spine>' + ''.join(f'<itemref idref="i{j}"/>' for j in range(len(pages))) + '</spine></package>')
        if toc != 'none': z.writestr('x/toc.ncx', f'<ncx><docTitle><text>All of it</text></docTitle><navMap>{ncx}</navMap></ncx>')
        for n, x in pages.items(): z.writestr('x/' + n, f'<html><head><title></title></head><body>{x}</body></html>')
    b.seek(0); return b


EAGLE = book('e', 'The Heron Has Landed', AU, [('Liam Darrow', '1')]); DEVIL = book('d', 'Touch the Ember', AU, [('Liam Darrow', '2')]); ALONE = C.Library([EAGLE]); BOTH = C.Library([EAGLE, DEVIL])
FRONT = dict(kinds=('Title Page', 'Contents'))
def tp(t, *more): return dict(page=(t, *more, AU))
def judge(parts, b=EAGLE, lib=ALONE, **k):
    d = C.read(epub(parts, **{'before': [('Cover', f'<p>{b["t"]}</p><p>{AU}</p>')], **k})); r = C.judge(d, b, lib); assert C.judge(C.unpack(C.pack(d)), b, lib)['v'] == r['v']; return r   # a digest says the same
def three(**k): return [novel(t, **(k or FRONT)) for t in ('The Heron Has Landed', 'Touch the Ember', 'Confessional')]


# ---------------------------------------------------------------- the case
@pytest.mark.parametrize('toc', ['nested', 'flat'])
def test_the_case_other_titles_unknown(toc):
    r = judge(three(), toc=toc); assert r['v'] == 'wrong' and r['why'] == 'file holds 3 books: The Heron Has Landed; Touch the Ember; Confessional' and r['ev']['isbn'] is False
    assert judge(three(), DEVIL, toc=toc)['v'] == 'wrong'                       # entered as the second one


def test_unknown_titles_without_an_author_are_only_a_question():   # F1540
    P = [novel(t, author=False, **FRONT) for t in ('The Heron Has Landed', 'Touch the Ember', 'Confessional')]; r = judge(P); assert r['v'] == 'unclear' and r['many'] and judge(P, lib=BOTH)['v'] == 'wrong'


def test_title_pages_without_a_table_of_contents():
    P = [novel(t, **tp(t, 'A Liam Darrow Novel')) for t in ('The Heron Has Landed', 'Touch the Ember', 'Confessional')]
    for toc in ('none', 'titles', 'flat', 'nested'): r = judge(P, lib=BOTH, toc=toc); assert r['v'] == 'wrong' and 'Touch the Ember; Confessional' in r['why'], toc
    for toc in ('none', 'titles', 'flat', 'nested'): r = judge(P, toc=toc); assert r['v'] == ('unclear' if toc in ('none', 'titles') else 'wrong') and 'Touch the Ember; Confessional' in r['why'], toc   # F1540: titles nobody knows need a table of contents with the chapters of both


def test_whole_novels_as_single_pages(): assert all(judge(three(), lib=BOTH, one_page=True, toc=t)['v'] == 'wrong' and judge(three(), one_page=True, toc=t)['many'] for t in ('nested', 'flat'))   # F1540: titles nobody knows, no title page of their own: a question
def test_nothing_but_the_titles_and_the_record(): assert judge(three(n=12), opf='The Heron Has Landed, Touch the Ember, and Confessional')['v'] == 'wrong'
def test_a_known_volume_without_front_matter_is_only_a_question():   # it may be a part of the novel that is also sold by itself
    r = judge(three(n=12), lib=BOTH); assert r['v'] == 'unclear' and r['many'] and judge(three(n=12))['v'] == 'right'


def test_volumes_with_numbers_only():
    S = [('The Slow Cleric', '7')]; b = book('v', 'The Slow Cleric: Volume 7', AU, S); P = [novel(f'The Slow Cleric: Volume {n}') for n in (7, 8)]
    assert judge(P, b, C.Library([b]))['v'] == 'wrong' and judge(P[:1], b, C.Library([b]))['v'] == 'right'


def test_the_isbn_of_the_collection_proves_nothing():
    b = {**EAGLE, 'isbn': '9781504038812'}; P = three(); P[0][1].insert(0, ('Copyright', '<p>ISBN 978-1-5040-3881-2</p>'))
    r = judge(P, b); assert r['v'] == 'wrong' and r['ev']['isbn'] is False


# ---------------------------------------------------------------- single volumes
def test_excerpts_at_the_end():
    own = novel('The Heron Has Landed', **tp('The Heron Has Landed'))
    for label in ('Excerpt from Touch the Ember', 'Preview of Liam Darrow, Book Two: Touch the Ember', 'Touch the Ember'):
        ex = (label, [('Title Page', f'<p>Touch the Ember</p><p>{AU}</p>'), *novel('x', 25_000, 3)[1]])
        for toc in ('nested', 'flat', 'none'): assert judge([own, ex], lib=BOTH, toc=toc)['v'] == 'right', (label, toc)
    assert judge([own, (f'Excerpt from Touch the Ember', novel('x', 140_000, **tp('Touch the Ember'))[1])], lib=BOTH)['v'] == 'right'   # a very long one, by its label


PARTS = ('The Heron Has Landed', "The Weirding", 'The Prophet')   # the first part is called like the novel ('Dune')
@pytest.mark.parametrize('form', ['{1}', 'Book {0}: {1}', 'Part {0}: {1}'])
def test_one_novel_in_parts(form):
    names = [form.format(i, t) for i, t in zip(('One', 'Two', 'Three'), PARTS)]
    for toc in ('nested', 'flat'):
        assert judge([novel(t) for t in names], toc=toc)['v'] == 'right'                                                      # every part counts from 1 again
        assert judge([novel(t, first=1 + 12 * i, page=(t, AU)) for i, t in enumerate(names)], toc=toc)['v'] == 'right'            # the chapters go on, the parts have pages with the author's name
        assert judge([novel(t, label='The {}th Evening') for t in names], lib=C.Library([EAGLE, book('q', 'The Weirding', AU, [('Liam Darrow', '2')])]), toc=toc)['v'] == 'right'   # a part also published by itself ('King of the Vagabonds')


def test_known_part_labelled_as_a_part_is_only_a_question():
    r = judge([novel(t) for t in ('Book One: The Heron Has Landed', 'Book Two: Touch the Ember')], lib=BOTH); assert r['v'] == 'right'


def test_bonus_novella_and_short_story():
    own = novel('The Heron Has Landed', 400_000, 30, **tp('The Heron Has Landed'))
    for size in (15_000, 60_000, 120_000): assert judge([own, novel('The Lamp Lighter', size, page=('The Lamp Lighter', AU), kinds=('Copyright', 'Contents'))])['v'] == 'right'
    assert judge([own, novel('Bonus Novel: The Lamp Lighter', 390_000, **FRONT)])['v'] == 'right'


def test_short_books_are_only_a_review_entry():
    r = judge(three(size=60_000, **FRONT)); assert r['v'] == 'unclear' and r['many'] and r['why'].startswith('file holds 3 books')


@pytest.mark.parametrize('kw', [dict(t='The Liam Darrow Trilogy'), dict(ser=[('Liam Darrow', '1-3')]), dict(t='The Heron Has Landed / Touch the Ember / Confessional'), dict(t='Liam Darrow: Books 1-3'), dict(t='The Heron Has Landed and Other Novels'), dict(t='Nights of Ash')])
def test_collections_entered_as_such(kw):
    r = judge(three(), {**EAGLE, **kw}); assert r['v'] != 'wrong' and not r.get('many')


def test_a_collection_with_a_name_of_its_own():
    b = {**EAGLE, 't': 'Nights of Ash'}; bare = novel('The Heron Has Landed')
    for toc in ('nested', 'flat', 'none', 'titles'): assert judge([novel(t, **tp(t)) for t in PARTS], b, toc=toc)['v'] == 'right', toc
    assert judge([bare, *three()[1:]], b)['v'] == 'right'   # only the first one without front matter


def test_a_collection_only_in_the_subtitle_is_no_order(): r = judge(three(), {**EAGLE, 'sub': 'The Liam Darrow Novels'}); assert r['v'] == 'unclear' and r['many']
def test_a_title_that_names_both(): assert judge(three()[:2], {**EAGLE, 't': 'The Heron Has Landed & Touch the Ember'})['v'] == 'right'


def test_collection_with_a_part_missing_stays_f1003():
    b = {**EAGLE, 't': 'The Heron Has Landed/The Lost Lamp'}; d = C.read(epub(three(heads=True, **tp('The Heron Has Landed')))); assert not C.several(d, b, ALONE) and C.missing_parts(d, b, ALONE) == ['The Lost Lamp']


def test_german_split_editions():
    b = book('g', 'Die Furcht des Wanderers', AU, [('Die Chronik', '2')], lang='German'); P = [novel(f'Die Furcht des Wanderers Teil {n}', words=DE, **tp(f'Die Furcht des Wanderers Teil {n}')) for n in (1, 2)]
    assert judge(P, b, C.Library([b]))['v'] == 'right'


def test_side_stories_and_arcs():
    b = book('v', 'The Slow Cleric: Volume 7', AU, [('The Slow Cleric', '7')]); L = C.Library([b, book('u', 'The Slow Cleric: Volume 8', AU, [('The Slow Cleric', '8')])])
    own = novel('The Slow Cleric: Volume 7', 250_000, 20, **tp('The Slow Cleric: Volume 7'))
    assert judge([own, novel('Side Story: The Barber', 30_000, 3), novel('Afterword', 3000, 1)], b, L)['v'] == 'right'
    assert judge([('', own[1][:1]), *(novel(t) for t in ('The Siege Arc', 'The Harvest Arc', 'The Winter Arc'))], b, L)['v'] == 'right'


def test_classic_with_commentary():
    own = novel('The Heron Has Landed', **tp('The Heron Has Landed')); assert judge([own, novel('Commentary on the Text', 160_000, **FRONT), novel('Critical Essays', 160_000, **FRONT)])['v'] == 'right'
    assert judge([novel('Introduction', 120_000, **FRONT), own])['v'] == 'right'


def test_second_language():
    own = novel('The Heron Has Landed', **tp('The Heron Has Landed')); de = novel('Der Reiher ist gelandet', words=DE, **tp('Der Reiher ist gelandet')); assert judge([own, de])['v'] == 'right' and judge([de, own])['v'] == 'right'


def test_lists_of_other_books_and_a_wrong_record():
    also = [('Also by', f'<p>Also by {AU}</p><p>Touch the Ember</p><p>Confessional</p>'), ('Touch the Ember', f'<p>Touch the Ember</p><p>{AU}</p><p>Out now</p>')]
    own = novel('The Heron Has Landed', **tp('The Heron Has Landed'))
    for toc in ('nested', 'flat', 'none'):
        assert judge([own], lib=BOTH, toc=toc, before=also, after=also)['v'] == 'right' and judge([own], lib=BOTH, toc=toc, opf='The Heron Has Landed & Touch the Ember')['v'] == 'right'


def test_no_table_of_contents(): assert judge([novel('', **tp('The Heron Has Landed'))], toc='none')['v'] == 'right' and judge([novel('', heads=False)], toc='none')['v'] != 'wrong'
def test_broken_table_of_contents():
    for ncx in ('<ncx>' + '<navPoint>' * 5000, '<navPoint><text>x' * 3000, '</navPoint>' * 50 + '<navPoint><navLabel><text>A</text></navLabel><content src="nowhere.html#x"/>', ''):
        f = epub([novel('The Heron Has Landed', **tp('The Heron Has Landed'))]); z = zipfile.ZipFile(f); b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as o: [o.writestr(n, ncx if n.endswith('.ncx') else z.read(n)) for n in z.namelist()]
        b.seek(0); t = time.time(); assert C.judge(C.read(b), EAGLE, ALONE)['v'] == 'right' and time.time() - t < 5


def test_nav_page_of_epub_3():
    nav = '<nav epub:type="landmarks"><ol><li><a href="p0.xhtml">Start</a></li></ol></nav><nav epub:type="toc"><ol><li><span>One &amp; Two</span><ol><li><a href="t/p1.xhtml#q">Deep <i>End</i></a></li></ol></li><li><a href="p2.xhtml">Last</a></li></ol></nav>'
    assert C.toc_of(lambda n, c: nav, {'x/nav.xhtml': 1}, 'x/nav.xhtml') == [[1, 'One & Two', 'x/t/p1.xhtml', 'q'], [2, 'Deep End', 'x/t/p1.xhtml', 'q'], [1, 'Last', 'x/p2.xhtml', '']]


# ---------------------------------------------------------------- the runs
def _case(w, i='new', size=150_000):
    w.its[i]['media']['metadata'].update(title=EAGLE['t'], authorName=AU, description=''); w.its[i]['path'] = f'/data/media/books/ebooks/{AU}/{EAGLE["t"]}'
    w.abs.files[i] = epub(three(size=size, **FRONT)).read()


def test_import_orders_another_file(w):
    _case(w); w.go(new_only=True); o = w.json('faults.json')['L_new']
    assert o['kind'] == 'ebook_wrong_file' and o['media'] == 'ebook' and o['reason'].startswith('file holds 3 books: The Heron Has Landed;') and not o['reason'].startswith('wrong text')
    w.go(new_only=True); assert not w.read() and 'L_new' in w.json('faults.json')                      # read once, the order stands
    w.its['new']['media']['tags'] = ['lock_all']; w.go(new_only=True); assert 'L_new' not in w.json('faults.json')
    w.its['new']['media']['tags'] = []; w.abs.files['new'] = epub([novel(EAGLE['t'], **tp(EAGLE['t']))]).read(); w.its['new'].update(size=2000); w.go(new_only=True)
    assert 'L_new' not in w.json('faults.json') and w.json(C.FILE)['books']['L_new']['v'] == 'right'


def test_probable_goes_to_the_review_list_only(w):
    _case(w, size=60_000); w.go(new_only=True); r = w.json('ebook_review.json'); assert 'L_new' not in w.json('faults.json') and 'probably not this book alone' in r['L_new|several']['reason']
    w.abs.files['new'] = epub([novel(EAGLE['t'], **tp(EAGLE['t']))]).read(); w.its['new'].update(size=2000); w.go(new_only=True); assert 'L_new|several' not in w.json('ebook_review.json')


def test_an_entry_renamed_from_the_collection_to_its_first_volume(w):
    _case(w); w.its['new']['media']['metadata']['title'] = 'The Liam Darrow Trilogy'; w.go(new_only=True); assert 'L_new' not in w.json('faults.json') and w.json(C.FILE)['books']['L_new']['dg']
    w.its['new']['media']['metadata']['title'] = EAGLE['t']; w.go(new_only=True); assert w.read() == ['new'] and 'L_new' in w.json('faults.json')


def _before(w, *ids):
    """The state as it was before the rule."""
    s = w.json(C.FILE); s['night'] = {}
    for i in ids: s['books'][f'L_{i}'] = {**{k: v for k, v in s['books'][f'L_{i}'].items() if k not in ('mv', 'dg', 'why', 'many')}, 'v': 'right'}
    A.rw_json(str(w.tmp / C.FILE), s)


def test_stock_is_read_once_more_at_night_only(w):
    _case(w, 'old'); w.mp.setattr(C, 'night', lambda now=None: True); w.go(); _before(w, 'old', 'new')
    w.mp.setattr(C, 'night', lambda now=None: False); w.go(); w.go(new_only=True); assert not w.read() and 'L_old' not in w.json('faults.json')          # by day no file is opened, not even a new one's
    w.mp.setattr(C, 'night', lambda now=None: True); w.go(); assert w.read() == ['new', 'old']                                                                    # the newest book first
    s = w.json(C.FILE); assert s['books']['L_old']['v'] == 'wrong' and s['books']['L_new']['v'] == 'right' and s['night'] == {**s['night'], 'n': 2, 'm': 2}
    w.go(); assert not w.read() and 'L_old' in w.json('faults.json')


def test_stock_so_many_a_night_and_three_tries(w):
    w.mp.setattr(C, 'night', lambda now=None: True); w.go(); w.read(); _before(w, 'old', 'new'); w.mp.setattr(C, 'SEVERAL_NIGHT', 1); w.go(); assert w.read() == ['new']; w.go(); assert not w.read()
    keep = w.json(C.FILE)['books']['L_old']; f = w.abs.files.pop('old')
    for n in (1, 2, 3):
        s = w.json(C.FILE); s['night'] = {}; s['books']['L_old'].pop('mw', None); A.rw_json(str(w.tmp / C.FILE), s); w.go(); e = w.json(C.FILE)['books']['L_old']; assert e['mf'] == n and e['v'] == keep['v'] and 'f' not in e
    s = w.json(C.FILE); s['night'] = {}; s['books']['L_old'].pop('mw', None); A.rw_json(str(w.tmp / C.FILE), s); w.abs.files['old'] = f; w.go(); assert not w.read()


# ---------------------------------------------------------------- review of package 110: more single volumes
def one(parts, b, *more, toc='nested', **k):
    r = C.judge(C.read(epub(parts, toc=toc, before=[('Title Page', f'<p>{b["t"]}</p><p>{AU}</p>')], **k)), b, C.Library([b, *more])); return 'wrong' if r['v'] == 'wrong' else 'question' if r.get('many') else 'none'


TOCS = pytest.mark.parametrize('toc', ['nested', 'flat', 'titles', 'none'])
CON = dict(kinds=('Contents',)); T = 'The Lord of the Lamps'; VOLS = ('The Fellowship of Lamps', 'The Two Spires', 'The Return of the Heron')


@TOCS
def test_three_volumes_in_one_under_the_name_of_the_whole(toc):   # 'The Lord of the Rings' in one volume, #2 of 'Middle-earth': foreword and prologue stand under its title
    b = book('b', T, AU, [('Middle Land', '2')]); L = [book(f'v{i}', t, AU, [(T, str(i))]) for i, t in enumerate(VOLS, 1)]
    for first in ('Foreword to the Second Edition', 'Concerning Lampfolk'): assert one([novel(first, 60_000, 1), *[novel(t, 400_000, **tp(t), **CON) for t in VOLS]], b, *L, toc=toc) == 'none', first
    for page in (lambda t: (T, 'Part One', t, AU), lambda t: (T, t, AU), lambda t: (t, 'being a part of', T, AU)): assert one([novel(t, page=page(t), **CON) for t in VOLS], b, *L, toc=toc) == 'none'
    assert one([novel(t, **tp(t), **CON) for t in VOLS], book('w', 'The Wretched'), toc=toc) == 'none'                                                       # 'Les Misérables': Fantine, Cosette ...


@TOCS
def test_a_part_that_is_also_sold_by_itself(toc):   # 'Quicksilver' = 'Quicksilver', 'King of the Vagabonds', 'Odalisque'
    b = book('q', 'Quickgold', AU, [('The Barrow Cycle', '1')]); k = book('k', 'King of Vagrants', AU, [('The Barrow Cycle', '2')]); P = ('Quickgold', 'King of Vagrants', 'Odalisk')
    assert one([novel(t, page=(t,)) for t in P], b, k, toc=toc) == 'question' and one([novel(f'Book {n}: {t}', page=(f'Book {n}', t)) for n, t in zip(('One', 'Two', 'Three'), P)], b, k, toc=toc) == 'none'


@TOCS
def test_the_same_book_in_two_versions(toc):
    F, M = 'Franklin Stein', 'Meditations of Hargrove'
    for x in ('The Original 1818 Version', 'The Complete and Uncut Text', 'The Modern English Translation'): assert one([novel(F, **tp(F), **CON), novel(f'{F}: {x}', **tp(f'{F}: {x}'), **CON)], book('f', F), toc=toc) == 'none', x
    assert one([novel(M, page=(M, AU, 'Translated by George Long'), **CON), novel(M + ' (Translated by Meric Casaub)', page=(M, 'Translated by Meric Casaub', AU), **CON)], book('m', M), toc=toc) == 'none'


@TOCS
def test_bonus_novel_announced_at_the_beginning(toc):
    h = EAGLE['t']; P = lambda *x: [novel(h, **tp(h, *x)), novel('The Lamp Lighter', **tp('The Lamp Lighter'), **CON)]
    assert one(P('With the bonus novel The Lamp Lighter'), EAGLE, toc=toc) == 'none' and one(P(), EAGLE, book('ll', 'The Lamp Lighter', AU), toc=toc) == 'wrong' and one(P(), EAGLE, toc=toc) == ('wrong' if toc in ('nested', 'flat') else 'question')


def test_titles_that_say_so_in_other_words():
    for t in ('The Heron Has Landed Bundle', 'The Heron Has Landed Duet', 'The Heron Has Landed: 3-in-1', 'Der Reiher: Drei Romane in einem Band', 'Der Reiher (Doppelband)'): assert one(three(), {**EAGLE, 't': t}) == 'none', t
    assert one(three(), {**EAGLE, 'sub': 'Three Books in One'}) == 'question'


def test_sure_only_when_the_file_names_ours():
    P = [novel('', heads=False), *three()[1:]]; b = book('x', 'Some Other Name', AU); assert one(P, b) == 'wrong' and C.judge(C.read(epub(P)), b, C.Library([b]))['v'] != 'wrong'


def test_copyright_line_with_the_title():
    """F1486: 'Burning Tower: Benjamin Ashwood Book 5', whose copyright page says 'BURNING TOWER TEXT COPYRIGHT © 2018', was 'wrong' ('holds 2 books'): a new download was ordered. Another book named like that is still one."""
    b = book('b', 'Quiet Tower: Ben Ashdown Book 5', AU, [('Ben Ashdown', '5')])
    def file(line): ps = [(f'{i}. {x}', f'<p>{i}</p><p>{x}</p><p>{text(45_000, x)}</p>') for i, x in enumerate(('Akewood', 'The Deep', 'The Village', 'The Mages', 'Quiet Tower', 'The Road', 'Venmoor', 'Dawn', 'A Dead King'), 1)]; return [(None, [('Title Page', f'<p>Quiet Tower</p><p>Ben Ashdown Book 5</p><p>{AU}</p>'), ('Copyright', f'<p>{line}</p><p>{AU.upper()} ALL RIGHTS RESERVED</p>'), *ps])]  # a chapter is called like the book
    for x in ('QUIET TOWER TEXT COPYRIGHT © 2018', 'Quiet Tower © 2018', 'Quiet Tower Copyright (c) 2018', 'Copyright © 2018'): assert judge(file(x), b, C.Library([b]), toc='flat', before=())['v'] == 'right', x
    P = three(**tp('The Heron Has Landed')); P[1] = novel('Touch the Ember', kinds=('Contents',), page=('Touch the Ember', AU, 'TOUCH THE EMBER TEXT COPYRIGHT © 1982')); assert 'Touch the Ember' in judge(P, toc='none')['why']
