"""F1670 - F1684 (user 2026-12-25): more proven sources for photos and biographies of the authors (Wikidata / Wikipedia behind our book, the e-book's own page), the rules that were too strict, asking again, the switch, the button and the numbers in the web UI."""
import io, json, os, re, sys, time, zipfile
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()  # the web UI writes its key at the first import; /config is read-only in the gate
os.environ['DATA_DIR'] = __import__('tempfile').mkdtemp()

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f773_authors import A, E, M, BIO, EB, LIB, Resp, author, env, hc, item, photo  # noqa: E402,F401
import author_sources as S  # noqa: E402

DAY = 86400
WIKI_T = 'Jane Doe (/doʊ/; born 5 May 1960) is a British novelist from Whitby. She worked as a lighthouse keeper on Skomer before The Red Fox was published in 1990.'
OTHER_T = 'Jane Doe was raised in Kentucky, where she trains horses and writes westerns about ranchers. She is married with three children.'


def epub(pages, toc=()):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('META-INF/container.xml', '<container><rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>')
        z.writestr('O/c.opf', '<package><manifest>' + ''.join(f'<item id="p{i}" href="p{i}.xhtml"/>' for i in range(len(pages))) + '<item id="n" href="t.ncx"/></manifest><spine>' + ''.join(f'<itemref idref="p{i}"/>' for i in range(len(pages))) + '</spine></package>')
        z.writestr('O/t.ncx', '<ncx><navMap>' + ''.join(f'<navPoint><navLabel><text>{t}</text></navLabel><content src="p{i}.xhtml"/></navPoint>' for i, t in toc) + '</navMap></ncx>')
        for i, p in enumerate(pages): z.writestr(f'O/p{i}.xhtml', f'<html><body>{p}</body></html>')
    b.seek(0); return b


# ----------------------------------------------------------------------------------------------- F1682 the e-book's own page
def L(*x): return list(x)


def test_about_page():
    M.A, M.E = A, E; n = ['Jane Doe']
    t = 'Jane Doe is a novelist. She lives in Leeds.'
    assert S.about(L('About the Author', t), n) == t and S.about(L('ÜBER DIE AUTORIN', 'Jane Doe, geboren 1960, lebt in Köln.'), n)
    assert S.about(L('About Jane Doe', t), n) == t and S.about(L('A Note About the Author', 'JANE DOE', t), n) == t            # the name as a second heading
    assert S.about(L('About the Author', 'Mary Major is a novelist. She lives in Leeds.'), n) == ''                             # the page of an added excerpt
    assert S.about(L('About the Author', 'Doe is a novelist.'), n) == '' and S.about(L('About the Author', 'Mary Doe is a novelist.'), n) == ''  # the surname alone proves nobody
    assert S.about(L('Contents', 'About the Author', 'Also by Jane Doe', 'Copyright'), n) == ''                                 # the line of the table of contents
    assert S.about(L('About the Author', t, 'Also by Jane Doe', 'The Red Fox'), n) == t and S.about(L('About the Author', t, 'Alle Rechte vorbehalten.', 'Das Werk darf nicht ...'), n) == t  # 'Die Therapie': the imprint below
    assert S.about(L('About the Author', 'Her first novel, by Jane Doe, came out in 2008.'), n) == ''                           # the beginning is missing
    assert S.about(L('About the Translator', t), n) == '' and S.about(L('Chapter 1', 'He asked about the author Jane Doe.'), n) == ''


def test_about_page_of_several_people():
    M.A, M.E = A, E
    p = L('About the Authors', 'Jane Doe is a novelist from Leeds.', 'She has two dogs.', 'John Roe is a painter.', 'He lives in York.')
    assert S.about(p, ['Jane Doe'], ['John Roe']) == 'Jane Doe is a novelist from Leeds.\nShe has two dogs.' and S.about(p, ['John Roe'], ['Jane Doe']) == 'John Roe is a painter.\nHe lives in York.'
    assert S.about(p, ['Jane Doe']) == 'Jane Doe is a novelist from Leeds.\nShe has two dogs.'                                    # a second person ABS does not name


def test_read_about_finds_the_page_behind_long_previews():
    M.A, M.E = A, E; t = '<h1>About the Author</h1><p>Jane Doe is a novelist. She lives in Leeds.</p>'
    many = ['<p>text</p>'] * 15 + [t] + ['<p>preview</p>'] * 40
    assert S.read_about(epub(many), [['Jane Doe']], []) == {} and S.read_about(epub(many, [(15, 'About the Author')]), [['Jane Doe']], []) == {M.key_of('Jane Doe'): 'Jane Doe is a novelist. She lives in Leeds.'}
    assert S.read_about(epub(['<p>x</p>', t]), [['Jane Doe']], [])
    import ebook_content
    with pytest.raises(ebook_content.Unreadable): S.read_about(io.BytesIO(b'no zip'), [['Jane Doe']], [])


