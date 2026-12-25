"""F1910 - F1918 (2026-12-25, 200 foreign books of the pool on the raw-import bench): each rule with its real example and the books it must leave alone."""
import time
from collections import Counter
import abs_ratings as A, ebook_meta as E, first_proofs as FP, first_run as FR

E.A = A; FR.A = A


def test_f1910_german_titles_without_a_language():
    for t in ('Am Abend des Mordes', 'Eine Familie in Berlin - Paulas Liebe', 'Die Tote in der Bibliothek'): assert FR.german1392(t), t
    for t in ('In the Woods', 'An American Tragedy', 'Den of Thieves', 'Das Boot of the Dead', 'Maestra', 'War in Berlin'): assert not FR.german1392(t), t


def test_f1911_the_reader_is_no_author():
    w = {'Håkan Nesser': 9, 'Dietmar Bär': 1, 'Jeff Forshaw': 3, 'Stephen J. Dubner': 2, 'Brian Cox': 5, 'New Reader': 1, 'Gary Sinise': 1, 'Edoardo Ballerini': 1}
    r = {'Dietmar Bär': 6, 'Jeff Forshaw': 4, 'Stephen J. Dubner': 5, 'New Reader': 2, 'Gary Sinise': 4, 'Edoardo Ballerini': 9}
    def f(a, n, fo, hc=None, aud=(), text='', count=9, title='T', ours='T'):
        return FP.reader1911(a, n, fo, lambda x: w.get(x, 0), lambda x: r.get(x, 0), ours, {'title': title, 'count': count, 'authors': hc if hc is not None else a[:1]}, aud, text)
    HN = ['Håkan Nesser', 'Dietmar Bär']; B = ['Dietmar Bär']; assert f(HN, B, 'Håkan Nesser') == f(HN, B, 'Håkan Nesser', aud=['Håkan Nesser', 'Paul Berf - Translator']) == ['Håkan Nesser']
    assert f(['Brian Cox', 'Jeff Forshaw'], ['Jeff Forshaw'], 'Brian Cox') is None  # he has written elsewhere
    assert f(['Steven D. Levitt', 'Stephen J. Dubner'], ['Stephen J. Dubner'], 'Steven D. Levitt') is None
    assert f(['Håkan Nesser', 'New Reader'], ['New Reader'], 'Håkan Nesser') is None  # reads only one other book: no proof
    assert f(HN, B, 'Dietmar Bär') is None and f(HN, B, 'Somebody') is None and f(HN, HN, 'Håkan Nesser') is None  # the author reads as well
    assert f(['Gary Sinise', 'Marcus Brotherton'], ['Gary Sinise'], 'Marcus Brotherton', ['Marcus Brotherton']) is None  # never the first name
    # an unproven case keeps him: no record, an unrated one, another title, one that does not know the author
    assert FP.reader1911(HN, B, 'Håkan Nesser', lambda x: 1, lambda x: 9, 'T', None) is None and f(HN, B, 'Håkan Nesser', count=0) is None and f(HN, B, 'Håkan Nesser', title='T: And Other Stories') is None and f(HN, B, 'Håkan Nesser', ['Somebody']) is None
    assert f(HN, B, 'Håkan Nesser', aud=HN) is None and f(HN, B, 'Håkan Nesser', text='<p>By H&aring;kan. A story by Håkan Nesser &amp; Dietmar Bär.</p>') is None


def test_f1911_the_angel_of_rome():
    """Edoardo Ballerini wrote the story with Jess Walter and reads it: Hardcover 1118242 and Audible B09DTLXGM6 say so. The collection (Hardcover 559748) names Jess Walter alone."""
    a = ['Jess Walter', 'Edoardo Ballerini']; f = lambda hc, aud=(): FP.reader1911(a, a[1:], a[0], lambda x: 1, lambda x: 9, 'The Angel of Rome', hc, aud); by = lambda *p: [{'contribution': c, 'author': {'name': n}} for n, c in p]
    assert f({'title': 'The Angel of Rome', 'count': 3, 'authors': a, 'contributions': by((a[0], 'Author'), (a[1], 'Author'), (a[1], 'Narrator'))}) is None
    assert f({'title': 'The Angel of Rome', 'count': 3, 'authors': a[:1]}, a) is None and f({'title': 'The Angel of Rome: And Other Stories', 'count': 7, 'authors': a[:1]}) is None and f(None, a) is None
    assert f({'title': 'The Angel of Rome', 'count': 3, 'authors': a[:1], 'contributions': by((a[0], 'Author'), (a[1], 'Narrator'))}) == a[:1]  # Hardcover calls him the reader only


