"""F2340 - F2345 (owner, 2026-12-26): illustrators off finished books, a small author photo rather than none, the ordinary book's ratings on dramatized productions, a genre only one volume of a series carries."""
import copy, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A
import abs_series as S
import authors_meta as M
import ebook_meta as E
import first_credits as FC
import graphic_audio as G
import rating_block as RB
from test_f1970_graphic_audio import w, soul, item, prod, html_, pic  # noqa: F401
from test_f2120_side_authors import w as aw, MG  # noqa: F401
from test_f773_authors import item as aitem

E.A = A
W, D = 'Greg Weisman', 'Samwise Didier'
ARTIST = [{'label': D, 'description': 'American artist'}]
same = lambda a, b: E.person_key871(a) == E.person_key871(b)


# ---------------------------------------------------------------- F2340
def test_f2340_who_may_be_an_illustrator():
    f = lambda names=(W, D), lead=W, roles=((W, 'author'),), g=('Fantasy',), at=(): FC.drawn2340(list(names), lead, roles and [list(r) for r in roles], list(g), lambda n: n in at, same)
    assert f() == [D] and f([D, W]) == [D]
    assert not f(roles=None) and not f(roles=((W, 'author'), (D, 'author'))) and not f(roles=((W, 'author'), (D, ''))) and not f(roles=((D, 'author'),)) and not f(roles=((W, ''),))  # nothing known; Hardcover names him, whatever the role; the lead is not its author
    assert not f([W]) and not f([W, D, 'A B', 'C D']) and not f(lead='') and not f(at=(D,)) and not f([W, 'Touzai'])  # alone, an anthology, another title of his here, one word (a pen name)
    assert not any(f(g=(x,)) for x in ('Manga', 'Graphic Novel', 'Comics', 'Picture Books', 'Anthologies'))


def test_f2340_only_an_artist_who_does_not_write():
    a = FC.artist2340
    assert a(D, ARTIST) and a(D, [{'label': 'samwise didier', 'description': 'painter and illustrator'}])
    assert not a(D, []) and not a(D, None) and not a(D, [{'label': 'Didier', 'description': 'artist'}]) and not a(D, ARTIST + [{'label': D, 'description': 'American writer'}])
    assert not any(a(D, [{'label': D, 'description': x}]) for x in ('artist and author', 'comics artist', 'illustrator and novelist', 'footballer', None))


def test_f2340_artists_of_another_kind_and_namesakes():
    a = lambda *ds, **k: FC.artist2340(D, [{'label': D, 'description': x} for x in ds], **k)
    assert not any(a(x) for x in ('American game designer', 'martial artist', 'American recording artist', 'make-up artist', 'performance artist', 'fashion designer', 'artist and photographer'))
    assert not a('American artist', 'American politician') and not a('American artist', None) and a('American artist', 'family name') and a('American artist', 'Belgian illustrator')  # who of them it is, nobody says
    assert not a('American artist (1809-1869)', year='2016') and not a('American artist (1809-1869)') and not a('German painter, born 1928', year='1930') and a('German painter, born 1928', year='1980') and a('American artist (born 1971)', year='2016')
    assert not a('American artist', facts=True) and a('American illustrator', facts=True)  # non-fiction: artists write there


def test_f2340_the_text_of_the_book_speaks_of_him():
    n = FC.named2340
    assert n(D, 'Weisman and <b>Samwise Didier</b> tell the story of Aram.') and not n(D, '') and not n(D, None) and not n(D, 'An epic series set in Azeroth.') and not n(D, 'With illustrations by Samwise Didier.')


