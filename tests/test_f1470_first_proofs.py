"""F1470 - F1485 (2026-12-25, 293 fresh books of the raw-import bench): proofs a first run had in its hands; beside each rule the books it must leave alone."""
import os, re

import pytest

import abs_ratings as A
import abs_series as Q
import ebook_meta as E
import first_proofs as FP
import first_run as FR
import test_behaviour_r114 as B
import test_f1430_people as P30
import test_f859_series_number as S859
import test_f889_co_authors as C889

E.A = A; FR.A = A


# ------------------------------------------------------------------------------------------------ F1470
def _title(title, aud, series='The Hitchhiker Books'):
    calls = B.run_book(title, None, series, '1', B._product(f'B0F1470{B._N[0]:03d}', aud, None, [(series, '1')], author='Douglas Adams', narrator='Stephen Fry'), author='Douglas Adams', narrator='Stephen Fry')
    return next((u['title'] for _, u in calls if 'title' in u), title)


def test_article_kept():
    s = "Hitchhiker's Guide to the Galaxy"
    assert _title("The Hitchhiker's Guide to the Galaxy", "Hitchhiker's Guide to the Galaxy", s) == "The Hitchhiker's Guide to the Galaxy"
    assert _title('Nevermoor', 'Nevermoor: The Trials of Morrigan Crow', 'Nevermoor') != 'Nevermoor'  # the series' name alone still takes Audible's title


def test_audible_label_with_the_short_series_name():  # frisch3: 'Commander-in-Chief' became 'Commander in Chief: Jack Ryan, Book 11'
    F, S_ = A.audible_title_label_cut, [{'name': 'A Jack Ryan Novel (chronological order)'}]; t = 'Commander in Chief: Jack Ryan, Book 11'
    assert F(t, S_, 'Commander-in-Chief') == 'Commander in Chief' and F(t, [{'name': 'Other Saga'}], 'Commander-in-Chief') == t and F('Hell Mode: Volume 2', [{'name': 'Volume of Tales'}], 'Hell Mode') == 'Hell Mode: Volume 2'
    calls = B.run_book('Commander-in-Chief', None, S_[0]['name'], '16', B._product('B0F1470C11', 'Tom Clancy ' + t, None, [], author='Mark Greaney', narrator='Scott Brick'), author='Mark Greaney', narrator='Scott Brick')
    assert not [u['title'] for _, u in calls if 'Book 11' in str(u.get('title'))]


# ------------------------------------------------------------------------------------------------ F1471
W, Rd = {'Carlo Zen': 9, 'Carl Sagan': 5, 'Ann Druyan': 2}, {'Erin Rieman': 4, 'Doug Ramsdell': 3}
swap = lambda a, n, f, w=W, r=Rd: FP.swapped1471(a, n, f, lambda x: w.get(x, 0), lambda x: r.get(x, 0))


def test_swapped():
    assert swap(['Erin Rieman'], ['Carlo Zen'], 'Carlo Zen') == (['Carlo Zen'], ['Erin Rieman'])
    assert swap(['Erin Rieman'], ['Carlo Zen'], 'Carlo Zen', {}, {'Erin Rieman': 1}) and swap(['New Reader'], ['Carlo Zen'], 'Carlo Zen')  # one of the two is known


@pytest.mark.parametrize('a,n,f', [
    (['Carlo Zen'], ['Carlo Zen'], 'Carlo Zen'),  # reads his own book
    (['Carl Sagan'], ['Ann Druyan'], 'Ann Druyan'),  # an author of other books
    (['Carlo Zen', 'Ann Other'], ['Carlo Zen'], 'Carlo Zen'),
    (['Erin Rieman'], ['Carlo Zen', 'Bo Second'], 'Carlo Zen'),  # several readers
    (['Erin Rieman'], ['Doug Ramsdell'], 'Carlo Zen'),  # the folder says nothing about either
    (['C. Zen'], ['Carlo Zen'], 'Carlo Zen'), ([], ['Carlo Zen'], 'Carlo Zen'), (['Erin Rieman'], [], 'Carlo Zen')])
def test_not_swapped(a, n, f): assert swap(a, n, f) is None


def test_firm_and_author_who_reads():
    assert swap(['Harper Audio'], ['Carlo Zen'], 'Carlo Zen') is None  # a firm is no reader: people1430 puts the folder's author in, he stays the reader
    own = {'Carlo Zen': 2}; assert swap(['New Editor'], ['Carlo Zen'], 'Carlo Zen', r=own) is None  # Neil Gaiman reads his books: who the other one is, nobody knows
    assert swap(['Erin Rieman'], ['Carlo Zen'], 'Carlo Zen', r={**own, 'Erin Rieman': 1}) == (['Carlo Zen'], ['Erin Rieman'])


def test_swapped_needs_a_witness(): assert swap(['Bo New'], ['Cy New'], 'Cy New') is None  # both unknown here


def test_swapped_book_step(monkeypatch):
    monkeypatch.setattr(A, 'WROTE1471', {A.name_key('Aaron Allston'): 3}); monkeypatch.setattr(A, 'READ1471', {})
    b = lambda **k: P30.book(monkeypatch, ['Doug Ramsdell'], ['Aaron Allston'], P30.REL.replace(' {Doug Ramsdell}', ''), **k)
    up, asked = b(); assert up == {'authors': [{'name': 'Aaron Allston'}], 'narrators': ['Doug Ramsdell']} and ('hc', ('Aaron Allston',)) in asked
    assert b(tags=['lock_narrators'])[0].get('authors') is None and b(user={'authors': 1})[0] == {}  # half a swap is none


def test_swapped_books_are_no_witness(monkeypatch):  # two volumes of one pack, both swapped
    for n in ('WROTE1471', 'READ1471'): monkeypatch.setattr(A, n, {})
    it = lambda i, a, n: {'id': i, 'relPath': 'Carlo Zen/Tanya/01 - T', 'media': {'metadata': {'title': 'T', 'authorName': a, 'narratorName': n}}}
    for x in (it('1', 'Erin Rieman', 'Carlo Zen'), it('2', 'Erin Rieman', 'Carlo Zen')): A.note_listing_item('L1471', x)
    assert not A.WROTE1471 and not A.READ1471
    A.note_listing_item('L1471', it('3', 'Carlo Zen', 'Erin Rieman')); assert A.WROTE1471 == {A.name_key('Carlo Zen'): 1} and A.READ1471 == {A.name_key('Erin Rieman'): 1}


