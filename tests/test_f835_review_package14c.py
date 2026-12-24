"""Review of package 14c (F833 - F835), 2026-12-22."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
EM = {'title': 'T', 'language': 'English', 'publishedYear': None, 'authors': [{'name': 'A B'}], 'genres': []}


def _y(mp, ey, ay, ol=None, wd=()):
    mp.setattr(A, 'HC_CACHE', {'k': {'id': 7, 'ey': ey, 'y': ey[0]}}); mp.setattr(A, 'HC_PREFETCH', {7: {'contributions': []}})
    mp.setattr(E, '_AUDIO_HC833', {'7': {'title': 'T', 'publishedYear': str(ay), 'language': 'English'}})
    mp.setattr(A.YS, 'cached', lambda k: {} if wd is None else {'wd': list(wd), 'ol': {'y': ol} if ol else None})


def test_year_not_sure(monkeypatch):
    f = lambda cur=None: E.twin_hc_year833('k', dict(EM, publishedYear=cur), ask=False)
    _y(monkeypatch, [2009, 2010, 2010, 2010, 2010, 2011, 2011], 2010, ol=2011); assert f('2015') is None and f() is None  # Rise of Empire
    _y(monkeypatch, [2009, 2010, 2010, 2010, 2010, 2011, 2011], 2010, ol=2010); assert f('2015') == '2010'
    _y(monkeypatch, [1995] * 3 + [2001] * 3, 1995); assert f('2001') is None and f() is None  # Cosmology
    _y(monkeypatch, [1959] * 37 + [1966] * 23, 1959); assert f() is None  # Flowers for Algernon: story / novel
    _y(monkeypatch, [2009] * 16 + [2010] * 8 + [2011] * 3 + [2020], 2009); assert f('2010') is None and f('2011') == '2009'  # Horns
    _y(monkeypatch, [2005] + [2006] * 17, 2006); assert f('2005') is None and f('2004') == '2006' and f() == '2006'  # The Pale Horseman


def test_full_step_asks_wikidata_first(monkeypatch):
    hc = {'id': 7, 'edition_years': [1936] * 5, 'contributions': []}; w = []
    monkeypatch.setattr(E, 'twin_year766', lambda *a: (None, None, '')); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True)
    monkeypatch.setattr(A, 'user_year666', lambda *a: False)
    _y(monkeypatch, [1936] * 5, 1936, wd=None); assert not E.year_step766('i', 'k', dict(EM, publishedYear='2008'), set(), '/x', hc) and not w
    _y(monkeypatch, [1936] * 5, 1936); assert E.year_step766('i', 'k', dict(EM, publishedYear='2008'), set(), '/x', hc) and w == [{'publishedYear': '1936'}]


def _twin(mp, te, ta):
    mp.setattr(A, 'HC_CACHE', {'L_a': {'id': 7}, 'k': {'id': 7}}); mp.setattr(E, '_AUDIO_HC833', {}); mp.setattr(E, '_AUDIO_ITEM834', {})
    md = lambda t: {'title': t, 'authorName': 'A B', 'language': 'German'}
    E.index_hc833([('L', {'id': 'a', 'media': {'metadata': md(ta)}})]); return E.hc_twin834('k', md(te))


def test_never_a_part_beside_the_whole(monkeypatch):
    assert not _twin(monkeypatch, 'Die Zwerge Sammelband', 'Die Zwerge') and not _twin(monkeypatch, 'Die Zwerge', 'Die Zwerge: Gesamtausgabe')
    assert not _twin(monkeypatch, 'Dune: Part One', 'Dune') and not _twin(monkeypatch, 'Dune: Part One', 'Dune: Part Two')
    assert _twin(monkeypatch, 'Dune: Part One', 'Dune - Part One') and _twin(monkeypatch, 'Die Zwerge', 'Die Zwerge')


def _hc_step(mp, lang='English'):
    """hc_step on a book without subtitle whose audiobook is known by TITLE only (another folder, another Hardcover id)."""
    w = []; em = {'title': 'Reaper Man', 'authors': [{'name': 'Terry Pratchett'}], 'language': 'English', 'genres': ['Fantasy'], 'series': [], 'description': ''}
    aud = ('L', {'id': 'a', 'media': {'metadata': {'title': 'Reaper Man', 'authorName': 'Terry Pratchett', 'language': lang, 'genres': ['Fantasy']}}})
    mp.setattr(E, '_AUDIO_BY750', {(E.core_title('Reaper Man'), 'pratchett'): [aud]}); mp.setattr(E, '_CTX759', {}); mp.setattr(E, '_AUDIO_ITEM834', {})
    mp.setattr(E, 'full', lambda i: {'path': '/x/y', 'media': {'metadata': dict(em), 'tags': []}}); mp.setattr(A, 'HC_CACHE', {})
    mp.setattr(E, 'hc_match762', lambda *a: ({'id': 9, 'title': 'Reaper Man'}, True, 'sure match')); mp.setattr(E, 'review758', lambda *a: None)
    mp.setattr(A, 'hc_subtitle_fill666', lambda *a: 'A Novel of Time and Harvest'); mp.setattr(A, 'build_description', lambda *a, **kw: ''); mp.setattr(E, 'year_step766', lambda *a: True)
    mp.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True); E.hc_step('E', 'e', {}); return w


def test_title_twin_blocks_the_fill_too(monkeypatch):
    assert not any('subtitle' in u for u in _hc_step(monkeypatch))  # was written here and taken away by twin_step, in every run
    assert any(u.get('subtitle') == 'A Novel of Time and Harvest' for u in _hc_step(monkeypatch, 'German'))  # an audiobook of another language says nothing


def test_your_own_subtitle_stays(monkeypatch):
    w = []; md = {'title': 'Mort', 'authors': [{'name': 'T P'}], 'authorName': 'T P', 'language': 'English', 'genres': ['Fantasy'], 'series': []}
    f = {'e': dict(md, subtitle='My Words'), 'a': dict(md, subtitle='')}
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': dict(f[i]), 'tags': []}}); monkeypatch.setattr(A, 'RESULTS', {'L_a': {'status': 'ok'}})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: w.append(up) or True); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {'L_e': {'subtitle': {}}})
    by = {(E.core_title('Mort'), 'p'): [('L', {'id': 'a', 'media': {'metadata': md}})]}; run = lambda: E.twin_step('L', {'id': 'e', 'path': '/x', 'media': {'metadata': f['e']}}, {}, by, {}, {}, False, {})
    run(); assert not w
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {}); run(); assert w == [{'subtitle': ''}]


def _run(mp, tmp_path, status='ok', twin=None, sub='Le faucheur', year=lambda *a, **k: None, late=False):
    """run_task over one known e-book beside its audiobook -> (state entry, twin_step calls, year steps). late: with F1092's pass at the end of the run, the audiobook has a genre more; else only the look at the start."""
    md = lambda **k: {'title': 'Reaper Man', 'authorName': 'Terry Pratchett', 'authors': [{'name': 'Terry Pratchett'}], 'language': 'English', 'genres': ['Fantasy'], 'publishedYear': '2008', **k}
    lib = {'A': [{'id': 'a', 'path': '/m/audiobooks/Terry Pratchett/Reaper Man', 'media': {'metadata': md(**({'genres': ['Fantasy', 'LitRPG']} if late else {})), 'tags': []}}], 'E': [{'id': 'e', 'path': '/m/ebooks/Terry Pratchett/Reaper Man', 'media': {'metadata': md(subtitle=sub), 'tags': []}}]}
    sf = tmp_path / 'state.json'; calls, ys = [], []
    if not sf.exists(): sf.write_text(json.dumps({'e': {'t': int(time.time() * 1000) + 10 ** 8, 'sv': E.SERIES_VERSION732, 'iv': E.ISBN_VERSION755, 'hv': E.HC_VERSION740}}))
    for k, v in {'LIBRARY_IDS': ['A'], 'EBOOK_LIBRARY_IDS': ['E'], 'SCRIPT_DIR': str(tmp_path), 'EBOOK_FAULTS_FILE': str(tmp_path / 'f.json'), 'CHANGES_FILE': str(tmp_path / 'c.jsonl'), 'RESULTS': {'A_a': {'status': status}},
                 'HC_CACHE': {'A_a': {'id': 7}, 'E_e': {'id': 7}}, 'HARDCOVER_ENABLED': False, 'DRY_RUN': True}.items(): mp.setattr(A, k, v)
    (tmp_path / 'c.jsonl').write_text('')
    mp.setattr(E, 'items', lambda l: lib[l]); mp.setattr(E, 'full', lambda i: next(x for v in lib.values() for x in v if x['id'] == i)); mp.setattr(E, 'audio_waiting799', lambda: False)
    for n in 'snapshot803 genre_audible825 text_audible829 fill_audio812 verify_matches771 cover_check763 cover_step742 series_spelling788 spelling_pass790 hidden_swap738 genre_step761 tags_step752 fields_step733 series_step732 file_faults folder_faults758 own_authors826'.split():
        mp.setattr(E, n, lambda *a, _n=n, **k: {} if 'faults' in _n else [] if _n == 'own_authors826' else None)
    if not late: mp.setattr(E, 'twin_pass1092', lambda *a, **k: 0); mp.setattr(E, 'twin_due1092', lambda *a, **k: '')
    mp.setattr(E, 'cover_due765', lambda *a: False); mp.setattr(E, 'folder_mismatch', lambda *a: ''); mp.setattr(E, 'twin_hc_year833', year)
    mp.setattr(E, 'year_step766', lambda *a, **k: ys.append(1) or True)
    mp.setattr(E, 'twin_step', twin or (lambda *a, **k: calls.append(1))); E.run_task(A, ['E'], str(sf), max_books=5)
    return json.loads(sf.read_text())['e'], calls, ys


