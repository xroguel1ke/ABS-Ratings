import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, ebook_meta as E
from test_f825_review_package12 import world  # noqa: F401 (fixture)
E.A = A
PLOT = 'A young mage leaves her village and finds an old tower full of secrets. Every night the walls move, and the people who built them are not as dead as the stories say. She has seven days to learn their language before the gates close.'
SHIP = 'From the author of the classic Farseer trilogy, SHIP OF MAGIC is the first part of the Liveship Traders. ' + PLOT
CBJ, OWN = '9783570270738', '9780399244551'


def ed(i, p, l='English', **k): return {'isbn_13': i, 'publisher': {'name': p} if p else None, 'reading_format_id': 1, 'book_id': 7, 'language': {'language': l}, **k}


def _p(text, sub='', narr='Travis Baldree'): return {'asin': 'B0', 'title': 'The Tower', 'subtitle': sub, 'authors': [{'name': 'Ann Author'}], 'narrators': [{'name': narr}], 'publisher_summary': text}


def step(monkeypatch, em, eds, desc='', tags=()):
    """isbn_pub_step755 for one book. eds None = Hardcover does not answer. -> (written, answered)"""
    em = {'authors': [{'name': 'Ann Author'}], 'series': [], 'language': 'English', **em}
    for n in ('_EB_ISBN755', '_EB_INFO792', '_EB_TEXT792', '_AUDIO_BY750'): monkeypatch.setattr(E, n, {})
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': em, 'tags': list(tags)}}); monkeypatch.setattr(E, 'apple_description770', lambda *a, **k: '')
    for n, v in dict(HC_CACHE={'L_1': {'id': 7}}, HARDCOVER_ENABLED=True, HC_STATE={}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(E, 'editions766', lambda h: None if eds is None else {'editions': eds, 'books_by_pk': {'description': desc}}); monkeypatch.setattr(E, 'hc_ask760', lambda *a, **k: {'own': []})
    got = {}; monkeypatch.setattr(A, 'abs_update', lambda iid, key, t, up, old, src, **k: got.update(up) or True)
    return got, E.isbn_pub_step755('L', {'id': '1', 'path': '/x'}, False, {})


def test_outage_or_lock_keeps_isbn_and_publisher(monkeypatch):
    em = {'title': 'The Burning Bridge', 'isbn': CBJ, 'publisher': 'cbj', 'description': f'<p>{PLOT}</p>'}
    assert step(monkeypatch, em, None) == ({}, False)  # removed without an answer, the next run no longer knew where 'cbj' came from
    assert step(monkeypatch, em, [ed(OWN, 'Philomel Books')], tags=['lock_isbn']) == ({}, True)
    assert step(monkeypatch, em, [ed(OWN, 'Philomel Books')]) == ({'isbn': OWN, 'publisher': 'Philomel Books'}, True)


def test_english_books_from_the_german_area_stay():
    assert 'isbn' not in E.isbn_pub755('9783319255873', 'Springer', None, 'English')[0]
    assert 'isbn' not in E.isbn_pub755(CBJ, 'Some House', [ed(CBJ, 'Some House')], 'English', hc_id=7)[0]  # Hardcover: the English edition of this book


def test_other_market_side_effects():
    # an ISBN-10 is only rewritten: no other edition known -> the publisher must not go
    up = E.isbn_pub755('0140282580', 'Penguin', [ed('9780140282580', None, 'German')], 'German', hc_id=7)[0]
    assert up == {'isbn': '9780140282580'}
    # an audio edition's ISBN still goes when the book's only other editions are of the other market
    assert E.isbn_pub755(OWN, 'X', [ed(OWN, 'X', audio_seconds=5)], 'German', hc_id=7)[0].get('isbn') == ''
    # shared with another e-book, but Hardcover lists it at this book: stays
    assert 'isbn' not in E.isbn_pub755(OWN, 'X', [ed(OWN, 'X', 'German')], 'German', taken=lambda i: True, hc_id=7)[0]


def test_foreign_text_only_the_opening():
    f = E.foreign_text830
    assert f(SHIP, 'In the City of Men') == 'SHIP OF MAGIC'
    assert not f('KAEL STORM is the last dragon rider of the north. ' + PLOT, 'The Tower')
    assert not f(PLOT + ' ICE STORM is the first book of her new series.', 'The Tower') and not f('A mage falls. ICE STORM is the final book.', 'The Tower')
    assert not f(SHIP, 'The Liveship Omnibus')


def test_foreign_text_not_from_a_source_again(monkeypatch):
    em = {'title': 'In the City of Men', 'description': f'<p>{SHIP}</p>'}
    assert 'SHIP OF MAGIC' not in step(monkeypatch, em, [], desc=SHIP)[0]['description']
    assert 'old tower' in step(monkeypatch, em, [], desc=PLOT)[0]['description']


def test_audible_text_edition_and_recording():
    f = E.audible_text829
    assert f([_p(f'<p>THIS EDITION is easy to read. {PLOT}</p>', 'Adapted for Modern Readers')], 'English') == ''
    assert 'THIS EDITION' not in f([_p(f'<p>THIS EDITION. {PLOT}</p>', narr='Virtual Voice'), _p(f'<p>{PLOT}</p>')], 'English')
    assert f([_p(f'<p>{PLOT}</p>', narr='Virtual Voice')], 'English')  # the only product
    t = f([_p(f'<p>{PLOT} An exclusive interview with Ann Author about writing concludes the recording.</p>')], 'English')
    assert 'gates close' in t and 'recording' not in t
    assert 'the recording' in f([_p(f'<p>{PLOT} He finds the recording. Then she runs.</p>')], 'English')  # plot
    assert f([_p(f'<p>{PLOT}</p> <p>{PLOT}</p>')], 'English').count('old tower') == 1


def _bare(lib, sf, **m):
    md = lib['EB'][0]['media']['metadata']; md.update(genres=['Fantasy'], language='English', authorName='Ann Author', description=''); md.update(m)


def test_text_step_runs_when_nothing_is_due(monkeypatch, world):
    lib, sf, done = world; _bare(lib, sf); asked = []
    monkeypatch.setattr(E, 'audible_books829', lambda *a: asked.append(1) or ([_p(f'<p>{PLOT}</p>')], True))
    assert E.run_task(A, ['EB'], sf)['text829'] == 1 and 'old tower' in lib['EB'][0]['media']['metadata']['description']
    st = E.run_task(A, ['EB'], sf); assert st['due'] == 0 and not done and 'text829' not in st and len(asked) == 1  # written book: not due, no Hardcover


def test_text_not_found_is_kept(monkeypatch, world):
    lib, sf, done = world; _bare(lib, sf); asked = []
    monkeypatch.setattr(E, 'audible_books829', lambda *a: asked.append(1) or ([], True))
    for _ in range(3): E.run_task(A, ['EB'], sf)
    assert len(asked) == 1 and A.rw_json(sf)['b']['at'] and not done


def test_label_subtitle_of_a_known_book_once(monkeypatch, world):
    lib, sf, done = world; _bare(lib, sf, description=PLOT, subtitle='Discworld Novel 33'); seen = []
    monkeypatch.setattr(E, 'fields_step733', lambda l, it, *a: seen.append(it['id']))
    for _ in range(3): E.run_task(A, ['EB'], sf)
    assert seen == ['b'] and A.rw_json(sf)['b']['ib']