# ------------------------------------------------------------------------------------------------ titles
def test_series_and_its_kind():
    T = FP.series_title1474; N = [("Night's Dawn", '2')]
    assert T("The Night's Dawn Trilogy", N, 'The Neutronium Alchemist') == 'The Neutronium Alchemist'
    assert T("The Night's Dawn Trilogy", [("Night's Dawn", '1')], 'The Reality Dysfunction') is None and T("The Dragon's Blade Trilogy", [("The Dragon's Blade", '1-3')], 'The Reborn King') is None  # an omnibus
    assert T("The Night's Dawn Trilogy", N, "The Night's Dawn Trilogy") is None and T("The Night's Dawn Trilogy", N, "Night's Dawn, Book 2") is None and T('The Reality Dysfunction', N, 'The Neutronium Alchemist') is None
    assert T('Inheritance', [('The Inheritance Cycle', '4')], 'Inheritance') is None and T('MaddAddam', [('MaddAddam Trilogy', '3')], 'MaddAddam') is None


def test_own_number_behind_the_series():
    F = FP.own_no1475; s = [('Der Herr der Ringe', '1')]
    assert F('1. Die Gefährten', s, 'Die Gefährten') == 'Die Gefährten' and F('2 - Spell or High Water', [('Magic 2.0', '2')], 'Spell or High Water') == 'Spell or High Water'
    assert F('2. Die Gefährten', s, 'Die Gefährten') == '2. Die Gefährten' and F('1. Die Gefährten', s, 'Die zwei Türme') == '1. Die Gefährten'
    assert F('12 Miles Below', [('12 Miles Below', '12')], '12 Miles Below') == '12 Miles Below' and F('1984', [('X', '1')], '1984') == '1984'
    it = {'path': '/x/ebooks/J. R. R. Tolkien/Herr der Ringe/01 - Die Gefährten'}
    assert E.title_rules743('Der Herr Der Ringe. 1. Die Gefährten', [('Der Herr der Ringe', '1')], it, ('J. R. R. Tolkien', 'Die Gefährten'))[0] == 'Die Gefährten'


def test_article_of_folder_and_hardcover():
    F = FP.article1476; t = 'Plantagenets: The Warrior Kings Who Invented England'
    assert F(t, 'The Plantagenets', 'The Plantagenets: The Warrior Kings and Queens Who Made England') == ('The Plantagenets', 'The Warrior Kings Who Invented England')
    assert F(t, 'The Plantagenets', 'Plantagenets') is None and F(t, 'Plantagenets', 'The Plantagenets') is None and F(t, 'The Plantagenets', '') is None  # one witness is none
    assert F('Plantagenets', 'The Plantagenets', 'The Plantagenets') is None and F('Plantagenets: Book 2', 'The Plantagenets', 'The Plantagenets') is None


M = [('Nevermoor', 'The Trials of Morrigan Crow'), ('Wundersmith', 'The Calling of Morrigan Crow'), ('Hollowpox', 'The Hunt for Morrigan Crow')]
def test_formula_of_the_other_subtitles():
    F = FP.sister_sub1477; s = [('Nevermoor', '4')]
    assert F('Silverborn: The Mystery of Morrigan Crow', s, M) == ('Silverborn', 'The Mystery of Morrigan Crow')
    assert F('Silverborn: The Mystery of Morrigan Crow', s, M[:1]) is None and F('Silverborn: The Mystery of Morrigan Crow', s, [*M, ('Other: The End of Morrigan Crow', '')]) is None  # one volume; the titles carry it themselves
    assert F('Silverborn - The Mystery of Morrigan Crow', s, M) == ('Silverborn', 'The Mystery of Morrigan Crow') and F('Spider-Man and Morrigan Crow', s, M) is None  # the folder's title
    assert F('Khenal - Dungeon Life 01 - Dungeon Life; An Isekai LitRPG', [('Dungeon Life', '1')], [('A', 'An Isekai LitRPG'), ('B', 'An Isekai LitRPG')]) is None
    assert F('Nevermoor: The Trials of Morrigan Crow', s, M[1:]) is None  # in front stands the series' name
    assert F('Dune: House Atreides', [('Dune', '1')], [('A', 'House Harkonnen'), ('B', 'House Corrino')]) is None and F('Dooku: Jedi Lost', [('Star Wars', '')], M) is None
    P = 'A Progression Fantasy Epic'; s = [('Matabar', '3')]
    assert F(f'Matabar 3: {P}', s, [('Matabar', P), ('Matabar 2', P)]) == ('Matabar 3', P) and F(f'Matabar 3: {P}', s, [('Matabar', P)]) is None  # the same words on both


def test_e_book_titles(monkeypatch):
    mk = lambda i, t, sub, p, s='Nevermoor': (f'E', {'id': i, 'path': f'/x/ebooks/Jessica Townsend/Nevermoor/{p}', 'media': {'metadata': {'title': t, 'subtitle': sub, 'authorName': 'Jessica Townsend', 'seriesName': s}}})
    for n in ('_AUDIO_BY750',): monkeypatch.setattr(E, n, {})
    monkeypatch.setattr(A, 'TITLE_OWNERS', {}); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    L = [mk('1', *M[0], '01 - Nevermoor', 'Nevermoor #1'), mk('2', *M[1], '02 - Wundersmith', 'Nevermoor #2'), mk('3', *M[2], '03 - Hollowpox', 'Nevermoor #3'),
         mk('4', 'Silverborn: The Mystery of Morrigan Crow', '', '04 - Silverborn - The Mystery of Morrigan Crow', 'Nevermoor #4')]
    try:
        E.siblings1320(L); t = lambda **k: E.tail1320('E', L[3][1], 'Silverborn: The Mystery of Morrigan Crow', [('Nevermoor', '4')], **k)
        assert t() == {'title': 'Silverborn', 'subtitle': 'The Mystery of Morrigan Crow'} and t(sub='Mine') == {'title': 'Silverborn'} and t(hc={}) == {}  # a finished book keeps its title
    finally: E.siblings1320([])


