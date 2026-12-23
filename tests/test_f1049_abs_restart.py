"""F1049: a library listing survives a restart of ABS."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest, requests
import abs_ratings as A

U = 'http://abs/api/libraries/114068f9-142d-4524-b0ef-a349354b5f88/items'


class R:
    def __init__(self, code=200, content=b'{"results": [{"id": "a"}]}'): self.status_code, self.content = code, content


@pytest.fixture
def ask(monkeypatch):
    log = {'n': 0, 'slept': []}; monkeypatch.setattr(A, '_DOWN1049', {'until': 0.0})
    monkeypatch.setattr(A.time, 'sleep', log['slept'].append)
    def go(answers, method='GET', url=U):
        A.lists_forget951(); log.update(n=0); log['slept'].clear(); it = iter(answers)
        def request(self, m, u, *a, **k):
            log['n'] += 1; x = next(it)
            if isinstance(x, Exception): raise x
            return x
        monkeypatch.setattr(requests.Session, 'request', request)
        return A.TimeoutSession().request(method, url)
    go.log = log; return go


def test_listing_is_asked_again(ask):
    assert ask([requests.ConnectionError('reset'), R(503, b''), R()]).status_code == 200 and ask.log['n'] == 3 and ask.log['slept'] == [3, 7]


def test_gives_up_after_a_minute(ask):
    with pytest.raises(requests.ConnectionError): ask([requests.ConnectionError('down')] * 9)
    assert ask.log['n'] == 5 and sum(ask.log['slept']) == 55
    A._DOWN1049['until'] = 0.0; assert ask([R(502, b'')] * 9).status_code == 502 and ask.log['n'] == 5


def test_waits_once_not_for_every_listing(ask):  # 30 passes x 4 libraries
    with pytest.raises(requests.ConnectionError): ask([requests.ConnectionError('down')] * 9)
    for _ in range(3):
        with pytest.raises(requests.ConnectionError): ask([requests.ConnectionError('down')] * 9)
        assert ask.log['n'] == 1 and not ask.log['slept']
    assert ask([R()]).status_code == 200 and ask([requests.ConnectionError('down'), R()]).status_code == 200 and ask.log['slept'] == [3]  # it answered again


def test_cut_answer_yes_slow_answer_no(ask):
    assert ask([requests.exceptions.ChunkedEncodingError('Connection broken: IncompleteRead'), R()]).status_code == 200
    with pytest.raises(requests.ConnectionError): ask([requests.ConnectionError("HTTPConnectionPool(host='abs', port=80): Read timed out.")] * 9)  # requests' word for a time-out in the middle of the answer
    assert ask.log['n'] == 1


def test_nothing_else_is_repeated(ask):
    for args in (dict(url='http://abs/api/items/x'), dict(method='PATCH', url='http://abs/api/items/x/media'), dict(method='POST')):
        with pytest.raises(requests.ConnectionError): ask([requests.ConnectionError('down')] * 9, **args)
        assert ask.log['n'] == 1 and not ask.log['slept']
    for e in (requests.ReadTimeout('slow'), requests.ConnectTimeout('slow')):
        with pytest.raises(requests.Timeout): ask([e] * 9)
        assert ask.log['n'] == 1
    assert ask([R(404, b'')]).status_code == 404 and ask.log['n'] == 1
