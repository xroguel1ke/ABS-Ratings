"""F1820 - F1829 (review of the whole library 2026-12-25): the further author the book's own pages name, who only speaks the introduction, a lecture course beside the book of the same name, subtitles that are a remark and the ones a single volume lacks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import first_credits as FC
import main_fields as MF
import proven_editions as PE
from test_f924_main_fields import AU, EB, lib  # noqa: F401 (fixture)
from test_f889_co_authors import L1, _stock
from test_f1570_audio_rules import aud, one, w  # noqa: F401 (fixture)


@pytest.fixture(autouse=True)
def bind(monkeypatch): monkeypatch.setattr(E, 'A', A)


p = lambda *l: ''.join(f'<p>{x}</p>' for x in l)
more = lambda t, o, text, named=(): FC.more1820(t, o, text, list(named), E.same_person889)
SHADOW = p('Shadowed Souls', 'PRAISE FOR JIM BUTCHER', 'Published by Berkley', 'Copyright © 2016 by Kerrie Hughes and Jim Butcher', 'Introduction copyright © 2016 by Kerrie L. Hughes', '“Eye of Newt” copyright © 2016 by Kevin J. Anderson',
           'Title: Shadowed souls/edited by Jim Butcher, Kerrie L. Hughes.', 'Description: x', 'by Jim Butcher')
FEYNMAN = p('“Surely You’re Joking, Mr Feynman!”', 'RICHARD P. FEYNMAN', '“Surely You’re Joking, Mr Feynman!”', 'Adventures of a Curious Character', 'as told to Ralph Leighton', 'EDITED BY', 'Edward Hutchings')
GINSBURG = p('My Own Words', 'Ruth Bader Ginsburg', 'with Mary Hartnett', 'Copyright © 2016 by Ruth Bader Ginsburg, Mary Hartnett and Wendy W. Williams')
COFFEE = p('Agatha Christie', 'Black Coffee', 'adapted as a novel by', 'Charles Osborne', 'HarperCollins')


@pytest.mark.parametrize('t, o, text, named, new', [
    ('Shadowed Souls', 'Jim Butcher', SHADOW, (), ['Kerrie L. Hughes']), ("Surely You're Joking, Mr. Feynman!", 'Richard P. Feynman', FEYNMAN, (), ['Ralph Leighton']), ('Black Coffee', 'Agatha Christie', COFFEE, (), ['Charles Osborne']),
    ('My Own Words', 'Ruth Bader Ginsburg', GINSBURG, ('Mary Hartnett', 'Wendy W. Williams'), ['Mary Hartnett', 'Wendy W. Williams']), ('My Own Words', 'Ruth Bader Ginsburg', GINSBURG, (), []),  # the copyright alone
    ('Dragonheart', 'Todd McCaffrey', p('Dragonheart', 'By Todd McCaffrey', 'Copyright © 2008 by Todd McCaffrey and Anne McCaffrey'), ('Anne McCaffrey',), []),  # he alone stands on the title page
    ('Konosuba', 'Natsume Akatsuki', p('Konosuba', 'Illustrations copyright © 2013 by Natsume Akatsuki, Kurone Mishima'), ('Kurone Mishima',), []), ('Konosuba', 'Natsume Akatsuki', p('Illustrations', '© 2013 Natsume Akatsuki, Kurone Mishima'), ('Kurone Mishima',), []),
    ('Dune', 'Frank Herbert', p('Dune', 'Copyright © 1965 by Frank Herbert and Herbert Properties LLC'), ('Herbert Properties',), []), ('Black Coffee', 'Charles Osborne', COFFEE, (), []),
    ('Curtain', 'Agatha Christie', p('Curtain', 'Agatha Christie', 'Also available:', 'x', 'y', 'z', 'Black Coffee', 'novelised by Charles Osborne'), (), []), ('X', 'A B', '', (), [])])  # another book's credit
def test_more_authors(t, o, text, named, new): assert more(t, [o], text, named) == new


BEE = lambda *l, hold='Copyright © 2014 by Ann Bee and Carl Dee': p('Life', 'Ann Bee', *l, hold)


@pytest.mark.parametrize('text, new', [
    *((BEE(x), []) for x in ('Illustrated by Carl Dee', 'Pictures by Carl Dee', 'Photographs by Carl Dee', 'Translated by Carl Dee', 'Foreword by Carl Dee')),
    (BEE('Ann Bee writing as Carl Dee'), []), (BEE('Carl Dee is a pseudonym'), []), (BEE('with Carl Dee'), ['Carl Dee']), (BEE(), ['Carl Dee']), (BEE(hold='“The Story” copyright © 2014 by Ann Bee and Carl Dee'), []),
    (BEE(hold='Copyright © 2014 by Ann Bee and Dee Limited Partnership'), []), (BEE(hold='Text copyright © 2014 by Ann Bee and Carl Dee'), ['Carl Dee'])])
def test_the_pages_say_what_he_did(text, new): assert more('Life', ['Ann Bee'], text, ['Carl Dee', 'Dee Limited Partnership']) == new


@pytest.mark.parametrize('t, o, text, new', [
    ('Curtain', 'Agatha Christie', p('Also available by', 'Agatha Christie', 'Curtain', 'Black Coffee', 'novelised by Charles Osborne'), []), ('Curtain', 'Agatha Christie', p('Curtain', 'Agatha Christie', 'Black Coffee', 'novelised by Charles Osborne'), []),
    ('Black Coffee', 'Agatha Christie', p('Also by Agatha Christie', 'Curtain', 'Agatha Christie', 'Black Coffee', 'novelised by Charles Osborne'), ['Charles Osborne']), ('Life', 'Ann Bee', p('Life', 'by Ann Bee', 'as told to The New York Times'), []),
    ('Life', 'Ann Bee', p('Life', 'A Memoir', 'Ann Bee', 'as told to Carl Dee'), ['Carl Dee']), ('Life', 'Ann Bee', p('Also by Ann Bee', 'Life', 'My Youth', 'as told to Carl Dee'), [])])
def test_a_list_of_his_books_is_no_title_page(t, o, text, new): assert more(t, [o], text) == new


def test_the_pages_are_read_once_and_both_editions_get_him(monkeypatch, tmp_path):
    import time
    text = p('Rama Revealed', 'Arthur C. Clarke', 'as told to Gentry Lee')
    run, by, log = _stock(monkeypatch, tmp_path, ['Arthur C. Clarke'], ['Arthur C. Clarke'], ['Arthur C. Clarke'], text); monkeypatch.setattr(E, 'night1190', lambda: False)
    monkeypatch.setattr(A, 'SOURCE_STATE', {}); assert run() == ['Arthur C. Clarke'] * 2 and not log  # the stock by day: no file is opened
    by['1']['addedAt'] = time.time() * 1000; e = E._OPF871['d']['1']; e['s'] = [by['1'].get('size'), by['1'].get('mtimeMs')]
    assert run() == ['Arthur C. Clarke, Gentry Lee'] * 2 and log.count(('page', '1')) == 1 and set(A.CO_AUTHORS889) == {'e_1', 'a_2'}
    run(); assert not log
    run, by, log = _stock(monkeypatch, tmp_path, ['Arthur C. Clarke'], ['Arthur C. Clarke'], ['Arthur C. Clarke'], text, drops={'a_2': {'authors': ['Gentry Lee']}}); monkeypatch.setattr(E, 'night1190', lambda: True)
    E._OPF871['d']['1']['s'] = [None, None]; assert run() == ['Arthur C. Clarke'] * 2 and ('put', '1') not in log  # you took him off


def test_audibles_answer_may_come_later(monkeypatch, tmp_path):
    import time
    text = p('Rama Revealed', 'Arthur C. Clarke', 'Copyright © 1993 by Arthur C. Clarke and Gentry Lee')
    run, by, log = _stock(monkeypatch, tmp_path, ['Arthur C. Clarke'], ['Arthur C. Clarke'], ['Arthur C. Clarke'], text); monkeypatch.setattr(A, 'SOURCE_STATE', {}); by['1']['addedAt'] = time.time() * 1000
    E._OPF871['d']['1'].update(s=[by['1'].get('size'), by['1'].get('mtimeMs')], a=['Arthur C. Clarke']); assert run() == ['Arthur C. Clarke'] * 2 and ('page', '1') in log  # the copyright alone
    A.SOURCE_STATE['a_2'] = {'aud': {'authors_raw': ['Arthur C. Clarke', 'Gentry Lee - introduction']}}; assert run() == ['Arthur C. Clarke'] * 2 and not log
    A.SOURCE_STATE['a_2'] = {'aud': {'authors_raw': ['Arthur C. Clarke', 'Gentry Lee']}}; assert run() == ['Arthur C. Clarke, Gentry Lee'] * 2 and ('page', '1') not in log


def test_a_lecture_course_is_no_twin():
    it = lambda pub: {'id': 'a', 'path': '/data/media/books/non_fiction_audiobooks/Bart D. Ehrman/How Jesus Became God {Bart D. Ehrman}', 'media': {'metadata': {'title': 'How Jesus Became God', 'authorName': 'Bart D. Ehrman', 'publisher': pub}}}
    m = {'title': 'How Jesus Became God', 'authorName': 'Bart D. Ehrman'}; path = '/data/media/books/non_fiction_books/Bart D. Ehrman/How Jesus Became God'
    twin = lambda pub: E._same_twin(m, {}, E.audio_index1092({'x': ('L', it(pub))}), {}, path)[0]
    assert twin('HarperAudio') and not twin('The Great Courses') and not twin('The Modern Scholar')
    plan = lambda pub: E._same_twin(m, {'x': ('L', it(pub))}, {}, {path: 'x'}, path)[0]; assert plan('HarperAudio') and not plan('The Great Courses')  # nor by the plan that fetched the e-book for it


def test_the_folder_does_not_bring_the_introduction_back():
    raw = ['Eric Michael Summerer', 'Robert J. Sawyer - introduction']; f = A.folder_narrators({'relPath': "Arthur C. Clarke/Childhood's End {Eric Michael Summerer, Robert J. Sawyer - introduction}"})
    assert f == ['Eric Michael Summerer', 'Robert J. Sawyer'] and MF.missing_narrators(A, raw[:1], raw, f, 36000, 36000) is None and MF.missing_narrators(A, raw[:1], [raw[0], 'Robert J. Sawyer'], f, 36000, 36000) == f
    assert S.heard1825(['A B', 'C D - introduction and notes']) == ['A B'] and S.heard1825(['A B', 'C D - introduction, narrator']) == ['A B', 'C D - introduction, narrator']


def test_who_only_speaks_the_introduction(w):
    raw = ['Christian Rummel', 'Jack Campbell - introduction']
    assert S.heard1825(raw) == ['Christian Rummel'] and S.heard1825(['Jack Campbell - introduction']) == ['Jack Campbell - introduction'] and S.heard1825(['A B', 'C D (foreword)', 'C D']) == ['A B', 'C D'] and S.heard1825(None) == []
    assert S.heard1825(['A B - translator', 'C D - introduction']) == ['A B - translator', 'C D - introduction'] and PE.names(A, {'narrators_raw': raw}) == ['Christian Rummel']
    aud(w, authors_raw=['Jack Campbell'], narrators_raw=raw, title_raw='Dune'); k = dict(authors='Jack Campbell', asin='B0')
    assert one(w, narrators='Christian Rummel, Jack Campbell', **k).get('narrators') == ['Christian Rummel']
    w.mp.setitem(E._PROGRAM1291, 'fp', 'two'); assert 'narrators' not in one(w, narrators='Christian Rummel', **k)  # and he does not come back
    aud(w, authors_raw=['Jack Campbell'], narrators_raw=raw, title_raw='Dune', runtime_sec=36200)
    w.mp.setitem(E._PROGRAM1291, 'fp', 'three'); assert one(w, narrators='Christian Rummel, Jack Campbell', **k).get('narrators') == ['Christian Rummel']  # three minutes off, the same people
    w.mp.setitem(E._PROGRAM1291, 'fp', 'four'); assert 'narrators' not in one(w, narrators='Somebody Else, Jack Campbell', **k)


@pytest.mark.parametrize('sub, new', [
    ('Tenth Anniversary Special Edition', ''), ('20th Anniversary Edition', ''), ('Twenty-Fifth Anniversary Edition', ''), ('Anniversary Edition', ''), ('A Novel (Pulitzer Prize for Fiction)', ''), ('Stories (National Book Award Finalist)', 'Stories'),
    ('Complete Metamorphosis (Novel)', 'Complete Metamorphosis'), ('The classic that inspired the beloved animated film', ''), ("Or `The Modern Prometheus': The 1818 Text", 'Or ‘The Modern Prometheus’: The 1818 Text'),
    ('A GMA Book Club Pick (A Novel)', ''), ("Reese's Book Club (A Novel)", ''), ('A Memoir (National Book Award Winner)', 'A Memoir'), ('A 50th Anniversary Edition', ''), ('Second Edition', ''),
    *((x, x) for x in ('The Best Edition', 'The Lost Edition', 'The Standard Edition', 'The Legend Edition', 'A Life (or How I Won the Nobel Prize)', 'The True Story That Inspired the Movie', 'The Untold Story That Inspired the Hit Series', 'A Memoir', 'A Novel', 'A Novel of the Civil War')),
    *((x, x) for x in ('Dunkle Edition', 'The Complete Illustrated Edition', 'The 2002 Alternate Version', 'A LitRPG Adventure', 'A Cozy Fantasy Book Series', 'The Story of the Anniversary Edition', 'A History of the Booker Prize', 'The Novel', 'Light of Terra, Book 4',
                       'The True Story That Inspired a Nation', "The Wizard's Apprentice: A Mage's Tale"))])
def test_remarks(sub, new): assert MF.clean_subtitle(sub, 'T', []) == new


SPICE = [('1', ''), ('8', 'The Town of Strife I'), ('9', 'The Town of Strife II'), ('11', 'Side Colors II'), ('13', 'Side Colors III')]


def test_the_name_of_a_volume(lib):
    def put(l_, i, title, name, q, sub='', **k): return lib.add(l_, i, title, ['X Y'], [(name, q)], subtitle=sub, **k)
    for l_ in (AU, EB):
        for q, s in SPICE: put(l_, f'{l_}s{q}'.replace('_', ''), f'Spice and Wolf, Vol. {q}', 'Spice and Wolf', q, s)
    a, e = put(AU, 'a7', 'Spice and Wolf, Vol. 7', 'Spice and Wolf', '7'), put(EB, 'e7', 'Spice and Wolf, Vol. 7', 'Spice and Wolf', '7')
    A.HC_CACHE.update({a: {'t': 'Spice and Wolf, Vol. 7: Side Colors'}, e: {'t': 'Spice and Wolf (light novel), Vol. 7: Side Colors'}})
    assert sorted(lib.run()) == sorted([(a, 'subtitle', 'Side Colors'), (e, 'subtitle', 'Side Colors')]) and lib.run() == []
    lib.md(a)['subtitle'] = lib.md(e)['subtitle'] = ''; lib.sync('a7'); lib.sync('e7'); A.HC_CACHE.pop(a); assert len(lib.run()) == 2  # only the e-book's record has the name: both get it
    A.HC_CACHE[e] = {'t': 'Spice and Wolf, Vol. 7'}
    # the name of another volume, one that another volume has, a kind of book: nothing
    for t in ('Spice and Wolf, Vol. 6: Side Colors', 'Spice and Wolf, Vol. 7', 'Spice and Wolf, Vol. 7: Side Colors II', 'Spice and Wolf, Vol. 7: Light Novel'):
        lib.md(a)['subtitle'] = lib.md(e)['subtitle'] = ''; lib.sync('a7'); lib.sync('e7'); A.HC_CACHE[a] = {'t': t}; assert not [x for x in lib.run() if x[0] == a], t
    lib.md(e)['subtitle'] = 'Side Colours'; lib.sync('e7'); assert lib.run() == [(a, 'subtitle', 'Side Colours')]  # what the other edition has already


def test_the_name_stands_in_the_folder(lib):
    for q, s in (('3', 'Dawn of the Heroes'), ('4', 'Clash'), ('5', 'The Beast Kingdom')): lib.add(AU, f'b{q}', f'Black Summoner: Volume {q}', ['X Y'], [('Black Summoner', q)], subtitle=s)
    k = lib.add(AU, 'b2', 'Black Summoner: Volume 2', ['X Y'], [('Black Summoner', '2')], folder='Doufu Mayoi/Black Summoner/02 - The False Champions - Black Summoner, Volume 2 {A B}'); lib.last[(k, 'subtitle')] = {'old': 'The False Champions', 'new': '', 'source': 'audible_meta'}
    assert lib.run() == [(k, 'subtitle', 'The False Champions')]


def test_what_stands_in_front_is_no_name(lib):
    for q, s in (('3', 'Dawn of the Heroes'), ('4', 'Clash'), ('5', 'The Beast Kingdom')): lib.add(AU, f'b{q}', f'Black Summoner: Volume {q}', ['X Y'], [('Black Summoner', q)], subtitle=s)
    for i, f in (('b2', 'Xaver Young - Black Summoner, Volume 2'), ('b6', 'Black Summoner 6 - Black Summoner, Volume 6'), ('b7', 'A Novel (Hugo Award) - Black Summoner, Volume 7')): lib.add(AU, i, f'Black Summoner: Volume {i[1]}', ['Xaver Young'], [('Black Summoner', i[1])], folder=f'X Y/Black Summoner/{f}')
    assert lib.run() == []


def test_the_english_name_is_none_for_a_translation(lib):
    for q, s in SPICE: lib.add(EB, f'g{q}', f'Spice and Wolf, Vol. {q}', ['X Y'], [('Spice and Wolf', q)], subtitle=s and s + ' (de)'); lib.md(f'{EB}_g{q}')['language'] = 'German'
    k = lib.add(EB, 'g7', 'Spice and Wolf, Vol. 7', ['X Y'], [('Spice and Wolf', '7')]); lib.md(k)['language'] = 'German'; A.HC_CACHE[k] = {'t': 'Spice and Wolf, Vol. 7: Side Colors'}; assert lib.run() == []


def test_two_named_volumes_are_no_custom(lib):
    for q, s in (('1', ''), ('8', 'The Town of Strife'), ('9', 'Side')): lib.add(AU, f'c{q}', f'Spice and Wolf, Vol. {q}', ['X Y'], [('Spice and Wolf', q)], subtitle=s)
    k = lib.add(AU, 'c7', 'Spice and Wolf, Vol. 7', ['X Y'], [('Spice and Wolf', '7')]); A.HC_CACHE[k] = {'t': 'Spice and Wolf, Vol. 7: Side Colors'}; assert lib.run() == []


@pytest.mark.parametrize('sub, folder, rt, new', [
    ('Why Violence Has Declined', 'non_fiction_audiobooks/Steven Pinker/The Better Angels of Our Nature', 36000, 'Why Violence Has Declined'), ('Why Violence Has Declined', 'non_fiction_audiobooks/Steven Pinker/The Better Angels of Our Nature', 30000, None),
    ('Why Violence Has Declined', 'Steven Pinker/The Better Angels of Our Nature', 36000, None), ('Revised Edition', 'non_fiction_audiobooks/P/B', 36000, None), ('A New Translation', 'non_fiction_audiobooks/P/B', 36000, None), ("A 'fascinating, accessible' guide to thriving in a world our brains weren't made for", 'non_fiction_audiobooks/P/B', 36000, None), ('2.0', 'non_fiction_audiobooks/P/B', 36000, None)])
def test_audibles_subtitle_of_a_non_fiction_book(lib, sub, folder, rt, new):
    k = lib.add(AU, 'n', 'The Better Angels of Our Nature', ['Steven Pinker'], folder=folder, asin='B0N', aud={'title_raw': 'The Better Angels of Our Nature', 'subtitle_raw': sub, 'runtime_sec': rt, 'authors_raw': ['Steven Pinker'], 'meta_raw': {}})
    assert lib.run() == ([(k, 'subtitle', new)] if new else [])


def test_the_fuller_form_of_the_ebook(lib):
    f = 'non_fiction_audiobooks/Leonard Susskind/The Black Hole War'; long = 'My Battle with Stephen Hawking to Make the World Safe for Quantum Mechanics'
    k = lib.add(AU, 'n', 'The Black Hole War', ['Leonard Susskind'], folder=f, asin='B0N', aud={'title_raw': 'The Black Hole War', 'subtitle_raw': 'My Battle to Make the World Safe for Quantum Mechanics', 'authors_raw': ['Leonard Susskind'], 'meta_raw': {}})
    lib.add(EB, 'e', 'The Black Hole War', ['Leonard Susskind'], folder='non_fiction_books/Leonard Susskind/The Black Hole War', subtitle=long); assert lib.run() == [(k, 'subtitle', long)]


def test_no_colon_before_a_bracket(lib):
    k = lib.add(EB, 'v', 'EvP: (Environment vs. Player)', ['Shemer Kuznits'], [('Life Reset', '2')]); lib.add(EB, 'q', 'What If? (10th)', ['X Y']); assert lib.run() == [(k, 'title', 'EvP (Environment vs. Player)')]