def test_misspelt_series():
    F = FP.misspelt1478; assert F('Criptonomicón', 'Cryptonomicon', '1') and F('Criptonomicón', 'Cryptonomicon', '')
    assert not F('Criptonomicón', 'Cryptonomicon', '2') and not F('Dungeoneers', 'Dungeoneer', '1') and not F('Cryptonomicon', 'Cryptonomicon', '1') and not F('Dunes', 'Duned', '1')
    fix = lambda cnt, t='Cryptonomicon': E.series_fix732(t, ['Neal Stephenson'], [('Criptonomicón', '1')], {}, cnt)[0]
    assert not F('Awakener', 'Awakened', '1') and not F('Dragonworn', 'Dragonborn', '1')  # another word: the series' next volume is not here yet
    k = E.series_key732('Criptonomicón'); assert fix({k: 1}) == [] and fix({k: 2}) is None  # another volume here: a series


# ------------------------------------------------------------------------------------------------ series
def _r(k, t, a, s, p, **kw): return {**FR.row(k, t, a, 'English', s, '/x/ebooks/' + p, True, A), 'fresh': False, 'omni': False, **kw}
def _more(rows, facts=None, lists=None): return {k: v[0] for k, v in FP.more_series(rows, FR.series_plan(rows, Q.umbrella_series692, E.clean_series818), lambda k: (facts or {}).get(k) or {}, lists, Q.umbrella_series692).items()}


TB, D, S = 'Terry Brooks', 'High Druid of Shannara', 'Shannara'
SH = [_r('1', 'Jarka Ruus', [TB], [(S, '18'), (D, '1')], f'{TB}/{D}/01 - Jarka Ruus'), _r('2', 'Tanequil', [TB], [(S, '19'), (D, '2')], f'{TB}/{D}/02 - Tanequil')]
def test_folder_number():
    n = lambda s, **k: _more([*SH, _r('3', 'Straken', [TB], s, f'{TB}/{D}/03 - Straken', **{'fresh': True, **k})]).get('3')
    assert n([(S, '20')]) == [(S, '20'), (D, '3')] and n([(S, '20'), (D, '')]) == [(S, '20'), (D, '3')]
    assert n([(S, '20'), (D, '')], fresh=False) is None and n([(S, '20'), (D, '')], omni=True) is None and n([(S, '3')]) is None  # its own series has this number already ('Amplitude')


def test_folder_number_doubt():
    x = _r('3', 'Straken', [TB], [(S, '20'), (D, '')], f'{TB}/{D}/03 - Straken', fresh=True); bad = {**SH[1], 'ser': [(S, '19'), (D, '5')]}
    assert '3' not in _more([SH[0], bad, x]) and '3' not in _more([SH[0], x])  # a folder that counts otherwise; one volume alone
    assert '3' not in _more([*SH, x, _r('9', 'Another', [TB], [(D, '3')], f'{TB}/Another')])  # the number is taken
    assert '3' not in _more([*SH, x], {'3': {'sp': [D, 4]}})  # Hardcover counts this one otherwise


def test_two_books_with_one_folder_number():  # 'The Maid's War' (Kingfountain #0.5) in 'Muirwood and Mirrowen/03 - ...' beside 'Poisonwell', #3 there: series_plan takes both for one work
    JW, M_, KF = 'Jeff Wheeler', 'Muirwood and Mirrowen', 'Kingfountain'; m = lambda k, t, q, s=None, **kw: _r(k, t, [JW], s or [(M_, q)], f'{JW}/{M_}/0{q} - {t}', **kw)
    L = [m('e_1', 'Fireblood', '1'), m('e_2', 'Dryad-Born', '2')]; x = m('e_4', "The Maid's War", '3', [(KF, '0.5')], fresh=True)
    assert '3' in dict(_more([*L, x])['e_4']).values() and 'e_4' not in _more([*L, m('e_3', 'Poisonwell', '3'), x])
    assert 'e_4' not in _more([*L, m('e_3', 'Poisonwell', '3', [(KF, '9')]), x])  # its number is not known yet
    assert dict(_more([*L, {**m('a_3', 'The Maid’s War', '3', [(KF, '0.5'), (M_, '3')])}, x])['e_4'])[M_] == '3'  # the audiobook of the same book is no other one


def test_folder_number_of_two_volumes():  # 'Nova Terra: Titan and Greymane' is #1-2 of 'The Titan', in '01 - ...'
    SR, T_ = 'Seth Ring', 'The Titan'; m = lambda k, t, q, s=None, **kw: _r(k, t, [SR], s or [(T_, q)], f'{SR}/{T_}/0{q} - {t}', **kw)
    L = [m(f'a_{q}', t, q) for q, t in (('3', 'Kingbreaker'), ('4', 'Guardian'))]; x = m('a_1', 'Titan and Greymane', '1', [(T_, '')], fresh=True)
    assert 'a_1' not in _more([*L, x]) and _more([*L, m('a_2', 'Second', '2'), x])['a_1'] == [(T_, '1')]  # number 2 is missing in the folder / is there
    assert 'a_1' not in _more([*L, m('e_2', 'Greymane', '2'), x])  # the e-books have it alone
    assert _more([*L, m('a_1', 'Beginner', '1', [(T_, '')], fresh=True)])['a_1'] == [(T_, '1')]


def test_folder_number_beside_an_unnumbered_series():  # 'Amplitude' is 'Dimension Space' #3 and lies in 'Multiverse Space/03 - ...'
    DC, MV = 'Dean M. Cole', 'Multiverse Space'; L = [_r(str(i), t, [DC], [('Dimension Space', str(i + 3)), (MV, str(i))], f'{DC}/{MV}/0{i} - {t}') for i, t in ((1, 'Magnitude'), (2, 'Fortitude'))]
    assert '3' not in _more([*L, _r('3', 'Amplitude', [DC], [('Dimension Space', '')], f'{DC}/{MV}/03 - Amplitude', fresh=True)])


