"""F1010-F1017: the empty publisher (Audible's record, the block of ISBNs, Hardcover's edition), an empty year, a swapped first name, historical novels filed under fantasy."""
import json, os

import abs_ratings as A
import abs_series as S
import ebook_meta as E
import main_fields as MF
import new_books as NB
import pytest

E.A = A
N = {'laurenfortgang'}


S9, S3 = ['Audible Studios'] * 12 + ['Recorded Books'], ['Audible Studios'] * 3 + ['Gollancz']


@pytest.mark.parametrize('kw, want', [
    (dict(), 'Audible Studios'), (dict(sec=10100), 'Audible Studios'), (dict(sec=9900), 'Audible Studios'),
    (dict(sec=10250), ''), (dict(sec=9750), ''),  # 'Holly', 'The Silent Patient': the British edition is as far away
    (dict(sec=10560, siblings=['Audible Studios'] * 2), 'Audible Studios'), (dict(sec=10300, siblings=S9), 'Audible Studios'),  # 'Shadow and Bone', 'Flag in Exile'
    (dict(sec=10370, siblings=S3), ''), (dict(sec=10560, siblings=['Audible Studios']), ''), (dict(sec=10700, siblings=['Audible Studios', 'Orbit']), ''),  # 'Steelheart' is Gollancz's
    (dict(sec=12000, siblings=['Audible Studios'] * 9), ''),  # 'First Meetings': 20 % off
    (dict(moved=True), ''), (dict(moved=True, siblings=['Audible Studios'] * 2), 'Audible Studios'),  # 'Valour': the file came as Audible Studios, our ASIN is Orbit's
    (dict(theirs={'paulboehmer'}), ''), (dict(theirs=N | {'paulboehmer'}), ''), (dict(ours=set(), theirs=set()), ''), (dict(pub=''), ''), (dict(dur=0), ''), (dict(sec=0), ''),
    (dict(own=False), 'Audible Studios'), (dict(own=False, sec=10080), ''), (dict(own=False, sec=10520, siblings=['Audible Studios'] * 7), 'Audible Studios')])  # 'London', 'Das Parfum', 'The Accidental Alchemist'
def test_audible_house(kw, want):
    d = dict(own=True, pub='Audible Studios', ours=N, theirs=N, dur=10000, sec=10050); d.update(kw); assert MF.audible_house1010(**d) == want


B = [('9781800266001', 'Black Library', 1), ('9781800266445', 'Games Workshop', 2), ('9781800266452', 'Black Library', 3), ('9781945346088', 'Air Quotes Publishing', 4), ('9781945346279', 'Air Quotes Publishing', 5),
     ('9781945346361', 'Good Guys', 6), ('9780441015900', 'Penguin', 7), ('9780441015610', 'Penguin', 8), ('9798859901111', 'Independently Published', 9), ('9798859902222', 'Independently Published', 10)]


def test_block():
    b = MF.isbn_blocks1011(B, {'The Good Guys', 'Titan'}); f = MF.block_house1011
    assert f('9781945346156', 0, b, ['Air Quotes Publishing'] * 3) == 'Air Quotes Publishing'  # 'Eastbound and Town'; the series' name as publisher does not count
    assert f('9781945346156', 0, MF.isbn_blocks1011(B), ['Air Quotes Publishing']) == ''  # two houses in one block
    assert f('9781800266438', 0, b, ['Black Library']) == ''  # Games Workshop beside it
    assert f('9781945346156', 0, b, []) == '' and f('9781945346156', 0, b, ['Podium Publishing']) == ''  # no second witness
    assert f('9780441015832', 0, b, ['Ace', 'Ace', 'Penguin']) == ''  # 'Magic Burns': the parent house, the series is Ace's
    assert f('9781945346279', 5, b, ['Air Quotes Publishing']) == '' and f('9798859903333', 0, b, ['Independently Published'] * 5) == ''  # one other book only; a print shop
    assert MF.isbn_blocks1011([('9781803364001', 'Titan Books', 1)], {'Titan'})  # a series called Titan is not the house


def ed(p='Books on Tape', sec=10000, nar=('Geoffrey Howard',), asin=None, isbn=None, lang='English', role='Narrator'):
    return {'publisher': {'name': p} if p else None, 'audio_seconds': sec, 'asin': asin, 'isbn_13': isbn, 'language': {'language': lang} if lang else None, 'contributions': [{'contribution': role, 'author': {'name': n}} for n in nar] + [{'contribution': None, 'author': {'name': 'C. S. Forester'}}]}


