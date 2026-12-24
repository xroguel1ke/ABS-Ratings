"""F1240 ('His Dark Materials' 1-3): the file carried Hardcover's record of the German edition - its publisher and year, and the text of the prequel."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collections import Counter
import abs_ratings as A
import ebook_meta as E
import main_fields as MF
import year_imprint as YI
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f825_review_package12 import world  # noqa: F401 (fixture)
E.A = A
PAGE = {'c': [1995, 1997, 2000], 'e': [2005]}
HC = dict(hc=[2000], ey=[2000] * 6 + [2014], omnibus=True)


def test_year_of_a_collection():
    assert YI.settle(PAGE, [2014], **HC)[0] == 2000
    assert YI.settle(PAGE, [2000], **HC) is None  # stable


@pytest.mark.parametrize('page,cur,kw', [
    ({**PAGE, 'e': [2014]}, [2014], {}), ({'c': [1995, 1997]}, [2014], {}), (PAGE, [2001], {}), (PAGE, [2014, 2003], {}),  # ours is on the page / Hardcover's is not / a year apart / the editions here differ
    (PAGE, [2014], {'wd': [2003]}), (PAGE, [2014], {'ol': [1999]}), (PAGE, [2014], {'ey': [1998] + [2000] * 6}), (PAGE, [2014], {'ey': [2000, 2000, 2014]}), (None, [2014], {})])
def test_year_stays(page, cur, kw):
    assert YI.settle(page, cur, **{**HC, **kw}) is None


def test_publisher_of_another_market(monkeypatch):
    k = E.pub_key761('Carlsen'); f = lambda isbn='9781448197705', lang='English', c=(('german', 9), ('english', 1)): MF.other_market1240(E, 'Carlsen', isbn, lang, {k: Counter(dict(c))})
    assert f()
    assert not f(lang='German') and not f(isbn='9783551583949') and not f(isbn='') and not f(c=(('german', 2), ('english', 1))) and not f(c=(('german', 9), ('english', 2))) and not f(c=())


SER = [('Lyra', '1-3')]; PRE = 'In this prequel episode the young aeronaut Scoresby lands with his daemon Hester at the harbour of Novy, where the bears of Iorek and the oil men of Poliakov wait. A battle begins.'
TWO = 'This second novel begins in 1940, right after the first. Having escaped the island with Emma, the children travel to London, the peculiar capital of the world, where they hope to find a cure for their beloved headmistress.'


@pytest.fixture
def sib():
    md = lambda t, n, d: ('l', {'media': {'metadata': {'title': t, 'seriesName': f'Lyra #{n}', 'description': d}}})
    E.index1240([md('Once in the North', '0.5', PRE), md('Hollow Town', '2', TWO), md('The Cruel Prince', '3', ''), md('The Wicked King', '4', '')]); yield; E._SIB1240.clear()


def test_the_text_of_a_sister_book(sib):
    f = E.sibling_text1240
    assert f(PRE, 'The Trilogy', SER) == 'Once in the North' and f(PRE, 'Once in the North', [('Lyra', '0.5')]) == ''
    assert f(TWO, 'Home for Children', [('Lyra', '1')]) == 'Hollow Town' and f(TWO, 'Hollow Town', [('Lyra', '2')]) == ''
    s = "Enter the world of the elves with this complete e-book collection which includes: The Cruel Prince, The Wicked King and more."
    assert f(s, 'The Lost Sisters', [('Lyra', '1.5')]) and f(s, 'The Cruel Prince', [('Lyra', '3')]) == '' and f(s, 'The Lost Sisters', [('Other', '1.5')]) == ''
    assert f('The children travel to London and hope to find a cure.', 'Home for Children', [('Lyra', '1')]) == '' and f('', 'X', SER) == '' and f(PRE, 'X', []) == ''


def test_a_prequel_with_the_same_cast_is_its_own(sib):
    """Review: volume 1 of a prequel trilogy may call itself a prequel novel and shares names with the novella; it names itself, or most of its names are others."""
    f, s = E.sibling_text1240, [('Lyra', '1')]
    assert f(PRE + ' The Early Years is his first book.', 'The Early Years', s) == ''
    assert f(PRE + ' Later he meets Marlena, Corvin, Tobias, Ansgar, Belinda, Dorothea, Friedrich, Gwendolyn, Heinrich and Isolde.', 'Another Volume', s) == ''


def test_the_wrong_house_does_not_come_back(monkeypatch):
    J = {'source': MF.SRC_MARKET, 'old': 'Carlsen', 'new': ''}; monkeypatch.setattr(A, 'journal_last', lambda k, f: J if f == 'publisher' else None)
    assert MF.guard(A, 'l_x', {'publisher': 'Carlsen'}, {}) == {} and MF.guard(A, 'l_x', {'publisher': 'Scholastic', 'isbn': '1'}, {}) == {'publisher': 'Scholastic', 'isbn': '1'}
    J['source'] = 'publisher_hc1012'; assert MF.guard(A, 'l_x', {'publisher': 'Carlsen'}, {}) == {'publisher': 'Carlsen'}


def test_removed_only_with_an_answer_and_replaced_at_once(monkeypatch, sib):
    """Review: without Hardcover's answer the text stays for the next run; with it the right one comes in the same write, never the wrong one again."""
    from test_f830_review_package14 import step
    em = {'title': 'Home for Children', 'series': [{'name': 'Lyra', 'sequence': '1'}], 'description': f'<p>{TWO}</p>'}; OWN = 'A boy finds the ruins of an old orphanage on an island off the coast of Wales and slowly learns that the children who lived there may still be alive. He has to decide whom he can trust, for something with too many teeth has followed him across the water, and the one safe place he knows is falling apart around him.'
    assert 'description' not in step(monkeypatch, em, None)[0]
    assert 'ruins of an old orphanage' in step(monkeypatch, em, [], desc=OWN)[0]['description']
    d = step(monkeypatch, em, [], desc=TWO)[0]['description']; assert 'second novel' not in d
    assert step(monkeypatch, em, [], desc=OWN, tags=['lock_description'])[0].get('description') is None


def test_looked_at_although_known_for_its_isbn(monkeypatch, world):
    """Review: 'The Lost Sisters' had the note 'ib' already (its ISBN had been checked) and would never have been looked at."""
    from test_f830_review_package14 import _bare
    lib, sf, done = world; _bare(lib, sf, description=PRE); seen = []; m = lib['EB'][0]['media']['metadata']
    st = A.rw_json(sf); st['b']['ib'] = f"{m.get('isbn')}|{m.get('title')}"; A.rw_json(sf, st)
    monkeypatch.setattr(E, 'sibling_text1240', lambda d, t, s: 'Once in the North'); monkeypatch.setattr(E, 'isbn_pub_step755', lambda l, it, *a: seen.append(it['id']) or True)
    for _ in range(3): E.run_task(A, ['EB'], sf)
    assert seen == ['b']
