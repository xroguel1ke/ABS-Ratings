import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import abs_ratings as A, ebook_meta as E
E.A = A
NAMES = [f'Person {c}{c.lower()}' for c in 'ABCDEFGH']; LIST = ', '.join(NAMES); NOW = int(time.time() * 1000)


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setattr(A, 'hc_query', lambda *a, **k: 1 / 0); monkeypatch.setattr(A, 'HC_STATE', dict(A.HC_STATE, disabled=None)); monkeypatch.setattr(A, 'HC_PREFETCH', {1: {}}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(E, '_AUDIO_BY750', {})


def _eds(monkeypatch, langs):
    """Hardcover's answer: {year: language} -> the list of the years asked."""
    asked = []
    def q(query, v=None):
        y = int(query.split('_gte:"')[1][:4]); asked.append(y); l = langs.get(y, 'x')
        return None if l is None else {'editions': [] if l == 'x' else [{'release_date': f'{y}-01-01', 'language': {'language': l}}]}
    monkeypatch.setattr(A, 'hc_query', q); return asked


def _book(years, tags=(), **kw):
    return {'id': 1, 'title': 'T', 'release_year': min(years), 'editions': [{'release_date': f'{y}-01-01'} for y in years], 'cached_tags': {'Genre': [{'tag': t, 'count': 9} for t in tags]}, **kw}


# ---- F828
def test_light_novel_keeps_the_original_edition(monkeypatch):
    r = A.hc_result(_book([2017, 2018, 2018, 2018, 2026], ['Light Novel']), 'x'); assert r['year'] == 2017 and 'year_raw' not in r  # Spice and Wolf 19
    r = A.hc_result(_book([2017, 2018, 2018, 2018, 2026]), 'x'); assert (r['year'], r['year_raw']) == (2018, 2017)
    assert A.hc_own_year828(r, None, True) == 2017 and A.hc_own_year828(r) == 2018  # the library's genre says so
    _eds(monkeypatch, {2017: 'Japanese'}); assert E.hc_year767(r, {'language': 'English', 'genres': ['Light Novel'], 'publishedYear': '2018'}) == '2017'


def test_a_recording_of_the_lone_year_proves_it():
    r = A.hc_result(_book([2021, 2022, 2022, 2022]), 'x')
    assert A.hc_own_year828(r, 2021) == 2021 and A.hc_own_year828(r, 2022) == 2022 and A.hc_own_year828(None) is None
    assert A.hc_fill_year(dict(r, id=None), 2021, True, False, 'English') == 2021


def test_library_pass_does_not_move_a_real_lone_year(monkeypatch, tmp_path):
    r = A.hc_result(_book([2017, 2018, 2018, 2018, 2026]), 'x'); monkeypatch.setattr(A, 'HC_CACHE', {}); e = A.hc_cache_entry('k', r); assert (e['y'], e['yr']) == (2018, 2017)
    monkeypatch.setattr(A, 'HC_CACHE', {'k': e}); monkeypatch.setattr(A, 'DONE690', set()); monkeypatch.setattr(A, 'REPORT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'ONLY_ITEMS', None); monkeypatch.setattr(A.YS, 'ENABLED', True)
    monkeypatch.setattr(A.YS, 'LIBRARY_WRITES', True); monkeypatch.setattr(A.YS, 'wd_backfill809', lambda: 0); monkeypatch.setattr(A.YS, 'save', lambda: None); monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    monkeypatch.setattr(A.net_guard, 'any_down', lambda: False); monkeypatch.setattr(A.YS, 'cached', lambda k: {}); monkeypatch.setattr(A.YS, 'lookup', lambda *a, **k: ({'wd': [], 'ol': {'y': 2018}}, False)); wrote = []
    for cur in ('2017', '2020'):
        monkeypatch.setattr(A, 'LISTING690', {'k': {'id': 'i', 'title': 'T', 'authors': ['A B'], 'year': cur, 'tags': [], 'added': 0}}); A.year_backfill690(lambda i, k, t, up, *a: wrote.append((cur, up)) or True)
    assert wrote == [('2020', {'publishedYear': '2018'})]


def test_announced_editions_say_nothing():
    y = time.localtime().tm_year
    assert A.hc_lone_year828(y, [y, y + 1, y + 1, y + 1]) == y and E.first_year828([y, y + 1, y + 1, y + 1]) == y


def test_lone_foreign_edition_is_the_original(monkeypatch):
    hc = {'id': 1, 'year': 1937, 'edition_years': [1937, 2021, 2021, 2021, 2021, 2022]}; em = {'language': 'English', 'genres': []}  # How Do You Live?
    asked = _eds(monkeypatch, {1937: 'Japanese'}); assert E.hc_year767(hc, em) is None and asked == [1937]
    _eds(monkeypatch, {1937: 'English'}); assert E.hc_year767(hc, em) == '2021'
    _eds(monkeypatch, {1937: None}); n = A.HC_STATE.get('no_answer828', 0); assert E.hc_year767(hc, em) is None and A.HC_STATE['no_answer828'] == n + 1
    r = A.hc_result(_book([2019, 2020, 2020, 2020]), 'x'); _eds(monkeypatch, {2019: 'Swedish'}); assert not A.hc_year_language_ok(r, 2020, 'English')
    assert A.hc_year_language_ok(r, 2020, 'German')


# ---- light novels, e-books
def test_light_novel_year_never_later_and_empty_only_from_an_original(monkeypatch):
    em = {'language': 'English', 'genres': ['Light Novel'], 'publishedYear': '2014'}; hc = {'id': 1, 'year': 2019, 'edition_years': [2019] * 4}
    assert E.hc_year767(hc, em) is None and E.hc_year767(hc, dict(em, publishedYear='2020')) == '2019'  # Mushoku Tensei 21
    _eds(monkeypatch, {2019: 'English'}); assert E.hc_year767(hc, dict(em, publishedYear='')) is None  # Solo Leveling 8
    _eds(monkeypatch, {2019: 'Japanese'}); assert E.hc_year767(hc, dict(em, publishedYear='')) == '2019'


# ---- F827
def test_translator_unknown_is_no_year(monkeypatch):
    monkeypatch.setattr(A, 'HC_CACHE', {'k': {'id': 7, 'y': 2020, 'ey': [2020] * 4}}); em = {'language': 'English', 'genres': []}
    n = A.HC_STATE.get('no_answer828', 0); assert E.hc_year827('k', em) is None and A.HC_STATE['no_answer828'] == n + 1  # not asked / no answer
    monkeypatch.setattr(A, 'HC_PREFETCH', {7: {'contributions': [{'contribution': 'Translator'}]}}); assert E.hc_year827('k', em) is None
    monkeypatch.setattr(A, 'HC_PREFETCH', {7: {}}); assert E.hc_year827('k', em) == '2020'


def test_year_set_by_the_user(monkeypatch):
    monkeypatch.setattr(E, 'twin_year766', lambda *a: ('2001', 'year_wikidata', '')); monkeypatch.setattr(A, 'abs_update', lambda *a, **k: 1 / 0)
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {'k': {'publishedYear': {'value': ''}}}); assert not E.year_step766('i', 'k', {'title': 'T', 'publishedYear': ''}, set(), '/p')


# ---- F826
def _it(i, title, au=LIST, tags=(), path=None): return ('L', {'id': i, 'path': path or f'/b/ebooks/A/S/{title}', 'media': {'tags': list(tags), 'metadata': {'title': title, 'authorName': au}}})


def test_names():
    for a, b in (('John Smith, Jr.', 'John Smith Jr.'), ('King, Martin Luther, Jr.', 'Martin Luther King Jr.'), ('Smith, Jr.', ''), ('John Smith, PhD', 'John Smith'), ('Smith, John, M.D.', 'John Smith'),
                 ('Peter Singer and Jane Doe', ''), ('Oxford University Press', ''), ('Unknown Author', ''), ('SINGER, PETER', ''), ('peter singer', ''), ('Inwood, Michael.', 'Michael Inwood'), ('Ayer, A. J.', 'A. J. Ayer'),
                 ('van der Berg, Jan', 'Jan van der Berg'), ('Le Guin, Ursula K.', 'Ursula K. Le Guin'), ("O'Brien, Tim", "Tim O'Brien"), ('Jean-Paul Sartre', 'Jean-Paul Sartre'), ('Liu Cixin', 'Liu Cixin'), ('김 영하', '김 영하')):
        assert E.person826(a) == b, a


def test_split_anthology_keeps_its_authors():
    assert not E.series_authors826([_it(str(n), f'Dangerous Women Part {n}') for n in (1, 2, 3)]) and not E.series_authors826([_it(x, f'Warriors {x}') for x in ('1', '2', 'III')])
    assert len(E.series_authors826([_it(x, x) for x in ('Marx', 'Hume', 'Paul')])) == 3


def _run(monkeypatch, al, opf, state=None, faulty=()):
    read, wrote, rev = [], [], {}
    monkeypatch.setattr(E, 'read_opf731', lambda i: read.append(i) or i); monkeypatch.setattr(E, 'parse_opf731', lambda i: dict({'title': ''}, **opf[i]))
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {'title': i, 'authors': []}}}); monkeypatch.setattr(E, 'review758', lambda k, kind, r, t=None: rev.__setitem__(k, r))
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: wrote.append((i, [x['name'] for x in up['authors']])) or True)
    return E.own_authors826(al, False, {}, state, faulty), read, wrote, rev


