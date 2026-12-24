"""F1264: an e-book's year that only came with the file (a reprint's) gives way to Hardcover's first one, where that is certain."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E

E.A = A


def plan(y, ey, last=('', ''), aud=None, wd=None, ol=None, audio=False, mate=None, q='1', t='Der hohle Turm', **x):
    row = lambda k, au, yy: (k, au, t, 'Ann Example', yy, [('Turm', q)], k)
    ev = {'k': (ey, (wd, ol), aud, last, {'eds': {}, 'own': False, 'trl': True, 'no': (), 'print': None, **x}), 'm': ([], (None, None), None, ('book_year', mate or ''), {'eds': {}, 'own': False, 'trl': False, 'no': ()})}
    return E.two_witnesses919([row('k', audio, y), *([row('m', True, mate)] if mate else [])], ev.get)


TOM = [1896] * 19 + [2018] * 5 + [2009] * 3 + [1950 + n for n in range(32)]


def test_the_three_books():
    assert plan('2021', [2018, 2018, 2022])['k'][0] == '2018'                    # 'Das Herz eines Zwerges'
    assert plan('1999', [1997], print=[1997])['k'][0] == '1997'                  # 'Das Lächeln der Fortuna': the file's imprint
    assert plan('2009', TOM)['k'][0] == '1896' and plan('2009', TOM, ol=1896)['k'][0] == '1896'


def test_what_is_not_certain_stays():
    assert not plan('2014', [1999])                                              # one lone edition ('The Willows at Christmas', 'Activation' 2021 / 2003)
    assert not plan('2013', [2002] + [2008] * 4 + [2020] * 3 + [2010, 2011])     # 'Merle. Das Gläserne Wort'
    assert not plan('2020', [2016, 2017, 2024])                                  # 'Early Years'
    assert not plan('2014', [2000] * 5 + [2014], q='1-3')                        # an omnibus
    assert not plan('2021', [2020, 2020, 2022])                                  # one year apart: an advance entry as well
    assert not plan('2005', [1997] * 3 + [2005])                                 # an edition has it


def test_a_proven_year_stays():
    for s in ('book_year', 'year_imprint1107', 'year_wikidata', 'manual'): assert not plan('2021', [2018, 2018, 2022], last=(s, '2021')), s
    assert not plan('2021', [2018, 2018, 2022], last=('year_hc767', '2021')) and not plan('2021', [2018, 2018, 2022], own=True) and not plan('2021', [2018, 2018, 2022], no=('2018',))
    assert not plan('2021', [2018, 2018, 2022], wd=2021) and not plan('2021', [2018, 2018, 2022], ol=2021)
    assert not plan('2021', [2018, 2018, 2022], aud='2016') and not plan('2021', [2018, 2018, 2022], mate='2015')
    assert not plan('2021', [2018, 2018, 2022], audio=True)                       # audiobooks have their own rules


def test_stable():
    assert not plan('2018', [2018, 2018, 2022], last=('year_pair877', '2018')) and not plan('2018', [2018, 2018, 2022])
    assert not plan('1896', TOM)


def test_the_other_edition_has_that_year_from_a_step():
    """Review: 'no step ever wrote it' counts for every edition with that year: both move together, and the audiobook's own step had found it."""
    row = lambda k, au: (k, au, 'Der hohle Turm', 'Ann Example', '2021', [('Turm', '1')], k); x = {'eds': {}, 'own': False, 'trl': True, 'no': (), 'print': None}
    def both(last): return E.two_witnesses919([row('k', False), row('m', True)], {'k': ([2018, 2018, 2022], (None, None), None, ('', ''), x), 'm': ([], (None, None), None, last, x)}.get)
    assert not both(('book_year', '2021')) and not both(('year_pair877', '2021'))
    assert {k: v[0] for k, v in both(('', '')).items()} == {'k': '2018', 'm': '2018'}                       # both or none


def test_the_real_pass(monkeypatch, tmp_path):
    """Three runs, between them the book's own steps ask for the old year: written once. The imprint counts only when the text is this book's."""
    import json
    from test_f919_two_witnesses import _runs
    page = lambda v: (tmp_path / 'ebook_content.json').write_text(json.dumps({'books': {'l_e': {'v': v, 'yr': {'r': [1997], 'e': [1997]}}}}))
    page('right'); w = _runs(monkeypatch, tmp_path, [('e', '1999')], {'e': {1997: 1}}, lang='German')[0]; assert w[0] == [('e', '1997', 'year_pair877')] and not any(w[1:])
    page('wrong'); assert not any(_runs(monkeypatch, tmp_path, [('e', '1999')], {'e': {1997: 1}}, lang='German', steps=())[0])
    w = _runs(monkeypatch, tmp_path, [('e', '2021'), ('h', '2021')], {'e': {2018: 2, 2022: 1}}, lang='German')[0]; assert sorted(x[:2] for x in w[0]) == [('e', '2018'), ('h', '2018')] and not any(w[1:])
