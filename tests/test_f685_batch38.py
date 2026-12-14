"""F685 (batch 38, popular corpus pop4): a glued 'Audible title: <name>, Book N' sub-series label keeps Audible's title, a narrator the
import had as author goes when Audible's author is added; the --auto scorer accepts the cleaner's deliberate title / narrator forms."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
os.environ.setdefault('DATA_DIR', '/tmp/f685_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import corpus_mess as CM  # noqa: E402

SER = [{'name': 'A Vengeful Realm', 'sequence': '1'}]


def test_series_label_glued685():
    t = 'A Vengeful Realm: The Scales of Balance, Book 1'
    assert A.series_label_glued685(t, 'A Vengeful Realm', 'The Scales of Balance, Book 1', SER) == 'A Vengeful Realm'
    assert A.series_label_glued685(t, 'A Vengeful Realm', 'The Scales of Balance, Book 2', SER) is None   # other number
    assert A.series_label_glued685(t, 'A Vengeful Realm', 'The Scales of Balance', SER) is None           # a volume name, no label
    assert A.series_label_glued685('Other: The Scales of Balance, Book 1', 'Other', 'The Scales of Balance, Book 1', SER) is None
    assert A.series_label_glued685('A Vengeful Realm', 'A Vengeful Realm', 'The Scales of Balance, Book 1', SER) is None  # not glued


def test_narr_as_author685():
    assert A.narr_as_author685(['Jay Boyce', 'Samara Naeymi'], ['Jay Boyce'], ['Samara Naeymi']) == ['Jay Boyce']
    assert A.narr_as_author685(['Jay Boyce', 'Samara Naeymi'], ['Jay Boyce', 'Samara Naeymi'], ['Samara Naeymi']) == ['Jay Boyce', 'Samara Naeymi']
    assert A.narr_as_author685(['Jay Boyce', 'Ann Lee'], ['Jay Boyce'], ['Samara Naeymi']) == ['Jay Boyce', 'Ann Lee']
    assert A.narr_as_author685(['Samara Naeymi'], [], ['Samara Naeymi']) == ['Samara Naeymi']


def test_scorer685():
    assert CM.title_ok("The Hunter's Code 16", "The Hunter's Code", 'Book 16')
    assert CM.title_ok('What Lurks Beyond 1', 'What Lurks Beyond', 'Volume 1')
    assert not CM.title_ok("The Hunter's Code 15", "The Hunter's Code", 'Book 16')
    assert CM.title_ok('Know-It-All', 'Jake Drake', 'Know-It-All', ['Jake Drake'])
    assert not CM.title_ok('Know-It-All', 'Jake Drake', 'Know-It-All', ['Other'])
    assert CM.title_ok('Code of Honor', 'Tom Clancy Code of Honor', None, [], ['Marc Cameron'])
    assert not CM.title_ok('Code of Honor', 'Tom Clancy Code of Honor', None, [], ['Tom Clancy'])
    assert CM.narr_key('Various') == CM.narr_key('Full Cast') == CM.narr_key('a full cast')
    assert CM.pkey('William H. Reid MD MPH') == CM.pkey('William H. Reid')
