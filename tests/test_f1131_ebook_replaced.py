"""F1131: the chain has replaced a wrong e-book file (redownload_status.json). The world of tests/test_f1000_ebook_content.py: 'bad' holds another book's text."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_meta as E, ebook_content as C, ebook_replaced as RP
from test_f1000_ebook_content import w, epub, NOW   # noqa: F401 (the fixture)

RIGHT = lambda: epub('A Quiet Orchard', 'Nell Farrow', ['Marguerite', 'Dunmoor', 'Ashcombe', 'Osric']).read()
OTHER = lambda t='Third Tale': epub(t, 'Kurt Aldane', ['Bjarne'] * 2).read()
OPF = '<dc:title>A Quiet Orchard</dc:title><dc:identifier>urn:isbn:9780306406157</dc:identifier><dc:date>2014-05-01</dc:date><dc:publisher>Farrow &amp; Sons</dc:publisher>'


@pytest.fixture
def r(w, monkeypatch, tmp_path):
    monkeypatch.setattr(A, 'REDOWNLOAD_STATUS_FILE', str(tmp_path / 'redownload_status.json')); monkeypatch.setattr(A, 'REVIEW_FILE', str(tmp_path / 'review_queue.json')); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); monkeypatch.setattr(A, '_UNDONE_VAL', {})
    monkeypatch.setattr(E, 'read_opf731', lambda i: OPF if i == 'bad' else ''); monkeypatch.setattr(E, '_HC_POP760', set()); monkeypatch.setattr(E, '_abs_cover763', lambda i: b'old'); monkeypatch.setattr(E, '_file_cover763', lambda i: b'own'); monkeypatch.setattr(E, 'same_picture763', lambda a, b: a == b)
    monkeypatch.setitem(E._HCF760, 'failed', False); w.scans = []; w.found_by_scan = {}; full, up = E.full, w.update
    monkeypatch.setattr(E, 'full', lambda i: (f := full(i), f['media'].update(coverPath=w.its[i]['media'].get('coverPath')))[0])
    monkeypatch.setattr(A, 'abs_update', lambda i, *a, **k: (up(i, *a, **k), w.its[i].update(updatedAt=0))[0])   # the world dates its writes 9 s ahead: due once more, not what is tested here
    def post(url, **k):
        i = url.split('/')[-2]; w.scans.append(i); w.its[i].update(w.found_by_scan)
        return type('R', (), {'status_code': 200})()
    w.abs.post = post
    w.say = lambda st, ts=1, note='': A.rw_json(A.REDOWNLOAD_STATUS_FILE, {'L_bad': {'status': st, 'ts': ts, 'note': note}})
    w.swap = lambda data, size=2000: (w.abs.files.__setitem__('bad', data), w.its['bad'].update(size=size))
    A.HC_CACHE['L_bad'] = {'id': 5}; w.its['bad']['media']['metadata'].update(isbn='9781111111113', publisher='Aldane Press', publishedYear='2003', subtitle='Collected Edition'); w.its['bad']['media']['coverPath'] = '/m/cover.jpg'
    w.go(); assert list(w.json('faults.json')) == ['L_bad']; E._HCF760['failed'] = False; return w   # F1291: the passes of this run asked Hardcover, there is none here


def test_replaced_is_done_once_like_a_new_book(r):
    r.say('searching'); r.go(); assert not r.log and not r.done and list(r.json('faults.json')) == ['L_bad']
    r.swap(RIGHT()); r.say('replaced'); r.go(); m = r.its['bad']['media']['metadata']
    assert r.done == ['bad'] and not r.json('faults.json') and 'L_bad|text' not in r.json('ebook_review.json') and 'L_bad' not in A.HC_CACHE and 'L_bad' in E._HC_POP760
    assert (m['isbn'], m['publishedYear'], m['publisher'], m['subtitle']) == ('9780306406157', '2014', 'Farrow & Sons', '') and m['description'].startswith('Marguerite')   # the new file speaks of its people: the text is this book's
    assert r.json('ebook_cover_check.json')['L_bad']['code'] == 'WRONG' and not r.scans
    r.go(); r.go(); assert not r.log and not r.done and not r.read()


def test_values_of_ours_yours_and_the_audiobooks_stay(r):
    m = r.its['bad']['media']['metadata']; r.its['bad']['media']['tags'] = ['lock_subtitle']
    A.append_jsonl(A.CHANGES_FILE, dict(run='1', ts='2026-01-01', item='bad', key='L_bad', field='isbn', old='', new=m['isbn'], source='ebook_isbn_pub755', dry_run=False)); A.append_jsonl(A.CHANGES_FILE, dict(run='1', ts='2026-01-01', item='bad', key='L_bad', field='publisher', old='', new=m['publisher'], source='ebook_opf731', dry_run=False))
    A.append_jsonl(A.CHANGES_FILE, dict(run='1', ts='2026-01-01', item='bad', key='L_bad', field='cover', old=None, new='x', source=E.COVER_SOURCE742, dry_run=False)); A.MANUAL_FIELDS['L_bad'] = {'publishedYear': {'value': '2003'}}
    try: r.swap(RIGHT()); r.say('replaced'); r.go()
    finally: A.MANUAL_FIELDS.pop('L_bad')
    assert (m['isbn'], m['publishedYear'], m['publisher'], m['subtitle']) == ('9781111111113', '2003', 'Farrow & Sons', 'Collected Edition') and 'L_bad' not in r.json('ebook_cover_check.json')


def test_description_of_the_wrong_book_goes(r):
    r.its['bad']['media']['metadata']['description'] = 'Bjarne Stormvik hunts Ragnhild through Trondheim and Hammerfest.'; r.swap(RIGHT()); r.say('replaced'); r.go(); assert r.its['bad']['media']['metadata']['description'] == ''


def test_lock_all_is_left_alone(r): r.its['bad']['media']['tags'] = ['lock_all']; r.swap(RIGHT()); r.say('replaced'); r.go(); assert not r.log and 'L_bad' in A.HC_CACHE


def test_the_cover_of_the_new_file_stays(r): r.mp.setattr(E, 'same_picture763', lambda a, b: True); r.swap(RIGHT()); r.say('replaced'); r.go(); assert r.done == ['bad'] and 'L_bad' not in r.json('ebook_cover_check.json')


def test_abs_has_not_noticed_the_new_file(r):
    r.abs.files['bad'] = RIGHT(); f = E.full; new = {}; r.mp.setattr(E, 'full', lambda i: (x := f(i), i == 'bad' and not r.scans and x['media']['ebookFile']['metadata'].update(size=r.json(RP.FILE)['orders']['L_bad']['p'][0]))[0])
    r.found_by_scan = {'size': 2000}; r.say('replaced'); r.go(); assert r.scans == ['bad'] and r.done == ['bad'] and not r.json('faults.json'); r.go(); assert r.scans == ['bad'] and not r.done


def test_the_old_file_is_still_there(r):
    r.say('replaced')
    for _ in range(5): r.go()
    assert r.scans == ['bad'] * 3 and list(r.json('faults.json')) == ['L_bad']
    r.swap(RIGHT()); r.go(); assert r.done == ['bad'] and not r.json('faults.json')


def test_another_wrong_file_is_a_new_order(r):
    s = r.json('faults.json'); s['L_bad']['since'] = '2026-01-01 00:00'; A.rw_json(str(r.tmp / 'faults.json'), s); r.go(); assert r.json('faults.json')['L_bad']['since'] == '2026-01-01 00:00'
    r.swap(OTHER()); r.say('replaced'); r.go(); o = r.json('faults.json')['L_bad']; assert o['since'] > '2026-01-01 00:00' and 'Third Tale' in o['reason'] and not r.done and not r.log
    r.go(); assert r.json('faults.json')['L_bad'] == o and not r.scans                                       # answered: the same event is not looked at again
    r.swap(RIGHT(), 3000); r.say('replaced', 2); r.go(); assert r.done == ['bad'] and not r.json('faults.json')


def test_answers_that_change_nothing(r):
    for st in ('failed', 'skipped', 'not_better', 'searching', 'complete'): r.say(st); r.go(); assert not r.log and not r.done and not r.scans and list(r.json('faults.json')) == ['L_bad'] and not os.path.exists(A.REVIEW_FILE)


def test_the_new_file_came_as_a_new_entry(r):
    x = r.its.pop('bad'); r.its['neu'] = {**x, 'id': 'neu', 'size': 2000}; r.abs.files['neu'] = RIGHT(); r.mp.setattr(E, 'read_opf731', lambda i: OPF if i == 'neu' else ''); r.say('replaced'); r.go()
    assert r.done == ['neu'] and not r.json('faults.json') and r.its['neu']['media']['metadata']['isbn'] == '9780306406157'; r.go(); assert not r.done and not r.log


def test_not_delivered_waits(r):
    r.swap(RIGHT()); r.say('replaced'); r.abs.status = 500; r.go(); assert not r.log and not r.json(RP.FILE)['done']
    r.abs.status = 200; r.go(); assert r.done == ['bad'] and r.json(RP.FILE)['done'] == {'L_bad': '1'}


def test_dry_run_and_broken_status(r):
    r.swap(RIGHT()); r.say('replaced'); before = r.json(RP.FILE); r.go(dry=True); assert not r.scans and r.json(RP.FILE) == before
    open(A.REDOWNLOAD_STATUS_FILE, 'w').write('[1]'); r.go(); open(A.REDOWNLOAD_STATUS_FILE, 'w').write('{'); r.go(); assert not r.log


def test_audiobook_answers_are_not_touched(r): A.rw_json(A.REDOWNLOAD_STATUS_FILE, {'AU_x': {'status': 'replaced', 'ts': 1}, 'L_bad': 'x'}); r.go(); assert not r.scans and not r.json(RP.FILE)['done']


# ---- second review (package 90): only a file that held another book makes values suspect
def _status(r, k, st='replaced', ts=1): A.rw_json(A.REDOWNLOAD_STATUS_FILE, {k: {'status': st, 'ts': ts}})


def test_a_better_copy_of_the_same_book_loses_nothing(r):
    m = r.its['new']['media']['metadata']; m.update(isbn='9780306406157', publisher='Quill House', publishedYear='1999', subtitle='A Saltmarsh Tale'); before = dict(m); A.HC_CACHE['L_new'] = {'id': 9}
    r.abs.files['new'] = epub('The Glass Harbour', 'Ada Quill', words=800).read(); r.its['new']['size'] = 5000; _status(r, 'L_new'); r.go()
    assert {f: m.get(f) for f in before} == before and 'L_new' in A.HC_CACHE and 'L_new' not in r.json('ebook_cover_check.json') and r.json(RP.FILE)['done'] == {'L_new': '1'}


def test_an_order_that_was_a_false_alarm_clears_nothing(r):  # kept as 'wrong' by the old rule, replaced before the new one could take it back
    m = r.its['bad']['media']['metadata']; before = dict(m); s = r.json(C.FILE); d = C.read(epub('A Quiet Orchard', 'Nell Farrow', ['Marguerite', 'Dunmoor'], html_title='x')); s['books']['L_bad']['dg'] = C.pack(d); s['books']['L_bad']['m'] = s['books']['L_bad']['m'].split(':')[0] + ':2'; A.rw_json(str(r.tmp / C.FILE), s)
    r.swap(RIGHT()); r.say('replaced'); r.go(); assert {f: m.get(f) for f in before} == before and 'L_bad' in A.HC_CACHE and not r.json('faults.json') and r.json(RP.FILE)['done'] == {'L_bad': '1'}


def test_an_order_taken_back_while_the_chain_searches(r):
    m = r.its['bad']['media']['metadata']; before = dict(m); r.say('searching'); s = r.json(C.FILE); s['books']['L_bad'].update(v='unclear', m='x'); s['books']['L_bad'].pop('dg'); s['tries'] = {}; A.rw_json(str(r.tmp / C.FILE), s)
    r.go(); assert not r.json('faults.json') and not r.json(RP.FILE)['orders']; r.swap(RIGHT()); r.say('replaced'); r.go(); assert {f: m.get(f) for f in before} == before


def test_the_new_file_was_read_before_the_chain_said_so(r):
    r.swap(RIGHT()); r.say('searching'); r.go(); assert not r.json('faults.json') and r.json(RP.FILE)['orders']
    r.say('replaced', 2); r.go(); m = r.its['bad']['media']['metadata']; assert (m['isbn'], m['publisher'], m['subtitle']) == ('9780306406157', 'Farrow & Sons', '')


def test_your_value_brought_by_an_undo_or_a_title_lock_stays(r):
    m = r.its['bad']['media']['metadata']; r.its['bad']['media']['tags'] = ['lock_title']; A._JOURNAL_LAST.clear()
    for f in ('publisher', 'publishedYear'): A.append_jsonl(A.CHANGES_FILE, dict(run='1', ts='2026-01-01', item='bad', key='L_bad', field=f, old='', new=m[f], source='applied:book-page', dry_run=False))
    r.swap(RIGHT()); r.say('replaced'); r.go(); assert (m['publisher'], m['publishedYear'], m['subtitle']) == ('Aldane Press', '2003', 'Collected Edition')
