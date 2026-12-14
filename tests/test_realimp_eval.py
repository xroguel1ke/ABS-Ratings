"""tools/realimp_items.py + tools/realimp_eval.py (real-import replay, 2026-12-14): original state from the FIRST journal 'old', diff
directions and patterns, replay = chunk item + patches.jsonl."""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import realimp_eval as E
import realimp_items as I


def _item(iid, **md):
    base = {'title': 'T', 'subtitle': None, 'authors': [{'id': 'a1', 'name': 'Ann Author'}], 'narrators': ['Ned'], 'series': [],
            'genres': ['Fantasy'], 'publishedYear': '2020', 'publisher': 'P', 'asin': 'B000000001', 'language': 'English'}
    base.update(md)
    return {'id': iid, 'libraryId': 'L', 'addedAt': 2_000_000_000_000, 'mediaType': 'book', 'relPath': 'Ann Author/T', 'tags': [],
            'media': {'metadata': base, 'tags': ['lock_title'], 'audioFiles': [{'metaTags': {'tagTitle': 'T'}}], 'chapters': [], 'duration': 1.0}}


def test_dataset_original_from_first_journal_old():
    snap = {'libraries': {'libraries': [{'id': 'L', 'name': 'Audiobooks'}]}, 'items': {'i1': _item('i1')}}
    jr = {'journal': {'i1': [
        {'ts': '2026-12-02', 'field': 'publishedYear', 'old': '2019', 'new': '2020', 'manual': False, 'undone': False},
        {'ts': '2026-12-01', 'field': 'publishedYear', 'old': '2019-05-01', 'new': '2019', 'manual': False, 'undone': False},
        {'ts': '2026-12-01', 'field': 'genres', 'old': ['Literature & Fiction'], 'new': ['Fantasy'], 'manual': True, 'undone': False}]},
        'embedded': {'L_i1': 'x'}}
    b = I.build_dataset(snap, jr, 0)['L_i1']
    assert b['original']['publishedYear'] == '2019-05-01'  # oldest entry, not the first line
    assert b['original']['genres'] == ['Literature & Fiction'] and b['expected']['genres'] == ['Fantasy']
    assert b['gold'] and any('lock' in w for w in b['gold_why']) and any('manual journal' in w for w in b['gold_why'])
    it, li = I.make_item(snap['items']['i1'], b, 123)
    assert it['media']['tags'] == [] and it['addedAt'] == 123  # no lock tags, new book
    assert it['media']['audioFiles'][0]['metaTags']['tagGenre'] == 'Literature & Fiction'  # embedded: tags rebuilt from the original
    assert li['media']['metadata']['authorName'] == 'Ann Author'


def test_eval_directions_and_patterns(tmp_path):
    exp = I.flat(_item('i1')['media']['metadata'])
    orig = dict(exp, genres=['Literature & Fiction'], publishedYear='2020-01-01', authors=['Ann Author', 'Ned'], publisher='P')
    ds = {'L_i1': {'original': orig, 'expected': exp, 'gold': False, 'library_name': 'Audiobooks'}}
    run = tmp_path / 'run'; (run / 'chunk_000').mkdir(parents=True)
    it = _item('i1', genres=orig['genres'], publishedYear=orig['publishedYear'], authors=[{'name': 'Ann Author'}, {'name': 'Ned'}])
    json.dump({'items': {'i1': it}}, open(run / 'chunk_000.json', 'w'))
    with open(run / 'chunk_000' / 'patches.jsonl', 'w') as f:  # replay fixed the genres + the year, left the narrator in the authors, new publisher
        f.write(json.dumps({'kind': 'media', 'item': 'i1', 'body': {'metadata': {'genres': ['Fantasy', 'Epic'], 'publishedYear': '2020', 'publisher': 'Q'}}}) + '\n')
    rep, st = E.load_replay(str(run))
    d = {(x['field'], x['dir'], x['pattern']) for x in E.evaluate(ds, rep, st)}
    assert d == {('genres', 'both_differ', '+Epic'), ('authors', 'kept_original', 'replay has extra'), ('publisher', 'replay_changed', 'Q vs P')}
