"""F2020 - F2039 (2026-12-25, the control set of round 1 and 190 harder foreign books): each rule with its real example and the books it must leave alone."""
from collections import Counter
import abs_ratings as A, abs_series as Q, ebook_meta as E, first_proofs as FP, first_run as FR

E.A = A; FR.A = A


def ser(*x): return [{'name': n, 'sequence': q} for n, q in x]


def test_f2020_a_label_behind_the_title():
    f = Q.label_tail2020
    assert f("Harry Potter and the Sorcerer's Stone, Book 1", ser(('Wizarding World Collection', '1'))) == "Harry Potter and the Sorcerer's Stone"
    assert Q.own_title810("Harry Potter and the Sorcerer's Stone, Book 1", ser(('Harry Potter', '1'))) == "Harry Potter and the Sorcerer's Stone"
    assert f('Threshing Day – Flammengeküsst (Flammengeküsst-Reihe)', []) == 'Threshing Day – Flammengeküsst'
    for t, s in (("A Soldier's Life, Book 2", ("A Soldier's Life", '2')), ('The Cardsmith, Book 1', ("Irwin's Journey: The Cardsmith", '1')), ('Pendulum of Fate, Part 1', ('Painting the Mists', '14')), ('Ishura, Vol. 3', ('Ishura', '3')),
                 ("Harry Potter and the Sorcerer's Stone, Book 1", ('Wizarding World Collection', '4')), ('Body Refinement in a Beast Tamer’s World, Book 2', ('Body Refinement in a Beast Tamer’s World', '2')), ('Eragon (The Saga)', ('Eragon', '1')),
                 ('The Dark Tower (A Short Story Series)', ('X', '1'))): assert f(t, ser(s)) is None, t


def test_f2021_german_article_behind_a_preposition():
    assert FR.german1392('Reise in die Finsternis') and FR.german1392('Blick auf den Tod')
    for t in ('Live and Let Die', 'Born to Die', 'Lions in the Den', 'Do or Die'): assert not FR.german1392(t), t


def fix(series, title, folder='', no=None, idx=None, counts=None): return E.series_fix732(title, ['Audrey Grey'], series, idx or {}, counts or {}, None, (), False, 'english', folder, no)[0]


def test_f2022_a_volume_with_a_name_is_no_single_novel():
    assert fix([('Evermore Academy', '1')], 'Evermore Academy: Winter', 'Evermore Academy', '1') is None
    assert fix([('Evermore Academy', '')], 'Evermore Academy: Winter', 'Evermore Academy', None) == []
    for t in ('Queen of Faces', 'Queen of Faces: A Novel', 'Queen of Faces: A Brief History of Humankind'): assert fix([('Queen of Faces', '1')], t, 'Queen of Faces', '1') == [], t


def test_f2023_the_edition_is_no_part_of_a_series_name():
    assert fix([('Drachenbrut-Trilogie (Dracwyn Teil 1) [German Edition]', '1-3')], 'Die Drachenbrut-Trilogie: Die Komplette Serie') == [('Drachenbrut-Trilogie (Dracwyn Teil 1)', '1-3')]


def test_f2025_words_that_name_no_language():
    f = FP.any_language2025
    assert f('Drachenhaut', ['Rena Engel']) and f('Schwarzlicht', ['Vera Teltz']) and not f('Drachenhaut', []) and not f('Behind the Mask', ['X Y']) and not f('Fear Not', ['X Y']) and not f('It', ['X Y'])


def test_f2024_the_role_in_the_file_counts():
    k = A.name_key; f = FP.file_roles2024
    assert f(['Agatha Christie', 'Maria Meinert — Translator'], ['Agatha Christie', 'Maria Meinert'], ['Agatha Christie', 'Maria Meinert'], k) == (['Agatha Christie'], ['Agatha Christie'])
    for a, b in ((['Gardner Dozois - editor', 'George R. R. Martin - editor/author'], ['Gardner Dozois', 'George R. R. Martin']), (['A B - translator'], ['A B']), (['Ann Lee', 'Bo Ek'], ['Ann Lee', 'Bo Ek'])): assert f(a, b, b, k) == (b, b)
    assert f(['Ann Lee', 'Bo Ek - translator'], ['Ann Lee', 'Bo Ek'], ['Ann Lee'], k)[1] == ['Ann Lee']


