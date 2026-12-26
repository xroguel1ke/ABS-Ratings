"""F1571 - F1574: the book step ends at the value the library passes leave behind. Found by sc/rueckfall.py over all finished books: at their next turn 35 audiobooks would have got a worse value back."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as Q, ebook_meta as E


@pytest.fixture
def m(monkeypatch):
    for n in ('NARR_SPELL', 'SOURCE_STATE', 'RESULTS'): monkeypatch.setattr(A, n, {})
    monkeypatch.setattr(A, 'LIBRARY_IDS', ['L']); return monkeypatch


# ---------------------------------------------------------------- F1571 subtitle, authors, narrators
@pytest.mark.parametrize('sub, series, new', [('A Very Short Introduction', 'Very Short Introductions', 'A Very Short Introduction'), ('Defiance of the Fall, Book 6', 'Defiance of the Fall', '')])
def test_the_subtitle_of_the_collection(sub, series, new): assert (Q.clean_series_label_subtitle(sub, [{'name': series, 'sequence': '6'}], 'English') or '') == new


@pytest.mark.parametrize('s, keeps', [('An Apocalypse Parenting Standalone', True), ('A Standalone', False), ('Defiance of the Fall, Book 6', False), ('A Standalone Novel', False)])
def test_outside_the_count(s, keeps): assert bool(A.RE_STANDALONE1571.fullmatch(s)) is keeps


def test_multiple_authors_is_nobody(): assert {'multipleauthors', 'severalauthors'} <= Q.AUTHOR_PLACEHOLDER and 'briancox' not in Q.AUTHOR_PLACEHOLDER


def test_audibles_list_is_cleaned_first(m):
    A.NARR_SPELL[A.narr_fold('Patricia Rodriguez')] = __import__('collections').Counter({'Patricia Rodriguez': 1, 'Patricia Rodriguez Rodriguez': 1})
    assert A.clean_cast1571(['Patricia Rodriguez Rodriguez', 'Rachel Dulude']) == ['Patricia Rodriguez', 'Rachel Dulude']
    assert A.clean_cast1571(['Scott Brick', 'Simon Vance']) == ['Scott Brick', 'Simon Vance'] and A.clean_cast1571([]) == [] and A.clean_cast1571(None) == []


@pytest.mark.parametrize('a, b, same', [('Dr. Elen Feurriegel', 'Elen Feuerriegel', True), ('Elen Feuerriegel', 'Elen Feuerriegel', True), ('Scott Brick', 'Simon Vance', False), ('', '', False), ('Dr. Brick', 'Brick', False), ('Stephen Fay', 'Stephen Fry', False), ('Anne Cleeves', 'Ann Cleeves', False)])
def test_the_author_under_another_spelling(m, a, b, same): assert bool(A.same_reader1571(a, b)) is same


def test_the_spelling_of_the_library_stands(m):
    n = {'Joy Osmanski': 5, 'Joy Osmanksi': 1, 'Nile Bullock': 1, 'Stephen Kaplan': 1, 'Steven Kaplan': 4, 'Mark Smith': 5, 'Mary Smith': 1}; m.setattr(A, '_narr_lib_n', lambda x: n.get(x, 0))
    assert A.narr_respell1571(['Joy Osmanski'], ['Joy Osmanksi']) and not A.narr_respell1571(['Stephen Kaplan'], ['Steven Kaplan']) and not A.narr_respell1571(['Joy Osmanski'], ['Joy Osmanski'])
    assert not A.narr_respell1571(['Mark Smith'], ['Mary Smith'])  # two people: Audible's cast of the same recording counts


# ---------------------------------------------------------------- F1572 an advertisement is no statement about the subtitle
@pytest.mark.parametrize('s, ad', [('The Sunday Times #1 Bestseller', True), ('The New York Times Best Selling Novel', True), ('The second epic Arthurian tale by the Sunday Times bestselling author of Lancelot', False), ('How Sellers Win', False), ('The Bestiary', False)])
def test_advertisement(s, ad): assert bool(A.RE_AD1572.fullmatch(s)) is ad


def test_no_series_label(): assert not A.aud_label_only722({'title_raw': 'A History of the World in 47 Borders', 'subtitle_raw': 'The Sunday Times #1 Bestseller'}, [], 'English', 'A History of the World in 47 Borders')


@pytest.mark.parametrize('sub, raw, own', [
    ('An Epic Portal Fantasy', 'Suffer No Kings: An Epic Portal Fantasy', True), ('The Stories Behind the Lines', 'Borders - The Stories Behind the Lines', True),
    ('Kylar Chronicles Bk 1', 'Night Angel: Kylar Chronicles Bk 1', False),             # F724: a series label with a number goes, wherever Audible writes it
    ('The Perfect Killer Has No Past', 'Perfect Shadow', False), ('Portal', 'The Portal War: A Novel', False), ('', 'Perfect Shadow: ', False), ('A Tale', None, False)])
def test_what_audible_has_at_the_end_of_its_title(sub, raw, own): assert A.aud_title_tail1572(sub, raw) is own


# ---------------------------------------------------------------- F1573 years
@pytest.mark.parametrize('cur, new, source, release, last, refused', [
    ('2015', '2016', 'year_wikidata', '2015-12-18', {}, True), ('2024', '2025', 'book_year', '2024-12-03', {}, True),          # The Force Awakens, Tempest Breaker
    ('2015', '2014', 'year_wikidata', '2015-12-18', {}, False), ('2021', '2020', 'book_year', '2015-01-01', {}, False),        # earlier: always
    ('2012', '2014', 'book_year', '2016-01-01', {}, False), ('2017', '2018', 'year_wikidata', '2015-01-01', {}, False),        # the recording is later / the present year is itself later than it
    ('1993', '2017', 'book_year', '2013-11-28', {'source': 'year_wikidata', 'new': '1993'}, True), ('1993', '1995', 'book_year', '2013-11-28', {'source': 'year_wikidata', 'new': '1993'}, True),  # Der Engelsturm
    ('1993', '1995', 'book_year', '2013-11-28', {'source': 'book_year', 'new': '1993'}, False), ('1993', '1995', 'year_wikidata', '2013-11-28', {'source': 'year_ol697', 'new': '1993'}, False),
    ('', '2016', 'book_year', '2015-01-01', {}, False)])
def test_no_later_year_on_weaker_evidence(m, cur, new, source, release, last, refused):
    A.SOURCE_STATE['L_a'] = {'aud': {'release': release}}; A.RESULTS['L_a'] = {'status': 'ok'}; m.setattr(A, 'journal_last', lambda *a: last); m.setattr(A.YS, 'CACHE', {'L_a': {'sig': 's', 'ol': None}}); m.setattr(A, 'eds840', lambda *a, **k: {'ey': [2015, 2024]}); assert bool(A.year_later1573('L_a', cur, new, source)) is refused


def test_only_a_confirmed_recording_of_an_audiobook(m):
    m.setattr(A, 'journal_last', lambda *a: {}); A.SOURCE_STATE['L_a'] = A.SOURCE_STATE['E_a'] = {'aud': {'release': '2015-12-18'}}; A.RESULTS['L_a'] = {'status': 'other_edition'}; A.RESULTS['E_a'] = {'status': 'ok'}
    assert not A.year_later1573('L_a', '2015', '2016', 'book_year') and not A.year_later1573('E_a', '2015', '2016', 'book_year')


@pytest.mark.parametrize('key, cur, new, source, last, ol, refused', [
    ('L_a', '2014', '2015', 'book_year', 'book_year', 2014, True), ('E_a', '2018', '2019', 'year_hc767', 'year_ol697', 2018, True),   # Moon Rising (2014-12-30), World Unbound: Open Library has the year that stands there
    ('L_a', '2021', '2022', 'book_year', 'book_year', None, False), ('L_a', '2021', '2022', 'book_year', 'book_year', 2022, False),  # Queen's Hope: nobody else has 2021
    ('L_a', '2021', '2022', 'book_year', 'book_year', '-', True), ('L_a', '2021', '2022', 'book_year', 'audible_meta', '-', False),    # Open Library has not answered: no change of a year of ours
    ('L_a', '2020', '2019', 'year_ol697', 'book_year', 2019, True), ('E_a', '2020', '2019', 'year_ol697', 'year_hc767', 2019, True),    # The Tiger's Wrath
    ('L_a', '2020', '2019', 'year_ol697', 'audible_meta', 2019, False), ('L_a', '2020', '2019', 'year_wikidata', 'book_year', 2019, False), ('L_new', '2020', '2019', 'year_ol697', 'book_year', 2019, False)])
def test_one_weak_source_against_another(m, key, cur, new, source, last, ol, refused):
    m.setattr(A, 'NEW_PENDING', {'L_new'}); m.setattr(A, 'journal_last', lambda *a: {'source': last, 'new': cur}); m.setattr(A.YS, 'CACHE', {key: {'sig': 's', **({} if ol == '-' else {'ol': ol and {'y': ol}})}}); m.setattr(A.YS, 'ENABLED', True)
    assert bool(A.year_later1573(key, cur, new, source)) is refused


@pytest.mark.parametrize('source, eds, refused', [('year_wikidata', [2015, 2016], True), ('year_wikidata', [2016], False), ('year_wikidata', [], False), ('book_year', [2019], True), ('year_imprint1107', [2015], False), ('year_pair877', [2015], False), ('reapply:year_wikidata', [2015], False)])
def test_a_year_that_is_only_the_recordings_gives_way(m, source, eds, refused):
    m.setattr(A, 'journal_last', lambda *a: {}); m.setattr(A.YS, 'CACHE', {'L_a': {'sig': 's', 'ol': None}}); m.setattr(A, 'eds840', lambda *a, **k: {'ey': eds} if eds else None)
    A.SOURCE_STATE['L_a'] = {'aud': {'release': '2015-12-18'}}; A.RESULTS['L_a'] = {'status': 'ok'}; assert bool(A.year_later1573('L_a', '2015', '2016', source)) is refused


def test_a_refused_year_is_neither_logged_as_written_nor_used(m, caplog):
    import logging; caplog.set_level(logging.INFO); w = []; meta = {'title': "The Tiger's Wrath", 'publishedYear': '2020'}
    m.setattr(A.YS, 'ENABLED', True); m.setattr(A.YS, 'lookup', lambda *a, **k: ({'sig': 's', 'wd': [], 'ol': {'y': 2019}}, False)); m.setattr(A, 'journal_last', lambda *a: {'source': 'book_year', 'new': '2020'}); m.setattr(A, 'abs_update', lambda *a, **k: w.append(a) or True)
    assert A.year690('a', 'L_a', meta['title'], meta, [], [meta['title']], ['Marc Alan Edelheit'], 2020, 2020, True, hc_weak='3 ratings') is True
    assert not w and meta['publishedYear'] == '2020' and not any('-> \'2019\'' in x.getMessage() for x in caplog.records) and any('2020 stays' in x.getMessage() for x in caplog.records)


@pytest.mark.parametrize('eb, au, ey, kept', [('2008', '2007', [2008] * 5, True), ('2009', '2007', [2008] * 5, False), ('2008', '2007', [2007, 2008, 2008], False), ('2007', '2008', [2008] * 5, False)])
def test_the_audiobooks_old_year_does_not_come_back(m, eb, au, ey, kept):
    # 'The Gingerbread Girl': 2007 in a magazine (Wikidata), 2008 as a book
    m.setattr(E, 'A', A); m.setattr(E, 'ebook_updates', lambda em, am, *a: ({'publishedYear': am['publishedYear']}, [])); m.setattr(A, 'journal_last', lambda *a: {}); m.setattr(A, 'eds840', lambda *a, **k: {'ey': ey, 'en': True})
    m.setattr(A.YS, 'CACHE', {'E_a': {'sig': 's', 'wd': [{'q': 'Q1', 'l': True, 'y': [2007], 's': []}]}})
    up, _ = E.twin_up1092('E', {'id': 'a', 'media': {'tags': []}}, {'title': 'The Gingerbread Girl', 'publishedYear': eb}, {'title': 'The Gingerbread Girl', 'publishedYear': au}, 'L_a', {}); assert ('publishedYear' not in up) is kept


@pytest.mark.parametrize('cur, eds, new', [('2026', [2026], None), ('2026', [2025, 2026], '2025'), ('2027', [2026], None), ('', [2026], None)])
def test_hardcovers_own_year_without_an_edition(m, cur, eds, new):  # F2214: such a year is no proof for an empty or a later one either
    m.setattr(E, 'A', A); m.setattr(A, 'hc_fill_year', lambda hc, *a: hc['year']); assert E.hc_year767({'year': 2025, 'edition_years': eds}, {'publishedYear': cur, 'language': 'English', 'genres': []}) == new


# ---------------------------------------------------------------- F1574 the e-book's text on a book without Audible's
def test_the_journal_knows_the_text_of_the_e_book(m, tmp_path):
    import json
    t, k = 'A long text about London. ' * 12, 'L_' + 'a' * 8; w = lambda *es: (tmp_path / 'changes.jsonl').write_text(''.join(json.dumps({'key': k, 'field': 'description', 'dry_run': False, 'ts': '2026-12-22T00:00:00+00:00', **e}) + '\n' for e in es))
    def got():
        A._JOURNAL_LAST.clear(); A._TEXT_EB1574.clear(); A.journal_last(k, 'description'); return A._TEXT_EB1574.get(k)
    m.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); twin = {'source': 'ebook_fill812', 'old': 'x', 'new': t}
    w({'source': 'ratings', 'old': '', 'new': 'x'}, twin); assert got() == A._undo_sig('description', t)
    w(twin, {'source': 'desc_tidy940', 'old': t, 'new': t + 'Tidy.'}); assert got() == A._undo_sig('description', t + 'Tidy.')
    w(twin, {'source': 'ratings', 'old': t, 'new': 'Another text of Audible. ' * 12}); assert got() is None
    A._JOURNAL_LAST.clear(); A._TEXT_EB1574.clear()


@pytest.mark.parametrize('text, shared, lang, kept', [('The house by the river is old and the people in it are not what they were. ' * 6, False, 'English', True), ('The house by the river is old and the people in it are not what they were. ' * 6, True, 'English', False),
    ('The house by the river is old and the people in it are not what they were. ' * 6, False, 'German', False), ('The house is old.', False, 'English', False)])
def test_only_a_description_of_this_book_stands_against_hardcovers(m, text, shared, lang, kept):
    m.setattr(A, 'journal_last', lambda *a: {}); m.setattr(A, '_TEXT_EB1574', {'L_a': A._undo_sig('description', text)}); m.setattr(A, 'SHARED_DESC', {'L_a'} if shared else set()); assert A.ebook_text1574('L_a', text, lang) is kept
    if kept: m.setattr(A, 'description_is_reviews', lambda t: True); assert not A.ebook_text1574('L_a', text, lang)


# ---------------------------------------------------------------- F922: what the brake counts
@pytest.mark.parametrize('old, new, counts', [('The Night Watchman', 'Night Watchman', True), ('Night Watchman', 'The Night Watchman', True), ('The Night Watchman', 'The Night  watchman', False), ('', 'The Night Watchman', False)])
def test_a_lost_article_counts(old, new, counts): assert A.BR.loses(A, 'title', old, new) is counts
