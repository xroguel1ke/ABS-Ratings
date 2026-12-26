"""F2220 / F2221: the words of an e-book against its unabridged audiobook: a note in the report; an order only for a collection whose file holds one story. All books are made up."""
import time
import pytest
import abs_ratings as A, brake as B, ebook_content as C, ebook_meta as E
from test_f1000_ebook_content import NOW, w  # noqa: F401
from test_f1290_night_pass import n, _old, DAY  # noqa: F401

PUD, SUB = 'The Winter Pudding', 'And Other Stories'


def _pair(n, words=16000, hours=6.3, t=PUD, sub=SUB, asub=SUB, d='', count=1, folder=None, run=None, status='ok', part='', at=None, genres=('Mystery',), **am):
    """count old, right and counted e-books, each with an audiobook."""
    n.go(); _old(n, count); s = n.state(); aus = []; n.mp.setattr(C, 'night', lambda now=None: False)
    for i in range(count):
        k = f'o{i:02}'; ti = t + (f' {"ABCDEFGHIJKL"[i]}' if count > 1 else ''); m = n.its[k]; m['path'] = f'/data/media/books/ebooks/Ada Quill/{ti}'; m['media']['metadata'].update(title=ti, subtitle=sub, authorName='Ada Quill', description=d, genres=list(genres))
        s['books'][f'L_{k}'].update(nw=words, mv=C.SEVERAL, o=1, p=[i, 1])
        aus.append({'id': f'a{i:02}', 'path': folder or f'/data/media/books/audiobooks/Ada Quill/{ti} {{Reader}}', 'media': {'duration': hours * 3600, 'tags': [], 'metadata': {'title': ti, 'subtitle': asub, 'authorName': 'Ada Quill', 'asin': f'B{i}', 'language': 'English', 'genres': [], **am}}})
    A.rw_json(str(n.tmp / C.FILE), s); n.au = aus; f = E.items; n.mp.setattr(E, 'items', lambda l: [dict(x) for x in n.au] if l == 'AU' else f(l)); n.mp.setattr(A, 'LIBRARY_IDS', ['AU'])
    n.mp.setattr(A, 'SOURCE_STATE', {f'AU_{x["id"]}': {'aud': {'asin': x['media']['metadata']['asin'], 'runtime_sec': (run or hours) * 3600, 'meta_raw': {'series': [{'name': 'S', 'part': part}]}}} for x in aus}); n.mp.setattr(A, 'RESULTS', {f'AU_{x["id"]}': {'status': status} for x in aus})


e_ = lambda n, k='o00': n.state()['books'][f'L_{k}']; got = lambda n: n.orders() - {'bad'}


def test_one_story_of_a_collection_is_ordered(n):
    _pair(n); n.go(); o = n.json('faults.json')['L_o00']; assert o['kind'] == 'ebook_wrong_file' and 'only a part of this collection' in o['reason'] and '16,000 words' in o['reason'] and '6.3 h' in o['reason'] and 'o00' not in n.read()
    assert 'only a part' in n.json('ebook_review.json')['L_o00|text']['reason'] and e_(n)['v'] == 'right'; a = n.state(); n.go(); assert n.state() == a and got(n) == {'o00'}   # nothing swings


@pytest.mark.parametrize('k', [dict(sub=None), dict(asub=None), dict(words=32000), dict(status='missing'), dict(run=2.0), dict(folder='/data/media/books/audiobooks/Ada Quill/Else/03 - Other {Reader}')],
                         ids=['a novel', 'the audiobook is no collection', 'not under half', 'recording not checked', 'length not Audible\'s', 'another folder'])
def test_the_rest_is_only_noted(n, k):
    _pair(n, **k); n.go(); assert not got(n) and 'part' not in e_(n)
    if 'asub' not in k and 'sub' not in k: assert e_(n)['lk'] == 'short' and 'only a part' in n.text() and '16,000 words' in n.text() or 'words' in k and '32,000 words' in n.text()


@pytest.mark.parametrize('k', [dict(words=60000), dict(part='1-3, 8', sub=None, asub=None), dict(sub=None, asub='Abridged'), dict(genres=['Graphic Novels']), dict(hours=0.1)], ids=['fits', 'Audible counts several volumes', 'abridged', 'drawn', 'no recording'])
def test_nothing_to_say(n, k): _pair(n, **k); n.go(); assert not got(n) and 'len' not in e_(n)


def test_too_much_is_a_note_only(n):
    _pair(n, words=93000, hours=3.5, sub=None, asub=None); n.go(); assert not got(n) and e_(n)['lk'] == 'long' and 'more in the file than the audiobook?' in n.text() and '93,000 words' in n.text()


def test_two_recordings_one_fits(n):
    _pair(n, sub=None, asub=None, words=20000); n.go(); assert e_(n)['lk'] == 'short'; x = {**n.au[0], 'id': 'a9', 'path': '/data/media/books/audiobooks/Ada Quill/x/y'}; x['media'] = {**x['media'], 'duration': 2.1 * 3600}; n.au.append(x); n.go(); assert 'len' not in e_(n)


