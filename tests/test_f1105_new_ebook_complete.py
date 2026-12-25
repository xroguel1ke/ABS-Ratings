"""F1105: a new e-book is complete after its first run - the closing steps run for it in the same run, everything else serves for comparison only."""
import json, os, time
import pytest
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import new_books as NB
from test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)
from test_f1092_editions_in_line import two  # noqa: F401 (an audiobook and its e-book)
from test_f900_new_books import Resp, item, w  # noqa: F401 (abs_ratings with its own data folder)

BRAKE = A.brake922  # the real one: the small library replaces it


@pytest.fixture
def task(lib, monkeypatch, tmp_path):  # noqa: F811
    """lib.go(new_only, closing) = one e-book task over the small library; books added before lib.known() are stock."""
    sf = str(tmp_path / 'ebook_state.json'); now = int(time.time() * 1000)
    real = lib.add
    def add(l_, i_, *a, **k):
        r = real(l_, i_, *a, **k); lib.its[i_].update(updatedAt=now, addedAt=now); return r
    lib.add = add; lib.sf = sf
    lib.known = lambda *ids: A.rw_json(sf, {**(A.rw_json(sf, track=False) or {}), **{i: {'t': now + 1, 'sv': E.SERIES_VERSION732, 'iv': E.ISBN_VERSION755, 'hv': E.HC_VERSION740} for i in ids}})
    monkeypatch.setattr(E, 'items', lambda l_: [x for _, x in lib.list(l_)])
    for n in ('twin_step', 'series_step732', 'hc_step', 'cover_step742'): monkeypatch.setattr(E, n, lambda *a, **k: None)
    monkeypatch.setattr(E, 'tail1320', lambda *a, **k: {})  # F1320 cleans these titles in the book's own first step already; here the steps after it are looked at
    monkeypatch.setattr(E, 'load_year_journal', lambda: {}); monkeypatch.setattr(A, 'brake922', BRAKE); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [EB]); monkeypatch.setattr(A, 'ONLY1105', None)
    for n in ('EBOOK_FAULTS_FILE', 'SPELL790_FILE'): monkeypatch.setattr(A, n, str(tmp_path / n))
    monkeypatch.setattr(A, 'TASK_FAILED', set()); monkeypatch.setattr(A.YO, 'ENABLED', False); monkeypatch.setattr(A, 'HC_STATE', {}); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', False)
    def go(new_only=True, closing=None):
        lib.out.clear(); E.run_task(A, [EB], sf, max_books=50, refresh_days=90, new_only=new_only, closing=closing); return list(lib.out)
    lib.go = go; return lib


def test_only_the_new_books_are_written(monkeypatch):
    monkeypatch.setattr(A.BR, 'hold', lambda *a: False); monkeypatch.setattr(A, 'DRY_RUN', False); up = {'title': 'X'}
    monkeypatch.setattr(A, 'ONLY1105', None); assert not A.brake922('L_old', 'x', up, 'clean_title879')
    monkeypatch.setattr(A, 'ONLY1105', {'L_new'})
    assert A.brake922('L_old', 'x', up, 'clean_title879') and not A.brake922('L_new', 'x', up, 'clean_title879')
    for s in ('series_merge', 'series_spelling788', 'rating_symbols'): assert not A.brake922('L_old', 'x', up, s)  # a renamed or joined series: all its books or none
    monkeypatch.setattr(A, 'DRY_RUN', True); assert A.brake922('L_old', 'x', up, 'franchise692')  # a dry run plans the same


SER = [('Grand Game', '2')]


def shelf(lib):
    for i, t, q in (('s1', 'The First Move', '1'), ('s3', 'The Third Move', '3')): lib.add(EB, i, t, ['Tom Elliot'], [('Grand Game', q)])
    old = lib.add(EB, 'old', 'The Fourth Move, Grand Game 4', ['Tom Elliot'], [('Grand Game', '4')]); lib.known('s1', 's3', 'old')
    return old, lib.add(EB, 'new', 'The Mad God, Grand Game 2', ['Tom Elliot'], SER)


def test_a_new_ebook_gets_the_closing_steps_and_the_stock_is_left_alone(task):
    old, new = shelf(task); seen = []
    out = task.go(closing=lambda: seen.append((set(A.ONLY1105), task.md(new)['title'])))
    assert seen == [({new}, 'The Mad God, Grand Game 2')] and (new, 'title', 'The Mad God') in out and {k for k, *_ in out} == {new} and A.ONLY1105 is None
    assert task.md(old)['title'] == 'The Fourth Move, Grand Game 4'
    assert json.load(open(task.sf))['new']['t'] and task.go(closing=lambda: seen.append(1)) == [] and len(seen) == 1  # processed once; without a new book there is no closing step
    full = task.go(new_only=False); assert (old, 'title', 'The Fourth Move') in full and not [x for x in full if x[0] == new]  # the full run: the stock, nothing more for the new book
    assert task.go(new_only=False) == []


