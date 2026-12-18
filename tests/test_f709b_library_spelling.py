import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A


def _facts(monkeypatch, facts):
    me = A._first_author('Ray Bradbury')
    monkeypatch.setattr(A, 'SERIES_FACTS', {('L', k.lower()): {'name': k, 'n': n, 'authors': {me}, 'folders': {'GreenTown'}} for k, n in facts.items()})


def _item(folder='GreenTown', title='03 - Farewell Summer {Robert Fass}'):
    return {'path': f'/audiobooks/Ray Bradbury/{folder}/{title}', 'relPath': f'Ray Bradbury/{folder}/{title}', 'addedAt': time.time() * 1000,
            'media': {'metadata': {'title': 'Farewell Summer'}}}


def _run(series, aud):
    out, notes = A.series_cleanup('L', _item(), [dict(x) for x in series], aud, ['Ray Bradbury'], set(), True, 'English')
    return [(x['name'], x.get('sequence')) for x in out], notes


def test_rerun_takes_library_spelling(monkeypatch):
    _facts(monkeypatch, {'GreenTown': 1, 'Green Town': 1})
    out, _ = _run([{'name': 'Green Town', 'sequence': '3'}], [{'name': 'Green Town', 'sequence': '3'}])
    assert out == [('GreenTown', '3')]


def test_import_keeps_library_spelling(monkeypatch):
    _facts(monkeypatch, {'GreenTown': 2})
    out, _ = _run([{'name': 'GreenTown', 'sequence': '3'}], [{'name': 'Green Town', 'sequence': '3'}])
    assert out == [('GreenTown', '3')]


def test_new_series_takes_audible_spelling(monkeypatch):
    _facts(monkeypatch, {'GreenTown': 1})
    out, _ = _run([{'name': 'GreenTown', 'sequence': '3'}], [{'name': 'Green Town', 'sequence': '3'}])
    assert out == [('Green Town', '3')]


def test_older_book_not_flipped(monkeypatch):
    _facts(monkeypatch, {'GreenTown': 1, 'Green Town': 1})
    out, _ = A.series_cleanup('L', _item(title='02 - Something Wicked This Way Comes {Paul Giamatti}'), [{'name': 'GreenTown', 'sequence': '2'}],
                              [{'name': 'GreenTown', 'sequence': '2'}], ['Ray Bradbury'], set(), True, 'English')
    assert [(x['name'], x.get('sequence')) for x in out] == [('GreenTown', '2')]
