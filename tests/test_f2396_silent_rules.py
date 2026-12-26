"""F2396 (audit R20): rules without a single write in the journal. Each one still fires in the real book step when its case comes. (asin_isbn679, embed_subtitle, audible_authors698, first_credits1640, isbn_form2232 have tests of their own; goodreads_isbn: Goodreads is off.)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_behaviour_r101 as B
A = B.A


def step(monkeypatch, meta, product=None, new=True, hc=None, folder=None, **state):
    B._N[0] += 1; iid = f"r2396-{B._N[0]}"; md = {'title': 'T', 'subtitle': None, 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Tom Reader'], 'asin': None, 'genres': [], 'publisher': 'P', 'publishedYear': '2023', 'description': '', 'isbn': None, 'language': 'English',
                                                  'explicit': False, 'abridged': False, 'series': [], **meta}
    it = {'id': iid, 'libraryId': B.LIB, 'relPath': folder or f"{md['authors'][0]['name']}/{md['title']}", 'path': '/books/x', 'mediaType': 'book', 'tags': [], 'addedAt': (B.time.time() - (3600 if new else 400 * 86400)) * 1000,
          'media': {'metadata': md, 'duration': 54000, 'tags': [], 'audioFiles': [], 'chapters': [], 'coverPath': None}}
    calls, orig = [], A.abs_update
    for n, v in {'abs_session': B._FakeABS({iid: it}), 'DRY_RUN': True, 'GOODREADS_ENABLED': False, 'HARDCOVER_ENABLED': bool(hc), 'NEW_RULES_LIBRARY': True, 'aud_prefetch': lambda i: None, 'hc_prefetch': lambda k: None, **state}.items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A.time, 'sleep', lambda s: None); monkeypatch.setattr(B.requests.sessions.Session, 'request', B._offline); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, *a, **kw: calls.append((src, dict(up or {}))) or orig(i, k, t, up, old, src, *a, **kw))
    if product: monkeypatch.setitem(A.AUD_PREFETCH, (B.HOST, product['asin']), product)
    A.process_queue([{'id': iid, '_lib': B.LIB, 'media': it['media']}], {}, {}, {}); return dict(calls)


def test_title_cleanup(monkeypatch):
    assert step(monkeypatch, {'title': 'The Long Walk Home (Unabridged)'}).get('title_cleanup') == {'title': 'The Long Walk Home'}
    assert 'title_cleanup' not in step(monkeypatch, {'title': 'The Long Walk Home (Unabridged)'}, new=False)


def test_isbn_field_asin(monkeypatch):
    p = B._product('B0CLNJQQD7', 'The Long Walk Home', '', 'S', '1', author='Jane Doe', narrator='Tom Reader'); p.pop('series')
    assert step(monkeypatch, {'title': 'The Long Walk Home', 'isbn': 'B0CLNJQQD7'}, p).get('isbn_field_asin') == {'asin': 'B0CLNJQQD7'}
    p = dict(p, asin='B0CLNJQQD8', title='Another Book', authors=[{'name': 'Bob Other'}], narrators=[{'name': 'Eve Else'}], runtime_length_min=300); assert 'isbn_field_asin' not in step(monkeypatch, {'title': 'The Long Walk Home', 'isbn': 'B0CLNJQQD8'}, p)


def test_narrator_language(monkeypatch):
    m = {'title': 'Xyz', 'language': None, 'narrators': ['Rufus Beck']}
    assert step(monkeypatch, m, NARR_LANG801={A.name_key('Rufus Beck'): {'German': 3}}).get('narrator_language') == {'language': 'German'}
    assert 'narrator_language' not in step(monkeypatch, m, NARR_LANG801={A.name_key('Rufus Beck'): {'German': 3, 'English': 1}})


def test_label_sub810(monkeypatch):
    m = {'title': 'Leviathan Wakes', 'subtitle': 'The Expanse, Book 1', 'series': [{'id': 's', 'name': 'The Expanse', 'sequence': '1'}]}
    assert any(up.get('subtitle') == '' for up in step(monkeypatch, m).values())


def test_publisher_author904(monkeypatch):
    import ebook_meta as E
    E.A = A; w = []; it = {'id': '1', 'path': '/data/media/books/ebooks/Claudia Gray/Lost Stars', 'media': {'tags': [], 'metadata': {'title': 'Lost Stars', 'authorName': 'Listening Library', 'authors': [{'name': 'Listening Library'}], 'publisher': 'Listening Library'}}}
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'id': 7}); monkeypatch.setattr(E, 'hc_books871', lambda ids: ({7: ['Lost Stars', ['Claudia Gray']]}, None)); monkeypatch.setattr(E, 'full', lambda i: it); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src, *a, **kw: w.append((src, up)) or True); E.publisher_authors_pass904([('E', it)], False, {}); assert w == [('publisher_author904', {'authors': [{'name': 'Claudia Gray'}]})]


def test_no_author2132():
    import first_credits as FC
    c = [{'author': {'name': 'Daisuke Aizawa'}, 'contribution': None}, {'author': {'name': 'Touzai'}, 'contribution': 'Illustrator'}]; no = __import__('ebook_meta').NO_AUTHOR783
    assert [n for n, _ in FC.no_author2132(['Daisuke Aizawa', 'Touzai'], 'Daisuke Aizawa', c, ['Light Novel'], no, A.name_key)] == ['Touzai'] and FC.no_author2132(['Daisuke Aizawa', 'Touzai'], 'Daisuke Aizawa', c[:1], [], no, A.name_key) == []