@pytest.fixture
def ebooks(monkeypatch):
    import ebook_content as C
    M.A, M.E = A, E; opened, files = [], {}
    def fetch(a, i, size=0):
        opened.append(i); f = files.get(i)
        if f is None: raise IOError('ABS answers 500')
        return epub(f)
    monkeypatch.setattr(C, 'fetch', fetch); monkeypatch.setattr(C, 'night', lambda now=None: ebooks_night[0])
    ebooks_night[0] = True
    return opened, files


ebooks_night = [True]


def person(*ids, **k): return {'names': ['Jane Doe'], 'books': [{'id': i, 'epub': True, 'title': i, 'lang': 'English', 'added': k.get('added', 0), 'au': ['Jane Doe']} for i in ids]}


def test_ebooks_each_file_once_at_most_three_a_person(ebooks):
    opened, files = ebooks; files.update({x: ['<p>text</p>'] for x in 'abcd'}); cache = {}
    p = person(*'abcd'); assert S.ebooks([p], cache) == 0 and len(opened) == 3 and not S.unread(p, cache)
    S.ebooks([p], cache); assert len(opened) == 3 and S.own_pages(p, cache) == []
    q = person('e', 'f'); files.update(e=['<h1>About the Author</h1><p>Jane Doe is a novelist.</p>'], f=['<p>x</p>'])
    S.ebooks([q], cache); assert opened[3:] == ['e'] and S.own_pages(q, cache) == ['Jane Doe is a novelist.']


def test_ebooks_by_day_only_new_ones_and_no_answer_is_no_no(ebooks):
    opened, files = ebooks; files['a'] = ['<p>x</p>']; ebooks_night[0] = False; cache = {}
    assert S.ebooks([person('a')], cache) == 1 and not opened and S.unread(person('a'), cache)
    assert S.ebooks([person('a', added=time.time() * 1000)], cache) == 0 and opened == ['a']
    ebooks_night[0] = True; assert S.ebooks([person('gone')], cache) == 1 and 'gone' not in cache['eb'] and S.unread(person('gone'), cache)   # ABS did not deliver it
    n = len(opened); ps = [{**person(f'x{i}'), 'names': [f'Jane Doe{i}']} for i in range(9)]; files.update({f'x{i}': ['<p>x</p>'] for i in range(9)})
    assert S.ebooks(ps, cache, budget=4) == 5 and len(opened) == n + 4


# ----------------------------------------------------------------------------------------------- F1680 Wikidata
class Wiki:
    """The three addresses; down = these hosts give no answer."""
    def __init__(self): self.asked, self.down, self.pic, self.lic, self.alias, self.human, self.author, self.qid = [], set(), 'Jane Doe 2010.jpg', 'CC BY-SA 4.0', [], 'Q5', ['Q9', 'Q8'], None
    def __call__(self, url, params, accept, free=False):
        host = url.split('/')[2]; 
        if host == 'query.wikidata.org': assert free; return {'results': {'bindings': []}}   # F2481, F2482: nothing there; not counted
        if host == 'openlibrary.org': assert free; return {'docs': []}
        self.asked.append((host, params)); assert free
        if host in self.down: return None
        if host == 'www.wikidata.org':
            c = lambda *v: [{'rank': 'normal', 'mainsnak': {'datavalue': {'value': x}}} for x in v]
            ids = params['ids'].split('|'); assert len(ids) <= 50
            if params['props'] == 'claims': return {'entities': {q: {'claims': {'P50': c(*({'id': a} for a in self.author))}} for q in ids}}
            return {'entities': {q: {'labels': {'en': {'value': 'Jane Doe' if q == 'Q9' else 'Mary Major'}}, 'aliases': {'en': [{'value': x} for x in self.alias]} if q == 'Q9' else {}, 'claims': {'P31': c({'id': self.human}), 'P18': c(self.pic) if self.pic else []},
                                     'sitelinks': {'enwiki': {'title': 'Jane Doe' if q == 'Q9' else 'Mary Major'}}} for q in ids}}
        if host == 'commons.wikimedia.org':
            assert params['titles'] == 'File:' + self.pic
            return {'query': {'pages': {'1': {'title': params['titles'], 'imageinfo': [{'url': 'https://upload.wikimedia.org/x/full.jpg', 'thumburl': 'https://upload.wikimedia.org/x/500px.jpg', 'width': 2000, 'mime': 'image/jpeg', 'extmetadata': {'LicenseShortName': {'value': self.lic}, 'Artist': {'value': '<a href="x">Ann Lens</a>'}}}]}}}}
        assert host == 'en.wikipedia.org' and params['titles'] == 'Jane Doe'
        return {'query': {'pages': {'7': {'title': 'Jane Doe', 'extract': WIKI_T, 'pageprops': {'wikibase_item': self.qid or 'Q9'}}}}}


