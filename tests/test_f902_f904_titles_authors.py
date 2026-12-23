"""F902: own series label behind a German title; F903: a digit stuck to the title; F904: the publisher as the only author."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
T = lambda t, ser, lang='German', folder='', hc='', twin='': E.clean_title879(t, ser, ['X Y'], folder, hc, lambda: '', lang, 0, '', twin)


def test_own_label():
    assert T('Die Akte Vaterland (Die Gereon-Rath-Romane 4)', [('Gereon Rath', '4')]) == 'Die Akte Vaterland'
    for q, t in (('5', 'Die Henkerstochter und der Teufel von Bamberg'), ('9', 'Die Henkerstochter und die Schwarze Madonna')): assert T(f'{t} (Die Henkerstochter-Saga {q})', [('Die Henkerstochter-Saga', q)]) == t
    assert T('Das Tor (Die Zwerge, Band 3)', [('Die Zwerge', '3')]) == 'Das Tor'


def test_label_of_another_series_or_number_stays():
    assert T('Die Akte Vaterland (Die Gereon-Rath-Romane 5)', [('Gereon Rath', '4')]) is None
    assert T('Die Akte Vaterland (Babylon Berlin 4)', [('Gereon Rath', '4')]) is None
    assert T('Band zwei (Die Zwerge 1-3)', [('Die Zwerge', '3')]) is None and T('Berlin (1933)', [('Berlin', '1933')]) is None
    assert E.own_label902('The Gate (The Dwarves 3)', [('The Dwarves', '3')], 'English') is None


def test_stuck_digit():
    s = [('The Echoes Saga', '10')]
    assert T('Leviathan1', s, 'English', 'Leviathan', 'Leviathan') == 'Leviathan' == T('Leviathan1', s, 'English', 'Leviathan', '', 'Leviathan')
    assert T('Leviathan1', s, 'English', 'Leviathan') is None                                           # no source has the title without it
    assert T('Mickey7', [('Mickey7', '1')], 'English', 'Mickey7', 'Mickey') is None and T('Area51', [], 'English', 'Area', 'Area51', 'Area') is None


def test_publisher_author(monkeypatch, tmp_path):
    pubs = {'Listening Library', 'LucasBooks'}; P = lambda p: E.folder_person904(p, pubs)
    assert P('/data/media/books/audiobooks/Claudia Gray/Lost Stars {Pierce Cravens}') == 'Claudia Gray' and P('/x/audiobooks/Listening Library/Lost Stars') == '' and P('/x/audiobooks/Lost Stars') == ''
    assert E.publisher_author904(['Listening Library'], 'Claudia Gray', [[], ['Claudia Gray']]) == ['Claudia Gray']
    assert E.publisher_author904(['Listening Library'], 'Claudia Gray', [['Someone Else'], None]) is None


def test_pass(monkeypatch):
    def md(l, i, au, pub, folder, tags=()): return l, {'id': i, 'path': f'/data/media/books/{folder}', 'media': {'tags': list(tags), 'metadata': {'title': 'Lost Stars', 'authorName': au, 'publisher': pub}}}
    books = [md('a', '1', 'Listening Library', 'Listening Library', 'audiobooks/Claudia Gray/Lost Stars {P C}'), md('e', '2', 'Claudia Gray', 'LucasBooks', 'ebooks/Claudia Gray/Lost Stars')]; w = []
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    monkeypatch.setattr(A, 'abs_update', lambda *a, **k: w.append(a[3]) or True)
    def full(i):
        m = next(x for _, x in books if x['id'] == i); d = m['media']['metadata']; return {'media': {'tags': m['media']['tags'], 'metadata': dict(d, authors=[{'name': d['authorName']}])}}
    monkeypatch.setattr(E, 'full', full); E.publisher_authors_pass904(books, False, {}); assert w == [{'authors': [{'name': 'Claudia Gray'}]}]
    w.clear(); books[0][1]['media']['tags'] = ['lock_authors']; E.publisher_authors_pass904(books, False, {}); assert not w
    books[0][1]['media']['tags'] = []; E.publisher_authors_pass904(books[:1], False, {}); assert not w  # nothing confirms the folder


def test_no_question_without_a_folder_person(monkeypatch):
    b = [('a', {'id': '1', 'path': '/data/media/books/audiobooks/Lost Stars', 'media': {'tags': [], 'metadata': {'title': 'Lost Stars', 'authorName': 'Listening Library', 'publisher': 'Listening Library'}}})]
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['a']); monkeypatch.setattr(A, 'HC_CACHE', {'a_1': {'id': 5}}); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    monkeypatch.setattr(E, 'hc_books871', lambda ids: (_ for _ in ()).throw(AssertionError('asked'))); E.publisher_authors_pass904(b, False, {})
