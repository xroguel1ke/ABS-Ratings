import os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, abs_series as S


def test_folder_title():
    f = lambda t, d, au, s, q, l='English': S.folder_title800(t, '/x/' + d, [au], [{'name': s, 'sequence': q}] if s else [], l)
    assert f('Conn Iggulden - Emperor - 4 The Gods Of War', '04 - The Gods of War {Paul Blake}', 'Conn Iggulden', 'Emperor', '4') == 'The Gods of War'
    assert f('01 - Battleground', '07 - Battleground {X}', 'Joshua Dalzelle', 'Expansion Wars', '7') == 'Battleground'
    assert f('Starfall (Unabridged)', '02 - Starfall {X}', 'A B', 'S', '2') == 'Starfall'
    assert f('Author Name - Who Goes There?', 'Who Goes There {X}', 'Author Name', '', '') == 'Who Goes There?'
    for t, d, au, s, q in (('Mistborn - The Final Empire', '01 - The Final Empire {X}', 'B S', 'Mistborn', '1'), ('Star Wars - Bloodline', 'Bloodline {X}', 'C G', 'Star Wars', ''),
                           ('The Gods of War', '04 - The Gods of War {X}', 'C I', 'Emperor', '4'), ('Legion - Skin Deep', '02 - Skin Deep {X}', 'B S', 'Legion', '2'),
                           ('Emperor - 5 The Gods of War', '04 - The Gods of War {X}', 'C I', 'Emperor', '4'), ('1984 - A Graphic Tale', '1984 {X}', 'G O', '', '')): assert f(t, d, au, s, q) is None, t


def test_spoken_language(monkeypatch):
    monkeypatch.setattr(A, 'NARR_LANG801', {A.name_key('Paul Blake'): Counter(English=5), A.name_key('Both Ways'): Counter(English=3, German=1), A.name_key('One Book'): Counter(German=1)})
    en, de = 'The captain and his men sail to the coast and he has to find the way home with the ship.', 'Der Kapitän und seine Männer segeln an die Küste, und er muss mit dem Schiff den Weg nach Hause finden.'
    g = A.spoken_language801
    assert g('Stalingrad', '', '', ['Paul Blake']) == 'English' and g('Stalingrad', '', de, ['Paul Blake']) is None and g('Der Weg und das Ziel', '', '', ['Paul Blake']) is None
    assert g('Stalingrad', '', en, ['Both Ways']) is None and g('Stalingrad', '', en, ['One Book']) is None
    assert g('A Ship of the Line', '', en, ['Nobody Known']) == 'English' and g('Stalingrad', '', en, ['Nobody Known']) is None and g('Der Turm und die Nacht', '', en, []) is None
