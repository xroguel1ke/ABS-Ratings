"""F2070 - F2074: Hardcover's early year from a few editions against the clear majority, the copyright page of the e-book and the order of the series; a stored value that cannot be its field's protects nothing."""
import abs_ratings as A, ebook_meta as E, year_source as YS
import pytest

EN = {'ln': False, 'tr': False, 'en': True, 'all': set(), 'rec': set()}
eds = lambda ey, hy, **k: {**EN, 'ey': ey, 'hy': hy, **k}


def decide(hy, ol, ey, cur=None, top=None, **k): return YS.decide([], hy, {'y': ol} if ol else ol, top, eds=eds(ey, hy, **k), cur=cur)[:2]


def test_f2070_open_library_and_the_majority():
    tyrant = [2015] * 2 + [2020] * 5
    assert decide(2015, 2020, tyrant) == (2020, 'year_hc_ed840')
    assert decide(2015, None, tyrant) == (None, None)   # the majority alone
    assert decide(2015, None, tyrant, cur='2020') == (None, 'unclear840')   # Open Library is silent this time: the year stays
    assert decide(2015, {}, tyrant, cur='2020') == (None, None)             # it was asked and knows nothing
    assert decide(2015, 2020, [2015] * 3 + [2020] * 5)[0] is None           # not twice as many
    assert decide(2015, 2020, [2015, 2020, 2020])[0] is None                # two editions
    assert decide(2015, 2020, tyrant, tr=True)[0] is None and decide(2015, 2020, tyrant, ln=True)[0] is None
    assert decide(2015, 2020, tyrant, en=False, tr=None)[0] is None and decide(2015, 2020, tyrant, en=False, tr=False)[0] == 2020   # a German edition: only when nobody translated it
    assert decide(2015, 2020, tyrant, top=2019)[0] is None                  # not after the recording
    assert YS.decide([{'q': 'Q1', 'y': [2015], 'l': 'x'}], 2015, {'y': 2020}, None, eds=eds(tyrant, 2015))[0] == 2015   # Wikidata decides as before


def test_f2071_two_strays_before_the_main_year():
    assert decide(1952, None, [1952] * 2 + [1953] * 58) == (1953, 'year_hc_ed840')
    assert decide(2018, None, [2018] * 2 + [2019] * 16 + [2020] * 2)[0] is None   # 'The Sword of Kaigen': by the author first
    assert decide(1952, 1951, [1952] * 2 + [1953] * 58)[0] is None
    assert decide(1952, None, [1950] + [1952] * 2 + [1953] * 57)[0] is None


