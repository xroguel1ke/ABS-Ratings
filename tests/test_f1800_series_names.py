"""F1800-F1804: the name of a series and its count, judged from all volumes together (series_proofs.plan1800)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A
import series_proofs as SP
from test_f924_main_fields import AU, EB, lib as _lib
from test_f1610_series_proofs import clean, hc, run, says  # noqa: F401

lib = _lib


@pytest.fixture(autouse=True)
def lists(monkeypatch): monkeypatch.setattr(A, '_members_file_cache', lambda: LISTS); monkeypatch.setattr(A, 'SERIES_ALIASES', {}); LISTS.clear(); yield


LISTS = {}


def back(lib, k, *ser, source='audible_meta'):
    """A source writes the old series again -> what stands there then."""
    A.abs_update(k.split('_')[1], k, lib.md(k)['title'], {'series': [{'name': n, 'sequence': q} for n, q in ser]}, lib.md(k), source); return [(s['name'], s.get('sequence')) for s in lib.md(k)['series']]


def mirrowen(lib, text='the Whispers from Mirrowen trilogy'):
    ks = [lib.add(EB, f'e{q}', t, ['Jeff Wheeler'], [('Muirwood and Mirrowen', str(q))], description=f'<p>A finale to {text}.</p>') for q, t in enumerate(('Fireblood', 'Dryad-Born', 'Poisonwell'), 1)]
    for q, k in enumerate(ks, 1): hc(k, ('Whispers from Mirrowen', str(q)))
    return ks


def test_f1800_the_name_the_publisher_and_hardcover_write(lib):
    ks = mirrowen(lib); assert run(lib) == {(k, 'series'): [('Whispers from Mirrowen', str(q))] for q, k in enumerate(ks, 1)}
    assert not run(lib) and set(SP.STATE) == set(ks)
    assert back(lib, ks[0], ('Muirwood and Mirrowen', '1')) == [('Whispers from Mirrowen', '1')] and back(lib, ks[0], ('Muirwood and Mirrowen', '1'), source='manual:web') == [('Muirwood and Mirrowen', '1')]


def test_f1800_the_rating_block_may_stand_above_the_text(lib):
    ks = mirrowen(lib)
    for k in ks: lib.md(k)['description'] = '─── Ratings &amp; Infos ───<br>Hardcover (14):<br>🏆 ⭐⭐⭐⭐ 4.0 / 5 - Rating<br>───────────────<br>' + lib.md(k)['description']
    assert len(run(lib)) == 3


def test_f1800_a_new_volume_without_an_answer_follows(lib):
    mirrowen(lib); run(lib); k = lib.add(EB, 'e4', 'Fourth', ['Jeff Wheeler'], [('Muirwood and Mirrowen', '4')]); assert run(lib) == {(k, 'series'): [('Whispers from Mirrowen', '4')]}


@pytest.mark.parametrize('case', ['no text', 'audible', 'another number', 'merged', 'second series', 'own name in a text'])
def test_f1800_no_proof(lib, monkeypatch, case):
    ks = mirrowen(lib, 'a trilogy' if case == 'no text' else 'the Whispers from Mirrowen trilogy')
    if case == 'audible': lib.add(AU, 'a1', 'Fireblood', ['Jeff Wheeler'], [('Muirwood and Mirrowen', '1')], asin='B1', aud=says(('Muirwood and Mirrowen', '1')))
    if case == 'another number': hc(ks[1], ('Whispers from Mirrowen', '5'))
    if case == 'merged': monkeypatch.setattr(A, 'SERIES_ALIASES', {EB: {'Whispers from Mirrowen': 'Muirwood and Mirrowen'}})
    if case == 'second series': lib.md(ks[0])['series'].append({'name': 'The First Law', 'sequence': '1'}); lib.sync('e1')
    if case == 'own name in a text': lib.md(ks[0])['description'] += ' Muirwood and Mirrowen'
    assert not run(lib)


def test_f1801_title_and_subtitle_are_no_series(lib):
    n = 'Musashi: An Epic Novel of the Samurai Era'; a = lib.add(AU, 'a1', 'Musashi', ['Eiji Yoshikawa'], [(n, '1-7')], subtitle='An Epic Novel of the Samurai Era', asin='B1', aud=says())
    e = lib.add(EB, 'e1', 'Musashi', ['Eiji Yoshikawa'], [(n, '1-7')]); assert run(lib) == {(a, 'series'): [], (e, 'series'): []} and back(lib, e, (n, '1-7')) == []
    A.SOURCE_STATE.clear(); lib.add(AU, 'a1', 'Musashi', ['Eiji Yoshikawa'], [(n, '1-7')], subtitle='An Epic Novel of the Samurai Era'); SP.STATE.clear(); assert not run(lib)  # Audible not asked


def dream(lib, members=1, part=''):
    LISTS['v2|api.audible.com|S1'] = {'members': [{'asin': 'B3', 'title': 'I Had That Same Dream Again'}, {'asin': 'B9', 'title': 'Another Dream'}][:members]}
    lib.add(AU, 'a1', 'I Want to Eat Your Pancreas', ['Yoru Sumino'], [('The Yoru Sumino Collection', '1')])
    aud = says(('The Yoru Sumino Collection', '3'), ('I Had That Same Dream Again', part)); aud['meta_raw']['series'][1]['asin'] = 'S1'; aud['title_raw'] = 'I Had That Same Dream Again'
    return lib.add(AU, 'a3', 'I Had That Same Dream Again', ['Yoru Sumino'], [('I Had That Same Dream Again', '1'), ('The Yoru Sumino Collection', '3')], asin='B3', aud=aud)


def test_f1801_the_books_own_title_beside_its_real_series(lib):
    k = dream(lib); assert run(lib) == {(k, 'series'): [('The Yoru Sumino Collection', '3')]} and not run(lib)


@pytest.mark.parametrize('kw', [{'members': 2}, {'part': '1'}])
def test_f1801_a_first_volume_keeps_its_series(lib, kw): dream(lib, **kw); assert not run(lib)


def riyria(lib, wide='Riyria Universe', text='between the First Empire and the Riyria books'):
    for q, t in enumerate(('Nolyn', 'Farilane'), 1): lib.add(AU, f'r{q}', t, ['Michael J. Sullivan'], [(wide, None), ('The Rise and Fall', str(q))])
    return lib.add(AU, 'r3', 'Esrahaddon', ['Michael J. Sullivan'], [('The Rise and Fall', '3')], description=text)


def test_f1802_the_universe_of_all_other_volumes(lib):
    k = riyria(lib); own = [('Riyria Universe', None), ('The Rise and Fall', '3')]; assert run(lib) == {(k, 'series'): own} and not run(lib)
    assert back(lib, k, ('The Rise and Fall', '3')) == own


def test_f1802_no_proof(lib):
    riyria(lib, text='a novel'); assert not run(lib)
    riyria(lib); lib.add(AU, 'z', 'Theft of Swords', ['Michael J. Sullivan'], [('Riyria Universe', None), ('The Riyria Revelations', '1')]); assert not run(lib)  # 'The Cosmere' beside 'Secret Projects'


def test_f1803_the_spelling_of_all_titles(lib, monkeypatch):
    ks = [lib.add(EB, f'y{q}', t, ['Cale Plamann'], [("Young God's Tournament", str(q))]) for q, t in ((1, 'Young Gods Tournament'), (2, 'Young Gods Tournament 2'))]; assert not run(lib)  # the file alone
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'t': 'Young Gods Tournament'} if k == ks[0] else {}); assert run(lib) == {(k, 'series'): [('Young Gods Tournament', str(q))] for q, k in enumerate(ks, 1)} and not run(lib)
    assert back(lib, ks[0], ("Young God's Tournament", '1')) == [('Young Gods Tournament', '1')]


def test_f1804_the_volume_in_the_full_title(lib, monkeypatch):
    k = lib.add(EB, 'd', 'Dark Screams', ['Brian James Freeman'], folder='Brian James Freeman/Dark Screams/01 - Dark Screams', description='<b>Dark Screams: Volume One</b> reaches across genres')
    assert not run(lib)
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'t': 'Dark Screams: Volume One'}); assert run(lib) == {(k, 'series'): [('Dark Screams', '1')]} and not run(lib) and back(lib, k) == [('Dark Screams', '1')]
    monkeypatch.setattr(A, 'hc_facts', lambda k: {}); assert not run(lib) and k in SP.STATE and back(lib, k) == [('Dark Screams', '1')]  # no answer is no other answer
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'t': 'Dark Screams: Volume One'})
    lib.its['d']['path'] = lib.its['d']['path'].replace('/01 - ', '/02 - '); lib.md(k)['series'] = []; lib.sync('d'); SP.STATE.clear(); assert not run(lib)


# second review: what comes later
def ser(lib, *ids): return [[(s['name'], s.get('sequence')) for s in lib.its[i]['media']['metadata']['series']] for i in ids]


def test_f1800_another_edition_with_the_right_name_keeps_it(lib):
    mirrowen(lib); lib.add(AU, 'a1', 'Fireblood', ['Jeff Wheeler'], [('Whispers from Mirrowen', '1')], asin='B1', aud=says(('Whispers from Mirrowen', '1'))); assert len(run(lib)) == 3 and not run(lib)
    assert ser(lib, 'a1', 'e1') == [[('Whispers from Mirrowen', '1')]] * 2


@pytest.mark.parametrize('case', ['no number', 'another number', 'second series', 'audible', 'no answers', 'already named so'])
def test_f1800_a_new_volume_does_not_split_the_series(lib, case):
    ks = mirrowen(lib); run(lib); new = [('Whispers from Mirrowen' if case == 'already named so' else 'Muirwood and Mirrowen', None if case == 'no number' else '4')] + ([('Other World', None)] if case == 'second series' else [])
    k = lib.add(*((AU, 'a4') if case == 'audible' else (EB, 'e4')), 'Fourth', ['Jeff Wheeler'], new, **({'asin': 'B4', 'aud': says(('Muirwood and Mirrowen', '4'))} if case == 'audible' else {}))
    if case == 'another number': hc(k, ('Whispers from Mirrowen', '3.5'))
    if case == 'no answers':
        old = {x: A.RESULTS.pop(x) for x in ks}; assert not run(lib) and set(SP.STATE) == set(ks) and ser(lib, 'e1') == [[('Whispers from Mirrowen', '1')]]; A.RESULTS.update(old)
    run(lib); assert ser(lib, k.split('_')[1])[0][0][0] == 'Whispers from Mirrowen' and ser(lib, 'e1', 'e2', 'e3') == [[('Whispers from Mirrowen', str(q))] for q in (1, 2, 3)] and set(ks) <= set(SP.STATE) and not run(lib)


@pytest.mark.parametrize('first', [False, True])
def test_f1800_another_authors_series_of_the_same_name_stays(lib, first):
    if first: lib.add(EB, 'x', 'Another Book', ['Somebody Else'], [('Muirwood and Mirrowen', '9')])
    mirrowen(lib); run(lib)
    if not first: lib.add(EB, 'x', 'Another Book', ['Somebody Else'], [('Muirwood and Mirrowen', '9')]); run(lib)
    assert ser(lib, 'x') == [[('Muirwood and Mirrowen', '9')]] and (first or ser(lib, 'e1') == [[('Whispers from Mirrowen', '1')]])


def test_f1801_the_first_volume_named_title_and_subtitle_stays(lib):
    lib.add(AU, 'v1', 'Hero Born', ['X Y'], [('Hero Born: The Dragon Saga', '1')], subtitle='The Dragon Saga', asin='B1', aud=says()); assert not run(lib)


def test_f1801_musashi_stays_without_when_the_subtitle_goes(lib):
    n = 'Musashi: An Epic Novel of the Samurai Era'; a = lib.add(AU, 'a1', 'Musashi', ['Eiji Yoshikawa'], [(n, '1-7')], subtitle='An Epic Novel of the Samurai Era', asin='B1', aud=says()); run(lib)
    lib.md(a)['subtitle'] = ''; assert not run(lib) and a in SP.STATE and not lib.md(a)['series']


@pytest.mark.parametrize('case', ['here', 'at Audible', 'quick run', 'your value'])
def test_f1801_a_second_volume_gives_the_series_back(lib, case):
    k = dream(lib); run(lib); assert ser(lib, 'a3') == [[('The Yoru Sumino Collection', '3')]]
    LISTS.clear(); assert not run(lib) and k in SP.STATE  # a list that is not kept any more
    if case == 'at Audible': LISTS['v2|api.audible.com|S1'] = {'members': [{'asin': 'B3', 'title': 'I Had That Same Dream Again'}, {'asin': 'B9', 'title': 'Another Dream'}]}
    else: lib.add(AU, 'a9', 'Another Dream', ['Yoru Sumino'], [('I Had That Same Dream Again', '2')])
    if case == 'quick run': assert not run(lib, only={'a9'}) and k in SP.STATE
    if case == 'your value': lib.its['a3']['media']['tags'] = ['lock_series']; assert not run(lib) and k not in SP.STATE; return
    run(lib); assert sorted(ser(lib, 'a3')[0]) == [('I Had That Same Dream Again', '1'), ('The Yoru Sumino Collection', '3')] and k not in SP.STATE and not run(lib)


def test_f1802_later_volumes_and_other_series_of_the_world(lib):
    k = riyria(lib); run(lib); lib.add(AU, 'r4', 'Fourth', ['Michael J. Sullivan'], [('The Rise and Fall', '4')], description='a novel'); assert not run(lib) and k in SP.STATE  # its text does not say so
    lib.md(f'{AU}_r4')['description'] = 'a Riyria novel'; assert set(run(lib)) == {(f'{AU}_r4', 'series')} and not run(lib) and k in SP.STATE
    lib.add(AU, 'z', 'Theft of Swords', ['Michael J. Sullivan'], [('Riyria Universe', None), ('The Riyria Revelations', '1')]); assert not run(lib) and k in SP.STATE


def test_f1803_a_third_volume_joins(lib, monkeypatch):
    ks = [lib.add(EB, f'y{q}', t, ['Cale Plamann'], [("Young God's Tournament", str(q))]) for q, t in ((1, 'Young Gods Tournament'), (2, 'Young Gods Tournament 2'))]
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'t': 'Young Gods Tournament'} if k == ks[0] else {}); run(lib)
    lib.add(EB, 'y3', 'The Last Round', ['Cale Plamann'], [("Young God's Tournament", '3')]); run(lib); assert ser(lib, 'y1', 'y2', 'y3') == [[('Young Gods Tournament', str(q))] for q in (1, 2, 3)] and not run(lib)


def test_an_anthology_loses_its_authors_and_gets_its_name(lib, monkeypatch):  # plan() and plan1800() about one book
    ks = mirrowen(lib); monkeypatch.setattr(SP, 'plan', lambda rows, *a: {ks[0]: {'ser': next(r['ser'] for r in rows if r['k'] == ks[0]), 'why': ['x'], 'by': [], 'noau': ['nobody']}})
    run(lib); assert ser(lib, 'e1') == [[('Whispers from Mirrowen', '1')]] and SP.STATE[ks[0]]['noau'] == ['nobody']


@pytest.mark.parametrize('bad', [{'ren': 'x'}, {'ren': {'Muirwood and Mirrowen': None}}, {'ren': {'Muirwood and Mirrowen': ''}}, {'undo': 5}])
def test_a_damaged_entry_breaks_nothing(lib, tmp_path, bad):
    ks = mirrowen(lib); run(lib); SP.STATE[ks[0]].update(bad); (tmp_path / SP.FILE).write_text(json.dumps(SP.STATE)); SP.load(A); assert ks[1] in SP.STATE; run(lib); run(lib); assert ser(lib, 'e1', 'e2', 'e3') == [[('Whispers from Mirrowen', str(q))] for q in (1, 2, 3)]


@pytest.mark.parametrize('case', ['no answer for the audiobook', 'no state at all', 'the audiobook is gone'])
def test_f1800_f1803_audibles_name_stays_when_audible_is_out(lib, monkeypatch, case):  # 'Harry Potter (Narrated by Stephen Fry)', 'Thomas Cromwell', 'Space Marine Conquests: Warhammer 40,000'
    ks = mirrowen(lib); ks += [lib.add(EB, f'y{q}', t, ['Cale Plamann'], [("Young God's Tournament", str(q))]) for q, t in ((1, 'Young Gods Tournament'), (2, 'Young Gods Tournament 2'))]
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'t': 'Young Gods Tournament'} if k == ks[3] else {})
    if case == 'no answer for the audiobook': [lib.add(AU, f'a{i}', t, [w], [(n, '1')]) for i, t, w, n in ((1, 'Fireblood', 'Jeff Wheeler', 'Muirwood and Mirrowen'), (2, 'Young Gods Tournament', 'Cale Plamann', "Young God's Tournament"))]
    if case == 'no state at all': lib.add(AU, 'z', 'Another Book', ['Somebody Else'])
    if case == 'the audiobook is gone': A.SOURCE_STATE[f'{AU}_gone'] = {'aud': says(('Muirwood and Mirrowen', '1'), ("Young God's Tournament", '1'))}
    else: A.SOURCE_STATE[f'{AU}_x'] = {'aud': says(('Another Series', '1'))} if case != 'no state at all' else {}
    assert not run(lib)


@pytest.mark.parametrize('how', ['lock_series', 'lock_all', 'your value', 'undone'])
def test_your_own_values_stay(lib, monkeypatch, how):
    ks = mirrowen(lib); k = riyria(lib); A.SOURCE_STATE[f'{AU}_x'] = {'aud': says(('Another Series', '1'))}; own = {ks[0]: [('Muirwood and Mirrowen', '1')], k: [('The Rise and Fall', '3')]}
    if how.startswith('lock'): [lib.its[x.split('_')[1]]['media'].update(tags=[how]) for x in own]
    if how == 'your value': [A.MANUAL_FIELDS.setdefault(x, {}).update(series='2026-12-25') for x in own]
    if how == 'undone': monkeypatch.setattr(A, '_UNDONE_VAL', {(x, 'series'): {A.listing_value('series', [{'name': n, 'sequence': q} for n, q in v])} for x, v in ((ks[0], [('Whispers from Mirrowen', '1')]), (k, [('Riyria Universe', None), ('The Rise and Fall', '3')]))})
    assert set(run(lib)) == {(x, 'series') for x in ks[1:]} and not run(lib) and not set(own) & set(SP.STATE)
    for x, v in own.items(): assert [(s['name'], s.get('sequence')) for s in lib.md(x)['series']] == v


def test_f1782_and_f1800_side_by_side(lib):  # only in the merged package
    ks = mirrowen(lib); hell = [lib.add(EB, f'h{q}', t, ['A. J. Hackwith'], [("A Novel from Hell's Library", str(q))]) for q, t in ((1, 'The Library of the Unwritten'), (2, 'The Archive of the Forgotten'))]
    for q, k in enumerate(hell, 1): hc(k, ("Hell's Library", str(q)))
    assert len(run(lib)) == 5 and not run(lib)
    lib.add(EB, 'h3', 'The God of Lost Words', ['A. J. Hackwith'], [("A Novel from Hell's Library", '3')]); lib.add(EB, 'e4', 'Fourth', ['Jeff Wheeler'], [('Muirwood and Mirrowen', None)]); run(lib)
    assert ser(lib, 'h1', 'h2', 'h3', 'e4') == [[("Hell's Library", '1')], [("Hell's Library", '2')], [("Hell's Library", '3')], [('Whispers from Mirrowen', None)]] and not run(lib)
    assert back(lib, hell[0], ("A Novel from Hell's Library", '1')) == [("Hell's Library", '1')] and back(lib, ks[0], ('Muirwood and Mirrowen', '1')) == [('Whispers from Mirrowen', '1')]
