"""F2110 - F2113 ('World of Warcraft: The Shattering' got the rating, text, year and ISBN of 'World of Warcraft: Folk & Fairy Tales of Azeroth', 2026-12-26): the name of a series or world in front of the colon proves no book."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
import pytest
import abs_ratings as A
import ebook_meta as E
import first_proofs as FP
import year_source as YS
from test_f849_sibling_match import env, _it, _e

WOW, OURS, WRONG, RIGHT = [('World of Warcraft', None)], 'World of Warcraft: The Shattering', 'World of Warcraft: Folk & Fairy Tales of Azeroth', 'The Shattering: Prelude to Cataclysm'
other = lambda ours, hc, ser=(), **k: bool(FP.other_book2110([ours] if isinstance(ours, str) else ours, hc, ser, **{'lang': 'English', **k}))


@pytest.fixture(autouse=True)
def lib(monkeypatch):
    for n in ('SIB849', 'SERIES_BOOKS'): monkeypatch.setattr(A, n, {})
    FP._BRANDS2110.clear(); yield; FP._BRANDS2110.clear()


@pytest.mark.parametrize('ours,hc,ser', [
    (OURS, WRONG, WOW), (OURS, 'World of Warcraft', WOW), (OURS, 'World of Warcraft: War Crimes', WOW), ('World of Warcraft - The Shattering', WRONG, WOW), ('The Shattering (World of Warcraft)', WRONG, WOW),
    ('Warcraft: The Last Guardian', 'Warcraft: Lord of the Clans', WOW), ('Mistborn: The Hero of Ages', 'Mistborn: The Final Empire', [('Mistborn', '3')]), ('Mistborn: The Hero of Ages', 'Mistborn', [('Mistborn', '3')]),
    ('Star Wars: Dark Disciple', 'Star Wars: Lost Stars', [('Star Wars', None)]), ('The Shattering', WRONG, WOW)])
def test_only_the_brand_in_common(ours, hc, ser): assert other(ours, hc, ser)


@pytest.mark.parametrize('ours,hc,ser', [
    (OURS, RIGHT, WOW), (OURS, OURS + ': Prelude to Cataclysm', WOW), ('Mistborn: The Final Empire', 'Mistborn', [('Mistborn', '1')]), ('Mistborn: The Final Empire', 'The Final Empire', [('Mistborn', '1')]), ('Star Wars: Lost Stars', 'Lost Stars', [('Star Wars', None)]),
    ('Dune: The Graphic Novel', 'Dune', [('Dune', '1')]), ('Sapiens: A Brief History of Humankind', 'Sapiens: Eine kurze Geschichte', []), ('Sapiens: A Brief History of Humankind', 'Sapiens', []), ('Gridlinked: An Agent Cormac Novel', 'Gridlinked', [('Agent Cormac', '1')]),
    ('Legion: The Many Lives of Stephen Leeds', 'Legion', [('Legion', '1')]), ('Overlord: Volume 3', 'Overlord: The Undead King', [('Overlord', '3')]), ('Alphabet Squadron (Star Wars)', 'Alphabet Squadron', [('Star Wars', None)]),
    ('Star Wars: The Last Jedi: Cobalt Squadron', 'Star Wars : Cobalt Squadron', [('Star Wars', None)]), ('Halo: Star Fall', 'Halo: Starfall', [('Halo', None)]), ('Dark Lord: The Rise of Darth Vader', 'Dark Lord: Star Wars Legends', [('The Dark Lord Trilogy', '3')]),
    # the hand check of the stock: translations and other forms of one title
    ('Merchant Crab', 'Merchant Crab: A LitRPG Adventure', [('Merchant Crab', '1')]), ('Lieutenant Hornblower', 'Løjtnant Hornblower', [('Hornblower', '2')]), ('The House Witch 3', 'The House Witch', [('The House Witch', '3')]),
    ('The Rising of the Shield Hero: Volume 8', 'The Rising of the Shield Hero, Volume 8', [('The Rising of the Shield Hero', '8')])])
def test_the_book_itself_stays(ours, hc, ser): assert not other(ours, hc, ser)


def test_witnesses():
    P = [('Percy Jackson', '1')]
    assert not other('Percy Jackson: Diebe im Olymp', 'Percy Jackson: The Lightning Thief', P, lang='German')                                  # a translation
    assert not other('Percy Jackson: Diebe im Olymp', 'Percy Jackson: The Lightning Thief', P, place=[('Percy Jackson', 1.0)]) and other('Percy Jackson: Diebe im Olymp', 'Percy Jackson: The Lightning Thief', [])is False
    assert not other(OURS, WRONG, WOW, alts=['The Shattering']) and other(OURS, WRONG, WOW, alts=['Azeroth Tales'])                             # Hardcover lists our title for it
    assert not other(['World of Warcraft', OURS], 'World of Warcraft', WOW) and not other(OURS, 'World of Warcraft', WOW, sure=False)           # the bare name is our own title / made from an address
    # no series field: a series of the library, or several hits of one answer say that it is a brand
    a, b = 'Deathlands: Pony Soldiers', 'Deathlands: Dectra Chain'
    assert not other(a, b) and other(a, b, more=FP.shared_heads2110([b, 'Deathlands: Neutron Solstice', 'Deathlands: Red Holocaust', 'Pony'])) and not FP.shared_heads2110([b, 'Deathlands: Neutron Solstice']) and not FP.shared_heads2110([b, 'Deathlands: A Novel', 'Deathlands: Volume 2'])
    A.SIB849[('L', 'deathlands')] = [{}]; assert other(a, b, lib='L') and not other(a, b, lib='M')


def test_name_behind_the_brand():
    assert FP.rest2111(OURS, WOW) == ('The Shattering', False) and FP.rest2111('Mistborn: The Final Empire', [('Mistborn', '1')]) == ('The Final Empire', True)
    for t in ('Dune: The Graphic Novel', 'Mistborn: Volume 3', 'Mistborn: The Complete Trilogy', 'Sapiens: A Brief History of Humankind'): assert FP.rest2111(t, [('Dune', '1'), ('Mistborn', '3')]) == ('', True)
    m = lambda t, h, s=WOW, hs='': FP.main_rest2111([t], h, s, hs)
    assert m(OURS, RIGHT) and m(OURS, OURS + ': Prelude to Cataclysm') and not m(OURS, WRONG) and not m(OURS, 'The Shattering / The Sundering')
    a = 'World of Warcraft: Arthas', 'Arthas: Rise of the Lich King'; assert not m(*a) and m(*a, hs='World of Warcraft') and not m(*a, hs='Kings of Old')      # one short word needs Hardcover's series, too


def _doc(i, title, **k): return {'id': i, 'title': title, 'slug': title.lower().replace(' ', '-'), 'rating': 4.0, 'ratings_count': 50, 'author_names': ['A B'], 'contributions': [{'author': {'name': 'A B'}}], 'release_year': 2010, **k}


@pytest.fixture
def hardcover(monkeypatch):
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {'disabled': None, 'requests': 0, 'daily_left': None, 'cooldowns': 0}); asked = []
    def go(answers, by_id=None):
        def q(query, v=None):
            if 'q' in (v or {}): asked.append(v['q']); return {'search': {'results': {'hits': [{'document': dict(d)} for d in answers.get(v['q'], [])]}}}
            if 'id' in (v or {}): return {'books': [dict(by_id[v['id']])] if (by_id or {}).get(v['id']) else []}
            if 't' in (v or {}): asked.append(tuple(v['t']))
            return {}
        monkeypatch.setattr(A, 'hc_query', q); return asked
    return go


def test_search_asks_for_the_name(env, hardcover):
    folk, right, arthas = _doc(1, WRONG), _doc(2, RIGHT), _doc(3, 'World of Warcraft: Arthas')
    look = lambda ser, title=OURS, *more: A.get_hardcover_data('L_x', [title, *more], ['A B'], None, None, abs_series=ser, lang='English', abs_title=title)[0]
    asked = hardcover({OURS + ' A B': [folk], 'World of Warcraft A B': [folk], 'The Shattering A B': [right]})
    assert look(WOW)['id'] == 2 and 'World of Warcraft A B' not in asked
    asked = hardcover({q: [folk, arthas, _doc(5, 'World of Warcraft: Night of the Dragon')] for q in (OURS + ' A B', 'World of Warcraft A B', OURS)}); assert look(WOW) is None and look([]) is None  # without a series: three hits share the head
    asked.clear(); t = 'Legion: The Many Lives'; hardcover({'Legion A B': [_doc(4, 'Legion')]}); assert look([('Legion', '1')], t, 'Legion')['id'] == 4      # a first volume may be called like its series
    assert not look([('Legion', '3')], t) and ('The Many Lives',) in asked


def test_alternative_title_is_remembered(env, hardcover, monkeypatch):
    monkeypatch.setattr(A, 'HC_CTX', {'key': 'L_x', 'lang': 'English'}); b = _doc(1, WRONG, alternative_titles=['The Shattering']); assert not A.hc_other849(b, [OURS], WOW)
    e = A.hc_cache_entry('L_x', A.hc_result(b, 'search')); assert e['at'] == 1 and 'at' not in A.hc_cache_entry('L_x', A.hc_result(_doc(2, RIGHT), 'search'))
    x = _it('x', OURS, [], 'English'); x['media']['metadata'].update(seriesName='World of Warcraft', series=[{'name': 'World of Warcraft', 'sequence': None}])
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', False); assert env.run([x], hc={'L_x': dict(e)}) == set() and env.run([x], hc={'L_x': {k: v for k, v in e.items() if k != 'at'}}) == {'x'}


def _wrong():
    """The e-book of 2026-12-26 with its journal lines."""
    url, txt = 'https://hardcover.app/books/world-of-warcraft-folk-fairy-tales-of-azeroth-2021', 'Monsters, mystery, and magic abound in this stunning, illustrated collection of original fairy tales from the World of Warcraft universe.'
    blk = f'─── Ratings & Infos ───<br>Hardcover (2):<br><a href="{url}" target="_blank">🏆</a> ⭐⭐⭐✨ 3.5 / 5 - Rating<br>───────────────'
    x = _it('f', OURS, [], 'English', description=blk + f'<br><p>{txt}</p>', publishedYear='2021', isbn='9781950366477', genres=['Fantasy', 'Epic Fantasy'])
    x['media']['metadata'].update(seriesName='World of Warcraft', series=[{'name': 'World of Warcraft', 'sequence': None}])
    j = lambda ts, f, src, old, new: {'key': 'E_f', 'ts': '2026-12-25T23:36:' + ts, 'field': f, 'source': src, 'old': old, 'new': new}
    jr = [j('24', 'genres', 'ebook_series_genres761', [], ['Fantasy', 'Epic Fantasy']), j('28', 'description', 'ebook_hc725', None, blk), j('30', 'publishedYear', 'year_hc767', '2010', '2021'),
          j('31', 'isbn', 'ebook_isbn_pub755', None, '9781950366477'), j('31', 'description', 'ebook_isbn_pub755', blk, f'<p>{txt}</p>')]
    return x, jr, {'E_f': {'id': 2143469, 'slug': url.rsplit('/', 1)[1], 't': WRONG, 'y': 2021, 'ey': [2021]}}, txt


def test_the_wrong_book_goes_and_the_right_one_comes(env, hardcover, monkeypatch):
    x, jr, hc, txt = _wrong(); right = _doc(2, RIGHT, slug='the-shattering', description='Thrall, wise shaman and warchief of the Horde.')
    monkeypatch.setattr(A, 'hc_prefetch', lambda keys, more=(): A.HC_PREFETCH.update({i: {'id': i, 'title': WRONG, 'description': f'<p>{txt}</p>'} for i in more}))
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True)
    assert env.run([], [x], hc=hc, journal=jr) == {'f'} and [i['id'] for _, i in env.again] == ['f']
    m = x['media']['metadata']; assert (m['publishedYear'], m['isbn'], m['genres'], A.strip_rating_block(m['description']).strip(), 'hardcover' in m['description']) == ('2010', None, ['Fantasy', 'Epic Fantasy'], '', False)
    assert '2143469' in A.HC_WRONG849['E_f'] and not A.HC_WRONG849['E_f']['2143469'].get('open')
    # the search of the same run, with Hardcover's answers of that night
    hardcover({OURS + ' A B': [right, _doc(2143469, WRONG)], 'World of Warcraft A B': [_doc(2143469, WRONG)]}, {2: right}); em = dict(m, authors=[{'name': 'A B'}])
    for n in ('twin_hc759', 'split_twin759'): monkeypatch.setattr(E, n, lambda *a, **k: None)
    rest, bare = FP.rest2111(OURS, WOW); got, ok, why = E.hc_match759('E_f', em, None, [OURS, rest], OURS)
    assert ok and got['id'] == 2 and got['year'] == 2010 and not bare
    A.HC_CACHE['E_f'] = A.hc_cache_entry('E_f', got); assert env.run([], [x]) == set() and env.writes == []                                  # second run


def test_your_link_and_locks_stay(env):
    x, jr, hc, _ = _wrong(); A.OVERRIDES['E_f'] = {'hardcover': 'https://hardcover.app/books/x'}; assert env.run([], [x], hc=dict(hc), journal=jr) == set(); A.OVERRIDES.clear()
    x['media']['tags'] = ['lock_all']; assert env.run([], [x], hc=dict(hc), journal=jr) == set() and not env.writes


def test_first_volume_called_like_its_series(env, hardcover, monkeypatch):
    """Dry run over the stock: the kept 'Eragon' of the e-book 'Eragon - Das Vermächtnis der Drachenreiter' #1 fell, because the e-book step hands no series to the lookup."""
    t = 'Eragon - Das Vermächtnis der Drachenreiter'; A.SIB849[('E', 'eragon')] = [{}]; b = _doc(7, 'Eragon'); hardcover({t + ' A B': [b]}, {7: b}); monkeypatch.setattr(E, 'twin_hc759', lambda *a: None)
    em = {'title': t, 'language': 'German', 'series': [{'name': 'Eragon', 'sequence': '1'}], 'authors': [{'name': 'A B'}]}; A.HC_CACHE['E_x'] = {'id': 7, 'slug': 'eragon', 't': 'Eragon'}
    assert E.hc_match759('E_x', em, None, [t, 'Eragon'], t)[0]['id'] == 7 and 'E_x' not in A.HC_WRONG849
    em['series'][0]['sequence'] = '3'; assert E.hc_match759('E_x', em, None, [t], t)[0] is None