def test_it_goes_with_the_reason_not_with_the_audiobook(n):
    _pair(n); n.go(); au = n.au[:]; n.au.clear(); n.go(); assert got(n) == {'o00'}                                   # the audiobook is being replaced
    n.au.extend(au); m = n.its['o00']['media']['metadata']; m['subtitle'] = None; n.go(); assert not got(n) and 'part' not in e_(n) and [x['o'] for x in n.state()['finds'] if x['k'] == 'L_o00'] == ['withdrawn'] and 'L_o00|text' not in n.json('ebook_review.json')
    m['subtitle'] = SUB; n.go(); assert got(n) == {'o00'}; n.its['o00']['media']['tags'] = ['lock_all']; n.go(); assert not got(n)


def test_the_brake(n):
    _pair(n, count=11); n.go('r2'); assert len(got(n)) == C.STOCK_ORDERS and sum(x['o'] == 'noted' for x in n.state()['finds']) == 3; n.go('r3'); assert len(got(n)) == C.STOCK_ORDERS


def test_the_fourth_file_is_not_ordered(n):
    _pair(n)
    for i in range(5):
        n.go(); assert got(n) == ({'o00'} if i < C.MAX_TRIES else set()), i
        s = n.state(); e = s['books']['L_o00']; e['p'] = [50 + i, 1]; e.pop('part'); A.rw_json(str(n.tmp / C.FILE), s)      # another file with one story again
    assert 'no further download' in n.json('ebook_review.json')['L_o00|text']['reason']


def test_off_and_a_dry_run(n):
    _pair(n); n.mp.setattr(C, 'MODE', 'off'); n.go(); assert not got(n) and 'len' not in e_(n); n.mp.setattr(C, 'MODE', 'auto'); n.go(dry=True); assert 'part' not in e_(n)


def test_an_import_run_looks_at_new_files_once(n):
    _pair(n); f, seen = C.Check.measure, []; n.mp.setattr(C.Check, 'measure', lambda s, k: seen.append(k) or f(s, k)); n.go(new_only=True); assert 'L_o00' not in seen and not got(n)      # an old book
    x = n.its['o00']; x['addedAt'] = NOW; n.go(new_only=True); assert seen.count('L_o00') == 1 and got(n) == {'o00'}; seen.clear()
    n.au[0]['media']['duration'] = 1.7 * 3600; n.go(new_only=True); assert not got(n); seen.clear(); n.go(new_only=True); assert 'L_o00' not in seen


def test_the_entry_is_the_one_story(n): _pair(n, d='"The Winter Pudding" is a short story by Ada Quill.'); n.go(); assert not got(n) and 'len' not in e_(n)      # F2223


@pytest.mark.parametrize('k', [{}, dict(sub=None, asub=None), dict(words=93000, hours=3.5)], ids=['an order', 'short', 'long'])
def test_what_was_answered_is_silent_until_the_text_is_another(n, k):
    _pair(n, **k); n.go(); s = n.state(); s['books']['L_o00']['size'] = '1 words, the audiobook has 2.0 h: odd'; A.rw_json(str(n.tmp / C.FILE), s); A.rw_json(str(n.tmp / C.ANSWERS), {'o00': {'nw': e_(n)['nw'], 'why': 'looked at'}, 'x': 1})
    n.go(); assert not got(n) and not {'len', 'part'} & set(e_(n)) and 'o00' not in n.text().split('WITHDRAWN')[0].split('Not proven')[-1]; a = n.state(); n.go(); assert n.state() == a
    s = n.state(); s['books']['L_o00']['nw'] = 11000 if 'words' not in k else 99000; A.rw_json(str(n.tmp / C.FILE), s); n.go(); assert 'len' in e_(n) and 'la' not in e_(n)


# ---- second review
def test_a_file_read_in_part_has_no_length(n):
    _pair(n); n.go(); c = C.Check(A, E, [('L', n.its['o00'])], [], True); c.books = {'L_o00': {'s': [1, 1], 'v': 'right', 'nw': 5}}; c.kept = lambda: None
    d = {'cut': True, 'n': 900}; n.mp.setattr(C, 'judge', lambda *a: {'v': 'right', 'why': 'x', 'ev': {}, 'size': '900 words'}); n.mp.setattr(C.Check, 'library', lambda s: None); n.mp.setattr(C.Check, 'fan', lambda *a: None); n.mp.setattr(C, 'may_hold_several', lambda d: False)
    c.verdict('L_o00', dict(d)); assert 'nw' not in c.books['L_o00'] and 'size' not in c.books['L_o00']; c.verdict('L_o00', {**d, 'cut': False}); assert c.books['L_o00']['nw'] == 900


def test_the_folder_holds_another_collection(n):
    _pair(n); n.au[0]['media']['metadata']['title'] = 'The Summer Pie'; n.go(); assert not got(n) and 'part' not in e_(n)


@pytest.mark.parametrize('x', ['{"o00": {"nw": "many"}}', '{"o00": 16000}', '["o00"]', '{"o00": {"nw": 16', '3'])
def test_a_slip_in_the_answers_stops_nothing(n, x): _pair(n); (n.tmp / C.ANSWERS).write_text(x); n.go(); assert got(n) == {'o00'}
