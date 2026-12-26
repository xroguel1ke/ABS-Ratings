"""F2430 - F2438: Audible alone names an e-book's series, the bare world is none, German series words, a title that is only its series, subtitles in the title, two volumes of one title, translators as authors."""
import pytest
import abs_ratings as A, abs_series as Q, ebook_meta as E, first_credits as FC, main_fields as MF


@pytest.fixture(autouse=True)
def _own(monkeypatch): monkeypatch.setattr(E, 'A', A); E._HELD1323.clear(); yield; E._HELD1323.clear()


def P(t, *s, **k): return {'title': t, 'series': [{'title': n, 'sequence': q} for n, q in s], **k}


def test_f2430_one_numbered_series():
    f = E.audible_series2430
    assert f([P('Söldnermagier', ('Magie zum Anheuern', '1'))], 'Söldnermagier') == ('Magie zum Anheuern', '1')
    assert f([P('Die rätselhaften Honjin-Morde', ('Kosuke Kindaichi', '1'))], 'Die rätselhaften Honjin-Morde', ('Detective Kosuke Kindaichi', 1)) == ('Kosuke Kindaichi', '1')
    assert f([P('Paladin of Souls', ('X Saga', '3'))], 'Paladin of Souls', ('Other', 2)) is None  # Hardcover has another number
    assert f([P('Know No Fear', ('The Horus Heresy', '19'))], 'Know No Fear', ('Warhammer 40,000', None)) is None
    assert f([P('Other', ('S', '1'))], 'Mine') is None and f([P('Mine: More', ('S', '1'))], 'Mine') is None  # the whole title


@pytest.mark.parametrize('t,s', [('The Picture of Dorian Gray', [('Contested Classics', '')]), ('Pollyanna', [('Pollyanna', '1')]), ('Mentats of Dune', [('Schools of Dune', '2'), ('The Dune Sequence', '5')]), ('The Spread', [('Spread Books', '1-6')]),
                                 ('My Dear Henry', [('Remixed Classics', '6')]), ('Dooku', [('Star Wars', '9')]), ('Tino Hanekamp über Nick Cave', [('KiWi Musikbibliothek', '3')]), ('Magische Tiere', [('Schule (Hörspiele)', '1')]), ('Warboss', [('Warhammer 40,000', '3')])])
def test_f2430_no_series(t, s): assert E.audible_series2430([P(t, *s)], t) is None


def test_f2430_folder_and_place():
    p = [P('Zwei', ('Reihe X', '2'))]; assert E.audible_series2430(p, 'Zwei', None, '3') is None and E.audible_series2430(p, 'Zwei', None, '2') == ('Reihe X', '2')
    assert E.audible_series2430(p, 'Zwei', ask=lambda n, q: True) is None


def test_f2430_library_name(monkeypatch):
    E._HELD1323.update({'the expanse': {'1': {('leviathan wakes', 'english')}, '2': {('calibans krieg', 'german')}}}); monkeypatch.setattr(E, 'lib_series_names732', lambda l: {'the expanse'}); monkeypatch.setattr(E, 'own_names869', lambda l, s: s)
    assert E.lib_place2430('l', 'The Expanse-Serie', '1', 'Leviathan erwacht', 'German') == ('the expanse', False)  # the English volume takes no place from the German one
    assert E.lib_place2430('l', 'The Expanse-Serie', '2', 'Ein anderes Buch', 'German')[1] is True


def test_f2430_turn(monkeypatch):
    monkeypatch.setattr(A, 'library_fiction756', lambda l: l == 'f'); monkeypatch.setattr(E, '_same_twin', lambda *a: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a: None); now = 400 * 86400000
    it = {'id': 'x', 'path': '/b/ebooks/A/T', 'media': {'metadata': {'title': 'T'}}}
    assert E.due2430('f', it, {}, now) and not E.due2430('nf', it, {}, now) and not E.due2430('f', it, {'as': now - 1}, now)
    it['media']['metadata']['seriesName'] = 'S #1'; assert not E.due2430('f', it, {}, now)


