"""F2560 - F2567 (2026-12-26, the first run with F2360 - F2370, four of 28 new covers were wrong): a film poster out of the e-book file, an audio cassette's cover in place of the volume's, a large cover replaced by a small one a second later,
a strip that was still there after the write."""
import json, os, sys, time
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import ImageDraw
import abs_ratings as A
import ebook_meta as E
from test_f1180_cover_text import CT, clean, book, rows, picture  # noqa: F401
from test_f1120_review_corrections import cov, IT  # noqa: F401
from test_f896_side_bars import jpg  # noqa: F401
from test_f2370_covers import ent, listed, np_, strip  # noqa: F401


def says(data, *lines): CT.store()['x'][CT.md5(data)] = {'x': rows(*lines), 'g': CT.SHAPES}; return data


@pytest.fixture
def king(listed, monkeypatch):
    f_ = E.full; monkeypatch.setattr(E, 'full', lambda i: {**(f := f_(i)), 'media': {**f['media'], 'metadata': {'title': 'Graveyard Shift', 'authors': [{'name': 'Stephen King'}], 'language': 'English'}}})
    monkeypatch.setattr(CT, 'gate', lambda em, hid, bad, **k: bad); return listed


# ---- F2560
def test_a_small_picture_of_the_file_needs_title_and_author(king, monkeypatch):
    king['now'] = jpg(picture(1, (1000, 1500))); poster = says(jpg(picture(9, (279, 402))), ('YIRIGS', 40, 60), ('GRAVEYARD SHIFT', 200, 40)); monkeypatch.setattr(E, '_file_cover763', lambda i: poster)
    ent(king, 'AUDIO'); assert not E.cover_check763('l', IT(), False, {}) and not king['calls']
    CT.store()['x'][CT.md5(poster)]['x'] = rows(('STEPHEN KING', 40, 60), ('GRAVEYARD SHIFT', 200, 40)); ent(king, 'AUDIO')
    assert E.cover_check763('l', IT(), False, {}) is True and king['calls'] == [('SET', poster)]  # the owner: rather a small cover of the book than the audiobook's
    large = says(jpg(picture(9, (600, 900))), ('YIRIGS', 40, 60), ('GRAVEYARD SHIFT', 200, 40)); assert not E.unsigned2560(large, E.full('i')['media']['metadata'])


def test_a_logo_and_a_page_of_text_are_no_cover(monkeypatch):
    """'Clear and Present Danger': Word's logo stood in the file, 540 x 657; 'Sojourn': its first page."""
    from PIL import Image; monkeypatch.setattr(CT, 'able', lambda *a: True)   # also where the reader is not installed (GitHub)
    m = {'title': 'Sojourn', 'authors': [{'name': 'R. A. Salvatore'}]}; page = lambda n, c: jpg(Image.new('RGB', (600, 800 + n), c)); f = lambda d, *l: E.unsigned2560(says(d, *l), m)
    assert f(page(1, (255, 255, 255)), ('Microsoft', 30, 40), ('Word', 600, 60)) and not f(page(2, (255, 255, 255)), ('SOJOURN', 100, 80)) and not f(page(3, (10, 20, 90)), ('SALVATORE', 100, 80))
    text = [('SOJOURN', 100, 40), ('SALVATORE', 150, 30)] + [(f'line {n} of the prelude', 200 + 20 * n, 12) for n in range(14)]
    assert f(page(4, (255, 255, 255)), *text) and not f(page(5, (10, 20, 90)), *text) and not f(jpg(picture(5, (600, 900))))  # nothing at all is read on it: as before


def test_the_poster_is_on_the_list():
    p = [e for e in json.load(open(os.path.join(os.path.dirname(CT.__file__), CT.REFUSED), encoding='utf-8'))['refused'] if e.get('b') == CT.scope('Graveyard Shift', ['Stephen King'], 'english')]
    assert any(e['c'] == 'WRONG' and e['h'] == 402 for e in p)


# ---- F2561
@pytest.mark.parametrize('line', ['READEYKENMOWARD', 'READ BY KEN HOWARD', 'Read8yKenHoward'])
def test_read_by_in_small_print(line): assert CT.judge(rows(('KING', 40, 90), ('THE LIBRARY', 200, 80), ('POLICEMAN', 300, 80), (line, 440, 30)), book('The Library Policeman', 'Stephen King'))[0] == 'audio'