def test_wrong_file_locked_book_two_people(monkeypatch):
    al = [_it('1', 'Marx'), _it('2', 'Hume', tags=['lock_authors']), _it('3', 'Paul'), _it('4', 'Kant'), _it('5', 'Karl Barth')]
    opf = {'1': {'authors': ['Singer, Peter & Doe, Jane']}, '4': {'title': 'Cooking for Beginners', 'authors': ['Some Cook']}, '5': {'authors': ['Karl Barth']}}
    done, read, wrote, rev = _run(monkeypatch, al, opf, {}, {'L_3'})
    assert read == ['1', '4', '5'] and wrote == [('1', ['Peter Singer', 'Jane Doe'])] and [i['id'] for _, i in done] == ['1'] and rev['L_4'] and rev['L_5'] and 'L_2' not in rev


def test_file_without_a_name_is_not_read_in_every_run(monkeypatch):
    al = [_it(x, x) for x in ('Marx', 'Hume', 'Paul')]; opf = {x: {'authors': []} for x in ('Marx', 'Hume', 'Paul')}; state = {'Marx': {'t': 1}, 'Hume': {'t': 1}}
    assert len(_run(monkeypatch, al, opf, state)[1]) == 3
    assert _run(monkeypatch, al, opf, state)[1] == ['Paul'] and 'Paul' not in state  # a new book stays new for the state