@pytest.fixture
def stock(monkeypatch, tmp_path):
    """run() -> the authors after the pass; one book, Hardcover's record (roles) and Wikidata's answer (found; None = no answer)"""
    x = type('X', (), {})(); x.roles, x.found, x.asked, x.kept, x.held = [[W, 'author']], ARTIST, [], {}, {}
    x.its = [('a', {'id': '1', 'relPath': f'{W}/WoW/01 - Traveler', 'media': {'metadata': {'title': 'World of Warcraft: Traveler', 'authorName': f'{W}, {D}', 'genres': ['Fantasy']}}})]
    monkeypatch.setattr(A, 'HC_CACHE', {'a_1': {'id': '77'}, 'a_2': {'id': '78'}, 'e_1': {'id': '77'}}); monkeypatch.setattr(A, 'CO_AUTHORS889', x.held); monkeypatch.setattr(E, 'hc_books871', lambda ids: x.asked.append(sorted(ids))); monkeypatch.setattr(E, 'kept_roles1351', lambda h: ([], x.roles) if x.roles else None)
    monkeypatch.setattr(E, 'answer_get855', lambda k: x.kept.get(k)); monkeypatch.setattr(E, 'answer_put855', lambda k, v: x.kept.update({k: v})); monkeypatch.setattr(A.YS, 'ENABLED', True)
    monkeypatch.setattr(A.YS, '_get', lambda u, p, *a, **k: x.asked.append(p['search']) or (None if x.found is None else {'search': x.found}))
    def put(it, k, up, src, what): assert src == 'no_author2132'; it['media']['metadata']['authorName'] = ', '.join(a['name'] for a in up['authors']); return True
    def run(ebooks=()): x.asked.clear(); E.art_pass2340(list(ebooks), x.its, put); return [i['media']['metadata']['authorName'] for _, i in x.its]
    x.run = run; return x


def test_f2340_the_stock(stock):
    assert stock.run() == [W] and stock.asked == [[77], D] and stock.run() == [W] and stock.asked == [[]]  # twice: nothing left to ask


def test_f2340_the_step_asks_text_year_and_library(stock, monkeypatch):
    both = f'{W}, {D}'; m = stock.its[0][1]['media']['metadata']
    m['description'] = 'Greg Weisman and Samwise Didier send Aram to sea.'; assert stock.run() == [both]; m['description'] = ''
    stock.found = [{'label': D, 'description': 'American artist (1809-1869)'}]; m['publishedYear'] = '2016'; stock.kept.clear(); assert stock.run() == [both]
    stock.found = ARTIST; stock.kept.clear(); monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: l == 'a'); assert stock.run() == [both]
    monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: False); assert stock.run() == [W]


def test_f2340_a_real_co_author_stays(stock):
    both = f'{W}, {D}'; b = stock.its[0][1]['media']['metadata']
    for k, v in (('found', None), ('found', []), ('found', [{'label': D, 'description': 'American writer'}]), ('roles', None), ('roles', [[W, 'author'], [D, 'author']])):
        was = getattr(stock, k); setattr(stock, k, v); stock.kept.clear(); assert stock.run() == [both], (k, v); setattr(stock, k, was)
    stock.kept.clear(); stock.held['a_1'] = {'a': [D]}; assert stock.run() == [both]; stock.held.clear()  # a title page names him (F889)
    other = ('e', {'id': '1', 'relPath': f'{D}/Art', 'media': {'metadata': {'title': 'The Art of Didier', 'authorName': D}}}); assert stock.run([other]) == [both]  # his own book stands here
    stock.its[0][1]['relPath'] = 'Someone/01'; assert stock.run() == [both]  # the folder names neither
    stock.found = None; stock.its[0][1]['relPath'] = f'{W}/01'; stock.run(); assert not stock.kept; stock.found = ARTIST; assert stock.run() == [W]  # no answer is not kept


# ---------------------------------------------------------------- F2341
MIURA = M.ANILIST2341 + 'n96868-R5aBOYlTExZR.jpg'


def manga(aw, monkeypatch, name='Kentaro Miura', url=MIURA, series='Berserk', away=False):
    import manga_meta as MM
    a = aw.add(MG, 'm1', name, aitem('d1', f'{series} 1', name, series=f'{series} #1')); aw.said = []
    def ask(host, u, **k):
        aw.said.append(k['json']['variables']['n'])
        if away: raise MM.Away('x')
        return {'data': {'Page': {'staff': [{'id': 1, 'name': {'full': name}, 'image': {'large': url}, 'staffMedia': {'nodes': [{'title': {'romaji': 'Berserk', 'english': None}}]}}]}}}
    monkeypatch.setattr(MM, 'ask', ask); return a


