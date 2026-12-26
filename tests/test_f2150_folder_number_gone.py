"""F2150 - F2152: a series number read from the folder's name goes when the folder is renamed and nobody else has it."""
import json, os, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('ABS_URL', 'http://abs'); os.environ.setdefault('API_TOKEN', 'x')
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402
import ebook_meta as E  # noqa: E402

AU, EB = 'a-lib', 'e-lib'; N = 'The Demon Cycle'; T = 'Butter Cookies and Demon Claws'


class Resp:
    def __init__(self, j): self._j, self.status_code, self.text = j, 200, ''
    def json(self): return self._j


@pytest.fixture
def w(monkeypatch, tmp_path):
    class W: pass
    w = W(); w.its, w.log, w.asked = {}, tmp_path / 'changes.jsonl', []; w.log.write_text('')
    class Ses:
        def get(self, url, **k):
            p = url.split('/api/')[1].split('/')
            if p[0] == 'libraries': return Resp({'results': [i for i in w.its.values() if i['libraryId'] == p[1]]})
            w.asked.append(p[1]); return Resp({**w.its[p[1]], **w.fresh})
        def patch(self, url, json=None, **k):
            i = w.its[url.split('/')[-2]]; md = json['metadata']; i['media']['metadata'].update(md); w.wrote.append((i['id'], [(s['name'], s.get('sequence')) for s in md['series']])); return Resp({'updated': True, 'libraryItem': i})
    w.fresh, w.wrote = {}, []
    for n, v in dict(abs_session=Ses(), ABS_URL='http://abs', LIBRARY_IDS=[AU], EBOOK_LIBRARY_IDS=[EB], CHANGES_FILE=str(w.log), _undone_ids=lambda: set(), RESULTS={}, HC_CACHE={}, MANUAL_FIELDS={}, OVERRIDES={}, _members_file_cache=lambda: {}, DRY_RUN=False, scan_gate=lambda: None).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(E, 'A', A, raising=False); monkeypatch.setattr(E, 'answer_get855', lambda k: None); E._ITEMS1043.clear()
    def note(i, old, new, src, lib=EB, name=N):
        with open(w.log, 'a') as f: f.write(json.dumps({'run': 'r', 'ts': f'2026-12-26T00:00:{len(w.log.read_text().splitlines()):02d}+00:00', 'item': i, 'key': f'{lib}_{i}', 'field': 'series', 'old': [{'name': name, 'sequence': old}], 'new': [{'name': name, 'sequence': new}], 'source': src, 'dry_run': False}) + '\n')
    w.note = note
    def add(i, folder, q, lib=EB, title=T, **k):
        w.its[i] = {'id': i, 'libraryId': lib, 'path': f'/b/P/{N}/{folder}', 'relPath': f'P/{N}/{folder}', 'mediaType': 'book', 'media': {'tags': [], 'metadata': {'title': title, 'authorName': 'Peter V. Brett', 'authors': [{'name': 'Peter V. Brett'}], 'series': [{'name': N, 'sequence': q}], 'seriesName': f'{N} #{q}' if q else N}}, **k}
    w.add = add; A.HC_CACHE.update({'x': {'id': 1}, f'{EB}_b': {'id': 7, 't': T, 'sp': None}, f'{AU}_a': {'id': 7, 't': T, 'sp': None}})
    def recs(lib=EB): return [{'id': i['id'], 'lib': lib, 'path': i['relPath'], 'title': i['media']['metadata']['title'], 'subtitle': '', 'authors': ['Peter V. Brett'], 'series': [dict(s) for s in i['media']['metadata']['series']], 'tags': set(i['media']['tags'])} for i in w.its.values() if i['libraryId'] == lib]
    w.recs = recs
    def update(iid, key, title, up, old, source, written=None, **k):
        lib = key.split('_')[0]; w.wrote.append((iid, [(s['name'], s['sequence']) for s in up['series']], source)); w.note(iid, old['series'][0]['sequence'], up['series'][0]['sequence'], source, lib)
        w.its[iid]['media']['metadata'].update(series=up['series'], seriesName=f"{N} #{up['series'][0]['sequence']}" if up['series'][0]['sequence'] else N); E._ITEMS1043.clear(); return True
    def go(lib=EB, fill=False):
        w.wrote.clear(); w.asked.clear(); r = recs(lib); c = {'abs_update': update, 'dry_run': False, 'folder_gone': A.folder_gone2150, 'ebooks': lib == EB}; S.folder_numbers_gone2150(c, r)
        if fill: S.fill_folder_numbers(c, r)
        return [x[:2] for x in w.wrote]
    w.go = go
    add('b', T, '33'); note('b', None, '33', 'folder_number'); note('b', None, '33', 'ebook_moved803')  # as on 2026-12-26
    return w


def test_the_case(w):
    assert w.go() == [('b', [(N, None)])] and w.wrote[0][2] == 'folder_number_gone' and w.go() == [] and not w.asked


@pytest.mark.parametrize('folder', [f'33 - {T}', f'033 - {T}', f'Book 33 - {T}', f'33. {T}', ''])
def test_the_folder_still_names_it_or_says_nothing(w, folder): w.its['b'].update(relPath=folder and f'P/{N}/{folder}', path=folder and f'/b/P/{N}/{folder}'); assert w.go() == []


