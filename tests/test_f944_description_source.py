"""F942 - F945 over the stock (ebook_meta.texts_pass940): a faulty text takes the other edition's / the kept Hardcover text, nothing flips."""
import copy, os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A
BASE = ('Violet Sorrengail was supposed to enter the quadrant of the scribes and to live a quiet life among the books. Now the general has ordered her to join the '
        'hundreds of candidates who want to become the elite of the country: the dragon riders. ')
WHOLE = BASE + 'But when you are smaller than everyone else, death is only a heartbeat away, because the dragons do not bond to fragile humans.'
CUT = BASE + 'But when you are smaller than...'
OTHER = ('The war with the northern kingdom has begun and the captain has to bring his last ship through the ice. Nobody on board knows that the man who sold them the map '
         'is the same one who burned the harbour, and that he is still on the ship with them.')
SPANISH = 'La primera expedición al planeta fue un fracaso. Se enviaron cuatro matrimonios con la misión de colonizar el planeta y ninguno de ellos ha vuelto a la tierra, pero un niño que nació en la nave vive todavía entre los marcianos y no entiende nada de los hombres.'
DANISH = 'Chefen på skibet er på det nærmeste sindssyg. Han vakler på grænsen til galskab, og det går ud over hans mandskab. Horatio er den yngste løjtnant om bord, men han er alligevel med, da de øvrige diskuterer, om de skal begå mytteri.'
BLOCK = '─── Ratings & Infos ───<br />Hardcover (58):<br />⭐⭐⭐⭐ 4.4 / 5 - Rating<br />───────────────<br />'


class World:
    def __init__(s, monkeypatch, books, hc=None):
        """books: (id, 'HB' / 'EB', folder, title, text, extra)"""
        s.its, s.writes = {}, []
        for i, kind, folder, title, text, *x in books:
            x = x[0] if x else {}
            s.its[i] = (kind, {'id': i, 'path': f'/{kind}/Author/{folder}', 'media': {'tags': x.get('tags', []), 'metadata': {'title': title, 'language': x.get('lang', 'English'), 'authorName': 'Jane Doe',
                               'narratorName': x.get('narr', ''), 'description': text}}})
        monkeypatch.setattr(A, 'LIBRARY_IDS', ['HB']); monkeypatch.setattr(A, 'RESULTS', {f'HB_{i}': {'status': 'ok'} for i in s.its}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
        monkeypatch.setattr(E, 'folder_key739', lambda p: ('a', p.split('/')[-1])); monkeypatch.setattr(E, 'hc_kept942', lambda k: (hc or {}).get(k.split('_')[1], ''))
        monkeypatch.setattr(E, 'full', lambda i: copy.deepcopy(s.its[i][1])); monkeypatch.setattr(A, 'DRY_RUN', False)
        def upd(iid, key, title, up, em, source, **k): s.its[iid][1]['media']['metadata'].update(up); s.writes.append((iid, source)); return True
        monkeypatch.setattr(A, 'abs_update', upd)

    def run(s, **k): return E.texts_pass940(list(s.its.values()), {i: {'t': 1} for i in s.its}, **k)

    def __getitem__(s, i): return s.its[i][1]['media']['metadata']['description']


def once(w, *ids):
    w.run(); assert sorted(i for i, _ in w.writes) == sorted(ids), w.writes
    n = len(w.writes); w.run(); assert len(w.writes) == n, 'the second run changes something'


def test_f944_cut_text_takes_the_twin_and_keeps_the_block(monkeypatch):
    w = World(monkeypatch, [('e', 'EB', 'F', 'Fourth Wing', BLOCK + CUT), ('h', 'HB', 'F', 'Fourth Wing', WHOLE)])
    once(w, 'e'); assert w['e'] == BLOCK + WHOLE and w.writes == [('e', 'desc_source942')]
    w = World(monkeypatch, [('h', 'HB', 'F', 'Fourth Wing', CUT)], {'h': WHOLE}); once(w, 'h'); assert w['h'] == WHOLE  # the kept Hardcover text


def test_f944_no_source_locked_dry_or_unprocessed(monkeypatch):
    once(World(monkeypatch, [('e', 'EB', 'F', 'Fourth Wing', CUT)]))
    for tag in ('lock_description', 'lock_all', 'lock_metadata'): once(World(monkeypatch, [('e', 'EB', 'F', 'Fourth Wing', CUT, {'tags': [tag]}), ('h', 'HB', 'F', 'Fourth Wing', WHOLE)]))
    w = World(monkeypatch, [('e', 'EB', 'F', 'Fourth Wing', CUT), ('h', 'HB', 'F', 'Fourth Wing', WHOLE)])
    w.run(dry=True); E.texts_pass940(list(w.its.values()), {}); assert not w.writes
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {'EB_e': {'description': 1}}); w.run(); assert not w.writes