@pytest.mark.parametrize('line', ['READY PLAYER ONE', 'READ MY LIPS', 'BREADBYMARK', 'READ EVERY DAY'])
def test_no_reader(line): assert CT.judge(rows(('KING', 40, 90), ('THE LIBRARY', 200, 80), ('POLICEMAN', 300, 80), (line, 440, 30)), book('The Library Policeman', 'Stephen King')) is None


# ---- F2562
@pytest.fixture
def before(king, tmp_path, monkeypatch):
    def go(old, code, source='ebook_cover742', ts='2026-12-19T00:00:00+00:00'):
        p = tmp_path / 'cover_backup'; p.mkdir(exist_ok=True); (p / 'i_r0.jpg').write_bytes(old); king['jl']['l_i'] = {'source': source, 'old': str(p / 'i_r0.jpg'), 'new': '(file)', 'ts': ts}; king['calls'].clear(); ent(king, code); return E.cover_check763('l', IT(), False, {})
    king['now'] = says(jpg(picture(1, (292, 475))), ('X', 1, 9)); king['go'] = go; return king


def test_the_picture_before_comes_back(before):
    vol = says(jpg(picture(5, (325, 500))), ('Four Past Midnight', 200, 60)); assert before['go'](vol, 'AUDIO') is True and before['calls'] == [('SET', vol)] and not E._COVERLIST763['d']
    said = says(jpg(picture(6, (1000, 1500))), ('GRAVEYARD SHIFT', 200, 60), ('READ BY JOHN GLOVER', 900, 40)); assert before['go'](said, 'WRONG') is True and before['calls'] == [('SET', said)]


def test_never_a_picture_that_is_no_better(before):
    said = says(jpg(picture(6, (1000, 1500))), ('GRAVEYARD SHIFT', 200, 60), ('READ BY JOHN GLOVER', 900, 40)); good = says(jpg(picture(5, (325, 500))), ('GRAVEYARD SHIFT', 200, 60))
    assert not before['go'](said, 'AUDIO') and not before['calls']  # one as bad as the other: no taking turns
    assert not before['go'](good, 'AUDIO', source='review') and not before['go'](good, 'AUDIO', ts='2026-12-21T00:00:00+00:00') and not before['go'](good, 'STRIP')  # you set it; it was written after the complaint; the cover is right
    assert not before['go'](jpg(picture(5, (200, 300))), 'AUDIO') and not before['go'](before['now'], 'AUDIO') and not before['calls']


def test_the_cover_of_the_volume_is_no_artwork(cov, monkeypatch):
    vol = jpg(picture(5, (325, 500))); cov['now'] = vol; monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: type('R', (), {'status_code': 200, 'content': vol, 'headers': {}})()); got = []
    monkeypatch.setattr(E, 'volume_of1174', lambda l, i: {'id': 'v'}); monkeypatch.setattr(E, 'better1697', lambda em, hid, bad, c, src, **k: got.append(k) or (None, '')); E._COVERLIST763['d'] = {}
    E._CVSTATE765['i'] = {'cv': [1, 1, 'artwork', 0]}; E.cover_step742('l', IT(), False, {}); assert got == [{'worse': False, 'art': None}] and not cov['calls']
    art = jpg(picture(6, (1000, 1500))); assert not E.volume2562('l', IT(), art) and E.volume2562('l', IT(), vol); cov['now'] = art; assert E.volume2562('l', IT(), art)
    monkeypatch.setattr(E, 'volume_of1174', lambda l, i: None); assert not E.volume2562('l', IT(), art)


# ---- F2563
def test_a_small_find_asks_the_further_sources(cov, monkeypatch):
    small, big = jpg(picture(5, (288, 500))), jpg(picture(5, (1500, 2339))); cov['new'] = small; E._COVERLIST763['d'] = {}; monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(E, 'more_covers1697', lambda em, hid, bad, known=None, **k: (big, 'print') if known == small else (None, ''))
    assert E.cover_step742('l', IT(None), False, {}) is True and cov['calls'] == [('SET', big)]
    cov['calls'].clear(); E._CVSTATE765.clear(); E._SET2564.clear(); monkeypatch.setattr(CT, 'further', lambda *a: False); assert E.cover_step742('l', IT(None), False, {}) is True and cov['calls'] == [('SET', small)]  # the day's share is used up


