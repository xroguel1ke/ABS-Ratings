"""F820: whole sentences about the recording leave an e-book's description, the plot stays complete."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A
PLOT = ('Natürlich weiß Harry, dass das Zaubern in den Ferien strengstens verboten ist, und trotzdem befördert er seine schreckliche Tante mit einem Schwebezauber an die '
        'Decke. Die Konsequenz ist normalerweise der Schulverweis, nicht so bei Harry, denn im Ministerium behandelt man ihn wie ein rohes Ei.')


def test_f820_sentence_out():
    assert E.audio_sentences820('<p>Rufus Beck liest Band 3 von Harry Potter. ' + PLOT + '</p>', 'German') == '<p>' + PLOT + '</p>'
    new, why, rev = E.desc_choice755('<p>Rufus Beck liest Band 3 von Harry Potter. ' + PLOT + '</p>', 'German'); assert new == '<p>' + PLOT + '</p>' and 'sentences' in why and not rev


def test_f820_refused():
    f = E.audio_sentences820
    assert f('<p>' + PLOT + '</p>', 'German') == ''                                            # nothing about the recording
    assert f('<p>Rufus Beck liest Band 3, während ' + PLOT[0].lower() + PLOT[1:40] + '</p>', 'German') == ''  # no clean rest
    assert f('<p>Read by <b>Ben</b> Whishaw and others. ' + 'The plot of the story goes on and on in many good words here. ' * 6 + '</p>', 'English') == ''  # across a tag
    assert f('<p>' + 'His signature humor meets a plot of war and magic in the old city of the north. ' * 4 + 'Read by none other than narrator R.C. Bray. The end comes soon.</p>', 'English') == ''
    assert f('<p>Audie Award Finalist, Fantasy, 2016 After the War of the Gods, the demons were cast out and fell to the world. ' + 'Mankind was nearly eradicated by the demons of the sea. ' * 5 + '</p>', 'English') == ''
