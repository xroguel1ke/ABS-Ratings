import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
PLOT = 'Elijah Hart faces his toughest challenge yet. In a world where every victory is paid for in blood, he must rise or watch as the Trial is forged into a weapon. His friends are gone, the walls are falling, and nobody is coming to help him.'


def test_tail():
    f = lambda h, l='English': E.audio_tail831(h, l)
    assert f(PLOT + ' The fifth volume of the hit series - now available in paperback, ebook, and audiobook!') == PLOT
    assert f(f'<p><b>{PLOT}</b></p><p><i>This audiobook is expertly read by Dennis Kleinman.</i> It was produced by Echo Point.</p>') == f'<p><b>{PLOT}</b></p>'
    assert f(PLOT + ' “I will follow this writer anywhere.” —Gillian Flynn, author of Gone Girl A Macmillan Audio production from Tor Books') == PLOT
    assert f(PLOT) == '' and f('') == ''  # nothing to cut
    assert f('This audiobook is read by Ann Lee. ' + PLOT) == ''  # not at the end
    assert f(PLOT + ' It is narrated by Dr. Ann Lee, and this audiobook is fun.')in (PLOT, '')


def test_choice():
    t = E.desc_choice755('', 'English', '', '', PLOT + ' Now available in paperback, ebook, and audiobook!')[0]
    assert t and 'audiobook' not in t and t.endswith('help him.')