@pytest.mark.parametrize('eds, want', [
    ([ed()], 'Books on Tape'), ([ed(), ed(sec=10080)], 'Books on Tape'), ([ed(), ed('Blackstone Audio', nar=('Christian Rodska',))], 'Books on Tape'),
    ([ed(), ed('Hodder & Stoughton')], ''), ([ed(sec=10200)], ''), ([ed(sec=10080), ed('Hodder & Stoughton', sec=10300)], 'Books on Tape'), ([ed(sec=None)], ''), ([ed(nar=())], ''), ([ed(role='Author')], ''), ([ed(lang='German')], ''), ([ed('Paw Prints')], ''), ([ed(None)], ''), ([], ''), (None, ''),
    ([ed('Tantor Media', sec=None, nar=(), asin='B000000001'), ed('Hodder & Stoughton')], 'Tantor Media'), ([ed('Tantor Media', sec=None, nar=(), isbn='9781400100002')], 'Tantor Media')])
def test_hardcover_audio(eds, want):
    assert MF.hc_audio_house1012(eds, 'B000000001', '9781400100002', {'geoffreyhoward'}, 10000, 'English') == want


def test_hardcover_same_asin_other_length():
    e = [ed('Simon & Schuster Audio', sec=10350, asin='B000000001'), ed('Hodder & Stoughton', sec=10002)]; f = lambda x, **k: MF.hc_audio_house1012(x, 'B000000001', None, {'geoffreyhoward'}, 10000, 'English', **k)
    assert f(e) == 'Hodder & Stoughton' and f(e[:1]) == ''  # 'The Girl Who Loved Tom Gordon': Hodder's 22,539 s, not our ASIN's 23,340
    x = [ed('Simon & Schuster Audio', sec=None, asin='B000000001')]; assert f(x) == 'Simon & Schuster Audio' and f(x, sec=10350) == '' and f(x, sec=10050) == 'Simon & Schuster Audio'


def test_hardcover_audio_needs_our_narrator():
    assert MF.hc_audio_house1012([ed()], None, None, set(), 10000, 'English') == '' and MF.hc_audio_house1012([ed()], None, None, {'geoffreyhoward', 'x'}, 10000, 'English') == ''
    assert MF.hc_audio_house1012([ed()], None, None, {'geoffreyhoward'}, 10000, 'English', none=lambda p: True) == ''


def test_hardcover_isbn():
    e = lambda p='Scribner', b=5, t='Fluke', f=1, **k: {'isbn_13': '9781668006528', 'publisher': {'name': p}, 'book_id': b, 'book': {'title': t}, 'reading_format_id': f, **k}; g = lambda *x, **k: MF.hc_isbn_house1013(list(x), '9781668006528', 5, 'Fluke', **k)
    assert g(e()) == 'Scribner' and g(e(), e()) == 'Scribner' and g(e(b=9)) == 'Scribner'
    assert g(e(None)) == g(e(f=2)) == g(e(audio_seconds=9)) == g(e('Turtleback Books')) == g(e('Unknown')) == g(e(b=9, t='The Book Thief')) == g(e(), e('Viking')) == g(e('National Geographic Books')) == g() == ''
    assert g(e(), none=lambda p: True) == '' and MF.hc_isbn_house1013([e()], '9780000000002', 5, 'Fluke') == ''


def test_year():
    y = MF.strong_year1014
    assert y(1990, [1990] * 16 + [1991, 2018]) == 1990 and y('1927', [1847] + [1927] * 9) == 1927
    assert y(2013, [2013, 2013, 2015, 2015]) is None and y(1957, [1956] + [1957] * 9) is None and y(1927, [1847, 1850] + [1927] * 9) is None and y(None, []) is None and y(1994, [1994, 2019]) is None and y(2010, [2010] * 5 + [2011] * 6) is None


def test_waits():
    d, day = MF.due1012, 86400; s = lambda n, t: {'k': {'q': 'a', 'n': n, 't': t}}
    assert d({}, 'k', 'a', 0) and d(s(1, 0), 'k', 'b', 1) and not d(s(1, 0), 'k', 'a', 29 * day) and d(s(1, 0), 'k', 'a', 30 * day)
    assert not d(s(2, 0), 'k', 'a', 89 * day) and d(s(2, 0), 'k', 'a', 90 * day) and not d(s(7, 0), 'k', 'a', 179 * day) and d(s(7, 0), 'k', 'a', 180 * day)


