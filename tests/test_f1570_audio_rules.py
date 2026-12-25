"""F1570: the rules of the book step that ask nobody reach the finished audiobooks after a program change: once per version, newest first, in portions; beside each rule the books it must leave alone."""
import copy, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, audio_rules as R, ebook_meta as E

E.A = A


def book(i='a', title='Dune', authors='Frank Herbert', narrators='Scott Brick', series='', sub='', folder=None, added=0, tags=(), **md):
    return {'id': i, 'addedAt': added, 'relPath': folder or f'{authors.split(", ")[0]}/{title}', 'path': '/b/audiobooks/' + (folder or f'{authors.split(", ")[0]}/{title}'),
            'media': {'duration': 36000, 'tags': list(tags), 'metadata': {'title': title, 'subtitle': sub, 'authorName': authors, 'narratorName': narrators, 'seriesName': series, 'language': 'English', **md}}}


@pytest.fixture
def w(monkeypatch, tmp_path):
    class W: pass
    W = W(); W.its, W.log, W.asked, W.ok, W.hist = {}, [], [], True, {}; mp = W.mp = monkeypatch
    for n in ('SOURCE_STATE', 'RESULTS', 'OVERRIDES', 'MANUAL_FIELDS', '_UNDONE_VAL', 'NARR_SPELL', 'SERIES_BOOKS', 'HC_CACHE'): mp.setattr(A, n, {})
    mp.setattr(A, 'NEW_PENDING', set()); mp.setattr(A, 'FILLED_NARR', set()); mp.setattr(A, 'SCRIPT_DIR', str(tmp_path)); mp.setattr(A, 'DRY_RUN', False); mp.setattr(A, 'LIBRARY_IDS', ['L']); mp.setattr(A, 'journal_last', lambda *a, **k: {}); mp.setattr(A, 'scan_gate', lambda: None)
    mp.setattr(E, '_PROGRAM1291', {'fp': 'one'}); mp.setattr(E, 'audio_waiting799', lambda: False); mp.setattr(E, 'items', lambda l: copy.deepcopy(list(W.its.values()))); mp.setattr(A, 'yours981', lambda *a: False)
    def full(i):
        W.asked.append(i); x = copy.deepcopy(W.its[i]); m = x['media']['metadata']; m['authors'] = [{'name': n} for n in E.author_list732(m['authorName'])]; m['narrators'] = [n for n in m['narratorName'].split(', ') if n]
        m['series'] = [{'name': n, 'sequence': q} for n, q in A.split_series_name(m['seriesName'], ())]; return x
    def upd(iid, key, title, up, old, source, written=None, **k):
        if W.ok is not True: return W.ok
        W.log.append((iid, up, source)); written.update(up); m = W.its[iid]['media']['metadata']
        for f, v in up.items(): m.update({'authors': lambda: {'authorName': ', '.join(x['name'] for x in v)}, 'narrators': lambda: {'narratorName': ', '.join(v)}, 'series': lambda: {'seriesName': ', '.join(x['name'] for x in v)}}.get(f, lambda: {f: v})())
        return True
    mp.setattr(E, 'full', full); mp.setattr(A, 'abs_update', upd)
    def add(*bs):
        for b in bs: W.its[b['id']] = b; W.hist[f"L_{b['id']}"] = 'x'
    W.add = add; W.go = lambda **k: (W.log.clear(), W.asked.clear(), R.run(A, W.hist, **k))[2]; W.state = lambda: A.rw_json(str(tmp_path / R.STATE1570), track=False); return W


def aud(w, i='a', **k): w.mp.setitem(A.SOURCE_STATE, f'L_{i}', {'aud': {'asin': 'B0', 'runtime_sec': 36000, **k}}); w.mp.setitem(A.RESULTS, f'L_{i}', {'status': 'ok'})


def one(w, **k): w.add(book(**k)); w.go(); return {f: [x['name'] for x in v] if f in ('authors', 'series') else v for _, up, _ in w.log for f, v in up.items()}


COURSE = dict(title='The Big Mysteries of Human Evolution', authors='Elen Feuerriegel, The Great Courses', narrators='Elen Feuerriegel', folder='Elen Feuerriegel/The Big Mysteries of Human Evolution')


