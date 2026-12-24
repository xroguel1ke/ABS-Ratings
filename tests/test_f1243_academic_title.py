"""F1243 ('Dr Paul Goldsmith', 'Dr. Elen Feuerriegel'): in the non-fiction libraries the academic title goes from authors and narrators; Audible's spelling stays the same person and does not come back."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import abs_series as S
import ebook_meta as E
from tests.test_f924_main_fields import AU, EB, lib  # noqa: F401 (the small library)


@pytest.mark.parametrize('n,want', [('Dr Paul Goldsmith', 'Paul Goldsmith'), ('Dr. Elen Feuerriegel', 'Elen Feuerriegel'), ('Prof. Dr. med. Eva Muster', 'Eva Muster'), ('Prof. Dr. Dr. h. c. Eva Muster', 'Eva Muster'),
                                    ('Dr. Seuss', 'Dr. Seuss'), ('Drew Hayes', 'Drew Hayes'), ('Professor Plum', 'Professor Plum'), ('PD James', 'PD James'), ('Dr. and Mrs. Smith', 'Dr. and Mrs. Smith')])
def test_name(n, want):
    assert S.RE_DR994.sub('', n) == want
    assert A.name_key(n) == A.name_key(want) and S.name_key(n) == S.name_key(want) and E.person_key871(n) == E.person_key871(want)


def test_both_editions_and_no_way_back(lib):
    a = lib.add(AU, 'a', 'Human Evolution', ['Dr. Elen Feuerriegel', 'The Great Courses'], narrators=['Dr. Elen Feuerriegel']); e = lib.add(EB, 'e', 'The Evolving Brain', ['Dr Paul Goldsmith', 'Dr. Seuss'])
    lib.add(AU, 'f', 'A Novel', ['Dr. Rick Scott'], narrators=['Dr. Rick Scott']); lib.add(AU, 'l', 'Locked', ['Dr. Eva Muster'], tags=['lock_authors'])
    for i in 'ael': lib.its[i]['path'] = lib.its[i]['path'].replace('/audiobooks/', '/non_fiction_audiobooks/').replace('/ebooks/', '/non_fiction_books/')
    out = lib.run(); assert sorted(out) == sorted([(a, 'authors', ['Elen Feuerriegel', 'The Great Courses']), (a, 'narrators', ['Elen Feuerriegel']), (e, 'authors', ['Paul Goldsmith', 'Dr. Seuss'])])
    assert lib.run() == []
    A.abs_update('a', a, 'Human Evolution', {'narrators': ['Dr. Elen Feuerriegel']}, lib.md(a), 'audible_meta'); assert not lib.out
