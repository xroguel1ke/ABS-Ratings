"""F973 (import 2026-12-23 'Freakonomics: Revised Edition'): an edition note is no subtitle; Hardcover's series named like the book is judged by the clean title, not by the import's."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import test_behaviour_r116 as R
from test_f924_main_fields import AU, E, EB, lib, twins  # noqa: F401 (fixture)
from test_f944_description_source import A, WHOLE
import main_fields as MF
N = [0]


def test_edition_note():
    for x in ('Revised Edition', 'Revised and Updated', '(Updated Edition)', 'Fully Revised & Expanded'): assert MF.clean_subtitle(x, 'Freakonomics', []) == '', x
    for x in ('20th Anniversary Edition', 'Dunkle Edition', 'The Complete Illustrated Edition', 'The 2002 Alternate Version', 'A Revised History of the World', 'The Science of Better Edition'):
        assert MF.clean_subtitle(x, 'T', []) == x


TAIL = 'A Rogue Economist Explores the Hidden Side of Everything'


def step(monkeypatch, title, series, sub=None, tag='', text=WHOLE, full=False):
    N[0] += 1; iid, asin = f'f973-{N[0]}', f'B0F973{N[0]:04d}'
    p = R._product(asin, 'Freakonomics', ['Ann Reader'], author='Jane Doe'); p.update(publisher_summary='<p>' + text + '</p>', subtitle='Revised Edition')
    md = {'title': title, 'subtitle': sub, 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Ann Reader'], 'asin': asin, 'genres': [], 'publisher': 'Some Audio', 'publishedYear': '2005',
          'description': text, 'isbn': None, 'language': 'English', 'explicit': False, 'abridged': False, 'series': []}
    item = {'id': iid, 'libraryId': R.LIB, 'relPath': 'Jane Doe/Freakonomics', 'path': '/books/x', 'mediaType': 'book', 'tags': [], 'addedAt': time.time() * 1000,
            'media': {'metadata': md, 'duration': 900 * 60, 'tags': [], 'audioFiles': [{'metaTags': {'tagSubtitle': tag}}] if tag else [], 'chapters': [], 'coverPath': None}}
    hc = {'title': 'Freakonomics: A Rogue Economist Explores the Hidden Side of Everything', 'authors': ['Jane Doe'], 'series': [(series, 1)], 'url': 'https://hardcover.app/books/freakonomics', 'rating': 4.0, 'count': 50, 'year': 2005, 'edition_years': {2005: 5}, 'id': 1}
    A.note_listing_item(R.LIB, item); calls, orig = [], A.abs_update
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: calls.append(dict(up or {})) or orig(i, k, t, up, *a, **kw))
    for n, v in (('abs_session', R._FakeABS({iid: item})), ('DRY_RUN', True), ('GOODREADS_ENABLED', False), ('NEW_RULES_LIBRARY', True), ('HARDCOVER_ENABLED', True), ('HARDCOVER_TOKEN', 'x'), ('aud_prefetch', lambda i: None),
                 ('hc_prefetch', lambda k: None), ('get_hardcover_data', lambda *a, **k: (dict(hc), 'found')), ('hc_series_verified665', lambda *a, **k: True), ('throttle', lambda *a, **k: None), ('BASE_SLEEP', 0)):
        monkeypatch.setattr(A, n, v, raising=False)
    monkeypatch.setattr(time, 'sleep', lambda *a, **k: None); monkeypatch.setattr(R.requests.sessions.Session, 'request', R._offline)
    monkeypatch.setitem(A.AUD_PREFETCH, (R.HOST, asin), p)
    A.process_queue([{'id': iid, '_lib': R.LIB, 'media': item['media']}], {}, {}, {})
    if full: return calls
    return [c['title'] for c in calls if 'title' in c], [s['name'] for c in calls for s in c.get('series') or []]


@pytest.mark.parametrize('title', ['Freakonomics', 'Freakonomics: Revised Edition'])
def test_series_like_the_clean_title(monkeypatch, title):
    t, s = step(monkeypatch, title, 'Freakonomics'); assert s == [] and t == ([] if title == 'Freakonomics' else ['Freakonomics'])


def test_a_real_series_still_comes(monkeypatch): assert step(monkeypatch, 'Freakonomics: Revised Edition', 'Rogue Economist')[1] == ['Rogue Economist']


# ------------------------------------------------------------------------------------------------ review 2026-12-23: the subtitle that lasts
RIGHT = WHOLE + ' The rogue economist Steven Levitt looks at the hidden side of everything.'


@pytest.mark.parametrize('sub', [None, 'Revised Edition'])  # cleared before this run / still there
def test_the_files_edition_tag_does_not_keep_hardcovers_subtitle_out(monkeypatch, sub):
    monkeypatch.setattr(A, 'embed_clears_subtitle', lambda k, *a: A.EMBED_JOBS.setdefault(k, {}).update(clear_subtitle=True) or True); monkeypatch.setattr(A, 'EMBED_JOBS', {})
    c = step(monkeypatch, 'Freakonomics: Revised Edition', 'Freakonomics', sub, 'Revised Edition', RIGHT, True)
    assert [x['subtitle'] for x in c if 'subtitle' in x][-1] == TAIL and not any(A.EMBED_JOBS.values())  # the embed must not clear the right one


def test_a_real_tag_still_does(monkeypatch):
    assert not [x for x in step(monkeypatch, 'Freakonomics: Revised Edition', 'Freakonomics', None, 'How the World Really Works', RIGHT, True) if x.get('subtitle')]


def book(lib, i_='a', tag='Revised Edition', **k):
    key = lib.add(AU, i_, 'Freakonomics', ['Steven D. Levitt'], subtitle='Revised Edition', description=RIGHT, asin='B0A', **k); lib.its[i_]['media']['audioFiles'] = [{'metaTags': {'tagSubtitle': tag}}] if tag else []
    return key


def test_stock_book_takes_the_stored_subtitle(lib):
    k = book(lib); A.HC_CACHE[k] = {'id': 1, 't': 'Freakonomics: ' + TAIL}
    assert lib.run() == [(k, 'subtitle', TAIL)] and lib.run() == []
    lib.md(k).update(subtitle='Revised Edition', description='Another text without a word of it.'); lib.sync('a'); assert lib.run() == [(k, 'subtitle', '')]


def test_no_write_in_every_run_when_the_scan_brings_it_back(lib, monkeypatch):
    k = book(lib); assert lib.run() == [(k, 'subtitle', '')]
    lib.last[(k, 'subtitle')] = {'source': 'main_fields924', 'old': 'Revised Edition', 'new': ''}; lib.md(k)['subtitle'] = 'Revised Edition'; assert lib.run() == []
    monkeypatch.setattr(A, 'embed_clears_subtitle', lambda *a: True); assert lib.run() == [(k, 'subtitle', '')]  # the file gets the embed: cleared for good
    k = book(lib, 'b', ''); lib.last[(k, 'subtitle')] = {'source': 'main_fields924', 'old': 'Revised Edition', 'new': ''}; assert (k, 'subtitle', '') in lib.run()  # no tag


def test_the_ebook_takes_no_edition_note_and_loses_the_series_with_its_audiobook(lib, monkeypatch):
    a, e, tw, by = twins(lib, ['Christopher Golden', 'Brian Keene'], series=[('The End of the World', '1')]); monkeypatch.setattr(E, '_AUDIO_BY750', by); lib.md(a)['subtitle'] = 'Revised Edition'; lib.sync('a')
    d = lambda: E.twin_differs926(EB, lib.its['e'], e, lib.list(AU)[0], a, 'folder'); assert d() == '{"series": []}'
    E.twin_step(EB, lib.its['e'], {}, by, {}, {}, False, {}); assert not lib.md(e)['series'] and not lib.md(e)['subtitle'] and d() == ''
    lib.md(e)['series'] = [{'name': 'Only Here', 'sequence': '1'}]; lib.sync('e'); monkeypatch.setattr(E, 'only_names732', lambda p: ['Only Here']); assert d() == ''
