import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
F = lambda t='Reaper Man', s=None, g=('Fantasy',): {'title': t, 'subtitle': s, 'genres': list(g)}


def test_rule():
    f = E.twin_no_sub835
    assert f('Le faucheur', 'Reaper Man', F()) and f('A Discworld Big Comic', 'Mort', F('Mort')) and f('Stormbringer', 'Nova Terra: Stormbringer', F('Nova Terra: Stormbringer')) and f('Play', 'Lords and Ladies', F(g=()))
    assert not f('', 'X', F()) and not f(None, 'X', F()) and not f('Le faucheur', 'X', F(s='A Discworld Novel'))
    assert not f('The Triumph and Tragedy of the Roman Republic', 'Rubicon', F('Rubicon: The Triumph and Tragedy of the Roman Republic', g=('History',)))
    assert not f('The Epic Story of the Roman World', 'Rubicon', F('Rubicon', g=('History',)))