WQ, RW = 'War of the Spider Queen', "R.A. Salvatore's War of the Spider Queen"
def test_owner_in_front_of_the_series():
    F = f'R.A. Salvatore/{RW}/'; rows = [_r('1', 'Dissolution', ['Richard Lee Byers'], [(RW, '1')], F + '01 - Dissolution'), _r('3', 'Condemnation', ['Richard Baker'], [(RW, '3')], F + '03 - Condemnation')]
    x = lambda q='2', p='02', a='Thomas M. Reid': _r('2', 'Insurrection', [a], [(WQ, q)], F + p + ' - Insurrection')
    assert _more([*rows, x()])['2'] == [(RW, '2')] and '2' not in _more([*rows, x('4')]) and '2' not in _more([*rows, x('3', '03')]) and '2' not in _more([rows[0], x()])
    assert '2' not in _more([*rows, x(), _r('8', 'Other', ['Thomas M. Reid'], [(WQ, '8')], 'Thomas M. Reid/Other')])  # the name lives here


AM, H, U = 'Anne McCaffrey', 'Harper Hall of Pern', 'Pern'
def _pern(extra=()):
    rows = [_r(str(i), f'Pern Tale {chr(64 + i)}', [AM], [(U, str(i))], f'{AM}/Pern/{i:02d} - T{i}') for i in (1, 2, 5, 7, 8)] + [_r('h1', 'Dragonsong', [AM], [(H, '1'), (U, '3')], f'{AM}/Pern/03 - Dragonsong'), _r('h2', 'Dragonsinger', [AM], [(H, '2'), (U, '4')], f'{AM}/Pern/04 - Dragonsinger'),
            _r('h3', 'Dragondrums', [AM], [(H, '3')], f'{AM}/Dragondrums'), *extra]
    return rows, {**{str(i): {'sp': ['Dragonriders of Pern', i]} for i in (1, 2, 5, 7, 8)}, 'h1': {'sp': ['Dragonriders of Pern', 3]}, 'h2': {'sp': ['Dragonriders of Pern', 4]}, 'h3': {'sp': ['Dragonriders of Pern', 6]}}


def test_hardcovers_number_of_the_wider_series():
    rows, f = _pern(); assert _more(rows, f)['h3'] == [(H, '3'), (U, '6')]
    assert 'h3' not in _more(rows, {**f, '1': {'sp': ['Dragonriders of Pern', 9]}})  # Hardcover counts otherwise
    assert 'h3' not in _more(rows, {k: v for k, v in f.items() if k in ('1', '2', 'h3')}) and 'h3' not in _more(rows, {**f, 'h3': {'sp': [H, 3]}})  # too few volumes, no number of the wider one
    rows, f = _pern([_r('6', 'Taken', [AM], [(U, '6')], f'{AM}/Taken')]); assert 'h3' not in _more(rows, f)


GW, SS, SC = 'Gene Wolfe', 'The Book of the Short Sun', 'Solar Cycle'
def test_unnumbered_wider_series():
    L = [_r('2', "In Green's Jungles", [GW], [(SS, '2'), (SC, '')], f'{GW}/{SS}/02 - G'), _r('3', 'Return to the Whorl', [GW], [(SS, '3'), (SC, '')], f'{GW}/{SS}/03 - R'), _r('9', 'The Urth', [GW], [(SC, '')], f'{GW}/Urth')]
    x = _r('1', "On Blue's Waters", [GW], [(SS, '1')], f'{GW}/{SS}/01 - O'); f = {'1': {'id': 77}}; ask = []
    def lists(names): return lambda ids: (ask.append(ids), {77: ('T', [(n, None) for n in names])})[1]
    assert _more([*L, x], f, lists([SS, SC]))['1'] == [(SS, '1'), (SC, '')] and ask == [[77]]
    assert '1' not in _more([*L, x], f, lists([SS])) and '1' not in _more([*L, x], f) and '1' not in _more([*L, x], {}, lists([SS, SC]))  # 'The Frugal Wizard's Handbook' is no Cosmere book
    ask.clear(); _more([*L, {**x, 'fix': False}], f, lists([SC])); assert not ask  # a lock: nothing asked


def test_audiobook_series_task():
    rec = lambda i, t, s, n, added=0: {'id': i, 'lib': 'l', 'title': t, 'authors': [TB], 'language': 'English', 'series': [{'name': x, 'sequence': q} for x, q in s], 'path': f'{TB}/{D}/{n} - {t}', 'tags': set(), 'added': added}
    import time
    R = [rec('1', 'Jarka Ruus', [(S, '18'), (D, '1')], '01'), rec('2', 'Tanequil', [(S, '19'), (D, '2')], '02'), rec('3', 'Straken', [(S, '20')], '03', time.time() * 1000)]; out = []
    ctx = {'abs_update': lambda i, k, t, up, *a: out.append((i, [(x['name'], x['sequence']) for x in up['series']])) or True, 'dry_run': False, 'mod': A}
    Q.first_series1323(ctx, R); Q.fill_folder_series(ctx, R); assert out == [('3', [(S, '20'), (D, '3')])]
    out.clear(); Q.first_series1323(ctx, R); Q.fill_folder_series(ctx, R); assert not out


def test_e_book_series_pass(monkeypatch):  # 'Straken' in the bench: its state is written when the closing steps run - 'new', no longer 'raw'
    n = [('1', '01 - Jarka Ruus', 'Jarka Ruus', f'{S} #18, {D} #1'), ('2', '02 - Tanequil', 'Tanequil', f'{S} #19, {D} #2'), ('3', '03 - Straken', 'Straken', f'{S} #20, {D}')]; out = []
    its = {i: {'id': i, 'path': f'/x/ebooks/{TB}/{D}/{p}', 'media': {'tags': [], 'metadata': {'title': t, 'authorName': TB, 'seriesName': s, 'language': 'English'}}} for i, p, t, s in n}
    full = lambda i: {'media': {'tags': [], 'metadata': {'title': its[i]['media']['metadata']['title'], 'series': [{'name': a, 'sequence': b} for a, b in A.split_series_name(its[i]['media']['metadata']['seriesName'], None)]}}}
    for k, v in (('LIBRARY_IDS', ['a']), ('MANUAL_FIELDS', {}), ('OVERRIDES', {}), ('USER_DROPS', {}), ('HC_CACHE', {}), ('HARDCOVER_ENABLED', False), ('DRY_RUN', False), ('_JOURNAL_LAST', {'_': True}),
                 ('abs_update', lambda i, k, t, up, *a: out.append((i, [(x['name'], x['sequence']) for x in up['series']])) or True)): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(E, 'full', full); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(E, '_AUDIO_BY750', {})
    E.first_series_pass1323([('e', x) for x in its.values()], False, {}); assert not out
    E.first_series_pass1323([('e', x) for x in its.values()], False, {}, (), {'3'}); assert out == [('3', [(S, '20'), (D, '3')])]