def test_f2341_a_small_photo_is_better_than_none(aw, monkeypatch):
    a = manga(aw, monkeypatch); aw.go(); assert aw.said == ['Kentaro Miura'] and ('post', 'm1', {'url': MIURA}) in aw.abs.writes
    aw.go(); assert not aw.abs.writes and len(aw.said) == 1  # twice


@pytest.mark.parametrize('k', [dict(url=M.ANILIST2341 + 'n125415-B1o6NtIImcCK.png'), dict(url=M.ANILIST2341 + 'n1-new.png'), dict(url='http://elsewhere/x.jpg'), dict(series='Monster'), dict(away=True), dict(name='Akira Toriyama')])
def test_f2341_only_a_picture_somebody_looked_at(aw, monkeypatch, k):
    a = manga(aw, monkeypatch, **k); aw.go(); assert not a.get('imagePath') and not [x for x in aw.abs.writes if x[-1] and 'url' in x[-1]]  # a mask, an unseen one, another host, another work, an outage, another person's picture


def test_f2341_a_larger_one_takes_its_place():
    img = {MIURA: {'px': 230 * 345}, 'big': {'px': 800 * 800}, 'tiny': {'px': 200 * 200}}; b = lambda u: M.bigger2341({'image': u}, MIURA, img)
    assert b('big') and b('unknown') and not b('tiny') and not b(MIURA) and not b(None) and not b(M.ANILIST2341 + 'x.jpg') and not set(M.SEEN2341) & M.NO_PHOTO2341


# ---------------------------------------------------------------- F2343
def block(gr=None, hc=None, aud=None):
    L = lambda s, v: {s: f'{s} ({v[1]:,}):<br>🏆 🌕🌕🌕🌕🌑 {v[0]} / 5 - Rating'} if v else {}
    return A.build_description('<p>The story.</p>', {}, {**L('Audible', aud), **L('Goodreads', gr), **L('Hardcover', hc)})


def lines(w, i='a'): return {s: re.search(r'\((.*?)\).*?(\d\.\d)', x)[1:] if False else re.search(r'\(([\d,.]+)\)', x)[1] for s, x in A.parse_rating_block(w.m(i)['description']).items()}


@pytest.fixture
def ed(w, monkeypatch):
    """the ordinary edition with both ratings beside the production"""
    soul(w); w.other = [item('o', "The Emperor's Soul", 235, series=[('Elantris', '2')], meta={'description': block((4.4, 145411), (4.5, 1498), (4.9, 9))})]; was = E.full
    monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(next((x for x in w.other if x['id'] == i), None)) or was(i)); return w


def test_f2343_the_ordinary_books_ratings(ed):
    ed.run(); assert lines(ed) == {'Audible': '500', 'Goodreads': '145411', 'Hardcover': '1498'}  or lines(ed) == {'Audible': '500', 'Goodreads': '145,411', 'Hardcover': '1,498'}
    assert '4.6 / 5' in ed.m('a')['description'] and '4.9' not in ed.m('a')['description'] and not any('goodreads' in u or 'hardcover' in u for u in ed.asked)
    ed.wrote.clear(); ed.run(); assert not ed.wrote  # twice


def test_f2343_they_follow_the_edition_and_outlive_it(ed):
    ed.its['a']['media']['metadata']['description'] = block((4.0, 61), (4.2, 7)); ed.run(); assert lines(ed)['Goodreads'] in ('145411', '145,411')  # the production's own tiny numbers go
    md = ed.other[0]['media']['metadata']; md['description'] = block((4.4, 145999)); ed.run(); assert lines(ed)['Goodreads'] in ('145999', '145,999') and 'Hardcover' not in lines(ed)  # the edition does not show it any more
    md['description'] = ''; ed.run(); assert 'Goodreads' in lines(ed)  # no block at all is no word
    ed.other.clear(); ed.wrote.clear(); ed.run(); assert not ed.wrote and 'Goodreads' in lines(ed)


