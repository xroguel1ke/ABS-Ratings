"""F1580: audiobook and e-book of one work with two years: the script of an original audio drama; the date of an e-book's file proves no publication. The books are real, the numbers are the stored answers of 2026-12-25."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E
E.A = A


def _ev(hy, ey, eds, h, e, **x):
    b = dict(ey=[y for y, n in dict(eds).items() for _ in range(n)], hc=[min(eds, default=None)], wd=None, ol=None, aud='', last=('', ''), file=lambda: ey, hid='1', lang='English', tr=False, own=False, mine=False, no=(), wd_asked=True, ol_asked=True, veto=lambda y: None)
    return {'h': {**b, **x, **h}, 'e': {**b, **x, **e}}, [('h', True, 'Some Book', 'Ann Author', hy, []), ('e', False, 'Some Book', 'Ann Author', ey, [])]


def P(hy, ey, eds, h=(), e=(), **x):
    ev, rows = _ev(hy, ey, eds, {'aud': '2016', **dict(h)}, dict(e), **x); return {k: v[0] for k, v in E.year_pair_plan960(rows, ev.get).items()}


def D(hy, ey, eds, page, h=(), e=(), stay=None, **x):
    ev, rows = _ev(hy, ey, eds, {'cast': True, 'drama': True, **dict(h)}, {'page': page, **dict(e)}, **x); return {k: v[0] for k, v in E.drama_plan1580(rows, ev.get, stay).items()}


def test_date_of_the_file_proves_nothing():
    """review: 'The Invisible Library' has everything 'Moon Rising' has - file of 22 December 2014, Hardcover's editions and Open Library 2014, © 2015 - and came out in January 2015: the date is that of the production. Only Wikidata's
    2015 told them apart; without its answer a rule on the date writes the wrong year. Both editions of 'Moon Rising' stay as they are"""
    page = {'page': {'c': [2015], 'r': [2015], 's': [2015]}}
    assert not P('2014', '2015', {2014: 1, 2015: 5, 2016: 2, 2023: 4}, e=page, ol=2014)
    assert not P('2015', '2014', {2014: 1, 2015: 5, 2016: 2, 2023: 4}, e=page, ol=2014, hc=[2014, 2015])
    assert P('2014', '2015', {2014: 13}, e=page, ol=2014, wd=2015) != {'e': '2014'}


def test_script_of_an_audio_drama():
    b = {2024: 2, 2025: 1}; p = {'p': [2025]}; stay = {}
    assert D('2024', '2025', b, p, aud='2024', wd=2025, stay=stay) == {'h': '2025'} and stay['e'][:2] == ('h', '2025')   # Tempest Breaker
    assert D('2020', '2020', {2020: 7}, {'p': [2021]}, aud='2020', ol=2021) == {'h': '2021', 'e': '2021'}     # Doctor Aphra
    assert D('2021', '2021', {2021: 5, 2022: 1}, {'p': [2022]}, aud='2021') == {'h': '2022', 'e': '2022'}     # Tempest Runner
    assert not D('2023', '2023', {2023: 3}, {'p': [2023]}, aud='2023') and not D('2025', '2025', b, p, aud='2024', wd=2025)   # The Battle of Jedha; settled


def test_script_needs_its_proof():
    b = {2024: 2, 2025: 1}; p = {'p': [2025]}; x = dict(aud='2024', wd=2025)
    assert not D('2024', '2025', b, p, h={'cast': False}, **x)                                                # one reader ('Blood and Smoke')
    assert not D('2024', '2025', b, p, h={'drama': False}, **x) and D('2024', '2025', b, p, h={'drama': False}, e={'drama': True}, **x)   # many readers of a novel ('The Testaments')
    assert not D('2024', '2025', b, None, **x) and not D('2024', '2025', b, {'p': [2024]}, **x) and not D('2024', '2025', b, {'p': [2024, 2025]}, **x)   # no imprint, or not of that year alone
    assert not D('2024', '2025', {2024: 3}, p, aud='2024')                                                    # nobody else names the year
    assert not D('2024', '2025', b, p, aud='2024', wd=2024) and not D('2024', '2025', b, p, aud='2024', wd=2025, ol=2024)   # a book of the recording's year
    assert not D('2024', '2025', {2023: 1, **b}, p, **x) and not D('2023', '2025', b, p, **x)                 # an adaptation of an older book; a third year here
    assert not D('2024', '2025', b, p, wd_asked=False, **x) and not D('2020', '2025', {2020: 1, 2025: 1}, p, aud='2020', wd=2025)   # not asked; five years later
    assert not D('2024', '2024', b, p, e={'own': True}, **x) and not D('2024', '2025', b, p, h={'no': ('2025',)}, **x)     # yours; undone


def test_words():
    say = lambda t: bool(E.RE_DRAMA1580.search(t))
    assert say('in this full script for the Star Wars audio original Tempest Breaker') and say('in this audiobook original - an expanded adaptation') and say('all-new Star Wars audiobook original')
    assert not say('An Audible Original production') and not say('read by a full cast') and not say('A Macmillan Audio production from Tor Books') and not say('the original audiobook')


def _pass(monkeypatch, tmp_path, hy, ey, eds, page, aud, ol=None, wd=(), said='', stamp=1797698358431, readers=9, kept=(), undone=()):
    """The whole pass on one pair, three times -> the writes of each run"""
    H, B = 'au_h1', 'eb_e1'; monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'LIBRARY_IDS', ['au']); monkeypatch.setattr(A, 'DRY_RUN', False)
    import json; json.dump({'books': {B: {'v': 'right', 'yv': 1, 'yr': page, 'p': [1, stamp], 's': [2, 1797698358431]}}}, open(tmp_path / 'ebook_content.json', 'w')); kept and json.dump(dict(kept), open(tmp_path / 'year_pair877.json', 'w'))
    md = lambda y: {'title': 'Some Book', 'authorName': 'Ann Author', 'authors': [{'name': 'Ann Author'}], 'publishedYear': y, 'seriesName': '', 'language': 'English', 'genres': ['Science Fiction'], 'description': said, 'narratorName': ''}
    L = [('au', {'id': 'h1', 'path': '/data/audiobooks/Ann Author/Some Book {R}', 'media': {'duration': 9000, 'tags': [], 'metadata': md(hy)}}), ('eb', {'id': 'e1', 'path': '/data/ebooks/Ann Author/Some Book', 'media': {'tags': [], 'metadata': md(ey)}})]
    q = {'sig': 'some book | author', 'wd': [{'q': 'Q1', 'l': True, 'y': [y], 's': [], 'dy': 0, 'lb': ['some book']} for y in wd], 'ol': {'y': ol, 't': 'Some Book'} if ol else None, 'wd_ts': 9e9, 'ol_ts': 9e9}
    for n, v in (('HC_CACHE', {k: {'id': 7, 'y': min(eds), 'ey': [y for y, m in eds.items() for _ in range(m)]} for k in (H, B)}), ('YEAR_PAIR877', {}), ('YEAR_IMPRINT1107', {}), ('MANUAL_FIELDS', {}), ('_UNDONE_VAL', {(k, 'publishedYear'): (y,) for k, y in dict(undone).items()}), ('RESULTS', {H: {'status': 'ok', 'compare': {'Jahr': [hy, aud, '']}}}),
                 ('SOURCE_STATE', {H: {'audible': {'st': 'found'}, 'aud': {'release': f'{aud}-08-31', 'narrators_raw': ['x'] * readers}}})): monkeypatch.setattr(A, n, v)
    monkeypatch.setattr(A.YS, 'CACHE', {H: dict(q), B: dict(q)}); monkeypatch.setattr(A, '_EY840', {}, raising=False); monkeypatch.setattr(A, 'journal_last', lambda *a, **k: None); monkeypatch.setattr(A, 'user_year666', lambda *a, **k: False)
    monkeypatch.setattr(E, '_AUDIO_BY750', {('__folder__', E.folder_key739(L[0][1]['path'])): L[0]}); monkeypatch.setattr(E, '_PATH766', {i['id']: i['path'] for _, i in L}); monkeypatch.setattr(E, '_SCRIPT1580', {})
    monkeypatch.setattr(E, 'full', lambda i: next(x for _, x in L if x['id'] == i)); monkeypatch.setattr(E, 'year_writes847', lambda k: []); out = []

    def upd(i, k, t, u, em, src):
        r = E.recorded1404(k); y = int(u['publishedYear'])
        if r and y > r: out[-1].append((i, 'refused', y)); return True   # F1404 in abs_update
        out[-1].append((i, em['publishedYear'], u['publishedYear'])); em['publishedYear'] = u['publishedYear']; return True
    monkeypatch.setattr(A, 'abs_update', upd)
    for _ in range(3): out.append([]); E.year_pair_pass877(L, False, {})
    return out, L


def test_pass_drama(monkeypatch, tmp_path):
    out, L = _pass(monkeypatch, tmp_path, '2020', '2020', {2020: 7}, {'p': [2021]}, 2020, ol=2021, said='performed in this audiobook original by a full cast')
    assert sorted(out[0]) == [('e1', '2020', '2021'), ('h1', '2020', '2021')] and out[1:] == [[], []]
    assert E.recorded1404('eb_e1') == 2021
    for k in ('au_h1', 'eb_e1'): assert not A.guard867(k, {'publishedYear': '2020'}, {'publishedYear': '2021'}, 'Some Book', 'book_year')   # Hardcover's year of the recording does not come back


def test_pass_drama_one_side(monkeypatch, tmp_path):
    out, _ = _pass(monkeypatch, tmp_path, '2024', '2025', {2024: 2, 2025: 1}, {'p': [2025]}, 2024, wd=(2025,), said='the Star Wars <i>audio original</i>')
    assert out == [[('h1', '2024', '2025')], [], []] and not A.guard867('eb_e1', {'publishedYear': '2024'}, {'publishedYear': '2025'}, 'Some Book', 'year_hc767')
    out, _ = _pass(monkeypatch, tmp_path, '2024', '2024', {2024: 2, 2025: 1}, {'p': [2025]}, 2024, wd=(2025,), said='a novel read by many')
    assert out == [[], [], []]


def test_pass_file(monkeypatch, tmp_path):   # the file is dated in the earlier year: no proof
    out, _ = _pass(monkeypatch, tmp_path, '2014', '2015', {2014: 1, 2015: 5}, {'c': [2015], 'r': [2015]}, 2016, ol=2014, stamp=1419938440000); assert out == [[], [], []]


def test_pass_no_date(monkeypatch, tmp_path):
    out, _ = _pass(monkeypatch, tmp_path, '2018', '2019', {2018: 1, 2019: 3}, {'c': [2019]}, 2019, ol=2018); assert out == [[], [], []]   # World Unbound


DOCTOR = ('2020', '2020', {2020: 7}, {'p': [2021]}, 2020)


def test_pass_old_note(monkeypatch, tmp_path):
    """review: the note of an earlier plan (F965 had taken 2021 away from the e-book) kept the e-book at 2020 for ever while the audiobook got 2021"""
    out, L = _pass(monkeypatch, tmp_path, *DOCTOR, ol=2021, said='in this audiobook original', kept={'eb_e1': {'y': '2020', 'bad': '2021', 'adv': 1}})
    assert sorted(out[0]) == [('e1', '2020', '2021'), ('h1', '2020', '2021')] and out[1:] == [[], []]


def test_pass_lost_note_and_undone(monkeypatch, tmp_path):
    out, L = _pass(monkeypatch, tmp_path, *DOCTOR, ol=2021, said='in this audiobook original'); (tmp_path / 'year_pair877.json').unlink()
    L[0][1]['media']['metadata']['publishedYear'] = '2020'; out.append([]); E.year_pair_pass877(L, False, {}); assert out[-1] == [('h1', '2020', '2021')]   # the notes are lost and Hardcover's year came back: once more, noted again
    assert not A.guard867('au_h1', {'publishedYear': '2020'}, {'publishedYear': '2021'}, 'Some Book', 'book_year')
    for k in ('au_h1', 'eb_e1'): assert _pass(monkeypatch, tmp_path / k if (tmp_path / k).mkdir() is None else 0, *DOCTOR, ol=2021, said='in this audiobook original', undone={k: '2021'})[0] == [[], [], []]


def test_words_speak_of_this_work():
    """review: other works, a novel made of the drama, a drama made of a novel"""
    d = E.drama1580
    assert d('A drug lord. In this <b>Star Wars</b> audio original, delve into it.') and d('the full script for the Star Wars audio original Tempest Breaker') and d('in this audiobook original—an expanded adaptation of the acclaimed Marvel comics, read like never before')
    assert not d('A new novel by the author of the audio original Dooku: Jedi Lost.') and not d('The sequel to the audiobook original Tempest Runner!') and not d('') and d('Nothing of the kind.') is False
    assert d('The novelization of the audio original.') is None and d('An audio original based on the classic novel.') is None and d('An audiobook original. Abridged.') is None and d('An audiobook original. Unabridged.')


def test_novel_and_volumes():
    b = {2024: 2, 2025: 1}; p = {'p': [2025]}; x = dict(aud='2024', wd=2025)
    assert not D('2024', '2025', b, p, e={'drama': None}, **x) and not D('2024', '2025', b, p, h={'drama': None}, e={'drama': True}, **x)
    ev, rows = _ev('2024', '2025', b, {'cast': True, 'drama': True}, {'page': p}, **x)
    r = lambda a, b: [(*rows[0][:5], [('Some Saga', a)]), (*rows[1][:5], [('Some Saga', b)])]
    assert E.drama_plan1580(r('1', '1'), ev.get) and not E.drama_plan1580(r('1', '2'), ev.get)
