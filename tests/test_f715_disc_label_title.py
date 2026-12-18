import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A

SRC = open(os.path.join(os.path.dirname(__file__), '..', 'abs_ratings.py'), encoding='utf-8').read()


def test_disc_suffix_pattern():
    for t in ('Hickory Dickory Dock Disk 01', 'Hickory Dickory Dock - Disc 1', 'Hickory Dickory Dock (CD 02)', 'Hickory Dickory Dock, cd3',
              'Hickory Dickory Dock Disc 1 of 5'):
        assert A.normalize_title_text(A.RE_DISC_SUFFIX715.sub('', t)) == A.normalize_title_text('Hickory Dickory Dock'), t
    for t in ('Disc One', 'The CD Killer', 'Discworld 01', 'Disk Drive', 'Fast Track 2', 'Track 01'):
        assert not A.RE_DISC_SUFFIX715.search(t) or len(A.RE_DISC_SUFFIX715.sub('', t).strip()) < 2, t


def test_wired_without_audible_condition():
    assert "elif 'lock_title' not in tags and RE_DISC_SUFFIX715.search(title)" in SRC
    assert "(the rip's disc / track label)" in SRC