def test_f1911_only_with_hardcovers_record():
    src = open(A.__file__, encoding='utf-8').read(); i = src.index('FP.reader1911('); assert src.count('FP.reader1911(') == 1 and "hc_data.get('_cc_ok')" in src[i - 900:i] and 'title, hc_data, (aud_data or {})' in src[i:i + 300]


def test_f1912_the_main_series_counts_other_books():
    own = [('Kate Daniels: Wilmington Years', '1-2')]
    assert FP.parent1912('Kate Daniels', 3, own) and FP.parent1912('Kate Daniels: Wilmington Years', 3, [('Kate Daniels', '1')])
    assert not FP.parent1912('Kate Daniels', 2, own) and not FP.parent1912('Kate Daniels', None, own) and not FP.parent1912('Hidden Legacy', 3, own)
    assert not FP.parent1912('Kate Daniels', 3, [('Kate Daniels', '1')]) and not FP.parent1912('Kate Daniels', 3, [('Kate Daniels: Wilmington Years', '')])


def test_f1912_a_franchise_counts_its_own_way():
    p = FP.parent1912
    assert not p('Star Wars: The High Republic', 7, [('Star Wars: The High Republic', ''), ('Star Wars', '5')]) and not p('Star Wars: Thrawn Ascendancy', 2, [('Star Wars', '16')])  # 'The Rising Storm', 'Greater Good': the right books
    assert not p('Star Wars Legends', 0, [('Star Wars Legends: Fate of the Jedi', '5'), ('Star Wars Legends', '')])  # 'Allies'
    assert not p('Kate Daniels', 3, [('Kate Daniels: Wilmington Years', '1'), ('Kate Daniels', '')])  # ours without a number: nothing speaks against it


def hc(alts, name='Kate Daniels'):
    return {'id': 1, 'title': 'Magic Strikes', 'alternative_titles': alts, 'contributions': [{'author': {'name': 'Ilona Andrews'}}], 'ratings_count': 900, 'featured_series': {'position': 3, 'series': {'name': name}}}


def test_f1912_in_the_judgement(monkeypatch):
    monkeypatch.setattr(A, 'HC_CTX', {'lang': 'English', 'title': 'Magic Tides & Magic Claims'}, raising=False); t = 'Magic Tides & Magic Claims'
    ok = lambda b, s: A.hc_acceptable([t], ['Ilona Andrews'], b, 0.8, s)
    r = ok(hc([t]), [('Kate Daniels: Wilmington Years', '1-2')]); assert not r[0] and 'F1912' in r[2]
    monkeypatch.setattr(A, 'HC_CTX', {'lang': None, 'title': t}, raising=False); assert 'F1912' in ok(hc([t]), [('Kate Daniels: Wilmington Years', '1-2')])[2]  # a new book's file without a language
    assert 'F1912' in A.hc_acceptable([t], ['Ilona Andrews'], hc([]), 0.85, [('Kate Daniels: Wilmington Years', '1-2')], [t], pure=True)[2]  # found through an edition of that title
    assert 'F1912' not in str(ok(dict(hc([t]), title=t), [('Kate Daniels: Wilmington Years', '1-2')])[2])  # its own title fits


def test_f1913_shop_words_behind_a_series_name():
    c = E.clean_series818
    assert c('The Immortal Dracula series') == 'Immortal Dracula' and c('Zombie Road Book Series') == 'Zombie Road' and c('Flat Earth Series') == 'Flat Earth'
    assert c('The Power of Five Book Series') == 'Power of Five' and c('Big Book Series') == 'Big Book' and c('The Zombie Book Series') == 'Zombie Book' and c('Little Books Series') == 'Little Books'  # one word before 'Book': a name
    assert c('World series') == 'World series' and c('The Book Series') == 'The Book Series'
    for n in ("Moses Meredith Children's Book", 'The Little Black Book', 'The 100 Person Book', 'My Big Red Book'): assert c(n + ' Series') == n.removeprefix('The '), n  # the word belongs to the one before it
    assert c('The Vera Kelly Book Series') == 'Vera Kelly' and c('Bay Window Book Series', ['Bay Window Book One']) == 'Bay Window Book'  # a volume is called that


def names(*rows):
    out = {}
    for n, s, l, v in rows: out.setdefault((E.series_key732(n), s), {}).setdefault(n, Counter())[l] += v
    return out