@pytest.fixture
def wiki(env, monkeypatch):
    w = Wiki(); monkeypatch.setattr(S.YS, '_get', w); monkeypatch.setattr(S.YS, 'ENABLED', True); monkeypatch.setattr(S.YS, 'SIMULATED', False); monkeypatch.setattr(S, 'ebooks', lambda *a: 0)
    monkeypatch.setattr(S.YS, 'CACHE', {f'{LIB}_i1': {'wd': [{'q': 'Q1', 'l': True}], 'wd_ts': 1}}); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EB])
    w.run = lambda *a, **k: env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, *a, **k); w.dir = env.dir
    return w


def test_wikidata_fills_photo_and_text(wiki):
    st, s, j = wiki.run(); a = s.find('a1')
    assert (st['bio'], st['photo'], st['complete']) == (1, 1, 1) and a['description'] == 'Jane Doe (born 5 May 1960) is a British novelist from Whitby. She worked as a lighthouse keeper on Skomer before The Red Fox was published in 1990. ' + S.WIKI
    assert any('CC BY-SA 4.0, Ann Lens' in x[6] and x[5] == 'https://upload.wikimedia.org/x/500px.jpg' for x in j)                 # the photographer and the licence stand in the journal
    assert [h for h, _ in wiki.asked] == ['www.wikidata.org', 'www.wikidata.org', 'commons.wikimedia.org', 'en.wikipedia.org']     # four requests; nothing about the co-author Mary Major
    n = len(wiki.asked); M.run_task(A, [LIB]); assert len(wiki.asked) == n


@pytest.mark.parametrize('change', [dict(human='Q16017119'), dict(author=['Q8']), dict(author=[])])
def test_wikidata_other_person(wiki, change):
    """A collective pen name, another author's work (same title, same surname), no author at all: nothing."""
    for k, v in change.items(): setattr(wiki, k, v)
    st, s, _ = wiki.run(); assert not s.writes and st['open'] == 1 and len(wiki.asked) <= 2


def test_wikidata_refuses(wiki):
    wiki.lic = 'Fair use'; wiki.qid = 'Q77'  # no free licence; the title leads to the article of somebody else
    st, s, _ = wiki.run(); assert not s.writes and 'no free licence' in json.loads(wiki.dir.joinpath(M.OPEN).read_text())['a1']['why']


@pytest.mark.parametrize('host', ['www.wikidata.org', 'commons.wikimedia.org', 'en.wikipedia.org'])
def test_no_answer_is_asked_again(wiki, host):
    wiki.down = {host}; st, s, _ = wiki.run(); x = json.loads(wiki.dir.joinpath(M.STATE).read_text())['a1']; assert x['again'] == 1 and not x.get('done')
    assert M.due(s.find('a1'), x, time.time() + 2 * DAY)
    wiki.down = set(); x['t'] -= 2 * DAY; wiki.dir.joinpath(M.STATE).write_text(json.dumps({'a1': x})); M.run_task(A, [LIB]); assert s.find('a1')['imagePath'] and s.find('a1')['description']


def test_wikidata_only_through_a_sure_entry_of_the_book(wiki):
    for w in ({'q': 'Q1', 'l': False}, {'q': 'Q1', 'l': True, 'x': 1}): S.YS.CACHE[f'{LIB}_i1']['wd'] = [w]; assert S.works_of([{'key': f'{LIB}_i1'}]) == []
    S.YS.CACHE.clear(); st, s, _ = wiki.run(); x = json.loads(wiki.dir.joinpath(M.STATE).read_text())['a1']; assert not wiki.asked and x['soon'] == 1   # Wikidata was not asked about the book yet: soon, once
    assert not M.due(s.find('a1'), x, time.time() + 2 * DAY) and M.due(s.find('a1'), x, time.time() + 4 * DAY) and not M.due(s.find('a1'), {**x, 'n': 2}, time.time() + 4 * DAY)


