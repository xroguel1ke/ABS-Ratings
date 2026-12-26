"""F1640 - F1645 (2026-12-25, bench frisch6, 300 fresh books): translators, illustrators and web names as authors; the file's other count and its cut series name. Each rule with its real example and the books it must leave alone."""
import time
import pytest
import abs_ratings as A, abs_series as Q, ebook_meta as E, first_credits as FC, first_proofs as FP, first_run as FR

E.A = A; FR.A = A
H = lambda *l: '<html><body>' + ''.join(f'<p>{x}</p>' for x in l) + '</body></html>' + E.DESC889
ALICE = H('Lewis Carroll', 'Alice’s Abenteuer im Wunderland', 'Quelle: Carroll, Lewis: Alice. Leipzig [1869].', 'Hier nach der Übers. v. Antonie Zimmermann, mit zweiundvierzig Illustrationen von John Tenniel, Leipzig')


@pytest.mark.parametrize('text,name,role', [
    (ALICE, 'Antonie Zimmermann', 'translator'), (ALICE, 'John Tenniel', 'illustrator'), (ALICE, 'Lewis Carroll', ''),
    (H('SWORD ART ONLINE', 'REKI KAWAHARA', 'Translation by Stephen Paul', 'Cover art by abec', 'Title: Sword art online / Reki Kawahara, abec ; translation, Stephen Paul.'), 'abec', 'illustrator'),
    (H('Names: Kawahara, Reki, author. | abec, 1985– illustrator. | Paul, Stephen, translator.'), 'abec', 'illustrator'),
    (H('Names: Kawahara, Reki, author. | abec, 1985– illustrator. | Paul, Stephen, translator.'), 'Stephen Paul', 'translator'),
    (H('Names: Kawahara, Reki, author. | abec, 1985– illustrator.'), 'Reki Kawahara', ''),
    (H('By J. K. Rowling', 'Illustrations copyright © 1998 by Mary GrandPré'), 'Mary Grandpré', 'illustrator'),
    (H('Aus dem amerikanischen Englisch von', 'Michaela Link'), 'Michaela Link', 'translator'), (H('Deutsch von Hans Wollschläger'), 'Hans Wollschläger', 'translator'),
    (H('Translated from the Dutch by Alice Tetley-Paul and Bob Second'), 'Bob Second', 'translator'),
    # he writes, too
    (H('Written and illustrated by Walter Moers'), 'Walter Moers', ''), (H('Text and illustrations by Shaun Tan'), 'Shaun Tan', ''), (H('A Novel', 'by Ken Liu', 'Translated by Ken Liu'), 'Ken Liu', ''),
    (H('DAWN', 'Elie Wiesel', 'Translated by Elie Wiesel'), 'Elie Wiesel', ''), (H('Carol One, author, Dora Two', 'Dora Two, co-author', 'Cover by Dora Two'), 'Dora Two', ''),
    # second review: an editor with a foreword, the writer behind 'translation of', a story of his in the book, co-authors in one line
    (H('Edited by George R. R. Martin and Gardner Dozois', 'Introduction by Gardner Dozois'), 'Gardner Dozois', ''), (H('Gardner Dozois, editor', 'Preface by Gardner Dozois'), 'Gardner Dozois', ''),
    (H('A translation of the novel by Victor Hugo'), 'Victor Hugo', ''), (H('Cover art based on the characters by Bob Kane'), 'Bob Kane', ''), (H('Introduction by Jane Doe', 'The Long Night by Jane Doe'), 'Jane Doe', ''),
    (H('A novel by Ilona North and Ken Liu', 'Translated by Ken Liu'), 'Ken Liu', ''), (H('THE ODYSSEY', 'HOMER', 'Translated by Emily Wilson', 'Maps by Emily Wilson'), 'Emily Wilson', 'translator'),
    (H('Cover design and typesetting by Jane Doe', 'Interior layout by Jane Doe'), 'Jane Doe', 'illustrator'),
    # nothing said, or of somebody else
    (H('Cover art by John Smith'), 'John', ''), (H('Illustrated by Jane Doe', 'Sarah A. Hoyt'), 'Sarah A. Hoyt', ''), (H('Larry Correia', 'Sarah A. Hoyt'), 'Sarah A. Hoyt', ''), ('', 'abec', ''), (None, 'abec', '')])