def test_no_glued_name_without_the_series_list(monkeypatch):  # 'Esrahaddon' (#3) beside 'Riyria Universe, The Rise and Fall #1' / '#2'
    M_, R_, G_ = 'Michael J. Sullivan', 'The Rise and Fall', 'Riyria Universe'; out = []; mk = lambda i, t, s: {'id': i, 'path': f'/x/audiobooks/{M_}/{R_}/0{i} - {t}', 'media': {'tags': [], 'metadata': {'title': t, 'authorName': M_, 'seriesName': s, 'language': 'English'}}}
    its = {x['id']: x for x in (mk('1', 'Nolyn', f'{G_}, {R_} #1'), mk('2', 'Farilane', f'{G_}, {R_} #2'), mk('3', 'Esrahaddon', f'{R_} #3'))}; known = {G_.lower(), R_.lower()}
    for k, v in (('LIBRARY_IDS', ['a']), ('MANUAL_FIELDS', {}), ('OVERRIDES', {}), ('USER_DROPS', {}), ('HC_CACHE', {}), ('HARDCOVER_ENABLED', False), ('DRY_RUN', False), ('_JOURNAL_LAST', {'_': True}), ('abs_update', lambda i, k, t, up, *a: out.append([x['name'] for x in up['series']]) or True)): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(E, '_AUDIO_BY750', {}); monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': its[i]['media']['metadata']['title'], 'series': [{'name': a, 'sequence': b} for a, b in A.split_series_name(its[i]['media']['metadata']['seriesName'], known)]}}})
    for names in (None, known): monkeypatch.setattr(E, 'lib_series_names732', lambda l: names); E.first_series_pass1323([('a', x) for x in its.values()], False, {}); assert not [n for x in out for n in x if ', ' in n]


# ------------------------------------------------------------------------------------------------ F1479
def test_fixed_list_without_a_series(monkeypatch):
    P2, U_ = 'Star Wars: The High Republic Phase II', 'Star Wars'; k = next(t for t in ('Path of Deceit',) if Q.franchise_fixed693(t, ['Tessa Gratton'], 2022))
    its, out = S859._stock(monkeypatch, {'a': (k, '', [], []), 'lock': (k, '', [], ['lock_series']), 'o': (k, 'Other Saga', [('Other Saga', None)], [])}, {}); f0 = E.full
    for x in its: x['media']['metadata'].update(authorName='Tessa Gratton', publishedYear='2022')
    monkeypatch.setattr(E, 'full', lambda i: (lambda f: (f['media']['metadata'].update(authors=[{'name': 'Tessa Gratton'}], publishedYear='2022'), f)[1])(f0(i))); monkeypatch.setattr(A, 'USER_DROPS', {})
    E.fixed_series_pass860([('L', x) for x in its], False, {}); assert len(out) == 1 and out[0][0] == 'a' and out[0][1][0][0] == P2 and out[0][1][-1] == (U_, None)
    out.clear(); its[0]['media']['metadata']['authorName'] = 'Someone Else'; E.fixed_series_pass860([('L', its[0])], False, {}); assert not out
    its[0]['media']['metadata'].update(authorName='Tessa Gratton', publishedYear='1999'); E.fixed_series_pass860([('L', its[0])], False, {}); assert not out


# ------------------------------------------------------------------------------------------------ F1480
def test_co_author_proof():
    F = FP.co_proof1480; T = 'Neil deGrasse Tyson'
    assert F(T, 1, '', ()) and F(T, 0, '<p>In <i>Cosmic Queries</i>, Neil deGrasse Tyson and James Trefil answer</p>', {'Astrophysics'})
    assert not F(T, 0, 'Neil deGrasse Tyson answers', ()) and not F(T, 0, 'Tyson answers', {'Astrophysics'}) and not F(T, 0, '', {'Astrophysics'}) and not F('Pirateaba', 0, 'by Pirateaba', {'X'})
    assert not F('Tom Clancy', 0, "Jack Ryan returns in Tom Clancy's bestselling world", {'Red Winter'}) and not F('Tom Clancy', 0, 'in Tom Clancy’s world', {'Red Winter'})  # a brand


def test_co_author_of_another_deed():
    F = FP.co_proof1480; o = {'The Grace of Kings'}
    for d in ('The Hugo winner. Translated by Ken Liu.', 'With an introduction by Ken Liu', 'Read by the award-winning Ken Liu. Ken Liu lives in Boston.', 'Übersetzt von Ken Liu', 'For fans of Brandon Sanderson and Ken Liu', 'Mit einem Vorwort von Ken Liu'): assert not F('Ken Liu', 0, d, o), d
    assert F('Ken Liu', 0, 'Cixin Liu and Ken Liu tell a story', o) and F('Ken Liu', 1, 'Translated by Ken Liu', o)


def test_one_volume_of_the_series():
    R = lambda k, t, o, h: (k, t, o, h, [], [], {'rama'}, set()); C, G = 'Arthur C. Clarke', 'Gentry Lee'; p = lambda k, x, n: FP.co_proof1480(x, n, '', ())
    L = [R('3', 'The Garden of Rama', [C, G], []), R('2', 'Rama II', [C], [C, G])]; no = lambda *a: 0
    assert E.co_authors889(L, no, p) == {'2': [C, G]} and not E.co_authors889(L, no) and not E.co_authors889([L[0], R('1', 'Rendezvous with Rama', [C], [C])], no, p)  # only whom Hardcover names for this very book


