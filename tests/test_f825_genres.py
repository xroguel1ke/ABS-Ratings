import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


class R:
    def __init__(s, prods, code=200): s.p, s.status_code = prods, code
    def json(s): return {'products': s.p}


def _p(title, author='Steven D. Levitt', lang='english', leaf='Economics'):
    return {'asin': 'B0', 'title': title, 'language': lang, 'authors': [{'name': author}], 'category_ladders': [{'ladder': [{'name': 'Money & Finance'}, {'name': leaf}]}]}


def _ask(monkeypatch, prods, code=200, title='Freakonomics'):
    monkeypatch.setattr(A, 'throttle', lambda *a: None); monkeypatch.setattr(A.requests, 'get', lambda *a, **k: R(prods, code))
    return E.audible_genres825(title, 'Steven D. Levitt', 'english', 'api.audible.com', 'www.audible.com')


def test_only_the_same_book(monkeypatch):
    assert _ask(monkeypatch, [_p('Freakonomics: Revised Edition')]) == (['Economics'], True)
    for wrong in (_p('SuperFreakonomics'), _p('Freakonomics', 'Instaread'), _p('Freakonomics', lang='german'), _p('Freakonomics 2')): assert _ask(monkeypatch, [wrong]) == ([], True), wrong['title']


def test_outage_is_no_answer(monkeypatch):
    assert _ask(monkeypatch, [], 429) == ([], False) and _ask(monkeypatch, [], 503) == ([], False)


def test_step(monkeypatch):
    it = lambda i, **k: ('L', {'id': i, 'media': {'metadata': {'title': i, 'authorName': 'A B', 'language': 'English', 'genres': [], **k}}})
    al = [it('new'), it('old'), it('has', genres=['Fantasy']), it('fault')]; V = E.SERIES_VERSION732
    state = {'old': {'t': 1, 'sv': V}, 'has': {'t': 1, 'sv': V}, 'fault': {'t': 1, 'sv': V}, 'new': {'t': 1}}; asked, wrote = [], []
    monkeypatch.setattr(E, 'audible_genres825', lambda t, *a: asked.append(t) or (['Economics'], True)); monkeypatch.setattr(E, 'ebook_genres752', lambda g, *a: g)
    monkeypatch.setattr(A, 'genre_blocked756', lambda *a: False); monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': i, 'genres': []}}})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: wrote.append((i, up)) or True)
    st = {}; E.genre_audible825(al, state, {'L_fault'}, False, st); assert asked == ['old'] and wrote == [('old', {'genres': ['Economics']})] and state['old']['ag'] and st == {'genres825': 1}
    E.genre_audible825([it('old')], state, set(), False, st); assert asked == ['old']  # not again for 60 days
    state['old'].pop('ag'); monkeypatch.setattr(E, 'audible_genres825', lambda *a: ([], False)); E.genre_audible825([it('old')], state, set(), False, {}); assert 'ag' not in state['old']