def test_deed(text, name, role): assert FC.deed1640(text, name) == role


def test_off():
    f = lambda names, folder, text, **k: FC.off1640(names, folder, text, **k)
    a = ['Lewis Carroll', 'Antonie Zimmermann']
    assert f(a, 'Lewis Carroll', ALICE) == ['Lewis Carroll'] and f(a[::-1], 'Lewis Carroll', ALICE) == ['Lewis Carroll']
    assert f(a, 'Antonie Zimmermann', ALICE) is None and f(a, 'Nobody Else', ALICE) is None and f(['Antonie Zimmermann'], 'Antonie Zimmermann', ALICE) is None  # the folder's author, a folder of somebody else, the only name
    assert f(a, 'Lewis Carroll', ALICE, hc=a) == a[:1] and f(a, 'Lewis Carroll', ALICE, hc=a[1:]) is None and f(a, 'Lewis Carroll', ALICE, kept=lambda n: True) is None and f(a, 'Lewis Carroll', ALICE, page=lambda r, n: 1) is None
    g = H('The Gruffalo', 'Julia Donaldson', 'Illustrated by Axel Scheffler'); b = ['Julia Donaldson', 'Axel Scheffler']
    for x in ('Juvenile Fiction', "Children's Books", 'Picture Books', 'Comics & Graphic Novels', 'Kinderbuch', 'Manga'): assert f(b, b[0], g, genres=[x]) is None
    assert f(b, b[0], g, genres=['Fantasy']) == [b[0]] and f(a, a[0], ALICE, genres=['Juvenile Fiction']) == [a[0]]  # a translator is no co-author of a children's book either


def test_handle():
    t = H('BOOK 1', 'A LITRPG ADVENTURE', 'D.E. SHERMAN', 'Copyright © 2025 by D.E. Sherman.'); n = ['D.E. Sherman', 'EmergencyComplaints']; f = FC.handle1641; m = [['D.E. Sherman']] * 2
    assert f(n, 'D. E. Sherman', m, t) == ['D.E. Sherman']
    assert f(n, 'D. E. Sherman', m[:1], t) is None and f(n, 'D. E. Sherman', [n, *m], t) is None and f(n, 'D. E. Sherman', [n, n], t) is None       # one volume is no custom; the owner keeps both where the library has both
    assert f(n, 'D. E. Sherman', m, None) is None and f(n, 'D. E. Sherman', m, H('a picture')) is None                                           # no text, no names = no answer
    assert f(n, 'D. E. Sherman', m, H('D.E. SHERMAN', 'Emergency Complaints')) is None                                                            # the book names him
    assert f(['Mike Caliban', 'Wolfe Locke'], 'Mike Caliban', [['Mike Caliban']] * 3, H('Mike Caliban')) is None                                  # a full name is a person
    assert f(['TheFirstDefier', 'JF Brink'], 'Thefirstdefier', [['TheFirstDefier']] * 3, H('TheFirstDefier')) is None                             # the web name is the folder's
    assert f(n, 'D. E. Sherman', [*m, ['Another Author']], t) is None
    assert f(n, 'D. E. Sherman', m, t, lambda x: x == 'EmergencyComplaints') is None   # he has other books here: a writer


