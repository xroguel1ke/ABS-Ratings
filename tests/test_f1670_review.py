"""Second review of F1670 - F1684: namesakes, pen names, the ends of the e-book's page, pictures ABS cannot load, the one-time reading by day, the cleaned shop texts."""
import json, os, re, sys, time
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()
os.environ['DATA_DIR'] = __import__('tempfile').mkdtemp()

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f773_authors import A, E, M, BIO, EB, LIB, Resp, author, env, hc, item  # noqa: E402,F401
from test_f1670_author_sources import S, WIKI_T, OTHER_T, L, ebooks, ebooks_night, person, ui, wiki  # noqa: E402,F401

DAY = 86400


def test_two_sources_name_two_pages(env):
    """'John Williams' of 'Stoner': the shop links a man from Kentucky, Hardcover another (empty) page."""
    go = lambda text, ids: env({LIB: [author('a1', 'Jane Doe')]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', asins=ids)])}, {'B000000001': ('Jane Doe', text, 'http://p/1.jpg'), 'B000000002': ('Jane Doe', '', '')}, {'Jane Doe': {'B000000001'}})
    st, s, _ = go(OTHER_T, ['B000000002']); assert not s.writes and 'different author pages' in json.loads(env.dir.joinpath(M.OPEN).read_text())['a1']['why']
    os.remove(env.dir / M.STATE); assert go('Jane Doe wrote The Red Fox and lives in Leeds with two dogs and a cat.', ['B000000002'])[0]['bio'] == 1   # it names our book
    os.remove(env.dir / M.STATE); assert go(OTHER_T, [])[0]['bio'] == 1


def test_one_common_word_is_no_answer_to_a_contradiction(env):
    b = 'Jane Doe, historian of the Victorian railways, chronicled engineers, bridges, tunnels, stations, signalmen, strikes and disasters throughout Yorkshire.'
    t = 'Jane Doe breeds horses on a Kentucky ranch, where her kindred have farmed tobacco since settlers arrived; she teaches yoga, pottery, swimming and archery.'
    go = lambda title: env({LIB: [author('a1', 'Jane Doe', description='x')]}, {LIB: [item('i1', title, 'Jane Doe')]}, {(LIB, 'i1'): (7, [hc(1, 'Jane Doe', bio=b)])}, {'B000000001': ('Jane Doe', t, 'http://p/1.jpg')}, {'Jane Doe': {'B000000001'}})[1]
    assert not go('Kindred').writes; os.remove(env.dir / M.STATE); assert go('A Kentucky Ranch').writes


def test_weak_page_waits_for_the_witness(wiki):
    """Only the shop's link and 'she writes' speak for the page; Wikidata has not answered: nothing is written, asked again the next day."""
    wiki.down = {'www.wikidata.org'}
    st, s, _ = wiki.run(None, {'B000000001': ('Jane Doe', OTHER_T, 'http://p/horse.jpg')}, {'Jane Doe': {'B000000001'}})
    assert not s.writes and json.loads(wiki.dir.joinpath(M.STATE).read_text())['a1']['again'] == 1


@pytest.mark.parametrize('text,co,ok', [('Ann Roe is a British novelist. She writes thrillers as Jane Doe.', [], True), ('Ann Roe is one of the authors behind the collective pseudonym Jane Doe.', [], False),
                                        ('Ann Roe and her husband write as Jane Doe.', [], False), ('Ann Roe is a British novelist.', [], False), ('', [], False), ('Ann Roe is a British novelist. She writes thrillers as Jane Doe.', ['Q8'], False)])
def test_pen_names(text, co, ok):
    """'Robert Galbraith' is Joanne Rowling; 'Erin Hunter', 'James S. A. Corey', 'Ilona Andrews' are several people, each with the name as an alias."""
    M.A, M.E = A, E; old = dict(S.YS.CACHE); c = {'wdw': {'Q1': {'a': ['Q9', *co]}}, 'wdp': {'Q9': {'q5': 1, 'n': ['Ann Roe', 'Jane Doe'], 'lab': ['Ann Roe'], 'ten': text, 'url': 'u', 'v': S.PV}, 'Q8': {'q5': 1, 'n': ['X Y'], 'lab': ['X Y']}}}
    try: S.YS.CACHE['k1'] = {'wd': [{'q': 'Q1', 'l': 1}]}; assert bool(S.person({'names': ['Jane Doe'], 'books': [{'key': 'k1'}]}, c)) is ok
    finally: S.YS.CACHE.clear(); S.YS.CACHE.update(old)


def test_pen_name_from_the_answers(wiki):
    """The labels are kept apart from the aliases."""
    wiki.run(); assert json.loads(wiki.dir.joinpath(M.CACHE).read_text())['wdp']['Q9']['lab'] == ['Jane Doe']


def test_end_of_the_about_page():
    M.A, M.E = A, E; n, t = ['Jane Doe'], 'Jane Doe is a novelist. She lives in Leeds.'
    for x in ('if you enjoyed', 'look out for', 'Read on for a preview', 'Lieblingssatz aus dem Buch:', 'What is your favourite word?', 'Praise for Jane Doe'): assert S.about(L('About the Author', t, x, 'CHASING EMBERS', 'Behind every myth there is a spark.'), n) == t, x
    assert S.about(L('About the Author', 'Jane Doe wrote the New YorkTimes bestseller TheRed Fox, TheBlue Whale and theGrey MazeRunner.'), n) == ''   # 'James Dashner': the file lost its spaces
    assert S.about(L('About the Author', 'Jane McDonald Doe writes LitRPG and has a YouTube channel for BuzzFeed.'), n)
    assert 'preview' not in M.clean_bio(t + ' Turn the page for a special preview of what will happen next.')


def test_group_pictures_by_name():
    f = lambda name: S.picture({'imageinfo': [{'url': 'u', 'mime': 'image/jpeg', 'extmetadata': {'LicenseShortName': {'value': 'CC0'}}}]}, name)
    assert f('Jane Doe 2010.jpg')['url'] and all('url' not in f(x) for x in ('Jane Doe (left) 2010.jpg', 'Firma Jane Doe.jpg', 'Jane Doe meets readers.jpg'))


def test_picture_abs_cannot_load_is_not_offered_every_day(wiki, monkeypatch):
    """ABS gets HTTP 400 for the address of Wikimedia: offered the next day once more, then after a month; the first refusal ends Wikimedia's pictures for the run."""
    monkeypatch.setattr(M, 'PHOTO_WAIT', 0); posts = []
    from test_f773_authors import Abs
    old = Abs.post; monkeypatch.setattr(Abs, 'post', lambda self, url, **k: posts.append(k['json']['url']) or Resp({}, 400) if url.endswith('/image') else old(self, url, **k))
    f = lambda n: json.loads(wiki.dir.joinpath(n).read_text())
    def back(days):
        c, s = f(M.CACHE), f(M.STATE)
        for e in c['noabs'].values(): e['t'] -= days * DAY
        s['a1']['t'] -= days * DAY; wiki.dir.joinpath(M.CACHE).write_text(json.dumps(c)); wiki.dir.joinpath(M.STATE).write_text(json.dumps(s))
    wiki.run(); assert len(posts) == 2 and f(M.STATE)['a1']['again'] == 1 and [e['n'] for e in f(M.CACHE)['noabs'].values()] == [1]
    back(1.1); M.run_task(A, [LIB]); assert len(posts) == 4 and [e['n'] for e in f(M.CACHE)['noabs'].values()] == [2]
    back(1.1); M.run_task(A, [LIB]); assert len(posts) == 4 and not f(M.STATE)['a1'].get('again') and M.kind(f(M.OPEN)['a1']['why'].split('photo: ')[-1]) == 'unusable'
    back(215); M.run_task(A, [LIB]); assert len(posts) == 6
    a = author('z', 'Ann Poe'); M.WM_STOP.add(1); n = len(posts); assert not M.write_author(LIB, a, 'author_image', M.WIKIMEDIA + 'y.jpg', 'x') and len(posts) == n and 'z' in M.FAILED
    M.WM_STOP.clear(); M.FAILED.clear()


def test_wikimedia_request_is_anonymous_and_stops(monkeypatch):
    import requests; asked = []; M.A, M.E = A, E
    monkeypatch.setattr(M, '_gap', lambda *a: None); monkeypatch.setattr(requests, 'get', lambda url, **k: asked.append(k['headers']['User-Agent']) or type('R', (), {'status_code': 429, 'content': b''})())
    try:
        c = {'img': {}}; assert M.fetch_image(M.WIKIMEDIA + 'a.jpg', c)['again'] and M.fetch_image(M.WIKIMEDIA + 'b.jpg', c)['again'] and len(asked) == 1 and not c['img']
        assert all('@' not in u and 'http' not in u for u in asked + [S.YS.UA])
    finally: M.WM_STOP.clear()


def test_reading_by_day_on_purpose(ebooks, monkeypatch):
    opened, files = ebooks; ebooks_night[0] = False; files.update({f'x{i}': ['<p>x</p>'] for i in range(9)}); ps = [{**person(f'x{i}'), 'names': [f'Jane Doe{i}']} for i in range(9)]
    monkeypatch.setattr(S, '_import_waits', lambda: False); cache = {}
    assert S.ebooks(ps, cache) == 9 and not opened
    monkeypatch.setattr(A, 'AUTHOR_EBOOKS_NOW', 4); assert S.ebooks(ps, cache, 60) == 5 and len(opened) == 4
    assert S.ebooks(ps, cache, 60) == 5 and len(opened) == 4                                                 # so many a DAY, also after a restart
    monkeypatch.setattr(A, 'AUTHOR_EBOOKS_NOW', 9); monkeypatch.setattr(A, 'AUTHOR_EBOOKS_UNTIL', '2020-01-01 02:00'); S.ebooks(ps, cache, 60); assert len(opened) == 4
    monkeypatch.setattr(A, 'AUTHOR_EBOOKS_UNTIL', '2999-01-01 02:00'); monkeypatch.setattr(S, '_import_waits', lambda: True); S.ebooks(ps, cache, 60); assert len(opened) == 4
    monkeypatch.setattr(S, '_import_waits', lambda: False); assert S.ebooks(ps, cache, 60) == 0 and len(opened) == 9 and len(set(opened)) == 9


def test_import_waits(monkeypatch):
    M.A = A; at = S._import_waits.__defaults__[0]; new = [0]; monkeypatch.setattr(A, 'LIBRARY_IDS', ['l']); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [])
    monkeypatch.setattr(A, 'abs_session', type('X', (), {'get': staticmethod(lambda u, **k: Resp({'results': [{'addedAt': new[0]}]}))}))
    at[:] = [0, False]; assert not S._import_waits(); new[0] = (A.PROC_START + 60) * 1000; assert not S._import_waits(); at[0] = 0; assert S._import_waits(); at[:] = [0, False]


def test_run_setting_for_the_reading_by_day(monkeypatch):
    from test_behaviour_r134 import _runner_env
    on = {'AUTHORS_NOW': True, 'AUTHOR_EBOOKS_NOW': 1500, 'AUTHOR_EBOOKS_UNTIL': '2026-12-27 02:00'}; f = lambda rs, kind='full', **k: _runner_env(monkeypatch, 14, kind, run_settings=rs, **{'only': (), **k})
    e = f(on, pending_key='x'); assert (e['AUTHORS_NOW'], e['AUTHOR_EBOOKS_NOW'], e['AUTHOR_EBOOKS_UNTIL']) == ('true', '1500', '2026-12-27 02:00')
    for rs in ({**on, 'AUTHORS_NOW': False}, {**on, 'AUTHOR_EBOOKS_NOW': 'x'}, {**on, 'AUTHOR_EBOOKS_NOW': 0}, {**on, 'AUTHOR_EBOOKS_UNTIL': 'Sunday'}, {'AUTHORS_NOW': True}, None): assert 'AUTHOR_EBOOKS_NOW' not in f(rs)
    assert all('AUTHOR_EBOOKS_NOW' not in f(on, **k) for k in ({'trigger': 'schedule'}, {'trigger': 'quick'}, {'only': ('L_kd',)}))


def test_cleaned_texts_lose_nothing_of_substance():
    M.A, M.E = A, E
    f = lambda t, n='Jane Doe': M.shop_text({'name': n, 'asin': 'B1', 'description': t}, {'aud': {'B1|us': {'description': t}}})
    base = 'Jane Doe is the author of many books. She was born in London and studied history at Leeds. '
    assert f(base + 'Visit her at www.x.com. Jane lives in Memphis, Tennessee').endswith('Jane lives in Memphis, Tennessee.')                                     # only the full stop is missing
    assert 'Goodreads Choice' in f(base + 'She was a finalist for the Goodreads Choice Award. Follow her on Twitter.') and 'newsletter of' in f(base + 'She wrote for venues from the newsletter of a sausage company to Escape Pod. Follow her on Twitter.')
    assert f(base + 'Subscribe to the free podcast at Jane is a co-founder of Empty Set and writes scripts.') == base + 'Jane is a co-founder of Empty Set and writes scripts.'   # only the advert goes
    assert f(base + 'Her internet home is www.x.com and she tweets from. Check out www.x.com for more!') == base.strip()                                        # no 'and she tweets from.' left behind
    assert f('Jane Doe ( Ann Roe) &amp; friends write books. She was born in Leeds, , and lives there.') == 'Jane Doe (Ann Roe) & friends write books. She was born in Leeds, and lives there.'
    base += 'Since then she has worked as a teacher and as a gardener. '
    assert f(base + 'Photo by Ann Lens (Jane Doe signing. Cropped prior to upload.) [CC BY-SA ( via Wikimedia Commons.') == base.strip()


def test_a_bounded_number_of_cleaned_texts_a_run(env, monkeypatch):
    monkeypatch.setattr(M, 'TIDY', 2); raw = 'Jane Doe plays D&amp;D and is the author of many books. She was born in London. Follow her on Twitter.'   # F1880: '&amp;' alone is ABS' own spelling
    st, s, _ = env({LIB: [author(f'a{i}', 'Jane Doe', description=raw, imagePath='p', asin='B000000001') for i in range(3)]}, {LIB: []}, None, {'B000000001': ('Jane Doe', raw, '')}, {'Jane Doe': {'B000000001'}})
    assert len(s.writes) == 2; M.run_task(A, [LIB]); assert len(s.writes) == 3


def test_beginning_with_his():
    assert M.named_start('Her first novel came out in 2008.', 'Jane Doe') == 'Jane Doe’s first novel came out in 2008.' and M.named_start('His first novel came out.', 'Dan Simmons') == 'Dan Simmons’ first novel came out.'


def test_problem_list_still_opens(ui):
    """The overview's list of books without ratings opens when it is filtered: the attribute 'open', not a class of that name."""
    _, c, _, _, _ = ui; assert re.search(r'<details id="problems" class="fold" open>', c.get('/?q=x').get_data(as_text=True)) and '<details id="problems" class="fold">' in c.get('/').get_data(as_text=True)


def test_old_settings_without_the_new_key(tmp_path, monkeypatch):
    from webui import core
    monkeypatch.setattr(core, 'SETTINGS_FILE', str(tmp_path / 's.json')); (tmp_path / 's.json').write_text(json.dumps({'ABS_URL': 'x', 'secret_key': 'k'})); assert core.load_settings()['AUTHOR_META'] is True