def test_what_was_just_set_small_goes_first(cov, monkeypatch):
    now = time.time(); s = {'a': {'cv': [1, 1], 'ch': 400}, 'b': {'cv': [now - 60, 1], 'ch': 500}, 'c': {'cv': [now - 60, 1], 'ch': 480, 'cx': [0, 1, 0, E.SMALL2563]}}; went = []; E._COVERLIST763['d'] = {}; monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(A.BR, 'room', lambda *a: True)
    monkeypatch.setattr(E, 'cover_step742', lambda l, i, *a, **k: went.append(i['id'])); E.small_covers2362([('l', {**IT('/metadata/x/cover.jpg'), 'id': i}) for i in s], s, False, {}); assert went == ['b', 'a', 'c']


# ---- F2564
def test_what_this_run_has_set_is_no_missing_cover(cov, monkeypatch):
    big = jpg(picture(5, (776, 1000))); small = jpg(picture(6, (334, 500))); cov['now'] = big; cov['new'] = small; E._COVERLIST763['d'] = {}; monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: type('R', (), {'status_code': 200, 'content': big, 'headers': {}})())
    monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(E, 'more_covers1697', lambda *a, **k: (None, '')); E._SET2564['i'] = 'r1'
    assert not E.cover_step742('l', IT(None), False, {}) and not cov['calls']
    cov['new'] = jpg(picture(6, (900, 1400))); E._CVSTATE765.clear(); assert E.cover_step742('l', IT(None), False, {}) is True and cov['calls'] == [('SET', cov['new'])]  # 'squat': a right one of about its size is welcome
    cov['calls'].clear(); E._CVSTATE765.clear(); E._SET2564['i'] = 'r0'; cov['new'] = small; assert E.cover_step742('l', IT(None), False, {}) is True  # an earlier run: the listing knows


def test_the_write_is_noted(monkeypatch, tmp_path):
    ok = type('R', (), {'status_code': 200, 'content': b'x', 'json': lambda s: {'success': True}})(); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'brake922', lambda *a: False)
    monkeypatch.setattr(A.abs_session, 'post', lambda *a, **k: ok); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: None); E._SET2564.clear(); assert E.set_cover_bytes750('q', 'l_q', 't', jpg(picture(3, (600, 900))), 'ebook_cover763', False) and E._SET2564 == {'q': A.RUN_ID}


# ---- F2565
def test_a_right_cover_taken_off_by_mistake(king, tmp_path):
    right = says(jpg(picture(5, (650, 975))), ('STEPHEN KING', 800, 40)); p = tmp_path / 'was.jpg'; p.write_bytes(right); king['path'] = None
    go = lambda why='Terry Pratchett - The Fifth Elephant', **k: (king['calls'].clear(), E._COVERLIST763.update(d={'l_i': {'code': 'WRONG', 'why': why, 'was': str(p), **k}}), E._CVSTATE765.clear(), E.cover_check763('l', IT(None), False, {}))[-1]
    assert go() is True and king['calls'] == [('SET', right)]
    king['new'] = jpg(picture(7, (334, 500))); assert go() is True and king['calls'] == [('SET', right)]  # what is found is smaller
    king['new'] = jpg(picture(7, (1733, 2600))); assert go() is True and king['calls'] == [('SET', king['new'])]
    king['new'] = right; assert not go(why='Stephen King - Night Shift') and not go(by='F1180') and not king['calls']  # another book of ours; the tool has read it itself: it stays away
    says(right, ('TERRY PRATCHETT', 800, 40)); assert not go()
    says(right, ('STEPHEN KING', 800, 40), ('TERRY PRATCHETT', 900, 40)); assert not go()
    says(right, ('STEPHEN KING', 800, 40))
    for why in ("the cover of The Dragonlover's Guide to Pern", 'The Third Chimpanzee For Young People (adapted young readers edition)', 'cover of So You Want to Live the Slow Life? volume 1 (large 1), same as #1453', 'wrong volume'): assert not go(why=why) and not king['calls'], why