# ---------------------------------------------------------------- the pass
def test_once_per_program_version_the_newest_first(w):
    seen = []; judge = R.judge; w.mp.setattr(R, 'judge', lambda b: seen.append(b.it['id']) or judge(b)); w.add(book('a', added=1), book('b', added=3), book('c', added=2)); w.go(); assert seen == ['b', 'c', 'a'] and set(w.state().values()) == {'one'}
    seen.clear(); w.go(); assert not seen; w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); w.go(); assert seen == ['b', 'c', 'a'] and not w.asked  # nobody is asked for a book that stays as it is


def test_the_great_courses(w):
    w.add(book(**COURSE), book('b')); assert w.go() == 1 and w.log == [('a', {'authors': [{'name': 'Elen Feuerriegel'}]}, R.SOURCE1570)] and w.asked == ['a']
    w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert w.go() == 0 and not w.log


def test_it_goes_on_where_it_stopped(w):
    w.add(*[book(str(n), added=n) for n in range(120)]); assert w.go(seconds=-1) == 0 and not w.state(); w.mp.setattr(E, 'audio_waiting799', lambda: True); w.go(); assert len(w.state()) == 50 and 'L_119' in w.state() and 'L_0' not in w.state()
    w.go(); w.go(); assert len(w.state()) == 120


def test_not_a_book_without_its_first_run_nor_one_you_ignore(w):
    w.add(*[book(i) for i in 'abc']); w.hist.pop('L_a'); A.NEW_PENDING.add('L_b'); A.OVERRIDES['L_c'] = {'ignore': True}; w.go(); assert not w.state()


def test_an_unreadable_program_does_nothing(w): w.mp.setitem(E._PROGRAM1291, 'fp', ''); w.add(book(**COURSE)); assert w.go() == 0 and not w.asked


def test_a_test_run_notes_nothing(w): w.mp.setattr(A, 'DRY_RUN', True); w.add(book(**COURSE)); w.go(); assert not w.state()


@pytest.mark.parametrize('held, noted', [(True, True), (False, False)])
def test_the_brake_is_noted_no_answer_is_not(w, held, noted): w.ok = False; w.mp.setattr(A.BR, 'held', lambda k, s: held); w.add(book(**COURSE)); assert w.go() == 0 and bool(w.state()) is noted


def test_a_refused_change_is_silent_until_the_next_version(w, caplog):
    w.mp.setattr(A, 'abs_update', lambda *a, **k: w.log.append(a) or True); w.add(book(**COURSE)); assert w.go() == 0 and len(w.log) == 1 and w.state(); assert w.go() == 0 and not w.log


def test_an_error_stops_only_its_book(w):
    judge = R.judge; w.mp.setattr(R, 'judge', lambda b: 1 / 0 if b.it['id'] == 'b' else judge(b)); w.add(*[book(i) for i in 'abc']); w.go(); assert w.state() == {'L_a': 'one', 'L_c': 'one', 'L_b': ['one', 1]}  # 'b' is due again


def test_a_change_undone_in_another_form_is_not_asked_for_again(w):
    w.mp.setattr(A, 'abs_update', lambda *a, written=None, **k: (w.log.append(a), written.update(_undone=True))[2:] and False); w.mp.setattr(A.BR, 'held', lambda k, s: False); w.add(book(**COURSE)); assert w.go() == 0 and w.state(); assert w.go() == 0 and not w.log


def test_a_book_that_fails_every_time_rests_after_the_third(w, caplog):
    w.mp.setattr(R, 'judge', lambda b: 1 / 0); w.add(book()); [w.go() for _ in range(5)]; assert w.state() == {'L_a': ['one', 3]} and sum('failed' in x.getMessage() for x in caplog.records) == 3
    w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); w.go(); assert w.state() == {'L_a': ['two', 1]}


def test_abs_does_not_answer(w):
    def dead(b): w.log.append(b); raise A.requests.exceptions.ConnectionError('x')
    w.mp.setattr(R, 'judge', dead); w.add(*[book(str(n)) for n in range(9)]); w.go(); assert len(w.log) == 5 and not w.state()


