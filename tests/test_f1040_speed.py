"""F1040 - F1048: the same answers with less work (journal read by words, texts and listings from memory, compact state files), repeats of the cover search in small shares."""
import json, os, re, sqlite3, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest, requests
import abs_ratings as A, abs_series as S, ebook_meta as E
from test_f853_audiobook_cover import world, jpg, art, listed  # noqa: F401 (fixture)
E.A = A


# ---- F1040
@pytest.mark.parametrize('c', [b'', b'x', b'"a"', b'\n\n"a"\n', b'"b" "a"\n"a"\xff\n"a" "a"\nz\n"b"', b'q' * (9 << 20) + b'"a"\n"b"', b'"a"' + b'y' * (8 << 20) + b'\nz\n"b"\n'])
def test_f1040_the_same_lines_as_reading_all(tmp_path, c):
    p = tmp_path / 'j'; p.write_bytes(c)
    for w in (('"a"',), ('"a"', '"b"'), ('nothing',)):
        with open(p, encoding='utf-8', errors='replace') as f: assert list(S.journal_lines(str(p), *w)) == [l for l in f if any(x in l for x in w)]


def test_f1040_no_file_is_an_oserror(tmp_path):
    with pytest.raises(OSError): list(S.journal_lines(str(tmp_path / 'none'), '"a"'))


def test_f1040_cut_short_while_it_is_read(tmp_path):  # a mapped file would end the process here
    p = tmp_path / 'j'; p.write_bytes(b'"a"\n' * 3_000_000); g = S.journal_lines(str(p), '"a"'); next(g); open(p, 'wb').close(); assert sum(1 for _ in g) < 3_000_000


# ---- F1041 / F1044
@pytest.mark.parametrize('f', [A._plain_text, A.text_language, A.normalize_desc, A.strip_rating_block, A.clean_marks793])
def test_f1041_the_same_text_from_memory(f):
    for t in ('', 'The man was in the city and he had not seen it.', '<p>Das ist die Geschichte von dem Mann</p><br>x', 'a &amp; b – “c”'):
        for _ in range(2): assert f(t) == f.__wrapped__(t)


def test_f1044_answers_are_own_copies():
    for f, x in ((lambda: A.split_series_name('Dune #1'), [('Dune', '1')]), (lambda: E.author_list732('Ann Lee and Bo Ray, Cy'), ['Ann Lee', 'Bo Ray', 'Cy'])):
        a = f(); assert a == x; a.append('spoiled'); assert f() == x


def test_f1044_known_genres_follow_every_change(monkeypatch):
    monkeypatch.setattr(A, 'AUD_GENRES', {'Fantasy'}); a = A.known_genre_keys(); k = S.genre_key('Zebra Studies'); assert k not in a; a.add(k); assert k not in A.known_genre_keys()
    A.AUD_GENRES.add('Zebra Studies'); assert k in A.known_genre_keys(); A.AUD_GENRES.discard('Zebra Studies'); assert k not in A.known_genre_keys()


def test_f1044_kept_answers(monkeypatch, tmp_path):
    p = str(tmp_path / 'h.sqlite'); z = lambda d: zlib.compress(json.dumps(d).encode()); c = sqlite3.connect(p); c.execute('CREATE TABLE a (k TEXT PRIMARY KEY, until REAL, v BLOB)')
    c.executemany('INSERT INTO a VALUES (?,?,?)', [('good', time.time() + 99, z({'x': 1})), ('old', time.time() - 1, z({'x': 2})), ('torn', time.time() + 99, b'??')]); c.commit()
    monkeypatch.setattr(E, '_KEEP855', {'path': p, 'hits': 0})
    assert [E.answer_get855(k) for k in ('good', 'old', 'torn', 'none')] == [{'x': 1}, None, None, None]
    E.answer_put855('good', {'x': 3}); assert E.answer_get855('good') == {'x': 3}
    c.execute('INSERT INTO a VALUES (?,?,?)', ('later', time.time() + 99, z({'x': 4}))); c.commit(); assert E.answer_get855('later') == {'x': 4}  # written by another process
    open(tmp_path / 'bad', 'w').write('no database'); monkeypatch.setattr(E, '_KEEP855', {'path': str(tmp_path / 'bad'), 'hits': 0}); assert E.answer_get855('good') is None


# ---- F1043 / F1045
@pytest.fixture
def abs_(monkeypatch):
    w = {'calls': [], 'v': 1}
    def req(self, method, url, **k):
        r = requests.Response(); r.status_code = 200; w['calls'].append((method.upper(), url.split('/api/')[1])); lib = url.split('/')[-2]
        r._content = json.dumps({'results': [{'id': f'{lib}-1', 'v': w['v']}]}).encode(); return r
    monkeypatch.setattr(requests.Session, 'request', req); monkeypatch.setattr(A, 'abs_session', A.TimeoutSession()); monkeypatch.setattr(A, 'ABS_URL', 'http://abs'); A.lists_forget951(); E._ITEMS1043.clear()
    w['asked'] = lambda: [u.split('/')[1] for m, u in w['calls'] if m == 'GET']
    yield w
    A.lists_forget951(); E._ITEMS1043.clear()


