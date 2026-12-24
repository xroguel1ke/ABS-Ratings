"""F1261 ('Camelot'): what a cut leaves of an advertising line is no subtitle either."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, main_fields as MF

RAW = 'The second epic Arthurian tale by the Sunday Times bestselling author of Lancelot'


def test_camelot():
    s = [{'name': 'The Arthurian Tales', 'sequence': '2'}]
    for ser in ([], s): assert A.new_book_subtitle(RAW, ser, [], 'English', 'Camelot', authors=['Giles Kristian']) == ''
    assert MF.clean_subtitle('The second epic Arthurian tale', 'Camelot', ['The Arthurian Tales']) == ''  # the stock, and every later write
    assert MF.clean_subtitle('', 'Camelot', []) == ''
    assert A.aud_label_only722({'subtitle_raw': RAW, 'meta_raw': {}}, {'series': s}, 'English', 'Camelot', ['Giles Kristian'])  # Hardcover's advertising does not come instead


def test_pitches():
    for x in ('The second epic Arthurian tale', 'The gripping new thriller', 'The third thrilling instalment', 'the final novel', 'The fourth and final gripping adventure', 'A brand-new unputdownable mystery', 'The second book in the series'): assert MF.pitch1261(x), x


def test_names_stay():
    for x in ('The Last Castle Rock Story', 'The First Book of A Pitiless Rain', 'First Fall', 'The Final Chapter', 'New Tales by Masters of Fantasy', 'A First Law Novel', 'The Last Epic Tale', 'The untold story', 'An Arthurian tale',
              'The last days of the Third Reich', 'The first gripping history of the Wall', 'A new history of the world', 'The final adventure of Joe Holt', 'The First Novel', 'A Novel', '20th Anniversary Edition', '', None):
        assert not MF.pitch1261(x), x
        if x: assert MF.clean_subtitle(x, 'Something', []) == x


def test_the_number_belongs_to_another_word():
    for x in ('A gripping first contact novel', 'A gripping second world war thriller', 'An addictive second chance story', 'A thrilling second chance romance story', 'The epic last stand story', 'A gripping final girl thriller',
              'The Second Book of Swords', 'The third Dublin Murder Squad mystery', 'Der zweite Roman', 'Der fünfte Fall für Kommissar Bernstein', 'Der dritte spannende Thriller', 'Das erste Abenteuer', 'Kriminalroman'): assert not MF.pitch1261(x), x
