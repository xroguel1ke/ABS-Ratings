"""F1246 ('Effi Briest' 1894 -> 1895, 'The Door into Summer' 1956 -> 1957): the magazine serial and the book, one year apart; Wikidata's own date decides together with Hardcover."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import year_source as YS
WD = [{'q': 'Q1', 'l': True, 'y': [1894], 's': [], 'dy': 1895, 'lb': ['effi briest']}]; ED = [1894] * 6 + [1895] * 8 + [1978]


def D(wd=WD, hy=1895, ol=None, ey=ED, **k): return YS.decide(wd, hy, ol, None, None, {'ey': ey, 'en': False, 'tr': False, **k}, '1894')[0]


def test_the_book():
    assert D() == 1895


@pytest.mark.parametrize('kw', [dict(hy=1894), dict(ey=[1894] * 8 + [1895] * 6), dict(ey=[1895] * 2), dict(wd=[{**WD[0], 'dy': 1896}]), dict(wd=[{k: v for k, v in WD[0].items() if k != 'dy'}]), dict(ln=True), dict(ol={'y': 1894})])
def test_wikidata_stays(kw):
    assert D(**kw) == 1894


def test_the_year_of_the_other_entry():
    """Review: the audiobook's own Hardcover answer has no year ('The Door into Summer'): with its own step 1957, with the stored answer 1956, in turn."""
    assert D(hy=None) == 1894
    assert YS.book_date1246(WD, 1894, None, None, {'ey': ED, 'hy': 1895}) == 1895 and YS.book_date1246(WD, 1894, None, None, {'ey': ED, 'hy': 1894}) is None


def test_both_editions_also_after_an_earlier_pair(monkeypatch, tmp_path):
    """Review: the e-book had taken 1894 over from the audiobook, its note called 1895 the wrong year - it would have stayed there for good."""
    import json
    import abs_ratings as A
    import ebook_meta as E
    md = lambda i, y, **k: ('l', {'id': i, 'path': f'/x/{i}', 'media': {'metadata': {'title': 'Effi Briest', 'authorName': 'Theodor Fontane', 'publishedYear': y, 'language': 'English', 'genres': []}, 'tags': list(k.get('tags', ())), **({'duration': 9} if i == 'a' else {})}})
    (tmp_path / 'year_pair877.json').write_text(json.dumps({'l_e': {'y': '1894', 'bad': '1895'}})); out = []; last = {('l_e', 'publishedYear'): {'source': 'year_pair877', 'old': '1895', 'new': '1894'}}
    for n, v in dict(HC_CACHE={'l_a': {'id': 5}, 'l_e': {'id': 5, 'y': 1895, 'ey': ED}}, YEAR_IMPRINT1107={}, YEAR_PAIR877={}, RESULTS={}, SOURCE_STATE={}, MANUAL_FIELDS={}, _UNDONE_VAL={}, SCRIPT_DIR=str(tmp_path), DRY_RUN=False, _EY840={}, HARDCOVER_ENABLED=False,
                     journal_last=lambda k, f: last.get((k, f)), hc_facts=lambda k: A.HC_CACHE.get(k) or {}).items(): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(YS, 'CACHE', {'l_a': {'wd': WD, 'sig': 's'}}); monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'imprint_pass1107', lambda *a: None); monkeypatch.setattr(E, 'lib_series_names732', lambda l: set())
    bk = [md('a', '1894'), md('e', '1894')]; monkeypatch.setattr(E, 'full', lambda i: next(b for _, b in bk if b['id'] == i))
    def upd(i, k, t, up, em, src, **kw): out.append((i, up['publishedYear'])); last[(k, 'publishedYear')] = {'source': src, 'old': em['publishedYear'], 'new': up['publishedYear']}; em.update(up); return True
    monkeypatch.setattr(A, 'abs_update', upd)
    E.year_pair_pass877(bk, False, {}); assert sorted(out) == [('a', '1895'), ('e', '1895')]
    out.clear(); E.year_pair_pass877(bk, False, {}); assert not out
    assert 'publishedYear' not in A.guard867('l_a', {'publishedYear': '1894'}, {'publishedYear': '1895', 'title': 'Effi Briest'}, 'Effi Briest', 'year_wikidata')
