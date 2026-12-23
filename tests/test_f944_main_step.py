"""F940 - F944 in the real book step (process_queue): Audible's cut / foreign / press text never takes a whole text back, its whole text still wins, a new book gets the clean text."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import test_behaviour_r116 as R
from test_f944_description_source import A, BASE, WHOLE, CUT, OTHER, SPANISH, DANISH
PRESS = '<p><b>From Publishers Weekly</b><br>' + OTHER + ' Copyright 2003 Reed Business Information, Inc.</p>'
SHOP = 'Product Description' + WHOLE + ' About the AuthorJane Doe lives in Kent with her two cats and has written forty novels.'
N = [0]


def step(monkeypatch, own, audible, tags=()):
    """-> the description the book has after the step."""
    N[0] += 1; iid, asin = f'f944-{N[0]}', f'B0F944{N[0]:04d}'
    monkeypatch.setattr(A, 'SUMMARY_INDEX', {}); monkeypatch.setattr(A, 'SHARED_DESC', set())
    p = R._product(asin, 'Fourth Wing', ['Ann Reader'], author='Jane Doe'); p['publisher_summary'] = audible
    md = {'title': 'Fourth Wing', 'subtitle': None, 'authors': [{'name': 'Jane Doe'}], 'narrators': ['Ann Reader'], 'asin': asin, 'genres': [], 'publisher': 'Some Audio', 'publishedYear': '2019',
          'description': own, 'isbn': None, 'language': 'English', 'explicit': False, 'abridged': False, 'series': []}
    item = {'id': iid, 'libraryId': R.LIB, 'relPath': 'Jane Doe/Fourth Wing', 'path': '/books/x', 'mediaType': 'book', 'tags': list(tags), 'addedAt': time.time() * 1000,
            'media': {'metadata': md, 'duration': 900 * 60, 'tags': list(tags), 'audioFiles': [], 'chapters': [], 'coverPath': None}}
    A.note_listing_item(R.LIB, item); calls, orig = [], A.abs_update
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: calls.append(dict(up or {})) or orig(i, k, t, up, *a, **kw))
    for n, v in (('abs_session', R._FakeABS({iid: item})), ('DRY_RUN', True), ('GOODREADS_ENABLED', False), ('NEW_RULES_LIBRARY', True), ('HARDCOVER_ENABLED', False), ('aud_prefetch', lambda i: None),
                 ('hc_prefetch', lambda k: None), ('throttle', lambda *a, **k: None), ('BASE_SLEEP', 0)): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(time, 'sleep', lambda *a, **k: None); monkeypatch.setattr(R.requests.sessions.Session, 'request', R._offline)
    monkeypatch.setitem(A.AUD_PREFETCH, (R.HOST, asin), p)
    A.process_queue([{'id': iid, '_lib': R.LIB, 'media': item['media']}], {}, {}, {})
    return A._plain_text(A.strip_rating_block(next((c['description'] for c in reversed(calls) if 'description' in c), own)))


@pytest.mark.parametrize('audible', [CUT, SPANISH, DANISH, PRESS, BASE + 'But when you are smaller than'])
def test_a_faulty_audible_text_changes_nothing(monkeypatch, audible): assert step(monkeypatch, WHOLE, audible) == WHOLE


@pytest.mark.parametrize('own', [CUT, SPANISH, OTHER, ''])
def test_a_whole_audible_text_wins(monkeypatch, own): assert step(monkeypatch, own, '<p>' + WHOLE + '</p>') == WHOLE


def test_a_new_book_gets_the_clean_text(monkeypatch):
    assert step(monkeypatch, '', SHOP) == WHOLE
    assert step(monkeypatch, SHOP, SHOP) == WHOLE  # Audiobookshelf's own match brought it raw
    assert step(monkeypatch, WHOLE, SHOP) == WHOLE
    assert step(monkeypatch, SHOP, SHOP, ['lock_description']) == A._plain_text(SHOP)


@pytest.mark.parametrize('new_only', [True, False])
def test_the_e_book_task_does_both_kinds_in_the_first_run(monkeypatch, tmp_path, new_only):
    """A new e-book with raw shop text is clean after its first task (quick mode too); a new audiobook whose text is cut takes its e-book's in the task behind its own run."""
    import copy, ebook_meta as E
    now = int(time.time() * 1000); w = []
    it = lambda i, folder, title, text, kind: {'id': i, 'updatedAt': now, 'path': f'/{kind}/Jane Doe/{folder}', 'media': {'tags': [], 'metadata': {'title': title, 'authorName': 'Jane Doe', 'language': 'English', 'description': text}}}
    lib = {'EB': [it('new', 'Dune', 'Dune', SHOP, 'eb'), it('old', 'Fourth Wing', 'Fourth Wing', WHOLE, 'eb')], 'AB': [it('a', 'Fourth Wing', 'Fourth Wing', CUT, 'ab')]}
    by = {x['id']: x for l in lib.values() for x in l}; sf = str(tmp_path / 's.json'); A.rw_json(sf, {'old': {'t': now, 'sv': E.SERIES_VERSION732, 'iv': E.ISBN_VERSION755}})
    for n, f in (('items', lambda l: lib.get(l, [])), ('full', lambda i: copy.deepcopy(by[i])), ('hc_kept942', lambda k: ''), ('twin_step', lambda *a: None), ('series_step732', lambda *a: None), ('hc_step', lambda *a: None),
                 ('lib_series_names732', lambda l: set()), ('load_year_journal', lambda: {})): monkeypatch.setattr(E, n, f)
    for n, v in (('LIBRARY_IDS', ['AB']), ('SCRIPT_DIR', str(tmp_path)), ('HARDCOVER_ENABLED', True), ('HC_STATE', {}), ('HC_CACHE', {}), ('DRY_RUN', False), ('MANUAL_FIELDS', {}), ('RESULTS', {'AB_a': {'status': 'ok'}}),
                 ('abs_update', lambda i, k, t, up, *a, **kw: w.append((i, sorted(up))) or by[i]['media']['metadata'].update(up) or True)): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(R.requests.sessions.Session, 'request', R._offline)
    E.run_task(A, ['EB'], sf, max_books=10, refresh_days=90, new_only=new_only)
    assert by['new']['media']['metadata']['description'] == WHOLE and by['old']['media']['metadata']['description'] == WHOLE
    assert by['a']['media']['metadata']['description'] == (CUT if new_only else WHOLE)
    n = [x for x in w if x[1] == ['description']]; E.run_task(A, ['EB'], sf, max_books=10, refresh_days=90, new_only=new_only); assert [x for x in w if x[1] == ['description']] == n