PERN = [(f'A{i}', str(i), f'Volume {i}') for i in (1, 2, 5, 7, 20, 22)]
AUD_P = [{'name': 'Dragonriders of Pern (New Series)', 'part': '22', 'asin': 'N'}, {'name': 'Pern Novels [chronological order]', 'part': '8', 'asin': 'C'}, {'name': 'Pern Novels [publication order]', 'part': '21', 'asin': 'P'}]
LISTS = {'N': [('A20', '21', ''), ('A22', '23', '')], 'C': [(a, str(30 - int(n)), t) for a, n, t in PERN], 'P': PERN}


def test_f2026_the_library_s_name_for_a_series_of_audible():
    f = lambda aud=AUD_P, mine=ser(('Dragonriders of Pern (New Series)', '22')), lib=PERN, names=('pern',), title='Dragongirl': FP.library_count2026(aud, mine, {'Pern': lib}, set(names), LISTS.get, title)
    r = f(); assert r[0] == [{'name': 'Pern', 'part': '21'}] and r[1] == []
    assert f(lib=PERN[:2]) is None and f(aud=AUD_P[:2]) is None and f(names=('pern', 'pern novels [publication order]')) is None
    assert f(lib=PERN + [('X', '21', 'Another Book')]) is None and f(mine=ser(('Pern', '21'))) is None
    assert f(lib=[(a, str(int(n) + 1), t) for a, n, t in PERN]) is None


def test_f2020_more_labels():
    f = Q.label_tail2020
    assert f('Rebel Heir: Book One', ser(('Rush', '1')), ['Rebel Heir']) == 'Rebel Heir' and f('Rebel Heir: Book One', ser(('Rush', '1'))) is None
    for t, s in (('Changes: The Dresden Files, Book 12', ('The Dresden Files', '12')), ('The Convoluted Universe: Book One', ('The Convoluted Universe', '1')), ('Tagebücher 1920-1922, Band 1', ('Tagebücher', '1'))): assert f(t, ser(s)) is None, t
    assert f('Rebel Heir: Book One', ser(('Rush', '2')), ['Rebel Heir']) is None


def test_f2027_the_letters_of_the_same_recording(monkeypatch):
    monkeypatch.setattr(A, '_narr_lib_n', lambda n: 1)
    assert A.narr_list_fix(['Jurgen Fritsche'], ['Jürgen Fritsche'], ['X'], same_rec=True)[0] == ['Jürgen Fritsche']
    assert A.narr_list_fix(['Jurgen Fritsche'], ['Jürgen Fritsche'], ['X'])[0] == ['Jurgen Fritsche']
    monkeypatch.setattr(A, '_narr_lib_n', lambda n: 5); assert A.narr_list_fix(['Ramon de Ocampo'], ['Ramón de Ocampo'], ['X'], same_rec=True)[0] == ['Ramon de Ocampo']


def test_f2028_words_behind_a_number():
    assert A.seq_fmt653('1, Dramatized Adaptation, Part 1') == '1' and A.seq_fmt653('2, Dramatized Adaptation') == '2' and A.seq_fmt653('Part 1') is None and A.seq_fmt653('Book 1, Part 1') == '1' and A.seq_fmt653('Book 1') is None
    assert A.split_series_name('Lightbringer Saga #1, Dramatized Adaptation, Part 1') == [('Lightbringer Saga', '1, Dramatized Adaptation, Part 1')]
    assert A.split_series_name('Memory, Sorrow & Thorn #3, Das Geheimnis der Großen Schwerter #3') == [('Memory, Sorrow & Thorn', '3'), ('Das Geheimnis der Großen Schwerter', '3')]


def test_f2029_the_number_in_front():
    f = Q.label_tail2020
    assert f('13. Der Fluch der Küstentrophy', ser(('Maisie, Mord und Meer', '13'))) == 'Der Fluch der Küstentrophy'
    for t, q in (('13. Der Fluch der Küstentrophy', '12'), ('1. Mose', '1'), ('24 Stunden', '24')): assert f(t, ser(('X', q))) is None, t
    assert f('Die Regeln des Königs: Die komplette Ritus Trilogie (Die Ritus Trilogie)', []) == 'Die Regeln des Königs: Die komplette Ritus Trilogie'