def test_ebook_checks(env):
    em = {'title': OURS, 'language': 'English', 'series': [{'name': 'World of Warcraft', 'sequence': None}], 'authors': [{'name': 'A B'}]}
    h = lambda t, **k: dict({'id': 1, 'title': t, 'authors': ['A B'], 'series': [], 'source': 'search'}, **k)
    assert E.hc_same_book(em, h(RIGHT))[0] and not E.hc_same_book(em, h(WRONG))[0] and E.bad849('E_f', em, h(WRONG)) and not E.bad849('E_f', em, h(RIGHT)) and not E.brand2110(em, h(WRONG, source='manual link'))
    assert not E.edition_title_fits767({'title': WRONG}, em) and E.edition_title_fits767({'title': OURS + ' (Illustrated)'}, em)
    d = lambda t: [{'key': '/works/1', 'title': t, 'author_name': ['A B']}]; assert not E.ol_pick734(d(WRONG), OURS, ['A B'], '') and E.ol_pick734(d(OURS), OURS, ['A B'], '')


def test_other_sources(env, monkeypatch):
    A.GR_CTX['series'] = []; g = lambda n: A.gr_page_matches({'name': n, 'author': 'A B'}, OURS, ['A B'])[0]
    assert not g(WRONG + ' (World of Warcraft, #9)') and g(OURS + ' (World of Warcraft, #8)')
    v = YS.title_variants([OURS]); assert v == [OURS, 'The Shattering'] and 'Sapiens' in YS.title_variants(['Sapiens: A Brief History of Humankind'])
    o = lambda t: YS.ol_parse({'docs': [{'title': t, 'author_name': ['A B'], 'first_publish_year': 2021}]}, OURS, ['A B']); assert o(WRONG) is None and o(OURS)['y'] == 2021
    p = lambda t: A.asin_plausibility(OURS, ['A B'], t, None, ['C D'])[0]; assert p(WRONG) != 'ok' and p(OURS) == 'ok'


