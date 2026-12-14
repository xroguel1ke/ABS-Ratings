"""F680 (batch 34, real-import replay + messy-start corpus pop1): ad-line subtitles ('The Utterly Addictive ... Sensation'), an
edition note cut when Hardcover has the rest of the subtitle, the title / description language as the ASIN SEARCH store order of a
book without language and ASIN, folder-style 'Series NN - Title' whose title part is Audible's title. Helper / source-level checks;
the run-level rules are covered by the replays."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f680_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402
import abs_series as S  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()


def test_sensation_blurb680():
    assert S.blurb660a('The Utterly Addictive Enemies-To-Lovers Romantasy Sensation')
    assert S.blurb660a('The Gripping Number One Bestseller')
    for t in ('The Hit', 'A Brief History of the Sensation', 'The Sensation', 'Stories of a Phenomenon', 'A Novel'):
        assert not S.blurb660a(t), t


def test_hc_title_tail_rejects_blurb680():
    assert A.hc_title_tail('Brimstone: The Utterly Addictive Enemies-To-Lovers Romantasy Sensation', 'Brimstone') is None


def test_hc_sub_edition_tail680():
    hc = {'subtitle': 'The Acclaimed Guide to Stress, Stress-Related Diseases, and Coping', '_cc_ok': True}
    full = hc['subtitle'] + ' - Now Revised and Updated'
    assert A.hc_sub_edition_tail680(full, hc) == hc['subtitle']
    assert A.hc_sub_edition_tail680(hc['subtitle'] + ' (Revised and Expanded Edition)', hc) == hc['subtitle']
    assert A.hc_sub_edition_tail680(hc['subtitle'] + ' - and More', hc) is None
    assert A.hc_sub_edition_tail680(full, dict(hc, _cc_ok=False)) is None
    assert A.hc_sub_edition_tail680(full, {'subtitle': '', '_cc_ok': True}) is None


def test_search_lang_hint680():
    assert A.search_lang_hint680('Die nächsten fünf Schritte') == 'German'
    assert A.search_lang_hint680('Der Name des Windes') == 'German'
    assert A.search_lang_hint680('The Lord of the Rings') == 'English'
    assert A.search_lang_hint680('Die Hard') is None
    assert A.search_lang_hint680('Dune') is None
    assert A.search_lang_hint680('X', description='Der junge Mann ist nicht mit dem Vater auf die Reise gegangen, und das ist ein Problem für die Familie.') == 'German'
    # search only: never written as the book language
    assert "slang_ = hl680_" in SRC and "'language': hl680_" not in SRC


def test_folder_style_same_title680():
    assert A.folder_style_same_title680('Ringworld 01 - Ringworld', 'Ringworld')
    assert A.folder_style_same_title680('Imperium 01 - Imperium', 'Imperium')
    assert not A.folder_style_same_title680('Hell Mode - Volume 1', 'Hell Mode')
    assert not A.folder_style_same_title680('Ringworld 02 - The Ringworld Engineers', 'Ringworld')
    assert not A.folder_style_same_title680('Ringworld 01', 'Ringworld')
