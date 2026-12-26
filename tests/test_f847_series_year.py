"""F847: the volumes around a book are the second witness for its year."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
Y = A.YS.series_year847


def test_rule():
    assert Y('2011', '1933', '1934', 1934, [1933] * 4 + [1934] * 8)[0] == '1934'                 # Murder on the Orient Express
    assert Y('2011', '1952', '1982', 1952, [1952] * 2 + [1953] * 10)[0] == '1953'                # Second Foundation: the majority
    assert Y('2014', '2007', '2008', 2007, [2007] + [2008] * 9) is None                          # one lone edition of the main year: unclear
    assert Y('1934', '1933', '1934', 1934, [1934] * 5) is None                                   # already between its neighbours
    assert Y('2016', '2002', '1999', 2002, [2002] * 5) is None and Y('2016', None, '2003', 2002, [2002] * 5) is None
    assert Y('2016', '2002', '2003', 1990, [1990] * 5) is None                                   # Hardcover contradicts the series too
    assert Y('2026', '2023', '2023', 2026, [2026], '2023')[0] == '2023'                          # Mark of the Fool 3
    assert Y('2026', '2023', '2023', 2026, [2026], None) is None and Y('2026', '2023', '2023', 2026, [2026] * 3, '2023') is None
    assert Y('1974', '1996', '1998', 1974, [1974] * 9) is None                                   # an old first book in a later series


def test_step(monkeypatch):
    it = lambda i, q, y, g=(): {'id': i, 'media': {'metadata': {'title': i, 'seriesName': f'Umbrella, S #{q}' if q == 1 else f'S #{q}, Umbrella', 'publishedYear': y, 'genres': list(g)}, 'tags': []}}
    items = {x['id']: x for x in (it('a', 1, '1933'), it('b', 2, '2011'), it('c', 3, '1934'))}; wr = []; last = {}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: items[i]); monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'umbrella', 's'})
    monkeypatch.setattr(A, 'HC_CACHE', {'L_b': {'id': 1, 'y': 1934, 'ey': [1933] * 4 + [1934] * 8}}); monkeypatch.setattr(A, 'journal_last', lambda k, f: last.get(k))
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, o, s, **kw: wr.append((i, u, s)) or True)
    run = lambda: (wr.clear(), E.series_years847([('L', x) for x in items.values()], {}, False), list(wr))[2]
    last['L_b'] = {'source': 'year_wikidata', 'new': '2011', 'old': ''}; assert run() == []      # a proven year stays
    items['b']['media']['tags'] = ['lock_year']; last.clear(); assert run() == []; items['b']['media']['tags'] = []
    items['b']['media']['metadata']['genres'] = ['Light Novel']; assert run() == []; items['b']['media']['metadata']['genres'] = []
    assert run() == [('b', {'publishedYear': '1934'}, 'year_series847')]
    assert run() == []                                                                           # second run: no change


def _env(mp, tmp_path, rows, items, hc):
    import json
    f = tmp_path / 'changes.jsonl'; f.write_text('\n'.join(json.dumps(dict({'run': 'r', 'item': 'i', 'ts': str(n), 'field': 'publishedYear', 'dry_run': False}, **r)) for n, r in enumerate(rows)), encoding='utf-8')
    its = {x['id']: x for x in items}; wr = []
    mp.setattr(A, 'CHANGES_FILE', str(f)); mp.setattr(E, '_YEARJ847', {}); mp.setattr(A, '_undone_ids', lambda: set()); mp.setattr(E, 'A', A); mp.setattr(E, '_AUDIO_BY750', {})
    mp.setattr(E, 'full', lambda i: its[i]); mp.setattr(E, 'lib_series_names732', lambda l: set()); mp.setattr(A, 'HC_CACHE', hc); mp.setattr(A, 'MANUAL_FIELDS', {})
    last = {r['key']: r for r in rows}; mp.setattr(A, 'journal_last', lambda k, f: last.get(k)); mp.setattr(A, 'user_year666', lambda *a: False); mp.setattr(A.YS, 'CACHE', {})
    mp.setattr(A, 'abs_update', lambda i, k, t, u, o, s, **kw: wr.append((i, u['publishedYear'], s)) or True)
    return lambda: (wr.clear(), E.series_years847([('L', x) for x in items], {}, False), list(wr))[2]


def _it(i, q, y): return {'id': i, 'media': {'metadata': {'title': i, 'seriesName': f'S #{q}', 'publishedYear': y, 'genres': []}, 'tags': []}}


LONE = {'L_b': {'id': 1, 'y': 2026, 'ey': [2026]}}
RAISED = {'key': 'L_b', 'source': 'year_hc767', 'old': '2023', 'new': '2026'}


def test_before_after_a_move(monkeypatch, tmp_path):
    vol = lambda: [_it('a', 2, '2023'), _it('b', 3, '2026'), _it('c', 4, '2023')]; ok = [('b', '2023', 'year_series847')]
    assert _env(monkeypatch, tmp_path, [RAISED], vol(), LONE)() == ok
    # a move of the file: the old value of 'ebook_moved803' is the FILE's year (2022 here), never the year before
    assert _env(monkeypatch, tmp_path, [RAISED, dict(RAISED, source='ebook_moved803', old='2022')], vol(), LONE)() == ok
    assert _env(monkeypatch, tmp_path, [dict(RAISED, source='ebook_moved803')], vol(), LONE)() == []
    # put right by the series, ABS read the file again: the corrected year comes back
    assert _env(monkeypatch, tmp_path, [RAISED, dict(RAISED, source='year_series847', old='2026', new='2023')], vol(), LONE)() == ok


def test_novella_may_come_later(monkeypatch, tmp_path):
    assert _env(monkeypatch, tmp_path, [RAISED], [_it('a', 2, '2023'), _it('b', 2.5, '2026'), _it('c', 3, '2023')], LONE)() == []


def test_proven_years_stay(monkeypatch, tmp_path):
    vol = lambda: [_it('a', 1, '1933'), _it('b', 2, '2011'), _it('c', 3, '1934')]; hc = {'L_b': {'id': 1, 'y': 1934, 'ey': [1934] * 9}}
    assert _env(monkeypatch, tmp_path, [], vol(), hc)() == [('b', '1934', 'year_series847')]
    assert _env(monkeypatch, tmp_path, [{'key': 'L_b', 'source': 'ebook_twin725', 'old': '', 'new': '2011'}], vol(), hc)() == []     # the audiobook's verified year: the twin step writes it back
    run = _env(monkeypatch, tmp_path, [], vol(), hc); monkeypatch.setattr(A.YS, 'CACHE', {'L_b': {'wd': [{'y': 2011}]}}); assert run() == []
    run = _env(monkeypatch, tmp_path, [], vol(), hc); monkeypatch.setattr(E, 'twin_year766', lambda em, p: ('2011', 'year_hc_ol', '')); assert run() == []


def test_hardcover_does_not_raise_it_again(monkeypatch, tmp_path):
    fixed = dict(RAISED, source='year_series847', old='2026', new='2023'); hc = {'year': 2026, 'edition_years': [2026] * 3}  # F2326: three editions
    monkeypatch.setattr(E, 'hc_year767', lambda h, em: '2026'); monkeypatch.setattr(E, 'twin_year766', lambda em, p: (None, None, ''))
    step = lambda y: (lambda wr: (E.year_step766('b', 'L_b', {'title': 'b', 'publishedYear': y}, set(), '', hc), wr))([])[0]
    for rows in ([RAISED, fixed], [RAISED, fixed, dict(RAISED, source='ebook_moved803', old='2026', new='2023')]):      # also after a move wrote it back
        _env(monkeypatch, tmp_path, rows, [], {}); assert step('2023') is False
    _env(monkeypatch, tmp_path, [RAISED, fixed], [], {}); assert step('2022') is True          # another year than ours: Hardcover decides
    _env(monkeypatch, tmp_path, [RAISED, fixed], [], {}); monkeypatch.setattr(E, 'twin_year766', lambda em, p: ('2024', 'year_wikidata', 'x')); assert step('2023') is True      # proven later


def test_dry_writes_nothing(monkeypatch, tmp_path):
    _env(monkeypatch, tmp_path, [RAISED], its := [_it('a', 2, '2023'), _it('b', 3, '2026'), _it('c', 4, '2023')], LONE)
    monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'abs_update', lambda *a, **k: 1 / 0); assert E.series_years847([('L', x) for x in its], {}, True) == 1