# ---- F2566
def test_the_strip_must_be_gone(listed, monkeypatch):
    listed['now'] = jpg(picture(4, (1000, 1500))); listed['new'] = jpg(picture(4, (1001, 1501))); monkeypatch.setattr(E, 'look_alike776', lambda a, b: True)
    monkeypatch.setattr(CT, 'strip2366', lambda im, seen=False: (0, 0, 950, im.height) if seen and im.width >= 1000 else None); monkeypatch.setitem(CT.CUT2366, 'STRIP', CT.strip2366)  # only the search for a strip somebody has seen finds it
    ent(listed, 'STRIP'); assert E.cover_check763('l', IT(), False, {}) is True and E.image_size742(listed['calls'][0][1]) == (950, 1500)
    listed['calls'].clear(); listed['new'] = jpg(picture(4, (980, 1530))); ent(listed, 'STRIP'); assert E.cover_check763('l', IT(), False, {}) is True and listed['calls'] == [('SET', listed['new'])]


# ---- F2568
def test_the_journal_knows_the_covers(tmp_path, monkeypatch):
    f = tmp_path / 'changes.jsonl'; line = lambda k, src, ts, **e: json.dumps({'run': 'r0', 'ts': ts, 'item': k, 'key': k, 'field': 'cover', 'old': 'x', 'new': 'y', 'source': src, **e}) + '\n'
    f.write_text(line('a', 'ebook_cover742', '2026-12-20T00:00:00+00:00') + line('a', 'manual', '2026-12-21T00:00:00+00:00') + line('b', 'ebook_cover763', '2026-12-20T00:00:00+00:00') + line('b', 'undo', '2026-12-21T00:00:00+00:00') + line('c', 'ebook_cover763', '2026-12-20T00:00:00+00:00', dry_run=True))
    monkeypatch.setattr(A, 'CHANGES_FILE', str(f)); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, '_JOURNAL_LAST', {}); monkeypatch.setattr(A, '_UNDONE_VAL', {})
    assert A.journal_last('a', 'cover')['source'] == 'manual' and A.journal_last('b', 'cover') is None and A.journal_last('c', 'cover') is None
    monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setitem(A._JOURNAL_LAST, ('d', 'cover'), {'source': 'ebook_cover763', 'new': '(file)', 'ts': '2026-12-21T22:27:47+00:00'})
    assert E.cover_done1121('d', {'code': 'WRONG', 'why': 'Terry Pratchett - The Fifth Elephant'})  # 'The Books of Earthsea': the complaint was answered, and the right cover was taken off all the same


# ---- F2569
def test_drawn_letters_read_twice_differently():
    r = lambda *l: {'x': [[t, c, 100, 100 * n, 40] for n, (t, c) in enumerate(l)], 'g': CT.SHAPES}; small = r(('TueBoos', 78), ('ARTHSEA', 97), ('URSULAK.LEGUIN', 99), ('ILLUSTRATEDBYCHARLESVESS', 98))
    assert CT.same_words2569(r(('THeBos', 77), ('ARTHSEA', 98), ('URSULA K. LE GUIN', 92), ('ILlUSTRATED BY CHARLES VESS', 89)), small)
    assert not CT.same_words2569(r(('VALIANT', 98), ('JACK CAMPBELL', 99)), r(('FEARLESS', 98), ('JACK CAMPBELL', 99))) and not CT.same_words2569(r(("DRAGON'S BLOOD", 97), ('ANN EXAMPLE', 99)), r(("DRAGON'S BLADE", 97), ('ANN EXAMPLE', 99)))
    assert not CT.same_words2569(r(('EARTHSEA', 97)), r(('EARTHSEA', 97))) and not CT.same_words2569(None, small)
    m = {'title': 'The Books of Earthsea', 'authors': [{'name': 'Ursula K. Le Guin'}], 'language': 'English'}; a, c = b'large', b'small'; CT.store()['x'].update({CT.md5(a): r(('THeBos', 77), ('ARTHSEA', 98), ('URSULA K. LE GUIN', 92)), CT.md5(c): r(('TueBoos', 78), ('ARTHSEA', 97), ('URSULAK.LEGUIN', 99))})
    assert not CT.sibling2362(a, c, m)


