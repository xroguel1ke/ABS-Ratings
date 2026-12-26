"""F2470 - F2476: the standing watch over the numbers of the series (series_watch.py). The test case is the state of 2026-12-26 in which the owner saw 'World of Warcraft' #2 twice."""
import json, logging, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, ebook_meta as E, series_proofs as SP, series_watch as W, weekly_check as WC
E.A = A
FIX = lambda n: n.startswith('Star Wars')


def row(t, ser, hc=(), y='2000', au='Some One', aud=None, ed='e', la='english', **x):
    return {'k': f'{ed}_{t}', 'w': (E.fold(t), A.name_key(au), la), 't': t, 'au': [A.name_key(au)], 'ser': ser, 'hc': set(hc), 'l': [], 'mem': {}, 'fo': None, 'y': y, 'a': None if aud is None else {'ser': aud, 'said': f'{t} / '}, **x}


def watch(rows): return W.watch2470(rows, E.same_series859, FIX)
def kinds(rows): return sorted((p['kind'], p['number']) for p in watch(rows))


WOW = 'World of Warcraft'
def wow():
    own = [('Rise of the Horde', '2', '2006'), ('Tides of Darkness', '3', '2007'), ('Beyond the Dark Portal', '4', '2008'), ('Night of the Dragon', '5', '2008'), ('Arthas', '6', '2009'), ('Stormrage', '7', '2010'), ('The Shattering', '8', '2010'), ('Thrall', '10', '2011')]
    return [row(t, [(WOW, q)], [(WOW, q)], y) for t, q, y in own]
DEMON = row('The Demon Soul', [(WOW, '2')], [(f'{WOW}: War of the Ancients', '2')], '2004', 'Richard A. Knaak')
GUARD = row('The Last Guardian', [(WOW, '5')], [('Warcraft', '3')], '2002', 'Jeff Grubb')
CLANS = row('Lord of the Clans', [(WOW, '9')], [('Warcraft', '2')], '2001', 'Christie Golden')


def test_world_of_warcraft_as_the_owner_saw_it():
    assert kinds(wow()) == []
    assert kinds([*wow(), DEMON, GUARD, CLANS]) == [('sub-series', '2'), ('two works', '2'), ('two works', '5'), ('year', '9')]
    settled = [{**DEMON, 'ser': [(f'{WOW}: War of the Ancients', '2')]}, {**GUARD, 'ser': [('Warcraft', '3')]}, {**CLANS, 'ser': [('Warcraft', '2')]}]
    assert kinds([*wow(), *settled]) == []


def test_two_editions_translations_and_additions_are_one_work():
    a, b = row('Rise of the Horde', [(WOW, '2')], ed='a'), row('Aufstieg der Horde', [(WOW, '2')], la='german')
    assert kinds([*wow(), a, b]) == []
    assert kinds([row('The Wandering Inn', [('The Wandering Inn', '1')]), row('The Wandering Inn (Rewrite)', [('The Wandering Inn', '1')])]) == []
    assert kinds([row('A', [('Star Wars: X', '1')]), row('B', [('Star Wars: X', '1')])]) == []


def test_one_volume_and_an_omnibus_share_no_place(): assert kinds([row('A', [('X Row', '1-3')]), row('B', [('X Row', '1-3')])]) == []


def test_the_volume_number_of_an_omnibus_is_no_place():
    e = [row('The Sailor on the Seas of Fate', [('Elric Saga', '2')]), row('Stormbringer', [('Elric Saga', '2')], ed='a')]; assert kinds(e) == [('two works', '2')]
    assert kinds([e[0], {**e[1], 'd': '<p>The second volume of the definitive edition</p>'}]) == [] and kinds([e[0], {**e[1], 'a': {'ser': [('Elric Saga', '4-6')], 'said': 'Stormbringer / '}}]) == []


def test_the_fixed_list_is_a_source():
    N = 'Very Short Introductions'; s = [row(t, [(N, q)], [(N, q)], au=a) for t, q, a in (('Cosmology', '51', 'Peter Coles'), ('Genes', '399', 'Jonathan Slack'), ('Insects', '709', 'Simon Leather'))]
    assert kinds([*s, row('Entropy', [(N, '779')], au='James Binney')]) == [] and kinds([*s, row('Entropy', [(N, '790')], au='James Binney')]) == [('beyond', '790')]