NA = (('Night Angel (Deutsch)', 'weeks', 'german', 5), ('Night Angel', 'weeks', 'english', 7))


def test_f1914_the_library_s_name_in_this_language():
    f = lambda s, lang='german', nm=names(*NA, ('Night Angel', 'weeks', 'german', 1)), fo='': E.split_names1914(s, lang, ['Brent Weeks'], nm, fo)
    assert f([('Night Angel', '2')]) == [('Night Angel (Deutsch)', '2')]
    both = names(*NA, ('Night Angel', 'weeks', 'german', 1), ('Night Angel (Deutsch)', 'weeks', 'german', 1))
    for s in ([('Night Angel', '2'), ('Night Angel (Deutsch)', '')], [('Night Angel (Deutsch)', ''), ('Night Angel', '2')]): assert f(s, nm=both) == [('Night Angel (Deutsch)', '2')]
    assert f([('Night Angel', '2')], 'english', names(*NA, ('Night Angel', 'weeks', 'english', 1))) == [('Night Angel', '2')]
    two = [('Night Angel', '3'), ('Night Angel (Deutsch)', '2')]; assert f(two, nm=both) == two  # two numbers: nothing says which
    assert f([('Night Angel', '2')], '') == [('Night Angel', '2')]  # no language, nothing guessed
    assert f([('Night Angel', '2')], nm=names(*NA, ('Night Angel', 'weeks', 'german', 3))) == [('Night Angel', '2')]  # German books have the bare name too
    assert f([('Night Angel', '2')], nm=names(('Night Angel (Deutsch)', 'weeks', 'german', 1), ('Night Angel', 'weeks', 'german', 1))) == [('Night Angel', '2')]


def test_f1914_a_tag_nobody_else_has():
    own = ('Otto der Große (Deutsch)', 'tanner', 'german', 1); f = lambda nm, fo: E.split_names1914([(own[0], '1')], 'german', ['Rebecca Tanner'], names(own, *nm), fo)
    assert f((), 'Otto der Große') == [('Otto der Große', '1')]
    assert f((), 'Otto der Große (Deutsch)') == [(own[0], '1')] and f((), '') == [(own[0], '1')]
    assert f((('Otto der Große', 'tanner', 'english', 2),), 'Otto der Große') == [(own[0], '1')]  # a real split
    assert f((('Otto der Große (Deutsch)', 'tanner', 'german', 2),), 'Otto der Große') == [(own[0], '1')]


def test_f1914_audiobook_its_own_tag_is_no_split(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('L', 'planetside (english)'): [{'key': 'L_1', 'lang': 'English'}]}); f = lambda own=None: A.lang_split_name723('L', 'Planetside (English)', 'English', ['Michael Mammay'], own)
    assert f('L_1') is None and f() == f('L_2') == 'Planetside (English)'


def test_f1915_an_unrated_record_is_no_proof():
    k = E.person_key871; f = lambda r: FR.one_too_many1419(['Eric Wilson', 'Alex Kendrick', 'Stephen Kendrick'], ['Alex Kendrick', 'Stephen Kendrick'], 'Eric Wilson', 'fireproof', [], k, r)
    assert f(0) is None and f(None) is None and f(3) == ['Alex Kendrick', 'Stephen Kendrick']


def test_f1916_a_volume_label_is_no_title():
    f = lambda t, s, ft: E.title_rules743(t, [(s, '1')], {'path': f'/data/ebooks/A/{s}/01 - {ft}'}, ('A', ft))
    for t in ('The Convoluted Universe: Book One', 'The Convoluted Universe: Book One (The Convoluted Universe Book 1)'): assert f(t, 'The Convoluted Universe', 'Book One') is None, t
    assert f('Arcane Kingdom Online: Death Match', 'Arcane Kingdom Online', 'Death Match')[0] == 'Death Match'


def test_f1917_the_bracket_stays_cut(monkeypatch):
    f = lambda n: (monkeypatch.setattr(E, '_EB_NAMES741', {'harmony': Counter({'Harmony (Castle)': n})}), monkeypatch.setattr(E, '_EB_AUTH858', {'Harmony (Castle)': {'castle'}}),
                   E.series_fix732('It Takes a Psychic', ['Jayne Castle'], [('Harmony (Castle)', '17')], {}, {'harmony': n}, None, (), False, 'english', 'Harmony (Castle)', 17)[0])[2]
    assert f(1) == [('Harmony', '17')]
    assert f(3) is None  # two other e-books are called that: the library's name


