"""F1900: a step that changes its list in memory and counts a change does so only when abs_update really wrote the series ('The Ornithologist's Field Guide to Love' was written again in every run)."""
import pytest
import abs_ratings as A, abs_series as S, ebook_meta as E, series_proofs as SP
from test_f1160_reader_cases import BC, G, company, shelf  # noqa: F401


def R(i, t, ser, folder='Dangerous Damsels', **k):
    return {'id': i, 'lib': 'L', 'title': t, 'series': [{'name': n, 'sequence': q} for n, q in ser], 'path': f'/a/India Holton/{folder}/{t}', 'authors': ['India Holton'], 'tags': set(), 'media_tags': [], 'year': 2024, **k}


def _records(): return [R('1', 'The Wisteria Society', [('Dangerous Damsels', '1')]), R('2', 'The League of Witches', [('Dangerous Damsels', '2')]), R('4', 'The Field Guide to Love', [("Love's Academic", '1')])]


@pytest.fixture
def x(monkeypatch):
    """The real abs_update in a test run; x.w = what it journals."""
    class X: w = []
    X.w = []; monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'journal_change', lambda iid, key, t, f, old, new, src, extra=None: X.w.append((iid, f, new))); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    monkeypatch.setattr(A, 'numbers_note915', lambda *a: None); monkeypatch.setattr(A, 'brake922', lambda *a: False); monkeypatch.setattr(SP, 'STATE', {}); monkeypatch.setattr(E, 'A', A)
    X.ctx = lambda **k: {'abs_update': A.abs_update, 'written': True, 'dry_run': True, **k}
    X.settle = staticmethod(lambda i, t, was, now: SP.STATE.update({f'L_{i}': {'t': E.fold(t), 'by': [], 'was': was, 'now': now}})); return X


names = lambda r: [(s['name'], s['sequence']) for s in r['series']]


@pytest.mark.parametrize('title', ['The Field Guide to Love', 'A New Title of the Same Entry'])
def test_settled_series_is_not_added_in_memory(x, title):
    r = _records(); r[2]['title'] = title; x.settle('4', 'The Field Guide to Love', [['Dangerous Damsels', '4'], ["Love's Academic", '1']], [["Love's Academic", '1']])
    assert S.fill_folder_series(x.ctx(), r) == 0 and not x.w and names(r[2]) == [("Love's Academic", '1')]        # without ctx['mod'], as in the task of the e-books


def test_other_books_still_get_the_folder_series(x):
    r = _records(); x.settle('4', 'The Field Guide to Love', [['Other', '4']], [["Love's Academic", '1']])        # settled, but about another series
    assert S.fill_folder_series(x.ctx(), r) == 1 and x.w[0][:2] == ('4', 'series') and names(r[2]) == [("Love's Academic", '1'), ('Dangerous Damsels', None)]


def test_what_a_rule_changed_on_the_way_is_what_stands_in_memory(x):
    r = _records(); r[2]['series'] = [{'name': 'Old', 'sequence': '1'}]; x.settle('4', 'The Field Guide to Love', [['Old', '1']], [['Old', '2']])
    assert S.fill_folder_series(x.ctx(), r) == 1 and names(r[2]) == [('Old', '2'), ('Dangerous Damsels', None)] == [(s['name'], s['sequence']) for s in x.w[0][2]]


def test_a_plain_function_still_works():
    w = []; r = _records(); assert S.fill_folder_series({'abs_update': lambda *a: w.append(a) or True, 'dry_run': False}, r) == 1 and w[0][0] == '4' and len(r[2]['series']) == 2


def test_folder_number(x):
    mk = lambda: [R('1', '01 - A', [('S', '1')], 'S'), R('2', '02 - B', [('S', '2')], 'S'), R('5', '05 - E', [('S', '5')], 'S'), R('3', 'C', [('S', None)], 'S', path='/a/X/S/03 - C')]
    r = mk(); assert S.fill_folder_numbers(x.ctx(), r) == 1 and names(r[3]) == [('S', '3')]
    x.w.clear(); r = mk(); x.settle('3', 'C', [['S', '3']], [['S', '']]); assert S.fill_folder_numbers(x.ctx(), r) == 0 and not x.w and names(r[3]) == [('S', None)]


