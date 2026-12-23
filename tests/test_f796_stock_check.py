import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E, stock_check as C
E.A = A
TXT = 'The knight and the thief ride to the old tower, and in the night they find that the king of the north is not the man he was. '


def book(i, t, au='Ann Lee', **k):
    m = {'title': t, 'authorName': au, 'language': 'English', 'publisher': 'Tor', 'isbn': None, 'genres': ['Fantasy'], 'publishedYear': '2001', 'seriesName': '', 'narratorName': '', 'description': f'<p>{t} {i}. ' + TXT * 2 + '</p>', **k}
    return {'id': i, 'media': {'metadata': m, 'coverPath': '/c.jpg'}}


def _check(monkeypatch, au, eb):
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None)
    r = C.check(A, E, [('AU', b) for b in au] + [('EB', b) for b in eb], {'AU'}); return {k: [x[2] for x in v] for k, v in r.items() if v}


def test_clean_books_have_no_finding(monkeypatch):
    r = _check(monkeypatch, [book('1', 'Red Tower', narratorName='Bo Ray', seriesName='Tower #1', isbn='9780765325952')], [book('2', 'Red Tower', seriesName='Tower #1', isbn='9781250297792')])
    assert not r, r


def test_every_mistake_is_found(monkeypatch):
    r = _check(monkeypatch, [book('1', 'Red Tower', narratorName='', seriesName='TOWER #1', publishedYear='1999')],
               [book('2', 'Red Tower', seriesName='Tower #1.0', isbn='9781407035208'), book('3', 'Blue  Moon (retail)', isbn='9781407035208', publisher='TOR'), book('4', 'LOUD BOOK TITLE', isbn='1234567890', language='en', genres=[], publishedYear=''),
                book('5', 'Silent', description='', publisher=''), book('6', 'Stars', description='<p>**Now** ' + TXT * 2 + '</p>', au='A.B. Cee'), book('7', 'Dunes', au='A. B. Cee', subtitle='Tower, Book 2', seriesName='Tower #2')])
    for k in ('narrator_empty', 'series_spelling', 'series_number', 'pair_year', 'isbn_double', 'isbn_broken', 'title_junk', 'title_caps', 'publisher_spelling', 'language', 'genre_empty', 'year_empty', 'text_empty', 'publisher_empty', 'text_marks', 'author_double', 'subtitle_series'): assert k in r, k


def test_run_writes_counts_and_names_growth(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); p = str(tmp_path / 'c.json'); caplog.set_level('INFO')
    C.run(A, E, [('EB', book('1', 'Red Tower'))], set(), p); C.run(A, E, [('EB', book('1', 'Red Tower')), ('EB', book('2', 'Silent', description=''))], set(), p)
    d = json.load(open(p)); assert d['counts']['text_empty'] == 1 and d['before']['text_empty'] == 0 and d['examples']['text_empty'][0][2] == 'Silent' and '0 -> 1' in caplog.text


def test_file_is_in_the_image():
    assert 'stock_check.py' in open('Dockerfile').read()


def test_f850_year_outside_the_neighbours(monkeypatch):
    row = lambda *ys: [book(str(i), f'Volume {w}', seriesName=f'Tower #{i}', publishedYear=y) for i, (w, y) in enumerate(zip(('One', 'Two', 'Three', 'Four'), ys), 1)]
    assert _check(monkeypatch, [], row('1997', '2017', '1999', '2000'))['year_order'] == ['Volume Two']
    assert 'year_order' not in _check(monkeypatch, [], row('1997', '1998', '1999', '2000'))
    assert 'year_order' not in _check(monkeypatch, [], row('1997', '2000', '1999', '2000'))  # one year apart: sources differ
    assert 'year_order' not in _check(monkeypatch, [], row('2010', '1950', '1999', None))  # the neighbours are not in order themselves


def test_f850_same_number_twice_and_odd_numbers(monkeypatch):
    b = [book('1', 'Red', seriesName='Tower #1', publishedYear='1990'), book('2', 'Blue', seriesName='Tower #1', publishedYear='1990'), book('3', 'Green', seriesName='Tower #1-3', publishedYear='2020'),
         book('4', 'Grey', seriesName='Tower', publishedYear='1950'), book('5', 'Gold', seriesName='Tower #2', publishedYear='')]
    assert 'year_order' not in _check(monkeypatch, [], b)


def test_f1060_hidden_and_missing(monkeypatch):
    at = lambda i, t, path, **k: {**book(i, t), 'path': path, **k}
    R = '/books/Kai Meyer/Die Seiten der Welt'
    r = _check(monkeypatch, [], [at('1', 'Die Seiten der Welt', R), at('2', 'Nachtland', R + '/02 - Nachtland', isMissing=True), at('3', 'Blutbuch', R + '/03 - Blutbuch'),
                                 at('4', 'Die Seiten der Welt Extra', R + ' Extra'), at('5', 'Gone', '/books/X/Gone', isMissing=True), at('6', 'Whole', '/books/X/Whole')])
    assert sorted(r['hidden']) == ['Blutbuch', 'Nachtland'] and r['missing'] == ['Gone']
    r = _check(monkeypatch, [at('1', 'Red Tower', R, narratorName='Bo Ray')], [at('2', 'Silent', R + '/02')])  # another library
    assert 'hidden' not in r and 'missing' not in r
    assert 'hidden' not in _check(monkeypatch, [], [book('1', 'Red Tower'), book('2', 'Silent')])  # no path
    r = _check(monkeypatch, [], [at('1', 'Die Seiten der Welt', R, isMissing=True), at('2', 'Nachtland', R + '/02 - Nachtland/')])  # the loose file was moved: only its old entry is left over
    assert r['missing'] == ['Die Seiten der Welt'] and 'hidden' not in r
    r = _check(monkeypatch, [], [at('1', 'Red Tower', '/books/Red Tower.epub'), at('2', 'Silent', '/books/Silent'), at('3', 'Stars', '')])  # loose in the library root
    assert 'hidden' not in r and 'missing' not in r