def test_swapped_first_name():
    m = [f'Michael {c}olm' for c in 'ABCDEFGHIJ']; f = lambda *x: S.name_typos909({**{n: 1 for n in m}, **{n: 1 for n in x}})
    assert f('Micheal Maloney', 'Michael Maloney') == {'michealmaloney': 'Michael Maloney'}
    assert f('Micheal Maloney') == {} and f('Micheál Maloney', 'Michael Maloney') == {} and f('Micheal Maloney', 'Micheal Ward', 'Michael Maloney') == {} and f('Michel Maloney', 'Michael Maloney') == {}
    assert S.name_typos909({'Micheal Maloney': 1, 'Michael Maloney': 1}) == {} and f('Jon Lindstrom', 'John Lindstrom', 'Kristin Atherton', 'Kirstin Atherton', 'Jaime Castle', 'Jamie Castle', 'Christina Lamb', 'Christian Lamb') == {}
    assert NB.level('narrators', 'Micheal Maloney', 'Michael Maloney') != 'content' and NB.level('publisher', '', 'Orbit') != '' and 'publisher' not in NB.MAIN and 'year' not in NB.MAIN


HIS, FAN = [['Literature & Fiction', 'Historical Fiction']], [['Science Fiction & Fantasy', 'Fantasy', 'Epic']]


def drops(lads, votes, author=lambda i: 'Bernard Cornwell'):
    r = [{'lib': 'l', 'id': str(i), 'authors': [author(i)], 'series': [{'name': 'Last Kingdom'}], 'genres': []} for i in range(len(lads))]
    return S.hist_fantasy1016(r, {f'l_{i}': x for i, x in enumerate(lads)}, {f'l_{i}': v for i, v in enumerate(votes)}, lambda x: f"l_{x['id']}")


def hist(lads, votes, author=lambda i: 'Conn Iggulden', series=lambda i: 'Emperor'):
    r = [{'lib': 'l', 'id': str(i), 'authors': [author(i)], 'series': [{'name': series(i)}], 'genres': ['Fantasy', 'Military']} for i in range(len(lads))]
    return sorted(k for k, g in S.hist_fantasy1016(r, {f'l_{i}': x for i, x in enumerate(lads)}, {f'l_{i}': v for i, v in enumerate(votes)}, lambda x: f"l_{x['id']}").items() if 'fantasy' in g)


def test_historical_novels_are_no_fantasy():
    V, F = [['Historical Fiction', 5], ['Fantasy', 1]], [['Fantasy', 3], ['Historical Fiction', 3]]
    assert hist([HIS] * 4 + [FAN], [V] * 5) == ['l_0', 'l_1', 'l_2', 'l_3', 'l_4']
    assert hist([HIS] * 4 + [FAN], [V] * 4 + [F]) == ['l_0', 'l_1', 'l_2', 'l_3']  # its own readers say both
    assert hist([HIS] * 3, [V] * 3) == [] and hist([HIS] * 3 + [FAN] * 3, [V] * 6) == [] and hist([HIS] * 5, [[['Historical Fiction', 1]]] * 5) == [] and hist([HIS] * 5, [F] * 5) == []
    assert hist([HIS] * 9 + [FAN] * 3, [V] * 12, series=lambda i: 'The Warlord Chronicles' if i > 8 else 'Sharpe') == [f'l_{i}' for i in range(9)]  # Cornwell's three fantasy novels stay
    assert hist([HIS] * 4 + [None], [V] * 4 + [None]) == ['l_0', 'l_1', 'l_2', 'l_3'] and hist([HIS] * 5, [[['Historical Fantasy', 9]]] * 5) == []


