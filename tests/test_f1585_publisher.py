"""F1585: the audiobook's publisher is the one Audible names for its own verified recording, not the one of the file's tags or of the listing it had before."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import test_behaviour_r116 as T
import abs_ratings as A, audio_rules as R, main_fields as MF
from test_f1570_audio_rules import w, book  # noqa: F401 (fixture)

res = lambda pub, asin='B0', status='ok': {'status': status, 'asin': asin, 'compare': {'Verlag': ['', pub, '']}}
def many(pub, n=3): return {f'L_x{j}': res(pub, f'X{j}') for j in range(n)}


@pytest.fixture(autouse=True)
def alone(monkeypatch): monkeypatch.setattr(A, 'spell_map790', lambda: {}); monkeypatch.setattr(A, 'RESULTS', {}); monkeypatch.setattr(A, 'journal_last', lambda k, f: None)


def pub(cur, theirs, authors=('Jane Doe',), others=None, **k):
    A.RESULTS.clear(); A.RESULTS.update(others or {}); return MF.audible_publisher1585(A, 'L_a', cur, theirs, authors, **k)


# ---------------------------------------------------------------- which name is better
@pytest.mark.parametrize('cur, theirs', [('Doss About Publishing', 'QUEST from W. F. Howes Ltd'), ('Gollancz', 'Macmillan Audio'), ('Orbit', 'Tantor Audio'), ('HarperCollins', 'Random House Audio'), ('Hayabusa', 'Hörbuch Hamburg'),
                                         ('Books on Tape', 'Listening Library'), ('Penguin Audio', 'Random House Audio'), ('Wizards of the Coast', 'Audible Studios'), ('Simon & Schuster', 'Simon & Schuster Audio')])
def test_audibles_house(cur, theirs): assert pub(cur, theirs) == theirs and pub(theirs, theirs) == ''


@pytest.mark.parametrize('cur, theirs', [('Tantor Audio', 'Tantor Media'), ('Tantor Media', 'Tantor Audio'), ('Random House Audio, Deutschland', 'Random House Audio'), ('Audible Gmbh', 'Audible Studios'), ('OSTERWOLDaudio', 'Hörbuch Hamburg'),
                                         ('OSTERWOLDaudio', 'HörbucHHamburg HHV GmbH'), ('Seven Seas Entertainment', 'Seven Seas Entertainment, Seven Seas Siren'), ('Royal Guard Publishing LLC and Timeless Wind Publishing LLC', 'Timeless Wind Publishing'),
                                         ('HarperAudio', 'Harper'), ('Macmillan Audio', 'Macmillan Young Listeners'), ('argon', 'Argon Verlag'), ('Penguin Audio', 'Penguin'), ('Harper Voyager', 'HarperVoyager')])
def test_the_same_house_under_another_label_stays(cur, theirs): assert pub(cur, theirs, others=many(theirs, 9)) == ''


def test_what_is_no_better_publisher():
    assert pub('Mountaindale Press', 'J.L.Mullins', ['J.L. Mullins'], many('J.L.Mullins', 9)) == '' and pub('Michael Chatfield', 'MC Publications Inc.', ['Michael Chatfield']) == 'MC Publications Inc.'
    assert pub('Recorded Books', 'Audible Studios', others=many('Audible Studios', 9)) == '' and pub('Podium Audio', 'Audible Originals') == ''  # an import of another audio house
    for x in ('ZZZ – Series Advisor Placeholder', 'Independently Published', 'Oakhill Publishing (CD)', '', None): assert pub('Gollancz', x) == ''
    assert pub('', 'Macmillan Audio') == ''  # the empty field has its own steps


@pytest.mark.parametrize('cur, theirs', [('Tantor Audio', 'Gollancz'), ('Random House Audio', 'Little, Brown Book Group'), ('Brilliance Audio', 'HarperCollins'), ('Random House Audio', 'Harper Voyager'), ('Penguin Audio', 'Disney Hyperion'),
                                         ('Penguin Audio', 'Transworld Digital'), ('Hachette Audio', 'Orbit'), ('Simon & Schuster Audio', 'Viper'), ('HarperAudio', 'William Morrow Paperbacks'), ('Recorded Books', 'Orbit'), ('Podium', 'Tor'),
                                         ('Argon Verlag', 'S. Fischer'), ('Orion Publishing Group', 'DAW'), ('Gollancz', 'Orbit'), ('RHCP Digital', 'Clarion Books'), ('Transworld Digital', 'Harper'), ('Hot Key Books', 'Little, Brown Young Readers')])
def test_an_audio_house_stays_and_print_against_print(cur, theirs): assert pub(cur, theirs) == '' == pub(cur, theirs, others=many(theirs, 90))  # however often Audible files recordings under it


def test_one_audio_house_for_another_only_when_nothing_speaks_for_it(monkeypatch):
    go = lambda **k: pub('Little, Brown Audio', 'Random House Audio', narrators=['Simon Vance'], **k); assert go() == 'Random House Audio' and go(moved=True) == ''  # another market's listing before
    monkeypatch.setitem(A.SOURCE_STATE, 'L_x0', {'aud': {'narrators_raw': ['Simon Vance']}}); assert go(others=many('Little, Brown Audio', 1)) == '' and go(others=many('Orbit', 1)) == 'Random House Audio'
    monkeypatch.setitem(A.SOURCE_STATE, 'L_x0', {'aud': {'narrators_raw': ['Ann Reader']}}); assert go(others=many('Little, Brown Audio', 1)) == 'Random House Audio'
    monkeypatch.setattr(A, 'journal_last', lambda k, f: {'old': 'B07L9DFQDC', 'new': 'B0BT2T1ZWV'} if f == 'asin' else None); assert go() == '' and pub('Gollancz', 'Macmillan Audio') == 'Macmillan Audio'  # a print house goes all the same


def test_the_authors_own_name(): assert pub('Tao Wong', 'Starlit Publishing', ['Tao Wong']) == 'Starlit Publishing' and pub('Tao Wong', 'Starlit Publishing') == ''


def test_the_tag_of_a_new_import():
    """F691: Audible's value over a file's tag, also print over print; an audio house over a print name stays."""
    t = lambda cur, theirs, **k: pub(cur, theirs, tag=True, **k); assert t('Orion', 'DAW') == 'DAW' and t('Little, Brown Audio', 'Random House Audio', moved=True) == 'Random House Audio' and t('Tantor Audio', 'Gollancz') == '' == t('Tantor Audio', 'Tantor Media')


def test_only_the_very_recording():
    own = lambda sec, n='Scott Brick', dur=36000: MF.own_recording1585(A, dur, ['Scott Brick'], {'runtime_sec': sec, 'narrators_raw': [n]})
    assert own(36000) and own(35700) and not own(37300) and not own(36000, 'Ann Reader') and not own(0) and not own(36000, dur=0)  # 'Steelheart' +3.7 %: the other market's edition, Gollancz is right


# ---------------------------------------------------------------- finished books
def fin(w, theirs='Macmillan Audio', cur='Gollancz', asin='B0', status='ok', sec=36000, seen='B0', **k):
    b = book(publisher=cur, asin=asin, **k); w.mp.setitem(A.SOURCE_STATE, 'L_a', {'aud': {'asin': 'B0', 'runtime_sec': sec, 'narrators_raw': ['Scott Brick']}}); w.mp.setitem(A.RESULTS, 'L_a', res(theirs, seen, status))
    w.add(b); w.go(); return [u for _, u, _ in w.log]


def test_a_finished_book(w):
    assert fin(w) == [{'publisher': 'Macmillan Audio'}] and w.its['a']['media']['metadata']['publisher'] == 'Macmillan Audio'
    w.mp.setitem(__import__('ebook_meta')._PROGRAM1291, 'fp', 'two'); assert w.go() == 0 and not w.asked


@pytest.mark.parametrize('k', [dict(asin='B1'), dict(status='other_edition'), dict(status='no_ratings_yet'), dict(seen='B1'), dict(sec=37300), dict(theirs=''), dict(tags=('lock_publisher',)), dict(tags=('lock_all',)), dict(narrators='Ann Reader'), dict(cur='')])
def test_without_a_verified_answer_or_with_a_lock_nothing_changes(w, k): assert fin(w, **k) == [] and not w.asked


def test_your_value_and_an_undone_change_stay(w):
    w.mp.setitem(A.MANUAL_FIELDS, 'L_a', {'publisher': 1}); assert fin(w) == []


def test_undone(w): w.mp.setitem(A._UNDONE_VAL, ('L_a', 'publisher'), {A.listing_value('publisher', 'Macmillan Audio')}); assert fin(w) == []


def test_the_book_you_chose_yourself(w): w.mp.setattr(A, 'yours981', lambda k, f, v: f == 'publisher'); assert fin(w) == []


def test_the_pass_stays_below_the_brake(w):
    """108 books at once: the brake would have held the rest for weeks. They come a day later, none is noted as done before."""
    seen = {}; w.mp.setattr(A.BR.RUN, 'seen', {A.BR.rule_of(R.SOURCE1570, 'publisher'): seen}); most = A.BR.limit('publisher') * 3 // 4; upd = A.abs_update
    w.mp.setattr(A, 'abs_update', lambda iid, key, *a, **k: seen.update({key: time.time()}) or upd(iid, key, *a, **k)); w.mp.setattr(A.BR, 'ON', True)
    for n in range(most + 5):
        i = f'n{n}'; w.add(book(i, publisher='Gollancz', asin='B0')); w.mp.setitem(A.SOURCE_STATE, f'L_{i}', {'aud': {'asin': 'B0', 'runtime_sec': 36000, 'narrators_raw': ['Scott Brick']}}); w.mp.setitem(A.RESULTS, f'L_{i}', res('Macmillan Audio'))
    assert w.go() == most and len(w.state()) == most and w.go() == 0 and not w.asked
    for k in seen: seen[k] -= 86401
    assert w.go() == 5 and len(w.state()) == most + 5


# ---------------------------------------------------------------- the real book step: a new import (its first run) and a finished book
N = [0]


def step(monkeypatch, cur, theirs, new=True, tags=(), dur=54000, manual=None):
    """-> the publisher after the step."""
    N[0] += 1; iid, asin = f'f1585-{N[0]}', f'B0F585{N[0]:04d}'; p = T._product(asin, 'Fourth Wing', ['Ann Reader'], author='Jane Doe'); p['publisher_name'] = theirs
    md = {'title': 'Fourth Wing', 'subtitle': None, 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Ann Reader'], 'asin': asin, 'genres': [], 'publisher': cur, 'publishedYear': '2019', 'description': 'A text.', 'isbn': None, 'language': 'English',
          'explicit': False, 'abridged': False, 'series': []}
    item = {'id': iid, 'libraryId': T.LIB, 'relPath': 'Jane Doe/Fourth Wing', 'path': '/books/x', 'mediaType': 'book', 'tags': list(tags), 'addedAt': (time.time() - (0 if new else 200 * 86400)) * 1000,
            'media': {'metadata': md, 'duration': dur, 'tags': list(tags), 'audioFiles': [], 'chapters': [], 'coverPath': None}}
    A.note_listing_item(T.LIB, item); calls, orig = [], A.abs_update
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: calls.append(dict(up or {})) or orig(i, k, t, up, *a, **kw))
    for n, v in (('abs_session', T._FakeABS({iid: item})), ('DRY_RUN', True), ('GOODREADS_ENABLED', False), ('NEW_RULES_LIBRARY', True), ('HARDCOVER_ENABLED', False), ('aud_prefetch', lambda i: None), ('hc_prefetch', lambda k: None),
                 ('throttle', lambda *a, **k: None), ('BASE_SLEEP', 0), ('MANUAL_FIELDS', {f'{T.LIB}_{iid}': {'publisher': 1}} if manual else {})): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(time, 'sleep', lambda *a, **k: None); monkeypatch.setattr(T.requests.sessions.Session, 'request', T._offline); monkeypatch.setitem(A.AUD_PREFETCH, (T.HOST, asin), p)
    A.process_queue([{'id': iid, '_lib': T.LIB, 'media': item['media']}], {}, {}, {})
    got = [c['publisher'] for c in calls if 'publisher' in c]; assert len(got) <= 1; return got[0] if got else cur  # one write: no value there and back


@pytest.mark.parametrize('new', [True, False])
def test_the_book_step(monkeypatch, new):
    assert step(monkeypatch, 'Gollancz', 'Macmillan Audio', new) == 'Macmillan Audio' and step(monkeypatch, 'Doss About Publishing', 'QUEST from W. F. Howes Ltd', new) == 'QUEST from W. F. Howes Ltd'
    assert step(monkeypatch, 'Mountaindale Press', 'Jane Doe', new) == 'Mountaindale Press' and step(monkeypatch, 'Tantor Audio', 'Tantor Media', new) == 'Tantor Audio' and step(monkeypatch, 'Recorded Books', 'Audible Studios', new) == 'Recorded Books'
    assert step(monkeypatch, 'Gollancz', 'Macmillan Audio', new, tags=['lock_publisher']) == 'Gollancz' and step(monkeypatch, 'Gollancz', 'Macmillan Audio', new, manual=True) == 'Gollancz'


def test_the_other_markets_edition_keeps_its_house(monkeypatch): assert step(monkeypatch, 'Gollancz', 'Audible Studios', False, dur=52000) == 'Gollancz'


def test_a_foreign_house_on_an_english_recording():
    """F624: 'Editorial Planeta' is no better than what stands there; on a German book a 'Verlag' is right."""
    f = lambda pub, lang: MF.audible_publisher1585(A, 'L_a', 'Gollancz', pub, ('Jane Doe',), lang); assert f('Editorial Planeta', 'English') == '' == f('Argon Verlag', None) and f('Argon Verlag', 'German') == 'Argon Verlag'


def test_what_only_a_new_import_loses(monkeypatch):
    """Two print houses, two audio houses of a known narrator: the finished book keeps its own, the raw file's tag does not win over Audible."""
    assert step(monkeypatch, 'Orion', 'DAW', False) == 'Orion' and step(monkeypatch, 'Orion', 'DAW', True) == 'DAW' and step(monkeypatch, 'Tantor Audio', 'Gollancz', False) == 'Tantor Audio' == step(monkeypatch, 'Tantor Audio', 'Gollancz', True)