def test_in_a_full_run_too_and_there_the_passes_are_for_every_book(task):
    old, new = shelf(task); seen = []; out = task.go(new_only=False, closing=lambda: seen.append(set(A.ONLY1105)))
    assert seen == [{new}] and {(old, 'title', 'The Fourth Move'), (new, 'title', 'The Mad God')} <= set(out) and A.ONLY1105 is None and task.go(new_only=False, closing=lambda: seen.append(1)) == [] and len(seen) == 1


def test_a_title_cleaned_here_is_looked_up_once_more(task, monkeypatch):
    """'Shadows of the Empire: Star Wars Legends' had its rating only one full run later."""
    asked = []; monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(E, 'prefetch819', lambda *a, **k: None); monkeypatch.setattr(E, 'hc_step', lambda l_, i_, st: asked.append((i_, task.md(f'{l_}_{i_}')['title'])))
    n = task.add(EB, 'n', 'Shadows of the Empire: Star Wars Legends', ['Steve Perry']); m = task.add(EB, 'm', 'Heir to the Empire', ['Timothy Zahn']); A.HC_CACHE[m] = {'id': 5}
    task.go(closing=lambda: [task.md(k).update(title=t) for k, t in ((n, 'Shadows of the Empire'), (m, 'Heir'))]); assert asked[:2] == [('n', 'Shadows of the Empire: Star Wars Legends'), ('m', 'Heir to the Empire')] and asked[2:] == [('n', 'Shadows of the Empire')]


def test_a_failed_step_stops_no_other_one(task, monkeypatch):
    old, new = shelf(task)
    def boom(*a, **k): raise RuntimeError('x')
    for n in ('fresh_keys1105', 'series_spelling788', 'number_pass880', 'audible_series905', 'spelling_pass790'): monkeypatch.setattr(E, n, boom)
    out = task.go(closing=boom); assert (new, 'title', 'The Mad God') in out and {k for k, *_ in out} == {new} and A.ONLY1105 is None and json.load(open(task.sf))['new']['t']


def test_the_gate_is_open_again_after_a_crash(task, monkeypatch):
    shelf(task); monkeypatch.setattr(E, 'series_spelling788', lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt): task.go()
    assert A.ONLY1105 is None


def test_its_audiobook_belongs_to_it(task):
    a = task.add(AU, 'a', 'The Mad God', ['Tom Elliot'], folder='Tom Elliot/The Mad God {X}'); e = task.add(EB, 'e', 'The Mad God', ['Tom Elliot'], folder='Tom Elliot/The Mad God'); task.add(AU, 'b', 'Another Book', ['Tom Elliot'])
    seen = []; task.go(closing=lambda: seen.append(set(A.ONLY1105))); assert seen == [{a, e}]


def test_a_series_without_a_new_book_keeps_its_spelling_in_the_quick_run(task, monkeypatch):
    """One spelling for the whole series or none: a series object is renamed for all its books, so a series no new book stands in waits for the full run."""
    for i, n in enumerate(('Grand Game', 'Grand Game', 'grand game')): task.add(EB, f's{i}', f'Move {i}', ['Tom Elliot'], [(n, str(i + 1))])
    asked = []
    class Ses:
        def get(self, url, **k): asked.append(url); return Resp({'filterdata': {'series': [{'id': 'x', 'name': 'Grand Game'}, {'id': 'y', 'name': 'grand game'}]}})
    monkeypatch.setattr(A, 'abs_session', Ses()); monkeypatch.setattr(A, 'SERIES_ALIASES', {}); monkeypatch.setattr(E, 'lib_series_names732', lambda l_: {'Grand Game', 'grand game'}); st = {}
    monkeypatch.setattr(A, 'ONLY1105', {f'{EB}_other'}); E.series_spelling788(task.list(EB), st); assert not st and not asked
    for only in ({f'{EB}_s1'}, None): monkeypatch.setattr(A, 'ONLY1105', only); st.clear(); E.series_spelling788(task.list(EB), st); assert st == {'series_spelling': 1}


