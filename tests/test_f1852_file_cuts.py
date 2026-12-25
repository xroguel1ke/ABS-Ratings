"""F1852 ('The Plains of Passage': 28 pieces of about 70 minutes, the book has 45 chapters): pieces of a file are called 'Part N', real chapters of equal length stay 'Chapter N'."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
PLAINS = [4232, 4212, 4230, 4204, 4232, 4200, 4207, 4207, 4213, 4227, 4227, 4202, 4212, 4193, 4230, 4213, 4204, 4210, 4228, 4202, 4195, 4197, 4229, 4212, 4206, 4196, 4196, 4223]


def L(lens, word='Chapter', a=1):
    out, t = [], 0.0
    for i, x in enumerate(lens): out.append({'id': i, 'start': t, 'end': t + x, 'title': f'{word} {i + a}'}); t += x
    return out


@pytest.fixture(autouse=True)
def audible(monkeypatch):
    lists = {'B0BOOK': 45, 'B0SAME': 28, 'B0NEAR': 26}; monkeypatch.setattr(A, '_AUDCH698', [{**{k: {'aud': [[[i, 1, 'x'] for i in range(n)], 0, 0]} for k, n in lists.items()}, 'B0NONE': {'aud': None}}]); monkeypatch.setattr(A, 'CH_BOOK1251', {}); monkeypatch.setattr(A, 'AUD_COUNT1852', {})


def names(chs, asin='B0BOOK', lang=None): A.CH_BOOK1251['k'] = (lang, 'A Book', set(), asin); return [c['title'] for c in A.chapter_names1251('k', chs)]


def test_the_book():
    c = L(PLAINS); assert names(c) == [f'Part {i}' for i in range(1, 29)] and names(L(PLAINS, 'Kapitel')) == [f'Teil {i}' for i in range(1, 29)] and names(L(PLAINS, 'Kapitel'), lang='English')[0] == 'Part 1'
    new = A.chapter_names1251('k', c); assert [(x['start'], x['end']) for x in new] == [(x['start'], x['end']) for x in c] and A.chapter_names1251('k', new) is new and c[0]['title'] == 'Chapter 1'
    assert names(L([3600.0] * 10 + [900.0]))[-1] == 'Part 11'                                                   # the rest at the end


@pytest.mark.parametrize('lens, asin', [(PLAINS, 'B0SAME'), (PLAINS, 'B0NEAR'), (PLAINS, 'B0NONE'), (PLAINS, 'B0OTHER'), (PLAINS, None), (PLAINS[:7], 'B0BOOK'), ([1000, 1100, 1210] * 9, 'B0BOOK'), ([1000.0] * 9 + [1500.0], 'B0BOOK')],
                         ids=['Audible has as many', 'nearly as many', 'no list', 'never asked', 'no ASIN', 'few', 'not equal', 'a long last one'])
def test_stays(lens, asin): c = L(lens); assert names(c, asin) == [x['title'] for x in c]


def test_only_plain_numbers_from_one():
    for c in (L(PLAINS, a=2), L(PLAINS, 'Track'), [dict(x, title=x['title'] + ': A Name') for x in L(PLAINS)], L(PLAINS)[:-1] + [dict(L(PLAINS)[-1], title='Epilogue')]): assert names(c) == [x['title'] for x in c]
    assert A.chapter_names1251('k', []) == [] and A.chapter_names1251('unknown', c := L(PLAINS)) is c


def test_the_decision_about_the_chapters_is_the_same():
    a = L(PLAINS); b = [dict(c, title=f'Part {i}') for i, c in enumerate(a, 1)]; assert A.chapters_poor(a, sum(PLAINS)) == A.chapters_poor(b, sum(PLAINS))


def test_what_is_written(monkeypatch):
    out = []; monkeypatch.setattr(A, 'journal_change', lambda *a, **k: out.append(a)); monkeypatch.setattr(A, 'undone_before', lambda *a: False); monkeypatch.setattr(A, 'journal_last', lambda *a: None); monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(A, 'CH_WRITTEN1251', set())
    A.CH_BOOK1251['k'] = (None, 'A Book', set(), 'B0BOOK'); assert A.abs_set_chapters('i', 'k', 'A Book', L(PLAINS), [], 'chapter_check') and out[-1][5][0]['title'] == 'Part 1'   # what F721 takes from a replaced file
    new = A.clean_chapters1251('i', 'k', 'A Book', L(PLAINS)); assert new[27]['title'] == 'Part 28' and out[-1][6] == A.CH_NAMES1251 and A.clean_chapters1251('i', 'k', 'A Book', new) is new
    assert A.abs_set_chapters('i', 'k', 'A Book', L(PLAINS), new, 'manual') and out[-1][5][0]['title'] == 'Chapter 1'                                                       # yours stays


def test_a_new_import_whose_list_was_asked_a_moment_ago(monkeypatch):
    """The list of a new book is not in chapter_check's cache yet: the run's own answer counts, else the pieces were embedded as chapters."""
    class R: status_code = 200; json = staticmethod(lambda: {'chapters': [{'startOffsetMs': i * 1000, 'lengthMs': 1000, 'title': f'Chapter {i}'} for i in range(45)]})
    monkeypatch.setattr(A.requests, 'get', lambda *a, **k: R); monkeypatch.setattr(A, 'throttle', lambda *a, **k: None); assert names(L(PLAINS), 'B0NEW')[0] == 'Chapter 1'
    A.audible_chapters('B0NEW', None); assert names(L(PLAINS), 'B0NEW')[0] == 'Part 1'


def test_back_when_audible_has_as_many(monkeypatch):
    out = []; monkeypatch.setattr(A, 'abs_set_chapters', lambda i, k, t, new, old, src: out.append((new, src)) or True); a = L(PLAINS); names(a); b = A.chapter_names1251('k', a)
    last = {'source': A.CH_NAMES1251, 'old': a, 'new': b}; monkeypatch.setattr(A, 'journal_last', lambda *x: last); assert A.clean_chapters1251('i', 'k', 'A Book', b) is b and not out      # still 45
    A.CH_BOOK1251['k'] = (None, 'A Book', set(), 'B0SAME'); c = A.clean_chapters1251('i', 'k', 'A Book', b); assert [x['title'] for x in c] == [x['title'] for x in a] and out[-1][1] == A.CH_NAMES1251
    last = {'source': A.CH_NAMES1251, 'old': b, 'new': c}; assert A.clean_chapters1251('i', 'k', 'A Book', c) is c and len(out) == 1                                                       # no swing
    last = {'source': 'chapter_check', 'old': a, 'new': b}; assert A.clean_chapters1251('i', 'k', 'A Book', b) is b                                                                        # the file's own 'Part'