def test_f2343_the_first_edition_that_has_them_and_no_other_book(ed):
    o = ed.other[0]; o['media']['metadata']['description'] = block(None, (4.5, 1498)); ed.other.append(copy.deepcopy(o)); ed.other[1]['id'] = 'p'; ed.other[1]['media']['metadata']['description'] = block((4.4, 145411), (1.0, 1)); ed.run()
    assert set(lines(ed)) == {'Audible', 'Goodreads', 'Hardcover'} and '1.0 / 5' not in ed.m('a')['description']


def test_f2343_another_work_gives_nothing(ed):
    ed.other[0]['media']['metadata']['title'] = 'Elantris'; ed.run(); assert set(lines(ed)) == {'Audible'}


def rated(stars, n): return f'<div class="brief-summary" itemprop="aggregateRating" itemscope> <span itemprop="ratingCount" class="c">{n}</span> <span itemprop="ratingValue">{stars}</span></div>'


def test_f2343_graphicaudios_own_rating_without_audible(w):
    assert G.page_rate(rated('4.5', 12)) == [4.5, 12] and not any(G.page_rate(x) for x in ('', None, rated(0, 0), rated(5, 0), '<span itemprop="ratingValue">5</span>'))
    soul(w); w.pages['soul.html'] += rated('4.5', 12); w.prods = []; w.run(); t = w.m('a')['description']
    assert 'GraphicAudio (12):' in t and '4.5 / 5' in t and 'Moon Scepter' in RB.without(t) and 'GraphicAudio (' not in RB.without(t)
    w.wrote.clear(); w.run(); assert not w.wrote
    st = G.load(A); hit = {'kind': 'ga', 'part': None, 'pages': [{}, {}], 'label': {'pages': {'1': 'p1', '2': 'p2'}}}; st['pages'] = {'p1': {'rate': [5, 1]}, 'p2': {'rate': [4, 3]}}
    G._RATE_AWAY.clear(); assert G.own_rate(A, st, hit) == (4.25, 4) and G.own_rate(A, st, {**hit, 'part': 2, 'pages': [{}]}) == (4, 3)
    st['pages']['p2'] = {'rate': []}; assert G.own_rate(A, st, hit) is None; st['pages']['p2'] = {'gone': 1}; assert G.own_rate(A, st, hit) is None  # a part nobody rated
    w.down.add('graphicaudio'); st['pages']['p2'] = {}; assert G.own_rate(A, st, hit) is False and 'rate' not in st['pages']['p2']


def test_f2343_audibles_rating_goes_before(w):
    soul(w); w.pages['soul.html'] += rated('1.0', 12); w.run(); assert '4.6 / 5' in w.m('a')['description'] and 'GraphicAudio (' not in w.m('a')['description']


def test_f2343_hardcover_for_a_work_we_do_not_have(w, monkeypatch):
    soul(w); asked = []; R = lambda t, n, val=4.4, au='Brandon Sanderson', **k: {'title': t, 'subtitle': '', 'val': val, 'count': n, 'slug': 's', 'authors': [au], 'series': [('Elantris', 2)], 'range': '2', **k}
    shelf = [R("The Emperor's Soul", 1498), R("The Emperor's Soul", 3, 1.0), R("The Emperor's Soul [Dramatized Adaptation]", 9999, 1.1), R("The Emperor's Soul", 9999, 1.2, au='Someone Else'), R("The Emperor's Soul", 9999, 1.3, compilation=True), R("The Emperor's Soul", 9999, 1.3, range='1-2'), R('Elantris', 9999, 1.4)]
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {}); monkeypatch.setattr(E, '_SHELF762', {}); answer = [False]
    def shelf762(kind, v):
        asked.append((kind, *v))
        if answer[0]: E._SHELF762[(kind, tuple(sorted(v)))] = shelf; return shelf
        return []
    monkeypatch.setattr(E, 'shelf762', shelf762); w.run(); assert set(lines(w)) == {'Audible'} and asked == [('a', 'Brandon Sanderson')]  # no answer: nothing kept, asked again
    answer[0] = True; w.run(); assert '4.4 / 5' in w.m('a')['description'] and set(lines(w)) == {'Audible', 'Hardcover'}
    asked.clear(); w.wrote.clear(); w.run(); assert not asked and not w.wrote  # kept