@pytest.mark.parametrize('end', ['Sam and Adam may make the choice for her...', 'was es mit dem Erbe auf sich hat...', 'when the war of the First Empire begins: AGE OF WAR', 'and the world will never be the same.'])
def test_f944_cliffhanger_is_not_cut(end): assert not A.cut944(BASE + end)


def test_f944_shop_limit(monkeypatch):
    t = (WHOLE + ' ') * 2 + OTHER; t = t[:t.rindex(' ', 0, 900)] + ' only extraordinary...'
    whole = t.replace('only extraordinary...', 'for an extraordinary price is still on board.')
    assert E.limit944(t, whole) and not E.limit944(t, t.replace('...', '. And then'))
    assert not E.limit944(t, OTHER) and E.limit944(t.replace('only extraordinary', 'in the skies as it is'), OTHER)  # 'Daemon': a text of its own proves nothing


def test_f944_own_text_without_the_cut_sentence(monkeypatch):
    """'Talking to Strangers', 'Into Thin Air': another text that is no longer never replaces a good one - only the cut sentence goes; a clearly longer one is taken ('The Future of Geography')."""
    own = '<p>' + OTHER + '</p><p>' + BASE + '</p>'; other = ' '.join('The river town of Marl has a new teacher and he is not what he says to the people who live there.' for _ in range(5))
    w = World(monkeypatch, [('e', 'EB', 'F', 'Dune', own.replace('riders. </p>', 'riders. Now Mr. Smith is throwing our...</p>')), ('h', 'HB', 'F', 'Dune', other)]); once(w, 'e')
    assert w['e'] == own.replace('riders. </p>', 'riders.</p>')
    w = World(monkeypatch, [('e', 'EB', 'F', 'Dune', own.replace('riders. </p>', 'riders. Now Mr. Smith is throwing our...</p>')), ('h', 'HB', 'F', 'Dune', other + ' ' + other.replace('Marl', 'Pern'))]); once(w, 'e'); assert 'Pern' in w['e']


def test_f944_checked_books_are_left_out(monkeypatch):
    """The kept fingerprints: nothing is judged twice, a new text of the twin is; a write that did not happen is never kept."""
    w = World(monkeypatch, [('e', 'EB', 'F', 'Dune', CUT), ('h', 'HB', 'F', 'Dune', CUT), ('x', 'EB', 'G', 'Emma', OTHER)]); memo, n = {}, []
    orig = E.text_from942; monkeypatch.setattr(E, 'text_from942', lambda *a: n.append(1) or orig(*a))
    w.run(memo=memo); assert len(n) == 3 == len(memo); w.run(memo=memo); assert len(n) == 3 and not w.writes
    w.its['h'][1]['media']['metadata']['description'] = WHOLE
    upd = A.abs_update; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: False)  # held back
    w.run(memo=memo); w.run(memo=memo); assert not w.writes and w['e'] == CUT
    monkeypatch.setattr(A, 'abs_update', upd); w.run(memo=memo); assert w['e'] == WHOLE
    w.its['e'][1]['media']['metadata']['description'] = CUT; monkeypatch.setattr(A, 'undone_before', lambda k, f, v: True); w.run(memo=memo); assert w['e'] == CUT  # you undid it


def test_f944_memo_file(monkeypatch, tmp_path):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); d = E.texts_memo940(); assert d['k'] == {}
    d['k']['a'] = 'x'; A.rw_json(str(tmp_path / E.TEXTS_FILE940), d); assert E.texts_memo940()['k'] == {'a': 'x'}
    for bad in ('[]', '{"v": 1, "k": 2}', 'broken', '{"v": "other code", "k": {"a": "x"}}'): (tmp_path / E.TEXTS_FILE940).write_text(bad); assert E.texts_memo940()['k'] == {}


def test_readers_instead_of_listeners(monkeypatch):
    s = WHOLE + ' Taking listeners from the old wars to today, the book shows how our ideas of the world were made.'
    w = World(monkeypatch, [('e', 'EB', 'F', 'Dune', s), ('h', 'HB', 'F', 'Dune', s)]); once(w, 'e'); assert w['e'] == s.replace('listeners', 'readers') and w['h'] == s