def test_audiobook_with_the_same_list(monkeypatch):
    al = [_it(x, x) for x in ('Marx', 'Hume', 'Paul')]; monkeypatch.setattr(E, '_AUDIO_BY750', {('marx', 'aa'): [('AU', _it('a', 'Marx')[1])], ('__folder__', 'x'): ('AU', _it('b', 'Z', 'X Y')[1])})
    _, read, wrote, rev = _run(monkeypatch, al, {}); assert not read and not wrote and len(rev) == 3 and all(rev.values())


# ---- the whole run
class _World:
    """One e-book library in memory: listing, single items, writes (as ABS keeps them)."""
    def __init__(self, mp, tmp, its, cache, prefetch=None):
        self.its, self.log, self.asked, self.done = {i['id']: i for _, i in its}, [], [], []; self.tmp = tmp
        mp.setattr(A, 'SCRIPT_DIR', str(tmp)); mp.setattr(A, 'EBOOK_FAULTS_FILE', str(tmp / 'faults.json')); mp.setattr(A, 'LIBRARY_IDS', []); mp.setattr(A, 'HARDCOVER_ENABLED', True)
        mp.setattr(A, 'HC_CACHE', cache); mp.setattr(A, 'HC_PREFETCH', {}); mp.setattr(A, 'hc_backlog_used', lambda: False); mp.setattr(A, 'user_year666', lambda *a: False)
        mp.setattr(A, 'hc_prefetch', lambda ks: self.asked.append(list(ks)) or A.HC_PREFETCH.update(prefetch or {})); mp.setattr(A, 'abs_update', self.update)
        mp.setattr(E, 'items', lambda lid: [dict(i) for i in self.its.values()] if lid == 'L' else []); mp.setattr(E, 'full', self.full); mp.setattr(E, 'plan_links', dict); mp.setattr(E, 'load_year_journal', dict)
        mp.setattr(E, 'audio_waiting799', lambda: False); mp.setattr(__import__('ebook_content'), 'night', lambda now=None: False); mp.setattr(E, 'isbn_pub_step755', lambda *a: True); mp.setattr(E, 'cover_due765', lambda *a: False)
        for f in ('verify_matches771', 'cover_check763', 'cover_step742', 'genre_step761', 'hidden_swap738', 'fields_step733', 'twin_step', 'genre_audible825', 'series_spelling788', 'spelling_pass790', 'prefetch819', 'save_hc760', 'tags_step752', 'series_step732'):
            mp.setattr(E, f, lambda *a, **k: None)
        mp.setattr(E, 'hc_step', lambda lid, iid, st: self.done.append(iid)); mp.setitem(sys.modules, 'stock_check', None)

    def full(self, i): m = self.its[i]['media']; return {'path': self.its[i]['path'], 'media': {'tags': m['tags'], 'metadata': dict(m['metadata'], authors=[{'name': a} for a in m['metadata']['authorName'].split(', ')])}}

    def update(self, i, k, t, up, *a, **kw):
        self.log.append((i, up)); m = self.its[i]['media']['metadata']; self.its[i]['updatedAt'] = int(time.time() * 1000) + 9000
        if 'authors' in up: m['authorName'] = ', '.join(x['name'] for x in up['authors'])
        m.update({f: v for f, v in up.items() if f != 'authors'}); kw['written'].update(up) if kw.get('written') is not None else None; return True

    def run(self, **kw): self.log, self.asked, self.done = [], [], []; return E.run_task(A, ['L'], str(self.tmp / 'state.json'), **kw)