def test_shelf_and_silence():
    K = E.person_key871; w = lambda r, n='Michael Whelan': [{'contribution': 'Author', 'author': {'name': 'Isaac Asimov'}}, {'contribution': r, 'author': {'name': n}}]
    assert FC.shelf_role1642('Michael Whelan', [w('Illustrator')] * 5, K) == 'illustrator' and FC.shelf_role1642('Michael Whelan', [w('Illustrator')] * 9 + [w('Author')], K) == 'illustrator'
    assert not FC.shelf_role1642('Michael Whelan', [w('Illustrator')] * 4, K) and not FC.shelf_role1642('Michael Whelan', [w('Illustrator')] * 8 + [w(None)], K) and not FC.shelf_role1642('Michael Whelan', [], K)
    for r in ('Contributor', 'Editor', 'Introduction', 'Adapter', 'Original Story'): assert not FC.shelf_role1642('Michael Whelan', [w(r)] * 13, K)   # real shelves: Jean Rabe, Margaret Weis (Contributor), John Joseph Adams (Editor)
    assert FC.shelf_role1642('Michael Whelan', [w('Cover Art'), w('Translation'), *[w('Cover Artist')] * 4], K) and not FC.shelf_role1642('Michael Whelan', [None, [], [{}], [None], [{'contribution': None, 'author': None}]], K)
    assert not FC.shelf_role1642('Michael Whelan', [w('Narrator')] * 9, K) and not FC.shelf_role1642('Todd McCaffrey', [w('Illustrator')] * 9, K)
    t = H('ALL THE WEYRS OF PERN', 'Anne McCaffrey', 'Del Rey')
    assert FC.silent1642(t, 'Anne McCaffrey', ['Michael Whelan']) and not FC.silent1642(H('a picture'), 'Anne McCaffrey', ['Michael Whelan']) and not FC.silent1642(t, 'Anne McCaffrey', ['Todd McCaffrey'])
    assert not FC.silent1642(H('Anne McCaffrey', 'Jacket: Whelan'), 'Anne McCaffrey', ['Michael Whelan'])


# ------------------------------------------------------------------------------------------------ the pass
L1, L2 = 'eb', 'ab'
def _it(i, t, au, ser, folder, old=False, genres=('Fantasy',)):
    return {'id': i, 'addedAt': 1 if old else int(time.time() * 1000), 'path': f'/data/ebooks/{folder}/{t}', 'media': {'ebookFormat': 'epub', 'tags': [], 'metadata': {'title': t, 'authorName': ', '.join(au), 'seriesName': ser, 'genres': list(genres)}}}


@pytest.fixture
def go(monkeypatch):
    for n, v in (('HC_CACHE', {}), ('HC_STATE', {}), ('HARDCOVER_ENABLED', True), ('LIBRARY_IDS', [L2]), ('journal_last', lambda *a: None)): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(E, 'load_opf871', lambda: None); monkeypatch.setattr(E, 'out1105', lambda k: False); asked = []
    def run(eb, text, au=(), hc=None, ids=(), shelf=()):
        monkeypatch.setitem(E._OPF871, 'd', {it['id']: {'a': [], 't': ''} for it in eb}); monkeypatch.setattr(E, 'file_opf871', lambda it: E._OPF871['d'][it['id']]); got = {}
        monkeypatch.setattr(E, 'epub_text889', lambda i: asked.append(i) or text); monkeypatch.setattr(E, 'shelf762', lambda k, v: [{'contributions': c} for c in shelf])
        E.credits_pass1640([(L1, i) for i in eb], [(L2, i) for i in au], hc or {}, set(ids), lambda it, k, up, src, what: got.update({it['id']: [a['name'] for a in up['authors']]}) or True); return got
    run.asked = asked; return run


