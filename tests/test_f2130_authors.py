"""F2130 - F2134 (2026-12-26): the further author who is missing, who is no author, an accent never lost to a majority."""
import collections, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A
import abs_series as S
import ebook_meta as E
import first_credits as FC
import first_run as FR
import graphic_audio as G
from test_f889_co_authors import _stock

GO, RO = 'Christie Golden', 'Aaron Rosenberg'
AL = ['Daniel Goleman']; TW = 'In the last twenty years, meditation. Two friends at Harvard, <b>Daniel Goleman</b> and Richard Davidson, sweep away the misconceptions.'


def _book(monkeypatch, tmp_path, hc, file, t='Rama Revealed', desc='', new=False, own=GO, page='', **kw):
    """the pass of the stock for an e-book of <own> in his folder; the file's record names <file>"""
    run, by, log = _stock(monkeypatch, tmp_path, [own], [own], hc, page, **kw)
    for i in ('1', '2'): by[i]['path'] = by[i]['path'].replace('/X/', f'/{own}/'); by[i]['media']['metadata']['description'] = desc; by[i]['addedAt'] = int(time.time() * 1000) if new else 1
    E._AUDIO_BY750.clear(); E._AUDIO_BY750[('__folder__', E.folder_key739(by['2']['path']))] = ('a', by['2']); E._OPF871['d']['1'] = {'a': file, 't': t}
    was = E.full
    def full(i): x = was(i); x['media']['metadata']['description'] = desc; return x
    monkeypatch.setattr(E, 'full', full)
    return run


def test_f2130_file_names_the_other_author(monkeypatch, tmp_path):
    run = _book(monkeypatch, tmp_path, [RO, GO], [RO]); assert run() == [f'{GO}, {RO}'] * 2 and run() == [f'{GO}, {RO}'] * 2  # the folder's author first, twice the same
    assert _book(monkeypatch, tmp_path, [RO, GO], [GO, RO])() == [GO] * 2  # beside the author it may be a translator / illustrator: the title page decides
    assert _book(monkeypatch, tmp_path, [RO, GO], [RO], t='The Last Guardian')() == [GO] * 2  # the record of another book
    assert _book(monkeypatch, tmp_path, [GO], [RO])() == [GO] * 2  # Hardcover does not know him here
    assert _book(monkeypatch, tmp_path, [RO, GO], [RO], roles=[RO])() == [GO] * 2 and _book(monkeypatch, tmp_path, [RO, GO], [RO], tags={'1': ['lock_authors'], '2': ['lock_authors']})() == [GO] * 2
    s = lambda a, b: a == b
    assert FC.alone2130([RO], RO, s) and not any(FC.alone2130(x, RO, s) for x in ([], None, [GO], [RO, GO])) and not FC.alone2130(['Quof'], 'Quof', s) and not FC.alone2130([f'{RO} & {GO}'], f'{RO} & {GO}', s)


def test_f2131_the_text_joins_them():
    J = FC.joined2131; D = 'Richard J. Davidson'
    assert J(TW, AL, D) and J('Von Daniel Goleman und Richard J. Davidson.', AL, D) and J('Richard Davidson &amp; Daniel Goleman show', AL, D) and J('Bestselling authors Daniel Goleman and Richard Davidson unveil', AL, D)
    for t in ('', None, 'By Daniel Goleman. Richard Davidson is a friend.', 'Goleman and Davidson', 'Translated by Daniel Goleman and Richard Davidson', 'For fans of Daniel Goleman and Richard Davidson', 'With a foreword by Daniel Goleman and Richard Davidson',
              "In the vein of Daniel Goleman and Richard Davidson's books", 'Daniel Goleman and Richard Davidsonson', 'Praised by Daniel Goleman and Richard Davidson', 'Read by Daniel Goleman and Richard Davidson', 'Featuring unpublished stories, “standouts” (PW) by Daniel Goleman and Richard Davidson'): assert not J(t, AL, D), t
    assert not J('Homer and Virgil', ['Homer'], 'Virgil') and not J('x ─── Ratings Daniel Goleman and Richard Davidson', AL, D)


def test_f2131_pass(monkeypatch, tmp_path):
    hc = [*AL, 'Richard J. Davidson']; both = 'Daniel Goleman, Richard J. Davidson'
    assert _book(monkeypatch, tmp_path, hc, AL, desc=TW, new=True, own=AL[0])() == [both] * 2
    assert _book(monkeypatch, tmp_path, hc, AL, desc=TW, own=AL[0])() == AL * 2 and _book(monkeypatch, tmp_path, AL, AL, desc=TW, new=True, own=AL[0])() == AL * 2  # a book of the stock: no request; Hardcover without him