def pages1918(monkeypatch, tmp_path, text, hc=None, audible=(), roles=('Kerrie Hughes', 'Kerrie L. Hughes'), file=('Jim Butcher',)):
    """An e-book new here and its audiobook, both by Jim Butcher alone; hc: Hardcover's people of the book [(name, role)], None = no Hardcover book known."""
    from test_f889_co_authors import _stock
    run, by, log = _stock(monkeypatch, tmp_path, ['Jim Butcher'], ['Jim Butcher'], list(file), text, roles=roles); by['1']['addedAt'] = time.time() * 1000; asked = []
    monkeypatch.setattr(A, 'SOURCE_STATE', {'a_2': {'aud': {'authors_raw': list(audible)}}}); monkeypatch.setattr(A, 'HARDCOVER_ENABLED', True); monkeypatch.setattr(A, 'HC_STATE', {})
    if hc is not None:
        A.HC_CACHE['e_1'] = {'id': 7}
        monkeypatch.setattr(E, 'hc_book759', lambda i: asked.append(i) or {'contributions': [{'contribution': r, 'author': {'name': n}} for n, r in hc]})
    E._OPF871['d']['1']['s'] = [None, None]
    return run, asked


def test_f1918_the_books_own_editor_and_with_authors(monkeypatch, tmp_path):
    P = lambda *l: ''.join(f'<p>{x}</p>' for x in l); JB = 'Jim Butcher'; both = lambda *n: [', '.join((JB, *n))] * 2
    ed = P('Rama Revealed', 'edited by Jim Butcher and Kerrie L. Hughes', 'Copyright © 2016 by Jim Butcher and Kerrie L. Hughes')
    run, asked = pages1918(monkeypatch, tmp_path, ed, [(JB, 'Editor'), ('Kerrie L. Hughes', 'Editor')]); assert run() == both('Kerrie L. Hughes') and run() == both('Kerrie L. Hughes') and asked == [7]
    # the library task ('role credit elsewhere') does not take her off again
    import abs_series as S; old = {'title': 'Rama Revealed', 'authors': [{'name': JB}, {'name': 'Kerrie L. Hughes'}]}; assert not A.guard867('e_1', {'authors': [{'name': JB}]}, old).get('authors')
    w = P('Rama Revealed', JB, 'with Mary Hartnett and Wendy W. Williams', 'Copyright © 2016 by Jim Butcher, Mary Hartnett, and Wendy W. Williams'); mw = ('Mary Hartnett', 'Wendy W. Williams')
    run, _ = pages1918(monkeypatch, tmp_path, w, [(JB, 'Author'), *((n, 'Contributor') for n in mw)], [JB, *mw, JB + ' - introduction'], mw); assert run() == both(*mw)
    run, _ = pages1918(monkeypatch, tmp_path, w, None, [JB, *mw], mw); assert run() == both(*mw)  # no Hardcover book: Audible names them


def test_f1918_no_foreword_translator_illustrator(monkeypatch, tmp_path):
    P = lambda *l: ''.join(f'<p>{x}</p>' for x in l); JB = 'Jim Butcher'; c = P('Rama Revealed', JB, 'Copyright © 2016 by Jim Butcher and Kerrie L. Hughes'); K = 'Kerrie L. Hughes'
    for role in ('Illustrator', 'Translator', 'Foreword'):
        run, asked = pages1918(monkeypatch, tmp_path, c, [(JB, 'Author'), (K, role)], file=(JB, K)); assert run() == [JB] * 2 and run() == [JB] * 2 and asked == [7], role  # asked once
        for t in (P('Illustrated by ' + K), P('Translated by ' + K), P('Foreword by ' + K)):
            run, _ = pages1918(monkeypatch, tmp_path, c + t, [(JB, 'Author'), (K, 'Contributor')], file=(JB, K)); assert run() == [JB] * 2, t
    run, asked = pages1918(monkeypatch, tmp_path, c, [(JB, 'Author')], file=(JB, K)); assert run() == [JB] * 2  # a role elsewhere, and nobody says anything about this book
    A.SOURCE_STATE['a_2']['aud']['authors_raw'] = [JB, K]; assert run() == [f'{JB}, {K}'] * 2 and asked == [7]  # Audible's answer came later
    run, _ = pages1918(monkeypatch, tmp_path, c, None, file=(JB, K)); assert run() == [JB] * 2
