"""F1111 - F1119: what the tool can decide, or nobody can decide, is no question on the review list."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A, abs_series as S, ebook_meta as E, embed_new as EN, settle as RL
import pytest
E.A = A
L, B = 'lib', 'ebl'
AUD = {'title_raw': 'Die Ravensaga - Sturmwind', 'authors_raw': ['Nora Feld'], 'meta_raw': {'language': 'german', 'series': [{'name': 'Raven', 'part': '2'}, {'name': 'Ravensaga', 'part': '2'}]}}


def q(kind, cand, reason='r', key='lib_1', **k): return {'key': key, 'title': 'T', 'kind': kind, 'candidate': cand, 'reason': reason, 'status': 'open', 'ts': '2026-12-01T00:00:00+00:00', **k}
def it(i='1', nch=0, naf=1, dur=36000, **m): return {'id': i, 'media': {'duration': dur, 'numChapters': nch, 'numAudioFiles': naf, 'metadata': {'title': 'T', 'authorName': 'Nora Feld', **m}}}


@pytest.fixture
def w(tmp_path, monkeypatch):
    for n in ('REVIEW_FILE', 'REDOWNLOAD_FILE', 'REVIEW_EXPORT_FILE', 'RESULTS_FILE', 'ITEM_PATHS_FILE', 'EBOOK_FAULTS_FILE'): monkeypatch.setattr(A, n, str(tmp_path / os.path.basename(getattr(A, n))))
    for n, v in dict(SCRIPT_DIR=str(tmp_path), DRY_RUN=False, RUN_ID='r1', EBOOK_LIBRARY_IDS=[B], HC_CACHE={}, RESULTS={}, SOURCE_STATE={}, BROKEN_AUDIO_FILE=str(tmp_path / 'b')).items(): monkeypatch.setattr(A, n, v)
    class W:
        tmp = tmp_path
        def put(s, *x): A.rw_json(A.REVIEW_FILE, list(x))
        def go(s, *items): A.review_revalidate698(L, list(items)); return [x['status'] for x in A.rw_json(A.REVIEW_FILE)]
    return W()


def test_noted_stays_off_the_list_until_the_reason_is_gone(w):
    w.put(q('chapters', 'no chapters'))
    assert w.go(it()) == ['noted'] and w.go(it()) == ['noted']
    A.RUN_ID = 'r2'; A.add_review('lib_1', 'T', 'chapters', 'no chapters', 'again')  # raised again by the book step: still off
    x, = A.rw_json(A.REVIEW_FILE); assert x['status'] == 'noted' and x['seen'] == 'r2'
    assert w.go(it(asin='B0AAAAAAAA')) == ['open']  # an ASIN: Audible may have chapters now, the chain gets its order
    assert w.go(it(asin='B0AAAAAAAA', nch=9)) == ['resolved']


def test_no_audible_product_only_without_an_asin(w):
    w.put(q('chapters', 'no chapters')); A.RESULTS['lib_1'] = {'asin': 'B0AAAAAAAA'}; assert w.go(it()) == ['open']
    w.put(q('chapters', 'replaced_file')); A.RESULTS.clear(); assert w.go(it(nch=5)) == ['open']


def test_dry_run_writes_nothing(w, monkeypatch):
    w.put(q('chapters', 'no chapters')); monkeypatch.setattr(A, 'DRY_RUN', True); assert w.go(it()) == ['open']


def test_hardcover_entries(w):
    u = 'https://hardcover.app/books/'
    A.HC_CACHE['lib_1'] = {'slug': 'sturmwind-2020'}; w.put(q('hardcover', u + 'sturmwind-2020')); assert w.go(it()) == ['resolved']
    A.HC_CACHE.clear(); w.put(q('hardcover', u + 'x-3', 'differs (title 1.15, author ✓, other number of the same series on Hardcover (#3))')); assert w.go(it()) == ['resolved']
    A.SOURCE_STATE['lib_1'] = {'aud': AUD, 'hardcover': {'st': 'missing', 'ts': '2026-12-23T00:00:00+00:00', 'misses': 1}}
    w.put(q('hardcover', u + 'sturmwind', 'differs (title 0.5, author ✓)')); assert w.go(it()) == ['resolved'] and A.SOURCE_STATE['lib_1']['hardcover']['ts'][:4] == '2000'
    for c, r in (('windstille', 'title 0.5, author ✓'), ('sturmwind', 'title 0.5, author ✗')): w.put(q('hardcover', u + c, r)); assert w.go(it()) == ['open']


def test_crosscheck_reads_the_title_behind_the_series_name():
    hc = lambda t, a='Nora Feld', s=(): {'title': t, 'authors': [a], 'series': list(s), 'source': 'search'}
    assert A.hc_audible_crosscheck(hc('Sturmwind'), AUD)[0]
    assert not A.hc_audible_crosscheck(hc('Sturmwind', 'Karl Anders'), AUD)[0] and not A.hc_audible_crosscheck(hc('Nebelmeer'), AUD)[0]
    assert RL.series_tail({**AUD, 'title_raw': 'Ein langer Weg - Sturmwind'}) == '' == RL.series_tail(None)  # the head is no series of the product


def test_series_duplicate_and_wrong_asin(w):
    A.HC_CACHE['lib_1'] = {'sp': ['ravensaga', 4.0]}; s = {'seriesName': 'Ravensaga #4'}
    w.put(q('series', 'folder 4 / Audible #0.5')); i = it(**s); i['path'] = i['relPath'] = 'Nora Feld/Ravensaga/04 - T'; assert w.go(i) == ['noted']
    A.HC_CACHE['lib_1'] = {'sp': ['ravensaga', 5.0]}; assert w.go(i) == ['open']
    w.put(q('series', 'Sommerreihe #1', 'Hardcover lists this series, Audible has none for the recording and ...')); assert w.go(it()) == ['noted']
    w.put(q('series', 'X #1', "series from the file tags / ABS's match: ...")); assert w.go(it()) == ['open']
    w.put(q('duplicate_file', 'a.m4b')); assert w.go(it(naf=2)) == ['noted'] and w.go(it(naf=1)) == ['resolved']
    bad = q('asin', 'B0BBBBBBBB', 'ASIN belongs to another recording (other narrator) and no safe replacement was found')
    w.put(bad); assert w.go(it(asin='B0BBBBBBBB')) == ['noted'] and EN.open_blocks(A.rw_json(A.REVIEW_FILE), 'lib_1') == ['asin']  # never embedded with it
    w.put(q('asin', 'B0CCCCCCCC', 'weak evidence for an ASIN change')); assert w.go(it()) == ['open']


def test_entry_of_an_ebook_library_goes(w, monkeypatch): monkeypatch.setattr(A.BR, 'ended', lambda *a: False); w.put(q('asin', 'B0CCCCCCCC', key='ebl_9'), q('brake', 'x', key='ebl_9')); assert w.go(it()) == ['resolved', 'open']


def test_chapters_that_are_audibles_own():
    aud = [[[0, 191, 'a'], [191, 9000, 'b'], [9191, 800, 'c']], None]; ch = [{'start': 0}, {'start': 191}, {'start': 9190}]
    assert RL.audible_list(ch, aud, 9985) and not RL.audible_list(ch, aud, 10250) and not RL.audible_list(ch[:2], aud, 9985)
    long_ = [[[i * 100, 100, 'c'] for i in range(9)]]; assert not RL.audible_list([{'start': i * 100} for i in range(9)], long_, 900)  # F122: a long list off the pauses stays
    assert not RL.audible_list([{'start': 0}, {'start': 191}, {'start': 9180}], aud, 9985) and not RL.audible_list(ch, None, 9985) and not RL.audible_list([], [[]], 9985)


def test_order_carries_the_book_folder(w):
    p = {f'lib_{i}': [f'/data/books/audio/Author {i}/Book {i}', 'T', 'A'] for i in range(25)}; A.rw_json(A.ITEM_PATHS_FILE, p)
    A.RESULTS['lib_1'] = {'asin': 'B0AAAAAAAA', 'status': 'ok'}; A.rw_json(A.RESULTS_FILE, A.RESULTS)
    w.put(q('incomplete', '40')); A.export_review(); e = A.rw_json(A.REVIEW_EXPORT_FILE)['lib_1']; assert e['fix'] == 'download' and e['path'] == 'Author 1/Book 1'
    A.rw_json(A.ITEM_PATHS_FILE, dict(list(p.items())[:3])); assert A.rel_path1118('lib_1') is None and A.rel_path1118('lib_99') is None


SER = 'In a world where every gate leads to another gate, one family of keepers has watched the roads for nine hundred years. They never sleep, they never leave, and nobody remembers why the watch began. '
ONE = SER + 'When the youngest keeper opens the wrong door, winter walks through it and does not leave again. She has seven days to find the lost key, and her brother has every reason to hide it from her until spring.'
TWO = SER + 'The roads are closed and the old city burns. An exiled captain returns with a stolen map and a promise he cannot keep, while beneath the harbour something patient has begun to count the bells each night.'


def eb(i, d, title): return {'id': i, 'media': {'metadata': {'title': title, 'authorName': 'Nora Feld', 'language': 'English', 'description': d}}}


def test_ebook_entries(w, monkeypatch):
    monkeypatch.setattr(E, '_REVIEW755', {}); monkeypatch.setattr(E, '_CHECKED755', set())
    all_ = [(B, eb('1', ONE, 'The Wrong Door')), (B, eb('2', TWO, 'The Closed Roads')), (B, eb('3', ONE, 'The Third Bell')), (B, eb('4', 'Dies ist der Text eines deutschen Buches, das ganz anders ist und nicht hierher gehört, weil es auf Deutsch geschrieben wurde und niemand es bemerkt hat. ' * 2, 'Late'))]
    r = {'ebl_2|description': 'the same description stands on another volume', 'ebl_3|description': 'the same description stands on another volume', 'ebl_4|description': 'description is German', 'ebl_1|hardcover': "no sure Hardcover match (candidate 'X': author differs)",
         'ebl_1|twin': 'the audiobook is not the same book: series number 2 vs 1', 'ebl_1|cover': 'cover PLAIN: text only', 'ebl_2|cover': 'cover WRONG: another book', 'ebl_1|missing': 'x', 'ebl_1|folder': 'y'}
    rv, sf = str(w.tmp / 'ebook_review.json'), str(w.tmp / RL.SETTLED_FILE); A.rw_json(rv, {k: {'title': 'T', 'reason': v} for k, v in r.items()})
    E.save_review755(all_, True); o, s = A.rw_json(rv), A.rw_json(sf)
    assert set(o) == {'ebl_4|description', 'ebl_2|cover', 'ebl_1|missing', 'ebl_1|folder'} and set(s) == {'ebl_3|description', 'ebl_1|hardcover', 'ebl_1|twin', 'ebl_1|cover'}  # ebl_2: only the series lines are the same
    E.save_review755(all_, True); assert (A.rw_json(rv), A.rw_json(sf)) == (o, s)
    assert [i['id'] for _, i in E.author_due990(all_, {'1': {'t': 1}})] == ['1']  # F990 still finds the refused author
    A.HC_CACHE['ebl_1'] = {'id': 5}; E.save_review755(all_, True); assert 'ebl_1|hardcover' not in A.rw_json(sf)
    E.save_review755(all_[1:], True); assert not any(k.startswith('ebl_1|') for k in {**A.rw_json(rv), **A.rw_json(sf)})  # the book is gone


def test_ebook_books_looked_at_again_once(w):
    note = ONE + '</p><p><b>A Note from Author Nora Feld</b> The narrator of the audiobook and I spoke by phone about every name.</p>'
    all_ = [(B, eb('1', '<p>' + note, 'The Wrong Door')), (B, eb('2', TWO, 'The Closed Roads')), (B, eb('3', TWO, 'The 7 1/2 Bells'))]
    A.rw_json(str(w.tmp / RL.SETTLED_FILE), {'ebl_1|description': {'title': 'x', 'reason': 'speaks of the audiobook'}, 'ebl_2|hardcover': {'title': 'Phase III', 'reason': 'r'}, 'ebl_3|twin': {'title': 'The 7 1/2 Bells', 'reason': 'volume number [1, 2] not'}})
    st = {i: {'t': 1} for i in '123'}; assert [(a, i['id']) for a, _, i in E.again1115(all_, st)] == [('text', '1'), ('book', '2'), ('book', '3')] and E.again1115(all_, st) == []
    t, why, rev = E.desc_choice755('<p>' + note, 'English'); assert A._plain_text(t) == ONE and not rev
    assert E.own_text1115('<p>' + ONE + '</p>', 'English') == ''


def test_a_fraction_is_one_number():
    b = lambda t, s=None: {'title': t, 'authors': [{'name': 'Nora Feld'}], 'language': 'English', 'series': [{'name': 'Bells', 'sequence': s}] if s else []}
    assert E.same_book(b('The 7 1/2 Bells'), b('The 7 ½ Bells'))[0] and not E.same_book(b('The 7 1/2 Bells'), b('The 8 1/2 Bells'))[0]
    assert not E.same_book(b('The Bells 5'), b('The Bells', '1'))[0]


def test_other_tab():
    r = lambda i, a, **k: {'id': i, 'lib': L, 'title': i, 'authors': [a], 'narrators': [], 'asin': 'A' + i, 'series': [{'name': 'Bells', 'sequence': i}], 'tags': set(k.pop('tags', ())), 'genres': k.pop('genres', ['Fantasy']), **k}
    recs = [r('1', 'Nora Feld'), r('2', 'Nora Feld'), r('3', 'Nora Feld'), r('4', 'Nora Feld'), r('5', 'Karl Anders')]
    f = lambda p: [x['item'] for x in S.foreign_series_books(recs, {}, p)]
    assert f(None) == ['5'] == f({'lib_5': ('A5', [('Bells', '6')])}) == f({'lib_5': ('OTHER', [('Bells', '5')])}) and f({'lib_5': ('A5', [('Bells', 'Book 5')])}) == []
    recs[0]['genres'] = ['Fantasy', 'Young Adult']; recs[1]['tags'] = {'Tie-In'}
    o = lambda l: [x['value'] for x in S.series_outliers(recs, {}, l)]; ya = {'lib_1': {'ladders': [['Teen & Young Adult', 'Fantasy']]}, 'lib_2': [['Literature & Fiction', 'Genre Fiction', 'Movie, TV & Video Game Tie-Ins']]}
    assert sorted(o(None)) == ['Tie-In', 'Young Adult'] and o(ya) == [] and sorted(o({k: [['Literature & Fiction', 'Classics']] for k in ya})) == ['Tie-In', 'Young Adult']


def test_two_volumes_of_the_same_length():
    a, b = [{'title': f'The Bells, Vol. {n}', 'asin': f'A{n}', 'duration': 27820.0 + n / 10} for n in (10, 14)]; p = lambda n, s=27780: (f'A{n}', [], s)
    assert RL.two_volumes(a, b, p(10), p(14)) and not RL.two_volumes(a, b, p(10), None) and not RL.two_volumes(a, b, p(10), p(14, 26000))
    assert not RL.two_volumes(a, {**a, 'asin': 'A14'}, p(10), p(14)) and not RL.two_volumes(a, {**b, 'asin': 'A10'}, p(10), p(10))


def test_web_list_hides_what_the_chain_works_on(tmp_path, monkeypatch):
    os.environ.setdefault('CONFIG_DIR', str(tmp_path))  # GitHub's runner may not create /config
    from webui import core as C, app as W
    monkeypatch.setattr(C, 'CONFIG_DIR', str(tmp_path)); s = lambda n, d: json.dump(d, open(tmp_path / n, 'w'))
    s('review.json', {'L_1': {'fix': 'download', 'title': 'Twice', 'kind': 'too_long'}, 'L_2': {'fix': 'user', 'title': 'Asin', 'kind': 'asin'}, 'L_3': {'fix': 'download', 'title': 'Alone', 'kind': 'too_long'}})
    s('redownload_status.json', {'L_1': {'status': 'not_better', 'ts': 1795686601}, 'L_3': {'status': 'no_asin'}})
    show, busy, gave = C.chain_split([{'key': 'L_1', 'kind': 'too_long'}, {'key': 'L_1', 'kind': 'asin'}, {'key': 'L_2', 'kind': 'asin'}, {'key': 'L_3', 'kind': 'too_long'}])
    assert [(x['key'], x['kind']) for x in show] == [('L_1', 'asin'), ('L_2', 'asin'), ('L_3', 'too_long')] and [e['key'] for e in busy] == ['L_1'] and not gave
    with W.app.test_request_context('/'):
        e = W.explain_entry(q('asin', 'B0CCCCCCCC', 'weak evidence for an ASIN change', evidence=['title', 'author', 'runtime']), {})
    assert e['why'] != 'weak evidence for an ASIN change'


def test_whole_ebook_run_takes_the_book_up_once(monkeypatch, tmp_path):
    import test_f828_review_package13 as P
    al = [P._it(x, x) for x in ('Marx', 'Hume')]
    for _, i in al: i['media']['metadata']['publishedYear'] = '2000'
    w = P._World(monkeypatch, tmp_path, al, {}); P._state(tmp_path, ('Marx', 'Hume'))
    monkeypatch.setattr(E, 'read_opf731', lambda i: i); monkeypatch.setattr(E, 'parse_opf731', lambda i: {'title': i, 'authors': ['Doe, Ann']})
    w.run(); w.run(); assert not w.done  # nothing due
    A.rw_json(str(tmp_path / RL.SETTLED_FILE), {'L_Marx|hardcover': {'title': 'Phase III', 'reason': 'no sure Hardcover match'}, 'L_Hume|hardcover': {'title': 'Hume', 'reason': 'no sure Hardcover match'}})
    w.run(); assert w.done == ['Marx']
    w.run(); assert not w.done