def test_f2431_bare_world(): assert [Q.genre_row2323(x) for x in ('Warhammer 40,000', 'Warhammer 40k', 'Warhammer 40.000', 'Ciaphas Cain: Warhammer 40,000', 'Warhammer Chronicles')] == [True, True, True, False, False]


def test_f2432_german_words(): assert E.same_series859('The Expanse-Serie', 'The Expanse') and not E.same_series859('Merle-Zyklus', 'Marlene')


def test_f2433_label_only():
    f = E.label_only2433
    assert f('28 Summers-1 28 Summers', [('28 Summers', '1')], '28 Summers', '1', '28 Summers') == '28 Summers'
    assert f('Legend, Colorado Vol. 1', [('Legend, Colorado', '1')], 'Legend, Colorado', '1', 'Legend') == 'Legend'
    assert f('Red Rising Saga: Volume Four', [('Red Rising Saga', '4')], 'Red Rising Saga', '4', 'Golden Son') == 'Golden Son'
    k = "Konosuba: God's Blessing on This Wonderful World!"; assert f(k + ', Vol. 12', [(k, '12')], k, '12', 'Konosuba') == ''  # a light novel's own form
    assert f('Red Rising Saga: Volume Four', [], 'Red Rising Saga', '3', 'Golden Son') == '' and f('Hell Mode: Volume 5', [('Hell Mode', '5')], 'Hell Mode', '5', 'ヘルモード') == ''


def test_f2434_split():
    f = MF.split2434; t = 'War: How Conflict Shaped Us'
    assert f(t, t, [], 'English') == ('War', 'How Conflict Shaped Us') and f(t, 'War', [], 'English') is None and f(t, t, [('S', '1')], 'English') is None
    assert f('Human Evolution: Revised Edition', 'Human Evolution: Revised Edition', [], 'English') is None and f('Anne Frank: The Diary of a Young Girl', 'The Diary of a Young Girl', [], 'English') is None


def test_f2435_two_volumes_of_one_title(monkeypatch):
    E._HELD1323.update({'star trek - enterprise: relaunch': {'6': {(E.core_title('The Romulan War'), 'english')}}}); s = [{'name': 'Star Trek - Enterprise: Relaunch', 'sequence': '5'}]
    assert E.mate2435('The Romulan War', s, 'English') and not E.mate2435('Another', s, 'English') and not E.mate2435('The Romulan War', [{'name': s[0]['name'], 'sequence': '6'}], 'English')
    monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: False); hc = {'title': "The Romulan War: Beneath the Raptor's Wing", 'subtitle': "Beneath the Raptor's Wing"}
    assert E.hc_sub1411(hc, 'The Romulan War', s, 'English', ['Michael A. Martin'], [], 'War with Romulus.') == "Beneath the Raptor's Wing"
    E._HELD1323.clear(); assert E.hc_sub1411(hc, 'The Romulan War', s, 'English', ['Michael A. Martin'], [], 'War with Romulus.') == ''


@pytest.mark.parametrize('aud,want', [('Medicine and What Matters in the End', 1), ('A Novel', 0), (None, 0)])
def test_f2436_two_witnesses(monkeypatch, aud, want):
    t = 'Being Mortal'; it = {'id': 'x', 'path': '/b/ebooks/Atul Gawande/Being Mortal', 'media': {'metadata': {'title': t, 'language': 'English'}}}; out = []
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'id': 1, 't': t + ': Medicine and What Matters in the End'}); monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: False); monkeypatch.setattr(A, 'journal_last', lambda *a: None)
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': {'title': t, 'language': 'English', 'authors': [{'name': 'Atul Gawande'}], 'series': [], 'description': ''}, 'tags': []}})
    monkeypatch.setattr(E, '_same_twin', lambda *a: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a: None); monkeypatch.setattr(A, 'sub_dropped672', lambda *a: False)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, ti, up, em, src, **kw: out.append((up, src)) or True)
    assert E.write2436('l', it, [{'title': t, 'subtitle': aud}], False, {}) is bool(want) and out == ([({'subtitle': 'Medicine and What Matters in the End'}, 'ebook_sub2436')] if want else [])


