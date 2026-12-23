"""F1160 - F1167: what three readers of 300 random books found (2026-12-23) - the slash in '11/22/63', a missing volume of a sub-series, the year of a translation, the publisher and the ISBN of an e-book, notes on the recording, 'Short Stories' on novels."""
import json

import abs_ratings as A
import abs_series as S
import ebook_meta as E
import main_fields as MF
import pytest
from test_f1010_publishers import lib  # noqa: F401 - the fake listing of the publisher pass

E.A = A
YS = A.YS


def test_f1160_slash_between_digits():
    f = lambda a, b: E.better_title875(a, b, lambda: '')
    assert f('11-22-63', '11/22/63') == '11/22/63' and f('11.22.63', '11/22/63') == '11/22/63'
    assert f('11/22/63', '11-22-63') is None and f('11/22/63', '11/22/63') is None  # never the other way
    assert f('11-22-63', '11-22-63: A Novel') is None and f('11-22-63', '11/22/64') is None and f('Spider-Man', 'Spider/Man') is None and f('2-4', '24') is None


COOK, G, EN = ['Glen Cook'], 'The Books of the Glittering Stone', 'english'
def books(*more): return [('a', 'She Is the Darkness', COOK, [(G, '2'), ('The Black Company', '7')], EN), ('b', 'Water Sleeps', COOK, [(G, '3'), ('The Black Company', '8')], EN), ('c', 'Bleak Seasons', COOK, [('The Black Company', '6')], EN), *more]


def test_f1161_gaps():
    k = (E.series_key732(G), 'cook'); assert E.gaps1161(books())[k] == ({1}, {G}, {EN})
    assert k not in E.gaps1161(books(('d', 'X', COOK, [(G, '1')], EN))) and k not in E.gaps1161(books(('d', 'Omnibus', COOK, [(G, '1-3')], EN)))
    assert E.gaps1161([('a', 'A', ['A Zahn'], [('X-Wing', '3')], EN), ('b', 'B', ['A Zahn'], [('X-Wing', '1')], EN), ('c', 'C', ['B Allston'], [('X-Wing', '2')], EN)]) == {}  # another author of the series has it
    assert E.gaps1161([('a', 'A', COOK, [('S', '3')], EN)]) == {}  # one volume says nothing about a series
    for n in ('The Wandering Inn (Web)', 'Star Wars Legends: X-Wing'): assert E.gaps1161([('a', 'A', COOK, [(n, '2')], EN), ('b', 'B', COOK, [(n, '3')], EN)]) == {}  # a web version, a franchise