def test_audiobook_without_an_e_book(monkeypatch, tmp_path):
    C, G = C889.C, C889.G; run, by, log = C889._stock(monkeypatch, tmp_path, [C], [C], [C, G]); a = by['2']; a['media']['metadata']['seriesName'] = 'Rama #4'
    b = {'id': '3', 'path': '/x/audiobooks/Arthur C. Clarke/Rama/03 - G', 'media': {'tags': [], 'metadata': {'title': 'The Garden of Rama', 'authorName': f'{C}, {G}', 'seriesName': 'Rama #3'}}}; got = []
    put = lambda it, k, up, src, what: got.append((k, [x['name'] for x in up['authors']])) or True
    go = lambda hc: (got.clear(), E.co_pass889([], [('a', a), ('a', b)], hc, put, False), list(got))[2]
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); assert go({}) == [] and go({'a_2': [C, G]}) == [('a_2', [C, G])] and not [x for x in log if x[0] == 'page']  # no Hardcover entry of its own: nothing
    a['media']['metadata']['authorName'] = C; a['media']['tags'] = ['lock_authors']; assert go({'a_2': [C, G]}) == []


# ------------------------------------------------------------------------------------------------ the new books of 2026-12-25
def test_heading_der_sprecher(monkeypatch):  # 'Tintenherz': the e-book had no text beside its audiobook's
    plot = 'In einer stürmischen Nacht taucht ein unheimlicher Gast bei Meggie und ihrem Vater Mo auf. Am nächsten Morgen reist Mo überstürzt mit Meggie zu ihrer Tante Elinor, die eine wertvolle Bibliothek besitzt. Dort macht Meggie eine Entdeckung.'
    who = '<p><b>Der Sprecher: </b> Der Schauspieler Rainer Strecker entführt seine Zuhörer in eine abenteuerliche Welt. Ulrich Maskes Musik, mal meditativ, mal hochdramatisch, bietet Stationen zum Reflektieren zwischen den Kapiteln. </p>'
    assert E.twin_paragraphs755(plot + ' ' + who) == plot and E.desc_choice755('', 'German', '', '', plot + ' ' + who)[0] == plot
    # as Audible really has it: the heading on its own line, the reader's name known (texts_pass940)
    real = who.replace('</b> ', '</b><br />'); assert '<br />' in real and E.twin_paragraphs755(plot + ' ' + real) == plot and E.twin_paragraphs755(f'<p>{plot}</p>{real}<p>{plot}</p>') == f'<p>{plot}</p><p>{plot}</p>'
    its = [('a', {'id': 'a1', 'path': '/x/audiobooks/Cornelia Funke/Tintenherz {Rainer Strecker}', 'media': {'metadata': {'title': 'Tintenherz', 'authorName': 'Cornelia Funke', 'narratorName': 'Rainer Strecker', 'language': 'German', 'description': plot + ' ' + real}}}),
           ('e', {'id': 'e1', 'path': '/x/ebooks/Cornelia Funke/Tintenherz', 'media': {'tags': [], 'metadata': {'title': 'Tintenherz', 'authorName': 'Cornelia Funke', 'language': 'German', 'description': ''}}})]; out = []
    for k, v in (('LIBRARY_IDS', ['a']), ('RESULTS', {'a_a1': {'status': 'ok'}}), ('MANUAL_FIELDS', {}), ('DRY_RUN', False), ('HC_CACHE', {}), ('undone_before', lambda *a: False), ('abs_update', lambda i, k, t, up, *a, **kw: out.append((i, up['description'])) or True)): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(E, 'full', lambda i: {x['id']: x for _, x in its}[i]); assert E.texts_pass940(its, {'e1': {'t': 1}}) == 1 and out[0][0] == 'e1' and plot in out[0][1] and 'Sprecher' not in out[0][1] and 'Strecker' not in out[0][1]
    assert not E.texts_pass940(its, {'e1': {'t': 1}})
    assert not E.RE_READER1483.match('Der Sprecher der Stadt schweigt: ' + plot) and E.RE_READER1483.match('About the narrator: Ann Other has read')


CF, TW = 'Cornelia Funke', 'Tintenwelt'
def test_translated_series():
    ink = [(f'e{i}', t, [CF], [('Inkheart', str(i))]) for i, t in enumerate(('Inkheart', 'Inkspell', 'Inkdeath'), 1)]; de = [('d1', 'Tintenherz', [CF], [(TW, '1')]), ('d2', 'Tintenblut', [CF], []), ('d3', 'Tintentod', [CF], [])]
    la = {**{k: 'english' for k, *_ in ink}, **{k: 'german' for k, *_ in de}}; ok = lambda k: True
    hc = {'d2': ('Inkspell', 'Tintenwelt #2'), 'd3': ('Inkdeath', 'Tintenwelt #3')}; plan = lambda h, b=(*ink, *de), e=ok, al=None: E.missing_plan865(h, list(b), al, la, e)
    assert plan(hc) == {'d2': (TW, '2'), 'd3': (TW, '3')} and plan(hc, e=lambda k: False) == {}  # no edition called like ours: another book
    en = {'d2': ('Inkspell', 'Inkheart #2'), 'd3': ('Inkdeath', 'Inkheart #3')}
    al = E.alias1386([(*b, la[b[0]]) for b in (*ink, *de) if b[3]], {'d1': ['inkheart', 1.0], 'e1': ['inkheart', 1.0], 'e2': ['inkheart', 2.0]})
    assert plan(en, al=al) == {'d2': (TW, '2'), 'd3': (TW, '3')} and plan(en) == {}  # never the original's name
    assert plan(en, b=(*ink, *de[1:]), al=E.alias1386([(*b, la[b[0]]) for b in ink], {'e1': ['inkheart', 1.0]})) == {}  # no German volume here
    assert plan(hc, b=(*ink, *de, ('d9', 'Anderes', [CF], [(TW, '2')])))['d2'] == (TW, None)  # the number is taken