def test_two_people_behind_our_books_give_nothing():
    M.A, M.E = A, E; c = {'wdw': {'Q1': {'a': ['Q9']}, 'Q2': {'a': ['Q7']}}, 'wdp': {'Q9': {'q5': 1, 'n': ['Jane Doe']}, 'Q7': {'q5': 1, 'n': ['Jane Doe']}}}; old = dict(S.YS.CACHE)
    try:
        S.YS.CACHE.update({'k1': {'wd': [{'q': 'Q1', 'l': 1}]}, 'k2': {'wd': [{'q': 'Q2', 'l': 1}]}, 'k3': {'wd': [{'q': 'Q3', 'l': 1}]}}); p = lambda *k: {'names': ['Jane Doe'], 'books': [{'key': x} for x in k]}
        assert S.person(p('k1'), c)['q'] == 'Q9' and S.person(p('k1', 'k2'), c) == {} and S.person(p('k3'), c) is None and S.person({**p('k1'), 'split': True}, c) == {}
    finally: S.YS.CACHE.clear(); S.YS.CACHE.update(old)


def test_picture_names_and_licences():
    f = lambda name, lic='CC BY 2.0', mime='image/jpeg', w=2000: S.picture({'imageinfo': [{'url': 'u', 'thumburl': 't', 'width': w, 'mime': mime, 'extmetadata': {'LicenseShortName': {'value': lic}}}]}, name)
    assert f('Jane Doe 2010.jpg')['url'] == 't' and f('Jane Doe.jpg', w=400)['url'] == 'u' and f('Jane Doe.jpg', 'Public domain').get('url') and f('Jane Doe.jpg', 'CC0').get('url')
    for n in ('Jane Doe signature.jpg', 'Grab Jane Doe.jpg', 'Jane Doe and John Roe.jpg', 'Doe & Roe.jpg', 'Jane_Doe_statue.jpg', 'Jane Doe Logo.png', 'Geburtshaus Jane Doe.jpg'): assert 'url' not in f(n), n
    assert 'url' not in f('Jane Doe.jpg', '') and 'url' not in f('Jane Doe.jpg', 'CC BY-NC 2.0') and 'url' not in f('Jane Doe.svg', mime='image/svg+xml') and 'url' not in S.picture({'missing': ''}, 'Jane Doe.jpg')


def test_intro():
    assert S.intro('Jane Doe (German: [ˈjaːnə]; born 1960) is a writer.').startswith('Jane Doe (born 1960)') and S.intro('Jane Doe ( ; born 1960) is .') == 'Jane Doe (born 1960) is.'


def test_a_witness_against_a_namesake_of_the_shop(wiki):
    """F1679 ('John Williams' of 'Stoner'): the shop links our novel to a namesake who also writes; the article about our author says something else."""
    st, s, _ = wiki.run(None, {'B000000001': ('Jane Doe', OTHER_T, 'http://p/horse.jpg')}, {'Jane Doe': {'B000000001'}}); a = s.find('a1')
    assert a['description'].startswith('Jane Doe (born 5 May 1960)') and ('post', 'a1', {'url': 'https://upload.wikimedia.org/x/500px.jpg'}) in s.writes and not a['asin']


def test_license_note_reaches_the_twin():
    M.A, M.E = A, E; t = 'Jane Doe is a British novelist and wrote The Red Fox. She lives in Leeds. ' + S.WIKI
    p = {'names': ['Jane Doe'], 'split': False, 'hc': [], 'books': [{'id': 'i', 'title': 'The Red Fox', 'lang': 'English'}], 'objs': [{'a': {'id': 'x', 'name': 'Jane Doe', 'description': t}, 'hc': []}, {'a': {'id': 'y', 'name': 'Jane Doe'}, 'hc': []}]}
    assert M.plan_person(p, {}, {'aud': {}, 'book': {}, 'hc': {}, 'img': {}}, {})['bio'] == t


# ----------------------------------------------------------------------------------------------- rules that were too strict
def cache_of(texts): return {'aud': {f'B{i:09d}|us': {'t': time.time(), 'asin': f'B{i:09d}', 'name': f'N{i}', 'description': t, 'image': ''} for i, t in enumerate(texts)}, 'book': {}, 'hc': {}, 'img': {}}


def test_same_story_counts_only_rare_words():
    M.A, M.E = A, E; c = cache_of([f'Author number{i} writes bestselling thrillers, lives in London and won a prize for journalism word{i}a word{i}b.' for i in range(300)]); M.count_words(c)
    a, b = 'Jane Doe grew up in Whitby, kept a lighthouse on Skomer and studied falconry.', 'A falconry teacher from Whitby, Jane Doe looked after the lighthouse.'
    try:
        assert M.same_story(a, b, ['Jane Doe']) and not M.same_story('Jane Doe writes bestselling thrillers, lives in London, won a prize for journalism.', 'Jane Doe of London: thrillers, journalism, a prize, bestselling.', ['Jane Doe'])
        assert not M.same_story(a, 'Jane Doe comes from Whitby.', ['Jane Doe'])
        M.count_words(cache_of(['x'])); assert not M.same_story(a, b, ['Jane Doe'])                                               # too few texts to know what is rare
    finally: M._SEEN.update(df=None, n=0)