def test_f2030_title_and_folder_name_the_same_volume():
    f = lambda t, fo, no, s=(('Madsen Universe', '9'),), held=lambda n: 0: FP.label_series2030(t, fo, no, list(s), E.series_key732, held)
    assert f('Ella 14 - Ella und das Abenteuer im Wald', 'Ella', '14') == [('Ella', '14')]
    assert f('Breathless Magic (Star-Crossed Book 6.5)', 'Star-Crossed', '6.5', ()) == [('Star-Crossed', '6.5')]
    assert f('Always a Bridesmaid: Getting Hitched in Dixie Series, Book 2', 'Getting Hitched in Dixie', '2') == [('Getting Hitched in Dixie', '2')]
    assert f("I'm the Evil Lord of an Intergalactic Empire!, Vol. 7", "I'm the Evil Lord of an Intergalactic Empire!", '7', ()) == [("I'm the Evil Lord of an Intergalactic Empire!", '7')]
    assert f('Apocalypse Defying (World End Book 2)', 'World End', '2', held=lambda n: 3) == [('Madsen Universe', '9'), ('World End', '2')]
    for t, fo, no in (('Ella 14 - Ella im Wald', 'Ella', '13'), ('Ella und das Abenteuer', 'Ella', '14'), ('Apocalypse Defying', 'World End', '2'), ('World End 2.5', 'World End', '2'), ('World End 21', 'World End', '2'), ('X', 'Foo', None)): assert f(t, fo, no) is None, t
    assert f('Apocalypse Defying (World End Book 2)', 'World End', '2', (('World End', '3'),)) is None


def test_f2031_series_behind_the_folder_s_name():
    import importlib.util, os
    sp = importlib.util.spec_from_file_location('t186', os.path.join(os.path.dirname(A.__file__), 'tests', 'test_f186x_first_import.py')); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
    r = T.book('x', 'Nightlord: Penumbra', 'Garon Whited', [('Whited Universe', '15')], 'Garon Whited/Nightlord Series/08 - Nightlord: Penumbra', ('Nightlord', 8.0), True)
    assert T.series([r]) == {'eb_x': [('Nightlord', '8')]}


def test_f2026_the_import_itself_is_no_library_series(monkeypatch):
    b = lambda k, s, q, a='Anne McCaffrey': {'key': k, 'name': s, 'num': q, 'asin': 'A' + q, 'title': k, 'author_name': a}
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('l', 'pern'): [b(f'v{i}', 'Pern', str(i)) for i in range(1, 5)], ('l', 'dragonriders of pern (new series)'): [b('new', 'Dragonriders of Pern (New Series)', '22')], ('m', 'x'): [b('y', 'X', '1')]})
    assert A.other_series2026('l', 'new') == {'pern'} and set(A.author_library2026('l', 'new', ['Anne McCaffrey'])) == {'Pern', 'Dragonriders of Pern (New Series)'}
    assert set(A.author_library2026('l', 'new', ['Gigi McCaffrey'], ['Pern Novels [publication order]'])) == {'Pern'} and not A.author_library2026('l', 'new', ['Gigi Other'], ['Pernod Novels'])
    r = FP.library_count2026([{'name': 'Dragonriders of Pern (New Series)', 'part': '22', 'asin': 'N'}, {'name': 'Pern Novels', 'part': '21', 'asin': 'P'}], ser(('Dragonriders of Pern (New Series)', '22')),
                             A.author_library2026('l', 'new', ['Anne McCaffrey']), A.other_series2026('l', 'new'), {'P': [(f'A{i}', str(i), '') for i in range(1, 5)], 'N': [('A2', '20', ''), ('A3', '21', '')]}.get, 'Dragongirl')
    assert r[0] == [{'name': 'Pern', 'part': '21'}] and r[1] == []