@pytest.fixture
def shelf(monkeypatch, tmp_path):
    its, out, ans, asked = {}, [], {}, []
    def mk(l, i, title, series, author='Glen Cook', tags=(), lang='English'):
        sr = [{'name': n, 'sequence': q} for n, q in series]
        its[i] = {'id': i, 'path': i, 'media': {'tags': list(tags), 'metadata': {'title': title, 'authorName': author, 'language': lang, 'series': sr, 'seriesName': ', '.join(f'{n} #{q}' if q else n for n, q in series)}}}; A.HC_CACHE[f'{l}_{i}'] = {'id': 100 + len(its)}; return (l, its[i])
    for n in ('HC_CACHE', 'MANUAL_FIELDS', 'OVERRIDES', 'USER_DROPS', 'USER_ALIAS870', 'SERIES_ALIASES', 'RESULTS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    mk.last = {}; monkeypatch.setattr(A, 'journal_last', lambda k, f: mk.last.get((k, f))); mk.off = set()
    def upd(i, k, t, up, old, src, **kw):
        if k in mk.off: return False
        its[i]['media']['metadata'].update(up); out.append((k, [(s['name'], s['sequence']) for s in up['series']], src)); return True
    monkeypatch.setattr(A, 'abs_update', upd); monkeypatch.setattr(E, 'full', lambda i: json.loads(json.dumps(its[i])))
    monkeypatch.setitem(E._KEEP855, 'path', None)
    mk.keep = lambda: (__import__('sqlite3').connect(tmp_path / 'h.sqlite').execute('CREATE TABLE a (k TEXT PRIMARY KEY, until REAL, v BLOB)'), E._KEEP855.update(path=str(tmp_path / 'h.sqlite'), all=None))
    monkeypatch.setattr(E, '_hc_live855', lambda q, v=None, wait=60: asked.append(v['i']) or {'books': [{'id': h, 'title': t, 'book_series': [{'position': p, 'series': {'name': n}} for n, p in s]} for h in v['i'] for t, s in [ans.get(h, ('', []))]]})
    yield mk, out, ans, asked
    E._KEEP855.update(path=None, all=None)


BC = 'The Black Company'


def company(mk, extra=()):
    sides = [mk(l, l + i, t, s, **kw) for l in 'ae' for i, t, s, kw in (('2', 'She Is the Darkness', [(G, '2'), (BC, '7')], {}), ('3', 'Water Sleeps', [(G, '3'), (BC, '8')], {}), ('1', 'Bleak Seasons', [(BC, '6')], {}), ('0', 'The Black Company', [(BC, '1')], {}), *extra)]
    n = len(sides) // 2; return sides[:n], sides[n:]


def test_f1161_missing_volume(shelf):
    mk, out, ans, asked = shelf; au, eb = company(mk); run = lambda: E.sub_series1161(eb, au, False, {}); hid = {k: v['id'] for k, v in A.HC_CACHE.items()}
    for k in ('a_a1', 'e_e1'): ans[hid[k]] = ('Bleak Seasons', [(BC, 6), (G, 2)])
    assert run() == set() and out == []  # Hardcover's number is not the missing one
    for k in ('a_a1', 'e_e1'): ans[hid[k]] = ('Another Book', [(G, 1)])
    assert run() == set() and out == []
    for k in ('a_a1', 'e_e1'): ans[hid[k]] = ('Bleak Seasons', [(BC, 6), (G, 1)])
    ans[hid['a_a0']] = ('The Black Company', [(G, 1)]); assert run() == set() and out == []  # two books for one number
    del ans[hid['a_a0']]; au[2][1]['media']['tags'] = ['lock_series']; assert run() == set()  # the audiobook is locked: the e-book alone would lose it again to its audiobook
    au[2][1]['media']['tags'] = []; A.MANUAL_FIELDS['e_e1'] = {'series': []}; assert run() == set() and out == []
    A.MANUAL_FIELDS.clear(); A.USER_DROPS['a_a1'] = {'series': [G]}; assert run() == set() and out == []; A.USER_DROPS.clear()
    assert run() == {'a_a1', 'e_e1'} and out == [(k, [(BC, '6'), (G, '1')], 'series_gap1161') for k in ('a_a1', 'e_e1')]  # the main series stays first
    out.clear(); asked.clear(); assert run() == set() and out == asked == []


def test_f1161_one_edition_known_at_hardcover(shelf):
    mk, out, ans, _ = shelf; au, eb = company(mk); ans[A.HC_CACHE['e_e1']['id']] = ('Bleak Seasons', [(G, 1)])  # the audiobook's entry there has no list: both or none
    assert E.sub_series1161(eb, au, False, {}) == {'a_a1', 'e_e1'} and [x[0] for x in out] == ['a_a1', 'e_e1']


def test_f1161_no_flipping(shelf):
    mk, out, ans, _ = shelf; au, eb = company(mk); ans[A.HC_CACHE['a_a1']['id']] = ('Bleak Seasons', [(G, 1)]); run = lambda: E.sub_series1161(eb, au, False, {})
    ours, both = [{'name': BC, 'sequence': '6'}], [{'name': BC, 'sequence': '6'}, {'name': G, 'sequence': '1'}]
    for j in ({'source': 'audible_meta', 'old': both, 'new': ours}, {'source': 'series_gap1161', 'old': ours, 'new': both}): mk.last['a_a1', 'series'] = j; assert run() == set() and out == []  # another step / you in ABS took it off
    mk.last['a_a1', 'series'] = {'source': 'series_merge', 'old': [{'name': 'Black Company', 'sequence': '6'}], 'new': ours}; assert run() == {'a_a1', 'e_e1'}


def test_f1161_refused_audiobook(shelf):
    mk, out, ans, _ = shelf; au, eb = company(mk); ans[A.HC_CACHE['a_a1']['id']] = ('Bleak Seasons', [(G, 1)]); mk.off = {'a_a1'}; assert E.sub_series1161(eb, au, False, {}) == set() and out == []


def test_f1161_other_language_counting_and_third_series(shelf):
    mk, out, ans, _ = shelf; au, eb = company(mk); hid = A.HC_CACHE['a_a1']['id']; ans[hid] = ('Bleak Seasons', [(G, 1)])
    for _, it in au + eb:
        if it['id'][1] in '23': it['media']['metadata']['language'] = 'German'
    assert E.sub_series1161(eb, au, False, {}) == set()  # 'Ahren' (English) is no volume of 'Der dreizehnte Paladin'
    for _, it in au + eb: it['media']['metadata']['language'] = 'English'
    A.HC_CACHE['a_a2']['sp'] = [G.lower(), 3.0]; assert E.sub_series1161(eb, au, False, {}) == set(); A.HC_CACHE['a_a2'].pop('sp')  # Hardcover counts a neighbour otherwise
    ans[hid] = ('Bleak Seasons', [(G + ' Universe', 1)]); assert E.sub_series1161(eb, au, False, {}) == set()  # another counting
    ans[hid] = ('Bleak Seasons', [(G, 1), (G, 5)]); assert E.sub_series1161(eb, au, False, {}) == set() and out == []  # two numbers in one series


def test_f1161_joined_series(shelf):
    """You joined the sub-series into another one: its old name never comes back."""
    mk, out, ans, _ = shelf; au, eb = company(mk); ans[A.HC_CACHE['a_a1']['id']] = ('Bleak Seasons', [(G, 1)]); A.USER_ALIAS870[A.alias_key870(G)] = BC; assert E.sub_series1161(eb, au, False, {}) == set() and out == []


def test_f1161_asked_once_per_book(shelf):
    mk, out, ans, asked = shelf; au, eb = company(mk); mk.keep(); run = lambda: E.sub_series1161(eb, au, False, {}); hid = {k: v['id'] for k, v in A.HC_CACHE.items()}
    for k in ('a_a1', 'e_e1', 'a_a0', 'e_e0'): ans[hid[k]] = ('x', [])
    run(); run(); assert asked == [sorted(hid[k] for k in ('a_a1', 'e_e1', 'a_a0', 'e_e0'))]
    eb.append(mk('e', 'e9', 'Port of Shadows', [(BC, '1.5')])); ans[A.HC_CACHE['e_e9']['id']] = ('x', []); run(); run(); assert asked[1:] == [[A.HC_CACHE['e_e9']['id']]]  # only the new book


def test_f1163_own_date():
    n = lambda d: [y for y, c in d.items() for _ in range(c)]; wd = [{'q': 'Q1', 'l': True, 'y': [1996], 's': [], 'dy': 1997}]
    f = lambda d, ol=1997, w=wd, **x: YS.own_date1163(w, 1996, ol, {'ey': n(d), 'en': True, **x}); hc = {1992: 1, 1997: 4, 1998: 4, 2004: 1}
    assert f(hc) == 1997 and YS.decide(wd, 1997, {'y': 1997}, eds={'ey': n(hc), 'tr': None, 'ln': False, 'en': True})[:2] == (1997, 'year_hc_ed840')
    assert not f(hc, 1996) and not f(hc, None) and not f({**hc, 1996: 1}) and not f({1997: 2}) and not f({1997: 3, 1998: 4}) and not f(hc, ln=True) and not f({})
    assert not f(hc, w=[{'q': 'Q1', 'l': True, 'y': [1996], 's': [], 'dy': 1995}]) and not f(hc, w=[{'q': 'Q1', 'l': True, 'y': [1996], 's': []}])


def test_f1163_translation():
    L4, W = {('lightbringer', '4')}, lambda a: {'Brent Weeks': 'English', 'Torsten Weitze': 'German'}.get(a)
    f = lambda *r: {k: v[0] for k, v in E.translated1163([x if len(x) == 6 else (*x, {x[3]}) for x in r], W).items()}; en, de = ('x', 'english', 'Brent Weeks', '2016', L4), lambda k='d', y='2015', n=L4: (k, 'german', 'Brent Weeks', y, n)
    assert f(en, de(), de('e', '2017')) == {'d': '2016', 'e': '2016'}  # 'Düsterer Ruhm'
    assert f(en, de(y='2016')) == {} == f(en, de(n={('lightbringer', '3')})) == f(en, ('y', 'english', 'Brent Weeks', '2017', L4), de()) == f(de()) == f(en, de(n=set()))
    p = {('derdreizehntepaladin', '12')}; assert f(('x', 'english', 'Torsten Weitze', '2023', p), ('d', 'german', 'Torsten Weitze', '2022', p)) == {}  # the German book is the original
    assert f(('x', 'english', 'New Name', '2016', L4), ('d', 'german', 'New Name', '2015', L4)) == {}  # nobody knows what he writes
    assert f((*en, set()), de()) == {} == f((*en, {'2015'}), de())  # only the English audiobook names 2016


def isbn(x): return x + str(-sum(int(c) * (3 if n % 2 else 1) for n, c in enumerate(x)) % 10)
def tor(n=4, p='Tor Books'): return [(isbn(f'978076539{i}{i}{i}'), p, 90 + i) for i in range(n)]


def test_f1164_groups():
    assert [MF.family1164(p) for p in ('Orbit', 'Tor Publishing Group', 'Pan', 'Ace', 'Seven Seas Entertainment', 'Nobody Press', '')] == ['Hachette', 'Macmillan', 'Macmillan', 'Penguin Random House', 'Seven Seas', '', '']
    f = lambda pub, bl, i='9780765391162': MF.other_house1164(pub, i, 1, MF.blocks1164(bl))
    assert f('Orbit', tor()) == 'Macmillan' and f('Pan Macmillan', tor()) == '' and f('Orbit', tor(2)) == '' and f('Nobody Press', tor()) == ''  # an imprint of the house / two books only / an unknown house
    assert f('Orbit', tor(3) + [('9780765395555', 'Gollancz', 80)]) == ''  # 3 of 4
    assert f('Kadokawa', [(i, 'Orbit', b) for i, _, b in tor()]) == '' and MF.block_family1164('9782070612758', 1, {'9782070': {2: 'Hachette', 3: 'Hachette', 4: 'Hachette'}}) == ''  # Hachette sells Yen; a French number


def test_f1164_run(lib):  # noqa: F811
    mk, out, asked, ans = lib; i = '9780765391162'
    eb = [mk('eb', f'o{n}', f'Other {n}', isbn=x, publisher='Tor Books') for n, (x, _, _) in enumerate(tor())] + [mk('eb', 'u', 'Arcanum Unbounded', isbn=i, publisher='Orbit'), mk('eb', 'l', 'Locked', isbn=isbn('978076539117'), publisher='Orbit', tags=['lock_publisher'])]
    A.HC_CACHE['eb_u'] = {'id': 5}; e = lambda p, b=5, t='Arcanum Unbounded': {'isbn_13': i, 'publisher': {'name': p}, 'book_id': b, 'book': {'title': t}, 'reading_format_id': 1}; run = lambda: MF.publishers(A, E, eb, [], False, {}); path = A.SCRIPT_DIR + '/' + MF.PUB_FILE
    run(); assert out == [] and len(asked) == 1 and asked[0][1]['a'] == [i]  # Hardcover gave no answer
    ans['editions'] = [e('Gollancz')]; run(); assert out == [] and json.load(open(path))['eb_u']['q'] == i  # the edition says something else again: stays, and is not asked in every run
    asked.clear(); run(); assert asked == []
    __import__('os').remove(path); ans['editions'] = [e('Tor Books')]; run(); assert out == [('eb_u', {'publisher': 'Tor Books'}, MF.SRC_WRONG)] and eb[4][1]['media']['metadata']['publisher'] == 'Tor Books'
    out.clear(); asked.clear(); run(); assert out == asked == []


def test_f1164_kept_edition_and_yours(lib, monkeypatch):  # noqa: F811
    mk, out, asked, _ = lib; i = '9780765391162'; eb = [mk('eb', f'o{n}', f'Other {n}', isbn=x, publisher='Tor Books') for n, (x, _, _) in enumerate(tor())] + [mk('eb', 'u', 'Arcanum Unbounded', isbn=i, publisher='Orbit')]; A.HC_CACHE['eb_u'] = {'id': 5}
    monkeypatch.setattr(E, 'kept_editions1011', lambda: [(5, {'isbn_13': i, 'publisher': {'name': 'Tor Books'}, 'reading_format_id': 1})])
    for src in ('ebook_twin725', 'ebook_isbn_pub755', 'ebook_hc725'): mk.was['eb_u', 'isbn'] = {'source': src, 'new': i}; MF.publishers(A, E, eb, [], False, {}); assert out == asked == []  # the number of the audiobook / another edition: no evidence
    mk.was['eb_u', 'isbn'] = {'source': 'ebook_opf731', 'new': i}; mk.was['eb_u', 'publisher'] = {'source': 'manual:web', 'new': 'Orbit'}; MF.publishers(A, E, eb, [], False, {}); assert out == asked == []  # you wrote it
    mk.was.clear(); MF.publishers(A, E, eb, [], False, {}); assert out == [('eb_u', {'publisher': 'Tor Books'}, MF.SRC_WRONG)] and asked == []


def test_f1165_recording_number():
    f = E.recording_isbn832
    assert f('9781549128318', 'Orbit', '9781549128318', 'Orbit') and f('9781543663341', 'Baen Books', None, None)  # 'The Stone Sky', 'Monster Hunter Siege'
    assert not f('9798874823023', 'Aethon Books', '9798874823023', 'Blackstone Publishing')  # 'Marauder': Blackstone sells Aethon's e-books too
    assert not f('9798874823023', 'Blackstone Publishing', '9798874823023', 'Blackstone Publishing') and not f('9798874823023', 'Aethon Books', None, None) and not f('9798212247344', 'Aethon Books', '9798212247344', 'Blackstone Publishing')  # Aethon's own e-books
    assert not f('9781405512345', 'Hachette UK', '9781405512345', 'Orbit') and not f('9780765391162', 'Tor', '9780765391162', 'Macmillan Audio') and not f('', 'Orbit', '', 'Orbit')


def test_f1165_known_print_number_stays():
    """The block alone takes nothing off: Hardcover is asked, and a number it knows as an edition of the book stays."""
    e = {'isbn_13': '9781549128318', 'publisher': {'name': 'Orbit'}, 'reading_format_id': 4, 'book_id': 7, 'book': {'title': 'The Stone Sky'}, 'language': {'language': 'English'}}; g = {**e, 'isbn_13': '9780316229241'}
    f = lambda eds, own: E.isbn_pub755('9781549128318', 'Orbit', eds, 'English', own=own, twin_isbn='9781549128318', twin_pub='Orbit', hc_id=7, title='The Stone Sky')[0].get('isbn', 'stays')
    assert f([g], []) == '9780316229241' and f([], []) == '' and f([e, g], [e]) == 'stays' and f(None, None) == 'stays'


def test_f1165_no_recording_number_picked():
    """Hardcover files 'Orbit' 9781549174568 (Hachette Audio) as a print: never the new number of an e-book."""
    e = lambda i, p='Orbit': {'isbn_13': i, 'publisher': {'name': p}, 'reading_format_id': 1, 'language': {'language': 'English'}}; assert E.edition_pick755([e('9781549174568')], 'English') is None and E.edition_pick755([e('9781549174568'), e('9780316229241')], 'English')['isbn_13'] == '9780316229241'


def test_f1165_notes_on_the_recording():
    plot = '<p>' + 'The dungeon cores are dying and the Cult of Chaos is far from beaten. ' * 4 + '</p>'
    for x in ('<p><b>Note:</b> If you are experiencing audio glitches, please delete and redownload the novel. All issues should now be fixed.</p>', '<p><b>READ BY ACTOR CHARLIE THURSTON</b></p>', '<p>READ BY SISSY SPACEK</p>',
              '<p><b>Please note: This is a vintage recording. The audio quality may not be up to modern day standards. </b></p>'): assert E.note1165(x + ' ' + plot) == plot.strip() and E.note1165(plot) == ''
    for x in ('<p>Read by millions, loved by all.</p>', '<p>Please note: this book contains violence.</p>', '<p>READ BY MILLIONS OF FANS</p>', '<p>Read by none other than R.C. Bray. Their leader has been taken.</p>'): assert E.note1165(x + plot) == ''
    assert E.note1165('<p>READ BY SISSY SPACEK</p><p>Short.</p>') == ''  # nothing would be left


FAN, V = [['Science Fiction & Fantasy', 'Fantasy', 'Epic']], [['Fantasy', 4], ['Adventure', 1]]
def book(**k): return {'title': 'Homeland', 'subtitle': '', 'description': '<p>Drow ranger.</p>', 'duration': 37000, **k}


def test_f1167_no_short_stories():
    f = S.no_shorts1167; assert f(book(), FAN, V) and f(book(description='Of history and tales.'), FAN, V)
    assert not f(book(duration=33000), FAN, V) and not f(book(duration=None), FAN, V) and not f(book(), FAN, [['Fantasy', 4]]) and not f(book(), FAN, []) and not f(book(), [], V) and not f(book(), None, V)
    assert not f(book(), FAN + [['Literature & Fiction', 'Anthologies & Short Stories']], V) and not f(book(), FAN, V + [['Short stories', 1]]) and not f(book(description='Five novellas.'), FAN, V) and not f(book(title='Collected Stories'), FAN, V)


def test_f1167_votes_of_the_other_edition(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {'au_1': {'id': 5, 'gv': {'Fantasy': 3}}, 'eb_1': {'id': 5, 'gva': V}, 'eb_2': {'id': 6}, 'x': None}); assert A.votes1167() == {'au_1': V, 'eb_1': V}


def test_f1167_whole_pass():
    """The series carries the wrong genre in most volumes: it goes everywhere it is proved wrong, comes back in no later run, and the e-books follow by the drops."""
    V2 = [['Fantasy', 12], ['Adventure', 2]]; g = ['Fantasy', 'Epic Fantasy', 'Short Stories', 'High Fantasy']; out = []
    recs = [{'lib': 'L', 'id': str(i), 'title': f'Volume {i}', 'subtitle': '', 'description': 'A drow.', 'duration': 40000 if i < 3 else 9000, 'authors': ['R. A. Salvatore'], 'series': [{'name': 'Drizzt', 'sequence': str(i)}], 'genres': list(g), 'tags': {'lock_genres'} if i == 2 else set(), 'year': '1990'} for i in range(4)]
    def upd(i, k, t, up, *a, **kw): out.append((i, up['genres'])); recs[int(i)]['genres'] = list(up['genres']); return True
    drops = {}; ctx = {'abs_update': upd, 'dry_run': False, 'genre_max': 6, 'genre_ladders': {f'L_{i}': FAN for i in range(4)}, 'genre_votes984': {f'L_{i}': V2 for i in range(4)}, 'genre_votes1167': {f'L_{i}': V2 for i in range(4)}, 'genre_series_drops': drops}
    S.series_genre_fill(ctx, recs); assert [i for i, _ in out] == ['0', '1'] and all('Short Stories' not in x for _, x in out) and 'Short Stories' in recs[2]['genres'] and 'Short Stories' in recs[3]['genres']
    assert 'shortstories' in drops[S.LONE984_PREFIX + 'L_0']; out.clear(); S.series_genre_fill(ctx, recs); assert out == []


def test_f1222_long_novels_without_enough_readers():
    f = S.no_shorts1167; cross = [['Literature & Fiction', 'Anthologies & Short Stories']]; b = lambda **k: book(**{'duration': 70000, **k}); one = [{'name': 'Fionavar', 'sequence': '3'}]
    assert f(b(), None, [['Fantasy', 2]]) and f(b(), FAN + cross, [['Fantasy', 2]])  # 'Dragonsteel Prime', 'Protector'
    assert not f(b(), None, [['Fantasy', 1]]) and not f(b(), FAN + cross * 2, [['Fantasy', 4]]) and not f(b(), cross, [['Fantasy', 4]]) and not f(b(duration=50000), None, [['Fantasy', 4]])
    assert not f(b(), FAN + [['Literature & Fiction', 'Short Stories']], [['Fantasy', 4]]) and not f(b(description='Ten stories.'), None, [['Fantasy', 4]])
    assert not any(f(b(description=d), FAN + cross, [['Fantasy', 4]]) for d in ('An omnibus of three books.', 'Fourteen dark tales of the North.', 'The best short fiction of the author.')) and f(b(description='He heard the tales and collected his debts.'), FAN + cross, [['Fantasy', 4]])
    assert not f(b(title='The Book of Lost Tales'), None, [['Fantasy', 7]]) and not f(b(title='The Best Horror of the Year'), FAN, [['Horror', 7]])
    v = [['Fantasy', 15], ['Anthologies', 1]]; two = FAN + cross + [['Literature & Fiction', 'Anthologies']]
    assert f(b(series=one), two, v) and not f(b(), two, v) and not f(b(series=one), two, [['Fantasy', 12], ['Anthologies', 2]]) and not f(b(series=[{'name': 'X', 'sequence': '0.5'}]), two, v)
    assert f(book(description='His collection won a prize.'), FAN, [['Fantasy', 20]]) and not f(book(description='A collection.'), FAN, [['Fantasy', 19]]) and not f(book(title='Collected Stories'), FAN, [['Fantasy', 40]])
    assert f(book(title='Fairy Tale'), FAN, V) and not f(book(title='The Canterbury Tales'), FAN, V)
