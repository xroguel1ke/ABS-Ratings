"""F1050: an edition label does not make Hardcover's year weak when the entry carries the first editions too."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, year_source as YS

LABEL = "edition / franchise label 'Star Wars Legends'"
EY = [2005] * 11 + [2006, 2025]
D = lambda hy, oy, weak, ey: YS.decide([], hy, {'y': oy}, 2026, weak, {'ey': ey} if ey is not None else None)[:2]


def test_dark_lord(): assert D(2005, 1998, LABEL, EY) == (2005, 'year_hc_ed840')


def test_reprint_entries_and_other_weak_matches_as_before():
    for a in ((2011, 1998, LABEL, [2011]), (2011, 1998, LABEL, None), (2011, 1998, LABEL, [2009, 2011]), (2011, 1998, LABEL, [2011, 2012]), (2011, 1998, LABEL, [2011] * 4), (2012, 2006, 'a foreign-language edition', [2012, 2012, 2012, 2014]),
              (2022, 2021, '1 ratings', [2022, 2022, 2022, 2023])):
        assert D(*a) == (a[1], 'year_ol697'), a
    assert D(2005, 2005, LABEL, EY) == (2005, 'year_hc_ol')


@pytest.mark.parametrize('src,hct,ey,new', [('year_ol697', 'Dark Lord: Star Wars Legends', EY, '2005'), ('manual', 'Dark Lord: Star Wars Legends', EY, None), ('year_ol697', 'Dark Lord', EY, None), ('year_ol697', 'Dark Lord: Star Wars Legends', [2005, 2006], None)])
def test_the_library_pass_corrects_what_the_old_rule_wrote(monkeypatch, tmp_path, src, hct, ey, new):
    k = 'L_i1'; out = []; monkeypatch.setattr(A, "REPORT_DIR", str(tmp_path))
    for n, v in (('ONLY_ITEMS', []), ('DONE690', set()), ('HC_CACHE', {k: {'id': 1, 't': hct, 'y': 2005, 'ey': ey}}), ('_EY840', {}), ('RESULTS', {}), ('LISTING690', {k: {'id': 'i1', 'title': 'Dark Lord', 'authors': ['James Luceno'], 'year': '1998', 'tags': [], 'added': 0, 'genres': [], 'language': 'English'}}),
                 ('journal_last', lambda key, f: {'source': src, 'new': '1998'}), ('user_year666', lambda *a: False), ('origin_year851', lambda *a: None)): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(YS, 'ENABLED', True); monkeypatch.setattr(YS, 'LIBRARY_WRITES', True); monkeypatch.setattr(YS, 'save', lambda: None); monkeypatch.setattr(YS, 'wd_backfill809', lambda: 0)
    monkeypatch.setattr(A.net_guard, 'any_down', lambda: False); monkeypatch.setattr(YS, 'lookup', lambda *a, **q: ({'wd': [], 'ol': {'y': 1998, 't': 'Dark Lord'}}, False))
    A.year_backfill690(lambda iid, key, title, up, meta, source: out.append((up['publishedYear'], source)) or True)
    assert out == ([(new, 'year_hc_ed840')] if new else [])