def test_subseries_number(x):
    mk = lambda: [R('1', 'A', [('World', None), ('Trilogy', '1')]), R('2', 'B', [('World', '2'), ('Trilogy', '2')]), R('3', 'C', [('World', '3'), ('Trilogy', '3')])]
    r = mk(); assert S.fill_from_subseries(x.ctx(), r) == 1 and names(r[0]) == [('World', '1'), ('Trilogy', '1')]
    x.w.clear(); r = mk(); x.settle('1', 'A', [['World', '1'], ['Trilogy', '1']], [['World', ''], ['Trilogy', '1']]); assert S.fill_from_subseries(x.ctx(), r) == 0 and not x.w and names(r[0])[0] == ('World', None)


def test_subseries_that_follows(x):
    mk = lambda: [R(str(i), f'B{i}', [('World', str(i)), ('First', str(i))], year=2000 + i) for i in (1, 2, 3)] + [R('4', 'D', [('World', None), ('Second', '1')], year=2010)]
    r = mk(); assert S.fill_from_subseries(x.ctx(), r) == 1 and names(r[3])[0] == ('World', '4')
    x.w.clear(); r = mk(); x.settle('4', 'D', [['World', '4'], ['Second', '1']], [['World', ''], ['Second', '1']]); assert S.fill_from_subseries(x.ctx(), r) == 0 and not x.w and names(r[3])[0] == ('World', None)


def test_first_series(x, monkeypatch):
    import first_run as FR
    monkeypatch.setattr(FR, 'series_plan', lambda *a: {'4': ([('Dangerous Damsels', ''), ("Love's Academic", '1')], 'as the others')}); r = _records(); assert S.first_series1323(x.ctx(), r) == 1 and len(r[2]['series']) == 2
    x.w.clear(); r = _records(); x.settle('4', 'The Field Guide to Love', [['Dangerous Damsels', '4'], ["Love's Academic", '1']], [["Love's Academic", '1']]); assert S.first_series1323(x.ctx(), r) == 0 and not x.w and len(r[2]['series']) == 1


@pytest.mark.parametrize('held', [False, True])
def test_the_shared_way_of_the_other_steps(x, held):
    """tidy, duplicates and folder only write with it."""
    r = R('1', 'A', [('S', '1')]); held and x.settle('1', 'A', [['S', '2']], [['S', '1']]); assert S.put_series1900(x.ctx(), r, [{'name': 'S', 'sequence': '2'}], 'series_spelling') == (None if held else [{'name': 'S', 'sequence': '2'}])
    import inspect, re
    for f in (S.tidy_series_entries, S.drop_duplicate_series, S.drop_folder_only_series, S.first_series1323, S.fill_folder_series, S.fill_folder_numbers, S.fill_from_subseries): s = inspect.getsource(f); assert 'put_series1900(' in s and not re.search(r"abs_update'?\]?\(", s), f


@pytest.mark.parametrize('held', [False, True])
def test_a_series_for_an_ebook_without_one(x, monkeypatch, held):
    it = {'id': '4', 'media': {'metadata': {'title': 'The Field Guide', 'series': []}, 'tags': []}}; monkeypatch.setattr(E, 'full', lambda i: it); st = {}
    held and x.settle('4', 'The Field Guide', [['Damsels', '4']], []); assert E.give_series883('L_4', it, [('Damsels', '4')], 'series_x', False, st, 'why') is (not held)
    assert it['media']['metadata'].get('seriesName') == (None if held else 'Damsels #4') and st == ({} if held else {'series': 1}) and bool(x.w) != held


def test_every_series_step_of_the_ebooks_asks():
    import inspect, re
    s = inspect.getsource(E)
    for src in ('series_gap1161', 'series_fixed860', 'series_web861', 'audible_series905', 'user_alias870', 'number880', 'first_series1323'): assert len(re.findall(rf"left1900\(.*'{src}'\)", s)) == 1, src
    assert len(re.findall(r"left1900\(.*(?:'series_number859'|\bsrc_)\)", s)) == 2 and "src_ = 'raw_number2205' if bad_ else 'series_number859'" in s  # F2205: number_pass859 writes under one of two names