def test_page_without_text_at_three_audiobooks(env):
    """F1673 ('James E. Wisher'): the shop shows the page at every one of 3+ audiobooks; two are not enough, another name neither."""
    go = lambda n, page='Jane Doe': env({LIB: [author('a1', 'Jane Doe', numBooks=n)]}, {LIB: [item(f'i{k}', f'Red Fox {"abc"[k]}', 'Jane Doe', asin=f'A{k}') for k in range(n)]}, None, {'B000000001': (page, '', 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}})[0]
    assert go(3).get('photo') == 1; os.remove(env.dir / M.STATE); assert not go(2).get('photo'); os.remove(env.dir / M.STATE); assert not go(3, 'Jane A. Doe').get('photo')


def test_the_shop_of_the_books_language(env, monkeypatch):
    """F1674 ('Uschi Zietsch', 'Andreas Gruber')"""
    asked = []; de = 'Jane Doe wurde 1960 in München geboren, ist eine deutsche Autorin und lebt mit ihrer Familie in Köln.'
    monkeypatch.setattr(M, '_audnexus', lambda path, region: asked.append((path, region)) or ({'name': 'Jane Doe', 'description': de, 'image': 'http://p/1.jpg'} if region == 'de' else {}))
    go = lambda lang: env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'Der rote Fuchs', 'Jane Doe', lang=lang)]}, None, {'B000000001': ('Jane Doe', '', '')}, {'Jane Doe': {'B000000001'}})
    st, s, _ = go('German'); assert st['bio'] == st['photo'] == 1 and s.find('a1')['description'] == de and asked == [('authors/B000000001', 'de')]
    os.remove(env.dir / M.STATE); asked.clear(); st, s, _ = go('English'); assert not s.writes and asked == [('authors/B000000001', 'uk')]
    os.remove(env.dir / M.STATE); monkeypatch.setattr(M, '_audnexus', lambda *a: None); go('English'); assert json.loads(env.dir.joinpath(M.STATE).read_text())['a1']['again'] == 1


def test_profession_and_subject():
    """F1675 ('Paul Davies', 'Ian Morris'); the veterinarian and quantum physics stay apart."""
    M.A, M.E = A, E; b = lambda t, *g: [{'title': t, 'genres': list(g)}]
    assert M.supported('Paul Davies is an internationally acclaimed physicist.', b('The Demon in the Machine', 'Physics'), [], False) and M.supported('Ian Morris is an archaeologist.', b('Why the West Rules', 'History'), [], False)
    assert not M.supported('Frank Verstraete is a veterinarian and dental surgeon for small animals.', b('Why Nobody Understands Quantum Physics', 'Physics', 'Science'), [], False)
    assert not M.supported('Ian Morris is an economist.', b('Why the West Rules', 'History'), [], False) and not M.supported('', b('A', 'History'), [], False)