def test_unclear_match_stays_but_is_not_taken_anew():
    """Second review: the head may be the title itself and both rests taglines. A match that stands keeps its rating, a new one is not taken on the words alone."""
    L5, H5 = 'The Five Love Languages: The Secret to Love That Lasts', [('The Five Love Languages', '1')]
    assert not other(L5, 'The Five Love Languages: How to Express Heartfelt Commitment to Your Mate', H5) and not other('Atomic Habits: Tiny Changes', 'Atomic Habits: An Easy & Proven Way to Build Good Habits', [('Atomic Habits', '1')])   # a tagline is no name
    assert not FP.name2110('An Autobiography') and not FP.name2110('Tales by Masters of Fantasy') and FP.name2110('A New Dawn') and FP.name2110("Tales from Jabba's Palace")
    m = 'Merlin: The Lost Years', 'Merlin: Birth of a Wizard', [('Merlin Saga', '1')]
    assert other(*m) and not other(*m, kept=True) and other(*m, kept=True, place=[('Merlin', 4.0)])                                               # Hardcover's own number is another one: clear
    n = 'Nemesis: Hunt the Giant', 'Nemesis', [('Project Nemesis', '3')]; assert not other(*n) and FP.rest2111(n[0], n[2])[1] is True            # one word out of its series' name is no series: 'Nemesis' is asked, too
    assert other(*n[:1], 'Nemesis: Island of the Beast', n[2]) and not other(*n[:1], 'Nemesis: Island of the Beast', n[2], kept=True)
    assert other(OURS, WRONG, WOW, kept=True) and other('Mistborn: The Hero of Ages', 'Mistborn', [('Mistborn', '3')], kept=True)
    A.SIB849[('L', 'emma')] = [{'title': 'Emma', 'num': '1'}]; e = 'Emma: Restored Classics', 'Emma'                                              # the new e-book has no series yet, the library's series is called like its first volume
    assert other(*e, lib='L') and not other(*e, lib='L', kept=True); A.SIB849[('L', 'emma')] = [{'title': 'Emma: Second Name', 'num': '2'}]; assert other(*e, lib='L', kept=True)
    assert other('Star Wars: Dark Disciple', 'Star Wars: Lost Stars', [('Star Wars: Tales', '1')], kept=True) and other('Halo: The Fall of Reach', 'Halo: The Flood', [('Halo', '1')], kept=True)      # a franchise is no title
    assert other('Star Wars: Dark Disciple', 'Star Wars', [('Star Wars: Tales', '1')], kept=True) and not other('Halo: The Fall of Reach', 'Halo', [('Halo', '1')])
    p = 'Percy Jackson: Diebe im Olymp', 'Percy Jackson: The Lightning Thief', [('Percy Jackson', '3')]; assert not other(*p, lang=None)          # a translation without a language


