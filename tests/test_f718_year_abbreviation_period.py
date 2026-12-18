import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import year_source as Y


def test_period_variant_added():
    v = Y.title_variants(['Mr Midshipman Hornblower'])
    assert 'Mr. Midshipman Hornblower' in v and v[0] == 'Mr Midshipman Hornblower'


def test_period_removed_variant():
    assert 'Dr Sleep' in Y.title_variants(['Dr. Sleep'])
    assert 'St Lucy' in Y.title_variants(['St. Lucy'])


def test_plain_titles_unchanged():
    assert Y.title_variants(['Strange the Dreamer']) == ['Strange the Dreamer']
    assert Y.title_variants(['Mrsa Outbreak'])[0] == 'Mrsa Outbreak' and len(Y.title_variants(['Mrsa Outbreak'])) == 1


def test_cache_sig_changes_once():
    assert Y.sig(['Mr Midshipman Hornblower'], ['C. S. Forester']).endswith(' | a718')
    assert not Y.sig(['The Hobbit'], ['J. R. R. Tolkien']).endswith('a718')
