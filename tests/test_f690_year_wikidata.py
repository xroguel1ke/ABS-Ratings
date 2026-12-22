"""F690 (batch 42, user decision 2026-12-15: publishedYear = ALWAYS the year of the first BOOK publication): Wikidata's earliest P577
of the work first, Hardcover's year when Open Library agrees second, then the F689 Hardcover logic / Audible's year. Disk cache with
negative answers re-asked after 60 days, a per-run cap, no answer = no change; library books only with YEAR_WD_LIBRARY=true; offline
replay from recorded answers (tests/fixtures/f690/rec: recorded 2026-12-15 from the gold.tsv evaluation)."""
import json
import os
import subprocess
import sys
import time

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, D)
os.environ.setdefault('DATA_DIR', '/tmp/f690_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import pytest  # noqa: E402
import abs_ratings as A  # noqa: E402
import year_source as Y  # noqa: E402

REC = os.path.join(D, 'tests', 'fixtures', 'f690', 'rec')


def _body(name):
    return json.loads(json.load(open(os.path.join(REC, name), encoding='utf-8'))['body'])


def _b(q, how, d, prec=9, ans='Jeff Shaara', tys='Q7725634', ed=None, pin=None, rk='NormalRank'):
    r = {'w': {'value': f'http://www.wikidata.org/entity/{q}'}, 'how': {'value': how}, 'd': {'value': d}, 'prec': {'value': str(prec)},
         'rk': {'value': f'http://wikiba.se/ontology#{rk}'}, 'ans': {'value': ans}, 'tys': {'value': tys}}
    if ed: r['ed'] = {'value': ed}
    if pin: r['pin'] = {'value': pin}
    return r


# ---- parsing / choosing
def test_recorded_answers_parse():
    fog = Y.wd_parse(_body('4c993f852acdc8e6cf2061f73e50a0ea79e2b4ca.json'), ['Ken Follett'])
    assert Y.wd_year(fog, 2010)[0] == 2010  # Hardcover said 2005 (edition year)
    lfm = Y.wd_parse(_body('2185a1463909c5a0be0c6a90fa4f70545d8d268c.json'), ['Jeff Shaara'])
    assert Y.wd_year(lfm, 2020)[0] == 2000
    # Im Westen nichts Neues: Wikidata lists 1928 (Vossische Zeitung serial) and 1929 without a serial qualifier - accepted (1928)
    iw = Y.wd_parse(_body('5a551eb9bf4729dcd5584474fd92c48f62691413.json'), ['Erich Maria Remarque'])
    assert Y.wd_year(iw, 2013)[0] == 1928
    assert Y.wd_parse(_body('4c993f852acdc8e6cf2061f73e50a0ea79e2b4ca.json'), ['Someone Else']) == []  # author must match
    ol = Y.ol_parse(_body('7cd308b7470c56fc47c2f0ad474dc193c6e54897.json'), 'Fall of Giants', ['Ken Follett'])
    assert ol and ol['y'] == 1800  # noisy alone - only an agreement check


def test_editions_films_and_bounds():
    data = {'results': {'bindings': [
        _b('Q1', 'l', '1998-01-01T00:00:00Z', ed='http://www.wikidata.org/entity/Q9'),   # an edition / translation entity
        _b('Q2', 'l', '1990-01-01T00:00:00Z', tys='Q11424'),                              # a film
        _b('Q3', 'l', '1200-01-01T00:00:00Z'),                                            # before 1450
        _b('Q3', 'l', '1801-01-01T00:00:00Z', prec=7),                                    # century precision
        _b('Q3', 'l', '1995-01-01T00:00:00Z', rk='DeprecatedRank'),
        _b('Q3', 'l', '2001-05-01T00:00:00Z', prec=11),
        _b('Q4', 'a', '1999-01-01T00:00:00Z'),                                            # alias match only
    ]}}
    c = Y.wd_parse(data, ['Jeff Shaara'])
    assert [w['q'] for w in c] == ['Q3', 'Q4']
    assert Y.wd_year(c, 2020) == (2001, 'Q3')      # a label match before an alias match
    assert Y.wd_year(c, 2000) == (1999, 'Q4')      # after the recording's release: not taken, the alias work then
    assert Y.wd_year(c, 1998) == (None, None)


def test_serialisation_only_without_book_form():
    data = {'results': {'bindings': [_b('Q5', 'l', '1928-11-10T00:00:00Z', pin='http://www.wikidata.org/entity/Q700'),
                                     _b('Q5', 'l', '1929-01-29T00:00:00Z', prec=11)]}}
    assert Y.wd_year(Y.wd_parse(data, ['Jeff Shaara']), 2013)[0] == 1929
    data = {'results': {'bindings': [_b('Q5', 'l', '1928-11-10T00:00:00Z', pin='http://www.wikidata.org/entity/Q700')]}}
    assert Y.wd_year(Y.wd_parse(data, ['Jeff Shaara']), 2013)[0] == 1928


def test_decide_order():
    wd = [{'q': 'Q1', 'l': True, 'y': [2010], 's': []}]
    assert Y.decide(wd, 2005, {'y': 1800}, 2010)[:2] == (2010, 'year_wikidata')     # Fall of Giants
    # The Last Full Measure: Wikidata 2000, Hardcover and Open Library agree on 1998 -> 1998
    assert Y.decide([{'q': 'Q7745774', 'l': True, 'y': [2000], 's': []}], 1998, {'y': 1998}, 2020)[:2] == (1998, 'year_hc_ol')
    assert Y.decide([], 1915, {'y': 1915}, 2007)[:2] == (1915, 'year_hc_ol')         # The Thirty-Nine Steps
    assert Y.decide([], 2016, None, 2019)[0] is None                                  # The Book of Humans: F689 decides
    assert Y.decide([], 2016, {'y': 2015}, 2019)[0] is None                           # no agreement
    assert Y.decide(None, None, None)[0] is None


def test_names_and_titles():
    assert Y.surnames(['C. J. Sansom', 'Martin Luther King Jr.', 'Marc-Uwe Kling']) == ['sansom', 'king', 'kling']
    assert Y.author_ok(['Erich Maria Remarque'], ['Erich Maria Remarque']) and not Y.author_ok(['Michael Shaara'], ['Jeff Kling'])
    v = Y.title_variants(["Tesla: Man Out of Time", "Hallowe'en Party"])
    assert 'Tesla' in v and 'Hallowe’en Party' in v and len(v) <= 6
    assert '\\"' in Y.wd_query(['A "quoted" title'])


# ---- cache, budget, failures
@pytest.fixture
def ys(monkeypatch, tmp_path):
    Y.load(str(tmp_path)); calls = []
    monkeypatch.setattr(Y, 'ENABLED', True); monkeypatch.setattr(Y, 'LOOKUPS_PER_RUN', 5)
    monkeypatch.setitem(Y._STATE, 'live', 0); monkeypatch.setitem(Y._STATE, 'stopped', None)
    answers = {'wd': {'results': {'bindings': [_b('Q1', 'l', '2010-01-01T00:00:00Z', ans='Ken Follett')]}}}

    def get(url, params, accept, free=False):
        if free: return None  # F809: the entry descriptions, not a counted lookup
        calls.append(url)
        if Y._STATE['live'] >= Y.LOOKUPS_PER_RUN: return None
        Y._STATE['live'] += 1
        return answers.get('wd' if 'wikidata' in url else 'ol')
    monkeypatch.setattr(Y, '_get', get)
    return calls, answers, tmp_path


def test_cache_asks_once_and_saves(ys):
    calls, answers, tmp = ys
    e, got = Y.lookup('k1', ['Fall of Giants'], ['Ken Follett'])
    assert got and Y.wd_year(e['wd'])[0] == 2010 and len(calls) == 1
    e, got = Y.lookup('k1', ['Fall of Giants', 'Fall of Giants (Century Trilogy 1)'], ['Ken Follett'])
    assert not got and len(calls) == 1          # same book title + author: cached
    Y.save(); assert 'k1' in json.load(open(tmp / 'year_cache.json'))
    Y.lookup('k1', ['Winter of the World'], ['Ken Follett']); assert len(calls) == 2  # title changed: asked again


def test_negative_answer_reasked_after_60_days_and_failure_not_cached(ys):
    calls, answers, tmp = ys
    answers['wd'] = {'results': {'bindings': []}}
    e, _ = Y.lookup('k2', ['Nothing'], ['Nobody Here'])
    assert e['wd'] == [] and len(calls) == 1
    Y.lookup('k2', ['Nothing'], ['Nobody Here']); assert len(calls) == 1
    Y.CACHE['k2']['wd_ts'] -= 61 * 86400
    Y.lookup('k2', ['Nothing'], ['Nobody Here']); assert len(calls) == 2
    answers['wd'] = None  # network error / HTTP error: no answer - nothing cached, nothing removed
    e, got = Y.lookup('k3', ['Other'], ['Nobody Here'])
    assert not got and 'wd' not in e and 'k3' not in Y.CACHE


def test_budget_cap(ys):
    calls, answers, tmp = ys
    for i in range(8): Y.lookup(f'b{i}', [f'Book {i}'], ['Ken Follett'])
    assert Y._STATE['live'] == 5 and Y.budget_left() == 0
    assert sum(1 for i in range(8) if 'wd' in (Y.cached(f'b{i}'))) == 5
    e, got = Y.lookup('b0', ['Book 0'], ['Ken Follett'], live=False); assert 'wd' in e   # cached answers stay usable


def test_real_get_stops_after_rate_limit(monkeypatch):
    class R:
        status_code = 429
        def json(self): return {}
    monkeypatch.setattr(Y.requests, 'get', lambda *a, **k: R())
    monkeypatch.setattr(Y, 'GAP', 0); monkeypatch.setattr(Y, 'LOOKUPS_PER_RUN', 10)
    monkeypatch.setitem(Y._STATE, 'live', 0); monkeypatch.setitem(Y._STATE, 'stopped', None); monkeypatch.setitem(Y._STATE, 'fails', 0)
    assert Y._get(Y.WD_URL, {}, 'x') is None and Y._STATE['stopped']
    assert Y._get(Y.WD_URL, {}, 'x') is None and Y._STATE['live'] == 1   # no second request


# ---- the run step
@pytest.fixture
def step(monkeypatch):
    w = []
    monkeypatch.setattr(A, 'abs_update', lambda iid, key, title, upd, meta, src, **k: (w.append((upd, src)), True)[1])
    monkeypatch.setattr(A.YS, 'ENABLED', True)
    monkeypatch.setattr(A, 'user_year666', lambda key, cur, outside=False: bool(outside))
    ans = {'e': {'sig': 's', 'wd': [{'q': 'Q1', 'l': True, 'y': [2010], 's': []}], 'wd_ts': 1}}
    monkeypatch.setattr(A.YS, 'lookup', lambda key, titles, authors, want_ol=False, live=True: (ans['e'], False))
    return w, ans


def test_new_book_gets_wikidata_year(step):
    w, ans = step
    meta = {'publishedYear': '2005'}
    assert A.year690('i', 'l_i', 'Fall of Giants', meta, set(), ['Fall of Giants'], ['Ken Follett'], 2010, 2005, True)
    assert w == [({'publishedYear': '2010'}, 'year_wikidata')] and meta['publishedYear'] == '2010'


def test_library_book_not_written_while_off(step):
    w, ans = step
    assert not A.year690('i', 'l_i', 'Fall of Giants', {'publishedYear': '2005'}, set(), ['Fall of Giants'], ['Ken Follett'], 2010, 2005, False)
    assert w == []


def test_lock_hand_same_and_no_answer(step):
    w, ans = step
    assert not A.year690('i', 'k', 't', {'publishedYear': '2005'}, {'lock_year'}, ['t'], ['Ken Follett'], 2010, None, True)
    assert not A.year690('i', 'k', 't', {'publishedYear': '2005'}, set(), ['t'], ['Ken Follett'], 2010, None, True, outside=True)  # by hand
    assert A.year690('i', 'k', 't', {'publishedYear': '2010'}, set(), ['t'], ['Ken Follett'], 2010, 2005, True)  # already right: decided
    ans['e'] = {'sig': 's'}  # no answer (network / budget)
    assert not A.year690('i', 'k', 't', {'publishedYear': '2005'}, set(), ['t'], ['Ken Follett'], 2010, 2005, True)
    assert w == []


def test_hardcover_steps_skipped_after_decision():
    src = open(os.path.join(D, 'abs_ratings.py'), encoding='utf-8').read()
    i = src.index("yr690_ran_ = True")
    assert "hy_ = None  # F690" in src[i:i + 900]
    assert src.index("if not yr690_ran_ and not skip_meta:") < src.index("if hc_data and hc_sure_match(hc_data, title, authors):")


def test_library_pass_plans_and_writes_only_when_on(step, monkeypatch, tmp_path):
    w, ans = step
    monkeypatch.setattr(A, 'REPORT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'ONLY_ITEMS', [])
    monkeypatch.setattr(A.YS, 'save', lambda: None)
    monkeypatch.setattr(A, 'LISTING690', {
        'l_1': {'id': '1', 'title': 'Fall of Giants', 'authors': ['Ken Follett'], 'year': '2005', 'tags': [], 'added': 1.0},
        'l_2': {'id': '2', 'title': 'Locked', 'authors': ['Ken Follett'], 'year': '2005', 'tags': ['lock_year'], 'added': 1.0},
        'l_3': {'id': '3', 'title': 'Done', 'authors': ['Ken Follett'], 'year': '2005', 'tags': [], 'added': 1.0}})
    monkeypatch.setattr(A, 'DONE690', {'l_3'})
    upd = lambda iid, key, title, u, meta, src: (w.append((key, u, src)), True)[1]
    monkeypatch.setattr(A.YS, 'LIBRARY_WRITES', False)
    A.year_backfill690(upd)
    plan = open(tmp_path / 'year_plan690.tsv', encoding='utf-8').read().splitlines()
    assert len(plan) == 2 and plan[1].startswith('Fall of Giants\tKen Follett\t2005\t2010\tyear_wikidata') and w == []
    monkeypatch.setattr(A.YS, 'LIBRARY_WRITES', True)
    A.year_backfill690(upd)
    assert w == [('l_1', {'publishedYear': '2010'}, 'year_wikidata')]


# ---- offline replay + record/replay switch
def _run(env, code):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', **env)
    return subprocess.run([sys.executable, '-c', code], cwd=D, env=e, capture_output=True, text=True, timeout=60)


def test_replay_is_off_unless_year_replay(tmp_path):
    r = _run({'REPLAY_DIR': str(tmp_path)}, 'import year_source as Y; print(Y.ENABLED)')
    assert r.stdout.strip() == 'False', r.stderr
    r = _run({'REPLAY_DIR': str(tmp_path), 'YEAR_REPLAY': '1'}, 'import year_source as Y; print(Y.ENABLED)')
    assert r.stdout.strip() == 'True', r.stderr


def test_offline_replay_chain(tmp_path):
    code = ("import recorder; recorder.install(); import year_source as Y; Y.load(%r)\n"
            "e,_ = Y.lookup('a', ['Fall of Giants'], ['Ken Follett'], want_ol=True); print(Y.decide(e.get('wd'), 2005, e.get('ol'), 2010)[:2])\n"
            "e,_ = Y.lookup('b', ['The Last Full Measure'], ['Jeff Shaara'], want_ol=True); print(Y.decide(e.get('wd'), 1998, e.get('ol'), 2020)[:2])\n"
            "e,_ = Y.lookup('c', ['Not Recorded'], ['Nobody'], want_ol=True); print('wd' in e)") % str(tmp_path)
    import shutil
    rec = str(tmp_path / 'rec'); shutil.copytree(REC, rec)  # the replay logs misses next to the recordings
    r = _run({'REPLAY_DIR': rec, 'YEAR_REPLAY': '1'}, code)
    assert r.stdout.split('\n')[:3] == ["(2010, 'year_wikidata')", "(1998, 'year_hc_ol')", 'False'], r.stdout + r.stderr
    assert os.path.exists(os.path.join(rec, '_misses.jsonl'))  # the unrecorded book: HTTP 599, listed as a miss


def test_net_guard_leaves_optional_hosts_alone():
    import net_guard as G
    assert 'query.wikidata.org' in G.OPTIONAL and 'openlibrary.org' in G.OPTIONAL
    assert not any(h in k for k in G.KNOWN for h in G.OPTIONAL)


def test_estimate_tool(tmp_path):
    sys.path.insert(0, os.path.join(D, 'tools'))
    import year_estimate690 as E
    k1, k2, k3 = 'lib_a', 'lib_b', 'lib_c'
    (tmp_path / 'results.json').write_text(json.dumps({
        k1: {'title': 'Fall of Giants', 'author': 'Ken Follett', 'compare': {'Jahr': ['2005', '2010', '']}},
        k2: {'title': 'Dune', 'author': 'Frank Herbert', 'compare': {'Jahr': ['1965', '2026', '']}},
        k3: {'title': 'Hand', 'author': 'Ken Follett', 'compare': {'Jahr': ['1999', '2010', '']}}}))
    now = int(time.time())
    (tmp_path / 'year_cache.json').write_text(json.dumps({
        k1: {'sig': Y.sig(['Fall of Giants'], ['Ken Follett']), 'wd': [{'q': 'Q1', 'l': True, 'y': [2010], 's': []}], 'wd_ts': now},
        k2: {'sig': Y.sig(['Dune'], ['Frank Herbert']), 'wd': [{'q': 'Q2', 'l': True, 'y': [1965], 's': []}], 'wd_ts': now},
        k3: {'sig': Y.sig(['Hand'], ['Ken Follett']), 'wd': [{'q': 'Q3', 'l': True, 'y': [2001], 's': []}], 'wd_ts': now}}))
    (tmp_path / 'changes_manual_x.jsonl').write_text(json.dumps({'item': 'c', 'field': 'publishedYear', 'new': '1999', 'source': 'manual_fix', 'ts': '2026-12-01'}) + '\n')
    rows, cnt = E.main(['--data', str(tmp_path), '--out', str(tmp_path / 'p.tsv')])
    assert [(r[1], r[3], r[4], r[0]) for r in rows] == [('Fall of Giants', '2005', '2010', 'year_wikidata')]
    assert cnt['already right'] == 1 and cnt['set by hand (kept)'] == 1


def test_f815_one_answer_for_audiobook_and_ebook(ys):
    calls, answers, tmp = ys
    answers['wd'] = json.loads(json.dumps(answers['wd'])); e, got = Y.lookup('ebook', ['Fall of Giants'], ['Ken Follett']); n = len(calls); assert got and n == 1
    e2, got2 = Y.lookup('audio', ['Fall of Giants'], ['Ken Follett']); assert not got2 and len(calls) == n and Y.wd_year(e2['wd'])[0] == Y.wd_year(e['wd'])[0]
    Y.lookup('other', ['Fall of Giants'], ['Someone Else']); assert len(calls) == n + 1  # another author = another book


def test_f816_entry_of_another_volume():
    f = Y.foreign816; gc = {'lb': ['the great cleric', 'seija musou']}
    assert f('the great cleric volume 3', gc) and not f('the great cleric volume 1', gc) and not f('the great cleric volume 3', {'lb': ['the great cleric volume 3']})
    assert f('how to betray a dragon s hero', {'lb': ['how to train your dragon']}) and not f('lesser evil', {'lb': ['thrawn ascendancy lesser evil']})
    assert not f('the force awakens', {'lb': ['star wars the force awakens']}) and not f('the black hole war my battle', {'lb': ['the black hole war']})
    assert f('artemis fowl the last guardian', {'lb': ['artemis fowl']}, {'artemis fowl', 'artemis fowl the last guardian'}) and not f('any title', {})
    e = {'sig': 'the great cleric volume 3 | broccoli lion', 'wd': [{'q': 'Q1', 'l': True, 'y': [2016], 's': [], **gc}]}; Y.mark816(e); assert Y.wd_year(e['wd']) == (None, None)


def test_f816_limited_descriptions_do_not_stop_the_year_query(monkeypatch):
    monkeypatch.setitem(Y._STATE, "stopped", None); monkeypatch.setitem(Y._STATE, "live", 0); Y._STATE.pop("free_stop", None)
    class R: status_code = 429
    with monkeypatch.context() as m:
        m.setattr(Y.requests, 'get', lambda *a, **k: R()); m.setattr(Y.time, 'sleep', lambda s: None)
        assert Y._get('https://www.wikidata.org/w/api.php', {}, 'application/json', free=True) is None
    assert Y._STATE.get('free_stop') and not Y._STATE['stopped']; Y._STATE.pop('free_stop')