def hc(*x): return [{'contribution': r, 'author': {'name': n}} for n, r in x]
def test_f2132_who_is_no_author():
    N = lambda names, lead, h, g=(), d='': [n for n, _ in FC.no_author2132(names, lead, h, g, E.NO_AUTHOR783, A.name_key, d)]
    DA, TO = 'Daisuke Aizawa', 'Touzai'; W, D = 'Greg Weisman', 'Samwise Didier'
    assert N([DA, TO], DA, hc((DA, 'Author')), ['Light Novel']) == []  # review: a second writer or the real name beside the pen name looks the same
    assert N([DA, TO], DA, hc((DA, 'Author')), ['Light Novel'], 'A shadow. Illustrated by Touzai.') == [] and N([DA, 'Abe Tsukasa'], DA, hc((DA, 'Author')), ['Light Novel'], 'A shadow. Illustrated by Abe Tsukasa.') == ['Abe Tsukasa']
    assert N([DA, TO], DA, hc((DA, 'Author'), (TO, 'Illustrator'))) == [TO] and N([DA, TO], DA, hc((DA, None), (TO, 'Translator')), ['Manga']) == [TO]
    assert not N([DA, TO], DA, hc((DA, 'Author')), ['Fantasy']) and not N([DA, TO], TO, hc((DA, 'Author')), ['Light Novel']) and not N([DA, TO], DA, hc((DA, 'Author'), (TO, 'Author'), (TO, 'Illustrator')), ['Light Novel'])
    assert not N([DA, TO], DA, hc((DA, 'Original Creator')), ['Light Novel']) and not N([DA, TO], DA, [], ['Light Novel']) and not N([DA], '', hc((TO, 'Author')), ['Light Novel'])
    assert N([W, D], W, hc((W, 'Author')), ["Children's"], 'Aram sails. Illustrated by Samwise Didier.') == [] and N([W, D], W, hc((W, 'Author')), ['Fantasy'], 'Aram sails. Illustrated by Samwise Didier.') == [D]
    assert not N([W, D], W, hc((W, 'Author')), ['Fantasy'], 'Written and illustrated by Samwise Didier.') and not N([W, D], W, hc((W, 'Author')), ['Fantasy'])  # silence alone: 'Factfulness', 'The Coming Wave'
    assert not N(['Brandon Sanderson', 'Fritz Casas'], 'Brandon Sanderson', hc(('Brandon Sanderson', 'Author'), ('Fritz Casas', 'Artist')), ['Comics & Graphic Novels'])  # White Sand
    assert not N(['Ada Editor', 'Bob Writer'], 'Bob Writer', hc(('Bob Writer', 'Author'), ('Ada Editor', 'Editor')), ['Fantasy'], 'With a foreword by Ada Editor.')


def test_f2134_accents():
    a = S.accents2134
    assert a('Kay Eluvian', {'Kay Eluvian': 58, 'Kay Elúvian': 12}) == a('Kay Elúvian', {'Kay Eluvian': 58}) == 'Kay Elúvian' and a('Eve Curie', ['Ève Curie']) == 'Ève Curie' and a('Jo Nesbo', ['Jo Nesbø']) == 'Jo Nesbø'
    assert a('Renee Raudman', {'RenÃ©e Raudman': 9, 'Renã©e Raudman': 9}) == 'Renee Raudman' and a('Brian Greene', ['Brian Keené']) == 'Brian Greene' and a('J.R. Ward', ['J. R. Wárd']) == 'J.R. Ward' and a("Pat O'Neil", ['Pat O’Neil']) == "Pat O'Neil" and a('X Y', None or ()) == 'X Y'
    L = lambda n, f: a(n, f, 4)  # review: the library's readers - not one source over all books
    assert L('Sean Barrett', {'Sean Barrett': 12, 'Seán Barrett': 1}) == L('Sean Barrett', {'Sean Barrett': 68, 'Seán Barrett': 9, 'Seån Barrett': 2}) == L('Sean Barrett', {'Sean Barrett': 2, 'Seán Barrett': 1}) == 'Sean Barrett'
    assert L('Ramon De Ocampo', {'Ramon De Ocampo': 5, 'Ramón De Ocampo': 2}) == 'Ramón De Ocampo' and L('Renee Raudman', {'Renee Raudman': 1, 'Renée Raudman': 1}) == 'Renée Raudman' and L('Renee Raudman', {'Renée Raudman': 1}) == 'Renée Raudman'
    assert L('Melanie Fouché', {'Melanie Fouché': 16, 'Mélanie Fouché': 1}) == 'Melanie Fouché' and L('Melanie Fouché', {'Melanie Fouché': 6, 'Mélanie Fouché': 13}) == 'Mélanie Fouché'


