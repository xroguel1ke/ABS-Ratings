"""F1780 - F1786: the other book's publisher after a repair, a series counted backwards, cover lines as series names, foreword writers, the author as publisher of an old book, pitches as subtitles."""
import io, json, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
import series_proofs as SP
from test_f924_main_fields import AU, EB, lib as _lib

lib = _lib


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr(A, '_LIB_NF756', {'_loaded': True, AU: False, EB: False}); monkeypatch.setattr(A, 'SERIES_ALIASES', {}); SP.STATE.clear(); A._SWAPPED1780.clear(); yield; SP.STATE.clear(); A._SWAPPED1780.clear()


def says(*ser): return {'meta_raw': {'series': [{'name': n, 'part': q} for n, q in ser]}}


def run(lib): lib.out.clear(); SP.run(A, E, lib.list(EB), lib.list(AU), False, {}); return {(k, f): v for k, f, v in lib.out}


def hc(k, s): A.RESULTS.setdefault(k, {'status': None, 'compare': {}})['compare']['Reihe'] = ['', '', s]


# ---- F1780
def test_f1780_the_repair_takes_the_publisher_too(monkeypatch):
    opf = lambda x='', a='Dakota Krout': f'<dc:title>Unmapped</dc:title><dc:creator opf:role="aut">{a}</dc:creator>{x}'
    md = {'title': 'Awaken from a Dream', 'authors': [{'name': 'Yoshikazu Takeuchi'}], 'publisher': 'Seven Seas Entertainment', 'narrators': [], 'asin': None, 'series': []}; out = []
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': dict(md), 'tags': []}}); monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, old, src: out.append(up) or True); monkeypatch.setattr(E, 'A', A)
    it = lambda: {'id': 'i', 'path': '/data/media/books/ebooks/Dakota Krout/The Completionist Chronicles/13 - Unmapped', 'media': {'metadata': {'title': 'Awaken from a Dream', 'authorName': 'Yoshikazu Takeuchi'}}}
    def go(x): monkeypatch.setattr(E, 'read_opf731', lambda i: x); out.clear(); assert E.repair_from_opf731('L', it(), False); return out[0]
    assert go(opf())['publisher'] == '' and 'narrators' not in go(opf()) and 'asin' not in go(opf())
    assert go(opf('<dc:publisher>Mountaindale Press</dc:publisher>'))['publisher'] == 'Mountaindale Press'
    md.update(authors=[{'name': 'Dakota Krout'}], narrators=['X'], asin='B0'); u = go(opf()); assert 'publisher' not in u and u['narrators'] == [] and u['asin'] == ''  # another volume of the author: mostly the same house


def rows(*b):
    return [('L', {'id': i, 'media': {'metadata': {'title': i, 'authorName': a, 'publisher': p}}}) for i, a, p in b]


def test_f1780_what_an_earlier_repair_left(monkeypatch):
    monkeypatch.setattr(E, 'A', A); f = lambda *b, **sw: (monkeypatch.setattr(A, 'journal_last', lambda k, f: None), A._SWAPPED1780.clear(), A._SWAPPED1780.update({f'L_{k}': v for k, v in sw.items()}), set(MF.swap_left1780(A, E, rows(*b))))[-1]
    foe = ('p', 'Jim Butcher', 'Roc')
    assert f(('w5', 'Pirateaba', 'Roc'), ('w6', 'Pirateaba', 'Roc'), foe, w5=['Jim Butcher'], w6=['Jim Butcher']) == {'L_w5', 'L_w6'}  # one remainder is no witness for the other
    assert not f(('w5', 'Pirateaba', 'Roc'), foe)                                                                                 # never repaired
    assert not f(('w5', 'Pirateaba', 'Roc'), ('w1', 'Pirateaba', 'Roc'), foe, w5=['Jim Butcher'])                                  # the author's own house, too
    assert not f(('g', 'J.S. Morin', 'Magical Scrivener Press'), foe, g=['John Walker'])                                          # nobody proves it is the other's
    yen = [(f's{i}', 'Reki Kawahara', 'Yen On') for i in range(5)]
    assert f(('s', 'Reki Kawahara', 'Hunan Fine Arts Publishing House'), *yen, s=['Kawahara Reki']) == {'L_s'} and not f(('s', 'Reki Kawahara', 'Hunan Fine Arts Publishing House'), *yen[:4], s=['Kawahara Reki'])
    assert not f(('s', 'Reki Kawahara', 'Kadokawa'), *yen, ('z', 'Somebody Else', 'Kadokawa'), s=['Kawahara Reki'])


