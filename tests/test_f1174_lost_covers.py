"""F1174: ABS names a cover file that does not exist (404): the book counts as without a cover, is searched at once and stays in the 'no cover' count until it has one;
a story without any picture gets the cover of the volume it stands in."""
import time
import pytest
import stock_check, new_books
from test_f853_audiobook_cover import world, ebook, art, jpg, LIB, EB, A, E


def lose(W, iid): W['cov'].pop(iid)


def test_lost_ebook_cover_is_due_at_once(ebook):
    W = ebook; it = W['it']; W['cov']['e'] = jpg(art(1000, 1500)); W['add']('ok', 'Fine', jpg(art(800, 1200)), lib='ebooks'); W['add']('d', 'In the folder', None, lib='ebooks')
    W['ebooks'][-1]['media']['coverPath'] = '/data/ebooks/x/cover.jpg'; rows = [(EB, i) for i in W['ebooks']]; st = E._CVSTATE765; st.update({k: {'t': 1} for k in ('e', 'ok', 'd')})
    due = lambda s: s.update(cv=[0, 1])
    assert E.lost_covers1174(rows, st, on_gone=due) == [] and st['ok']['cf'] and 'cf' not in st['d'] and 'cv' not in st['e']      # the array is never asked
    lose(W, 'e'); assert E.lost_covers1174(rows, st, on_gone=due) == []                                                        # once a week
    st['e']['cf'] -= 8 * 86400; assert E.lost_covers1174(rows, st, on_gone=due) == ['e'] and E.cover_due765(st['e']) and st['e']['cg'] == 1
    assert E.no_cover1174('e', it['media']) and new_books.look(it)['cover'] is False and new_books.look(W['ebooks'][1])['cover'] is True
    assert E.cover_step742(EB, it, False, {}) is False and st['e']['cv'][1] == 1 and not E.cover_due765(st['e'])                # nothing found: once more tomorrow
    assert E.lost_covers1174(rows, st, on_gone=due) == [] and st['e']['cg'] and not E.cover_due765(st['e'])                       # still lost, not searched in every run
    st['e']['cv'] = [0, 1]; W['found'] = [jpg(art(1000, 1500, 3))]
    assert E.cover_step742(EB, it, False, {}) is True and W['cov']['e'] == W['found'][0] and 'cg' not in st['e'] and not E.no_cover1174('e', it['media'])
    assert E.lost_covers1174(rows, st, on_gone=due) == []


def test_other_answers_are_no_loss(ebook, monkeypatch):
    W = ebook; st = {'e': {'t': 1}}; rows = [(EB, W['it'])]; get = A.abs_session.get
    class Busy: status_code = 500; content = b''
    monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: Busy(), raising=False); assert E.lost_covers1174(rows, st) == [] and 'cg' not in st['e']
    def down(*a, **k): raise OSError('down')
    monkeypatch.setattr(A.abs_session, 'get', down, raising=False); st = {'e': {'t': 1}}; assert E.lost_covers1174(rows, st) == [] and st['e'] == {'t': 1}
    assert E.cover_step742(EB, W['it'], False, {}) is False and not W['posts']


def test_a_proxys_page_is_no_loss(ebook, monkeypatch):
    W = ebook; st = E._CVSTATE765; st['e'] = {'t': 1}
    class Page: status_code = 404; content = b'<html>404</html>'; headers = {'Content-Type': 'text/html; charset=utf-8'}
    monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: Page(), raising=False)
    assert E.lost_covers1174([(EB, W['it'])], st) == [] and 'cg' not in st['e'] and E.cover_step742(EB, W['it'], False, {}) is False and 'cg' not in st['e'] and not W['posts']


def test_all_files_gone_is_a_missing_folder(ebook):
    W = ebook; st, rows, due = {}, [], lambda s: s.update(cv=[0, 1])
    for k in range(30): W['add'](f'm{k}', f'Book {k}', None, lib='ebooks'); W['ebooks'][-1]['media']['coverPath'] = f'/metadata/items/m{k}/cover.jpg'; W['cov'].pop(f'm{k}', None); st[f'm{k}'] = {'t': 1}
    rows = [(EB, i) for i in W['ebooks'] if i['id'] in st]
    assert E.lost_covers1174(rows, st, on_gone=due) == [] and all(v == {'t': 1} for v in st.values())     # nothing marked, asked again in the next run
    assert len(E.lost_covers1174(rows[:4], st, on_gone=due)) == 4 and st['m0']['cg'] == 1


def test_time_is_limited(ebook, monkeypatch):
    W = ebook; monkeypatch.setattr(E, 'LOST_SECS1174', -1); st = {'e': {'t': 1}}; assert E.lost_covers1174([(EB, W['it'])], st) == [] and 'cf' not in st['e']
    monkeypatch.setattr(E, 'WAIT_SECS1174', -1); st['e']['cv'] = [int(time.time()), 1]; assert E.again1030([(EB, W['it'])], st) == 0 and 'cp' not in st['e']


