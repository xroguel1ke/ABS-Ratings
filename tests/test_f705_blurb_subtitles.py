"""F705: screen pitches / reader credits are no subtitle and never a title; Hardcover's author-name and 'Featuring' lines are no subtitle."""
import abs_ratings as A


def test_pitch():
    for s in ('Now an Oscar and BAFTA winning movie', 'the comedy sci-fi classic, read by Stephen Fry', 'Now a Major Motion Picture',
              'Now a hit Netflix series'):
        assert A.new_book_subtitle(s, [], [], 'English', 'X') == '', s
    for s in ("An Astronaut's Journeys", 'The Life of Oscar Wilde', 'Memories of a Chemical Boyhood'):
        assert A.new_book_subtitle(s, [], [], 'English', 'X') == s, s


def test_no_blurb_title():
    assert A.sub_to_title_blocked668("Hitchhiker's Guide to the Galaxy", "Hitchhiker's Guide to the Galaxy",
                                     'the comedy sci-fi classic, read by Stephen Fry', None, 'the comedy sci-fi classic, read by Stephen Fry')
    assert not A.sub_to_title_blocked668('Infinity Blade', 'Infinity Blade', 'Redemption', None, 'Redemption')


def test_hc_bad():
    assert A.hc_sub_bad705('Henry Rider Haggard', ['H. Rider Haggard'])
    assert A.hc_sub_bad705('Featuring Hercule Poirot, Miss Marple, and Mr. Parker Pyne', ['Agatha Christie'])
    assert not A.hc_sub_bad705("An Astronaut's Journeys", ['Michael Collins'])
    assert not A.hc_sub_bad705('Henry and the Haggard Ghost', ['H. Rider Haggard'])