def test_historical_novels_are_no_thrillers():
    V = [['Historical Fiction', 5], ['War', 2]]; M = [['Mystery', 4], ['Historical Fiction', 5]]; f = lambda *v, n=5: sorted(k for k, g in drops([HIS] * n, list(v)).items() if 'historicalthriller' in g)
    assert f(*[V] * 5) == [f'l_{i}' for i in range(5)] and not {'fantasy', 'military', 'historicalfiction', 'sagas'} & S.MYS1016
    assert f(*[V] * 4, [['Thriller', 1], ['Historical Fiction', 3]]) == [f'l_{i}' for i in range(5)] and f(*[V] * 4, [['Thriller', 1], ['Historical Fiction', 2]]) == [f'l_{i}' for i in range(4)]  # one stray vote / not on so few
    assert f(*[V] * 4, M) == [] and f(*[[['Historical Fiction', 3]]] * 5) == [] and f(*[V] * 3, n=3) == []  # readers name it / too few votes / too few books
    assert f(*[V] * 4, []) == [f'l_{i}' for i in range(4)] and f(*[[['Historical Mystery', 9]]] * 5) == []  # its own readers are silent / a historical mystery is a mystery


@pytest.fixture
def lib(monkeypatch, tmp_path):
    out, its, asked = [], {}, []
    def mk(l, i, title, dur=None, tags=(), **m):
        md = {'title': title, 'authorName': 'A B', 'language': 'English', 'genres': [], 'series': [], 'narrators': [], 'publisher': None, 'publishedYear': '1999', **m}
        its[i] = {'id': i, 'path': f'/x/{l}/{i}', 'media': {'tags': list(tags), 'metadata': md, 'duration': dur}}; return (l, its[i])
    monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'hc_backlog_used', lambda: False)
    was = {}; monkeypatch.setattr(A, 'journal_last', lambda k, f: was.get((k, f))); mk.was = was
    for n in ('_UNDONE_VAL', 'MANUAL_FIELDS', 'HC_CACHE', 'RESULTS', 'SOURCE_STATE', 'HC_STATE'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'spell_map790', lambda: {}); monkeypatch.setattr(E, 'full', lambda i: json.loads(json.dumps(its[i]))); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(E, '_AUDIO_BY750', {})
    monkeypatch.setattr(E, 'kept_editions1011', lambda: []); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, **kw: out.append((k, up, src)) or True)
    ans = {}; monkeypatch.setattr(E, 'hc_ask760', lambda q, v=None, wait=60: asked.append((q, v)) or ({x: ans[x]} if (x := 'books' if 'books(' in q else 'editions') in ans else None))
    return mk, out, asked, ans


def test_run(lib):
    mk, out, asked, ans = lib; g = dict(narratorName='N N')
    au = [mk('au', '1', 'Holly', 10000, asin='B1', **g), mk('au', '2', 'Locked', 10000, asin='B2', tags=['lock_publisher'], **g), mk('au', '3', 'Has one', 10000, asin='B3', **{**g, 'publisher': 'Tor'}), mk('au', '4', 'Lieutenant Hornblower', 10000, **g), mk('au', '5', 'Another asin', 10000, asin='B9', **g), mk('au', '6', 'By hand', 10000, asin='B6', **g)]
    for i in '12356': A.RESULTS[f'au_{i}'] = {'status': 'ok', 'asin': f'B{i}', 'compare': {'Verlag': ['', 'Penguin Audio', '']}}; A.SOURCE_STATE[f'au_{i}'] = {'aud': {'asin': f'B{i}', 'narrators_raw': ['N N'], 'runtime_sec': 10050}}
    A.MANUAL_FIELDS['au_6'] = {'publisher': ''}; A.HC_CACHE.update({'au_4': {'id': 7}, 'eb_1': {'id': 8}})
    eb = [mk('eb', 'e1', 'Fluke', isbn='9781668006528'), mk('eb', 'e2', 'No ISBN'), mk('eb', 'e3', 'Has one', isbn='9781668006528', publisher='Viking')]
    st = {}; MF.publishers(A, E, eb, au, False, st)
    assert out == [('au_1', {'publisher': 'Penguin Audio'}, MF.SRC_PUB)] and len(asked) == 1 and asked[0][1] == {'ids': [7]}  # Hardcover gave no answer: nothing noted, no second question
    assert not os.path.exists(os.path.join(A.SCRIPT_DIR, MF.PUB_FILE))
    out.clear(); asked.clear(); ans.update(books=[{'id': 7, 'editions': [ed(nar=('N N',))]}], editions=[]); MF.publishers(A, E, eb, au, False, st)
    assert out == [('au_4', {'publisher': 'Books on Tape'}, MF.SRC_HC)] and len(asked) == 2 and asked[1][1] == {'a': ['9781668006528'], 'b': ['1668006529']}
    out.clear(); asked.clear(); MF.publishers(A, E, eb, au, False, {}); assert out == asked == []  # waits 30 days
    A.HC_STATE['disabled'] = 'x'; eb[0][1]['media']['metadata']['isbn'] = '9780316452502'; MF.publishers(A, E, eb, au, False, {}); assert asked == []


