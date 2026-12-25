"""F1700 - F1706 (2026-12-25, bench frisch7, 300 fresh books). Each rule with its real example and the books it must leave alone."""
import pytest
import abs_ratings as A, ebook_meta as E, first_credits as FC, first_run as FR, series_proofs as SP
from test_f924_main_fields import lib, AU, EB  # noqa: F401 (the small library)
from test_f1610_series_proofs import hc, run
from test_f1190_file_co_author import files, opf  # noqa: F401

E.A = A; FR.A = A
H = lambda *l: '<html><body>' + ''.join(f'<p>{x}</p>' for x in l) + '</body></html>' + E.DESC889


@pytest.fixture(autouse=True)
def clean(monkeypatch): monkeypatch.setattr(A, '_LIB_NF756', {'_loaded': True, AU: False, EB: False}); SP.STATE.clear(); yield; SP.STATE.clear()


def test_f1700_the_editor_in_the_middle():
    c = ['Terry Brooks', 'Patrick Rothfuss', 'Robert Jordan', 'Naomi Novik', 'Shawn Speakman - editor', 'Peter V. Brett']; me = ['Shawn Speakman', 'Terry Brooks', 'Naomi Novik']; at = {'relPath': 'Shawn Speakman/Unfettered/01 - Unfettered'}
    f = A.folder_editor1700
    assert f(c, me, at) == ['Shawn Speakman']
    assert f(c, me, {'relPath': 'Terry Brooks/Unfettered'}) == [] and f(c, me[1:], at) == []                                                          # another folder, another first author
    assert f(['J.R.R. Tolkien', 'Christopher Tolkien - editor'], ['Christopher Tolkien', 'J.R.R. Tolkien'], {'relPath': 'Christopher Tolkien/X'}) == []  # one author and his editor
    assert f([x.replace('editor', 'translator') for x in c], me, at) == [] and f([*c, 'Shawn Speakman - foreword'], me, at) == [] and f(None, None, None) == []


T = 'The Lord of the Rings'; TOLKIEN = ['J.R.R. Tolkien']; LEGION = ['Brandon Sanderson']; MANY = 'The Many Lives of Stephen Leeds'
def rings(lib, n=3): [lib.add(EB, f'v{q}', t, TOLKIEN, [(T, str(q))]) for q, t in ((1, 'The Fellowship of the Ring'), (2, 'The Two Towers'), (3, 'The Return of the King'))[:n]]
def legion(lib, n=3): [lib.add(EB, f'v{q}', t, LEGION, [('Legion', str(q))]) for q, t in ((1, 'Legion'), (2, 'Skin Deep'), (3, 'Lies of the Beholder'))[:n]]


def test_f1701_the_whole_book_is_not_its_first_volume(lib):
    rings(lib); o = lib.add(EB, 'o', T, TOLKIEN, [(T, '1')]); hc(o, (T, '1-3')); A.HC_CACHE[o] = {'id': None, 'sp': [T.lower(), 1.0]}  # the short record: its first number
    assert run(lib) == {(o, 'series'): [(T, '1-3')]} and not run(lib)


@pytest.mark.parametrize('n,q,r', [(2, '1', '1-3'), (3, '2', '1-3'), (3, '1', '1'), (3, '1', '')])
def test_f1701_no_proof(lib, n, q, r):  # a volume is missing, another number, Hardcover names no range
    rings(lib, n); o = lib.add(EB, 'o', T, TOLKIEN, [(T, q)]); hc(o, (T, r)); assert not run(lib)


def test_f1701_f1702_a_collection_with_its_own_title(lib):
    legion(lib); o = lib.add(EB, 'o', MANY, LEGION, [('Stephen Leeds', '1'), ('Legion', '4')]); hc(o, ('Legion', '1-3')); A.HC_CACHE[o] = {'id': None, 'sp': ['legion', 1.0]}
    assert run(lib) == {(o, 'series'): [('Legion', '1-3')]}
    A.abs_update('o', o, MANY, {'series': [{'name': 'Legion', 'sequence': '4'}]}, lib.md(o), 'folder_number'); assert [(s['name'], s['sequence']) for s in lib.md(o)['series']] == [('Legion', '1-3')]