def test_accepted_only_with_the_very_same_books():
    hp = lambda *t: [p for p in watch([row(x, [('Harry Potter', '1')], au='J.K. Rowling') for x in t])]
    p, = hp("Harry Potter and the Philosopher's Stone", 'Harry Potter and the Sorcerer’s Stone'); assert W.accepted(p)
    p, = hp("Harry Potter and the Philosopher's Stone", 'Harry Potter and the Chamber of Secrets'); assert not W.accepted(p)


def test_a_year_that_steps_back():
    s = [row(f'V{i}', [('Row', str(i))], [('Row', str(i))], str(2000 + i)) for i in (1, 2, 3, 5)]; odd = row('Odd', [('Row', '4')], y='1990')
    assert kinds([*s, odd]) == [('year', '4')] and kinds([*s, {**odd, 'hc': {('Row', '4')}}]) == [] and kinds([*s, {**odd, 'y': '2004'}]) == [] and kinds([*s, {**odd, 'y': ''}]) == []
    assert kinds([*s[:2], odd]) == []  # two proven volumes: nobody knows how the series counts
    story = [row(f'S{i}', [('Row', str(i))], [('Row', str(i))], y) for i, y in ((1, '2010'), (2, '2000'), (3, '2012'), (5, '1995'))]; assert kinds([*story, odd]) == []  # in the order of the story


def test_beyond_the_known_volumes():
    s = [row(f'V{i}', [('Row', str(i))], [('Row', str(i))]) for i in (1, 2, 3)]; n = lambda q: row(f'N{q}', [('Row', q)])
    assert kinds([*s, n('9')]) == [('beyond', '9')] and kinds([*s, n('4')]) == [] and kinds([*s, n('4'), n('5'), n('6')]) == []
    assert kinds([*s, {**n('9'), 'mem': {'row': {'n9': '9', 'n8': '8'}}}]) == []  # Audible's kept list knows so many


def test_another_name_of_the_same_count_is_no_sub_series():
    s = [row(f'V{i}', [('Shannara', str(i))], [('Shannara', str(i))] if i < 7 else [("Shannara - Suggested Order", str(i))]) for i in range(1, 11)]; assert kinds(s) == []


def test_very_short_introductions_from_the_list():
    from vsi_numbers import BOOKS
    assert len(BOOKS) == 807 and all(len(b) == 3 and b[0].isdigit() and b[1] and b[2] for b in BOOKS)
    v = lambda t, *a: W.vsi2475(t, [A.name_key(x) for x in a], E.fold)
    assert v('Physics', 'Sidney Perkowitz') == '606' and v('Social Science: A Very Short Introduction', 'Alexander Betts') == '764' and v('Entropy', 'James Binney') == '779' and v('Human Physiology', 'Jamie Davies') == '678'
    assert v('Physics', 'Some One') == '' and v('Physics of the Future', 'Sidney Perkowitz') == '' and v('Democracy', 'Naomi Zack') == '75' and v('Physics') == ''
    N = 'Very Short Introductions'; p = row('Physics', [(N, '')], au='Sidney Perkowitz')
    assert W.fill2475(p, p['ser'], E.fold) == [(N, '606')] and W.fill2475(p, [(N, '5')], E.fold) is None and W.fill2475(p, [('Other', '')], E.fold) is None
    q = row('Psycholinguistics', [(N, '757')], au='Fernanda Ferreira', ed='a'); r, = W.list2475([q, p], E.fold); assert r['number'] == '757' and '#773' in r['text'] and W.fill2475(q, q['ser'], E.fold) is None


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {}); monkeypatch.setattr(WC, 'ON', True)
    d = {'rows': [], 'asked': [], 'hc': {}, 'kept': {}}
    monkeypatch.setattr(W, 'rows2470', lambda A_, E_, books, near=None: d['rows']); monkeypatch.setattr(A, 'hc_facts', lambda k: {'id': d['hc'].get(k)}); monkeypatch.setattr(E, 'answer_get855', lambda k, *a: d['kept'].get(k))
    monkeypatch.setattr(E, 'hc_lists1161', lambda ids: (d['asked'].append(list(ids)), d.get('says') or {})[1]); monkeypatch.setattr(A, 'abs_update', lambda *a, **k: pytest.fail('the watch never writes to a book')); return d


