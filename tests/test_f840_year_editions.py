"""F840: Hardcover's clear main year against a Wikidata year; unclear = the year stays; the shared answers index; a later volume and the series entry."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
YS = A.YS
def eds(ey, tr=False, ln=False, en=True): return {'ey': [y for y, n in ey.items() for _ in range(n)], 'tr': tr, 'ln': ln, 'en': en}
def wd(y, **k): return [{'q': 'Q1', 'l': True, 'y': [y], 's': [], **k}]


def test_decide_with_editions():
    for wy, ey, want in ((1977, {1985: 60}, 1985), (2008, {2014: 1, 2019: 31, 2020: 5}, 2019), (1996, {1998: 11, 2002: 1, 2010: 1, 2012: 2, 2013: 1}, 1998), (1976, {1975: 1, 1977: 25, 2009: 1}, 1977),
                         (2007, {2002: 5, 2007: 2, 2017: 1, 2019: 1}, 2002), (2010, {2003: 3}, 2003)):
        assert YS.decide(wd(wy), None, None, eds=eds(ey))[:2] == (want, 'year_hc_ed840'), (wy, ey)
    for wy, ey in ((1951, {1952: 2, 1953: 58}), (2005, {2005: 1, 2006: 17}), (1994, {1993: 10, 2011: 1}), (1843, {1990: 5}), (2015, {2014: 1, 2015: 44}), (1997, {1994: 1, 1997: 2, 2002: 3})):
        assert YS.decide(wd(wy), None, None, eds=eds(ey))[0] == wy, (wy, ey)
    assert YS.decide(wd(2022), None, {'y': 2022}, eds=eds({2018: 6, 2022: 5}))[0] == 2022          # Open Library knows it too
    assert YS.decide(wd(2004), None, None, eds=eds({2013: 5}, ln=True))[0] == 2004                 # a light novel's original
    assert YS.decide(wd(1999), None, None, eds=eds({1997: 58}, en=False))[0] == 1999
    y, _, why = YS.decide(wd(2015), None, None, eds=eds({2017: 9}, tr=None)); assert y is None and '2017' in why
    assert YS.decide(wd(2015), None, None, eds=eds({2017: 9}, tr=True))[0] is None                # the original may be 2015
    assert YS.decide(wd(2015), None, None)[0] == 2015


def test_31_december_is_a_real_day():
    b = lambda ds, ry: A.hc_result({'editions': [{'release_date': d} for d in ds], 'release_year': ry}, 'x')
    r = b(['2025-12-31'] * 3, 2025); assert (r['year'], r['edition_years']) == (2025, [2025] * 3)   # Nightmare Realm Summoner 2
    r = b(['2018-01-01'] * 5 + ['2018-12-31'] * 16 + ['2019-01-21'] * 3, 2018); assert r['year'] == 2018 and r['edition_years'].count(2018) == 21   # The Fork, the Witch, and the Worm
    assert b(['2019-11-18'] + ['2020-09-15'] * 24, 2019)['year'] == 2020   # a lone early edition: F828


def test_unclear_stays():
    d = lambda cur, wy, ey, ol, **k: YS.decide(wd(wy), None, {'y': ol}, eds=eds(ey, **k), cur=cur)[:2]; M = {1990: 8, 2009: 1, 2010: 1}
    assert all(d(c, 1991, M, 1990) == (1990, 'year_hc_ed840') for c in ('1990', '1991', '2013', ''))  # Magic's Price: decided since F919 (no edition is of 1991)
    M = {**M, 1991: 1}; assert d('1990', 1991, M, 1990) == (None, 'unclear840')                      # one edition of Wikidata's year
    assert d('1991', 1991, M, 1990)[0] == 1991 and d('2013', 1991, M, 1990)[0] == 1991 and d('', 1991, M, 1990)[0] == 1991
    assert d('1990', 1991, M, 1991)[0] == 1991 and d('1990', 1991, M, None)[0] == 1991               # Open Library does not say 1990
    n = {1997: 5, 1998: 17, 1999: 38}
    assert YS.decide(wd(1999, dy=1998), None, None, eds=eds(n))[0] == 1999                           # Stardust: the description names the comic
    assert YS.decide(wd(1969, dy=1965), None, None, eds=eds({1965: 36, 1999: 1}))[0] == 1965         # The Looking Glass War
    assert YS.decide(wd(1969, dy=1965), None, None)[0] == 1965


def test_year690_unclear_is_kept(monkeypatch):
    monkeypatch.setattr(A, '_EY840', {}); monkeypatch.setattr(A, 'UNCLEAR840', set()); monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 7, 'ey': [2017] * 9}}); monkeypatch.setattr(A, 'user_year666', lambda *a, **k: False)
    monkeypatch.setattr(YS, 'ENABLED', True); monkeypatch.setattr(YS, 'lookup', lambda *a, **k: ({'wd': wd(2015)}, False)); w = []
    f = lambda y, c: A.year690('i', 'k', 'T', {'publishedYear': y, 'language': 'English'}, [], ['T'], ['B C'], None, None, True, update=lambda *a: w.append(a[3]) or True, contributions=c)
    tr = [{'contribution': 'Translator'}]
    assert f('2016', tr) is False and 'k' in A.UNCLEAR840 and not w                                  # no Hardcover step may write the translation's 2017 either
    A.UNCLEAR840.clear(); assert f('', tr) is False and not A.UNCLEAR840                             # nothing stands there: Hardcover / Audible decide
    assert f('2016', []) is True and w == [{'publishedYear': '2017'}]


def test_index_after_a_second_load(monkeypatch, tmp_path):
    import json
    s = YS.sig(['Finders Keepers'], ['Stephen King']); (tmp_path / 'year_cache.json').write_text(json.dumps({'e1': {'sig': s, 'wd': wd(2015), 'wd_ts': 1}}))
    for n, v in (('CACHE', {}), ('_SIG815', {}), ('_SIG_FULL840', [True]), ('_CACHE_FILE', [None]), ('_DIRTY', [False])): monkeypatch.setattr(YS, n, v)
    YS.load(str(tmp_path)); YS._SIG815['other'] = 'x'                                               # a live answer came first
    assert YS.lookup('a1', ['Finders Keepers'], ['Stephen King'], live=False)[0]['wd'] == wd(2015)


def test_editions_of_the_same_title_and_the_twin(monkeypatch):
    import ebook_meta as E
    s = YS.sig(["Nerilka's Story"], ['Anne McCaffrey']); v = YS.sig(['Mushoku Tensei, Vol. 5'], ['Rifujin'])
    monkeypatch.setattr(YS, 'CACHE', {'a': {'sig': s, 'wd': wd(1985)}, 'e': {'sig': s, 'wd': wd(1985)}, 'L_v': {'sig': v, 'wd': wd(2014)}})
    monkeypatch.setattr(A, '_EY840', {}); monkeypatch.setattr(A, 'HC_CACHE', {'a': {'id': 1}, 'e': {'id': 2, 'ey': [1986] * 8}, 'x': {}}); monkeypatch.setattr(A, 'HC_PREFETCH', {})
    assert A.eds840('a', 'T', [], 'English')['ey'] == [1986] * 8 and A.eds840('n', 'T', [], 'English') is None
    m = {'title': 'Mushoku Tensei, Vol. 5', 'authorName': 'Rifujin', 'language': 'English'}; monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setattr(A, 'RESULTS', {})
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739('/b/R/M/05 - V')): ('L', {'id': 'v', 'media': {'metadata': m}})}); monkeypatch.setattr(E, 'same_book', lambda *a, **k: (True, ''))
    assert E.twin_year766(dict(m, authors=[{'name': 'Rifujin'}]), '/b/R/M/05 - V')[0] is None and YS.CACHE['L_v']['wd']   # the series' first year does not come back through the twin
    YS.CACHE['L_v']['wd'][0]['lb'] = ['mushoku tensei 5']; assert E.twin_year766(dict(m, authors=[{'name': 'Rifujin'}]), '/b/R/M/05 - V')[0] == '2014'


def test_shared_index_and_volume(monkeypatch):
    s = YS.sig(['Finders Keepers'], ['Stephen King']); v = YS.sig(['Mushoku Tensei, Vol. 5'], ['Rifujin'])
    monkeypatch.setattr(YS, 'CACHE', {'e1': {'sig': s, 'wd': wd(2015), 'wd_ts': 1}, 'm5': {'sig': v, 'wd': wd(2014), 'wd_ts': 1}, 'm6': {'sig': v, 'wd': wd(2016, lb=['mushoku tensei 5']), 'wd_ts': 1}})
    monkeypatch.setattr(YS, '_SIG815', {'other': 'x'}); monkeypatch.setattr(YS, '_SIG_FULL840', [False])   # one live answer had filled the index first
    assert YS.lookup('a1', ['Finders Keepers'], ['Stephen King'], live=False)[0]['wd'] == wd(2015)
    assert YS.lookup('m5', ['Mushoku Tensei, Vol. 5'], ['Rifujin'], live=False)[0]['wd'] == [] and YS.CACHE['m5']['wd']
    assert YS.lookup('m6', ['Mushoku Tensei, Vol. 5'], ['Rifujin'], live=False)[0]['wd']


def test_eds_of_the_other_copy(monkeypatch):
    monkeypatch.setattr(A, '_EY840', {}); monkeypatch.setattr(A, 'HC_CACHE', {'a': {'id': 7}, 'e': {'id': 7, 'ey': [2015] * 4}, 'x': {}}); monkeypatch.setattr(A, 'HC_PREFETCH', {7: {'contributions': [{'contribution': 'Translator'}]}})
    assert A.eds840('a', 'T', ['Fantasy'], 'English') == {'ey': [2015] * 4, 'hy': None, 'tr': True, 'ln': False, 'en': True, 'all': {2015}, 'rec': set()} and A.eds840('x', 'T', [], None) is None


def test_recheck_once_and_lies_sleeping(monkeypatch):
    import ebook_meta as E
    E.A = A; monkeypatch.setattr(A, '_EY840', {}); monkeypatch.setattr(A, 'HC_CACHE', {'L_i': {'id': 7, 'ey': [1985] * 9}}); monkeypatch.setattr(A, 'HC_PREFETCH', {}); monkeypatch.setattr(YS, 'CACHE', {'L_i': {'sig': 's', 'wd': wd(1977)}})
    it = lambda y: {'id': 'i', 'media': {'metadata': {'title': "Ender's Game", 'publishedYear': y, 'genres': ['Science Fiction'], 'language': 'English'}}}
    assert E.veto_due840('L', it('1977')) and not E.veto_due840('L', it('1985')) and not E.veto_due840('L', it(None))
    assert YS.decide(wd(2018), 2016, {'y': 2016}, eds=eds({2016: 1, 2018: 9}))[0] == 2018 and YS.decide(wd(2000), 1998, {'y': 1998}, eds=eds({1998: 3, 2000: 2}))[0] == 1998


def test_f919_every_entry_and_recording(monkeypatch):
    """The years of every Hardcover entry and Audible's releases of the same title + author."""
    S = {'a': {'sig': 't | x'}, 'e': {'sig': 't | x'}, 'o': {'sig': 'u | x'}}; monkeypatch.setattr(YS, 'cached', lambda k: S.get(k, {})); monkeypatch.setattr(A, 'HC_PREFETCH', {}); monkeypatch.setattr(A, '_EY840', {})
    monkeypatch.setattr(A, 'HC_CACHE', {'a': {'id': 7, 'ey': [2013]}, 'e': {'id': 8, 'ey': [2012] * 7}, 'o': {'id': 9, 'ey': [1999]}}); monkeypatch.setattr(A, 'RESULTS', {'a': {'compare': {'Jahr': ['2013', '2014']}}, 'o': {'compare': {'Jahr': ['', '1990']}}, 'e': {}, 'q': None})
    e = A.eds840('e', 'T', [], 'English'); assert e['ey'] == [2012] * 7 and e['all'] == {2012, 2013} and e['rec'] == {2014}
    assert YS.contradicted919(2013, e, 2012) is None and YS.contradicted919(2014, e, 2012) is None and YS.contradicted919(2015, e, 2012) == 2012