def test_run_moved_asin(lib):
    mk, out, asked, ans = lib; au = [mk('au', '1', 'Valour', 10000, asin='B1', narratorName='N N')]; A.HC_CACHE['au_1'] = {'id': 7}; mk.was['au_1', 'asin'] = {'old': 'B00WZK7XEO', 'new': 'B1'}
    A.RESULTS['au_1'] = {'status': 'ok', 'asin': 'B1', 'compare': {'Verlag': ['', 'Orbit', '']}}; A.SOURCE_STATE['au_1'] = {'aud': {'asin': 'B1', 'narrators_raw': ['N N'], 'runtime_sec': 10020}}
    ans['books'] = [{'id': 7, 'editions': [ed('Orbit', sec=None, asin='B1', nar=())]}]; MF.publishers(A, E, [], au, False, {}); assert out == [] and len(asked) == 1  # our ASIN is no proof at Hardcover either
    mk.was.clear(); MF.publishers(A, E, [], au, False, {}); assert out == [('au_1', {'publisher': 'Orbit'}, MF.SRC_PUB)]


def test_run_quick_only_new(lib):
    mk, out, asked, ans = lib; au = [mk('au', str(i), f'T {i}', 100, narratorName='N N') for i in range(3)]; A.HC_CACHE.update({f'au_{i}': {'id': i + 1} for i in range(3)}); no = dict(publishedYear='', publisher='X')
    eb = [mk('eb', x, x, **no) for x in 'ab']; A.HC_CACHE.update({f'eb_{x}': {'id': 3, 'y': 1990, 'ey': [1990] * 9} for x in 'ab'}); MF.publishers(A, E, eb, au, False, {}, only={'1', 'b'})
    assert [v['ids'] for _, v in asked] == [[2]] and [k for k, _, _ in out] == ['eb_b']; asked.clear(); MF.publishers(A, E, eb, au, False, {}, only=set()); assert asked == []


def test_run_write_refused(lib, monkeypatch):
    mk, out, asked, ans = lib; ans['books'] = [{'id': 7, 'editions': [ed(nar=('N N',))]}]; au = [mk('au', '4', 'T', 10000, narratorName='N N')]; A.HC_CACHE['au_4'] = {'id': 7}
    monkeypatch.setattr(A, 'abs_update', lambda *a, **k: False); f = os.path.join(A.SCRIPT_DIR, MF.PUB_FILE); wait = lambda: (json.load(open(f))['au_4']['t'] - __import__('time').time()) / 86400 + 30
    MF.publishers(A, E, [], au, False, {}); assert 0.9 < wait() < 1.1  # tomorrow again, no answer is lost for a month
    os.remove(f); A._UNDONE_VAL['au_4', 'publisher'] = {A.listing_value('publisher', 'Books on Tape')}; MF.publishers(A, E, [], au, False, {}); assert wait() > 29  # you undid it


def test_isbn_answer_cut_off(lib, monkeypatch):
    mk, out, asked, ans = lib; sizes = []; eb = [mk('eb', str(i), f'T {i}', isbn=f'97803164{i:05d}') for i in range(100)]; monkeypatch.setattr(E, 'isbn13_755', lambda x: x); monkeypatch.setattr(E, 'isbn10_755', lambda x: None)
    monkeypatch.setattr(E, 'hc_ask760', lambda q, v=None, wait=60: sizes.append(len(v['a'])) or {'editions': [{}] * (400 if len(v['a']) > 30 else 3)}); MF.publishers(A, E, eb, [], False, {}); assert sizes == [100, 50, 25, 25, 50, 25, 25]