def test_page_that_names_our_book_is_no_clash(env):
    """F1670 ('Taylor Branch', 'Ken Follett'): Hardcover's two sentences and the page have no word in common, but the page names our book."""
    st, s, _ = env({LIB: [author('a1', 'Jane Doe', description='x')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', bio='Jane Doe, historian of the Victorian railways, chronicled engineers, bridges, tunnels, stations, signalmen, strikes and disasters throughout Yorkshire.')])},
                   {'B000000001': ('Jane Doe', 'Jane Doe wrote The Red Fox, translated into thirty languages, filmed twice and performed as an opera in Milan, Vienna, Sydney and Toronto.', 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}})
    assert st['photo'] == 1


def test_small_portrait_only_when_nothing_bigger(env, monkeypatch):
    """F1676 ('Frederick Forsyth', 172x315)"""
    assert M.nearly_big('picture too small (172x315)') and not M.nearly_big('picture too small (120x120)') and not M.nearly_big('picture too small (150x199)') and not M.nearly_big('logo / placeholder (flat picture)') and not M.nearly_big('')
    monkeypatch.setattr(M, 'fetch_image', lambda u, c, cov=(), side=200: c['img'].setdefault(u if side == 200 else f'{u}#{side}', {'t': int(time.time()), 'why': 'picture too small (172x315)' if 'small' in u and side == 200 else '', 'sha': u}))
    go = lambda big: env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', bio=BIO, image=big)])}, {'B000000001': ('Jane Doe', BIO, 'http://p/small.jpg')}, {'Jane Doe': {'B000000001'}})[1].writes
    assert ('post', 'a1', {'url': 'http://p/big.jpg'}) in go('http://p/big.jpg'); os.remove(env.dir / M.STATE); assert ('post', 'a1', {'url': 'http://p/small.jpg'}) in go('')


def test_image_fault_side():
    pytest.importorskip('PIL'); M.A, M.E = A, E
    assert 'small' in M.image_fault(photo(172, 315)) and M.image_fault(photo(172, 315), (), 150) == '' and 'small' in M.image_fault(photo(120, 120), (), 150)


def test_cover_or_logo_by_its_lettering(monkeypatch):
    """F1684 ('JF Brink': 'TheFirstDefier / DEFIANCE / BOOK ELEVEN'); a credit line, one word on a shirt and a street sign at the side are none."""
    import cover_text; seen = [None]; monkeypatch.setattr(cover_text, 'examine', lambda d, im=None: seen[0])
    f = lambda *x: seen.__setitem__(0, {'x': [list(l) for l in x]}) or M.lettered(b'x')
    assert f(['DANTE KING', 98, 504, 66, 47], ['BREEDER', 97, 502, 893, 116]) and M.kind(f(['QUEST FORGE', 97, 500, 500, 90], ['EST. 2020', 98, 500, 700, 50])) == 'unusable'
    assert not f(['Author:Christopher Hitchens', 97, 511, 912, 35], ['Photo Credit:Christian Witkin', 96, 502, 957, 35]) and not f(['NAVY', 97, 500, 800, 60]) and not f(['Additional', 93, 855, 767, 42], ['Parking', 95, 863, 810, 57]) and not f()
    seen[0] = None; assert M.lettered(b'x') == ''; monkeypatch.setattr(cover_text, 'examine', lambda d, im=None: 1 / 0); assert M.lettered(b'x') == ''


def test_one_picture_at_two_people():
    """F1677: 'Patrick deWitt' and 'Okina Baba' share the shop's placeholder; 'Erich M. Remarque' is Erich Maria Remarque; two David Mitchells are two people."""
    M.A, M.E = A, E; img = {'img': {'u': {'sha': 's'}}, 'aud': {}, 'hc': {}}; pl = lambda n, asin='', split=False: ({'names': [n], 'split': split}, {'image': 'u', 'asin': asin})
    f = lambda *p, **c: M.foreign_pictures(list(p), {**img, **c})
    assert f(pl('Patrick deWitt', 'B1'), pl('Okina Baba', 'B2')) == {'s'} and not f(pl('Erich M. Remarque'), pl('Erich Maria Remarque')) and not f(pl('Plum Parrot', 'B1'), pl('MC Gallup', 'B1')) and f(pl('David Mitchell', split=True), pl('David Mitchell', split=True)) == {'s'}
    assert f(pl('Patrick deWitt', 'B1'), aud={'x': {'name': 'Okina Baba', 'asin': 'B2', 'image': 'u'}}) == {'s'}                      # seen at somebody else before
    assert not f(pl('Patrick deWitt', 'B1'), aud={'x': {'name': 'Patrick deWitt', 'asin': 'B1', 'image': 'u'}})


# ----------------------------------------------------------------------------------------------- F1678 asking again, F1683 tidy, F1671 numbers
def test_open_ones_are_asked_again():
    now = 10 ** 9; a = author('a', 'X Y'); s = {'t': now, 'name': 'X Y', 'n': 5, 'books': 1, 'v': M.RULES}; at = lambda d, **k: M.due(a, {**s, **k}, now + d * DAY)
    assert not at(100) and not at(179) and at(211) and {at(d) for d in range(180, 211)} == {True, False} or at(180)                    # every 180 days, spread over a month
    assert at(1, v=1) and not at(1, v=1, done=1) and not at(200, v=M.RULES, n=2, t=now + 199 * DAY)
    assert not M.due({**a, 'description': 'x', 'imagePath': 'y'}, {**s, 'v': 1}, now + 400 * DAY)


def test_old_entries_are_looked_at_once_under_new_rules(env):
    t = int(time.time()); st, s, _ = env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, state={'a1': {'t': t, 'name': 'Jane Doe', 'n': 1, 'books': 1}})
    assert st['due'] == 1 and M.run_task(A, [LIB]) == {'due': 0} and M.run_task(A, [LIB], now_all=True)['due'] == 1 and M._DAYS == [1]
    M.run_task(A, [LIB]); assert M._DAYS == [M.CACHE_DAYS]


def test_ebook_night_is_no_new_question(env, monkeypatch):
    monkeypatch.setattr(M, 'more_sources', lambda plans, *a: plans[0][1].update(eb=1)); night = [False]; monkeypatch.setattr(M, 'night', lambda: night[0])
    _, s, _ = env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}); x = lambda: json.loads(env.dir.joinpath(M.STATE).read_text())['a1']
    assert x()['eb'] == 1 and x()['n'] == 1 and M.run_task(A, [LIB])['due'] == 0; night[0] = True; assert M.run_task(A, [LIB])['due'] == 1 and x()['n'] == 1