@pytest.mark.parametrize('case', ['another book has it', 'Hardcover names it', 'not in the title', 'number 2'])
def test_f1702_a_series_of_its_own_stays(lib, case):
    legion(lib); n = 'Aspects' if case == 'not in the title' else 'Stephen Leeds'; q = '2' if case == 'number 2' else '1'; o = lib.add(EB, 'o', MANY, LEGION, [(n, q), ('Legion', '4')]); hc(o, ('Legion', '1-3'), *([(n, '1')] if case.startswith('Hard') else []))
    if case.startswith('another'): lib.add(EB, 'x', 'Other', LEGION, [(n, '2')])
    assert dict(run(lib)[(o, 'series')]) == {n: q, 'Legion': '1-3'}


def test_f1702_a_series_of_collections_stays(lib):  # named like the whole title: volume 2 of the collections may follow
    legion(lib); o = lib.add(EB, 'o', 'Stephen Leeds', LEGION, [('Stephen Leeds', '1'), ('Legion', '4')]); hc(o, ('Legion', '1-3')); assert dict(run(lib)[(o, 'series')]) == {'Stephen Leeds': '1', 'Legion': '1-3'}


def test_f1702_the_series_comes_back_with_its_second_volume(lib):
    legion(lib); o = lib.add(EB, 'o', MANY, LEGION, [('Stephen Leeds', '1'), ('Legion', '4')]); hc(o, ('Legion', '1-3')); run(lib); assert [s['name'] for s in lib.md(o)['series']] == ['Legion']
    lib.add(EB, 'x', 'Another Case', LEGION, [('Stephen Leeds', '2')]); assert dict(run(lib)[(o, 'series')]) == {'Stephen Leeds': '1', 'Legion': '1-3'} and not run(lib)


def test_f1701_a_later_volume_is_no_collection(lib):
    legion(lib); o = lib.add(EB, 'o', 'The Fifth', LEGION, [('Legion', '5')]); hc(o, ('Legion', '1-3')); assert not run(lib)


def test_f1703_both_names_of_one_writer_stay():  # dropped: the book itself has both names, the owner keeps such a pair
    f = lambda *l: FC.handle1641(['D.M. Rhodes', 'Razzmatazz'], 'D. M. Rhodes', [['D.M. Rhodes']] * 2, H(*l), lambda n: False)
    assert f("by D.M. Rhodes", "Written in 2022 by D.M. Rhodes aka 'Razzmatazz'") is None and f('by D.M. Rhodes') == ['D.M. Rhodes']


PP, MC = 'Plum Parrot', 'MC Gallup'
def test_f1704_the_copyright_line_names_the_other_one():
    f = lambda line, names=(PP,), folder=PP, mates=([MC, PP],) * 3: FC.holder1704(list(names), folder, [list(x) for x in mates], H('BATTLEMASTER', PP, line, 'Cover design by J Caleb Design'))
    for l in ('Copyright © 2024 by Miles C. Gallup', 'Copyright © 2024 by M. C. Gallup. All rights reserved', '© 2024 MC Gallup', 'Copyright (c) 2024 Miles Gallup'): assert f(l) == [MC, PP], l
    for l in ('', 'Copyright © 2024 by Plum Parrot', 'Copyright © 2024 by Podium Publishing', 'Copyright © 2024 by Sarah Gallup', 'Copyright © 2024 by Miles C. Gallup and Jane Doe'): assert f(l) is None, l
    c = 'Copyright © 2024 by Miles C. Gallup'
    assert f(c, mates=([MC, PP],)) is None and f(c, mates=([MC, PP], [PP])) is None and f(c, names=(PP, 'Jane Doe')) is None and f(c, folder='Jane Doe') is None and f(c, mates=([MC, PP, 'X Y'],) * 3) is None
    k, r = 'Jeff Kirkham', 'Jason Ross'; g = lambda l: FC.holder1704([r], r, [[k, r]] * 3, H(l)); assert g('Copyright © 2020 Jason Ross and Adam Fullman') is None and g('Copyright © 2020 Jeff Kirkham') == [k, r]  # 'Honor Road'