def test_f1780_the_journal_says_whose_record_it_was():
    e = lambda f, s, old=(): A.swap_note1780({'key': 'L_x', 'field': f, 'source': s, 'old': [{'name': a} for a in old]})
    e('authors', 'ebook_opf731', ['Jim Butcher']); e('publisher', 'spelling790'); assert A._SWAPPED1780 == {'L_x': ['Jim Butcher']}
    e('publisher', 'ebook_isbn_pub755'); assert not A._SWAPPED1780  # a source has written the publisher since


# ---- F1781
def woolsey(lib, **kw):
    s = 'Woolsey-Ferriday'; a = lib.add(AU, 'l', 'Lilac Girls', ['M. H. Kelly'], [(s, '3')], asin='B0L', year='2016', aud=says((s + ' [chronological order]', '3'), (s + ' [published order]', kw.get('publ', '1'))))
    b = lib.add(EB, 'r', 'Lost Roses', ['M. H. Kelly'], [(s, '2')], year='2019'); c = lib.add(EB, 'f', 'Sunflower Sisters', ['M. H. Kelly'], [(s, '1')], year=kw.get('year', '2021')); hc(b, 'Lilac Girls #2'); hc(c, kw.get('hc', 'Lilac Girls #3')); return a, b, c


def test_f1781_a_series_counted_backwards(lib):
    a, b, c = woolsey(lib); assert run(lib) == {(a, 'series'): [('Woolsey-Ferriday', '1')], (c, 'series'): [('Woolsey-Ferriday', '3')]}
    assert not run(lib) and set(SP.STATE) == {a, c}
    A.abs_update('l', a, 'Lilac Girls', {'series': [{'name': 'Woolsey-Ferriday', 'sequence': '3'}]}, lib.md(a), 'audible_meta'); assert lib.md(a)['series'][0]['sequence'] == '1'


@pytest.mark.parametrize('kw', [{'publ': '2'}, {'hc': 'Woolsey-Ferriday #1'}, {'hc': ''}, {'year': '2017'}, {'year': None}])
def test_f1781_one_doubt_and_it_stays(lib, kw): woolsey(lib, **kw); assert not run(lib)


# ---- F1782
def hell(lib, *hcs, line="A Novel from Hell's Library"):
    ks = [lib.add(AU, f'h{i}', t, ['A. J. Hackwith'], [(line, str(i))], asin=f'B0{i}', aud=says((line, str(i)))) for i, t in enumerate(('The Library of the Unwritten', 'The Archive of the Forgotten', 'The God of Lost Words'), 1)]
    e = lib.add(EB, 'e1', 'The Library of the Unwritten', ['A. J. Hackwith'], [(line, '1')])
    for k, h in zip(ks, hcs): hc(k, h)
    return *ks, e


def test_f1782_the_line_on_the_cover_is_no_series(lib):
    ks = hell(lib, "Hell's Library #1", "Hell's Library #2"); r = run(lib)
    assert r == {(k, 'series'): [("Hell's Library", q)] for k, q in zip(ks, ('1', '2', '3', '1'))} and not run(lib) and len(SP.STATE) == 4
    A.abs_update('h1', ks[0], 'The Library of the Unwritten', {'series': [{'name': "A Novel from Hell's Library", 'sequence': '1'}]}, lib.md(ks[0]), 'audible_meta'); assert [s['name'] for s in lib.md(ks[0])['series']] == ["Hell's Library"]
    assert A.SERIES_ALIASES == {AU: {"A Novel from Hell's Library": "Hell's Library"}, EB: {"A Novel from Hell's Library": "Hell's Library"}}
    A.abs_update('h1', ks[0], 'The Library of the Unwritten', {'series': [{'name': "A Novel from Hell's Library", 'sequence': '1'}]}, lib.md(ks[0]), 'manual:web'); assert lib.md(ks[0])['series'][0]['name'].startswith('A Novel')  # yours


@pytest.mark.parametrize('hcs', [("Hell's Library #1",), ("Hell's Library #1", "Hell's Library #3"), ("Hell's Library #1", "The Hell's Library Saga #2"), ('Unwritten #1', 'Unwritten #2'), ("A Tale from Hell's Library #1", "A Tale from Hell's Library #2")])
def test_f1782_no_proof(lib, hcs): hell(lib, *hcs); assert not run(lib)