def test_nobody(lib):
    mk, out, asked, ans = lib; n = lambda *x: dict(narratorName=', '.join(x), narrators=list(x))
    au = [mk('au', '1', 'The Book of Lost Tales', **n('Library of Congress recording')), mk('au', '2', 'Two', **n('Unknown', 'Jim Dale')), mk('au', '3', 'Locked', tags=['lock_narrators'], **n('Unknown')),
          *[mk('au', f'c{i}', 'Cast', **n(x)) for i, x in enumerate(('Full Cast', 'the Full Cast Family', 'Words Take Wing Repertory Co', 'Various', 'diverse Sprecher', 'The Critical Drinker', 'Jim Dale'))], mk('au', 'e', 'Empty')]
    MF.nobody1017(A, E, au, False, {}, only={'2'}); assert out == [('au_2', {'narrators': ['Jim Dale']}, 'narrator_nobody1017')]; out.clear()
    au[1][1]['media']['metadata'].update(n('Jim Dale')); MF.nobody1017(A, E, au, False, st := {}); assert out == [('au_1', {'narrators': []}, 'narrator_nobody1017')] and st == {'nobody1017': 1}


def test_run_dry_and_limit(lib, monkeypatch):
    mk, out, asked, ans = lib; ans['books'] = []; au = [mk('au', str(i), f'T {i}', 100, narratorName='N N') for i in range(400)]; A.HC_CACHE.update({f'au_{i}': {'id': i + 1} for i in range(400)})
    MF.publishers(A, E, [], au, True, {}); assert asked == []
    MF.publishers(A, E, [], au, False, {}); assert len(asked) == 12 and max(len(v['ids']) for _, v in asked) == 25; asked.clear()
    MF.publishers(A, E, [], au, False, {}); assert len(asked) == 4; asked.clear(); MF.publishers(A, E, [], au, False, {}); assert asked == []
    monkeypatch.setattr(A, 'hc_backlog_used', lambda: True); os.remove(os.path.join(A.SCRIPT_DIR, MF.PUB_FILE)); MF.publishers(A, E, [], au, False, {}); assert asked == []


def test_run_year_and_block(lib):
    mk, out, asked, ans = lib; h = {'id': 3, 'y': 1990, 'ey': [1990] * 9}; no = dict(publishedYear='', publisher='X')
    eb = [mk('eb', 'a', 'Secret Window', **no), mk('eb', 'b', 'Yami-hara', **{**no, 'genres': ['Light Novel']}), mk('eb', 'c', 'Deutsch', **{**no, 'language': 'German'}), mk('eb', 'd', 'Locked', tags=['lock_year'], **no), mk('eb', 'e', 'Has a year', publisher='X'),
          mk('eb', 'f', 'Eastbound', isbn='9781945346156', seriesName='The Good Guys #8'), *[mk('eb', f'g{i}', f'G {i}', isbn=x, seriesName=f'The Good Guys #{i}', publisher='Air Quotes Publishing') for i, x in enumerate(('9781945346088', '9781945346279'))]]
    A.HC_CACHE.update({f'eb_{x}': dict(h) for x in 'abcde'}); MF.publishers(A, E, eb, [], True, st := {}); assert st['year1014'] == st['publisher1010'] == 1
    for _, it in eb:
        if it['id'] == 'a': it['media']['metadata']['publishedYear'] = ''
        if it['id'] == 'f': it['media']['metadata']['publisher'] = None
    out.clear(); MF.publishers(A, E, eb, [], False, {})
    assert out == [('eb_f', {'publisher': 'Air Quotes Publishing'}, MF.SRC_BLOCK), ('eb_a', {'publishedYear': '1990'}, 'year_hc767')]


def test_kept_editions(tmp_path, monkeypatch):
    monkeypatch.setattr(E, '_KEEP855', {'path': None, 'hits': 0}); assert E.kept_editions1011() == []
    import sqlite3
    p = str(tmp_path / 'x.sqlite'); c = sqlite3.connect(p); c.execute('CREATE TABLE a (k TEXT PRIMARY KEY, until REAL, v BLOB)'); c.commit(); c.close()
    E._KEEP855['path'] = p; E.answer_put855(E.eds_key855(12), {'editions': [{'isbn_13': '1'}]}); E.answer_put855('ser863:1', {'b': ['x']}); assert E.kept_editions1011() == [(12, {'isbn_13': '1'})]


def test_f1080_wikidata_years_are_lists():
    o = MF.wd_other1080
    assert not o([{'q': 'Q1129378', 'y': [1927]}], 1927) and not o([{'y': [1927, 1951]}], 1927) and not o([], 1927) and not o(None, 1927) and not o([{'y': []}, {'y': None}, 'x'], 1927)
    assert o([{'y': [1926]}], 1927) and o([{'y': [1927]}, {'y': [1921, 1927]}], 1927) and not o([{'y': 1927}], 1927)