# ---------------------------------------------------------------- F2345
V = [['Fantasy', 5], ['Adventure', 2]]
def vol(n, *g, k=None, series='The Shadow Road', au=('Jon Roe',), votes=V, free=True, drops=None, text=''): return S.single_row2345(k or f'l_{n}', series if isinstance(series, list) else [(series, str(n))], list(au), ['Fantasy', *g], drops or {}, votes, free, text)
def four(*g, n=4, **k): return [vol(1, *g, **k)] + [vol(i, **{x: y for x, y in k.items() if x in ('series', 'au') and not isinstance(y, list)}) for i in range(2, n + 1)]
one = S.single_genres2345


def test_f2345_only_one_volume_has_it():
    assert one(four('Literary Fiction')) == {'l_1': {'literaryfiction'}} and one(four('Horror', 'Literary Fiction')) == {'l_1': {'horror', 'literaryfiction'}}
    assert not one(four('Literary Fiction', n=3)) and not one(four('Literary Fiction', free=False))
    v = four('Literary Fiction'); v[2]['genres'].add('literaryfiction'); assert not one(v)
    v = four('Literary Fiction') + [vol(1, 'Literary Fiction', k='l_1b')]; assert set(one(v)) == {'l_1', 'l_1b'}  # both editions of the volume


@pytest.mark.parametrize('g', ['Young Adult', "Children's Audiobooks", 'LitRPG', 'Classics', 'Short Stories', 'Slice of Life', 'Epic Fantasy', 'Science Fiction', 'Fantasy'])
def test_f2345_genres_with_rules_of_their_own_stay(g): assert not one(four(g))


def test_f2345_a_kind_the_series_or_the_book_has_stays():
    for g, x in (('Mystery', 'Police Procedurals'), ('Thriller', 'Mystery'), ('Romance', 'Fantasy Romance'), ('Historical Fiction', 'Historical Fantasy'), ('Humorous', 'Satire'), ('Dystopian', 'Post Apocalyptic'), ('Literary Fiction', 'Classics'), ('War', 'Military Fantasy')):
        v = four(g); assert one(v), g; v[3]['genres'].add(S.genre_key(x)); assert not one(v), (g, x)
        assert not one(four(g, x)) or g not in ('Mystery', 'Romance', 'Humorous') , (g, x)
    assert not one(four('Mystery', 'Police Procedurals')) and not one(four('Romance', 'Paranormal Romance'))


def test_f2345_the_volume_is_different():
    assert not one(four('Humorous', votes=V + [['Humor', 1]])) and not one(four('Mystery', text='<p>Detective Miller is looking for a girl.</p>')) and not one(four('Horror', votes=[['Fantasy', 2]])) and not one(four('Horror', votes=None))
    assert one(four('Literary Fiction', votes=None)) and not one(four('Literary Fiction', votes=[['Literary Fiction', 1]]))
    for s in ('First Law World', 'Sarantine Universe', 'Secret Projects', 'Star Wars', 'Jon Roe', 'Tales of the City'): assert not one(four('Horror', series=s)), s
    v = four('Horror'); v[1]['authors'] = {S.author_key('Ann Other')}; assert not one(v)  # several authors
    v = [vol(1.5, 'Horror')] + [vol(i) for i in range(1, 6)]; assert not one(v)  # a novella between the volumes
    v = four('Horror'); [x['genres'].discard('fantasy') for x in v[1:3]]; assert not one(v)  # volumes that share nothing
    v = [vol(i, *(['Horror'] if i == 1 else ())) for i in range(1, 5)]; [x.update(series=[('The Shadow Road', '')]) for x in v]; assert not one(v)  # no numbers


def test_f2345_never_the_last_genre():
    v = four('Horror'); v[0]['genres'] = {'horror'}; assert not one(v)
    r = S.single_row2345('l_1', [('X', '1')], ['A B'], ['Young Adult', 'Literary Fiction'], {}, V, True); assert not one([r] + [S.single_row2345(f'l_{i}', [('X', str(i))], ['A B'], ['Young Adult'], {}, V, True) for i in (2, 3, 4)])