# ---- F1783
def epub(first, own='Ben Macintyre'):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('a.opf', f'<dc:title>A Spy Among Friends</dc:title><dc:creator>{own}</dc:creator>'); z.writestr('c1.html', '<p>Afterword by nobody we know. John le Carré once wrote ...</p>'); z.writestr('z.html', f'<html><head><title>x</title></head><body><h1>{first}</h1><p>‘God’</p></body></html>')
    return b.getvalue()


@pytest.fixture
def spy(lib, monkeypatch):
    kept = {}; au = ['Ben Macintyre', 'John le Carré']; a = lib.add(AU, 'a', 'A Spy Among Friends', au, asin='B0', aud={'authors_raw': au}); e = lib.add(EB, 'e', 'A Spy Among Friends', au); lib.add(EB, 'o', 'A Legacy of Spies', au[1:]); A.HC_CACHE[e] = {'id': 7}
    monkeypatch.setattr(E, 'answer_get855', lambda k: kept.get(k)); monkeypatch.setattr(E, 'answer_put855', lambda k, d, **x: kept.update({k: d})); monkeypatch.setattr(E, 'night1190', lambda: True); monkeypatch.setattr(E, 'fresh1190', lambda it: False)
    monkeypatch.setattr(E, 'kept_roles1351', lambda i: (['Ben Macintyre'], None)); f = {'b': epub('Afterword</h1><h2>John le Carré')}; f['kept'] = kept; f['a'], f['e'] = a, e
    monkeypatch.setattr(A, 'abs_session', type('S', (), {'get': lambda self, u, timeout=0: type('R', (), {'status_code': 200 if f['b'] else 404, 'content': f['b']})()})()); return f


def test_f1783_the_writer_of_the_afterword(lib, spy):
    assert run(lib) == {(spy['a'], 'authors'): ['Ben Macintyre'], (spy['e'], 'authors'): ['Ben Macintyre']} and not run(lib)
    A.abs_update('a', spy['a'], 'A Spy Among Friends', {'authors': [{'name': 'Ben Macintyre'}, {'name': 'John le Carré'}]}, lib.md(spy['a']), 'audible_meta'); assert len(lib.md(spy['a'])['authors']) == 1
    spy['kept'].clear(); assert not run(lib) and len(SP.STATE) == 2  # the kept answer is gone: that says nothing


def test_f1783_no_proof(lib, spy, monkeypatch):
    for b in (epub('Chapter One</h1><p>John le Carré'), epub('Afterword</h1><h2>John le Carré', 'Ben Macintyre</dc:creator><dc:creator>John le Carré'), epub('Afterword</h1><h2>John le Carréson')): spy['kept'].clear(); spy['b'] = b; assert not run(lib)
    spy['kept'].clear(); spy['b'] = b''; assert not run(lib) and not spy['kept']  # no file: asked again
    spy['b'] = epub('Afterword</h1><h2>John le Carré'); monkeypatch.setattr(E, 'kept_roles1351', lambda i: (['Ben Macintyre', 'John le Carré'], None)); assert not run(lib) and not spy['kept']
    monkeypatch.setattr(E, 'kept_roles1351', lambda i: (['Ben Macintyre'], None)); lib.its.pop('o'); assert not run(lib) and not spy['kept']  # a pen name: no file is read


# ---- F1785
def test_f1785_the_author_himself(monkeypatch):
    monkeypatch.setattr(E, 'A', A); bl = MF.blocks1164([(f'978034542{i:03d}0', 'Ballantine Books', i) for i in range(5)]); f = lambda y, p='Jeff Shaara', i='9780345422477': MF.self_house1785(E, {'publishedYear': y, 'publisher': p, 'authorName': 'Jeff Shaara'}, i, 99, bl)
    assert f('1996') and not f('2013') and not f(None) and not f('1996', 'Ballantine Books') and not f('1996', i='') and not f('1996', i='9781943363117')


def test_f1785_neither_comes_back(monkeypatch):
    for s in (MF.SRC_SWAP1780, MF.SRC_SELF1785):
        monkeypatch.setattr(A, 'journal_last', lambda k, f: {'source': s, 'old': 'Roc', 'new': ''} if f == 'publisher' else None); assert MF.market_back1240(A, 'l_x', 'Roc') and not MF.market_back1240(A, 'l_x', 'Ace')