def test_the_kinds_come_from_the_listing(task, monkeypatch):
    """The quick run has no series task over the audiobooks before it: canon / Legends is read from their listing."""
    task.add(AU, 'a', 'Rogue Squadron', ['Michael A. Stackpole'], [('Star Wars Legends: X-Wing', '1'), ('Star Wars Legends', None)]); got = []
    monkeypatch.setattr(A, 'SERIES_MERGE', True); monkeypatch.setattr(A, 'ebook_series_task754', lambda up, kinds: got.append(kinds)); A.closing_task1105()
    assert got[0][('title', 'rogue squadron', S.author_key('Michael A. Stackpole'))] == {('Star Wars', 'legends')}
    monkeypatch.setattr(E, 'items', lambda l_: 1 / 0); A.closing_task1105(); assert got[1] is None  # not read: an e-book keeps its kind
    monkeypatch.setattr(A, 'ebook_series_task754', lambda *a: 1 / 0); A.closing_task1105(); assert A.TASK_FAILED == {'e-book series task failed'}
    monkeypatch.setattr(A, 'SERIES_MERGE', False); A.TASK_FAILED.clear(); A.closing_task1105(); assert len(got) == 2 and not A.TASK_FAILED


@pytest.mark.parametrize('fails', ['', 'task', 'authors'])
def test_the_quick_run_ends_with_the_authors_and_then_the_first_result(w, monkeypatch, fails):  # noqa: F811
    import authors_meta
    order = []
    class Ses:
        def get(self, url, **kw): return Resp({'results': [item('5', time.time(), ebook=True)] if '/E/' in url else []})
    for k, v in {'abs_session': Ses(), 'ABS_URL': 'http://abs', 'API_TOKEN': 'x', 'EBOOK_ONLY': True, 'GR_BACKGROUND': False, 'ABS_BACKUP': False, 'REWRITE_RATING_SYMBOLS': False, 'REMOVE_RATINGS': [],
                 'AUTHOR_META': True}.items(): monkeypatch.setattr(A, k, v)
    for f in ('setup_logging', 'log_run_header', 'log_run_summary', 'write_env_file', 'write_debug_bundle', 'source_canaries', 'backfill_release_dates', 'save_source_caches', 'wait_for_abs_scan'): monkeypatch.setattr(A, f, lambda *a, **k: None)
    for f in dir(A):
        v = getattr(A, f)
        if f.endswith('_FILE') and isinstance(v, str) and not v.startswith(str(w.tmp)): monkeypatch.setattr(A, f, str(w.tmp / os.path.basename(v)))
    def run_task(mod, libs, *a, **k):
        order.append(('task', k.get('new_only'), k.get('closing') is A.closing_task1105)); E.A = mod; E.items('E')
        if fails == 'task': raise RuntimeError('x')
        return {'done': 1, 'keys1105': ['E_5']}
    def authors(*a, only=None):
        order.append('authors'); assert only == ['E_5']  # not the waiting authors of the whole stock
        if fails == 'authors': raise RuntimeError('x')
    real = NB.finish; monkeypatch.setattr(E, 'run_task', run_task); monkeypatch.setattr(authors_meta, 'run_task', authors); monkeypatch.setattr(NB, 'finish', lambda *a, **k: order.append('finish') or real(*a, **k))
    A.main()
    assert order == [('task', True, True), *(['authors'] if fails != 'task' else []), 'finish'] and A.TASK_FAILED == {'': set(), 'task': {'e-book task failed'}, 'authors': {'author task failed'}}[fails]


# ------------------------------------------------------------------------------------------------ review of 2026-12-23
def test_a_stock_book_changed_in_abs_stays_due(task):
    """The end of a quick run noted 'done' for every book that was newer than its state - also the one you had just changed: no full run looked at it again."""
    old, new = shelf(task); task.its['s1']['updatedAt'] += 60000; t = lambda i: A.rw_json(task.sf, track=False)[i]['t']; was = t('s1'), t('s3')
    task.go(); assert (t('s1'), t('s3')) == was and t('new') and task.its['s1']['updatedAt'] > t('s1')
    s_ = A.rw_json(task.sf, track=False); [v.update(rv=E.program1291()) for v in s_.values()]; A.rw_json(task.sf, s_)  # F1565: judged by this program version already, so only a due book is looked at
    seen = []; real = E.fields_step733
    try: E.fields_step733 = lambda l_, it, *a: seen.append(it['id']) or real(l_, it, *a); task.go(new_only=False)
    finally: E.fields_step733 = real
    assert 's1' in seen and 's3' not in seen


def test_the_kept_back_write_is_not_noted_as_done(two, monkeypatch):  # noqa: F811
    """An e-book of the stock behind its audiobook: the quick run may not write it and may not note the difference as dealt with."""
    two.md(two.a)['subtitle'] = 'A Tale of Two'; monkeypatch.setattr(A, 'brake922', BRAKE); monkeypatch.setattr(A.BR, 'hold', lambda *a: False)
    monkeypatch.setattr(A, 'ONLY1105', {f'{EB}_new'}); assert two.go() == [] and 'tg' not in two.state['e'] and not two.s.asked
    monkeypatch.setattr(A, 'ONLY1105', None); assert two.go() == [('subtitle', 'A Tale of Two')] and two.state['e']['tg']