def test_both_tasks_tell_what_was_written():
    import inspect; assert inspect.getsource(A).count("'written': True, 'report_dir'") == 2


def _writer(held):
    """abs_update of a run: a rule holds the write of the books in held back and still answers True."""
    def f(iid, key, t, up, old, src, tags=None, old_tags=None, extra=None, written=None):
        if iid not in held: written.update(up)
        return True
    return {'abs_update': f, 'written': True, 'dry_run': False}


def test_a_merge_that_was_held_back():
    r = [R(i, f't{i}', [('Instrument Of Omens', i)], '') for i in '12']; m, _ = S.find_merges(r, {}, {'Instrument of Omens'}); assert len(m) == 1
    r[0]['series'] = [{'name': 'Other Omens', 'sequence': '1'}]; m[0]['members'][0].name = 'Other Omens'; r[1]['series'] = [{'name': 'Other Omens', 'sequence': '2'}]
    assert S.apply_merges(_writer({'1'}), m) == 1 and names(r[0]) == [('Other Omens', '1')] and names(r[1]) == [('Instrument of Omens', '2')]


@pytest.mark.parametrize('held', [set(), {'1'}])
def test_a_franchise_series_that_was_held_back(held):
    was = [('Star Wars: Thrawn', '1'), ('Star Wars', '5')]; r = [R('1', 'Thrawn', was, '', authors=['Timothy Zahn'], genres=[], subtitle='')]
    n = S.franchise_books692(_writer(held), r); assert (n, names(r[0]) == was) == ((0, True) if held else (1, False)) and (held or ('Star Wars', None) in names(r[0]))


def test_a_merge_after_which_a_rule_leaves_no_series():
    r = [R(i, f't{i}', [('Instrument Of Omens', i)], '') for i in '12']; m, _ = S.find_merges(r, {}, {'Instrument of Omens'}); r[0]['series'] = [{'name': 'Other Omens', 'sequence': '1'}]; m[0]['members'][0].name = 'Other Omens'
    ctx = {'abs_update': lambda *a, written=None, **k: written.update(series=[]) or True, 'written': True, 'dry_run': False}; S.apply_merges(ctx, m); assert r[0]['series'] == []  # an empty list was written, not nothing


def test_taking_the_last_series_off_is_a_write(x):
    """A step renames a series that was settled away: the write takes it off (as before F1900), it is not skipped."""
    x.settle('4', 'T', [['Damsels', '4']], []); f = lambda old: E.left1900('L_4', [{'name': 'Damsels', 'sequence': '4'}], {'title': 'T', 'series': old}, 'user_alias870'); assert f([{'name': 'Old Damsels Name', 'sequence': '4'}]) == [] and f([]) is None
    import inspect, re; assert not re.search(r'\bnot \(?(?:\w+ := )?left1900\(', inspect.getsource(E))


@pytest.mark.parametrize('was, now, want', [([(BC, '9')], [(BC, '8')], [(BC, '8'), (G, '4')]), ([(G, '4')], [], None)])
def test_a_missing_volume_beside_a_series_a_rule_corrects(shelf, monkeypatch, was, now, want):
    mk, out, ans, asked = shelf; au, eb = company(mk, [('4', 'Soldiers Live', [(BC, '9')], {})])
    for k in ('a_a4', 'e_e4'): ans[A.HC_CACHE[k]['id']] = ('Soldiers Live', [(BC, 9), (G, 4)])
    e = {'t': E.fold('Soldiers Live'), 'by': [], 'was': [list(v) for v in was], 'now': [list(v) for v in now]}; monkeypatch.setattr(SP, 'STATE', {'a_a4': e, 'e_e4': e})
    done = E.sub_series1161(eb, au, False, {}, only={'e_e4'}); assert done == ({'a_a4', 'e_e4'} if want else set()) and (out[-1][1] == want if want else out == [])