# ---- F1786
def test_f1786_a_pitch_is_no_subtitle():
    for s in ('A Beloved Anthology of Fantasy Stories—Magic, Wizardry, and Dragons', 'The classic that inspired the beloved animated film', 'Enter a world of cosy fantasy and heart-stopping romance'): assert MF.clean_subtitle(s, 'X', []) == ''
    for s in ('A LitRPG Adventure', 'Tenth Anniversary Special Edition', 'The Cosmere Collection', 'A Cosy Collection of Legends & Lattes Short Stories', 'Inspired by an Idea from Siobhan Dowd', 'The Beloved World of Trees', 'The Story That Inspired a Nation', 'Enter Hamlet'): assert MF.clean_subtitle(s, 'X', []) == s


# ---- second review: a new volume takes nothing back
LINE, NAME = "A Novel from Hell's Library", "Hell's Library"


def test_f1781_a_fourth_volume_leaves_the_order(lib):
    a, b, c = woolsey(lib); run(lib); lib.add(EB, 'n', 'A Fourth One', ['M. H. Kelly'], [('Woolsey-Ferriday', '4')], year='2024'); assert not run(lib) and set(SP.STATE) == {a, c}
    lib.add(AU, 'n0', 'Not Numbered', ['M. H. Kelly'], [('Woolsey-Ferriday', None)]); assert not run(lib) and set(SP.STATE) == {a, c}


@pytest.mark.parametrize('name,q,h', [(NAME, '4', ''), (LINE, '4', 'Hell\'s Library #3.5'), (LINE, None, "Hell's Library #4"), (LINE, '4', 'The Unwritten Cycle #4')])
def test_f1782_a_new_volume_joins_the_settled_name(lib, name, q, h):
    hell(lib, "Hell's Library #1", "Hell's Library #2"); run(lib); k = lib.add(AU, 'h4', 'A New One', ['A. J. Hackwith'], [(name, q)], asin='B04', aud=says((LINE, q or '')))
    if h: hc(k, h)
    assert run(lib) == ({} if name == NAME else {(k, 'series'): [(NAME, q)]}) and not run(lib) and len(SP.STATE) == (4 if name == NAME else 5)


def test_f1782_some_volumes_have_the_right_name_already(lib):
    hell(lib, "Hell's Library #1", "Hell's Library #2"); e = lib.add(EB, 'e9', 'The Archive of the Forgotten', ['A. J. Hackwith'], [(LINE, '2'), (NAME, '2')]); lib.add(EB, 'e8', 'The God of Lost Words', ['A. J. Hackwith'], [(NAME, '3')])
    r = run(lib); assert len(r) == 5 and r[e, 'series'] == [(NAME, '2')] and not run(lib)


@pytest.mark.parametrize('title,author,q', [('Another Book', 'Some One', '9'), ('Another Book', 'A. J. Hackwith', '2')])
def test_f1782_the_name_belongs_to_other_books(lib, title, author, q): hell(lib, "Hell's Library #1", "Hell's Library #2"); lib.add(EB, 'x', title, [author], [(NAME, q)]); assert not run(lib)


def test_f1783_a_joint_author_who_wrote_the_afterword_as_well(lib, spy):
    b = io.BytesIO(spy['b'])
    with zipfile.ZipFile(b, 'a') as z: z.writestr('t.html', '<h1>A Spy Among Friends</h1><p>Ben Macintyre</p><p>&amp;</p><p>John le Carré</p>')
    spy['b'] = b.getvalue(); assert not run(lib)


def test_f1786_a_true_story_behind_a_film_stays():
    for s in ('The True Story That Inspired the Movie', 'The Incredible True Story That Inspired the Major Motion Picture'): assert not MF.blurb993(s)
    assert MF.blurb993('The Beloved Novel That Inspired the Major Motion Picture')


def test_a_damaged_entry_is_left_out(lib, tmp_path):
    ok = {'t': 'x', 'was': [[LINE, '1']], 'now': [[NAME, '1']], 'by': []}
    (tmp_path / SP.FILE).write_text(json.dumps({'l_1': {**ok, 'ren': {LINE: NAME}}, 'l_2': {**ok, 'ren': {LINE: None}}, 'l_3': {**ok, 'ren': [1]}, 'l_4': ok})); SP.load(A); assert set(SP.STATE) == {'l_1', 'l_4'} and A.SERIES_ALIASES == {'l': {LINE: NAME}}
    (tmp_path / SP.FILE).write_text('{"l_1": '); SP.load(A); assert SP.STATE == {}