def test_noted_only_when_the_step_ran(monkeypatch, tmp_path):
    def down(*a, **k): raise OSError('ABS does not answer')
    assert 'tw' not in _run(monkeypatch, tmp_path, twin=down)[0]  # was noted before: never looked at again
    s, c, _ = _run(monkeypatch, tmp_path); assert s.get('tw') and len(c) == 1
    assert not _run(monkeypatch, tmp_path)[1]  # once


def test_f1092_a_full_run_with_nothing_else_to_do_brings_it_in_line(monkeypatch, tmp_path):
    s, c, _ = _run(monkeypatch, tmp_path, sub=None, late=True); assert len(c) == 1 and 'tg' not in s and 'tw' not in s  # a test run notes nothing


def test_audiobook_without_result_is_not_noted(monkeypatch, tmp_path):
    s, c, _ = _run(monkeypatch, tmp_path, status='no_ratings_yet'); assert 'tw' not in s and not c
    assert len(_run(monkeypatch, tmp_path)[1]) == 1  # as soon as it is ok


def test_year_settled_by_another_rule_is_not_asked_in_every_run(monkeypatch, tmp_path):
    y = lambda *a, **k: '1991'  # the folder audiobook's PROVEN year is 2008: year_step766 leaves it, the candidate stays
    s, _, ys = _run(monkeypatch, tmp_path, sub=None, year=y); assert len(ys) == 1 and s.get('ya')
    assert not _run(monkeypatch, tmp_path, sub=None, year=y)[2]
