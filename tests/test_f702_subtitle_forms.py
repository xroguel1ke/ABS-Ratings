"""F702: a library-sort title form ('Time Paradox, The') repeats the title; a full-cast format note is no subtitle."""
import abs_ratings as A


def test_inverted_title_repeats():
    assert A.sub_repeats667('Time Paradox, The', 'The Time Paradox')
    assert A.sub_repeats667('Time Paradox, The', 'Artemis Fowl 6: The Time Paradox')
    assert not A.sub_repeats667('A Novel', 'The Time Paradox')


def test_full_cast_note():
    assert A.new_book_subtitle('Full Cast Production', [], [], 'English', 'The Graveyard Book') == ''
    assert A.new_book_subtitle('A Full-Cast Audio Drama', [], [], 'English', 'X') == ''
    assert A.new_book_subtitle('Tales by Masters of Fantasy', [], [], 'English', 'Unfettered') == 'Tales by Masters of Fantasy'