def test_open_list_forgets_what_is_filled_and_numbers(env):
    """15 entries of 2026-12-21 still said 'photo: not written' beside a photo."""
    env.dir.joinpath(M.OPEN).write_text(json.dumps({'a1': {'name': 'Jane Doe', 'lib': LIB, 'why': 'photo: not written'}, 'a2': {'name': 'John Roe', 'lib': LIB, 'why': 'biography: text too short | photo: not written'}, 'gone': {'name': 'X', 'lib': LIB, 'why': 'photo: x'}, 'z': {'name': 'Y', 'lib': 'other', 'why': 'photo: x'}}))
    full = dict(description='t', imagePath='p'); t = int(time.time())
    env({LIB: [author('a1', 'Jane Doe', **full), author('a2', 'John Roe', imagePath='p'), author('a3', 'Various'), author('a4', 'Ann Poe', numBooks=0)]}, {LIB: []}, state={'a2': {'t': t, 'name': 'John Roe', 'n': 1, 'books': 1, 'v': M.RULES}})
    d = json.loads(env.dir.joinpath(M.TOTALS).read_text()); assert d['libs'] == {LIB: {'n': 2, 'photo': 2, 'bio': 1, 'both': 1}} and d['why'] == {'photo': {}, 'biography': {'unusable': 1}}


def test_numbers_after_the_writes_and_never_from_half_a_listing(env, monkeypatch):
    au = {LIB: [author('a1', 'Jane Doe'), author('a2', 'John Roe')], EB: []}; it = {LIB: [item('i1', 'The Red Fox', 'Jane Doe'), item('i2', 'Blue Whale', 'John Roe')], EB: []}
    _, s, _ = env(au, it, None, {'B000000001': ('Jane Doe', BIO, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}}); f = env.dir.joinpath(M.TOTALS); d = json.loads(f.read_text())
    assert d['libs'][LIB] == {'n': 2, 'photo': 1, 'bio': 1, 'both': 1} and d['why']['photo'] == {'no_record': 1}
    g = s.get; monkeypatch.setattr(s, 'get', lambda url, **k: Resp({}, 500) if EB in url else g(url, **k)); f.unlink(); M.run_task(A, [LIB, EB]); assert not f.exists()


def test_kinds():
    for w, k in (('product: refused by hand; hardcover: picture too small (1x1)', 'hand'), ("author ID belongs to 'X'", 'namesake'), ('no proven record (no Audible product, no Hardcover match with this name)', 'no_record'), ('hardcover: picture too small (90x90)', 'unusable'),
                 ('the proven records have no photo', 'empty'), ('the Audible author page has no text to check it against our books', 'empty'), ('Audnexus gave no answer', 'no_answer'), ('', 'empty')): assert M.kind(w) == k, w


def test_tidy_only_the_shops_own_words(env):
    """F1683: 'Find him on Patreon at', 'D&amp;D' in the text ABS loaded; a text somebody wrote stays, and so does one that would lose its beginning."""
    raw = 'Jane Doe plays D&amp;D and is the author of many books. She was born in London and lives in Leeds.  Find her on Patreon at'
    lost = 'Sign up for the newsletter of Jane Doe at  She was born in London and lives in Leeds with her family and two dogs in a house.'
    full = lambda i, n, d, asin: author(i, n, description=d, imagePath='p', asin=asin)
    st, s, j = env({LIB: [full('a1', 'Jane Doe', raw, 'B000000001'), full('a2', 'Jane Doe', raw + ' My own words.', 'B000000001'), full('a3', 'Jane Doe', lost, 'B000000002'), full('a4', 'Jane Doe', raw, None)]}, {LIB: []}, None,
                   {'B000000001': ('Jane Doe', raw, ''), 'B000000002': ('Jane Doe', lost, '')}, {'Jane Doe': {'B000000001', 'B000000002'}})
    assert [w[1] for w in s.writes] == ['a1'] and s.find('a1')['description'] == 'Jane Doe plays D&D and is the author of many books. She was born in London and lives in Leeds.' and j[0][4] == raw
    M.run_task(A, [LIB]); assert len(s.writes) == 1