def test_f2345_no_back_and_forth():
    v = four('Horror'); marks = {S.SINGLE2345_PREFIX + k: sorted(x) for k, x in one(v).items()}
    again = [vol(1, drops=marks)] + v[1:]; assert one(again) == {'l_1': {'horror'}} == one([vol(1, 'Horror', drops=marks)] + v[1:])  # taken off, or brought back by another step: the same answer
    assert not one([*again, vol(5, 'Horror')]) and not one([vol(1, 'Horror'), *v[1:], vol(5, 'Horror')])  # the fifth volume brings it: both keep it


def rec(i, *g, **k): return {'id': f'b{i}', 'lib': 'l', 'title': f'V{i}', 'authors': ['Jon Roe'], 'series': [{'name': 'The Shadow Road', 'sequence': str(i)}], 'genres': ['Fantasy', *g], 'tags': set(), 'added': 0, 'year': '2010', 'description': '', **k}


def step(monkeypatch, recs, drops, lads=None):
    out = []; monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'library_fiction756', lambda l: True); monkeypatch.setattr(A, 'yours981', lambda *a: False)
    ctx = {'abs_update': lambda i, k, t, up, old, src, **kw: out.append((i, up['genres'], src)) or True, 'dry_run': False, 'genre_max': 6, 'genre_series_drops': drops, 'genre_ladders': lads or {}, 'genre_votes1167': {f"l_{r['id']}": V for r in recs}, 'mod': A}
    S.series_genre_fill(ctx, recs); return out


def test_f2345_the_series_step_also_where_audible_names_it(monkeypatch):
    lad = [['Science Fiction & Fantasy', 'Fantasy'], ['Literature & Fiction', 'Genre Fiction', 'Literary Fiction'], ['Literature & Fiction', 'Horror']]; L = {'l_b1': lad, **{f'l_b{i}': lad[:1] for i in (2, 3, 4)}}
    drops = {'single2345|eb_x': ['war']}; r = [rec(1, 'Literary Fiction', 'Horror')] + [rec(i) for i in (2, 3, 4)]
    assert step(monkeypatch, r, drops, L) == [('b1', ['Fantasy'], 'genre_series')] and drops['single2345|l_b1'] == ['horror', 'literaryfiction'] and set(drops['l_b1']) >= {'horror', 'literaryfiction'} and drops['single2345|eb_x'] == ['war']  # an e-book's mark stays
    assert step(monkeypatch, r, drops, L) == []
    monkeypatch.setattr(A, 'GENRE_SERIES_DROPS', drops); assert {'horror', 'literaryfiction'} <= A.user_dropped('l_b1', 'genres') and not A.user_dropped('l_b1', 'tags') and not A.user_dropped('l_b2', 'genres')
    r.append(rec(5, 'Horror')); L['l_b5'] = [lad[0], lad[2]]; step(monkeypatch, r, drops, L); assert drops['single2345|l_b1'] == ['literaryfiction'] and 'Horror' in r[4]['genres'] and 'Horror' in r[0]['genres']
    was = copy.deepcopy(r); assert step(monkeypatch, r, drops, L) == [] and [x['genres'] for x in r] == [x['genres'] for x in was]


def test_f2345_yours_and_locks(monkeypatch):
    r = lambda **k: [rec(1, 'Horror', **k)] + [rec(i) for i in (2, 3, 4)]; assert step(monkeypatch, r(tags={'lock_genres'}), {}) == []
    recs = r(); monkeypatch.setattr(A, 'yours981', lambda *a: True); out = []
    S.series_genre_fill({'abs_update': lambda *a, **k: out.append(a) or True, 'dry_run': False, 'genre_series_drops': {}, 'genre_ladders': {}, 'genre_votes1167': {'l_b1': V}, 'mod': A}, recs); assert not out
    d = {'single2345|l_b1': ['horror']}; S.series_genre_fill({'abs_update': lambda *a, **k: True, 'dry_run': False, 'genre_series_drops': d, 'genre_ladders': {}}, r()); assert d['single2345|l_b1'] == ['horror']  # no votes loaded: nothing judged, nothing forgotten


