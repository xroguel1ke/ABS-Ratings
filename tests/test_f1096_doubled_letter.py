"""F1096 ('War of Secrets': Audible's 'Phill Kelly' is Hardcover's 'Phil Kelly'): one doubled letter in the author under exactly the same title, with the series number or the year."""
import os, sys, tempfile
os.environ['CONFIG_DIR'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A


def test_one_doubled_letter():
    d = lambda a, b: A.doubled1096([a], [b])
    assert d('Phill Kelly', 'Phil Kelly') and d('Herman Hesse', 'Hermann Hesse') and d('Kate Elliott', 'Kate Elliot')
    for a, b in (('Phil Kelly', 'Phil Kelly'), ('Phil Kelly', 'Paul Kelly'), ('Steve Brusatte', 'Stephen Brusatte'), ('Anne Rice', 'Ann Rice'), ('Phill Kelly', 'Phil Kely'), ('Kelly', 'Kely'), ('Phill Kelly', 'Phil J. Kelly')): assert not d(a, b), (a, b)


def _book(title='War of Secrets', author='Phil Kelly', year=2020, pos=4):
    return {'id': 1, 'title': title, 'slug': 's', 'ratings_count': 5, 'release_year': year, 'contributions': [{'author': {'name': author}}], 'cached_featured_series': {'position': pos, 'series': {'name': 'Space Marine Conquests'}}}


def _ok(book, targets=('War of Secrets',), authors=('Phill Kelly',), year='2020', num='4'):
    A.HC_CTX.update(lang='English', title=targets[0], key=None, wrong849={}, ebook=False, year=year, recent=False)
    return A.hc_acceptable(list(targets), list(authors), book, 0.85, [('Space Marine Conquests', num)], pure=True)[0]


def test_search_hit():
    assert _ok(_book()) and _ok(_book(year=2018)) and _ok(_book(pos=None), num='3')  # number or year
    assert not _ok(_book(year=2018, pos=None)) and not _ok(_book(title='War of the Secrets of Terra')) and not _ok(_book(author='Paul Kelly'))
    assert not _ok(_book(title='Genghis'), targets=('Genghis',))  # one word: John Man / John Mann


def test_cross_check_and_author_stays():
    hc = A.hc_result(_book(), 'search'); aud = {'title_raw': 'War of Secrets', 'authors_raw': ['Phill Kelly'], 'meta_raw': {}}
    assert A.hc_audible_crosscheck(hc, aud)[0] and not A.hc_audible_crosscheck({**hc, 'authors': ['Paul Kelly']}, aud)[0]
    assert not A.hc_audible_crosscheck({**hc, 'title': 'War of Secrets: The Fall'}, aud)[0]