def test_pass_translator(go):
    a = ['Lewis Carroll', 'Antonie Zimmermann']; it = lambda **k: _it('1', 'Alice im Wunderland', a, '', 'Lewis Carroll', **k)
    assert go([it()], ALICE) == {'1': ['Lewis Carroll']}
    go.asked.clear(); assert go([it(old=True)], ALICE) == {} and not go.asked                                    # the stock stays as it is and no file on a sleeping disk is opened
    assert go([it()], None) == {} and go([it()], ALICE, ids=['eb_1']) == {}                                     # the file or Hardcover did not answer: the next run
    assert go([it()], ALICE, hc={'eb_1': a}, ids=['eb_1']) == {'1': a[:1]} and go([it()], ALICE, hc={'eb_1': a[:1]}, ids=['eb_1']) == {'1': a[:1]}
    assert go([it()], ALICE, au=[_it('2', 'Alice im Wunderland', a, '', 'Lewis Carroll', old=True)]) == {}        # the audiobook has both: the owner's


def test_pass_illustrator_without_a_word(go):
    a = ['Michael Whelan', 'Anne McCaffrey']; t = H('ALL THE WEYRS OF PERN', 'Anne McCaffrey', 'Del Rey'); me = _it('1', 'All the Weyrs of Pern', a, 'Pern #11', 'Anne McCaffrey/Pern')
    v = [_it(str(i), f'Pern Volume {w}', a[1:], f'Pern #{i}', 'Anne McCaffrey/Pern', old=True) for i, w in ((2, 'Two'), (3, 'Three'))]; hc = dict(hc={'eb_1': a[1:]}, ids=['eb_1'])
    role = lambda r: [[{'contribution': r, 'author': {'name': 'Michael Whelan'}}]] * 6
    fresh = lambda: [_it('1', 'All the Weyrs of Pern', a, 'Pern #11', 'Anne McCaffrey/Pern'), *v]
    assert go(fresh(), t, shelf=role('Illustrator'), **hc) == {'1': ['Anne McCaffrey']}
    assert go(fresh(), t, shelf=role('Author'), **hc) == {} and go(fresh(), t, **hc) == {} and go(fresh(), t, shelf=role('Illustrator')) == {} and go(fresh()[:2], t, shelf=role('Illustrator'), **hc) == {}
    todd = [_it('8', 'Dragonsblood', ['Todd McCaffrey'], 'Pern #18', 'Anne McCaffrey/Pern', old=True)]; assert go([*fresh(), *todd], t, shelf=role('Illustrator'), **hc) == {'1': ['Anne McCaffrey']}   # a volume by somebody else alone
    assert go([*fresh()[:2], *todd], t, shelf=role('Illustrator'), **hc) == {}
    assert go([*fresh(), _it('9', 'The Art', a[:1], '', 'Michael Whelan', old=True)], t, shelf=role('Illustrator'), **hc) == {}   # he has a book of his own here


# ------------------------------------------------------------------------------------------------ series
def _row(k, t, ser, no, au, fresh=False, fs="R.A. Salvatore's War of the Spider Queen"):
    r = FR.row(k, t, [au], 'English', ser, f'R.A. Salvatore/{fs}/{no} - {t}', True, A, False, fresh); r['fresh'], r['omni'] = fresh, False; return r


def test_cut_name():
    f = FC.cut_name1643; Y = "R.A. Salvatore's War of the Spider Queen"
    assert f('War of the Spider', Y) and f('Dragon Riders', 'Dragon Riders of Pern') and f('The Book of the Long', 'Book of the Long Sun')
    assert not any(f(x, Y) for x in ('War of the Spider Queen', 'The War', 'War of the', 'Spider Queen', 'War', '')) and not f('Mistborn', 'Mistborn Era Two') and not f('Rogue Dungeon', 'Rogue Dungeon 2')
    N = "R.A. Salvatore's War of the Spider Queen"; o = [_row('1', 'Dissolution', [(N, '1')], '01', 'Richard Lee Byers'), _row('2', 'Insurrection', [(N, '2')], '02', 'Thomas M. Reid'), _row('3', 'Condemnation', [(N, '3')], '03', 'Richard Baker')]
    def go(x, *more, **k):
        r = [*o, *more, _row('5', 'Annihilation', x, '05', 'Philip Athans', **{'fresh': True, **k})]; return {a: b[0] for a, b in FP.more_series(r, FR.series_plan(r, Q.umbrella_series692, E.clean_series818)).items()}
    assert go([('War of the Spider', '5.0')]) == {'5': [(N, '5')]}
    assert go([('War of the Spider', '4')]) == {} and go([('War of the Spider', '5')], fresh=False) == {} and go([('The War', '5')]) == {}
    assert go([('War of the Spider', '5')], _row('7', 'Other', [('War of the Spider', '1')], '01', 'Philip Athans', fs='War of the Spider')) == {}       # a series of its own here
    assert go([('War of the Spider', '5')], _row('8', 'Extinction', [(N, '5')], '04', 'Lisa Smedman')) == {}                                          # the number is taken