def test_a_better_search_looks_once_more(cov, monkeypatch):
    now = int(time.time()); assert E.waits2563([now + 9, 1, 0, E.SMALL2563]) and not E.waits2563([now + 9, 1, 0]) and E.waits2563([now + 9, 0, 0]) and not E.waits2563([now - 9, 1, 0, E.SMALL2563]) and not E.waits2563(None)
    s = {'a': {'cv': [now, 1], 'ch': 400}}; E._COVERLIST763['d'] = {}; monkeypatch.setattr(CT, 'able', lambda: True); monkeypatch.setattr(A.BR, 'room', lambda *a: True); n = []; monkeypatch.setattr(E, 'cover_step742', lambda *a, **k: n.append(1))
    go = lambda: E.small_covers2362([('l', {**IT('/metadata/x/cover.jpg'), 'id': 'a'})], s, False, {}); s['a']['cx'] = [now + 9, 2, 0]; go(); go(); assert n == [1]  # not in every run
    E._CVSTATE765 = {'q': {'cx': [0, 1, 0]}}; assert E.asked2362('q', True, False) is False and E._CVSTATE765['q']['cx'][1:] == [2, 0, E.SMALL2563]
    E.again2274('z', jpg(picture(5, (334, 500)))); assert E._CVSTATE765['z']['ch'] == 500 and E._CVSTATE765['z']['cv'][1] == 1


def test_stage_plays_look_inside_and_films():
    b = book('La Belle Sauvage', 'Philip Pullman'); x = rows(("PHILIP PULLMAN'S", 20, 40), ('LA BELLE SAUVAGE', 200, 60), ('ADAPTED BY BRYONY LAVERY', 300, 20))
    assert CT.judge(x, b) == ('adaptation', 'adaptedby') and CT.judge(x, {**b, 'audio': True}) is None and CT.judge(x, {**b, 'sub': 'Adapted by Bryony Lavery'}) is None
    b = book('One Second After', 'William R. Forstchen'); x = rows(('William R. FORSTCHEN', 100, 90), ('ONE SECOND AFTER', 500, 140)); assert CT.judge(x, b) is None and CT.judge(x + rows(('Copyrighted Material', 976, 28)), b)[0] == 'cut'
    film, plain = says(b'film', ('SHANTARAM', 300, 90), ('STREAM ON', 500, 20), ('TV+', 530, 30)), says(b'plain', ('SHANTARAM', 300, 90)); assert CT.tie_in2362(film, plain) and not CT.tie_in2362(plain, film)


def test_a_polish_edition_is_no_english_cover():
    b = book('Shantaram', 'Gregory David Roberts'); x = rows(('SHANTARAM', 462, 59), ('GREGORY DAVID ROBERTS', 522, 28)); assert CT.judge(x, b) is None and CT.judge(x + rows(('SWIATOWY BESTSELLER', 73, 32)), b)[0] == 'foreign'


# ---- second review
def test_what_somebody_complained_about_does_not_come_back(before, monkeypatch):
    good = says(jpg(picture(5, (325, 500))), ('GRAVEYARD SHIFT', 200, 60)); j = E.A.journal_last
    monkeypatch.setattr(E.A, 'journal_last', lambda k, f: {**(j(k, f) or {}), 'bad': 'WRONG'}); assert not before['go'](good, 'AUDIO') and not before['calls']


@pytest.mark.parametrize('down', ['hardcover', 'apple', 'amazon', 'mute'])
def test_the_picture_before_waits_for_every_source(before, monkeypatch, down):
    good = says(jpg(picture(5, (325, 500))), ('GRAVEYARD SHIFT', 200, 60)); b_ = E.best_cover765
    def best(*a, **k):
        if down == 'mute': E._MUTE2362['n'] += 1
        else: monkeypatch.setitem(*{'hardcover': (E._HCF760, 'failed', True), 'apple': (E._APPLE750, 'stopped', True), 'amazon': (E._AMZ765, 'stopped', True)}[down])
        return b_(*a, **k)
    monkeypatch.setattr(E, 'best_cover765', best); assert not before['go'](good, 'AUDIO') and not before['calls'] and E._COVERLIST763['d']


def test_nothing_small_and_nothing_off_while_a_source_is_silent(king, monkeypatch):
    """All sources down: a wrong cover was taken off, and the file's 475 px took the place of a photo of 2000. When all have answered, or the third day in a row, as before; the right book's small cover still beats another book's at once."""
    king['now'] = says(jpg(picture(1, (1000, 1500))), ('X', 1, 9)); small = says(jpg(picture(9, (292, 475))), ('STEPHEN KING', 40, 60), ('GRAVEYARD SHIFT', 200, 40)); b_ = E.best_cover765; mute = [1]; own = [small]
    def best(*a, **k): E._MUTE2362['n'] += mute[0]; return b_(*a, **k)
    monkeypatch.setattr(E, 'best_cover765', best); monkeypatch.setattr(E, '_file_cover763', lambda i: own[0]); monkeypatch.setattr(CT, 'confirmed', lambda *a: True); go = lambda code: (king['calls'].clear(), ent(king, code), E.cover_check763('l', IT(), False, {}), list(king['calls']))[3]
    assert go('PHOTO') == [] and go('PHOTO') == [] and go('PHOTO') == [('SET', small)]
    E._CVSTATE765.clear(); mute[0] = 0; assert go('PHOTO') == [('SET', small)]; mute[0] = 1; assert go('WRONG') == [('SET', small)]
    own[0] = None; E._CVSTATE765.clear(); assert go('WRONG') == [] and go('WRONG') == [] and go('WRONG')[0] == 'DELETE'
    E._CVSTATE765.clear(); mute[0] = 0; assert go('WRONG')[0] == 'DELETE'