@pytest.mark.parametrize('fresh', [{'isMissing': True}, {'isInvalid': True}, {'path': f'/b/P/{N}/33 - {T}'}, {'path': ''}])
def test_abs_is_asked_once_more(w, fresh): w.fresh = fresh; assert w.go() == [] and w.asked == ['b']


def test_abs_does_not_answer(w, monkeypatch): monkeypatch.setattr(E, 'full', lambda i: 1 / 0); assert w.go() == []


@pytest.mark.parametrize('who', ['hc', 'hc_answer', 'audible', 'compare_hc', 'list', 'title', 'yours', 'lock', 'half', 'other_value'])
def test_a_witness_keeps_it(w, monkeypatch, who):
    k = f'{EB}_b'; md = w.its['b']['media']['metadata']
    if who == 'hc': A.HC_CACHE[k] = {'id': 7, 'sp': ['Demon Cycle', 33]}
    if who == 'hc_answer': A.HC_CACHE[k] = {'id': 7, 't': T}; monkeypatch.setattr(E, 'answer_get855', lambda x: {'b': [T, f'{N} #33']})
    if who == 'audible': A.RESULTS[k] = {'compare': {'Reihe': ['', f'{N} #33', '']}}
    if who == 'compare_hc': A.RESULTS[k] = {'compare': {'Reihe': ['', '', f'{N} #33']}}
    if who == 'list': monkeypatch.setattr(A, '_members_file_cache', lambda: {'x': {'members': [{'num': '33', 'title': T}]}})
    if who == 'title': md['title'] = f'{T} ({N}, Book 33)'
    if who == 'yours': A.MANUAL_FIELDS[k] = {'series': 1}
    if who == 'lock': w.its['b']['media']['tags'] = ['lock_series']
    if who == 'half': md['series'][0]['sequence'] = '3.5'; w.note('b', None, '3.5', 'folder_number')
    if who == 'other_value': md['series'][0]['sequence'] = '34'
    assert w.go() == []


def test_a_source_that_says_another_number_or_none_does_not_keep_it(w): A.HC_CACHE[f'{EB}_b'] = {'id': 7, 't': T, 'sp': [N, None]}; A.RESULTS[f'{EB}_b'] = {'compare': {'Reihe': ['', N, f'{N} #5.7']}}; assert w.go() == [('b', [(N, None)])]


def test_who_gave_the_number_last(w):
    w.note('b', '33', None, 'ebook_series732'); w.note('b', None, '33', 'manual:x'); assert w.go() == []
    w.note('b', '33', None, 'manual:x'); w.note('b', None, '33', 'folder_number'); w.note('b', '33', '33', 'ebook_fields733'); assert w.go() == [('b', [(N, None)])]


def test_undone_writes_do_not_count(w, monkeypatch):
    ids = {f"{e['run']}|{e['item']}|series|{e['ts']}" for e in map(json.loads, w.log.read_text().splitlines())}; monkeypatch.setattr(A, '_undone_ids', lambda: ids); assert w.go() == []


def test_the_audiobook_is_a_witness(w): w.add('a', T, '33', AU); assert w.go() == []


def test_the_e_book_that_copied_the_audiobook_is_none(w):
    del w.its['b']; w.log.write_text(''); w.add('a', T, '33', AU); w.note('a', None, '33', 'folder_number', AU); w.add('b', T, '33'); w.note('b', None, '33', 'ebook_twin725'); assert w.go(AU) == [('a', [(N, None)])]


def test_another_number_now_by_the_ordinary_rules(w):
    w.its['b'].update(relPath=f'P/{N}/6 - {T}', path=f'/b/P/{N}/6 - {T}'); [w.add(f'v{i}', f'{i} - V{i}', str(i), title=f'V{i}') for i in range(1, 6)]
    assert w.go(fill=True) == [('b', [(N, None)]), ('b', [(N, '6')])] and w.go(fill=True) == []
    w.its['b'].update(relPath=f'P/{N}/3 - {T}', path=f'/b/P/{N}/3 - {T}'); assert w.go(fill=True) == [('b', [(N, None)])] and w.go(fill=True) == []  # number 3 is another book


def test_a_renamed_series_keeps_the_origin():
    r = lambda o, n, s: {'old': [{'name': o[0], 'sequence': o[1]}], 'new': [{'name': n[0], 'sequence': n[1]}], 'source': s}
    assert E.origin2150([r(('Demon', None), ('Demon', '33'), 'folder_number'), r(('Demon', '33'), (N, '33'), 'series_merge')]) == {E.fold(N): ('33', 'folder_number')}
    assert E.origin2150([r((N, None), (N, '33'), 'folder_number'), r((N, '33'), (N, '6'), 'audible_meta')]) == {E.fold(N): ('6', 'audible_meta')}


