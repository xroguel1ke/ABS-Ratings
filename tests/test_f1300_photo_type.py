"""F1300: photos uploaded to Hardcover are served as 'application/octet-stream' and ABS refuses them - the same photo is offered again as JPEG by Hardcover's own picture service."""
import json, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, authors_meta as M

HC = 'https://assets.hardcover.app/author/151072/b9e9b7aa-f077.png'


class R:
    def __init__(self, code, text='', j=None): self.status_code, self.text, self._j = code, text, j
    def json(self): return self._j


@pytest.fixture
def go(monkeypatch):
    sent, notes = [], []
    class S:
        def post(self, url, json=None, **k):
            sent.append(json['url'])
            return R(200, '', {'author': {'imagePath': '/x.jpg'}}) if 'type=jpeg' in json['url'] and not S.bad else R(400, 'Invalid content type "application/octet-stream"')
    S.bad = False
    monkeypatch.setattr(M, 'A', A, raising=False); monkeypatch.setattr(A, 'abs_session', S()); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'scan_gate', lambda *a, **k: None)
    monkeypatch.setattr(A, 'journal_change', lambda *a, **k: notes.append(a)); monkeypatch.setattr(M, 'undone', lambda *a: False); monkeypatch.setattr(M, 'PHOTO_WAIT', 0); monkeypatch.setattr(M, 'FAILED', set())
    return lambda u, bad=False: (setattr(S, 'bad', bad), M._WROTE.clear(), sent.clear(), notes.clear(), M.write_author('l', {'id': 'a', 'name': 'Robert Jordan'}, 'author_image', u, 'authors773: hardcover'), list(sent), len(notes))[4:]


def test_the_refused_photo_is_offered_as_jpeg(go):
    ok, sent, n = go(HC); assert ok and n == 1 and sent == [HC, f'https://img.hardcover.app/enlarge?url={HC}&width=600&type=jpeg']


def test_refused_twice_is_an_error_without_a_journal_entry(go):
    ok, sent, n = go(HC, bad=True); assert not ok and n == 0 and len(sent) == 2


def test_other_hosts_are_not_sent_there(go):
    ok, sent, n = go('https://images-na.ssl-images-amazon.com/x.jpg'); assert not ok and len(sent) == 1
    for u in ('', None, 'http://assets.hardcover.app/a.png', 'https://assets.hardcover.app.evil.org/a.png', HC + '?a=1&url=x', HC + '\n'): assert M.as_jpeg1300(u) == ''


def test_undo_puts_such_a_photo_back():
    import abs_undo as U
    sent = []
    class S:
        def get(self, url, **k): r = R(200, '', {'imagePath': '/x.jpg'}); return r
        def post(self, url, json=None, **k): sent.append(json['url']); return R(200) if 'type=jpeg' in json['url'] else R(400, 'Invalid content type "application/octet-stream"')
    e = lambda old: {'item': 'author:a', 'field': 'author_image', 'old': old, 'new': 'http://p', 'run': 'r', 'ts': 't'}
    assert U.undo_author(S(), 'http://abs', e(HC))[0] == 'ok' and sent == [HC, M.as_jpeg1300(HC)]
    sent.clear(); assert U.undo_author(S(), 'http://abs', e('http://old/x.jpg'))[0] == 'fail' and len(sent) == 1


def test_the_state_settles(go, monkeypatch):
    from collections import Counter
    go(HC); M._WROTE.clear(); a = {'id': 'a', 'name': 'Robert Jordan', 'description': 'text', 'asin': 'B1', 'numBooks': 3}; pl = {'wrong': {}, 'bio': '', 'image': HC, 'image_src': 'hardcover', 'asin': '', 'why_image': ''}; state = {'a': {'t': 0, 'name': 'Robert Jordan', 'n': 3, 'again': 1}}; open_ = {}
    assert M.due(a, state['a'], 86401) and not M.due(a, state['a'], 86399)                 # tried again after a day, whatever n says
    M.write_person({'objs': [{'a': a, 'lib': 'l'}]}, pl, {'a'}, state, open_, Counter(), 100000)
    assert state['a'].get('done') and 'again' not in state['a'] and not open_ and not M.due({**a, 'imagePath': '/x.jpg'}, state['a'], 10 ** 9, ['B1'])