def test_f1043_every_pass_has_its_own_books(abs_):
    a = E.items('L'); a[0]['v'] = 'spoiled'; a.append(1); assert E.items('L') == [{'id': 'L-1', 'v': 1}] and abs_['asked']() == ['L']
    abs_['v'] = 2; A.lists_forget951(); assert E.items('L')[0]['v'] == 2


def test_f1045_a_write_to_one_book_makes_only_its_library_old(abs_):
    both = lambda: (E.items('L'), E.items('M')); both(); s = A.abs_session
    for u in ('media', 'cover'):
        abs_['calls'].clear(); s.patch(f'http://abs/api/items/L-1/{u}'); both(); assert abs_['asked']() == ['L']
    abs_['calls'].clear(); s.patch('http://abs/api/items/L-1/media'); s.patch('http://abs/api/items/L-1/media'); both(); assert abs_['asked']() == ['L']  # written twice, not listed in between
    for m, u in (('patch', 'items/unknown/media'), ('patch', 'series/s'), ('patch', 'authors/a'), ('post', 'items/batch/update'), ('post', 'libraries/L/scan'), ('delete', 'items/L-1')):
        abs_['calls'].clear(); getattr(s, m)(f'http://abs/api/{u}'); both(); assert abs_['asked']() == ['L', 'M'], u


def test_f1045_a_book_that_left_the_library(abs_):
    E.items('L'); E.items('M'); s = A.abs_session; url = 'http://abs/api/libraries/L/items'
    s.patch('http://abs/api/items/L-1/media'); assert url in A._STALE1045
    E.items('L'); assert url not in A._STALE1045  # listed anew: the old text is not needed any more
    A._STALE1045[url] = b'"gone"'; abs_['calls'].clear(); s.patch('http://abs/api/items/gone/media'); E.items('L'); E.items('M'); assert abs_['asked']() == ['L', 'M']


# ---- F1046
def test_f1046_compact_files_hold_the_same(tmp_path):
    d = {'a': {'t': 'Ü', 'n': [1, 2.5, None]}}
    for n in ('ebook_snapshot.json', 'other.json'): A.rw_json(str(tmp_path / n), d); assert json.load(open(tmp_path / n, encoding='utf-8')) == d
    assert os.path.getsize(tmp_path / 'ebook_snapshot.json') < os.path.getsize(tmp_path / 'other.json')


# ---- F1047
def test_f1047_repeats_in_small_shares_by_day(world, monkeypatch, caplog):
    W = world; caplog.set_level('INFO'); night = [False]; monkeypatch.setattr(E, 'night1047', lambda now=None: night[0])
    for i in range(6): W['add'](f'o{i}', f'Stalingrad {"ABCDEF"[i]}', None)
    assert W['run']() == {'not found': 6} and 'searching a better picture for up to 6 books' in caplog.text and W['run']() == {}
    for i in range(6): W['age'](f'o{i}', 8)
    W['add']('n1', 'Crete', None); assert W['run']() == {'not found': 1 + E.REPEAT1047, 'later': 6 - E.REPEAT1047} and W['state']()['n1']['n'] == 1  # the new one always
    night[0] = True; assert W['run']() == {'not found': 6 - E.REPEAT1047} and all(W['state']()[f'o{i}']['n'] == 2 for i in range(6))


def test_f1047_no_answer_does_not_block_the_day(world, monkeypatch):
    W = world; monkeypatch.setattr(E, 'night1047', lambda now=None: False); W['silent'].update(('apple', 'ol'))
    for i in range(5): W['add'](f'o{i}', f'Stalingrad {"ABCDE"[i]}', None)
    assert W['run']()['no answer'] == 5; r = W['run'](); assert r['no answer'] == E.REPEAT1047 and r['later'] == 5 - E.REPEAT1047
    monkeypatch.setattr(E, 'full', lambda i: next(x for x in W['items'] if x['id'] == i))
    assert W['run'](only=[f'AUD_o{i}' for i in range(5)])['no answer'] == 5  # the books of an import run: all


def test_f1047_the_scheduled_run_at_midnight_counts_as_night():
    at = lambda h: time.mktime((2026, 12, 23, h, 5, 0, 0, 0, -1))
    assert [E.night1047(at(h)) for h in (0, 3, 6, 12, 18)] == [True, True, False, False, False]


def test_f1047_a_new_list_entry_is_no_repeat(world, monkeypatch):  # F1032 'READER': its last search got no answer
    W = world; monkeypatch.setattr(E, 'night1047', lambda now=None: False); monkeypatch.setattr(E, 'REPEAT1047', 0); W['silent'].update(('apple', 'ol'))
    W['add']('o1', 'Stalingrad', jpg(art(185, 273))); assert W['run']()['no answer'] == 1 and W['run']() == {'later': 1}
    listed(W, o1='READER'); assert W['run']()['no answer'] == 1