def test_f1704_rights_to_a_part_of_the_book():  # a light novel: the illustrator / translator stands on all other volumes
    a, b = 'Isuna Hasekura', 'Ju Ayakura'; f = lambda *l: FC.holder1704([a], a, [[a, b]] * 3, H(*l)); c = 'Copyright © 2012 by Ju Ayakura'
    assert f(c) == [a, b] == f('Cover design by J Caleb Design', c) == f(c, 'Illustrations © 2012 Somebody Else')
    for l in (['Illustrations copyright © 2012 by Ju Ayakura'], ['Translation copyright © 2012 by Ju Ayakura'], ['Cover art © 2012 Ju Ayakura'], ['Cover art', '© 2012 Ju Ayakura'], [c + ', illustrator'], ['© 2012 Ju Ayakura (illustrations)'],
              ['Text © Isuna Hasekura 2012', c], ['Copyright © 2012 Isuna Hasekura', c]): assert f(*l) is None, l


def battle(files, new=(PP,), page=None, n=2, names=(PP,), old=False, **k):
    for i in range(n): files.add(EB, f's{i}', ['Pit Fighter', 'Gilded Chains', 'Another'][i], k.get('others', [MC, PP]), [('VT', str(i + 1))])
    b = files.add(EB, 'n', 'Battlemaster', list(new), [('VT', '5')]); files.its['n']['path'] = f'/data/ebooks/{PP}/VT/05 - Battlemaster'
    files.file('n', opf('Battlemaster', *names), page or f'<p>BATTLEMASTER</p><p>{PP}</p><p>Copyright © 2024 by Miles C. Gallup</p>'); return b


def test_f1704_the_pass(files):
    k = battle(files); assert files.go2() == [(k, [MC, PP])] and files.go2() == [] and A.CO_AUTHORS889[k]['a'] == [MC]


@pytest.mark.parametrize('k', [dict(others=[PP]), dict(n=1), dict(page='<p>Battlemaster</p><p>Copyright © 2024 by Plum Parrot</p>')])
def test_f1704_no_proof(files, k): battle(files, **k); assert files.go2() == [] == files.go2()


def test_f1704_the_stock_stays(files, monkeypatch):
    battle(files); monkeypatch.setattr(E, 'fresh1190', lambda it: False); assert files.go2() == [] and ('page', 'n') not in files.read


def test_f1704_your_decision(files, monkeypatch):
    k = battle(files); monkeypatch.setattr(A, 'USER_DROPS', {k: {'authors': [MC]}}); assert files.go2() == [] and files.read == []


@pytest.mark.parametrize('ser,year,want', [('Star Wars Disney Canon Novel', '2015', 'Star Wars'), ('Star Wars Legends', '2005', 'Star Wars Legends'), ('Star Wars: Kanan #1', '2015', None), ('Star Wars Disney Canon Novel', '2010', None), ('', '2015', None)])
def test_f1705_hardcovers_label_of_the_whole_world(monkeypatch, ser, year, want):
    b = {'id': '1', 'path': '/data/ebooks/Christie Golden/Dark Disciple', 'media': {'metadata': {'title': 'Dark Disciple', 'authorName': 'Christie Golden', 'seriesName': '', 'genres': ['Science Fiction'], 'description': '', 'publishedYear': year}}}; got = []
    monkeypatch.setitem(A.HC_CACHE, 'EB_1', {'id': 483161, 't': 'Dark Disciple'}); monkeypatch.setattr(E, 'answer_get855', lambda k: {'b': ['Dark Disciple', ser]} if k == E.key863(483161) else None)
    monkeypatch.setattr(E, 'give_series883', lambda k, i, s, *a: got.append(s) or True); E.umbrella_pass884([('EB', b)], [], False, {})
    assert got == ([[(want, None)]] if want else [])


def test_f1706_names_of_genres_are_no_subtitle():
    f = lambda s, t='The Last Colony': A.hc_subtitle_fill666({'title': t, 'subtitle': s, '_cc_ok': True}, t, [{'name': "Old Man's War", 'sequence': '3'}], 'English')
    assert f('Military Science Fiction Adventure') is None and f('Epic Fantasy Adventure Novel') is None
    for s in ('A LitRPG Adventure', 'Further Scientific Adventures of Merlin', 'The Quest for a Theory of Everything', 'Romance and Adventure in Peru'): assert not A.RE_KINDS1706.fullmatch(s)