def test_stock_pass_asks_hardcover_first(env, monkeypatch):
    """Second review: no answer never drops a match; Hardcover's record of today can clear it; many at once are a fault of the rule."""
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); A.HC_PREFETCH.clear(); got = {}
    monkeypatch.setattr(A, 'hc_prefetch', lambda keys, more=(): A.HC_PREFETCH.update({i: got[i] for i in more if i in got}))
    x, jr, hc, txt = _wrong(); d0 = x['media']['metadata']['description']
    assert env.run([], [x], hc=dict(hc), journal=jr) == set() and not env.writes and x['media']['metadata']['description'] == d0 and A.HC_CACHE['E_f']['id'] == 2143469 and not A.HC_WRONG849
    got[2143469] = {'id': 2143469, 'title': OURS + ': Prelude to Cataclysm', 'slug': 's'}
    assert env.run([], [x], hc=dict(hc), journal=jr) == set() and A.HC_CACHE['E_f']['at'] == 1 and not env.writes
    A.HC_PREFETCH.clear(); got.clear(); xs = []; h = {}
    for i in range(25):
        y = _it(f'm{i}', OURS, [], 'English'); y['media']['metadata'].update(seriesName='World of Warcraft', series=[{'name': 'World of Warcraft', 'sequence': None}]); xs.append(y)
        h[f'E_m{i}'] = {'id': 100 + i, 'slug': f's{i}', 't': WRONG}; got[100 + i] = {'id': 100 + i, 'title': WRONG, 'slug': f's{i}'}
    assert env.run([], xs, hc=dict(h)) == set() and len(A.HC_CACHE) >= 25 and not env.writes
    A.HC_PREFETCH.clear(); assert env.run([], xs[:3], hc={k: h[k] for k in ('E_m0', 'E_m1', 'E_m2')}) == {'m0', 'm1', 'm2'}; A.HC_PREFETCH.clear()