# ----------------------------------------------------------------------------------------------- web UI
@pytest.fixture
def ui(monkeypatch):
    from webui import app as W, core
    st, started = {'ABS_URL': 'x', 'API_TOKEN': 'x', 'UI_LANGUAGE': 'en', 'must_change_password': False}, []
    monkeypatch.setattr(core, 'load_settings', lambda: {**core.DEFAULTS, **st}); monkeypatch.setattr(core, 'abs_libraries', lambda *a, **k: [])
    monkeypatch.setattr(core.RUNNER, 'start', lambda *a, **k: started.append((a, k)) or ('rid', None)); monkeypatch.setattr(core.RUNNER, 'running', lambda: False)
    c = W.app.test_client()
    with c.session_transaction() as s: s['auth'] = True
    return core, c, st, started, W


def test_switch_and_button(ui, monkeypatch):
    core, c, st, started, W = ui
    assert core.DEFAULTS['AUTHOR_META'] is True and 'AUTHOR_META' in core.SCRIPT_KEYS and core.script_env({**core.DEFAULTS, 'AUTHOR_META': False})['AUTHOR_META'] == 'false'
    for l_, w_, n_ in (('en', 'Fill now', 'Photos and biographies of the authors'), ('de', 'Jetzt ergänzen', 'Fotos und Biografien der Autoren')):
        st['UI_LANGUAGE'] = l_; h = c.get('/settings').get_data(as_text=True); assert f'>{w_}</button>' in h and n_ in h and 'action="/authors/fill"' in h and 'name="AUTHOR_META"' in h
    c.post('/authors/fill'); c.post('/authors/fill', data={'dry': 'on', 'backup': 'on'})
    assert [(k['dry_run'], k['run_settings']) for _, k in started] == [(False, {'AUTHORS_NOW': True, 'ABS_BACKUP': False}), (True, {'AUTHORS_NOW': True, 'ABS_BACKUP': True})]
    st['AUTHOR_META'] = False; r = c.post('/authors/fill'); assert '/settings' in r.location and len(started) == 2                       # switched off: no path starts it
    st['AUTHOR_META'] = True; assert '/login' in W.app.test_client().post('/authors/fill').location and len(started) == 2
    monkeypatch.setattr(core.RUNNER, 'start', lambda *a, **k: (None, 'A scan is already running.')); assert '/settings' in c.post('/authors/fill').location


def test_numbers_on_the_overview(ui, tmp_path, monkeypatch):
    core, c, st, _, _ = ui; monkeypatch.setattr(core, 'CONFIG_DIR', str(tmp_path)); assert core.author_status() is None and 'id="authors"' in c.get('/').get_data(as_text=True)
    (tmp_path / 'author_meta_totals.json').write_text(json.dumps({'t': 1.8e9, 'libs': {'a': {'n': 100, 'photo': 80, 'bio': 90, 'both': 75}, 'b': {'n': 100, 'photo': 70, 'bio': 60, 'both': 55}}, 'why': {'photo': {'empty': 40, 'hand': 10}, 'biography': {'empty': 50}}}))
    s = core.author_status(); assert s['rows'] == [('Photo', 150, 75.0), ('Biography', 150, 75.0), ('Both', 130, 65.0)] and s['why'] == [('The proven sources have none', 40, 50), ('Refused by hand', 10, 0)]
    for l_, w_ in (('en', 'Why some are missing'), ('de', 'Warum einige fehlen')): st['UI_LANGUAGE'] = l_; h = c.get('/').get_data(as_text=True); assert w_ in h and '150 / 200' in h
    (tmp_path / 'author_meta_totals.json').write_text('[]'); assert core.author_status() is None


def test_every_kind_has_words_and_every_word_is_german():
    from webui import core, i18n
    src = open(M.__file__, encoding='utf-8').read(); assert set(re.findall(r"\('(\w+)', r'", src[src.index('def kind('):src.index('def totals(')])) | {'empty', 'waiting'} == {k for k, _ in core.AUTHOR_WHY}
    for t in [w for _, w in core.AUTHOR_WHY] + ['Fill now', 'Photo', 'Biography', 'Both', 'Authors', 'Photos and biographies of the authors', next(f[4] for f in core.FIELDS if f[0] == 'AUTHOR_META')]: assert t in i18n.DE, t


def test_the_task_respects_the_switch():
    src = open(A.__file__, encoding='utf-8').read()
    calls = [m.start() for m in re.finditer(r'authors_meta\.run_task\(', src)]; assert len(calls) == 3 and all('AUTHOR_META' in src[max(0, i - 700):i] for i in calls)