# ---- second review 2026-12-25
def test_review_a_label_only_for_the_first_volume():
    f = Q.label_tail2020
    assert f('Lord of the White Hell: Book One', ser(('The Cadeleonian Series', '1')), ['Lord of the White Hell']) == 'Lord of the White Hell'
    assert f('Lord of the White Hell: Book Two', ser(('The Cadeleonian Series', '2')), ['Lord of the White Hell']) is None and f('Girl out of Time: Book 3', ser(('Time Jumper', '3')), ['Girl out of Time']) is None
    assert f('Harry Potter and the Prisoner of Azkaban, Book 3', ser(('Harry Potter', '3'))) == 'Harry Potter and the Prisoner of Azkaban'
    assert f('Mistborn (Mistborn Trilogy)', ser(('Mistborn', '1-3'))) is None and f('Paper Party (Paper-Reihe)', []) == 'Paper Party' and f('LONGBONES (Hunger Magic Series)', ser(('Hunger Magic Series', ''))) == 'LONGBONES'


def test_review_a_date_or_an_ordinal_is_the_title():
    f = Q.label_tail2020
    for t, q in (('24. Dezember - Wir kommen Hand in Hand', '24'), ('3. Dezember: Der Zuckerbäcker', '3'), ('11. September. Geschichte eines Terrorangriffs', '11'), ('2. Buch Mose', '2'), ('2. Chance für die Liebe', '2'), ('1. Mose und mehr', '1'), ('1. Advent mit Leiche', '1')): assert f(t, ser(('X', q))) is None, t
    for t, q, r in (('1. Eine Leiche zu viel', '1', 'Eine Leiche zu viel'), ('7. Tot im Gewächshaus', '7', 'Tot im Gewächshaus'), ('2. Tagebuch einer Toten', '2', 'Tagebuch einer Toten')): assert f(t, ser(('X', q))) == r


def test_review_numbers_with_parts():
    for q, n in (('1, Part 2, Dramatized Adaptation', '1'), ('5 - Part 2, Dramatized Adaptation', '5'), ('6, Part 1 Dramatized Adaptation', '6'), ('Book 2 [Dramatized Adaptation] Part 2', '2'), ('1.5 Dramatized Adaptation', '1.5'), ('7.Dramatized Adaptation', '7'),
                 ('1. Dramatized Adaptation Part 2', '1'), ('2 [Dramatized Adaptation]', '2'), ('1 [Dramatized Edition]', '1'), ('4, Part 1', None), ('1, Part One', None), ('1, The Stolen Heir', None), ('Collection, Part 2', None), ('1-3', None)): assert A.seq_fmt653(q) == n, q
    assert A.split_series_name("North America's Forgotten Past #1, Part 2, Dramatized Adaptation") == [("North America's Forgotten Past", '1, Part 2, Dramatized Adaptation')]
    assert A.split_series_name('Galactic Football League #6, Part 1 Dramatized Adaptation, Siege #2') == [('Galactic Football League', '6, Part 1 Dramatized Adaptation'), ('Siege', '2')]


def test_review_an_apostrophe_is_no_letter(monkeypatch):
    monkeypatch.setattr(A, '_narr_lib_n', lambda n: 1); f = lambda x, b: A.narr_list_fix([x], [b], ['X'], same_rec=True)[0]
    assert f("Eoin O'Brien", 'Eoin O’Brien') == ["Eoin O'Brien"] and f('Ann Lee', 'Ann\u00a0Lee') == ['Ann Lee'] and f("Sean O'Neal", 'Seán O’Neal') == ["Seán O'Neal"]


def test_review_roles_omnibus_format():
    k = A.name_key; b = ['Ann Lee', 'Ann Lee', 'Bo Ek']
    assert FP.file_roles2024(['Ann Lee', 'Ann Lee - translator', 'Bo Ek'], b, b, k) == (b, b)
    assert FP.label_series2030('World End Book 1-3', 'World End', '1', [], E.series_key732, lambda n: 0) is None and FP.label_series2030('World End, Books 1 & 2', 'World End', '1', [], E.series_key732, lambda n: 0) is None
    assert not E.volume_name2022('Circe', 'Circe: Gekürzt', '1') and E.volume_name2022('Circe', 'Circe: Winter', '1')


def test_review_narrators_that_prove_nothing_and_the_journal():
    f = lambda n: FP.any_language2025('Drachenhaut', A.real_narr2025(n, ['Kevin McLaughlin']))
    assert f(['Rena Engel']) and f(['Full Cast', 'Rena Engel']) and not f(['Full Cast']) and not f(['Unknown']) and not f(['Kevin McLaughlin']) and not f(None)
    s = open(A.__file__, encoding='utf-8').read(); a, b, c = s.index('series_list, m2026_, meta = lc2026_[0], meta,'), s.index('if lc2026_: meta = m2026_'), s.index("meta_ok_ = abs_update(iid, key, title, abs_updates, meta, 'audible_meta'")
    assert a < b < c  # the write (journal: old value) sees the series that stand in ABS