def test_translation_in_two_volumes(monkeypatch):  # 'To Green Angel Tower' #3 = 'Die Nornenkönigin' #3 and 'Der Engelsturm' #4
    TW_, G_ = 'Tad Williams', 'Das Geheimnis der Großen Schwerter'; b = [('d1', 'Der Drachenbeinthron', [TW_], [(G_, '1')]), ('d4', 'Der Engelsturm', [TW_], [])]; la = {'d1': 'german', 'd4': 'german'}
    al = E.alias1386([(*b[0], 'german')], {'d1': ['memory, sorrow, and thorn', 1.0]}); hc = {'d4': ('To Green Angel Tower', 'memory, sorrow, and thorn #3')}
    assert E.missing_plan865(hc, b, al, la, lambda k: 'split') == {'d4': (G_, None)}
    ed = lambda *t: monkeypatch.setattr(E, 'answer_get855', lambda k: {'editions': [{'title': x, 'language': {'language': 'German'}} for x in t]})
    monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 5}}); e = lambda t: E.edition1484('k', t, 'german')
    ed('Der Engelsturm', 'Die Nornenkönigin'); assert e('Der Engelsturm') == 'split'
    ed('Die Furcht des Weisen 1', 'Die Furcht des Weisen 2'); assert e('Die Furcht des Weisen 2') == 'split'
    ed('Tintentod', 'Tintentod: Tintenwelt 3', 'Tintenwelt 3. Tintentod'); assert e('Tintentod') is True
    ed("Die 13 1/2 Leben des Käpt'n Blaubär", "Die 13½ Leben des Käpt'n Blaubär"); assert e("Die 13½ Leben des Käpt'n Blaubär") is True


def test_split_translation_with_a_word_in_common(monkeypatch):  # 'A Game of Thrones' = 'Die Herren von Winterfell' #1 and 'Das Erbe von Winterfell' #2
    ed = lambda *t: monkeypatch.setattr(E, 'answer_get855', lambda k: {'editions': [{'title': x, 'language': {'language': 'German'}} for x in t]}); monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 5}}); e = lambda t: E.edition1484('k', t, 'german')
    ed('Die Herren von Winterfell', 'Das Erbe von Winterfell'); assert e('Das Erbe von Winterfell') == 'split'
    ed('Der dunkle Turm: Schwarz', 'Schwarz', 'Schwarz. Roman'); assert e('Schwarz') is True
    ed('Der Schatz im Silbersee', 'Der Schatz im Silber-See'); assert e('Der Schatz im Silbersee') is True


def test_translation_counted_differently(monkeypatch):
    """'Der Thron der Sieben Königreiche' = 'A Clash of Kings' #2, in German #3: the folder says so, or another volume here that stands with another number than at Hardcover."""
    M_, G_ = 'George R. R. Martin', 'Das Lied von Eis und Feuer'; out = {}; mk = lambda i, t, s, d: ('g', {'id': i, 'path': f'/x/ebooks/{M_}/{G_}/{d}', 'media': {'tags': [], 'metadata': {'title': t, 'authorName': M_, 'seriesName': s, 'language': 'German'}}})
    for k, v in (('LIBRARY_IDS', []), ('MANUAL_FIELDS', {}), ('OVERRIDES', {}), ('RESULTS', {})): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: {G_.lower()}); monkeypatch.setattr(E, 'own_names869', lambda l, s: s); monkeypatch.setattr(E, 'give_series883', lambda k, it, ser, *a: out.update({k: ser}) or True)
    monkeypatch.setattr(E, 'answer_get855', lambda k: {'editions': [{'title': 'Der Thron der Sieben Königreiche', 'language': {'language': 'German'}}]}); hc = {'g_3': ('A Clash of Kings', f'{G_} #2')}
    def run(d, sp1=1.0):
        out.clear(); monkeypatch.setattr(A, 'HC_CACHE', {'g_3': {'id': 5}, 'g_1': {'sp': [G_.lower(), sp1]}}); E.missing_series865(hc, [mk('1', 'Die Herren von Winterfell', f'{G_} #1', '01 - Die Herren von Winterfell'), mk('3', 'Der Thron der Sieben Königreiche', '', d)], [], False, {}); return out.get('g_3')
    assert run('Der Thron der Sieben Königreiche') == [(G_, '2')] == run('02 - Der Thron der Sieben Königreiche')
    monkeypatch.setattr(E, 'edition1484', lambda *a: 'split'); assert run('02 - Der Thron der Sieben Königreiche') == [(G_, '2')] and run('Der Thron der Sieben Königreiche') == [(G_, None)]; monkeypatch.setattr(E, 'edition1484', lambda *a: True)  # a new translation beside the old one
    assert run('03 - Der Thron der Sieben Königreiche') == [(G_, None)] and run('Der Thron der Sieben Königreiche', 4.0) == [(G_, None)]


def test_series_name_of_the_other_language():  # the same title at Hardcover: the language counts all the same
    MS, G_, TW_ = 'Memory, Sorrow & Thorn', 'Das Geheimnis der Großen Schwerter', 'Tad Williams'; en = ('e1', 'The Dragonbone Chair', [TW_], [(MS, '1')]); de = ('d2', 'Der Abschiedsstein', [TW_], []); hc = {'d2': ('Der Abschiedsstein', 'memory, sorrow, and thorn #2')}
    la = {'e1': 'english', 'd2': 'german', 'd1': 'german'}; assert E.missing_plan865(hc, [en, de], None, la) == {} and E.missing_plan865(hc, [en, de], None, {})['d2'][0] == MS
    d1 = ('d1', 'Der Drachenbeinthron', [TW_], [(G_, '1')]); al = E.alias1386([(*d1, 'german'), (*en, 'english')], {'d1': ['memory, sorrow, and thorn', 1.0], 'e1': ['memory, sorrow, and thorn', 1.0]})
    assert E.missing_plan865(hc, [en, d1, de], al, la) == {'d2': (G_, '2')}
    ink = [('i1', 'Inkheart', [CF], [('Inkheart', '1')]), ('i2', 'Inkspell', [CF], []), ('t1', 'Tintenherz', [CF], [(TW, '1')])]  # since the German one is here
    assert E.missing_plan865({'i2': ('Inkspell', 'Tintenwelt #2')}, ink, None, {'i1': 'english', 'i2': 'english', 't1': 'german'}) == {}