def test_listed_lost_cover_takes_the_files_own(ebook, monkeypatch):
    W = ebook; lose(W, 'e'); own = jpg(art(800, 1200)); monkeypatch.setattr(E, '_file_cover763', lambda i: own); key = f'{EB}_e'
    monkeypatch.setattr(E, '_COVERLIST763', {'d': {key: {'code': 'BROKEN', 'why': 'no picture'}}, 'changed': False}); monkeypatch.setattr(E, 'review758', lambda *a, **k: None)
    assert E.cover_check763(EB, W['it'], False, {}) is True and W['cov']['e'] == own and not E._COVERLIST763['d'] and E._COVERLIST763['changed']


def test_entry_no_picture_is_answered_by_the_cover_step(ebook, monkeypatch):
    W = ebook; lose(W, 'e'); key = f'{EB}_e'; monkeypatch.setattr(E, 'review758', lambda *a, **k: None); W['found'] = [jpg(art(1000, 1500))]
    monkeypatch.setattr(E, '_COVERLIST763', {'d': {key: {'code': 'PLAIN', 'why': 'no cover at all'}}, 'changed': False})
    assert E.cover_step742(EB, W['it'], False, {}) is True and not E._COVERLIST763['d']


def test_lost_audiobook_cover(world):
    W = world; W['add']('a', 'Stalingrad', jpg(art(1000, 1000))); assert W['run']() == {} and W['state']()['a']['v'] == ''
    lose(W, 'a'); s = W['state'](); s['a']['ts'] = 1; __import__('json').dump(s, open(W['tmp'] / E.STATE853, 'w'))
    assert W['run']() == {'not found': 1} and E.no_cover1174('a', W['items'][0]['media'])
    W['age']('a', 8); good = W['shop']('audiobook', 'Stalingrad', art(1000, 1000, 1)); W['run'](); assert W['cov']['a'] == good and not E.no_cover1174('a', W['items'][0]['media'])
    assert W['run']() == {} and not W['posts']


def test_stock_check_counts_it(ebook):
    W = ebook; f = lambda: [x[1] for x in stock_check.check(A, E, [(EB, W['it'])], set()).get('cover_empty') or []]
    assert f() == []; E._CVSTATE765['e'] = {'cg': 1}; assert f() == ['e']


@pytest.fixture
def story(ebook):
    W = ebook; it = W['it']; it['media']['coverPath'] = None; W['cov'].pop('e'); it['media']['metadata'].update(title='The Library Policeman', seriesName='Four Past Midnight #3')
    W['add']('v', 'Four Past Midnight', jpg(art(1000, 1500, 4)), author='Robert Graves', lib='ebooks', seriesName='Four Past Midnight #1-4')
    W['vol'] = lambda: E.volumes1174([(EB, i) for i in W['ebooks']]); W['vol'](); return W


def test_the_volumes_picture(story):
    W = story; st = E._CVSTATE765; st['e'] = {'t': 1, 'cv': [int(time.time()), 1]}; rows = [(EB, W['it'])]
    E.again1030(rows, st); assert E.cover_due765(st['e'])                                       # it waited: once at once
    assert E.cover_step742(EB, W['it'], False, {}) is True and W['cov']['e'] == W['cov']['v'] and st['e']['cv'][2] == 'artwork'
    E.again1030(rows, st); assert not E.cover_due765(st['e'])
    st['e']['cv'][0] = 1; W['it']['media']['coverPath'] = '/metadata/items/e/cover.jpg'; W['found'] = [jpg(art(1000, 1500, 9))]
    assert E.cover_step742(EB, W['it'], False, {}) is True and W['cov']['e'] == W['found'][0]    # its own picture replaces it later


@pytest.mark.parametrize('case', ['one volume only', 'outside', 'author', 'language', 'two', 'small cover', 'has a cover'])
def test_no_volumes_picture(story, case):
    W = story; v = W['ebooks'][1]; m = v['media']['metadata']
    if case == 'one volume only': m['seriesName'] = 'Four Past Midnight #1'                       # 'Dune' #1 is no volume that holds 'Dune Messiah'
    if case == 'outside': m['seriesName'] = 'Four Past Midnight #4-6'
    if case == 'author': m['authorName'] = 'Someone Else'
    if case == 'language': m['language'] = 'German'
    if case == 'two': W['add']('w', 'Four Past Midnight II', jpg(art(1000, 1500, 5)), author='Robert Graves', lib='ebooks', seriesName='Four Past Midnight #1-3')
    if case == 'small cover': W['cov']['v'] = jpg(art(200, 300))
    if case == 'has a cover': W['it']['media']['coverPath'] = '/metadata/items/e/cover.jpg'; W['cov']['e'] = jpg(art(400, 600))
    W['vol'](); assert E.cover_step742(EB, W['it'], False, {}) is False and not W['posts']