def test_a_cover_you_chose_stays(king, monkeypatch):
    king['now'] = says(jpg(picture(1, (292, 475))), ('X', 1, 9)); king['new'] = jpg(picture(7, (1733, 2600)))
    def go(code, src, ts='2026-12-25T00:00:00+00:00', new=False, **k): king['jl']['l_i'] = {'source': src, 'old': '', 'new': 'u', 'ts': ts}; king['calls'].clear(); E._CVSTATE765.clear(); E._COVERLIST763.update(d={'l_i': {'code': code, 'why': 'x', **k}} if code else {}); return E.cover_check763('l', IT(), False, {}, new)
    for src in ('manual', 'applied:20261110', 'review', 'book_page'):
        for code in ('WRONG', 'AUDIO', 'STRIP', 'GREY'): assert go(code, src) is None and not king['calls'] and not E._COVERLIST763['d']
        assert go('', src, new=True) is None and not king['calls']
    assert go('WRONG', 'manual', ts='2026-12-20T00:00:00+00:00') is None
    king['jl']['l_i'] = {'source': 'manual', 'new': 'u', 'ts': '2026-12-20T00:00:00+00:00'}; E._COVERLIST763.update(d={'l_i': {'code': 'WRONG', 'why': 'x', 'ts': '2026-12-21T00:00:00+00:00'}}); assert E.cover_check763('l', IT(), False, {}) is True and king['calls']  # you complained about your own choice later
    assert go('WRONG', 'ebook_cover742') is True


def test_no_step_takes_your_cover_away(cov, monkeypatch):
    E._COVERLIST763['d'] = {}; cov['new'] = jpg(picture(5, (1500, 2339)))
    for size in ((776, 1000), (300, 300), (290, 400)):
        d = jpg(picture(6, size)); monkeypatch.setattr(A.abs_session, 'get', lambda *a, **k: type('R', (), {'status_code': 200, 'content': d, 'headers': {}})())
        monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': 'manual', 'new': 'u'} if f == 'cover' else None); E._CVSTATE765.clear(); assert not E.cover_step742('l', IT(), False, {}) and not cov['calls'], size


def test_a_moved_picture_is_still_yours(tmp_path, monkeypatch):
    f = tmp_path / 'changes.jsonl'; line = lambda src, ts, **e: json.dumps({'run': 'r0', 'ts': ts, 'item': 'a', 'key': 'a', 'field': 'cover', 'old': 'x', 'new': 'y', 'source': src, **e}) + '\n'
    f.write_text(line('manual', '2026-12-20T00:00:00+00:00') + line('cover_to_metadata', '2026-12-21T00:00:00+00:00', cover_move=True)); monkeypatch.setattr(A, 'CHANGES_FILE', str(f)); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, '_JOURNAL_LAST', {}); monkeypatch.setattr(A, '_UNDONE_VAL', {})
    assert A.journal_last('a', 'cover')['source'] == 'manual'


def test_the_complaint_is_kept_in_the_journal(monkeypatch, tmp_path):
    ok = type('R', (), {'status_code': 200, 'content': b'x', 'json': lambda s: {'success': True}})(); got = []; monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'brake922', lambda *a: False)
    monkeypatch.setattr(A.abs_session, 'post', lambda *a, **k: ok); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: got.append(k)); E._BAD2562['q'] = 'WRONG'; d = jpg(picture(3, (600, 900)))
    E.set_cover_bytes750('q', 'l_q', 't', d, 'ebook_cover763', False); E._BAD2562.clear(); E.set_cover_bytes750('q', 'l_q', 't', d, 'ebook_cover763', False); assert got == [{'extra': {'bad': 'WRONG'}}, {}]