RIFT = [(f'R{i}', str(i), f'Rift {i}') for i in (1, 2, 3, 4)]
CYCLE = {'C': [*RIFT, ('E1', '5', ''), ('E2', '6', '')], 'E': [('E1', '1', ''), ('E2', '2', '')], 'S': [*RIFT, ('E1', '5', '')]}


def test_review_equal_numbers_of_the_first_volumes_prove_nothing():
    aud = [{'name': 'Riftwar Cycle [Publication Order]', 'part': '5', 'asin': 'C'}, {'name': 'The Empire Trilogy', 'part': '1', 'asin': 'E'}]
    assert FP.library_count2026(aud, ser(('The Empire Trilogy', '1')), {'Riftwar Saga': RIFT}, {'riftwar saga'}, CYCLE.get, 'Daughter of the Empire') is None
    # the same count under the shop's name: the book's own sub-series stays beside it, in the answer and in the field
    aud[0]['name'] = 'The Riftwar Saga Series (Publication Order)'
    r = FP.library_count2026(aud, ser(('The Empire Trilogy', '1')), {'Riftwar Saga': RIFT}, {'riftwar saga'}, CYCLE.get, 'Daughter of the Empire')
    assert r[0] == [{'name': 'Riftwar Saga', 'part': '5'}, aud[1]] and r[1] == ser(('The Empire Trilogy', '1'))
    # a part whose name has the library's in it stays, too, unless two volumes here are in it without having it
    part = {'name': 'Riftwar Saga: The Empire', 'part': '1', 'asin': 'E'}
    assert part in FP.library_count2026([aud[0], part], [], {'Riftwar Saga': RIFT}, {'riftwar saga'}, CYCLE.get, 'X')[0] and part not in FP.library_count2026([aud[0], part], [], {'Riftwar Saga': [*RIFT, ('E1', '9', 'a'), ('E2', '10', 'b')]}, {'riftwar saga'}, dict(CYCLE, S=RIFT, C=RIFT).get, 'X')[0]


def test_review_two_names_of_one_series():
    f = FP.same_name2026
    for a, b in (('Pern Novels [publication order]', 'Pern'), ('A Jack Ryan Novel (chronological order)', 'Jack Ryan'), ("Earth's Children®", 'Earth’s Children'), ('The Kingfountain Series', 'Kingfountain'), ('Die HULDA-Reihe', 'Hulda'), ('A Novel of the Malazan Empire', 'Novels of the Malazan Empire')): assert f(a, b), a
    for a, b in (('Riftwar Cycle [Publication Order]', 'Riftwar Saga'), ('Die Elfen-Saga', 'Die Elfen'), ('Shannara Trilogy', 'Shannara'), ('Dragonriders of Pern', 'Pern'), ('The Series', 'A Novel')): assert not f(a, b), a


def test_review_volume_and_part_of_an_ebook():
    assert A.seq_fmt653('Volume 1, Part 1') == '1' and fix([('Heroes Road', 'Volume 1, Part 1')], 'Heroes Road: Volume One (1 of 3)') == [('Heroes Road', '1')]