def test_f2134_callers(monkeypatch):
    st = {'audible': {}, 'pages': {i: {'cast': ['Kay Eluvian' if i < 58 else 'Kay Elúvian', 'Zeke Altonn' if i == 60 else 'Zeke Alton']} for i in range(70)}}
    assert G.spelled(st, ['Kay Elúvian', 'Zeke Altonn']) == ['Kay Elúvian', 'Zeke Alton'] and G.spelled(st, G.spelled(st, ['Kay Eluvian'])) == ['Kay Elúvian']
    monkeypatch.setattr(A, 'NARR_SPELL', {A.narr_fold('Kay Eluvian'): collections.Counter({'Kay Eluvian': 5, 'Kay Elúvian': 2}), A.narr_fold('Sean Barrett'): collections.Counter({'Sean Barrett': 12}), A.narr_fold('Eve Adair'): collections.Counter({'Eve Adair': 12, 'Ève Adair': 1}), A.narr_fold('Ana Pérez'): collections.Counter({'Ana Perez': 3}), A.narr_fold('P J Ochlan'): collections.Counter({'P.J. Ochlan': 3})})
    c = A.narrator_canonical; assert c('Kay Eluvian') == c('Kay Elúvian') == 'Kay Elúvian' and c('Ana Pérez') == 'Ana Perez' and c('Seán Barrett') == 'Sean Barrett' and c('Ève Adair') == c('Eve Adair') == 'Eve Adair' and c('Ana Perez') == 'Ana Perez' and c('PJ Ochlan') in ('PJ Ochlan', 'P.J. Ochlan') and c('Somebody New') == 'Somebody New'
    m = {'narrators': {S.spell_key790('Kay Eluvian'): 'Kay Eluvian'}}; assert S.apply_spellings790({'narrators': ['Kay Elúvian']}, m)['narrators'] == ['Kay Elúvian'] and S.apply_spellings790({'narrators': ['Kay Elúvian']}, m, True)['narrators'] == ['Kay Eluvian']
    one = {'audible': {}, 'pages': {i: {'cast': ['Kay Eluvian' if i else 'Kay Elúvian']} for i in range(30)}}; assert G.spelled(one, ['Kay Elúvian']) == G.spelled(one, ['Kay Eluvian']) == ['Kay Eluvian']  # one page in thirty: a slip
    C, sk = collections.Counter, S.spell_key790('Sean Barrett'); p = lambda cnt, old=None: S.spellings790({'narrators': C(cnt)}, old)
    for cnt, want in (({'Sean Barrett': 12, 'Seán Barrett': 1}, 'Sean Barrett'), ({'Sean Barrett': 5, 'Seán Barrett': 2}, 'Seán Barrett')):  # and the pass after it: the same map, no swing
        m1 = p(cnt); m2 = p({want: sum(cnt.values())}, m1); assert m1['narrators'][sk] == want and m2['narrators'].get(sk, want) == want and p(cnt, m1) == m1


def test_f2132_stays_away(monkeypatch):
    import json
    k = 'l_1'; T = A.name_key('Touzai'); n = lambda *x: [{'name': y} for y in x]; monkeypatch.setattr(A, 'SOLO_AUTHORS', {}); monkeypatch.setattr(A, 'NARR_SPELL', {})
    monkeypatch.setattr(A, '_JOURNAL_LAST', {'_': True}); monkeypatch.setattr(A, '_AUTHORS_OFF917', {k: {T, ('F2132', T)}}); g = lambda h=None: A.coauthor_again917('Touzai', k, [], [{'name': 'Touzai', 'asin': 'B0X'}], h)
    assert g() and g({'_cc_ok': True, 'contributions': hc(('Daisuke Aizawa', 'Author'))}) and g({'_cc_ok': True, 'contributions': hc(('Touzai', 'Illustrator'))}) and not g({'_cc_ok': True, 'contributions': hc(('Touzai', 'Author'))})
    A._AUTHORS_OFF917[k] = {T}; assert not g()  # F917 as before: his own page lets him in


def test_f2132_book_step(monkeypatch, tmp_path):
    """the whole step for a finished audiobook: Audible lists both plainly, Hardcover knows what he did; the runs after it change nothing"""
    from test_f917_coauthor_again import Book
    W, D = 'Greg Weisman', 'Samwise Didier'
    b = Book(monkeypatch, tmp_path, 'Traveler', [W, D], [W, D], [W]); b.hc['contributions'] = hc((W, 'Author'), (D, 'Illustrator')); assert b.run() == [W] and b.run() == b.run(hc=False) == b.run() == [W] and b.log == [[W]]
    b = Book(monkeypatch, tmp_path, 'Factfulness', [W, D], [W, D], [W]); b.hc['contributions'] = hc((W, 'Author')); assert b.run() == b.run() == [W, D] and b.log == []  # silence is no proof
    b = Book(monkeypatch, tmp_path, 'Traveler 2', [W, D], [W, D], [W], journal=[([W], [W, D], 'manual:user')]); b.hc['contributions'] = hc((W, 'Author'), (D, 'Illustrator')); assert b.run() == [W, D]  # your own value