def test_other_count(monkeypatch):
    monkeypatch.setattr(E, '_HELD1323', {'foundation': {'6': {('foundations edge', 'english')}}}); monkeypatch.setattr(E, '_EB_NAMES741', {}); monkeypatch.setattr(E, '_EB_AUTH858', {})
    f = lambda n, q, no='1', folder='Foundation', held=True: E.series_fix732('Prelude to Foundation', ['Isaac Asimov'], [(n, q)], {'asimov': {'Foundation': 6}}, {}, None, lang='english', folder=folder, folder_no=no)[0]
    assert f('Foundation (Publication Order)', '6') == [('Foundation', '')] and f('Foundation (Chronological Order)', '1') == [('Foundation', '1')]
    monkeypatch.setattr(E, '_HELD1323', {})
    assert f('Foundation (Publication Order)', '6') == [('Foundation', '')] and f('Foundation (Publication Order)', '6', None) == [('Foundation', '6')] and f('Foundation (Publication Order)', '6', '1', 'Asimov Collection') == [('Foundation', '6')]


def test_too_many(monkeypatch):
    z = lambda n: next((v for w, v in E.SIZE905.items() if n.lower().endswith(w)), 0); U, X = ({'name': 'The Unification War Trilogy', 'sequence': '2'}, {'name': 'The Expansion Wars Trilogy', 'sequence': '8'}); f = FC.too_many1645
    assert f([U, X], [U], z) == [U] and f([U, X], [U], z, lambda n, s: True) is None and f([U, dict(X, sequence='3')], [U], z) is None and f([U, dict(X, name='The Expansion Wars')], [U], z) is None
    assert f([U, dict(X, name='The Bartimaeus Trilogy', sequence='4')], [U], z) is None and f([U, dict(X, name='The Bartimaeus Trilogy', sequence='5')], [U], z) == [U]   # the fourth book of a trilogy is common
    assert f([X], [X], z) is None and f([X], [], z) is None and f([U, X], [dict(U, sequence=None)], z) is None and f([U, X], [U, X], z) is None and f([U, dict(X, sequence='1-3')], [U], z) is None
    b = lambda k, n, raw: {'key': k, 'num': n, 'added': time.time() if raw else 1.0}
    monkeypatch.setattr(FR, '_DONE', frozenset({'old'})); monkeypatch.setattr(FR, '_HIST', {'old': 1}); g = lambda *v: (monkeypatch.setattr(A, 'SERIES_BOOKS', {('l', 'x trilogy'): list(v)}), A.counts_so1645('l', 'me', 'X Trilogy', 3))[1]
    assert g(b('old', '7', False)) and not g(b('new', '7', True)) and not g(b('me', '8', False)) and not g(b('old', '3', False)) and not g()   # two volumes imported together do not prove each other's folder number


def test_number_of_this_run_is_not_the_files(monkeypatch, tmp_path):   # F1646
    import main_fields as MF
    monkeypatch.setattr(A, 'journal_last', lambda *a: None); monkeypatch.setattr(A, 'RUN_ISBN1646', {}); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'c.jsonl')); monkeypatch.setattr(A, 'PLANNED_FILE', str(tmp_path / 'p.jsonl'))
    assert MF.file_isbn1164(A, 'k')
    A.journal_change('i', 'k', 'Staked', 'isbn', None, '9780356504452', 'ebook_isbn_pub755'); A.journal_change('i', 'o', 'X', 'isbn', None, '9780356504452', 'ebook_opf731'); A.journal_change('i', 'p', 'X', 'title', None, 'Y', 'ebook_isbn_pub755')
    assert not MF.file_isbn1164(A, 'k') and MF.file_isbn1164(A, 'o') and MF.file_isbn1164(A, 'p')


