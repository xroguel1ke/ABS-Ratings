import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_series as S, abs_ratings as A, ebook_meta as E
E.A = A


def test_map():
    m = S.spellings790({'publisher': {'STUDIO ROULEAU INC': 8, 'Studio Rouleau Inc': 7, 'Tor': 25, 'Tor Books': 28, 'ACE': 6, 'Ace': 23, 'Harper Voyager': 44, 'HarperVoyager': 11, 'DAW': 20},
                        'narrators': {'P.J. Ochlan': 1, 'P. J. Ochlan': 4, 'Therese Plummer': 2, 'Thérèse Plummer': 2}})
    assert m['publisher'] == {'studiorouleau': 'Studio Rouleau Inc', 'ace': 'Ace', 'harpervoyager': 'Harper Voyager'}
    assert m['narrators'] == {'pjochlan': 'P. J. Ochlan', 'thereseplummer': 'Thérèse Plummer'}
    again = S.spellings790({'publisher': {'Studio Rouleau Inc': 15}, 'narrators': {}}, m)
    assert again['publisher'] == {'studiorouleau': 'Studio Rouleau Inc'} and not again['narrators']   # kept after the clean-up: Audible still says 'STUDIO ...'
    u = {'publisher': 'STUDIO ROULEAU INC', 'narrators': ['P.J. Ochlan', 'X Y'], 'title': 'T'}
    assert S.apply_spellings790(u, m) == {'publisher': 'Studio Rouleau Inc', 'narrators': ['P. J. Ochlan', 'X Y'], 'title': 'T'}
    v = {'publisher': 'Tor'}; assert S.apply_spellings790(v, m) is v


def test_a_scan_does_not_bring_it_back(monkeypatch, tmp_path):
    f = tmp_path / 's.json'; f.write_text('{"publisher": {"studiorouleau": "Studio Rouleau Inc"}}'); monkeypatch.setattr(A, 'SPELL790_FILE', str(f)); monkeypatch.setattr(A, '_SPELL790', {'mt': None, 'm': {}})
    monkeypatch.setattr(A, 'abs_session', None)   # any request would fail
    assert A.abs_update('i', 'L_i', 'T', {'publisher': 'STUDIO ROULEAU INC'}, {'publisher': 'Studio Rouleau Inc'}, 'audible_meta') is True


def test_pass_dry(monkeypatch, tmp_path):
    monkeypatch.setattr(A, 'SPELL790_FILE', str(tmp_path / 'none.json'))
    it = lambda i, p, n: ('L', {'id': i, 'media': {'metadata': {'title': i, 'publisher': p, 'narratorName': n}}})
    assert E.spelling_pass790([it('1', 'ORION', 'A B'), it('2', 'Orion', 'A B'), it('3', 'Orion', 'A.B')], {}, dry=True) == 1   # 'ab': too short a key


def test_title_tails():
    f = lambda t: E.title_rules755(t, [('S', '1')], ['X Y'], 'English', '')[0]
    assert f('Malibu Rising: A Novel') == {'title': 'Malibu Rising'} and f('By the Grace of the Gods: Volume 13 [Complete]')['title'] == 'By the Grace of the Gods: Volume 13'
    assert f('Flockbound: A Slice of Life, Progression Fantasy') == {'title': 'Flockbound', 'subtitle': 'A Slice of Life, Progression Fantasy'}
    assert not f('Dune: The Butlerian Jihad') and not f('Life: A Novel Approach') and not f('Portal: The Dungeon')


def test_f791_series_label_is_no_subtitle(monkeypatch):
    monkeypatch.setattr(A, 'abs_session', None)
    assert A.abs_update('i', 'L_i', 'T', {'subtitle': 'Bobiverse, Book 1'}, {'subtitle': '', 'series': [{'name': 'Bobiverse', 'sequence': '1'}]}, 'audible_meta') is True
    f = lambda s, n: E.sub_series761(s, [{'name': n}])
    assert f('Codex Alera, Book 6', 'Codex Alera') and f('A Sandman Slim Novel', 'Sandman Slim') and not f('Legend of Drizzt: Dark Elf Trilogy, Book 1', 'Legend of Drizzt') and not f('Eine Erzählung aus Zamonien', 'Drachen')


def test_f795_small_words(monkeypatch):
    f = S.small_words795
    assert f('This Is How You Lose The Time War') == 'This Is How You Lose the Time War' and f('Streets Of Laredo') == 'Streets of Laredo' and f('On The Shoulders of Titans') == 'On the Shoulders of Titans'
    for t in ('The Mad God, The Grand Game 10', 'The Massacre of Mankind: Sequel to The War of the Worlds', 'Volume 2 The End Comes', 'What Dreams Are Made Of', 'The Stand', ''): assert f(t) == t
    monkeypatch.setattr(A, 'abs_session', None)
    assert A.abs_update('i', 'L_i', 'T', {'title': 'Streets Of Laredo'}, {'title': 'Streets of Laredo', 'language': 'English'}, 'audible_meta') is True


def test_f797_titles(monkeypatch):
    f = lambda t, q: E.title_rules755(t, [('Judicator Jane', q)], ['X Y'], 'English', '')[0]
    assert f('Judicator Jane 08', '8') == {'title': 'Judicator Jane 8'} and not f('Judicator Jane 08', '7') and not f('Agent 007', '3')
    assert E.RE_BAD_TITLE733.search('Prequel: Mountain Man, #5') and not E.RE_BAD_TITLE733.search('Mountain Man 5')
    em = {'title': 'The Faraway Paladin: Volume 2', 'authors': [{'name': 'Kanata Yanagino'}], 'series': [], 'language': 'English', 'subtitle': ''}
    it = {'id': '1', 'path': '/data/E/K/S/02 - The Archer of Beast Woods', 'media': {'metadata': {'title': em['title'], 'authorName': 'Kanata Yanagino', 'language': 'English'}}}
    monkeypatch.setattr(E, '_fields_all733', lambda *a, **k: ({'title': 'The Archer of Beast Woods'}, ['x'])); monkeypatch.setattr(E, 'full', lambda i: {'media': {'metadata': em, 'tags': []}})
    monkeypatch.setattr(E, 'lib_series_names732', lambda l: None); got = []; monkeypatch.setattr(A, 'abs_update', lambda *a, **k: got.append(a[3]) or k['written'].update(a[3]) or True)
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(it['path'])): ('AU', {'media': {'metadata': {'title': em['title']}}})})
    assert not E.fields_step733('L', it, False, {}) and not got
    monkeypatch.setattr(E, '_AUDIO_BY750', {}); assert E.fields_step733('L', it, False, {}) and got == [{'title': 'The Archer of Beast Woods'}]
