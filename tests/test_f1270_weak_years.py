"""F1270: wrong years from weak Hardcover entries (year_imprint.settle, year_source.decide, year_order.plan, ebook_meta.imprint_pass1107)."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E, year_imprint as Y, year_source as YS


def D(yr, cur, **k): return (Y.settle(yr, cur, **k) or (None,))[0]


def test_two_early_editions():
    k = dict(ol=[2015], hc=[2015], ey=[2015] * 2 + [2016] * 8 + [2017]); assert D({'c': [2016]}, [2015], **k) == 2016          # The Hanging Tree
    assert D({'c': [2016]}, [2015], **{**k, 'wd': [2015]}) is None is D({'c': [2016]}, [2015], asked=False, **k)                # Wikidata has it / was not asked
    assert D({'c': [2016]}, [2015], **{**k, 'ey': [2015] + [2016] * 8}) is None is D({'c': [2016]}, [2015], **{**k, 'ey': [2015] * 2 + [2016] * 7})


def test_another_book_in_the_entry():
    k = dict(ol=[1995], ey=[1995] * 3 + [2001] * 3); assert D({'c': [2001], 'e': [2001]}, [1995], **k) == 2001                  # Cosmology
    assert D({'c': [2001]}, [1995], **k) is None is D({'c': [2001], 'e': [2001]}, [1995], wd=[1995], **k)


def test_announcements():
    k = dict(hc=[2014], ey=[2012] * 4 + [2013, 2014, 2015], aud=2014); assert D({'p': [2014]}, [2012], **k) == 2014             # Maul
    assert D({'p': [2014]}, [2012], **{**k, 'aud': 2016}) is None is D({'p': [2014]}, [2012], wd=[2012], **k)


def test_the_original_of_a_translation():
    yr = {'c': [2021], 'f': [2021], 't': [2023]}
    assert D(yr, [0], hc=[2023], ey=[2023]) == 2021 and D(yr, [2023], ol=[2023]) == 2021                                        # Yami-hara
    assert D({'c': [2021]}, [2023], hc=[2023], ey=[2023]) is None and D({'f': [2021], 'c': [2021, 2023]}, [2023], hc=[2023], ey=[2023]) is None and D({'f': [2021]}, [2023], hc=[2023], ey=[2023]) is None
    assert D(yr, [2023], wd=[2023]) is None and D({'f': [2021], 'c': [2021]}, [2022], hc=[2022], ey=[2022]) is None   # two years apart: F1840


def test_not_later_than_this_edition():
    yr = {'c': [2018], 'b': [2022], 't': [2022]}; assert D(yr, [2024], ol=[2024], aud=2023) == 2022                             # Reincarnated as the Last of My Kind 4
    assert D(yr, [2024], ol=[2024], hc=[2024], ey=[2024]) is None is D({'c': [2018], 'e': [2018]}, [2024], ol=[2024])


def test_novelization():
    k = dict(wd=[1929], hc=[1998], ey=[1930] * 4 + [1997] * 2 + [1998] * 20); yr = {'c': [1997], 'p': [1982, 1999], 'r': [1998]}
    assert D(yr, [1929], novelized=True, **k) == 1998 and D(yr, [1929], **k) is None                                            # Black Coffee
    assert D({'c': [1930]}, [1929], novelized=True, **k) != 1998
    assert Y.RE_NOVELIZED1270.search('A novelization of the classic play') and not Y.RE_NOVELIZED1270.search('Is the novelization worth reading?')


def test_two_entries_at_wikidata():
    e = lambda q, y, **k: {'q': q, 'l': True, 'y': [y], 's': [], 'lb': ['murder in the mews'], **k}; wd = [e('Q1', 1936), e('Q2', 1937)]; eds = {'ey': [1932] * 2 + [1937] * 34 + [1984] * 6, 'en': True}
    f = lambda w, d: YS.decide(w, 1932, None, None, eds=d, cur='1936')[:2]
    assert f(wd, eds) == (1937, 'year_wikidata') and f(wd[:1], eds)[0] != 1937 or f(wd[:1], eds)[1] != 'year_wikidata'
    assert YS.second1270(wd, 1936, eds) == (1937, 'Q2') and YS.second1270(wd[:1], 1936, eds) is None
    assert YS.second1270(wd, 1936, {**eds, 'ey': [1936] * 10 + [1937] * 34}) is None and YS.second1270(wd, 1936, {'ey': [1937]}) is None


# ---------------------------------------------------------------- the order of a series
@pytest.fixture
def lib(monkeypatch, tmp_path):
    """books: (id, number, year, {'hc': Hardcover's answer, 'wd': Wikidata's years or None = not asked, 'yr': imprint, 'audio': 1})."""
    S = {'last': {}, 'out': []}; bk = []
    monkeypatch.setattr(YS, 'CACHE', {}); monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'Dark Blade'})
    for n, v in dict(HC_CACHE={}, YEAR_IMPRINT1107={}, YEAR_PAIR877={}, RESULTS={}, SOURCE_STATE={}, MANUAL_FIELDS={}, _UNDONE_VAL={}, SCRIPT_DIR=str(tmp_path), LIBRARY_IDS=['a'], DRY_RUN=False, user_year666=lambda *a, **k: False,
                     journal_last=lambda k, f: S['last'].get((k, f)), hc_facts=lambda k: A.HC_CACHE.get(k) or {}, origin_year851=lambda *a, **k: None).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(YS, 'cached', lambda k: YS.CACHE.get(k) or {}); monkeypatch.setattr(YS, 'budget_left', lambda: 0)
    monkeypatch.setattr(YS, 'lookup', lambda k, *a, **kw: (S.get('live', {}).get(k) or YS.CACHE.get(k) or {}, None)); monkeypatch.setattr(YS, 'author_lang723', lambda n, live=True: S.get('lang', ''))
    monkeypatch.setattr(E, 'full', lambda i: next(b for _, b in bk if b['id'] == i)); content = {}

    def upd(i, k, t, up, em, src, **kw): S['out'].append((i, up['publishedYear'])); S['last'][(k, 'publishedYear')] = {'source': src, 'old': em.get('publishedYear'), 'new': up['publishedYear']}; em.update(up); return True
    monkeypatch.setattr(A, 'abs_update', upd)

    def add(i, q, y, hc=None, wd=(), yr=None, audio=0, lang='English', tags=()):
        l = 'a' if audio else 'e'; k = f'{l}_{i}'; name = f'Volume {i.strip("ae")} Story'
        bk.append((l, {'id': i, 'path': f'/x/{"audiobooks" if audio else "ebooks"}/Ann Quill/Dark Blade/{q} - {name}', 'media': {'tags': list(tags), 'duration': 9 if audio else None, 'metadata': {
            'title': name, 'authorName': 'Ann Quill', 'seriesName': f'Dark Blade #{q}', 'publishedYear': y, 'language': lang, 'genres': []}}}))
        if hc: A.HC_CACHE[k] = {'id': 900 + int(q), 'y': min(hc), 'ey': hc}
        if wd is not None: YS.CACHE[k] = {'wd': [{'q': 'Q1', 'l': True, 'y': list(wd), 's': []}] if wd else [], 'ol': None}
        if yr: content[k] = {'yv': Y.VERSION, 'v': 'right', 'yr': yr}
        (tmp_path / 'ebook_content.json').write_text(json.dumps({'books': content}))

    def run(): S['out'].clear(); E.imprint_pass1107(bk, False, {}); return sorted(S['out'])
    S.update(add=add, run=run, books=bk); return S


def dark(lib, y1='2021', yr1={'c': [2018]}, **k):
    lib['add']('e1', 1, y1, hc=[2021], yr=yr1, **k); lib['add']('a1', 1, y1, hc=[2021], audio=1)
    lib['add']('e2', 2, '2018', hc=[2018], yr={'c': [2018]}); lib['add']('e3', 3, '2019', hc=[2019], wd=[2019])


def test_the_order_and_the_imprint(lib):
    dark(lib); assert lib['run']() == [('a1', '2018'), ('e1', '2018')]                                                          # Darkblade 1: both editions
    assert lib['run']() == [] and A.imprint_year1107('e_e1', 'Volume 1 Story', '2018') == '2018'                                # no other step moves it
    lib['books'][:] = lib['books'][:2]; assert lib['run']() == [] and A.imprint_year1107('e_e1', 'Volume 1 Story', '2018') == '2018'   # the witnesses have left the library


def test_a_broken_order_alone_proves_nothing(lib):
    dark(lib, yr1=None); assert lib['run']() == []


def test_story_time_stays(lib):
    dark(lib, yr1={'c': [2021]}); assert lib['run']() == []                                                                     # Chalion: the page has the late year, too


def test_wikidata_stays(lib):
    dark(lib, wd=[2021]); assert lib['run']() == []


@pytest.mark.parametrize('how', ['lock', 'manual', 'undone', 'not asked'])
def test_yours_stays(lib, how):
    dark(lib, tags=['lock_year'] if how == 'lock' else (), wd=None if how == 'not asked' else ())
    if how == 'manual': A.MANUAL_FIELDS['e_e1'] = {'publishedYear': '2021'}
    if how == 'undone': A._UNDONE_VAL[('e_e1', 'publishedYear')] = {'2018'}
    if how == 'not asked': YS.CACHE.pop('a_a1')
    assert lib['run']() == []


def test_a_late_reprints_page(lib):
    lib['add']('e1', 1, '1916', wd=[1916]); lib['add']('e2', 2, '1940', wd=[1940]); lib['add']('e3', 3, '1929', hc=[1929, 2025], yr={'c': [2015]}); lib['add']('e4', 4, '2016', wd=[2016])
    assert lib['run']() == []                                                                                                   # The Courts of the Morning


def test_the_first_printing(lib):
    k = {'hc': [2014] * 3 + [2017] * 6, 'yr': {'c': [2016], 'r': [2017]}}
    lib['add']('e1', 1, '2009', wd=[2009]); lib['add']('e2', 2, '2015', wd=[2015]); lib['add']('e3', 3, '2014', **k); YS.CACHE['e_e3']['ol'] = {'y': 2017}
    assert lib['run']() == [('e3', '2017')] and lib['run']() == []                                                              # The Final Day


def test_the_entry_is_gone(lib):
    for q in (1, 2): lib['add'](f'e{q}', q, str(2018 + q), wd=[2018 + q])
    lib['add']('e3', 3, '2014', hc=[2022, 2024, 2024, 2025]); lib['last'][('e_e3', 'publishedYear')] = {'source': 'year_wikidata', 'old': '2024', 'new': '2014'}
    assert lib['run']() == [('e3', '2022')] and lib['run']() == []                                                              # A Journey of Two Lifetimes
