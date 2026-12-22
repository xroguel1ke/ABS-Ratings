"""F842: another order of the same series / authors is no change; the folder rule does not undo the audiobook twin."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import abs_series as SR
import ebook_meta as E
S = lambda *n: [{'name': x, 'sequence': q} for x, q in n]


def _run(mp, up, old, src='x', last=None):
    sent = []
    class R:
        status_code = 200; ok = True; text = ''
        def raise_for_status(self): pass
        def json(self): return {}
    mp.setattr(A, 'DRY_RUN', False); mp.setattr(A, 'journal_last', lambda k, f: last); mp.setattr(A, 'journal_change', lambda *a, **k: None)
    mp.setattr(A.abs_session, 'patch', lambda u, **k: sent.append(k.get('json')) or R())
    ok = A.abs_update('i', 'L_i', 'T', up, old, src); return ok, sent


def test_order_only(monkeypatch):
    a, b = ('Star Wars: Padmé', '3'), ('Star Wars: The Padmé Trilogy', '3')
    assert _run(monkeypatch, {'series': S(b, a)}, {'series': S(a, b)}) == (True, [])
    # authors: a new order IS written (F402 relinks the first author alone, then the whole list - ABS keeps it)
    ok, sent = _run(monkeypatch, {'authors': [{'name': 'B'}, {'name': 'A'}]}, {'authors': [{'id': '1', 'name': 'A'}, {'id': '2', 'name': 'B'}]})
    assert ok and [[x['name'] for x in p['metadata']['authors']] for p in sent] == [['B'], ['B', 'A']]
    u = ('Star Wars', None)
    assert _run(monkeypatch, {'series': S(b, a, u)}, {'series': S(a, b, u)}) == (True, [])       # Queen's Hope: umbrella already last
    assert _run(monkeypatch, {'series': S(a, u)}, {'series': S(u, a)})[1]                        # F694: umbrella behind the sub-series
    ok, sent = _run(monkeypatch, {'series': S(b, a), 'language': 'German'}, {'series': S(a, b), 'language': 'English'}); assert ok and sent and 'series' not in str(sent)
    assert _run(monkeypatch, {'series': S(a, ('Star Wars: The Padmé Trilogy', '4'))}, {'series': S(a, b)})[1]     # another number is a change
    assert _run(monkeypatch, {'series': S(a)}, {'series': S(a, b)})[1]


def test_folder_series_after_twin(monkeypatch):
    k, m = ('Kingfountain', '0.5'), ('Muirwood and Mirrowen', None)
    last = {'source': 'ebook_twin725', 'old': S(k, m), 'new': S(k)}
    assert _run(monkeypatch, {'series': S(k, m)}, {'series': S(k)}, 'folder_series', last) == (False, [])
    assert _run(monkeypatch, {'series': S(k, m)}, {'series': S(k)}, 'folder_series', None)[1]
    assert _run(monkeypatch, {'series': S(k, ('Other', None))}, {'series': S(k)}, 'folder_series', last)[1]


def test_series_order842():
    a, b, u = ('Star Wars: Padmé', '3'), ('Star Wars: The Padmé Trilogy', '3'), ('Star Wars', None)
    f = lambda n, o: (lambda r: r and [x['name'] for x in r])(SR.series_order842(S(*n), S(*o)))
    assert f([b, a, u], [a, b, u]) is None and f([a, u, b], [u, a, b]) is None
    assert f([b, a, u], [u, a, b]) == [a[0], b[0], u[0]]     # umbrella last, the sub-series in ABS's order (the only form F694 can write)
    n = S(a, b); assert SR.series_order842(n, S(a, b)) is n and SR.series_order842(n, S(a)) is n and SR.series_order842(n, []) is n


def test_umbrella_with_two_subs(monkeypatch):
    a, b, u = ('Star Wars: Padmé', '3'), ('Star Wars: The Padmé Trilogy', '3'), ('Star Wars', None)
    ok, sent = _run(monkeypatch, {'series': S(b, a, u)}, {'series': S(u, a, b)})
    assert ok and [[x['name'] for x in p['metadata']['series']] for p in sent] == [[a[0], b[0]], [a[0], b[0], u[0]]]


def test_same_list_is_written(monkeypatch):
    # series_spelling788 finishes a stopped merge with the final name as 'old': ABS still holds the temporary one
    assert _run(monkeypatch, {'series': S(('X', '1'))}, {'series': S(('X', '1'))}, 'series_spelling788')[1]


def test_twin_order_not_reported(monkeypatch):
    monkeypatch.setattr(E, 'A', A)
    a, b = ('Discworld', '6'), ('Discworld: Witches', '2')
    eb = lambda *s: {'title': 'Wyrd Sisters', 'authors': [{'name': 'Terry Pratchett'}], 'series': S(*s), 'language': 'English'}
    assert 'series' not in E.ebook_updates(eb(b, a), eb(a, b), 'k', {})[0]
    assert 'series' in E.ebook_updates(eb(b), eb(a, b), 'k', {})[0]


def test_franchise_case_step_links_again(monkeypatch):
    # the case step unlinked a series this book keeps under the same name: the second write must not be 'the same entries as before'
    x, y = 'Star Wars: Reign Of The Empire', 'Star Wars: Reign of the Empire'
    r = lambda i: {'id': i, 'lib': 'L', 'title': i, 'subtitle': '', 'series': S((x, '1')), 'tags': set(), 'genres': [], 'authors': ['A']}
    monkeypatch.setattr(SR, 'franchise_fix692', lambda t, st, ser, *a, **k: (t, st, S((y, '1')) if t == 'one' else ser, []))
    calls = []
    SR.franchise_books692({'dry_run': False, 'abs_update': lambda *a, **k: calls.append(a) or True}, [r('one'), r('two')])
    two = [(c[3]['series'], c[4]['series']) for c in calls if c[0] == 'two']
    assert two == [([], S((x, '1'))), (S((x, '1')), [])]
    assert [c[4]['series'] for c in calls if c[0] == 'one'] == [S((x, '1'))] * 2
