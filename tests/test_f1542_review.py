"""F1542 (review of F1540 / F1541, 2026-12-25): real collections the new proof missed without a question, and names that are no book. All books are made up."""
import json, os, sys, types, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
import abs_ratings as A, ebook_content as C, ebook_meta as E
from test_f1000_ebook_content import book
from test_f1290_several_books import ALONE, AU, BOTH, DEVIL, EAGLE, TOCS, novel, tp
from test_f1490_lists_are_no_books import OURS, P, look

X = 'Touch the Ember'; CP = ('Copyright', P('Copyright © 2016')); CON = ('Contents', P('Contents'))


@TOCS
@pytest.mark.parametrize('names', [('Winter Light', 'Summer Dark'), ('Part One: Winter Light', 'Part Two: Summer Dark')])
def test_two_novels_in_named_parts(toc, names):
    """In a flat table of contents each novel seemed to end at its first part: no order and no question. So did one with a long front and its 'Cast of Characters' before chapter 1."""
    f = lambda t, *m: (t, [('Title Page', P(t, AU)), CP, *m, *[y for x in names for y in [(x, P(x)), *novel(t + x, 90_000, 8)[1]]]])
    assert look([f(OURS), f(X)], lib=BOTH, toc=toc) == 'wrong'
    g = lambda t: (t, [('Title Page', P(t, AU)), CP, ('Cast of Characters', P('Cast of Characters', 'a word ' * 200)), *novel(t)[1]]); assert look([g(OURS), g(X)], lib=BOTH, toc=toc) == 'wrong'


@TOCS
def test_a_chapter_called_like_another_of_the_books(toc):
    """Chapter 3 of the first novel is called like the third one, or of the second like the first: it cut its novel in two, the collection was no find."""
    def f(t, name=''): x = novel(t)[1]; x[2] = (x[2][0], x[2][1].replace('</h2>', f'</h2><h3>{name}</h3>' if name else '</h2>')); return t, [('Title Page', P(t, AU)), CP, *x]
    assert look([f(OURS, 'Confessional'), f(X), f('Confessional')], toc=toc) == 'wrong' and look([f(OURS), f(X, OURS)], lib=BOTH, toc=toc) == 'wrong'


@TOCS
def test_unknown_title_with_chapters_without_numbers_is_a_question(toc):
    f = [(t, [('Title Page', P(t, AU)), CP, *novel(t, label='The {}th Evening')[1]]) for t in (OURS, X)]; assert look(f, lib=ALONE, toc=toc) == 'question' and look(f, lib=BOTH, toc=toc) == 'wrong'


def test_both_halves_of_a_german_edition():
    """#2.1 and #2.2 in one file; beside a whole volume #1.5 stays its bonus story."""
    a, b = ({**x, 'ser': [('Liam Darrow', n)]} for x, n in ((EAGLE, '2.1'), (DEVIL, '2.2'))); f = [novel(t, **tp(t), kinds=('Copyright',)) for t in (OURS, X)]
    assert look(f, a, C.Library([a, b])) == 'wrong' and look(f, EAGLE, C.Library([EAGLE, {**DEVIL, 'ser': [('Liam Darrow', '1.5')]}])) == 'none'


def test_a_kind_or_a_series_name_is_no_known_title():
    """'A LitRPG Adventure' stands behind 30 of the kept titles, 'Star Wars' before 17."""
    f = [('', novel('a')[1]), (OURS, [(OURS, P(OURS)), *novel('b')[1]])]; at = lambda line, *t: look(f, {**EAGLE, 'ser': []}, C.Library([{**EAGLE, 'ser': []}, *(book(f'k{i}', x, AU) for i, x in enumerate(t))]), before=[('Title', P(line, AU)), CP, CON])
    assert at('A LitRPG Adventure', 'Red Lamp: A LitRPG Adventure') != 'wrong' and at('Lantern Wars', 'Lantern Wars: Kenning', 'Lantern Wars: The Old Harbour') != 'wrong'
    L = C.Library([EAGLE, *(book(f'k{i}', x, AU) for i, x in enumerate(('Lantern Wars: Kenning', 'Lantern Wars: The Old Harbour', 'Dunmore: Deluxe', 'Dunmore: The Saga', 'Dunmore')))]); assert L.labels == {'lanternwars'}


def test_one_broken_answer_hides_no_other(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'REPORT_DIR', str(tmp_path)); z = lambda t: zlib.compress(json.dumps({'b': t}).encode()); K = {'aut871:x:1': (9e9, b'broken'), 'aut871:x:2': (1, z([X, [AU]])), 'aut871:x:3': (9e9, z([])), 'ser863:1': (9e9, b'?')}
    monkeypatch.setattr(E, 'answers1044', lambda: K); L = C.Library([EAGLE]); C.Check.kept(types.SimpleNamespace(A=A, E=E, lib=L)); assert [x['t'] for x in L.listed(EAGLE)] == [X]   # an expired answer counts: a book stays a book