def test_f2437_translator_abroad():
    f = FC.abroad2437; n = ['Michael A. Singer', 'Thomas Görden']
    assert f(n, n[0], [n[0]], lambda x: x == n[1]) == [n[1]] and f(n, n[0], [n[0]], lambda x: False) == [] and f(n, n[0], n, lambda x: True) == [] and f(n, 'Another', [n[0]], lambda x: True) == []


def test_f2438_own_page_beats_hardcover():
    n = ['Henryk Sienkiewicz', 'Max A. Drezmal']; page = '<p>In Desert and Wilderness</p><p>by Henryk Sienkiewicz</p><p>Translated from the Polish by Max A. Drezmal</p>'
    assert FC.off1640(n, n[0], page, hc=n) == [n[0]] and FC.off1640(n, n[0], '<p>by Henryk Sienkiewicz and Max A. Drezmal</p>', hc=n) is None and FC.off1640(n, n[0], '<p>Illustrated by Max A. Drezmal</p>', hc=n) is None


def test_f2434_the_address_of_the_page():
    f = MF.split2434; t = "Cicero: The Life and Times of Rome's Greatest Politician"
    assert f(t, None, [], 'English', 'cicero-the-life-and-times-of-romes-greatest-politician') == tuple(t.split(': ')) and f(t, None, [], 'English', 'cicero') is None and f(t, 'Cicero', [], 'English', 'cicero-the-life-and-times-of-romes-greatest-politician') is None


def test_f2434_the_match_stays():
    hc = {'title': 'War: How Conflict Shaped Us', 'authors': ['Margaret MacMillan'], 'count': 3}; eb = {'title': 'War', 'subtitle': 'How Conflict Shaped Us', 'authors': [{'name': 'Margaret MacMillan'}], 'language': 'English'}
    assert E.hc_same_book(eb, hc)[0] and not E.hc_same_book(dict(eb, subtitle=''), hc)[0] and not E.hc_same_book(dict(eb, subtitle='Another Line'), hc)[0]


def test_f2430_edition_behind_the_name(): assert E.audible_series2430([P('Der wandernde Wald', ('Enwor [German Edition]', '1'))], 'Der wandernde Wald') == ('Enwor', '1')


def test_f2439_what_audible_calls_it(monkeypatch):
    s = [{'name': 'The Frith Chronicles'}]; assert A.own_prefix_title574('The Frith Chronicles: ARC I', s) is None and A.own_prefix_title574('The Frith Chronicles: Knightmare Arcanist', s) == 'Knightmare Arcanist'
    k = 'l_x'; t = 'Mesopotamia History: Assyrian Empire: A History from Beginning to End'; old = {'title': t, 'series': [{'name': 'Mesopotamia History', 'sequence': '3'}]}; sent = []
    monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: True); monkeypatch.setattr(A, 'hc_facts', lambda k: {}); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'journal_change', lambda *a, **q: None, raising=False)
    monkeypatch.setattr(A, 'abs_patch', lambda *a, **q: sent.append(a) or True, raising=False); monkeypatch.setitem(A.RESULTS, k, {'status': 'ok'}); real = A.FR.whole1398; asked = []
    monkeypatch.setattr(A.FR, 'whole1398', lambda *a, **q: asked.append(1) or True)
    monkeypatch.setitem(A.SOURCE_STATE, k, {'aud': {'title_raw': 'The Romanovs: The Final Chapter'}}); assert A.abs_update('x', k, t, {'title': 'Assyrian Empire: A History from Beginning to End'}, old, 'audible_meta') is True and asked == [1]
    monkeypatch.setitem(A.SOURCE_STATE, k, {'aud': {'title_raw': 'Assyrian Empire: A History from Beginning to End'}})
    monkeypatch.setattr(A, 'request_with_retry', lambda *a, **q: None, raising=False)
    try: A.abs_update('x', k, t, {'title': 'Assyrian Empire: A History from Beginning to End'}, old, 'audible_meta')
    except Exception: pass
    assert asked == [1]