def test_both_runs_have_it():
    s = open(A.__file__, encoding='utf-8').read(); assert s.count("'folder_gone': folder_gone2150,") == 2 and 'folder_number_gone' in __import__('brake').EVERY_RUN
    t = open(S.__file__, encoding='utf-8').read(); assert t.index('folder_numbers_gone2150(ctx, records)\n        ctx') < t.index("ctx['folder_numbers'] = fill_folder_numbers")


def test_the_dramatized_edition_follows():
    """graphic_audio takes the series of the ordinary edition: its own last value gives way when the number there is gone."""
    import graphic_audio as G
    hit = {"kind": "ga", "pages": [], "aud": [], "label": None, "part": None, "of": 1}; wk = {'title': T, 'authors': ['Peter V. Brett'], 'series': [(N, '')], 'genres': [], 'cast': [], 'sub': '', 'publisher': ''}
    b = {'title': T, 'authors': ['Peter V. Brett'], 'series': [(N, '33')], 'readers': [], 'text': '', 'sub': '', 'genres': []}; v, _ = G.want(A, S, b, hit, wk, {}, {"pages": {}, "people": {}, "wiki": {}, "audible": {}})
    m = {'title': T, 'series': [{'name': N, 'sequence': '33'}], 'authors': [{'name': 'Peter V. Brett'}]}; last = {'series': A.listing_value('series', m['series'])}
    assert v['series'] == [{'name': N, 'sequence': None}] and G.changes(A, {**b, 'was': []}, m, set(), {'series': v['series']}, last) == {'series': v['series']}


def test_without_hardcovers_facts_nothing_is_decided(w): A.HC_CACHE.clear(); assert w.go() == []


def test_a_moved_file_does_not_bring_it_back(w):
    """ebook_moved803 takes the tool's last write over the kept state: that is ours, without the number."""
    w.go(); k = f'{EB}_b'; assert E.tool_values837({k: '2026-12-25T23:00:00+00:00'}, {k: {'seriesName': f'{N} #33'}})[k, 'seriesName'] == (N, [{'name': N, 'sequence': None}])


# ---- second review: a right number is not lost
@pytest.mark.parametrize('hc', [None, {'id': 7, 'sp': None}, {'id': 7, 't': T, 'ro': 1}])
def test_hardcover_was_not_asked_about_this_book(w, hc):
    A.HC_CACHE.pop(f'{EB}_b'); A.HC_CACHE.update({f'{EB}_b': hc} if hc else {}); assert w.go() == []


def test_hardcover_does_not_have_the_book(w): A.HC_CACHE[f'{EB}_b'] = {'id': None}; assert w.go() == [('b', [(N, None)])]


def test_audible_has_not_answered_for_the_audiobook(w):
    del w.its['b']; w.log.write_text(''); w.add('a', T, '33', AU); w.note('a', None, '33', 'folder_number', AU); w.its['a']['media']['metadata']['asin'] = 'B0AAAAAAA1'; assert w.go(AU) == []
    A.RESULTS[f'{AU}_a'] = {'compare': {'Reihe': [f'{N} #33', '', '']}}; assert w.go(AU) == []; A.RESULTS[f'{AU}_a'] = {'compare': {'Reihe': [f'{N} #33', N, '']}}; assert w.go(AU) == [('a', [(N, None)])]


def test_the_folder_has_just_been_renamed(w):
    import time
    w.fresh = {'updatedAt': int(time.time() * 1000) - 60000}; assert w.go() == []; w.fresh = {'updatedAt': int(time.time() * 1000) - 7200000}; assert w.go() == [('b', [(N, None)])]


def test_the_book_lies_one_folder_deeper(w): w.its['b'].update(relPath=f'P/{N}/33 - {T}/{T}', path=f'/b/P/{N}/33 - {T}/{T}'); assert w.go() == []


@pytest.mark.parametrize('folder,q,stays', [(f'01.5 - {T}', '1', False), (f'01.5 - {T}', '5', False), (f'01,5 - {T}', '1', True), (f'133 - {T}', '33', False), (f'Band 33 - {T}', '33', True)])
def test_half_numbers_and_other_forms(folder, q, stays): assert E.in_folder2150(f'/b/P/{N}/{folder}', q) is stays


def test_many_at_once_are_a_fault_of_the_folders(w):
    for i in range(6): A.HC_CACHE[f'{EB}_c{i}'] = {'id': 100 + i, 't': f'V{i}'}; w.add(f'c{i}', f'V{i}', str(40 + i), title=f'V{i}'); w.note(f'c{i}', None, str(40 + i), 'folder_number')
    assert w.go() == []; [w.its.pop(f'c{i}') for i in range(2)]; assert len(w.go()) == 5


def test_both_editions_renamed(w):
    w.add('a', T, '33', AU); w.note('a', None, '33', 'folder_number', AU); assert w.go(AU) == [('a', [(N, None)])] and w.go() == [('b', [(N, None)])] and w.go(AU) == [] and w.go() == []
    w.its['a']['media']['metadata'].update(seriesName=f'{N} #33', series=[{'name': N, 'sequence': '33'}]); w.its['a'].update(path=f'/b/P/{N}/33 - {T}', relPath=f'P/{N}/33 - {T}'); w.note('a', None, '33', 'folder_number', AU); assert w.go(AU) == []