def test_f2032_saga_and_cycle_are_two_series(monkeypatch):
    f = Q.kind_clash2032
    for a, b in (('Riftwar Cycle [Chronological Order]', 'Riftwar Saga'), ('The Riftwar Cycle Series', 'The Riftwar Saga'), ('Osten Ard Saga', 'Osten-Ard-Zyklus')): assert f(a, b) and f(b, a), a
    for a, b in (('Lonesome Dove', 'Lonesome Dove Saga'), ('The Bloodsworn Trilogy', 'The Bloodsworn Saga'), ('Inheritance Trilogy', 'The Inheritance Cycle'), ('The Winnowing Flame Trilogy', 'The Winnowing Flame'), ('Tintenwelt-Trilogie', 'Tintenwelt Trilogy'), ('The Demon Cycle', 'Der Dämonenzyklus'), ('Lightbringer Saga', 'Lightbringer Series'), ('Saga', 'Cycle'), ('The Riftwar Saga', 'Riftwar Saga [Publication Order]')): assert not f(a, b), a
    rec = lambda i, s, q: {'id': i, 'lib': 'l', 'title': f'T{i}', 'authors': ['Raymond E. Feist'], 'series': [{'name': s, 'sequence': q}], 'tags': [], 'media_tags': [], 'language': 'English'}
    books = [rec(f's{i}', 'Riftwar Saga', str(i)) for i in range(1, 5)]
    names = lambda extra: [(m['target'].name, [x.name for x in m['members']]) for m in Q.find_merges([*books, extra])[0]]
    assert names(rec('n', 'Riftwar Cycle [Chronological Order]', '6')) == [] and names(rec('n', 'The Riftwar Saga', '6')) == [('Riftwar Saga', ['The Riftwar Saga'])] and names(rec('n', 'Riftwar', '6')) == [('Riftwar Saga', ['Riftwar'])]
    assert E.same_counting915('Riftwar', 'Riftwar Saga') and not E.same_counting915('The Riftwar Cycle', 'Riftwar Saga')
    monkeypatch.setattr(A, 'SERIES_INDEX', {'l': {'|riftwar': {'name': 'Riftwar Saga', 'names': ['Riftwar Saga'], 'authors': [Q.author_key('Raymond E. Feist')]}}}); monkeypatch.setattr(A, 'alias862', lambda l, n: None)
    assert A._canonical_series_raw('l', 'Riftwar', ['Raymond E. Feist'])[0] == 'Riftwar Saga' and A._canonical_series_raw('l', 'Riftwar Cycle', ['Raymond E. Feist']) == ('Riftwar Cycle', None)
    assert E._audio_match732('Riftwar Cycle', ['feist'], {'feist': {'Riftwar Saga': 4}}) is None and E._audio_match732('The Riftwar', ['feist'], {'feist': {'Riftwar Saga': 4}}) == 'Riftwar Saga'


def test_review_two_imports_at_once_are_no_library(monkeypatch):
    b = lambda k, s, q: {'key': k, 'name': s, 'num': q, 'asin': 'A' + q, 'title': k, 'author_name': 'Anne McCaffrey', 'added': 5}
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('l', 'pern'): [b(f'v{i}', 'Pern', str(i)) for i in range(1, 5)] + [b('raw', 'Pern', '9')], ('l', 'pern novels'): [b('raw', 'Pern Novels', '24')]}); monkeypatch.setattr(A.FR, 'raw_now', lambda k, a: k == 'raw')
    assert A.other_series2026('l', 'new') == {'pern'} and [x[1] for x in A.author_library2026('l', 'new', ['Anne McCaffrey'])['Pern']] == ['1', '2', '3', '4']


def test_f2032_an_umbrella_count_is_no_closed_part_of_it(monkeypatch):
    monkeypatch.setattr(E, '_HELD1323', {'heralds of valdemar': {'1': {('arrows of the queen', 'english')}, '2': {('arrows flight', 'english')}, '3': {('arrows fall', 'english')}}, 'riftwar saga': {str(i): {(f'rift {i}', 'english')} for i in range(1, 5)}})
    monkeypatch.setattr(E, '_EB_NAMES741', {}); monkeypatch.setattr(E, '_EB_AUTH858', {})
    f = lambda n, q, lib: E.series_fix732('Some Title', ['Mercedes Lackey'], [(n, q)], {'lackey': {lib: 3}}, {}, None, (), False, 'english')[0]
    assert f('Valdemar (Publication order)', '16', 'Heralds of Valdemar') is None and f('Valdemar', '16', 'Heralds of Valdemar') is None and f('Valdemar (Publication order)', '2', 'Heralds of Valdemar') is None
    assert f('Riftwar Cycle [Chronological Order]', '6', 'Riftwar Saga') != [('Riftwar Saga', '6')]
    # as before: the next volume, no number, the same key
    assert f('Valdemar', '4', 'Heralds of Valdemar') == [('Heralds of Valdemar', '4')] and f('Valdemar', '', 'Heralds of Valdemar') == [('Heralds of Valdemar', '')] and f('The Riftwar', '16', 'Riftwar Saga') == [('Riftwar Saga', '16')]
