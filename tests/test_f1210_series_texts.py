"""F1210: the publisher's text for the whole series gives way to the other edition's own text; nothing flips, the audiobook's own text stays, Audible's refresh does not bring the series text back."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_f944_main_step as M
from test_f944_description_source import A, E, World, BLOCK
SERIES = ('Discover the world of the Glass Harbour, the novels that readers in thirty countries have taken to their hearts. Every one of them can be read alone, in any order you like, and each of them opens another '
          'door of the old city, where the tide brings back what was thrown away a hundred years ago and where nobody who lights a lamp at night can be sure of who is going to see it from the water. ')
ONE = ('Mara keeps the lighthouse alone since her brother went out in the storm. When a boat comes in without a crew, she finds his coat on board, and in the coat a letter that is dated tomorrow. She has one night '
       'to learn who wrote it, and the harbour master would rather see the lamp go dark than let her ask the question aloud. ')
TWO = ('Tobin has sold his name to the bank and cannot remember it. In the winter market he meets a girl who calls him by it, and from that hour on two men follow him through the frozen canals of the northern quarter, '
       'one of them with his own face. What he owes is written in a book, and the book is about to be opened. ')
OWN1 = ('A keeper, a coat and a letter from the day after: Mara is no friend of riddles, but this one came in with the tide and carries the hand of her brother. The harbour master wants the lamp put out, the crew of the '
        'empty boat wants its cargo back, and the storm that took them all is on its way home again. ')
NAR = {'narr': 'Ann Reader'}


def world(mp, tmp_path, books, **k):
    mp.setattr(A, 'SCRIPT_DIR', str(tmp_path)); mp.setattr(A, 'SERIES_TEXT1210', {}); mp.setattr(E, 'lib_series_names732', lambda l: set())
    w = World(mp, books, **k)
    for i, (_, it) in w.its.items(): it['media']['metadata']['seriesName'] = f"Glass Harbour #{it['path'].split('/')[-1]}"
    return w


def ids(w): w.run(); n = sorted(i for i, _ in w.writes); w.run(); assert len(w.writes) == len(n), 'the second run changes something'; return n


def test_only_the_shared_opening_goes(monkeypatch, tmp_path):
    w = world(monkeypatch, tmp_path, [('h1', 'HB', '1', 'The Lamp', BLOCK + SERIES + ONE), ('h2', 'HB', '2', 'The Ledger', SERIES + TWO), ('e1', 'EB', '1', 'The Lamp', ONE)])
    assert ids(w) == ['h1'] and w['h1'] == BLOCK + ONE.strip() and os.path.exists(tmp_path / 'series_text1210.json')


@pytest.mark.parametrize('turn', [1, -1])
def test_both_volumes_in_one_run_in_any_order(monkeypatch, tmp_path, turn):
    w = world(monkeypatch, tmp_path, [('e1', 'EB', '1', 'The Lamp', SERIES + ONE), ('e2', 'EB', '2', 'The Ledger', SERIES + TWO), ('h1', 'HB', '1', 'The Lamp', OWN1 + 'Now available in paperback, ebook, and audiobook!'), ('h2', 'HB', '2', 'The Ledger', TWO)][::turn])
    assert ids(w) == ['e1', 'e2'] and w['e1'] == OWN1.strip() and w['e2'] == TWO.strip()  # no word of the audiobook in the e-book
    assert not A.SERIES_TEXT1210  # Audible has no say in an e-book


@pytest.mark.parametrize('h1,h2,e1,num2', [
    (SERIES + ONE, SERIES + TWO, SERIES + ONE.replace('Mara', 'Maria'), '2'),               # the twin carries the series text too
    (SERIES[:275] + ONE + OWN1 + TWO, SERIES[:275] + 'It is a tale of the sea. ' + TWO[::-1], OWN1, '2'),  # only the opening is the same
    (SERIES + ONE, SERIES + TWO, 'Mara finds a letter that is dated tomorrow. The storm that took her brother is coming home, and the lamp has to burn until the morning comes, whatever the harbour master says.', '2'),  # a teaser
    (SERIES + ONE, SERIES + TWO, '“Wonderful.” —The Times “A triumph of the art.” —The Herald “I could not put it down for a single hour.” —Jane Roe “The best book of the year by far.” —The Post “Masterly.” —The Sun', '2'),
    (SERIES + ONE, SERIES + TWO, OWN1 + 'This edition includes the novels The Lamp and more.', '2'),    # a bundle
    (SERIES + ONE, SERIES + TWO, OWN1 + 'With the whole of The Ledger.', '2'),                         # names another volume
    ('Starring a full cast. ' + SERIES + ONE, 'Starring a full cast. ' + SERIES + TWO, OWN1, '2'),     # sells this production
    (SERIES + ONE, SERIES + TWO, M.DANISH + M.DANISH, '2'),                                            # another language
    (SERIES + ONE, SERIES + ONE + 'And more.', OWN1, '1')])                                            # the same volume in another edition
def test_what_stays(monkeypatch, tmp_path, h1, h2, e1, num2):
    w = world(monkeypatch, tmp_path, [('h1', 'HB', '1', 'The Lamp', h1), ('h2', 'HB', 'x', 'The Ledger', h2), ('e1', 'EB', '1', 'The Lamp', e1)])
    w.its['h2'][1]['media']['metadata']['seriesName'] = f'Glass Harbour #{num2}'
    ids(w); assert w['h1'] == h1


def test_locked(monkeypatch, tmp_path):
    w = world(monkeypatch, tmp_path, [('h1', 'HB', '1', 'The Lamp', SERIES + ONE, {'tags': ['lock_description']}), ('h2', 'HB', '2', 'The Ledger', SERIES + TWO), ('e1', 'EB', '1', 'The Lamp', ONE)]); assert ids(w) == []


def test_audible_does_not_bring_it_back(monkeypatch):
    class Every(dict):
        def get(s, k, d=None): return A.text_mark1210(ONE)
        def __getitem__(s, k): return A.text_mark1210(ONE)
    aud = '<p>' + SERIES + ONE + '</p>'
    monkeypatch.setattr(A, 'SERIES_TEXT1210', {}); assert M.step(monkeypatch, '<p>' + ONE + '</p>', aud) == (SERIES + ONE).strip()  # without the mark Audible wins as always
    monkeypatch.setattr(A, 'SERIES_TEXT1210', Every()); assert M.step(monkeypatch, '<p>' + ONE + '</p>', aud) == ONE.strip()
    assert M.step(monkeypatch, '<p>' + TWO + '</p>', aud) == (SERIES + ONE).strip()  # another text stands there now


def test_tidied_later_it_is_still_ours(monkeypatch, tmp_path):
    """Review: a later tidying rule changes the text; without a new fingerprint Audible's series text would come back. The marks another process wrote stay in the file."""
    w = world(monkeypatch, tmp_path, [('h1', 'HB', '1', 'The Lamp', '<p>' + ONE + '</p><p>Overview** * * *</p>'.replace('Overview', '')), ('h2', 'HB', '2', 'The Ledger', SERIES + TWO)])
    key = next(f"{l}_{i['id']}" for i_, (l, i) in w.its.items() if i_ == 'h1'); A.SERIES_TEXT1210[key] = A.text_mark1210(w['h1']); old = w['h1']
    A.rw_json(str(tmp_path / 'series_text1210.json'), {'HB_other': 'abc'}); w.run()
    assert w['h1'] != old and A.series_text1210(key, w['h1']) and A.rw_json(str(tmp_path / 'series_text1210.json'))['HB_other'] == 'abc'


@pytest.mark.parametrize('lead,ok', [
    ('Read the award-winning, critically acclaimed, multi-million-copy-selling science-fiction phenomenon – now a Netflix Original Series from the creators of Game of Thrones. ', 1),
    ('READ THE NOVEL THAT IGNITED THE PHENOMENON!', 1), ('<b>Read the <i>New York Times</i> bestselling book that inspired the hit movies!</b><br /><br /> ', 1),
    ('Read the modern classic about a young witch and her clever cat that started it all! ', 0), ('Read the phenomenon. ', 0), ('Read the novel that started the war! ', 0),
    ('Now a major motion picture. ', 1), ('Read the bestselling novel that inspired the hit series Dark Matter! ', 0), ('Read by Hugh Fraser. ', 0)])
def test_opening_praise(lead, ok):
    t = A.desc_tidy940(lead + ONE); assert t.strip() == (ONE.strip() if ok else (lead + ONE).strip()) and A.desc_tidy940(t) == t
    if ok: assert A.desc_tidy940(f'<p>{lead}{ONE.strip()}</p>') == f'<p>{ONE.strip()}</p>'
    if ok: assert A.desc_tidy940(lead + 'Too short.') == (lead + 'Too short.').strip()