@pytest.fixture
def eb(monkeypatch):
    x = type('X', (), {})(); x.out, x.its, x.au, x.saved = [], {}, [], []
    def mk(i, n, g, l='e', path=''):
        x.its[i] = {'id': i, 'path': path or f'/{l}/{i}', 'media': {'tags': [], 'metadata': {'title': f'Volume {i}', 'authorName': 'Jon Roe', 'seriesName': f'The Shadow Road #{n}', 'genres': ['Fantasy', *g], 'language': 'English'}}}
        if l == 'a': x.au.append(x.its[i])
        return l, x.its[i]
    x.mk = mk
    for n, v in dict(EBOOK_LIBRARY_IDS=['e'], LIBRARY_IDS=['a'], DRY_RUN=False, MANUAL_FIELDS={}, USER_DROPS={}, GENRE_SERIES_DROPS={}, GENRE_LADDERS={}, HC_CACHE={f'e_{i}': {'id': i, 'gva': V} for i in '12345'}, genre_blocked756=lambda g, l: False, library_fiction756=lambda l: True, yours981=lambda *a: False,
                     rw_json=lambda p, d=None, **k: x.saved.append(p)).items(): monkeypatch.setattr(A, n, v)
    for n, v in dict(full=lambda i: x.its[i], items=lambda l: x.au if l == 'a' else [], lib_series_names732=lambda l: None, _AUDIO_BY750={}, _SER_GENRES761={}, _AUD1450={}, _AUDIO_ITEM834={}).items(): monkeypatch.setattr(E, n, v)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, **kw: x.out.append((i, up['genres'])) or x.its[i]['media']['metadata'].update(genres=up['genres']) or True); return x


def test_f2345_an_ebook_without_audiobook(eb):
    b = [eb.mk('1', 1, ['Horror']), eb.mk('2', 2, [])]; eb.mk('a3', 3, [], 'a'); eb.mk('a4', 4, [], 'a')  # counted together with the audiobooks
    E.genre_pass985(b, False, {}); assert eb.out == [('1', ['Fantasy'])] and A.GENRE_SERIES_DROPS == {'single2345|e_1': ['horror']} and eb.saved
    eb.out.clear(); eb.saved.clear(); E.genre_pass985(b, False, {}); assert not eb.out and not eb.saved
    b.append(eb.mk('5', 5, ['Horror'])); E.genre_pass985(b, False, {}); assert eb.out == [('1', ['Fantasy', 'Horror'])] and A.GENRE_SERIES_DROPS == {'was2345|e_1': ['horror']}  # two carriers: the first one gets it back, once
    eb.out.clear(); E.genre_pass985(b, False, {}); assert not eb.out
    eb.its['1']['media']['metadata']['genres'] = ['Fantasy']; E.genre_pass985(b, False, {}); assert not eb.out  # taken off by somebody else: not put back, and volume 5 keeps its own


def test_f2345_an_ebook_follows_its_audiobook(eb):
    b = [eb.mk('1', 1, ['Horror'], path='/data/media/books/ebooks/Jon Roe/X/01 - V')] + [eb.mk(str(i), i, []) for i in (2, 3, 4)]; a = eb.mk('a1', 1, ['Horror'], 'a', path='/y/1'); a[1]['media']['metadata']['title'] = 'Volume 1'; E._AUDIO_BY750[('__folder__', E.folder_key739('/data/media/books/ebooks/Jon Roe/X/01 - V'))] = a
    E.genre_pass985(b, False, {}); assert not eb.out  # the audiobook still has it: the twin step would bring it back
    a[1]['media']['metadata']['genres'] = ['Fantasy']; A.GENRE_SERIES_DROPS['single2345|a_a1'] = ['horror']; E.genre_pass985(b, False, {}); assert eb.out == [('1', ['Fantasy'])] and A.GENRE_SERIES_DROPS['single2345|a_a1'] == ['horror']