@pytest.mark.parametrize('nf,ser,aud,want', [(True, '', 'Travels on the Healing Road', 1), (False, '', 'Travels on the Healing Road', 0), (True, '', 'A BBC Radio Reading', 0), (True, 'Rush #1', 'Travels on the Healing Road', 0), (True, '', 'Updated Edition', 0)])
def test_f2436_audible_alone_in_non_fiction(monkeypatch, nf, ser, aud, want):
    t = 'Ghost Rider'; it = {'id': 'x', 'path': '/b/non_fiction_books/Neil Peart/Ghost Rider', 'media': {'metadata': {'title': t, 'language': 'English', 'seriesName': ser}}}; out = []
    monkeypatch.setattr(A, 'hc_facts', lambda k: {'id': 1, 't': t}); monkeypatch.setattr(A, 'library_nonfiction1103', lambda l: nf); monkeypatch.setattr(A, 'sub_dropped672', lambda *a: False)
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': {'title': t, 'language': 'English', 'authors': [{'name': 'Neil Peart'}], 'series': [], 'description': ''}, 'tags': []}})
    monkeypatch.setattr(E, '_same_twin', lambda *a: (None, '')); monkeypatch.setattr(E, 'hc_twin834', lambda *a: None); monkeypatch.setattr(A, 'abs_update', lambda i, k, ti, up, em, src, **kw: out.append(up) or True)
    assert E.write2436('l', it, [{'title': t, 'subtitle': aud}], False, {}) is bool(want) and out == ([{'subtitle': aud}] if want else [])


def test_f2441_the_book_of_our_author_alone():
    r = lambda i, y, *a: (1.0, {'id': i, 'release_year': y, 'a': list(a)}); f = lambda c, au=('Jude Deveraux',): [d['id'] for _, d in FC.own_first2441(c, list(au), lambda d: d['a'], A.match_author)]
    assert f([r(1, 2010, 'Marie Lu', 'Jude Deveraux'), r(2, 1996, 'Jude Deveraux')]) == [2]
    assert f([r(1, 1990, 'Neil Gaiman', 'Terry Pratchett'), r(2, 1990, 'Terry Pratchett')], ('Terry Pratchett',)) == [1, 2] and f([r(1, 2010, 'Marie Lu', 'Jude Deveraux')]) == [1]


def test_f2437_a_writer_with_a_foreword_is_a_co_author(monkeypatch):
    """Review: 'Ein gutes Omen' by Terry Pratchett and Neil Gaiman, who also wrote a foreword elsewhere, when Hardcover's record names one of the two."""
    monkeypatch.setattr(A, 'ROLE_NAMES', {'Neil Gaiman', 'Thomas Görden'}); monkeypatch.setattr(A, 'AUTHOR_LINKS', {'Neil Gaiman': {'B000APPSU8'}}); f = lambda n: FC.abroad2437(['Terry Pratchett', n], 'Terry Pratchett', ['Terry Pratchett'], lambda x: FC.role_only2437(A, x))
    assert f('Neil Gaiman') == [] and f('Thomas Görden') == ['Thomas Görden'] and f('Somebody Else') == []


def test_f2436_no_line_of_another_version():
    """Review: a retelling's line on the author's own book (used-up set kontrolle9, 'The Children of the New Forest')."""
    assert all(E.RE_AUDIO2436.search(x) for x in ("A Storyteller's Version", 'The True Story of the Code Girls (Young Readers Edition)', 'Classic Legends Retold for Children', 'Die gekürzte Fassung'))
    assert not any(E.RE_AUDIO2436.search(x) for x in ('An Epic of Polar Adventure', 'The Life of Joseph Smith', 'Was uns in der zweiten Lebenshälfte fit, schlank und wach hält'))
