"""F864: no 'aka' in an author's name; F863: series numbers of e-books without an audiobook, asked in bulk."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A


def test_aka():
    R = lambda au, i='1': ('L', i, au, [], 'Robert Galbraith', False)
    assert E.author_plan856([R(['Robert Galbraith aka J.K. Rowling'])]) == {('L', '1'): ['Robert Galbraith']}
    assert E.author_plan856([R(['Akaki Tsereteli']), R(['Robert Galbraith'], '2')]) == {}


def test_aka_only_when_the_rest_is_known():
    R = lambda au, i='1', fo='Robert Galbraith': ('L', i, au, [], fo, False)
    assert E.author_plan856([R(['Robert Galbraith (aka J.K. Rowling)', 'Robert Galbraith'])]) == {('L', '1'): ['Robert Galbraith']}      # never twice
    assert E.author_plan856([R(['Nobody aka Someone'], fo='X'), R(['Nobody'], '2', 'Y')]) == {('L', '1'): ['Nobody']}
    for a in ('Jean Aka Kouassi', 'Aka Morchiladze', 'Nobody aka Someone'): assert E.author_plan856([R([a], fo='Somebody Else')]) == {}, a


def _setup(monkeypatch, tmp_path, T, N, P, cache):
    import types
    asked, w, store = [], [], {}
    def live(q, v, wait=60): asked.append(v['i']); return {'books': [{'id': i, 'title': T.get(i, 'x'), 'cached_featured_series': {'position': P.get(i), 'featured': True, 'series': {'name': N.get(i, '')}}} for i in v['i'] if i in T]}
    monkeypatch.setattr(E, '_hc_live855', live); monkeypatch.setattr(E, 'answer_get855', store.get); monkeypatch.setattr(E, 'answer_put855', lambda k, d, spread=None: store.__setitem__(k, d))
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'RESULTS', {}); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: []); monkeypatch.setattr(A, 'HC_STATE', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); monkeypatch.setattr(A, 'HC_CACHE', cache)
    monkeypatch.setattr(A, 'abs_update', lambda *a, **k: w.append((a[0], a[3]['series'])) or True)
    return types.SimpleNamespace(asked=asked, w=w, store=store, file=tmp_path / 'ebook_series_check863.json')


def md(i, t, s, folder=None, au='X'):
    return {'id': i, 'path': f'/data/media/books/ebooks/X/{folder or t}', 'relPath': f'X/{folder or t}', 'media': {'tags': [], 'metadata': {'title': t, 'authorName': au, 'seriesName': s}}}


def _full(monkeypatch, items):
    def full(i):
        m = next(x for _, x in items if x['id'] == i); f = json.loads(json.dumps(m)); d = f['media']['metadata']; d['series'] = [{'name': n, 'sequence': q or None} for n, q in A.split_series_name(d['seriesName'])]; return f
    monkeypatch.setattr(E, 'full', full)


def test_bulk_and_numbers(monkeypatch, tmp_path):
    T, N, P = {1: 'The Fold', 2: 'Lone', 3: 'Third', 5: 'Six', 6: 'Seven'}, {1: 'Threshold', 2: 'Sun Eater', 3: 'Alpha', 5: 'Beta', 6: 'Gamma'}, {1: 2, 2: 4.5, 3: 9, 5: 3.0, 6: 4}
    x = _setup(monkeypatch, tmp_path, T, N, P, {f'L_{k}': {'id': i} for k, i in (('a', 1), ('b', 2), ('c', 3), ('d', 4), ('e', 4), ('f', 5), ('g', 6), ('h', 7))})
    eb = [('L', md('a', 'The Fold', 'Threshold Universe')), ('L', md('b', 'Lone', '')), ('L', md('c', 'Third', 'Alpha #3')), ('L', md('d', 'Twin', '')), ('L', md('e', 'Moved', 'S #1', 'Shop Name of Moved')),
          ('L', md('f', 'Six', 'Beta')), ('L', md('g', 'Seven', 'Gamma', 'Gamma/05 - Seven')), ('L', md('h', 'Unknown', ''))]
    au = [('AU', {**md('z', 'Twin', ''), 'path': '/data/media/books/audiobooks/X/Twin {N}'}), ('AU', {**md('y', 'Moved', 'S #1'), 'path': '/data/media/books/audiobooks/X/S/01 - Moved {N}'}),
          ('AU', {**md('v', 'Another Beta', 'Beta #3'), 'path': '/data/media/books/audiobooks/X/Beta/03 - Another Beta {N}'})]
    _full(monkeypatch, eb); E.ebook_numbers863(eb, au, False, {})
    assert x.asked == [[1, 2, 3, 5, 6, 7]]                       # one request; not the e-books with an audiobook, also in another folder ('Moved')
    assert x.w == [('a', [{'name': 'Threshold Universe', 'sequence': '2'}])]  # 'Six': an audiobook holds Beta #3; 'Seven': its folder says 5
    assert [y['item'] for y in json.load(open(x.file))] == ['b', 'c', 'f', 'g'] and json.load(open(x.file))[0]['hardcover'] == 'Sun Eater #4.5'
    eb.append(('L', md('n', 'New', ''))); A.HC_CACHE['L_n'] = {'id': 9}; x.asked.clear(); E.ebook_numbers863(eb, au, False, {}); assert x.asked == [[9]]  # only the new one


def test_no_or_half_answer(monkeypatch, tmp_path):
    x = _setup(monkeypatch, tmp_path, {}, {}, {}, {f'L_{i}': {'id': i} for i in range(1, 151)}); eb = [('L', md(str(i), f'T {i}', 'S')) for i in range(1, 151)]
    x.file.write_text('["old"]'); n = []
    def live(q, v, wait=60): n.append(len(v['i'])); return None if len(n) == 2 else {'books': []}
    monkeypatch.setattr(E, '_hc_live855', live); E.ebook_numbers863(eb, [], False, {})
    assert n == [100, 50] and x.w == [] and json.load(open(x.file)) == ['old'] and len(x.store) == 100   # the list stays, the unanswered 50 are asked again
    E.ebook_numbers863(eb, [], True, {}); assert n[2:] == [50] and json.load(open(x.file)) == ['old']     # a dry run writes no list
    E.ebook_numbers863(eb, [], False, {}); assert len(n) == 3 and json.load(open(x.file)) == []


def test_shapes():
    f = lambda **k: E.featured863({'cached_featured_series': {'series': {'name': 'Alpha'}, 'featured': True, **k}})
    assert f(position=2.0) == 'Alpha #2' and f(position=2.5) == 'Alpha #2.5' and f(position=None) == 'Alpha' and f(position=1, details='1-3') == 'Alpha #1-3' and f(position=0) == 'Alpha #0' and f(position=0.0, featured=False) == 'Alpha'
    for b in (None, {}, {'cached_featured_series': None}, {'cached_featured_series': 'x'}, {'cached_featured_series': {'series': None, 'position': 1}}, {'cached_featured_series': []}): assert E.featured863(b) == ''
    assert E.featured863({'cached_featured_series': '{"series": {"name": "A"}, "position": 3}'}) == 'A #3'


def test_store_keeps_it(monkeypatch, tmp_path):
    import time
    monkeypatch.setattr(E, '_KEEP855', {'path': None, 'hits': 0}); monkeypatch.setenv('DATA_DIR', str(tmp_path)); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A.recorder, 'REPLAY_DIR', None); monkeypatch.setattr(A.recorder, 'RECORD_DIR', None); E.open_answers855()
    n = []; monkeypatch.setattr(E, '_hc_live855', lambda q, v, wait=60: n.append(v['i']) or {'books': [{'id': 1, 'title': 'T', 'cached_featured_series': None}]})
    assert E.hc_series863([1, 2]) == ({1: ('T', '')}, True) and E.hc_series863([1, 2]) == ({1: ('T', '')}, True) and n == [[1, 2]]
    t = time.time; monkeypatch.setattr(time, 'time', lambda: t() + 3 * 86400); E.hc_series863([1, 2]); assert n[1:] == [[2]]   # not found: again after 2 days