def test_edition_of_ours(monkeypatch):
    ed = {'editions': [{'title': 'Tintenblut', 'language': {'language': 'German'}}, {'title': 'Inkspell', 'language': {'language': 'English'}}]}
    monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 304641}, 'n': {}}); monkeypatch.setattr(E, 'answer_get855', lambda k: ed if k.endswith(':304641') else None)
    assert E.edition1484('k', 'Tintenblut', 'german') and not E.edition1484('k', 'Tintenblut', 'english') and not E.edition1484('k', 'Tintentod', 'german') and not E.edition1484('n', 'Tintenblut', 'german')


RB = [('Rebuild the World', '2')]
def test_another_name_behind_the_series():
    F = FP.other_name1485; T = 'Rebuild the World: Alaska'
    assert F(['Rebuild the World: Maine'], T, RB) and F(['Rebuild the World: Michigan: Post-Apocalyptic City-Building GameLit Book 3'], T, RB)
    assert not F(['Rebuild the World: Alaska'], T, RB) and not F(['Rebuild the World: Maine'], T, []) and not F(['Rebuild the World: Maine'], T, RB, ['Rebuild the World: Maine'])
    assert not F(['Rebuild the World: Book 2'], T, RB) and not F(['Rebuild the World: A GameLit Adventure'], T, RB) and not F(['Rebuild the World: Maine'], 'Rebuild the World', RB)
    assert not F(['Rebuild the World: Defence'], 'Rebuild the World: Defense', RB) and not F(['Rebuild the World: Star Fall'], 'Rebuild the World: Starfall', RB)
    assert not F(['Star Wars: Into the Light'], 'Star Wars: The High Republic: Into the Light', [('Star Wars', '')]) and not F(['Dark Lord: The Rise of Darth Vader'], 'Dark Lord: Star Wars Legends', [('The Dark Lord Trilogy', '3')])
    assert not F(['Star Wars: The Last Jedi: Cobalt Squadron'], 'Star Wars: Cobalt Squadron', [('Star Wars: The Last Jedi', '4'), ('Star Wars', '')])


def test_hardcover_hit_refused_at_once():
    b = {'id': 2083947, 'title': 'Rebuild the World: Alaska', 'author_names': ['Justin Marks'], 'contributions': [{'author': {'name': 'Justin Marks'}, 'contribution': None}]}
    f = lambda t: A.hc_acceptable([t], ['Justin Marks'], b, 0.85, RB, pure=True)
    assert f('Rebuild the World: Maine') == (False, 0, 'another name behind the same series name') and f('Rebuild the World: Alaska')[0]


def test_same_number_or_edition_is_no_other_name():  # 'Percy Jackson: Diebe im Olymp' = 'Percy Jackson: The Lightning Thief': the same number, or the edition asked for by its ISBN has our title
    P = [('Percy Jackson', '1')]; b = {'id': 1, 'title': 'Percy Jackson: The Lightning Thief', 'author_names': ['Rick Riordan'], 'contributions': [{'author': {'name': 'Rick Riordan'}, 'contribution': None}]}; f = lambda b, *e: A.hc_acceptable(['Percy Jackson: Diebe im Olymp'], ['Rick Riordan'], b, 0.6, P, e)
    no = 'another name behind the same series name'; assert f(b)[2] == no and f(b, 'Percy Jackson: Diebe im Olymp')[0]
    assert f({**b, 'featured_series': {'position': 1, 'series': {'name': 'Percy Jackson'}}})[2] != no and f({**b, 'featured_series': {'position': 2, 'series': {'name': 'Percy Jackson'}}})[2] == no


def test_teller_of_the_novel():
    plot = 'In einer stürmischen Nacht taucht ein unheimlicher Gast bei Meggie und ihrem Vater Mo auf. Am nächsten Morgen reist Mo überstürzt mit Meggie zu ihrer Tante Elinor, die eine wertvolle Bibliothek besitzt.'
    t = f'<p>{plot}</p><p>Der Erzähler: ein alter Mann, der alles gesehen hat.</p>'; assert E.twin_paragraphs755(t) == t
    assert E.twin_paragraphs755(f'<p>{plot}</p><p>Der Erzähler: Rainer Strecker liest dieses Hörbuch.</p>') == f'<p>{plot}</p>'


def test_one_form_for_all_volumes(monkeypatch):  # 'Maine' beside 'Alaska' and 'Michigan', which had lost the series' name two hours before; the second pass writes nothing
    J = 'Justin Marks'; its = {i: {'id': i, 'path': f'/x/ebooks/{J}/Rebuild the World/0{i} - T', 'media': {'tags': [], 'metadata': {'title': t, 'subtitle': '', 'authorName': J, 'seriesName': f'Rebuild the World #{i}', 'language': 'English'}}} for i, t in
        (('1', 'Rebuild the World: Alaska'), ('2', 'Rebuild the World: Maine'), ('3', 'Rebuild the World: Michigan'))}; out = []
    for k, v in (('LIBRARY_IDS', ['a']), ('MANUAL_FIELDS', {}), ('RESULTS', {}), ('DRY_RUN', False), ('abs_update', lambda i, k, t, up, *a, **kw: out.append((i, up['title'])) or True)): monkeypatch.setattr(A, k, v)
    monkeypatch.setattr(E, 'full', lambda i: its[i]); monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); go = lambda: E.own_titles852([('e', x) for x in its.values()], {}, False)
    go(); assert out == [('1', 'Alaska'), ('2', 'Maine'), ('3', 'Michigan')]
    out.clear(); go(); assert not out
    its['2']['media']['metadata']['title'] = 'Rebuild the World: Maine'; go(); assert out == [('2', 'Maine')]


def test_shipped():
    d = os.path.join(os.path.dirname(__file__), '..')
    for f in ('Dockerfile', '.github/workflows/docker.yml'): assert re.search(r'(?<!\S)first_proofs\.py(?!\S)', open(os.path.join(d, f)).read())
