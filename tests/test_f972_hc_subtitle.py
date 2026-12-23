"""F972: a subtitle only Hardcover has needs a word of its own in the book's text, folder or e-book; its copy in the e-book goes with it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
import pytest
WG = 'A bizarre chain of events begins when sixteen unlikely people gather for the reading of Samuel W. Westing\'s will.'
BLOCK = '─── Ratings &amp; Infos ───<br />Hardcover (8):<br /><a href="https://hardcover.app/books/tercera-muchacha" target="_blank">🏆</a> ⭐ 4.4 / 5 - Rating<br />───────────────<br />'


def test_f972_backed():
    assert not MF.sub_backed('Stories of Faith and Doubt from Atlantic Canada', WG, 'Humorous', 'Mystery') and not MF.sub_backed('Tercera Muchacha', 'Hercule Poirot meets a third girl.')
    assert MF.sub_backed('Neanderthal Life, Love, Death and Art', 'In Kindred, <b>Neanderthals</b> ...') and MF.sub_backed('The Last Castle Rock Story', 'The town of Castle Rock, Maine')
    assert MF.sub_backed('The Final Chapter', '', 'The Final Chapter') and MF.sub_backed('A Novel', 'x') and MF.sub_backed('An Epic Portal Fantasy', '', 'Fantasy')


def test_f972_german_links_and_entities():
    assert not MF.sub_backed('Morgen ist nicht immer Leben', 'Das ist nicht immer ihre Geschichte, aber sein Leben.')  # filler words prove nothing
    assert MF.sub_backed('Eine Reise nach München', 'Er zieht nach M&uuml;nchen.')
    assert not MF.sub_backed('Tercera Muchacha', 'Text <a href="https://x.org/tercera-muchacha">hier</a> https://x.org/tercera-muchacha')


def test_f972_fill():
    ok = lambda hs, text, desc='', folder='': A.hc_sub_ok697(hs, {'series': [], 'description': desc}, {'summary': text, 'meta_raw': {}, 'authors_raw': []}, 'English', 'The Westing Game', ['Ellen Raskin'], folder)
    assert ok('Stories of Faith and Doubt from Atlantic Canada', WG) is None and ok('A Puzzle About a Strange Will', WG + ' A puzzle mystery.') == 'A Puzzle About a Strange Will'
    assert A.hc_sub_unbacked972('Many Good Ratings', {'description': BLOCK + WG}, {'summary': WG}) and not A.hc_sub_unbacked972('Many Good Ratings', {}, {})  # the rating block is no text; no summary = no judgement
    assert ok('The Final Chapter', WG, folder='/data/media/books/audiobooks/Robert K. Massie/The Romanovs - The Final Chapter {X}') == 'The Final Chapter'


def lib(monkeypatch, books, journal, hc=None):
    """books: {id: (kind, folder, title, subtitle, description)}; the writes change them. -> (run(), writes)"""
    md = {i: {'title': t, 'subtitle': s, 'authorName': 'Agatha Christie', 'seriesName': '', 'description': d, 'genres': ['Mystery'], 'narratorName': ''} for i, (_, _, t, s, d) in books.items()}
    writes = []; root = {'a': '/data/media/books/audiobooks/', 'e': '/data/media/books/ebooks/'}
    row = lambda i: ('L' + books[i][0], {'id': i, 'path': root[books[i][0]] + books[i][1], 'media': {'tags': [], 'metadata': dict(md[i])}})
    monkeypatch.setattr(A, 'journal_last', lambda k, f: journal.get((k, f))); monkeypatch.setattr(A, 'HC_CACHE', hc or {})
    for n in ('RESULTS', 'SOURCE_STATE', 'GR_CACHE', 'MANUAL_FIELDS', '_UNDONE_VAL'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'lib_series_names732', lambda l: set()); monkeypatch.setattr(MF, 'STATE', {}); monkeypatch.setattr(MF, 'NO_NUMBER', set())
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': [], 'metadata': {**md[i], 'authors': [{'name': 'Agatha Christie'}], 'series': [], 'narrators': []}}}); monkeypatch.setattr(A, 'rw_json', lambda *a, **k: {})
    def upd(iid, key, title, up, old, source, **k):
        writes.append((iid, up)); journal[(key, 'subtitle')] = {'source': source, 'old': md[iid]['subtitle'], 'new': up['subtitle']}; md[iid].update(up); return True
    monkeypatch.setattr(A, 'abs_update', upd)
    def run():
        writes.clear(); MF.run(A, E, [row(i) for i in books if books[i][0] == 'e'], [row(i) for i in books if books[i][0] == 'a'], False, {}); return list(writes)
    return run, md


TG = {'a1': ('a', 'Agatha Christie/Poirot/35 - Third Girl {Hugh Fraser}', 'Third Girl', 'Tercera Muchacha', BLOCK + 'Hercule Poirot meets a third girl.'),
      'e1': ('e', 'Agatha Christie/Poirot/35 - Third Girl', 'Third Girl', 'Tercera Muchacha', 'Hercule Poirot meets a third girl.')}


@pytest.mark.parametrize('src', ['ebook_twin725', 'ebook_hc725'])
def test_f972_copy_in_the_ebook_is_no_proof_and_goes_too(monkeypatch, src):
    j = {('La_a1', 'subtitle'): {'source': 'hardcover_subtitle', 'old': None, 'new': 'Tercera Muchacha'}, ('Le_e1', 'subtitle'): {'source': src, 'old': None, 'new': 'Tercera Muchacha'}}
    run, md = lib(monkeypatch, TG, j)
    assert run() == [('a1', {'subtitle': ''}), ('e1', {'subtitle': ''})] and run() == []
    md['a1']['subtitle'] = 'Tercera Muchacha'  # a scan put the audio tag's subtitle back
    assert run() == [('a1', {'subtitle': ''})] and run() == []


def test_f972_copy_goes_a_run_later(monkeypatch):
    """A quick run writes only the audiobook."""
    j = {('La_a1', 'subtitle'): {'source': 'main_fields924', 'old': 'Tercera Muchacha', 'new': ''}, ('Le_e1', 'subtitle'): {'source': 'ebook_twin725', 'old': None, 'new': 'Tercera Muchacha'}}
    run, _ = lib(monkeypatch, {**TG, 'a1': (*TG['a1'][:3], '', TG['a1'][4])}, j)
    assert run() == [('e1', {'subtitle': ''})] and run() == []


def test_f972_not_ours_or_nothing_to_judge_by_stays(monkeypatch):
    H = {'source': 'hardcover_subtitle', 'old': None, 'new': 'Tercera Muchacha'}
    assert lib(monkeypatch, TG, {('La_a1', 'subtitle'): {**H, 'source': 'manual:web'}})[0]() == []
    assert lib(monkeypatch, {'a1': (*TG['a1'][:4], BLOCK)}, {('La_a1', 'subtitle'): dict(H)})[0]() == []  # only the rating block
    assert lib(monkeypatch, TG, {('La_a1', 'subtitle'): dict(H)})[0]() == []  # the e-book has this subtitle from its own file


@pytest.mark.parametrize('ebook, old', [(('The Final Chapter', None), None), (('The Romanovs', 'The Final Chapter'), 'The Final Chapter')])
def test_f972_romanovs(monkeypatch, ebook, old):
    """The e-book lies in another folder under another title: found by the Hardcover book - also after its title has become 'The Romanovs' and its subtitle the audiobook's."""
    b = {'a1': ('a', 'Robert K. Massie/The Romanovs {Geoffrey Howard}', 'The Romanovs', 'The Final Chapter', 'Nine skeletons in Siberia.'), 'e1': ('e', 'Robert K. Massie/The Romanovs/04 - The Romanovs', *ebook, 'Nine skeletons.')}
    j = {('La_a1', 'subtitle'): {'source': 'hardcover_subtitle', 'old': None, 'new': 'The Final Chapter'}, ('Le_e1', 'title'): {'source': 'ebook_twin725', 'old': old, 'new': ebook[0]}}
    if ebook[1]: j[('Le_e1', 'subtitle')] = {'source': 'ebook_twin725', 'old': None, 'new': ebook[1]}
    assert lib(monkeypatch, b, j, {'La_a1': {'id': 7}, 'Le_e1': {'id': 7}})[0]() == []


def test_f972_every_way_in_asks():
    """The second writer of 'hardcover_subtitle' (F669) and the e-books' Hardcover step ask, too."""
    d = os.path.dirname(os.path.abspath(A.__file__)); r = open(os.path.join(d, 'abs_ratings.py'), encoding='utf-8').read(); e = open(os.path.join(d, 'ebook_meta.py'), encoding='utf-8').read()
    at = r.index("elif hs669_ and nb_sub_"); assert 'hc_sub_unbacked972(hs669_' in r[at:at + 700] and 'sub_dropped672(key, hs669_)' in r[at:at + 700]
    at = e.index('hs = A.hc_subtitle_fill666(hc'); assert 'MF.sub_backed(hs' in e[at:at + 2500] and 'A.sub_dropped672(key, hs)' in e[at:at + 2500]