def test_way_back1646(monkeypatch):   # the journal of 2026-12-25
    import main_fields as MF
    j = {('f', 'publisher'): {'source': MF.SRC_WRONG, 'old': 'Scribner', 'new': 'Hachette UK', 'ts': '2026-12-25T09:35:18+00:00'}, ('f', 'isbn'): {'source': 'ebook_isbn_pub755', 'old': None, 'new': '9781780222899', 'ts': '2026-12-25T09:34:24+00:00'},
         ('m', 'publisher'): {'source': MF.SRC_WRONG, 'old': "St. Martin's Publishing Group", 'new': 'Rebellion Publishing', 'ts': '2026-12-25T09:21:01+00:00'}, ('m', 'isbn'): {'source': 'ebook_opf731', 'old': None, 'new': '9781786185440', 'ts': '2026-12-20T19:11:10+00:00'},
         ('s', 'publisher'): {'source': MF.SRC_WRONG, 'old': 'Starscape', 'new': 'Scholastic Press', 'ts': '2026-12-24T10:25:29+00:00'}}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: j.get((k, f))); f = lambda k, p, i='9781780222899': MF.house_back1646(A, k, p, i, E.isbn13_755)
    assert f('f', 'Hachette UK') == 'Scribner' and not f('f', 'Orion') and not f('f', 'Hachette UK', '9780743267526') and not f('m', 'Rebellion Publishing', '9781786185440') and not f('s', 'Scholastic Press', '9780439925532') and not f('x', '')
    j['f', 'isbn']['ts'] = '2026-12-25T10:00:00+00:00'; assert not f('f', 'Hachette UK')   # the number came later: F1164 went by another one
    j['f', 'isbn']['ts'] = '2026-12-25T09:34:24+00:00'; j['f', 'publisher'] = {'source': MF.SRC_BACK1646, 'old': 'Hachette UK', 'new': 'Scribner', 'ts': '2026-12-25T15:00:00+00:00'}; assert not f('f', 'Scribner') and not MF.file_isbn1164(A, 'f')   # and F1164 stays quiet


def test_promise_to_the_reader():   # F1647
    f = lambda s: A.hc_sub_bad681(s, 'The Cardinal of the Kremlin', 'English')
    assert f('An electrifying Jack Ryan thriller that will have your heart racing') and f("A novel that’ll keep you up all night")
    assert not f('A Proven Program That Will Make You Rich') and not f('A Jack Ryan Novel') and not f('The Story of the Men Who Will Have Your Vote') and not f('The Story That Will Not Die')


def test_copyright_of_a_translation():   # F1648
    import year_imprint as YI
    f = lambda yr, y=2020, lang='english', writes='german', hc=(2018,), ey=(2018, 2018, 2019, 2020, 2020, 2020, 2022): YI.foreign1648(yr, (y, ''), lang, writes, hc, ey)
    assert f({'c': [2020]}) and f({'c': [2020], 'e': [2020]})
    assert not f({'c': [2020]}, writes='') and not f({'c': [2020]}, writes='english') and not f({'c': [2020]}, lang='') and not f({'c': [2020]}, hc=(2021,)) and not f({'c': [2020]}, ey=(2020, 2022)) and not f({'f': [2018], 'c': [2020]}, y=2018)
    assert not YI.foreign1648({'c': [2020]}, None, 'english', 'german', (2018,), (2018,)) and not YI.foreign1648(None, (2020, ''), 'english', 'german', (2018,), (2018,))
