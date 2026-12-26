"""F1880 - F1883 (2026-12-25, found in the live journal): the same biography written in every run, sentences the shop damaged ('received his in philosophy'), a star inside a word, a heading that ran into the text."""
import os, sys, time
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()
os.environ['DATA_DIR'] = __import__('tempfile').mkdtemp()

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f773_authors import A, E, M, LIB, author, env, item  # noqa: E402,F401
from test_f1760_author_corrections import back  # noqa: E402,F401
import author_sources as S  # noqa: E402

S.bind(M); M.A, M.E = A, E
shop = lambda t, n='Jane Doe': M.clean_bio(t, name=n, shop=True)


# ------------------------------------------------------------------------------------------------ F1880 / F1881 written once
def test_ampersand_is_no_difference(env):
    t = 'Jane Doe is a professor of Materials & Society in Leeds. She wrote The Red Fox & more, x < y.'
    for stored in (t.replace('&', '&amp;').replace('<', '&lt;'), t, t.replace(' & ', '&nbsp;&amp;  ')):
        a = author('a1', 'Jane Doe', description=stored, imagePath='p', asin='B000000001')
        st, s, j = env({LIB: [a]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, aud={'B000000001': ('Jane Doe', t, '')}, state={'a1': {'t': int(time.time()), 'v': M.RULES, 'name': 'Jane Doe', 'n': 1, 'done': 1}})
        assert not s.writes and not j


@pytest.mark.parametrize('field, new', [('author_description', 'Jane Doe is a novelist & poet.'), ('author_image', 'http://p/1.jpg')])
def test_never_the_same_value_twice_in_a_row(monkeypatch, tmp_path, field, new):
    import json
    f = tmp_path / 'changes.jsonl'; monkeypatch.setattr(A, 'CHANGES_FILE', str(f)); monkeypatch.setattr(A, 'DRY_RUN', True); monkeypatch.setattr(M, 'undone', lambda *a: False)
    out = []; monkeypatch.setattr(A, 'journal_change', lambda *a, **k: out.append(a)); a = {'id': 'a1', 'name': 'Jane Doe', M.HELD[field][0]: new.replace('&', '&amp;')}   # F2480: ABS' own spelling of it
    line = lambda v, i='a1': json.dumps({'item': f'author:{i}', 'field': field, 'old': None, 'new': v, 'source': 'authors773: x'}) + '\n'
    def write(*lines): f.write_text(''.join(lines)); M._WROTE.clear(); out.clear(); return M.write_author(LIB, a, field, new, 'authors773: x', 'old')
    assert not write(line(new)) and not out
    assert write(line(new), line('another')) and out and write(line(new), line(None)) and write(line(new, 'a2')) and write()      # another value, taken away by us or another author since
    assert write(line(new), line('b')) and M.write_author(LIB, a, field, 'b2', 'authors773: x', new)


# ------------------------------------------------------------------------------------------------------------ F1882 the gaps
def test_a_lost_degree_is_a_degree():
    for a, b in (('She received her  in turbine alloys from Oxford University, and works in Leeds.', 'She received her degree in turbine alloys from Oxford University, and works in Leeds.'),
                 ('Doe holds an  in mathematics from Yale University, and an  in journalism from Columbia University.', 'Doe holds a degree in mathematics from Yale University, and a degree in journalism from Columbia University.'),
                 ('She was born in New York, and received her  and  degrees from Brooklyn College.', 'She was born in New York, and received her degrees from Brooklyn College.'),
                 ('She completed her  at the University of California in 1996.', 'She completed her degree at the University of California in 1996.'), ('Jane Doe was born in Wales. She has a  in astronomy.', 'Jane Doe was born in Wales. She has a degree in astronomy.')):
        assert shop(a) == b == shop(b), a
    assert M.clean_bio('Jane Doe received a in linguistics from the University of Chicago.') == 'Jane Doe received a degree in linguistics from the University of Chicago.'   # the spaces are gone already


def test_washington_and_the_name():
    assert shop('Jane Doe lives in Washington, , with her husband.') == 'Jane Doe lives in Washington, D.C., with her husband.' and shop("She's a writer in Washington,  Her new book is out in Leeds.") == "She's a writer in Washington, D.C. Her new book is out in Leeds."
    assert shop('They went to live in Washington, , Doe then began to write novels.') == 'They went to live in Washington, D.C. Doe then began to write novels.' and shop('Jane Doe lives in Seattle, Washington, with her cat.') == 'Jane Doe lives in Seattle, Washington, with her cat.'
    assert shop('George  Martin is the author of A Game of Thrones.', 'George R.R. Martin') == 'George R.R. Martin is the author of A Game of Thrones.' and shop('Jane  Doe, who wrote A Red Fox, was born in Leeds.', 'Jane Doe') == 'Jane Doe, who wrote A Red Fox, was born in Leeds.'
    assert shop('Akata Witch (an  Best Book of the Year) made Jane Doe known.') == 'Akata Witch (a Best Book of the Year) made Jane Doe known.' and shop('Jane Doe,  is among the most cited scientists.') == 'Jane Doe is among the most cited scientists.'
    assert shop('Jane Doe, geboren am  in Calw als Tochter eines Lehrers, starb am  in Montagnola.') == 'Jane Doe, geboren in Calw als Tochter eines Lehrers, starb in Montagnola.'


def test_what_cannot_be_repaired_goes():
    keep = 'Jane Doe lives in Leeds with two cats.'
    for t in ('Her books are published in 27 countries as well as the  and Canada.', 'She was named The Best Book of 2010 by , and a Best Book of the Year by others.', 'She changes when she transforms into a monstrous  lives in Florida, lurking.', 'Her talk has been viewed more than  million times.',
              'It was published by  in May 2016 and has been nominated.', 'The book was an immediate , with eight million copies in print.', 'She edits short fiction for  and I edit anthologies.', 'She co-edited the anthology with Stephen  has published over 120 stories.', 'Der Autor nennt es eine Art  spielt dabei mit Ängsten.'):
        assert shop(f'{keep} {t}') == keep, t
    assert shop(f'{keep} She was a columnist for  Formerly Doe was a senior fellow.') == f'{keep} Formerly Doe was a senior fellow.' and shop(f'{keep} All of it has been posted to my website,  I was a journalist.') == f'{keep} All of it has been posted to my website. I was a journalist.'


def test_sentences_that_stay():
    for t in ('Alongside the series, Rowling also wrote three short companion volumes.', 'She learned the trade from her father, took her in, and later led her to pen dark stories.', 'He traveled in and out of the country and, later, wrote about it.', 'Early contacts were magnified by, in her own words, marginal luck.', 'She works at an in-house studio.',
              'Er schrieb an den Verlag, bekam an der Universität Kontakte und fing an, mit der Arbeit zu beginnen.', 'She graduated from Yale and from Harvard Medical School, where her wife is from.'): assert M.clean_bio(t) == t == shop(t), t
    for a, b in (('A former  Air Force pilot, Doe flew missions.', 'A former Air Force pilot, Doe flew missions.'), ('She won a  National Book Award.', 'She won a National Book Award.'), ('She works with authors like  Salvatore and others.', 'She works with authors like Salvatore and others.'), ("She writes for Nerdist, , and The Mary Sue.", 'She writes for Nerdist, and The Mary Sue.'),
                 ('When she is not writing , she practices law.', 'When she is not writing, she practices law.'), ('Doe had a Sunday Times  bestseller.', 'Doe had a Sunday Times bestseller.'), ('Doe was born in Leeds.  She lives in York.', 'Doe was born in Leeds. She lives in York.'), ('Jane Doe () wrote her first novel at nineteen.', 'Jane Doe wrote her first novel at nineteen.')): assert shop(a) == b, a


RAW = 'Jane Doe wrote The Red Fox. She received her  in philosophy from Leeds University. She lives in Washington, , with two cats, and has written novels for many years.'
OLD = 'Jane Doe wrote The Red Fox. She received her in philosophy from Leeds University. She lives in Washington, with two cats, and has written novels for many years.'
NEW = 'Jane Doe wrote The Red Fox. She received her degree in philosophy from Leeds University. She lives in Washington, D.C., with two cats, and has written novels for many years.'


def test_stored_texts_are_healed_yours_never(back):
    aud = {'B000000001': ('Jane Doe', RAW, '')}; a = lambda d: author('a1', 'Jane Doe', description=d, imagePath='p', asin='B000000001')
    st, s, j = back(a(OLD), [('author_description', None, OLD, 'product')], aud=aud); assert s.find('a1')['description'] == NEW and j[0][4] == OLD
    st, s, j = back(a(RAW), [], aud=aud); assert s.find('a1')['description'] == NEW       # what ABS loaded by itself
    assert not back(a(NEW), [('author_description', OLD, NEW, 'own text')], aud=aud)[1].writes and not back(a(OLD + ' My words.'), [], aud=aud)[1].writes


def test_a_text_damaged_all_over_is_asked_for_anew(back):
    bad = 'Jane Doe wrote The Red Fox. Her books sell in 27 countries as well as the  and Canada, and she likes it there very much. Her talk about foxes and other animals has been viewed more than  million times. She lives in Leeds with two cats, writes novels and paints.'
    rest = 'Jane Doe wrote The Red Fox. She lives in Leeds with two cats, writes novels and paints.'; other = 'Jane Doe is a British novelist, born in York, who wrote The Red Fox and nine other novels about foxes.'
    a = lambda: author('a1', 'Jane Doe', description=bad, imagePath='p', asin='B000000001'); aud = {'B000000001': ('Jane Doe', bad, '')}
    st, s, j = back(a(), [], aud=aud, links={'Jane Doe': {'B000000001'}}); assert s.find('a1')['description'] == rest and j[0][4] == bad and not st.get('open')
    import json
    texts = sorted([('product', bad), ('hardcover', other)], key=lambda x: x[0] == 'product' and M.thin(x[1], 'Jane Doe')); assert texts[0][1] == other and M.thin(bad, 'Jane Doe') and not M.thin(RAW, 'Jane Doe') and not M.thin(other, 'Jane Doe')


def test_regap():
    assert M.regap(M._plain(RAW), [RAW]) == RAW and M.regap(OLD, []) == OLD and M.regap('Another text about Jane Doe in Leeds.', [RAW]) == 'Another text about Jane Doe in Leeds.'


# ------------------------------------------------------------------------------------------------------------------- F1883
def test_star_heading_capitals():
    assert M.clean_bio('Tom Doe wrote How We F*cked It All Up in *one* year, **a** book.') == 'Tom Doe wrote How We F*cked It All Up in one year, a book.' and M.regap('How We Fcked It All Up', ['x How We F*cked It All Up']) == 'How We F*cked It All Up'
    n = 'Neil Doe Tyson'
    assert M.named_start("THE LATEST BOOK I'm Neil Doe Tyson, an astrophysicist.", n) == "I'm Neil Doe Tyson, an astrophysicist." and M.named_start("NEIL DOE TYSON I'm a man.", n) == "Neil Doe Tyson I'm a man." and M.named_start('USA Today called him good.', n) == 'USA Today called him good.'
    for a, b, k in (('JAMIE DOE IS a Fellow.', 'Jamie Doe is a Fellow.', 'Jamie Doe'), ('DR. MARC G. DOE is a man.', 'Dr. Marc G. Doe is a man.', 'Marc Doe'), ('KEVIN MCDOE’s book is out.', 'Kevin McDoe’s book is out.', 'Kevin McDoe'), ('JANE DOE and JOHN ROE are writers.',) * 2 + ('Jane Doe',), ('TURTLEME is a man.',) * 2 + ('TurtleMe',)): assert M.named_start(a, k) == b
    assert 'Amazon.com' in M.clean_bio('Jane Doe wrote a story that hit #1 on Amazon.com in the United States.') and not M.clean_bio('Find it on Amazon.com/janedoe now.')


# ----------------------------------------------------------------------------------------------------------- second review of F1880 - F1883
def test_review_taken_away_stays_away_lost_comes_back(env, monkeypatch, tmp_path):
    import json
    f = tmp_path / 'changes.jsonl'; monkeypatch.setattr(A, 'CHANGES_FILE', str(f)); wrote = 1_766_000_000; ts = '2025-12-17T19:33:20+00:00'
    line = lambda fld, v: json.dumps({'item': 'author:a1', 'field': fld, 'old': None, 'new': v, 'source': 'authors773: x', 'ts': ts}) + '\n'
    page = 'Jane Doe is a novelist from Leeds. She wrote The Red Fox and nine other novels.'
    def run(stamp, *lines, **kw):
        f.write_text(''.join(lines)); a = author('a1', 'Jane Doe', asin='B000000001', **{'imagePath': 'p', **kw})
        if stamp: a['updatedAt'] = stamp
        st, s, j = env({LIB: [a]}, {LIB: [item('i1', 'The Red Fox', 'Jane Doe')]}, aud={'B000000001': ('Jane Doe', page, '')}, state={'a1': {'t': int(time.time()), 'v': M.RULES, 'name': 'Jane Doe', 'n': 1, 'done': 1}} if kw.pop('done', 0) else {}, links={'Jane Doe': {'B000000001'}})
        return s.find('a1').get('description')
    other = line('author_description', 'Jane Doe wrote novels, says an older text of ours.')
    assert not run(wrote * 1000 + 9e6, line('author_description', page)) and not run(None, line('author_description', page))   # you deleted it (later than our write; no stamp: rather yours)
    assert not run(wrote * 1000 + 9e6, other)                                              # nor another text in its place
    assert run(wrote * 1000 - 9e6, line('author_description', page)) == page               # ABS came back from a backup older than our write
    assert run(wrote * 1000 + 9e6, other, line('author_description', None)) == page and run(wrote * 1000 + 9e6) == page   # taken away by us, or never ours; without a journal as before


def test_review_a_lost_text_is_asked_for_at_once(monkeypatch):
    monkeypatch.setattr(M, '_WROTE', {'read': 1, ('a1', 'author_image'): 'http://p/1.jpg', ('a1', 'author_image', 'ts'): '2025-12-17T19:33:20+00:00'}); a = {'id': 'a1', 'name': 'Jane Doe', 'description': 'x', 'imagePath': None}
    assert M.restored({**a, 'updatedAt': 1_765_000_000_000}) and not M.restored({**a, 'updatedAt': 1_767_000_000_000}) and not M.restored({**a, 'imagePath': 'p', 'updatedAt': 1})
    assert not M.taken({**a, '_bad_image': 'http://p/1.jpg', 'updatedAt': 1_767_000_000_000}, 'author_image')      # set aside by revise in this run


def test_review_damaged_text_waits_for_a_silent_source(monkeypatch):
    w = []; monkeypatch.setattr(M, 'write_author', lambda l, a, f, new, *r: w.append((f, new)) or True); monkeypatch.setattr(M, 'FAILED', set())
    p = lambda rest: {'objs': [{'lib': LIB, 'a': {'id': 'a1', 'name': 'Jane Doe', 'description': None, 'imagePath': 'p', 'asin': 'B1', '_bad_text': 'damaged', '_why_text': 'y', '_rest': rest}}]}
    pl = {'bio': '', 'bio_src': '', 'image': '', 'image_src': '', 'asin': '', 'why_bio': 'no answer', 'why_image': '', 'wrong': {}}; st = lambda: __import__('collections').Counter()
    def go(rest, hc_ok, **k): w.clear(); s = {}; M.write_person(p(rest), {**pl, **k}, {'a1'}, s, {}, st(), 1, hc_ok); return list(w), s['a1'].get('again')
    assert go('', False) == go('healed', False) == go('', True, again=1) == ([], 1)
    assert go('healed', True, again=1)[0] == [('author_description', 'healed')] and go('', True)[0] == [('author_description', None)] and go('', False, bio='good')[0] == [('author_description', 'good')]


def test_review_a_short_old_text_does_not_replace_the_healed_one(back):
    from test_f773_authors import hc
    good = 'Jane Doe wrote The Red Fox. She grew up in Leeds and studied Latin, Greek and the history of foxes in York for many years. She teaches at a school and lives near the sea with her family, two cats and a garden full of roses.'
    bad = good + ' Her books sell in 27 countries as well as the  and Canada, and she likes it there very much.'; short = 'Jane Doe is a novelist, born in York. Her second novel will be published in 2018.'; long = short + ' She has written nine other novels about foxes, hares and owls since, and all of them were bestsellers.'
    for other, want in ((short, good), (long, long)):
        st, s, j = back(author('a1', 'Jane Doe', description=bad, imagePath='p', asin='B000000001'), [], aud={'B000000001': ('Jane Doe', bad, '')}, links={'Jane Doe': {'B000000001'}}, books={(LIB, 'i1'): (11, [hc(1, 'Jane Doe', bio=other, asins=['B000000001'])])})
        assert s.find('a1')['description'] == want and not s.writes[1:]


def test_review_washington_state_and_in_depth():
    assert shop('Jane Doe was born in Spokane, Washington, , and lives in York.') == 'Jane Doe was born in Spokane, Washington, and lives in York.' and 'D.C.' not in shop('Jane Doe lives in Spokane, Washington,  She has two cats and a dog.')
    assert shop('Jane Doe and he live in Washington, , with two cats.').count('D.C.') == 1
    for t in ('Jane Doe wrote an in depth study of foxes at Yale University.', 'She was an in house editor at Oxford University Press.'): assert shop(t) == t == M.clean_bio(t)
    assert shop('She wrote an  in depth study of foxes at Yale University.').count('degree') == 0


def test_review_a_sentence_that_leans_on_the_lost_one_goes():
    hole = 'She began writing for young  historical research for Time Cat he discovered Wales.'
    for t in ('The result was The Book of Three.', 'The rights have been sold in 51 countries.', 'And that’s kind of cool.', 'He made her write two pages a day.'):
        assert shop(f'Jane Doe wrote for adults. She loves her cats and her house. {hole} {t} In Leeds she wrote more.') == 'Jane Doe wrote for adults. She loves her cats and her house. In Leeds she wrote more.', t
        k = f'Jane Doe wrote for adults. She loves her cats and her house. {t}'; assert shop(k) == k
    assert shop(f'Jane Doe wrote for adults. {hole} She lives in Leeds.') == 'Jane Doe wrote for adults. She lives in Leeds.'


def test_review_next_person_of_the_page():
    a = 'Adam Doe is an American attorney. Adam lives in Ogden, Utah.'; assert M.named_start(f'{a} Jeff Roe (editor/consultant) served as a Green Beret.', 'Adam Doe') == a
    for t in ('Jean Doe (editor) is a psychologist.', 'He is a psychologist. Jean Doe (editor) is also a painter.', 'Jean Doe wrote books. He met Ann Roe (translator) in Leeds.'): assert M.named_start(t, 'Jean Doe').endswith(t[-20:])