def test_a_stopped_run_keeps_its_notes(w):
    def judge(b):
        if b.it['id'] == '5': raise KeyboardInterrupt
        return {}, []
    w.mp.setattr(R, 'judge', judge); w.add(*[book(str(n), added=n) for n in range(300)])
    with pytest.raises(KeyboardInterrupt): w.go()
    assert len(w.state()) == 199


def test_what_was_written_counts_not_what_was_proposed(w, caplog):
    import logging; caplog.set_level(logging.INFO)
    w.mp.setattr(A, 'abs_update', lambda *a, written=None, **k: written.update(authors=[{'name': 'E. Feuerriegel'}]) or True); w.add(book(**COURSE)); assert w.go() == 1 and any("authors -> ['E. Feuerriegel']" in x.getMessage() for x in caplog.records)


def test_a_series_you_took_off_stays_off(w):
    w.mp.setattr(A, 'user_dropped', lambda k, f: {'very short introductions'} if f == 'series' else set()); assert one(w, title='Physics', sub='A Very Short Introduction') == {}


def test_a_narrator_of_the_folder_is_remembered(w, tmp_path):
    w.mp.setattr(A, 'FILLED_NARR_FILE', str(tmp_path / 'filled.json')); w.mp.setattr(R, 'judge', lambda b: ({'narrators': ['Tim Curry']}, ['narrators: folder names'])); w.add(book()); w.go(); assert A.rw_json(A.FILLED_NARR_FILE, track=False) == ['L_a']


def test_locks_your_values_and_what_you_undid(w):
    assert one(w, **COURSE, tags=['lock_authors']) == {} and one(w, i='b', **COURSE, tags=['lock_all']) == {}
    A.MANUAL_FIELDS['L_c'] = {'authors': 1}; assert one(w, i='c', **COURSE) == {}; A._UNDONE_VAL[('L_d', 'authors')] = {'elen feuerriegel'}; assert one(w, i='d', **COURSE) == {}


def test_only_in_a_full_run():
    import inspect; s = inspect.getsource(A.main); at = s.index("__import__('audio_rules').run"); assert 'not ONLY_ITEMS' in s[at - 400:at] and s.index('run_libraries(') < at < s.index('abs_series.run(')


# ---------------------------------------------------------------- the rules
@pytest.mark.parametrize('k, new', [
    (dict(title='08.5 - Amongst the Fallen', folder='A B/S/08.5 - Amongst the Fallen'), 'Amongst the Fallen'),
    (dict(title='Conn Iggulden - Emperor - 4 The Gods Of War', authors='Conn Iggulden', series='Emperor #4', folder='Conn Iggulden/Emperor/04 - The Gods Of War'), 'The Gods of War'),
    (dict(title='01-09 - Sir Hereward and Mister Fitz', folder='Garth Nix/S/01-09 - Sir Hereward and Mister Fitz'), None),  # the range is a number, too: the book step
    (dict(title='1984', folder='George Orwell/1984'), None), (dict(title='Star Wars - Bloodline', authors='Claudia Gray', series='Star Wars', folder='Claudia Gray/Star Wars/Bloodline'), None)])
def test_title(w, k, new): assert one(w, **k).get('title') == new


@pytest.mark.parametrize('sub, series, new', [
    ('A Novel', '', ''), ('A GMA Book Club Pick (A Novel)', '', ''), ('An Apocalypse Parenting Standalone', 'Apocalypse Parenting', None), ('Defiance of the Fall, Book 6', 'Defiance of the Fall #6', ''), ('A litRPG Saga', 'Beastborne #1', 'A LitRPG Saga'),
    ('A Very Short Introduction', 'Very Short Introductions', None), ('A Brief History of Tomorrow', '', None), ('Or the Necessity of Violence', '', None)])
def test_subtitle(w, sub, series, new): assert one(w, title='Entropy', sub=sub, series=series).get('subtitle') == new


