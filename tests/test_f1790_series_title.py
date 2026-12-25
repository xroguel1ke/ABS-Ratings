"""F1790: Audible's title is only the series' name, the book's own title stands in its subtitle ('The Dragon's Blade' #1-#3, new on 2026-12-25)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_series as Q

F = Q.bare_title1790
DB = lambda n: [{'name': "Dragon's Blade", 'sequence': n}]


def test_the_three_volumes():
    assert F("The Dragon's Blade", DB('1'), "The Dragon's Blade", 'The Reborn King', 'The Reborn King') == 'The Reborn King'
    assert F("The Dragon's Blade", DB('2'), "The Dragon's Blade", 'Veiled Intentions', 'Veiled Intentions, Volume 2') == 'Veiled Intentions'
    assert F("The Dragon's Blade", DB('3'), "The Dragon's Blade", 'The Last Guardian', 'The Last Guardian, Book 3') == 'The Last Guardian'
    # the stock: the number the tool had given it, Hardcover's title as the second witness
    assert F("The Dragon's Blade, Vol. 1", DB('1'), "The Dragon's Blade", 'The Reborn King', 'The Reborn King') == 'The Reborn King'
    assert F("The Dragon's Blade", DB('3'), "The Dragon's Blade", 'The Last Guardian', None, 'The Last Guardian') == 'The Last Guardian'
    assert F("The Dragon's Blade", DB('3'), "The Dragon's Blade", 'The Last Guardian', None, "The Dragon's Blade: The Last Guardian") == 'The Last Guardian'


def test_one_witness_is_no_proof():
    assert F("The Dragon's Blade, Vol. 2", DB('2'), "The Dragon's Blade", 'Veiled Intentions') is None
    assert F("The Dragon's Blade", DB('2'), "The Dragon's Blade", None, 'Veiled Intentions, Volume 2') is None
    assert F("The Dragon's Blade", DB('2'), "The Dragon's Blade", 'Another Name', 'Veiled Intentions, Volume 2') is None


def test_what_stays():
    s = lambda n, q: [{'name': n, 'sequence': q}]
    assert F('Sapiens', s('Sapiens', '1'), 'Sapiens', 'Sapiens', 'A Brief History of Humankind', 'Sapiens: A Brief History of Humankind') is None
    assert F('Beware of Chicken', s('Beware of Chicken', '1'), 'Beware of Chicken', 'Beware of Chicken', 'A Xianxia Cultivation Novel') is None
    # the light novels' form: Audible's title has the number
    assert F('The Faraway Paladin: Volume 2', s('The Faraway Paladin', '2'), 'The Faraway Paladin: Volume 2', 'The Archer of Beast Woods', 'The Archer of Beast Woods') is None
    # the title is the book's own already, another number, no number, a label as the folder's title
    assert F('Land of Pain', s('Dragon Heart', '9'), 'Dragon Heart', 'Land of Pain', 'Land of Pain') is None
    assert F("The Dragon's Blade, Vol. 4", DB('1'), "The Dragon's Blade", 'The Reborn King', 'The Reborn King') is None
    assert F("The Dragon's Blade", DB(None), "The Dragon's Blade", 'The Reborn King', 'The Reborn King') is None
    assert F("The Dragon's Blade", DB('1-3'), "The Dragon's Blade", 'The Reborn King', 'The Reborn King') is None
    assert F("The Dragon's Blade", DB('2'), "The Dragon's Blade", 'Book 2', 'Book 2') is None
    assert F('Portal to Nova Roma', s('Portal to Nova Roma', '3'), 'Portal to Nova Roma', 'Portal to Nova Roma - The Rhine, Book 3', 'The Rhine') is None


# ------------------------------------------------------------------------------------------------- review: the real book step and the stock
from test_shadow_p1 import run_book, last, _product
VOL = {'1': ('The Reborn King', 'The Reborn King'), '2': ('Veiled Intentions', 'Veiled Intentions, Volume 2'), '3': ('The Last Guardian', 'The Last Guardian, Book 3')}


def _step(n, title, sub=None, new=True, tags=(), hc=None):
    own, asub = VOL[n]; asin = f'B0F1790{n}{len(title):02d}'
    p = _product(asin, "The Dragon's Blade", ['Michael R. Miller'], ['Dave Cruse'], 900, sub=asub, series=[("Dragon's Blade", n, 'S1790')])
    md = {'title': title, 'subtitle': sub, 'authors': [{'name': 'Michael R. Miller'}], 'narrators': ['Dave Cruse'], 'asin': asin, 'series': [{'id': 's', 'name': "Dragon's Blade", 'sequence': n}]}
    return run_book(f"Michael R. Miller/Dragon's Blade/0{n} - {own} {{Dave Cruse}}", md, p, new=new, hc=hc)


def test_book_step_from_every_starting_title():
    hc = {'id': 1, 'slug': 'x', 'url': 'https://hardcover.app/books/x', 'source': 'search', 'title': 'The Last Guardian', 'authors': ['Michael R. Miller'], 'rating': 4.0, 'count': 4,
          'series': [{'name': "The Dragon's Blade", 'sequence': '3'}], 'genre_votes': None, 'year': 2018, 'edition_years': [], 'contributions': []}
    for n, (own, asub) in VOL.items():
        for start in (f"The Dragon's Blade: {own}", own, "The Dragon's Blade", f"The Dragon's Blade - {own}"):
            for h in (None, hc if n == '3' else None):
                c = _step(n, start, hc=h)
                assert (last(c, 'title') or start) == own, (start, c)
                assert not last(c, 'subtitle'), (start, c)
        assert last(_step(n, own), 'title') is None  # the right title is not written again
        for s in (own, asub):  # what the file tag had as the subtitle is the title now
            c = _step(n, "The Dragon's Blade", s); assert last(c, 'title') == own and last(c, 'subtitle') == '', c
        assert last(_step(n, own, new=False), 'title') is None  # checked again as an old book


def _stock(mp, rows, manual=None):
    """rows: (library, id, title, subtitle, number, folder, asin, tags); -> {id: writes} of the first pass, the second changes nothing"""
    import abs_ratings as A, ebook_meta as E
    its, wr = {}, []
    for l, i, t, s, n, f, a, tags in rows:
        its[i] = {'id': i, 'lid': l, 'path': f"/b/Michael R. Miller/Dragon's Blade/{f}", 'media': {'metadata': {'title': t, 'subtitle': s, 'seriesName': f"Dragon's Blade #{n}", 'authorName': 'Michael R. Miller', 'asin': a}, 'tags': tags}}
    mp.setattr(E, 'A', A, raising=False); mp.setattr(E, 'full', lambda i: its[i]); mp.setattr(E, 'lib_series_names732', lambda l: None); mp.setattr(A, 'LIBRARY_IDS', ['AU']); mp.setattr(A, 'DRY_RUN', False)
    mp.setattr(A, 'MANUAL_FIELDS', manual or {})
    mp.setattr(A, 'RESULTS', {f'AU_{i}': {'compare': {'Titel': ["The Dragon's Blade", "The Dragon's Blade", '']}} for i in its})
    mp.setattr(A, 'SOURCE_STATE', {f'AU_{i}': {'aud': {'asin': 'B' + r[4], 'title_raw': "The Dragon's Blade", 'subtitle_raw': VOL[r[4]][1]}} for i, r in zip(its, rows)})
    mp.setattr(A, 'abs_update', lambda i, k, t, u, o, s, **kw: (wr.append((i, u)), its[i]['media']['metadata'].update(u))[1] is None)
    run = lambda: E.own_titles852([(x['lid'], x) for x in its.values()], {}, False)
    run(); first = dict(wr); wr.clear(); run(); assert not wr, wr
    return first


def test_stock_with_audibles_kept_subtitle(monkeypatch):
    r = lambda n, t, s=None, a=None, tags=(): ('AU', n, t, s, n, f'0{n} - {VOL[n][0]} {{Dave Cruse}}', a or 'B' + n, list(tags))
    got = _stock(monkeypatch, [r('1', "The Dragon's Blade, Vol. 1", 'The Reborn King'), r('2', "The Dragon's Blade, Vol. 2"), r('3', "The Dragon's Blade", 'The Last Guardian, Book 3')])
    assert got == {'1': {'title': 'The Reborn King', 'subtitle': ''}, '2': {'title': 'Veiled Intentions'}, '3': {'title': 'The Last Guardian', 'subtitle': ''}}
    assert not _stock(monkeypatch, [r('2', "The Dragon's Blade, Vol. 2", a='OTHER')])  # the facts are another product's


def test_locks_and_own_values(monkeypatch):
    r = ('AU', '2', "The Dragon's Blade, Vol. 2", None, '2', '02 - Veiled Intentions {Dave Cruse}', 'B2')
    assert _stock(monkeypatch, [(*r, [])]) and not _stock(monkeypatch, [(*r, [])], {'AU_2': {'title': 'x'}})
    for t in ('lock_title', 'lock_all', 'lock_metadata'): assert not _stock(monkeypatch, [(*r, [t])])
    got = _stock(monkeypatch, [('AU', '1', "The Dragon's Blade, Vol. 1", 'The Reborn King', '1', '01 - The Reborn King {Dave Cruse}', 'B1', ['lock_subtitle'])])
    assert got == {'1': {'title': 'The Reborn King'}}


def test_the_series_with_a_kind_word_is_no_title():  # dry run over the stock: 'Benjamin Ashwood' #1 -> 'Benjamin Ashwood Series'
    s = [{'name': 'Benjamin Ashwood', 'sequence': '1'}]
    for f in ('Benjamin Ashwood Series', 'The Benjamin Ashwood Series', 'Benjamin Ashwood Trilogy', 'A LitRPG Adventure'): assert F('Benjamin Ashwood', s, 'Benjamin Ashwood', f, f + ', Book 1') is None, f
    assert F('Benjamin Ashwood', s, 'Benjamin Ashwood', 'The Chronicles of Ash', 'The Chronicles of Ash') == 'The Chronicles of Ash'


def test_folder_with_the_series_in_front():  # the stock's 'Mark of the Crijik' #2 as a new import lost its title
    s = [{'name': 'Mark of the Crijik', 'sequence': '2'}]; f = 'Mark of the Crijik - Koshima Academy'
    assert F('Mark of the Crijik', s, 'Mark of the Crijik', f, 'Koshima Academy, Book 2') == 'Koshima Academy'
    assert F('Mark of the Crijik', s, 'Mark of the Crijik', 'Another Series - Koshima Academy', 'Koshima Academy, Book 2') is None
    p = _product('B0F1790C02', 'Mark of the Crijik', ['LeftRight'], ['Dave Cruse'], 900, sub='Koshima Academy, Book 2', series=[('Mark of the Crijik', '2', 'S2')])
    for start in ('Koshima Academy', 'Mark of the Crijik: Koshima Academy', 'Mark of the Crijik'):
        c = run_book(f'LeftRight/Mark of the Crijik/02 - {f} {{Dave Cruse}}', {'title': start, 'authors': [{'name': 'LeftRight'}], 'narrators': ['Dave Cruse'], 'asin': p['asin'],
                                                                                'series': [{'id': 's', 'name': 'Mark of the Crijik', 'sequence': '2'}]}, p)
        assert (last(c, 'title') or start) == 'Koshima Academy', c
