"""F1120 - F1122 (second look at F1111 - F1119): proven files, dead orders, another author's text, covers that are right already, an ended hold."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A, brake as BR, ebook_meta as E, settle as RL
import pytest
from test_f1111_settled_reviews import w, q, it, L, B  # noqa: F401
E.A = A


def test_file_the_chain_has_proven_complete(w, monkeypatch):
    st = str(w.tmp / 'st.json'); monkeypatch.setattr(A, 'REDOWNLOAD_STATUS_FILE', st)
    w.put(q('incomplete', '26')); assert w.go(it(nch=9)) == ['open']
    A.rw_json(st, {'lib_1': {'status': 'not_better'}}); assert w.go(it(nch=9)) == ['open']
    A.rw_json(st, {'lib_1': {'status': 'complete'}}); assert w.go(it(nch=9)) == ['noted']
    A.rw_json(st, {}); assert w.go(it(nch=9)) == ['noted']  # the chain drops its status with the order: no to and fro
    A.add_review('lib_1', 'T', 'incomplete', '27', 'other words'); assert set(w.go(it(nch=9))) <= {'noted', 'merged'}
    assert 'open' in w.go(it(nch=9, dur=30000))  # another file: a question again
    w.put(q('chapters', 'no chapters')); A.rw_json(st, {'lib_1': {'status': 'complete'}}); assert w.go(it(asin='B0AAAAAAAA')) == ['open']  # its chapters are another matter


def _web(tmp_path, monkeypatch, status, rd=None, rev=None):
    from webui import core as C
    monkeypatch.setattr(C, 'CONFIG_DIR', str(tmp_path))
    for n, v in (('redownload_status', status), ('redownload', rd or {}), ('review', rev or {}), ('review_decisions', {})): (tmp_path / f'{n}.json').write_text(json.dumps(v))
    return C


def test_web_a_dead_order_is_not_called_busy(tmp_path, monkeypatch):
    now = time.time(); o = {'title': 'T', 'kind': 'incomplete', 'updated': '2026-01-01 00:00', 'fix': 'download', 'reason': 'r'}
    ids = lambda l: sorted(e['key'] for e in l); Q = [{'key': k, 'kind': 'incomplete'} for k in ('a', 'b', 'c', 'd')] + [{'key': 'c', 'kind': 'chapters'}]
    st = {'a': {'status': 'replaced', 'ts': now - 3600}, 'b': {'status': 'replaced', 'ts': now - 3 * 86400}, 'c': {'status': 'complete', 'ts': now}, 'd': {'status': 'not_better', 'ts': now}}
    for kw in ({'rd': {k: o for k in 'abcd'}}, {'rev': {k: o for k in 'abcd'}}):  # an order of the redownload list / of the review list only
        show, busy, gave = _web(tmp_path, monkeypatch, st, **kw).chain_split(Q)
        assert ids(busy) == ['a', 'd'] and ids(gave) == (['b'] if 'rd' in kw else []) and [(x['key'], x['kind']) for x in show] == [('b', 'incomplete'), ('c', 'chapters')]
    eb = {**o, 'media': 'ebook', 'kind': 'ebook_wrong_file'}
    show, busy, gave = _web(tmp_path, monkeypatch, {'x': {'status': 'failed', 'ts': now}, 'y': {'status': 'searching', 'ts': now}}, rev={'x': eb, 'y': eb}).chain_split([])
    assert ids(gave) == ['x'] and not busy


def test_web_noted_entries_stay_visible(tmp_path, monkeypatch):
    C = _web(tmp_path, monkeypatch, {}); x = {'closed_by': 'revalidate698', 'closed_ts': '2020-01-01T00:00:00+00:00'}
    (tmp_path / 'review_queue.json').write_text(json.dumps([{**x, 'status': 'noted', 'key': 'a'}, {**x, 'status': 'resolved', 'key': 'b'}]))
    assert [e['key'] for e in C.auto_closed()] == ['a']


def test_order_follows_a_renamed_folder(w):
    A.rw_json(A.ITEM_PATHS_FILE, {f'lib_{n}': [f'/data/books/Author {n}/Series/Book {n}', '', ''] for n in range(30)})
    A.rw_json(A.REDOWNLOAD_FILE, {'lib_3': {'title': 'T', 'path': 'Author 3/Old/Book 3', 'kind': 'incomplete', 'reason': 'r'}, 'lib_99': {'title': 'U', 'path': 'X/Y', 'kind': 'incomplete', 'reason': 'r'}})
    w.put(); A.export_review(); d = A.rw_json(A.REVIEW_EXPORT_FILE)
    assert d['lib_3']['path'] == 'Author 3/Series/Book 3' and d['lib_99']['path'] == 'X/Y' and d['lib_3']['kind'] == 'incomplete' and d['lib_3']['fix'] == 'download'


def test_ended_hold_leaves_the_list(w, monkeypatch):
    x = q('brake', 'w1', key='brake_spelling790 / publisher')
    for held, out in (({}, 'resolved'), ({'spelling790|publisher': {'until': '2099-01-01T00:00:00'}}, 'resolved'), ({'spelling790|publisher': {'wave': 'w1', 'keys': [], 'ex': []}}, 'open')):
        BR.RUN.reset(); A.rw_json(str(w.tmp / BR.FILE), {'rules': held, 'reopen': []}); w.put(dict(x)); assert w.go(it()) == [out]
    BR.RUN.reset()


def test_series_tail_that_names_no_book():
    aud = lambda t: {'title_raw': t, 'meta_raw': {'series': [{'name': 'Ravensaga'}]}}
    assert RL.series_tail(aud('Die Ravensaga - Band 5')) == RL.series_tail(aud('Die Ravensaga - VII')) == '' and RL.series_tail(aud('Die Ravensaga - Sturmwind')) == 'Sturmwind'


def test_reader_goes_with_the_closing_lines():
    plot = '<p>' + 'Frodo will den Ring vernichten, doch die Last ist schwer und der Weg ist weit. ' * 4 + 'So beginnt der Kampf.</p>'
    h = plot + ' <p>Gert Heidenreich liest auch den dritten Teil der Trilogie. Er erzählt so einfühlsam von Frodo.</p>'
    assert RL.reader_tail(h).endswith('So beginnt der Kampf.</p>') and RL.reader_tail(plot) == ''
    en = 'Bob must save the universe. ' * 9 + 'Listen to it and see why fans demand “MORE BOBs PLEASE!” and exclaim, “With Ray Porter narrating, this is fire.”'
    assert RL.reader_tail(en).endswith('save the universe.')
    assert RL.reader_tail('Mit Anna Schmidt liest er den Brief. ' + plot) == ''  # in the first half: plot


TXT = 'It seemed an easy job. After all, how difficult could it be to make sure that a servant girl does not marry a prince? But for the witches Granny Weatherwax, Nanny Ogg and Magrat Garlick, travelling to the distant city of Genua, things are never that simple. Servant girls have to marry the prince.'
def book(i, t, a, s, d): return it(i, title=t, authorName=a, seriesName=s, description=d, language='English')


def test_text_of_another_author_is_not_fine(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'rw_json', lambda p, *a, **k: {'ebl_1|description': {'title': 'Wings', 'reason': 'the same description stands on another volume'}, 'ebl_2|description': {'title': 'Witches Abroad', 'reason': 'the same description stands on another volume'}} if str(p).endswith('ebook_review.json') else {})
    its = {'ebl_1': book('1', 'Wings and Flame', 'Cale Plamann', 'Wings and Flame #1', 'The twelfth Discworld novel -- ' + TXT), 'ebl_2': book('2', 'Witches Abroad', 'Terry Pratchett', 'Discworld #12', TXT),
           'ebl_3': book('3', 'Other', 'Terry Pratchett', 'Discworld #3', 'Something else entirely happens here. ' * 9)}
    f = E.foreign1120(its); assert f('ebl_1') == ('Witches Abroad', True) and f('ebl_2') == ('Wings and Flame', False) and f('ebl_3') is None
    j = E.judge1115(its); x = {'reason': 'the same description stands on another volume'}
    assert j('ebl_1|description', x) is None and j('ebl_2|description', x) is None  # both stay until one text is changed
    st = {i: {'t': 1} for i in '123'}
    assert [(a, b['id']) for a, _, b in E.again1115([('ebl', v) for v in its.values()], st)] == [('text', '1')] and E._FOREIGN1120 == {'ebl_1': 'Witches Abroad'}
    its['ebl_1'] = book('1', 'Wings and Flame', 'Cale Plamann', 'Wings and Flame #1', 'The blood of dragons pumps through his veins and greatness awaits the small kobold. ' * 4)
    j = E.judge1115(its); assert j('ebl_1|description', x)[0] == j('ebl_2|description', x)[0] == 'gone'
    same = dict(its, ebl_4=book('4', 'Witches Abroad 2', 'Terry Pratchett', 'Discworld #12', TXT)); assert E.foreign1120(same)('ebl_4') is None  # the same author


@pytest.fixture
def cov(monkeypatch, tmp_path):
    class R:  # the ABS answers
        status_code = 200
    calls, jl = [], {}
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'RUN_ID', 'r1')
    monkeypatch.setattr(A, 'brake922', lambda *a: False); monkeypatch.setattr(A.BR, 'waits', lambda *a: False)
    monkeypatch.setattr(A, 'journal_last', lambda k, f: jl.get(k) or {}); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: calls.append(a[3:7]))
    monkeypatch.setattr(A.abs_session, 'delete', lambda *a, **k: calls.append('DELETE') or R())
    monkeypatch.setattr(E, 'full', lambda i: {'id': i, 'media': {'coverPath': cov_.get('path', '/m/cover.jpg'), 'metadata': {'title': 'Earthsea'}, 'tags': []}}); monkeypatch.setattr(E, '_file_cover763', lambda i: None)
    monkeypatch.setattr(E, 'best_cover765', lambda em, hid, bad=None, like=None: (c, 'Apple') if (c := cov_.get('new')) and not bad(c) else (None, ''))
    monkeypatch.setattr(E, '_abs_cover763', lambda i: cov_['now']); monkeypatch.setattr(E, 'same_picture763', lambda a, b, limit=48: a == b); monkeypatch.setattr(E, 'look_alike776', lambda a, b: a == b)
    monkeypatch.setattr(E, 'set_cover_bytes750', lambda iid, key, t, data, s, rep: calls.append(('SET', data)) or True)
    for d in (E._APPLE750, E._AMZ765): monkeypatch.setitem(d, 'stopped', None)
    monkeypatch.setitem(E._HCF760, 'failed', False); monkeypatch.setattr(E, '_AUDIO_BY750', {}); monkeypatch.setattr(E, '_CVSTATE765', {}); E._REVIEW755.clear(); E._CHECKED755.clear()
    cov_ = {'now': b'pratchett', 'calls': calls, 'jl': jl}
    monkeypatch.setattr(E, '_COVERLIST763', {'d': {'l_i': {'code': 'WRONG', 'why': 'Fifth Elephant'}}, 'changed': False})
    return cov_


IT = lambda c='/m/cover.jpg': {'id': 'i', 'path': '/x', 'size': 1, 'media': {'coverPath': c, 'metadata': {'title': 'Earthsea'}}}


def test_wrong_cover_without_a_replacement_is_taken_off_and_searched_again(cov):
    assert E.cover_check763('l', IT(), False, {}) is False
    ent = E._COVERLIST763['d']['l_i']; assert cov['calls'][0] == 'DELETE' and cov['calls'][1][0] == 'cover' and cov['calls'][1][2] is None and open(ent['was'], 'rb').read() == b'pratchett'
    r = E._REVIEW755['l_i|cover']['reason']; assert RL.ebook('cover', {'reason': r}, {}, matched=True)[0] == 'noted'
    cov['path'] = None; n = len(cov['calls']); assert E.cover_check763('l', IT(None), False, {}) is False and len(cov['calls']) == n  # second pass: nothing more
    cov['new'] = b'pratchett'; E.cover_check763('l', IT(None), False, {}); assert len(cov['calls']) == n  # the same wrong picture never comes back
    assert E.cover_step742('l', IT(None), False, {}) is False
    cov.pop('path'); cov.pop('new'); E.cover_check763('l', IT(), False, {}); assert len(cov['calls']) == n and RL.ebook('cover', {'reason': E._REVIEW755['l_i|cover']['reason']}, {}, matched=True) is None  # ABS took it from the file again: no to and fro, shown
    cov['path'] = None
    cov['new'] = b'right'; assert E.cover_check763('l', IT(None), False, {}) is True and cov['calls'][-1] == ('SET', b'right') and not E._COVERLIST763['d']


def test_wrong_cover_stays_when_a_source_did_not_answer_or_the_picture_is_ours(cov, monkeypatch):
    E._APPLE750['stopped'] = 'HTTP 403'; E.cover_check763('l', IT(), False, {}); assert not cov['calls']; E._APPLE750['stopped'] = None
    cov['jl']['l_i'] = {'source': 'ebook_cover742', 'new': 'x', 'ts': '2026-12-21T15:00:00+00:00'}; E.cover_check763('l', IT(), False, {}); assert not cov['calls']  # written since? unknown: not deleted
    E.cover_check763('l', IT(), True, {}); assert not cov['calls']


def test_right_cover_is_not_judged_by_an_old_complaint(cov):
    """The Books of Earthsea: replaced on 12-21, the complaint stood on the list until 12-23 - its right cover would have been removed."""
    cov['jl']['l_i'] = {'source': 'ebook_cover763', 'new': '(file ebook_cover763)', 'ts': '2026-12-21T22:27:47+00:00'}
    assert E.judge1115({'l_i': IT()})('l_i|cover', {'reason': 'cover WRONG: x'})[0] == 'gone' and E.cover_list_due954({}, 'l_i', IT())
    assert E.cover_check763('l', IT(), False, {}) is None and not cov['calls'] and not E._COVERLIST763['d'] and E._COVERLIST763['changed']
    E._COVERLIST763['d']['l_i'] = {'code': 'WRONG', 'why': 'y', 'ts': '2026-12-22T00:00:00+00:00'}; assert not E.cover_done1121('l_i', E._COVERLIST763['d']['l_i'])  # a new complaint about that picture
    E.cover_check763('l', IT(), False, {}); assert 'DELETE' in cov['calls']


def test_another_cover_set_since_ends_the_entry(cov):
    E.cover_check763('l', IT(), False, {}); cov['now'] = b'yours'
    n = len(cov['calls']); assert E.cover_check763('l', IT(), False, {}) is None and len(cov['calls']) == n and not E._COVERLIST763['d']