@pytest.fixture
def book(monkeypatch):
    for n in ('YEAR_IMPRINT1107', 'PAGE_YEARS2072', 'MANUAL_FIELDS', '_UNDONE_VAL', 'SERIES_BOOKS', 'RESULTS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'MANUAL_FIELDS', A.ManualFields()); monkeypatch.setattr(A, 'UNCLEAR840', set()); monkeypatch.setattr(A, 'DONE690', set()); monkeypatch.setattr(YS, 'ENABLED', True)
    for n in ('user_year666', 'origin_year851', 'guard867', 'year_later1573'): monkeypatch.setattr(A, n, (lambda *a, **k: True) if n == 'guard867' else lambda *a, **k: None)
    monkeypatch.setattr(YS, 'lookup', lambda *a, **k: (dict(book.e), None)); monkeypatch.setattr(E, 'recorded1404', lambda k: None); book.e, out = {'wd': []}, []

    def go(hy, ey, cur, aud, series=(), key='lib_x'):
        monkeypatch.setattr(A, 'eds840', lambda *a: eds(ey, hy)); m = {'title': 'T', 'publishedYear': cur, 'series': list(series)}
        r = A.year690('x', key, 'T', m, (), ['T'], ['A B'], aud, hy, True, update=lambda i, k, t, u, meta, src: out.append((u, src)) or True)
        return m['publishedYear'], r, key in A.UNCLEAR840
    return go


def test_f2072_copyright_page(book):
    page = lambda y, g, t='t': A.PAGE_YEARS2072.update({'lib_x': {'y': y, 'g': g, 't': t}})
    assert book(2016, [2017, 2018, 2019], '2018', 2019) == ('2018', False, False)   # no page: the old steps decide
    page(2018, 'print')
    assert book(2016, [2017, 2018, 2019], '2018', 2019)[:2] == ('2018', True)       # stays
    assert book(2016, [2017, 2018, 2019], '2016', 2019)[:2] == ('2018', True)       # and is put right
    assert not book(2016, [2016, 2018, 2019], '2016', 2019)[1]                      # an edition has Hardcover's year
    page(2018, 'c'); assert not book(2016, [2017, 2018, 2019], '2016', 2019)[1]     # the mere copyright line
    page(2014, 'c'); mu = [2012, 2012, 2014, 2015, 2015]
    assert book(2012, mu, '2012', 2014)[:2] == ('2014', True) and book(2012, mu, '2014', 2014)[:2] == ('2014', True)
    assert not book(2012, mu, '2014', 2016)[1]                                      # the recording is a later one
    assert not book(2013, [2013, 2014, 2014], '2013', 2014)[1]                      # one year apart
    book.__globals__['book'].e = {'wd': [], 'ol': {'y': 2012}}; assert book(2012, mu, '2012', 2014)[0] == '2012'
    book.__globals__['book'].e = {'wd': []}; page(2014, 'c', 'another'); assert not book(2012, mu, '2014', 2014)[1]


def test_f2073_before_the_volume_in_front(book):
    s = [{'name': 'The Remaining', 'sequence': '7'}]; A.SERIES_BOOKS[('lib', 'the remaining')] = [{'num': '6', 'year': '2015', 'key': 'lib_y'}]
    assert book(2014, [2014], '2015', 2015, s) == ('2015', False, True)      # stays, nothing written
    assert not book(2014, [2014], '2014', 2015, s)[2]                        # no proof of the later year
    assert not book(2014, [2014] * 3, '2015', 2015, s)[2] and not book(2015, [2015], '2016', 2016, s)[2]   # three editions; the same year as the volume in front
    A.PAGE_YEARS2072['lib_x'] = {'y': 2014, 'g': 'c', 't': 't'}; assert not book(2014, [2014], '2015', 2015, s)[2]   # 'Faith': the page says 2014


def test_f2072_pages_of_the_folder(monkeypatch):
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'LIBRARY_IDS', ['a'])
    it = lambda i, path, dur=0, t='Humans': {'id': i, 'path': path, 'media': {'duration': dur, 'metadata': {'title': t, 'authorName': 'Adam Rutherford'}}}
    books = [('a', it('1', '/audio/Adam Rutherford/Humans {Adam Rutherford}', 9)), ('e', it('2', '/ebooks/Adam Rutherford/Humans'))]; c = {'e_2': {'v': 'right', 'yr': {'c': [2018], 'r': [2018]}}}
    assert E.page_years2072(books, c) == {'a_1': {'y': 2018, 'g': 'print', 't': 'humans'}, 'e_2': {'y': 2018, 'g': 'print', 't': 'humans', 'own': 1}}   # the e-book's own: a witness only
    monkeypatch.setattr(A, 'PAGE_YEARS2072', E.page_years2072(books, c)); assert A.page_of2072('a_1', 'Humans') == (2018, 'print') and A.page_of2072('e_2', 'Humans') is None
    assert not E.page_years2072(books, {'e_2': {**c['e_2'], 'v': 'unclear'}}) and not E.page_years2072(books, {'e_2': {'v': 'right', 'yr': {'c': [2018], 't': [2020]}}})
    assert 'a_1' not in E.page_years2072([*books, ('e', it('3', '/x/Adam Rutherford/Humans'))], {**c, 'e_3': {'v': 'right', 'yr': {'c': [2017]}}})   # two pages that disagree


def test_f2074_a_value_that_is_none(caplog):
    m = A.ManualFields(); assert type(A.MANUAL_FIELDS) is A.ManualFields
    m.update({'k1': {'narrators': {'value': 's, i, m, o, n, , v, a, n, c, e'}}, 'k2': {'isbn': {'value': '9781427202925'}}, 'k3': {'narrators': {'value': 'p, h, i, l, , t, h, r, o, n'}, 'title': {'value': 'X'}}})
    assert m == {'k2': {'isbn': {'value': '9781427202925'}}, 'k3': {'title': {'value': 'X'}}}
    F = A.fits_field2074
    assert F('narrators', 'Simon Vance') and F('narrators', 'R. C. Bray, Jeff Hays, V, X') and F('narrators', '') and F('narrators', ['Simon Vance']) and not F('narrators', list('simon'))
    assert F('publishedYear', '1953') and F('publishedYear', '') and F('publishedYear', '1953-06-01') and F('isbn', '978\u20110\u2011385\u201135049\u20115') and F('isbn', '9780385350495, 9780385350501') and F('isbn', '080442957X') and F('asin', '080442957X') and not F('isbn', ', '.join('9780385350495')) and not F('publishedYear', '1, 9, 5, 3 x') and F('isbn', '978-0-385-35049-5') and not F('isbn', '97814') and F('asin', 'B00RZUQYLC') and not F('asin', 'x')
    assert F('title', 'V') and F('series', 'X, Y') and F('unknown', 'a, b, c, d')