def _state(tmp, ids, **kw): A.rw_json(str(tmp / 'state.json'), {i: dict({'t': NOW, 'sv': E.SERIES_VERSION732, 'iv': E.ISBN_VERSION755, 'hv': E.HC_VERSION740}, **kw) for i in ids})


def _yit(i, tags=(), **m): it = _it(i, f'Book {i}', 'Jane Doe', tags); it[1]['media']['metadata'].update({'language': 'English', 'genres': ['Fantasy'], 'publishedYear': ''}, **m); return it


def test_run_years_once(monkeypatch, tmp_path):
    ey = {'y': 2020, 'ey': [2020] * 4}
    w = _World(monkeypatch, tmp_path, [_yit('a'), _yit('b'), _yit('c', ['lock_all']), _yit('d')], {f'L_{i}': {'id': n, **ey} for n, i in enumerate('abcd', 1)}, {1: {}, 2: {'contributions': [{'contribution': 'Translator'}]}, 3: {}})
    _state(tmp_path, 'abcd'); w.run(); assert w.log == [('a', {'publishedYear': '2020'})] and w.asked == [['L_a', 'L_b', 'L_c', 'L_d']]
    w.run(); assert not w.log and not w.asked  # refused, locked, no answer: nothing asked again at once
    s = A.rw_json(str(tmp_path / 'state.json')); assert NOW - s['b']['ya'] < 86400000 < NOW - s['d']['ya'] and 'ya' not in s['a'] and s['c']['ya']


def test_run_asks_the_translator_for_every_book_without_a_year(monkeypatch, tmp_path):
    w = _World(monkeypatch, tmp_path, [_yit('a')], {'L_a': {'id': 1, 'y': 2020, 'ey': [2020] * 4}}, {1: {}}); _state(tmp_path, 'a', sv=0)  # in the sweep for another reason
    w.run(); assert w.asked == [['L_a']] and w.log == [('a', {'publishedYear': '2020'})]


def test_run_authors_then_the_book_again_then_nothing(monkeypatch, tmp_path):
    al = [_it(x, x) for x in ('Marx', 'Hume', 'Paul', 'Kant')]
    for _, i in al: i['media']['metadata']['publishedYear'] = '2000'
    w = _World(monkeypatch, tmp_path, al, {}); _state(tmp_path, ('Marx', 'Hume', 'Paul', 'Kant')); read = []
    monkeypatch.setattr(E, 'read_opf731', lambda i: read.append(i) or i); monkeypatch.setattr(E, 'parse_opf731', lambda i: {'title': i, 'authors': ['Singer, Peter'] if i == 'Marx' else []})
    w.run(); assert w.log == [('Marx', {'authors': [{'name': 'Peter Singer'}]})] and w.done == ['Marx'] and len(read) == 4
    r = A.rw_json(str(tmp_path / 'ebook_review.json')); assert {k.split('|')[0] for k in r if k.endswith('|authors')} == {'L_Hume', 'L_Paul', 'L_Kant'}
    w.run(); assert not w.log and not w.done and len(read) == 4 and len(A.rw_json(str(tmp_path / 'ebook_review.json'))) == len(r)


def test_run_review_entries_survive_when_nothing_is_due(monkeypatch, tmp_path):
    al = [_it(x, x) for x in ('Marx', 'Hume', 'Paul')]
    for _, i in al: i['media']['metadata']['publishedYear'] = '2000'
    w = _World(monkeypatch, tmp_path, al, {}); _state(tmp_path, ('Marx', 'Hume', 'Paul'))
    monkeypatch.setattr(E, 'read_opf731', lambda i: i); monkeypatch.setattr(E, 'parse_opf731', lambda i: {'title': i, 'authors': []})
    w.run(); assert not w.done and len(A.rw_json(str(tmp_path / 'ebook_review.json')) or {}) == 3