def test_first_run_of_a_new_book_then_the_weekly_check(desk, tmp_path, caplog):
    caplog.set_level(logging.INFO); desk['rows'] = [*wow(), DEMON]; f = tmp_path / 'weekly_check.json'; f.write_text(json.dumps({'weeks': [{'at': 1}]}))
    got = W.look2470(A, E, [], {'The Demon Soul'}); d = json.loads(f.read_text()); assert {p['kind'] for p in got} == {'two works', 'sub-series'} and d['weeks'] == [{'at': 1}] and len(d['series']) == 2 and 'Series watch' in caplog.text and not any(r.levelno > logging.INFO for r in caplog.records)
    since = d['series'][0]['since']; caplog.clear(); W.look2470(A, E, []); assert "stands on" not in caplog.text and '2 open points, 0 of them new' in caplog.text and json.loads(f.read_text())['series'][0]['since'] == since
    before = f.read_text(); W.look2470(A, E, []); assert f.read_text() == before
    desk['rows'] = wow(); W.look2470(A, E, []); assert json.loads(f.read_text()) == {'weeks': [{'at': 1}], 'series': []}


def test_a_new_book_shows_only_its_own_points(desk): desk['rows'] = [*wow(), DEMON, GUARD]; assert {p['number'] for p in W.look2470(A, E, [], {'The Last Guardian'})} == {'5'} and W.look2470(A, E, [], set()) == []


def test_dry_run_writes_nothing(desk, tmp_path): desk['rows'] = [*wow(), DEMON]; W.look2470(A, E, [], dry=True); assert not list(tmp_path.iterdir())


def test_folder_numbers_are_asked_again_in_turn(desk, tmp_path):
    s = [row(f'V{i}', [('Row', str(i))], [('Row', str(i))]) for i in range(1, 10)]; m = row('Legion', [('Row', '10')], fo=('Row', '10', 'legion')); desk['rows'] = [*s, m]; desk['hc'] = {'e_Legion': '77'}; f = tmp_path / 'series_watch2476.json'
    assert W.look2470(A, E, []) == []; d = json.loads(f.read_text()); assert list(d) == ['e_Legion'] and time.time() - 1 <= d['e_Legion']['due'] < time.time() + 35 * 86400
    d['e_Legion']['due'] = time.time() + 9e5; f.write_text(json.dumps(d)); desk['asked'].clear(); W.look2470(A, E, []); assert not desk['asked']
    d['e_Legion']['due'] = 1; f.write_text(json.dumps(d)); W.look2470(A, E, []); assert desk['asked'] == [[77]] and json.loads(f.read_text())['e_Legion']['due'] == 1  # no answer: the next check asks again
    desk['says'] = {77: ('Legion', [('Row', '')])}; W.look2470(A, E, []); assert json.loads(f.read_text())['e_Legion']['due'] > time.time() + 34 * 86400
    desk['rows'] = [*s, {**m, 'l': [('Row', '9.5')]}]; p, = W.look2470(A, E, []); assert p['kind'] == 'folder' and '#9.5' in p['text']  # reported, nothing written (abs_update would fail the test)
    desk['rows'] = [*s, {**m, 'l': [('Row', '10')]}]; assert W.look2470(A, E, []) == [] and json.loads(f.read_text()) == {}


def test_a_sub_series_that_counts_on_is_no_folder_number():
    s = [row(f'V{i}', [('Row', str(i))], [('Row: Later', str(i - 6))], fo=('Row', str(i), '')) for i in range(7, 11)]; assert W.folder_only2476(s, E.same_series859, FIX) == {} and len(W.folder_only2476(s[:2], E.same_series859, FIX)) == 2


def test_near_reads_only_the_neighbours(monkeypatch):
    seen = {}; monkeypatch.setattr(SP, 'rows_of', lambda A_, E_, books, aud, fw=None: seen.update(n=[b[0] for b in books]) or []); monkeypatch.setattr(A, 'journal_last', lambda *a: None); monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); monkeypatch.setattr(E, 'lib_series_names732', lambda l: set())
    it = lambda i, s, p: ('a', {'id': i, 'path': p, 'media': {'metadata': {'title': i, 'seriesName': s}}}); W.rows2470(A, E, [it('1', 'Row #1', '/x/1'), it('2', 'Row #2', '/x/2'), it('3', 'Other #1', '/x/3'), it('4', '', '/x/4')], {'1'}); assert seen['n'] == ['a_1', 'a_2']