def test_f2070_review_the_authors_own_edition():
    road = [2015] + [2017] * 5 + [2020]   # 'Road Brothers': the author himself 2015, the publisher 2017
    assert decide(2015, 2017, road) == (None, 'unclear840') and decide(2015, 2017, road, cur='2017') == (None, 'unclear840')
    assert decide(2015, 2017, road, rec={2017})[0] == 2017 and decide(2015, 2017, road, top=2017)[0] == 2017 and decide(2015, 2017, road, pg=2017)[0] == 2017
    assert decide(2015, 2017, [2016] + [2017] * 5)[0] == 2017               # no edition of Hardcover's year
    assert decide(2012, 2017, [2012] + [2017] * 5)[0] == 2017               # so far apart it is another entry
    assert decide(1955, 1956, [1955] + [1956] * 18, rec={2017})[0] == 1956   # nobody published himself then
    assert decide(2017, 2019, [2017] + [2019] * 4, pg=2017, rec={2019})[0] is None   # 'The Naming': the copyright page has Hardcover's year
    assert decide(2018, 2019, [2018] * 2 + [2019] * 30, pg=2018, rec={2019})[0] is None   # and against F2071


def test_f2070_review_translator_not_known():
    a = ([2015] + [2018] * 5)
    assert decide(2015, 2018, a, tr=None, rec={2018}, cur='2015') == (None, 'unclear840')   # the library step knows no translator, the book's own step does: it would go to and fro
    assert decide(2015, 2018, a, tr=None, rec={2018}, cur='2018')[0] == 2018 and decide(2015, 2018, a, tr=False, rec={2018}, cur='2015')[0] == 2018
    assert decide(1952, None, [1952] * 2 + [1953] * 58, tr=None, cur='1952') == (None, 'unclear840')


def test_f2070_review_eds840_brings_the_page(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {'e_2': {'id': 7, 'y': 2017, 'ey': [2017, 2019, 2019, 2019]}}); monkeypatch.setattr(A, '_EY840', {}); monkeypatch.setattr(A, 'PAGE_YEARS2072', {'e_2': {'y': 2017, 'g': 'c', 't': 't', 'own': 1}})
    assert A.eds840('e_2', 'T', [], 'English', [])['pg'] == 2017


def test_f2074_review_left_out_but_kept(monkeypatch, tmp_path):
    import json
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'MANUAL_FIELDS_FILE', str(tmp_path / 'manual_fields.json')); m = A.ManualFields()
    m.update({'k': {'narrators': {'value': 'p, h, i, l'}, 'title': {'value': 'X'}}}); m.save()
    kept = lambda n: json.loads((tmp_path / n).read_text())
    assert kept('manual_fields.json') == {'k': {'title': {'value': 'X'}}} and kept('manual_fields_dropped2074.json') == {'k': {'narrators': {'value': 'p, h, i, l'}}}
    n = A.ManualFields(); n.update(kept('manual_fields.json')); n.save(); assert 'k' in kept('manual_fields_dropped2074.json')


def test_f2073_sees_only_first_publications(book, monkeypatch, tmp_path):
    """F1990: ABS shows the recording's 2015 of a book of 2014: the rules get the 2014, for the book and for the volume in front."""
    import json, audio_year as AY
    (tmp_path / AY.FILE).write_text(json.dumps({'lib_x': {'b': '2014', 'a': '2015', 's': '2015'}, 'lib_y': {'b': '2013', 'a': '2015', 's': '2015'}}))
    it = lambda i: {'id': i, 'media': {'metadata': {'publishedYear': '2015'}}}
    x, y = [i['media']['metadata']['publishedYear'] for i in AY.inward(str(tmp_path), {'results': [it('x'), it('y')]})['results']]; assert (x, y) == ('2014', '2013')
    A.SERIES_BOOKS[('lib', 'the remaining')] = [{'num': '6', 'year': y, 'key': 'lib_y'}]; s = [{'name': 'The Remaining', 'sequence': '7'}]
    assert book(2014, [2014], x, 2015, s) == ('2014', False, False)