def test_the_subtitle_of_the_files_tag_stays(w):
    w.add(book(title='Timeline', sub='A Novel')); w.its['a']['media']['audioFiles'] = [{'metaTags': {'tagSubtitle': 'A Novel'}}]; assert w.go() == 0 and not w.log and w.state()  # ABS would put it back at the next scan


def test_the_tagline_of_the_other_volumes(w):
    aud(w, title_raw='Dual Class 2', subtitle_raw='A LitRPG Adventure', narrators_raw=['Scott Brick']); w.mp.setattr(A, 'genre_tagline586', lambda *a: 'A LitRPG Adventure'); w.mp.setattr(A, 'subseries_label594', lambda *a: None); w.mp.setattr(A, 'subseries_label607', lambda *a: None)
    k = dict(title='Dual Class 2', series='Dual Class #2', asin='B0'); assert one(w, **k) == {'subtitle': 'A LitRPG Adventure'}
    w.mp.setattr(A, 'sub_dropped672', lambda *a: True); w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert one(w, **k) == {}  # taken off before


@pytest.mark.parametrize('au, folder, new', [
    ('NLS BARD Program', 'Aaron Allston/Iron Fist', ['Aaron Allston']), ('Kim Stanley Robinson 84594072', 'Kim Stanley Robinson/Dune', ['Kim Stanley Robinson']), ('Nora Roberst', 'Nora Roberts/Dune', ['Nora Roberts']), ('Cressida Cowell/David Tennant', 'Nora Roberts/Dune', None),
    ('Chris Guerrero', 'Kugane Maruyama/Dune', None), ('J. N. Chaney', 'Jason Anspach/Dune', None), ('Pirateaba', 'pirateaba/Dune', None)])  # another person than the folder's is no slip on a finished book
def test_authors(w, au, folder, new): aud(w, authors_raw=['Nora Roberts'], narrators_raw=['Scott Brick']); assert one(w, authors=au, folder=folder, asin='B0').get('authors') == new


@pytest.mark.parametrize('n, folder, raw, new', [
    ('Scott Brick, Various', 'F/D', [], ['Scott Brick']), ('Laurel Lefkow - introduction', 'F/D', [], ['Laurel Lefkow']), ('', 'F/D {Tim Curry}', [], ['Tim Curry']), ('', 'F/D', ['Scott Brick'], None),
    ('Scott Brick', 'F/D', ['Scott Brick', 'Frank Herbert'], ['Scott Brick', 'Frank Herbert']), ('Scott Brick', 'F/D', ['Scott Brick', 'Simon Vance'], None), ('Full Cast', 'F/D', ['A B', 'C D', 'E F'], None), ('Frank Herbert', 'F/D', ['Dr. Frank Herbret'], None)])
def test_narrators(w, n, folder, raw, new): aud(w, authors_raw=['Frank Herbert'], narrators_raw=raw, title_raw='Dune'); assert one(w, narrators=n, folder=folder, asin='B0').get('narrators') == new


def test_an_unconfirmed_product_proves_nothing(w):
    aud(w, authors_raw=['Frank Herbert'], narrators_raw=['Scott Brick', 'Frank Herbert'], title_raw='Dune'); A.RESULTS['L_a'] = {'status': 'other_edition'}; assert one(w, asin='B0') == {}
    A.RESULTS['L_a'] = {'status': 'ok'}; assert one(w, i='a', asin='B1') == {}


def test_very_short_introductions(w): assert one(w, title='Physics', sub='A Very Short Introduction') == {'series': ['Very Short Introductions']} and one(w, i='b', title='Entropy') == {}


def test_the_listing_joins_names(w):
    """'Robert Downey, Jr.' is one author: the full book decides."""
    w.mp.setattr(E, 'author_list732', lambda s: str(s or '').split(', ')); f = E.full
    def full(i): x = f(i); x['media']['metadata']['authors'] = [{'name': 'Frank Herbert'}]; return x
    w.mp.setattr(E, 'full', full); assert one(w, **COURSE) == {} and w.state()


def test_the_module_is_shipped():
    d = os.path.dirname(os.path.abspath(A.__file__))
    for f in ('Dockerfile', '.github/workflows/docker.yml'): assert ' audio_rules.py ' in open(os.path.join(d, f)).read()