def test_nothing_is_asked_or_opened_for_a_book_that_is_not_written(lib, monkeypatch):  # noqa: F811
    read, asked = [], []; monkeypatch.setattr(E, 'read_opf731', lambda i: read.append(i)); monkeypatch.setitem(E._OPF871, 'd', {}); it = lambda i: {'id': i, 'size': 1, 'mtimeMs': 1}
    monkeypatch.setattr(A, 'ONLY1105', {f'{EB}_new'}); assert E.file_opf871(it('old')) is None and not read; E.file_opf871(it('new')); assert read == ['new']
    monkeypatch.setattr(A.YO, 'ENABLED', True); monkeypatch.setattr(A.YO, 'refresh', lambda s: asked.append(sorted(s))); monkeypatch.setattr(A.YO, 'DATA', {'series': {}, 'years': {}}); monkeypatch.setattr(A.YO, 'save', lambda: None)
    monkeypatch.setattr(E, 'origin_series851', lambda p: {'X': [{'key': f'{EB}_new'}, {'key': f'{EB}_v2'}], 'Y': [{'key': f'{EB}_old'}]})
    E.origin_task851([EB], False, []); monkeypatch.setattr(A, 'ONLY1105', None); E.origin_task851([EB], False, []); assert asked == [['X'], ['X', 'Y']]
    assert not E.out1105(f'{EB}_old')


NF = 'nflib'
MASSIE = [('p', 'Peter the Great', '1'), ('c', 'Catherine the Great', '2'), ('n', 'Nicholas and Alexandra', '3')]


@pytest.fixture
def massie(lib, monkeypatch):  # noqa: F811
    monkeypatch.setattr(A, '_LIB_NF756', {'_loaded': True, NF: True, EB: False, AU: True})
    for i, t, q in MASSIE: lib.add(NF, i, t, ['Robert K. Massie'], [('The Romanovs', q)])
    def go():
        lib.out.clear(); every = [*lib.list(AU), *lib.list(NF), *lib.list(EB)]
        E.own_titles852(every, {}, False)
        for f in (E.same_title_pass867, E.clean_titles_pass879): f(every, False, {})
        json.dump(A.SAME_TITLE867, open(os.path.join(A.SCRIPT_DIR, E.SAME_FILE867), 'w')); return list(lib.out)  # (the library is a dry run: it writes no file)
    lib.go = go; return lib


def test_the_romanovs_keeps_its_full_title(massie):
    k = massie.add(NF, 'r', 'The Romanovs: The Final Chapter', ['Robert K. Massie'], [('The Romanovs', '4')]); A.HC_CACHE[k] = {'id': 1529664, 'slug': 'the-romanovs-the-final-chapter'}
    assert massie.go() == [] and massie.md(k)['title'] == 'The Romanovs: The Final Chapter'
    massie.add(NF, 'x', 'The Romanovs: Another Chapter', ['Robert K. Massie'], [('The Romanovs', '5')]); assert (k, 'title', 'The Final Chapter') in massie.go()  # two volumes carry it: a label
    f = massie.add(EB, 'f', 'Guild Mage: The Lady of Winter', ['A B'], [('Guild Mage', '8')]); [massie.add(EB, f'g{i}', f'Volume Name {i}', ['A B'], [('Guild Mage', str(i))]) for i in (1, 2)]
    assert (f, 'title', 'The Lady of Winter') in massie.go()  # fiction as before


@pytest.mark.parametrize('q, slug, sub, right', [('4', 'the-romanovs-the-final-chapter', 'The Final Chapter', True), ('1', 'the-romanovs-the-final-chapter', 'The Final Chapter', False),
                                                 ('4', 'the-romanovs', 'The Final Chapter', False), ('4', 'the-romanovs-a-history', 'The Final Chapter', False), ('4', 'the-romanovs', '', False)])
def test_an_audiobook_called_only_like_its_series_gets_its_name(massie, q, slug, sub, right):
    """Audible: 'The Romanovs' + 'The Final Chapter'. Both editions end with the full title, and Audible's short one does not come back."""
    a = massie.add(AU, 'a', 'The Romanovs', ['Robert K. Massie'], [('The Romanovs', q)], subtitle=sub); e = massie.add(NF, 'r', 'The Romanovs', ['Robert K. Massie'], [('The Romanovs', q)], subtitle=sub)
    for k in (a, e): A.HC_CACHE[k] = {'id': 1529664, 'slug': slug}
    out = massie.go(); full = 'The Romanovs: The Final Chapter'
    assert {(k, x) for k, f, x in out if f == 'title'} == ({(a, full), (e, full)} if right else set()) and massie.go() == []
    if right: assert not massie.md(a)['subtitle'] and A.guard867(a, {'title': 'The Romanovs', 'subtitle': 'The Final Chapter'}, massie.md(a)) == {}
