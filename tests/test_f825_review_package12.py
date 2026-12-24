"""Review of package 12 (2026-12-22): one test per confirmed error."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, ebook_meta as E
E.A = A
V = E.SERIES_VERSION732


def _p(title, author='Timothy Zahn', sub='', series=(), lang='english'):
    return {'asin': 'B0', 'title': title, 'subtitle': sub, 'language': lang, 'authors': [{'name': author}], 'series': [{'title': n, 'sequence': q} for n, q in series]}


def _hit(prods, title, author='Timothy Zahn', sub='', series=()):
    return [p['title'] for p in E.catalog_books825(prods, title, author, 'english', sub, series)]


@pytest.mark.parametrize('title,author,series,wrong', [
    ('Star Wars: Thrawn', 'Timothy Zahn', (), _p('Star Wars: Lost Stars')),
    ('Star Wars: Thrawn', 'Timothy Zahn', (), _p('Star Wars: Thrawn: Alliances')),
    ('Thrawn', 'Timothy Zahn', (('Star Wars: Thrawn', '1'),), _p('Thrawn: Treason', series=[('Thrawn', '3')])),
    ('Azarinth Healer: Book Seven', 'Rhaegar', (('Azarinth Healer', '7'),), _p('Azarinth Healer: Book Six', 'Rhaegar', series=[('Azarinth Healer', '6')])),
    ('The Land: Predators', 'Aleron Kong', (('Chaos Seeds', '7'),), _p('The Land: Monsters', 'Aleron Kong', series=[('Chaos Seeds', '8')])),
    ('Genghis', 'Conn Iggulden', (('Conqueror', '3'),), _p('Genghis', 'Conn Iggulden', 'Birth of an Empire', [('Conqueror', '1')])),
    ('Mistborn', 'Brandon Sanderson', (('Mistborn', '1'),), _p('Mistborn: The Well of Ascension', 'Brandon Sanderson', series=[('Mistborn', '2')])),
    ('Rise', 'A B', (('Rise', '3'),), _p('Rise', 'A B', series=[('Rise', '1')])),
    ('Freakonomics', 'Steven D. Levitt', (), _p('Freakonomics: Summary and Analysis', 'Steven D. Levitt')),
    ('Dune', 'Frank Herbert', (), _p('Dune', 'Frank Herbert', 'Books 1-3')),
    ('Inferno', 'Max Hastings', (), _p('Inferno', 'Selina Hastings')),
])
def test_other_book(title, author, series, wrong):
    assert _hit([wrong], title, author, series=series) == []


def test_same_book_stays():
    assert _hit([_p('Star Wars: Lost Stars'), _p('Star Wars: Thrawn: A Novel')], 'Star Wars: Thrawn') == ['Star Wars: Thrawn: A Novel']
    assert _hit([_p('The Land', 'Aleron Kong', 'Predators')], 'The Land: Predators', 'Aleron Kong')
    assert _hit([_p('The Hare with Amber Eyes: A Hidden Inheritance')], 'The Hare with Amber Eyes')                    # one book with a long title ...
    assert _hit([_p('Genghis: Lords of the Bow'), _p('Genghis: Bones of the Hills')], 'Genghis') == []                 # ... but not two of them
    assert _hit([_p('Crown of Midnight', series=[('Throne of Glass', '2')])], 'Crown of Midnight', series=(('Throne of Glass', '3'),))  # another numbering, the same book
    assert _hit([_p('What Do You Care', 'Richard P. Feynman')], 'What Do You Care', 'Richard Feynman')


def test_national_geographic_kids_and_1018():
    assert not E.foreign_pub824('National Geographic Books', '9781426310140')
    assert E.publisher_clean755('10-18')[1] == 'ok' and E.publisher_clean755('7-09999')[1] == 'unknown'


def test_no_product_list_is_no_answer(monkeypatch):
    monkeypatch.setattr(A, 'throttle', lambda *a: None)
    monkeypatch.setattr(A.requests, 'get', lambda *a, **k: type('R', (), {'status_code': 200, 'json': lambda s: {'message': 'busy'}})())
    assert E.audible_genres825('T', 'A B', 'english', 'h', 'd') == ([], False)


def _item(i, up=1, **k): return {'id': i, 'updatedAt': up, 'path': '/p/' + i, 'media': {'tags': [], 'metadata': {'title': i, 'authorName': 'A B', 'language': 'English', 'genres': [], **k}}}


def _step(monkeypatch, upd, answer=lambda t, *a: (['Economics'], True), drops=(), dry=False, ids=('one',)):
    monkeypatch.setattr(E, 'audible_genres825', answer); monkeypatch.setattr(E, 'ebook_genres752', lambda g, *a: g); monkeypatch.setattr(A, 'genre_blocked756', lambda *a: False)
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': i, 'genres': []}}}); monkeypatch.setattr(A, 'abs_update', upd)
    monkeypatch.setattr(A, 'USER_DROPS', {'L_one': {'genres': list(drops)}}); state, st = {i: {'t': 1, 'sv': V} for i in ids}, {}
    E.genre_audible825([('L', _item(i)) for i in ids], state, set(), dry, st); return state, st


def test_failed_write_is_asked_again(monkeypatch):
    state, st = _step(monkeypatch, lambda *a, **k: False); assert 'ag' not in state['one'] and not st
    state, st = _step(monkeypatch, lambda *a, written=None, **k: written.update(_undone=True)); assert state['one']['ag'] and not st   # your undo: done, nothing counted


def test_your_dropped_genre_and_dry(monkeypatch):
    wrote = []; upd = lambda *a, **k: wrote.append(a) or True
    state, _ = _step(monkeypatch, upd, drops=['economics']); assert not wrote and state['one']['ag']
    monkeypatch.setattr(A, 'DRY_RUN', False); state, _ = _step(monkeypatch, upd, dry=True); assert not wrote and 'ag' not in state['one']


def test_one_broken_answer_does_not_stop_the_rest(monkeypatch):
    def answer(t, *a):
        if t == 'one': raise TypeError('x')
        return ['Economics'], True
    state, st = _step(monkeypatch, lambda *a, **k: True, answer, ids=('one', 'two')); assert 'ag' not in state['one'] and state['two']['ag'] and st == {'genres825': 1}


@pytest.fixture
def world(monkeypatch, tmp_path):
    now = int(time.time() * 1000); lib = {'EB': [_item('b', now - 10000)], 'AB': []}; done = []
    monkeypatch.setattr(E, 'items', lambda l: [dict(i, media={**i['media'], 'metadata': dict(i['media']['metadata'])}) for i in lib[l]])
    for n in ('twin_step', 'series_step732', 'fields_step733', 'hidden_swap738', 'cover_check763', 'cover_step742', 'genre_step761', 'series_spelling788', 'spelling_pass790', 'verify_matches771'): monkeypatch.setattr(E, n, lambda *a, **k: None)
    monkeypatch.setattr(E, 'isbn_pub_step755', lambda *a: True); monkeypatch.setattr(E, 'hc_step', lambda l, i, st: done.append(i))
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: set()); monkeypatch.setattr(E, 'load_year_journal', lambda: {}); monkeypatch.setattr(E, 'ebook_genres752', lambda g, *a: g); monkeypatch.setattr(E, 'cover_due765', lambda s: False)
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': dict(lib['EB'][0]['media']['metadata'])}}); monkeypatch.setattr(A, 'genre_blocked756', lambda *a: False)
    def upd(iid, key, t, up, *a, **k): lib['EB'][0]['media']['metadata'].update(up); lib['EB'][0]['updatedAt'] = int(time.time() * 1000) + 60000; return True
    monkeypatch.setattr(A, 'abs_update', upd); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'EBOOK_FAULTS_FILE', str(tmp_path / 'f.json'))
    for n, v in dict(LIBRARY_IDS=['AB'], HARDCOVER_ENABLED=True, HC_STATE={}, HC_CACHE={'EB_b': {'id': 1}}, DRY_RUN=False).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(E, 'editions766', lambda h: None); monkeypatch.setattr(E, 'prefetch819', lambda *a, **k: 0)
    import stock_check; monkeypatch.setattr(stock_check, 'run', lambda *a, **k: None)
    sf = str(tmp_path / 's.json'); A.rw_json(sf, {'b': {'t': now, 'sv': V, 'iv': E.ISBN_VERSION755, 'hv': E.HC_VERSION740}})
    return lib, sf, done


def test_written_genres_make_no_book_due(monkeypatch, world):
    lib, sf, done = world; monkeypatch.setattr(E, 'audible_genres825', lambda *a: (['Economics'], True))
    assert E.run_task(A, ['EB'], sf)['genres825'] == 1 and lib['EB'][0]['media']['metadata']['genres'] == ['Economics']
    st = E.run_task(A, ['EB'], sf); assert st['due'] == 0 and not done and 'genres825' not in st   # second run: nothing


def test_full_processing_keeps_when_audible_was_asked(monkeypatch, world):
    monkeypatch.setitem(A.YS._STATE, 'stopped', None); monkeypatch.setattr(A.YS, '_get', lambda *a, **k: None)  # F1331: while the year sources are blocked a book that waits only for its year stays waiting
    lib, sf, done = world; asked = []; monkeypatch.setattr(E, 'audible_genres825', lambda *a: asked.append(1) or ([], True))
    s = A.rw_json(sf); s['b'].update(yp=True, pb='Junk'); A.rw_json(sf, s)
    for _ in range(3): E.run_task(A, ['EB'], sf)
    s = A.rw_json(sf)['b']; assert done == ['b'] and len(asked) == 1 and s['ag'] and s['pb'] == 'Junk'