def test_review_the_authors_and_titles_of_the_list():
    v = lambda t, *a: W.vsi2475(t, [A.name_key(x) for x in a], E.fold)
    assert v('Hume', 'A. J. Ayer') == '33' and v('Hume', 'A.J. Ayer') == '33' and v('Crystallography', 'A. M. Glazer') == '469' and v('Social Work', 'Sally Holland') == '432' and v('Social Work', 'Stanley Wells') == '' and v('International Relations', 'Christian Reus-Smit') == '164' == v('International Relations', 'Paul Wilkinson')
    assert v('African American Religion', 'Eddie S. Glaude Jr.') == '397' and v('Physics: A Very Short Introduction (Very Short Introductions)', 'Sidney Perkowitz') == '606' == v('Physics - A Very Short Introduction, 2nd Edition', 'Sidney Perkowitz') and v('A Very Short Introduction', 'Sidney Perkowitz') == ''
    from vsi_numbers import BOOKS
    import re
    assert [(n, b, x) for n, b, au in BOOKS for x in re.split(r',\s*|\s+and\s+|\s*&\s*', au) if v(b, x) != n] == []  # every author of the list finds the own book


def test_review_a_title_that_says_the_number_is_not_beyond():
    s = [row(f'V{i}', [('Row', str(i))], [('Row', str(i))]) for i in (1, 2, 3)]; assert kinds([*s, row('Row: Volume 9', [('Row', '9')])]) == [] and kinds([*s, row('Row: Volume 19', [('Row', '9')])]) == [('beyond', '9')]


def test_review_damaged_files_and_a_source_that_fails(desk, tmp_path, monkeypatch, caplog):
    desk['rows'] = [*wow(), DEMON, row('Legion', [('Row', '10')], fo=('Row', '10', 'legion'))]; desk['hc'] = {'e_Legion': '77'}; w, f = tmp_path / 'weekly_check.json', tmp_path / 'series_watch2476.json'
    for a, b in (('[1]', '[2]'), ('{"series": [1, {"x": 2}], "weeks": 3}', '{"e_Legion": {"n": "Row", "q": "10", "due": "x"}}'), ('{"ser', '{"e_Leg'), ('{"series": {"a": 1}}', '{"e_Legion": 5}')):
        w.write_text(a); f.write_text(b); assert len(W.look2470(A, E, [])) == 2 and len(json.loads(w.read_text())['series']) == 2 and list(json.loads(f.read_text())) == ['e_Legion']; w.write_text(a); assert len(W.look2470(A, E, [], {'The Demon Soul'})) == 2
    f.write_text(json.dumps({'e_Legion': {'n': 'Row', 'q': '10', 'says': [], 'due': 1}})); monkeypatch.setattr(E, 'hc_lists1161', lambda ids: 1 / 0); assert len(W.look2470(A, E, [])) == 2 and 'ZeroDivisionError' in caplog.text and json.loads(f.read_text())['e_Legion']['due'] == 1


def test_review_a_failing_watch_stops_neither_the_weekly_check_nor_the_first_run(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'ONLY_ITEMS', None, raising=False); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); monkeypatch.setattr(WC, 'ON', True); monkeypatch.setattr(W, 'look2470', lambda *a, **k: 1 / 0)
    book = ('l', {'id': 'i', 'addedAt': 1, 'media': {'metadata': {'title': 'T'}}}); (tmp_path / 'weekly_check.json').write_text('[1]')
    assert WC.run(A, [book]) is True; v = tmp_path / 'weekly_values.json'; d = json.loads(v.read_text()); d['at'] -= 9e5; v.write_text(json.dumps(d)); assert WC.run(A, [book]) is True and len(json.loads((tmp_path / 'weekly_check.json').read_text())['weeks']) == 1


def test_shipped():
    r = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f in ('Dockerfile', '.github/workflows/docker.yml'): t = open(os.path.join(r, f)).read(); assert ' series_watch.py ' in t and ' vsi_numbers.py ' in t