def test_listeners_quotes_behind_the_text(monkeypatch):
    tail = '<br /><br /><b>The entire series is narrated by Ben Allen. Listeners love the series in audio:</b><br /><br />‘Fantastic narration that really got you to imagine this world’<br /><br />‘Distinct with masterful accents’'
    w = World(monkeypatch, [('e', 'EB', 'F', 'Dune', SPANISH), ('h', 'HB', 'F', 'Dune', OTHER + ' ' + WHOLE + tail, {'narr': 'Ben Allen'})]); once(w, 'e'); assert w['e'] == OTHER + ' ' + WHOLE


def test_f945_language(monkeypatch):
    assert A.text_language(SPANISH) == 'Spanish' and A.text_language(DANISH) == 'Danish' and A.text_language(WHOLE) == 'English'
    w = World(monkeypatch, [('e', 'EB', 'F', 'Stranger', SPANISH), ('h', 'HB', 'F', 'Stranger', WHOLE)]); once(w, 'e'); assert w['e'] == WHOLE
    w = World(monkeypatch, [('h', 'HB', 'F', 'Stranger', DANISH), ('e', 'EB', 'G', 'Stranger', WHOLE)], {'h': DANISH}); once(w, 'h')  # the edition in another folder
    once(World(monkeypatch, [('e', 'EB', 'F', 'Stranger', SPANISH), ('h', 'HB', 'F', 'Stranger', DANISH)]))  # none in the book's language


def test_f942_shared_text(monkeypatch):
    w = World(monkeypatch, [('a', 'HB', '1', 'Shield Hero, Volume 1', WHOLE), ('b', 'HB', '3', 'Shield Hero, Volume 3', WHOLE), ('c', 'EB', '3', 'Shield Hero, Volume 3', OTHER)])
    once(w, 'b'); assert w['b'] == OTHER and w['a'] == WHOLE
    once(World(monkeypatch, [('a', 'EB', '1', 'Weirkey 1', WHOLE), ('b', 'EB', '3', 'Weirkey 3', WHOLE)]))  # nothing better: not cleared
    once(World(monkeypatch, [('a', 'EB', '1', "The Philosopher's Stone", WHOLE), ('b', 'HB', '1', "The Philosopher's Stone", WHOLE)]))  # both editions of one book
    once(World(monkeypatch, [('a', 'EB', '1', 'Arch 1', WHOLE), ('b', 'EB', '3', 'Arch 3', WHOLE), ('c', 'HB', '3', 'Arch 3', WHOLE)]))  # the twin has the same text


def test_audio_wording(monkeypatch):
    lead = '<p>Now with three bonus chapters read by Teddy Hamilton. Download the title again.</p><p>'
    w = World(monkeypatch, [('e', 'EB', 'F', 'Fourth Wing', CUT), ('h', 'HB', 'F', 'Fourth Wing', lead + BASE + '</p><p>' + WHOLE + '</p>')]); once(w, 'e'); assert 'read by' not in w['e']
    w = World(monkeypatch, [('e', 'EB', 'F', 'The Sparrow', WHOLE + ' © 1996 by Mary Doria Russell. ℗ 1996 Brilliance Audio, all rights reserved.')]); once(w, 'e'); assert w['e'] == WHOLE
    once(World(monkeypatch, [('h', 'HB', 'F', 'Dune', WHOLE + ' Narrated by Jane Roe.')]))  # right on an audiobook
    once(World(monkeypatch, [('e', 'EB', 'F', 'Fourth Wing', CUT), ('h', 'HB', 'F', 'Fourth Wing', WHOLE + ' The characters are distinct with masterful accents.')]))


def test_f943_lost_letter(monkeypatch):
    x = [('x%d' % i, 'EB', 'X%d' % i, 'Book %s' % 'abc'[i], OTHER + ' Her fiancé waits for the %s time.' % ('first', 'second', 'third')[i]) for i in range(3)]
    w = World(monkeypatch, [('e', 'EB', 'F', 'Dracula', WHOLE + ' Lucy is the fianc\ufffde of Arthur, her fianc\ufffd.')] + x); once(w, 'e')
    assert w['e'].endswith('fianc\ufffde of Arthur, her fiancé.') and w.writes[0][1] == 'desc_tidy940'  # 'fiancée' is not known here: no guess


def test_f944_audible_does_not_take_it_back():
    assert A.audible_broken944(CUT, WHOLE, 'English') and not A.audible_broken944(WHOLE, OTHER, 'English') and not A.audible_broken944(CUT, CUT, 'English') and not A.audible_broken944(CUT, '', 'English')


def test_f942_brake_knows_the_pass():
    import brake
    assert {'desc_tidy940', 'desc_source942'} <= brake.EVERY_RUN