def test_title_shelf_question_is_the_same_in_every_run(monkeypatch):
    """Second review: the titles come out of a set (another order in every process): the kept answer was not found again, two dry runs of one program differed."""
    asked = []; monkeypatch.setattr(E, 'hc_ask760', lambda q, v=None: asked.append(v) or {'editions': []}); monkeypatch.setattr(E, '_SHELF762', {})
    E.shelf762('t', ['b', 'a', 'c', '9781950366477']); E._SHELF762.clear(); E.shelf762('t', ['c', 'b', '9781950366477', 'a'])
    assert asked[0] == asked[1] == {'w': {'_or': [{'title': {'_in': ['a', 'b', 'c']}}, {'isbn_13': {'_in': ['9781950366477']}}, {'isbn_10': {'_in': ['9781950366477']}}]}}


def test_the_brand_goes_from_the_title_afterwards(env, hardcover, monkeypatch):
    """Merge with F2088: after the drop the title becomes 'The Shattering'. Nothing is taken back a second time, the wrong book stays refused under the new title, the right one is taken."""
    x, jr, hc, txt = _wrong(); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', False); assert env.run([], [x], hc=hc, journal=jr) == {'f'} and env.writes
    m = x['media']['metadata']; m['title'] = 'The Shattering'; assert env.run([], [x]) == set() and not env.writes and not env.again
    monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); em = dict(m, authors=[{'name': 'A B'}]); right = _doc(2, RIGHT, slug='the-shattering')
    for n in ('twin_hc759', 'split_twin759'): monkeypatch.setattr(E, n, lambda *a, **k: None)
    hardcover({'The Shattering A B': [_doc(2143469, WRONG)]}); assert E.hc_match759('E_f', em, None, ['The Shattering'], 'The Shattering')[1] is False
    hardcover({'The Shattering A B': [_doc(2143469, WRONG), right]}, {2: right}); got, ok, _ = E.hc_match759('E_f', em, None, ['The Shattering'], 'The Shattering'); assert ok and got['id'] == 2
