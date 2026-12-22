"""F818: shop wording is no part of a series name; renamed once, Audible's name leads to the new one afterwards."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A


def test_f818_clean_name():
    c = E.clean_series818
    assert c('Animus Series') == 'Animus' and c('A Hercule Poirot Mystery') == 'Hercule Poirot' and c('86--EIGHTY-SIX') == '86—EIGHTY-SIX'
    assert c('A Jack Ryan Novel (chronological order)') == 'Jack Ryan' and c('Last Kingdom (formerly Saxon Tales)') == 'Last Kingdom'
    assert c('The Stormheart Series', ['Roar']) == 'Stormheart' and c('The House Witch Series', ['The House Witch 2']) == 'The House Witch'
    for n in ('Harry Potter (Full-Cast Editions)', 'Harry Potter (Narrated by Stephen Fry)', 'Star Wars: Thrawn', 'A Song of Ice and Fire', 'Light Series', 'The Expanse'): assert c(n) == n


def _setup(monkeypatch, tmp_path, objs):
    calls = []
    class S:
        def get(self, url, **k):
            lid = url.rsplit('/', 1)[1]; return type('R', (), {'json': lambda s_: {'filterdata': {'series': [{'id': i, 'name': n} for i, (l, n) in objs.items() if l == lid]}}})()
        def patch(self, url, json=None, **k):
            i = url.rsplit('/', 1)[1]; objs[i] = (objs[i][0], json['name']); return type('R', (), {'status_code': 200, 'json': lambda s_: {'name': json['name']}})()
    monkeypatch.setattr(A, 'abs_session', S()); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'journal_change', lambda *a, **k: calls.append((a[4], a[5])))
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'SERIES_ALIASES_FILE', str(tmp_path / 'al.json'))
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'AU': {'Animus': 'Animus Series', 'Other': 'Animus Series'}}); return calls


def _it(i, s, author='Ann Bee', tags=(), title=None): return {'id': i, 'media': {'metadata': {'title': title or 't' + i, 'seriesName': s, 'authorName': author, 'language': 'English'}, 'tags': list(tags)}}


def test_f818_rename_alias_and_second_run(monkeypatch, tmp_path):
    objs = {'a': ('AU', 'Animus Series'), 'e': ('EB', 'Animus Series')}; calls = _setup(monkeypatch, tmp_path, objs)
    (tmp_path / 'missing_hidden.json').write_text(json.dumps({'series': ['AU|Animus Series'], 'volumes': []}))
    assert E.series_spelling788([('AU', _it('1', 'Animus Series #1')), ('EB', _it('2', 'Animus Series #1'))], {}) == 2
    assert {n for _, n in objs.values()} == {'Animus'} and calls == [('Animus Series', 'Animus')] * 2
    assert A.SERIES_ALIASES['AU'] == {'Other': 'Animus', 'Animus Series': 'Animus'} and A.canonical_series('AU', 'Animus Series', ['Ann Bee'])[0] == 'Animus'
    assert 'AU|Animus' in json.loads((tmp_path / 'missing_hidden.json').read_text())['series']
    assert E.series_spelling788([('AU', _it('1', 'Animus #1')), ('EB', _it('2', 'Animus #1'))], {}) == 0 and len(calls) == 2  # nothing left to do


def test_f818_kept_apart(monkeypatch, tmp_path):
    for a, b in ((_it('1', 'Saga X (chronological order) #1'), _it('2', 'Saga X #1')),          # two orders, same number on two books
                 (_it('1', 'Villains Series #1'), _it('2', 'Villains #1', author='Cy Dee')),     # another author's series
                 (_it('1', 'Villains Series #1', tags=['lock_series']), _it('2', 'Other #1'))):  # locked by the user
        n1, n2 = (x['media']['metadata']['seriesName'][:-3] for x in (a, b)); objs = {'a': ('AU', n1), 'b': ('AU', n2)}; calls = _setup(monkeypatch, tmp_path, objs)
        assert E.series_spelling788([('AU', a), ('AU', b)], {}) == 0 and not calls


def test_f821_hold(monkeypatch, tmp_path):
    objs = {'a': ('AU', 'Animus Series')}; calls = _setup(monkeypatch, tmp_path, objs); (tmp_path / 'series_names818.hold').write_text('x')
    assert E.series_spelling788([('AU', _it('1', 'Animus Series #1'))], {}) == 0 and not calls


def test_f821_gap_task_without_aliases(monkeypatch, tmp_path):
    asked = []; old = "Ranger's Apprentice (chronological order)"
    monkeypatch.setattr(A, 'SERIES_ALIASES', {}); monkeypatch.setattr(A, 'SERIES_ASINS', {old: {'BCHRON'}, 'Other': {'BX'}})
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('AU', 'rangers apprentice'): [{'name': "Ranger's Apprentice", 'lang': 'English', 'num': '1', 'title': 'The Ruins of Gorlan', 'asin': 'B1'}]})
    monkeypatch.setattr(A, 'SERIES_MEMBERS_FILE', str(tmp_path / 'm.json')); monkeypatch.setattr(A, 'REPORT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path))
    monkeypatch.setattr(A, 'LISTING_FAILED', set()); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', []); monkeypatch.setattr(A, 'BOOK_LANGUAGES', []); monkeypatch.setattr(A, 'prefetch_series_relationships', lambda *a: None)
    monkeypatch.setattr(A, 'series_members_full', lambda h, sa, c: asked.append(sa) or [{'asin': 'B1', 'title': 'The Ruins of Gorlan', 'num': '1'}])
    A.missing_in_series_task(); assert set(asked) == {'BCHRON'}


def test_f899_small_words(monkeypatch, tmp_path):  # 'Heroes Of Olympus': renamed once in every library, German names and locked books stay
    objs = {'a': ('AU', 'Heroes Of Olympus'), 'e': ('EB', 'Heroes Of Olympus')}; calls = _setup(monkeypatch, tmp_path, objs)
    assert E.series_spelling788([('AU', _it('1', 'Heroes Of Olympus #1')), ('EB', _it('2', 'Heroes Of Olympus #1'))], {}) == 2
    assert {n for _, n in objs.values()} == {'Heroes of Olympus'} and A.SERIES_ALIASES['EB'] == {'Heroes Of Olympus': 'Heroes of Olympus'}  # Audible's and older names lead to the new one
    assert A.canonical_series('AU', 'Heroes Of Olympus', ['Ann Bee'])[0] == A.canonical_series('AU', 'Heroes of Olympus', ['Ann Bee'])[0] == 'Heroes of Olympus'
    assert E.series_spelling788([('AU', _it('1', 'Heroes of Olympus #1')), ('EB', _it('2', 'Heroes of Olympus #1'))], {}) == 0 and len(calls) == 2
    de = _it('1', 'Krieg In Mittelerde #1'); de['media']['metadata']['language'] = 'German'; objs = {'a': ('AU', 'Krieg In Mittelerde')}; calls = _setup(monkeypatch, tmp_path, objs)
    assert E.series_spelling788([('AU', de)], {}) == 0 and not calls
    objs = {'a': ('AU', 'Heroes Of Olympus')}; calls = _setup(monkeypatch, tmp_path, objs)
    assert E.series_spelling788([('AU', _it('1', 'Heroes Of Olympus #1', tags=['lock_series']))], {}) == 0 and not calls


def test_f899_review(monkeypatch, tmp_path):
    objs = {'e': ('EB', 'Heroes Of Olympus')}; calls = _setup(monkeypatch, tmp_path, objs)  # an old alias to the wrong capitals (live 2026-12-22) follows
    A.SERIES_ALIASES['EB'] = {'Heroes of Olympus': 'Heroes Of Olympus', 'The Heroes Of Olympus Series': 'Heroes Of Olympus'}
    assert E.series_spelling788([('EB', _it('2', 'Heroes Of Olympus #1'))], {}) == 1 and calls == [('Heroes Of Olympus', 'Heroes of Olympus')]
    assert A.SERIES_ALIASES['EB'] == {'The Heroes Of Olympus Series': 'Heroes of Olympus', 'Heroes Of Olympus': 'Heroes of Olympus'}
    # undone in one library: stays, though the other library has the new capitals
    objs = {'a': ('AU', 'Heroes Of Olympus'), 'e': ('EB', 'Heroes of Olympus')}; calls = _setup(monkeypatch, tmp_path, objs)
    (tmp_path / 'merge_decisions.json').write_text(json.dumps({'series|AU|Heroes Of Olympus->Heroes of Olympus': {'action': 'undone'}}))
    assert E.series_spelling788([('AU', _it('1', 'Heroes Of Olympus #1')), ('EB', _it('2', 'Heroes of Olympus #1'))], {}) == 0 and not calls
    fr = _it('1', 'Rendez-vous A Paris #1'); fr['media']['metadata']['language'] = 'French'; objs = {'a': ('AU', 'Rendez-vous A Paris')}; calls = _setup(monkeypatch, tmp_path, objs)
    assert E.series_spelling788([('AU', fr)], {}) == 0 and not calls  # English names only
    assert E.series_small899('Rank A Hunters') == 'Rank A Hunters' and E.series_small899('Once Upon A Time') == 'Once Upon a Time' and E.series_small899('Outcast In Another World') == 'Outcast in Another World'
    (tmp_path / 'merge_decisions.json').unlink(); objs = {'a': ('AU', 'Heroes Of Olympus')}; calls = _setup(monkeypatch, tmp_path, objs); monkeypatch.setattr(A, 'DRY_RUN', True); al = json.dumps(A.SERIES_ALIASES)
    assert E.series_spelling788([('AU', _it('1', 'Heroes Of Olympus #1'))], {}) == 1 and not calls and objs['a'][1] == 'Heroes Of Olympus' and json.dumps(A.SERIES_ALIASES) == al
