"""F843: a value this tool wrote after the run had stored its values is no outside change."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A


def test_own_late_write(monkeypatch):
    it = lambda p: {'media': {'metadata': {'title': 'T', 'publisher': p}}}; last = {'v': {'new': 'Wait But Why', 'source': 'spelling790'}}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: last['v'])
    fp = lambda: monkeypatch.setattr(A, 'LAST_WRITTEN', {'k': {'publisher': {'ours': 'wbw press', 'old': ''}}})
    fp(); assert A.watch_changes('k', it('Wait But Why')) is None and A.LAST_WRITTEN['k']['publisher']['ours'] == 'wait but why'
    fp(); assert A.watch_changes('k', it('Someone Else')) == 'reverted'      # not our last write: checked again
    last['v'] = None; fp(); assert A.watch_changes('k', it('Wait But Why')) == 'reverted'
    last['v'] = {'new': '', 'source': 'x'}; fp(); assert A.watch_changes('k', it('')) == 'reverted'


def test_hand_fix_and_asin_are_checked_again(monkeypatch):
    src = {}; monkeypatch.setattr(A, 'journal_last', lambda k, f: {'old': 'x', 'new': 'B0NEW', **src})
    fp = lambda f: monkeypatch.setattr(A, 'LAST_WRITTEN', {'k': {f: {'ours': 'b0old', 'old': ''}}})
    it = lambda f: {'media': {'metadata': {'title': 'T', f: 'B0NEW'}}}
    src['source'] = 'hardcover_asin'; fp('asin'); assert A.watch_changes('k', it('asin')) == 'reverted'
    src['source'] = 'manual'; fp('publisher'); assert A.watch_changes('k', it('publisher')) == 'reverted'
    src['source'] = 'spelling790'; fp('publisher'); assert A.watch_changes('k', it('publisher')) is None


def test_tried_books_last():
    b = lambda i: {'_lib': 'L', 'id': i}
    assert [x['id'] for x in A.urgent_order844([b('tried'), b('changed'), b('new'), b('changed2')], {'L_changed': 'x', 'L_changed2': 'x'}, {'L_tried': 2, 'L_changed2': 1})] == ['new', 'changed', 'changed2', 'tried']


def test_old_value_follows(monkeypatch):
    # tool: A -> B (stored) -> C (journal only); then an ABS rescan brings B back: 'back at its old value', the title is written again
    it = lambda t: {'media': {'metadata': {'title': t}}}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'old': 'B', 'new': 'C', 'source': 'applied:x'})
    monkeypatch.setattr(A, 'LAST_WRITTEN', {'k': {'title': {'ours': 'b', 'old': 'a'}}})
    assert A.watch_changes('k', it('C')) is None and A.LAST_WRITTEN['k']['title'] == {'ours': 'c', 'old': 'b'}
    i = it('B'); assert A.watch_changes('k', i) == 'reverted' and i['_reapply'] == ['title']


def test_tried_books_not_starved(monkeypatch):
    monkeypatch.setattr(A, 'MAX_BATCH_SIZE', 20)
    new, tried = [{'_lib': 'L', 'id': f'n{i}'} for i in range(50)], [{'_lib': 'L', 'id': f't{i}'} for i in range(5)]
    failed = {f'L_t{i}': 1 for i in range(5)}
    out = A.urgent_order844(tried + new, {}, failed)
    assert sorted(x['id'] for x in out) == sorted(x['id'] for x in new + tried)
    assert [x['id'] for x in out[:20]] == [f'n{i}' for i in range(18)] + ['t0', 't1']
    assert [x['id'] for x in A.urgent_order844(tried + new[:3], {}, failed)] == ['n0', 'n1', 'n2', 't0', 't1', 't2', 't3', 't4']
    monkeypatch.setattr(A, 'MAX_BATCH_SIZE', 1); assert A.urgent_order844(tried + new, {}, failed)[0]['id'] == 'n0'
