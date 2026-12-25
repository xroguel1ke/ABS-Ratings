"""F1760 - F1764 (coordinator's look at the first live run 20261225-154314): a picture older than the person, the way back for what this step wrote itself, dates and pronunciation, lists of works, award lines."""
import json, os, sys, time
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()
os.environ['DATA_DIR'] = __import__('tempfile').mkdtemp()

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f773_authors import A, E, M, BIO, LIB, Resp, author, env, item  # noqa: E402,F401
import author_sources as S  # noqa: E402

S.bind(M)
WILLIAMS = {'born': 1922, 'died': 1994, 'lic': 'John Edward Williams.png, Public domain, Unknown author Unknown author', 'date': '1924', 'said': 'Published in 1924 in the History of Virginia, Volume VI | John Edward Williams'}
URL = 'https://thumb.wikimedia.org/x/500px-Jane.png?utm_source=commons.wikimedia.org'


def test_picture_older_than_the_person():
    f = lambda **k: S.portrait_fault({**WILLIAMS, **k})
    assert '1924' in f() and '1924' in f(date='') and '1924' in f(said='')                                                             # either witness alone
    assert '1924' in f(date='2015-03-01 10:22:11')                                                                                      # the day of the scan beside 'Published in 1924'
    assert f(born=0, died=0, ten='John Edward Williams (August 29, 1922 – March 3, 1994) was an American author.')                       # the article's bracket when Wikidata has no date
    assert not f(born=0, died=0) and not f(date='', said='John Williams') and not f(date='unknown date', said='')                        # nothing readable = no contradiction
    assert not f(date='1970', said='John Williams in 1970, born 1922') and not f(date='', said='John Williams (1922–1994), author') and not f(date='1938', said='')


def test_other_dates_of_life_and_after_the_death():
    f = lambda **k: S.portrait_fault({'born': 1922, 'died': 1994, 'lic': 'J. Doe.jpg, CC BY-SA 4.0, Ann Lens', 'date': '', 'said': '', **k})
    assert '1860' in f(said='John Williams (1860-1931), banker') and '1951' in f(said='John Williams | 1951 births | Politicians') and not f(said='1922 births | Writers') and not f(said='officer of the war 1914-1918, later writer, 1960')
    assert 'after the death' in f(date='2009-05-01 10:22:11') and not f(date='2009-05-01', said='scan of a photograph') and not f(date='2009', said='J. Doe in 1970') and not f(date='2009', lic='J. Doe.jpg, Public domain, x')
    assert not f(date='2009', died=0) and not f(date='1994-01-01')
    assert not S.portrait_fault({'born': 1817, 'died': 1888, 'lic': 'Theodor Storm (1817-1888).jpg, Public domain, x', 'date': 'before 1888', 'said': ''})


def test_brackets_keep_the_dates():
    for a, b in (('Ruth Doe ( BAY-dər GHINZ-burg; née Bader; March 15, 1933 – 2020) was', 'Ruth Doe (née Bader; March 15, 1933 – 2020) was'), ('Jorge Cham (Spanish) (born 1976) is', 'Jorge Cham (born 1976) is'),
                 ('Ève Curie (French pronunciation: December 6, 1904 – 2007) was', 'Ève Curie (December 6, 1904 – 2007) was'), ('David Deutsch ( DOYTCH; born 18 May 1953) is', 'David Deutsch (born 18 May 1953) is'),
                 ('Edmund de Waal, (born 10 September 1964) is', 'Edmund de Waal (born 10 September 1964) is'), ('Vernor Vinge (Listeni/ˈvɜːrnər ˈvɪndʒiː/; born 1944) is', 'Vernor Vinge (born 1944) is'),
                 ('Anne Frank (German pronunciation: [ʔanəliːs]; Dutch pronunciation: [ʔɑnə]; 12 June 1929 - 1945) was', 'Anne Frank (12 June 1929 - 1945) was'), ('Ken Liu () is', 'Ken Liu is'),
                 ('Kenneth Grahame (/ˈɡreɪ.əm/ GRAY-əm; 8 March 1859) was', 'Kenneth Grahame (8 March 1859) was')): assert S.brackets(a) == b == S.brackets(b), a
    for t in ('Eoin Colfer (pronounced Owen) is', 'Yoru Sumino (Japanese: 住野よる, Hepburn: Sumino Yoru) is', 'Jane Doe (US edition 1990) is', 'Baoshu (宝树), is', 'Jane Doe (BBC; Channel 4) is', 'Lewis (1898-1963) was', 'She won (CBE; 2001) it'): assert S.brackets(t) == t, t


def test_german_star():
    t = 'Mariana Leky (* 12. Februar 1973 in Köln) ist eine deutsche Autorin.'
    M.A, M.E = A, E
    assert M.clean_bio(t) == t and M.clean_bio('Jane Doe (*1959 in Bonn; † 2001) ist *die* Autorin.') == 'Jane Doe (* 1959 in Bonn; † 2001) ist die Autorin.' and M.clean_bio('**Jane Doe** wrote *1984 and Me*.') == 'Jane Doe wrote 1984 and Me.'
    assert M.mend(f'{t.replace("* ", "")} {S.WIKI}', 'Mariana Leky') == f'{t} {S.WIKI}' and M.mend(t.replace('* ', ''), 'Mariana Leky') == t.replace('* ', '')    # only where the text is Wikipedia's


def test_lists_of_works():
    M.A, M.E = A, E
    g = 'Andreas Gruber lebt in Grillenberg. Film hat 2019 Maarten S. Sneijders 1. Fall »Todesfrist« verfilmt.'
    assert M.clean_bio(g + ' Alle Kurzgeschichten in einer Werkausgabe im Luzifer-Verlag: - 1. »Northern Gothic« - 2. »Jakob Rubinstein« (neu ab 2024) Das Ehepaar Gerink ermittelt in: - 1.') == g
    assert M.clean_bio(g + ' Jugendbuch-Reihe: - 1. »Code« - 2. »Genesis« Er lebt mit fünf Katzen in Niederösterreich.') == g + ' Er lebt mit fünf Katzen in Niederösterreich.'
    assert M.clean_bio("Stephen Baxter lives with his wife. Here are the Destiny's Children novels in series order: Coalescent Exultant") == 'Stephen Baxter lives with his wife.'
    for t in ('Jane Doe wrote 1. Fall and won. Her novels include A, B and C.', 'Her other books include Mr. Adam and Forbidden Area.', 'Jane Doe is the author of four novels: The Muse, The Fox, The Confession, and Fortune.'): assert M.clean_bio(t) == t


def test_award_line_and_lost_day():
    M.A, M.E = A, E
    assert M.named_start('WINNER OF 2021 PEN HESSELL-TILTMAN PRIZE REBECCA WRAGG SYKES has been fascinated.', 'Rebecca Wragg Sykes') == 'Rebecca Wragg Sykes has been fascinated.'
    for t, n in (('SIR ARTHUR C. CLARKE (1917-2008) wrote it.', 'Arthur C. Clarke'), ('OCTAVIA E. BUTLER was.', 'Octavia E. Butler'), ('Award winning author Jane Doe is.', 'Jane Doe')): assert M.award_line(t, n) == t
    assert M.clean_bio('James A. Sullivan wurde am in West Point geboren.') == 'James A. Sullivan wurde in West Point geboren.' and M.clean_bio('Er wurde am 3. Mai in Bonn geboren.') == 'Er wurde am 3. Mai in Bonn geboren.'
    assert M.clean_bio('He plans to do so for as long as people keep reading what he writes.') and not M.clean_bio('Turn over to keep reading.')


# ------------------------------------------------------------------------------------------------------- F1761 the way back
@pytest.fixture
def back(env, monkeypatch, tmp_path):
    """run(author, journal lines, person at Wikidata): the author is complete, so nothing but revise() touches it."""
    monkeypatch.setattr(S.YS, 'ENABLED', True); monkeypatch.setattr(S.YS, 'SIMULATED', False); monkeypatch.setattr(S.YS, 'CACHE', {}); monkeypatch.setattr(S, 'ebooks', lambda *a: 0); monkeypatch.setattr(M, 'undone', lambda *a: False)
    monkeypatch.setattr(S.YS, '_get', lambda *a, **k: None); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); monkeypatch.setattr(M, 'still_ours', lambda a, u, c: back_ours[0]); back_ours[0] = True
    def run(a, lines, e=None, **k):
        (tmp_path / 'changes.jsonl').write_text(''.join(json.dumps({'item': f"author:{a['id']}", 'field': f, 'old': o, 'new': n, 'source': f'authors773: {s}'}) + '\n' for f, o, n, s in lines))
        json_dump = json.dump
        def dump(x, f, *r, **kw): json_dump({**x, 'wdp': {'Q9': {'t': int(time.time()), 'v': S.PV, 'url': URL, **e}}} if e and isinstance(x, dict) and 'aud' in x else x, f, *r, **kw)
        with monkeypatch.context() as m: m.setattr(json, 'dump', dump); return env({LIB: [a]}, {LIB: [item('i1', 'The Red Fox', a['name'])]}, state={a['id']: {'t': int(time.time()), 'v': M.RULES, 'name': a['name'], 'n': 1, 'done': 1}}, **k)
    return run


back_ours = [True]


def test_wrong_photo_is_taken_away_and_can_be_undone(back):
    st, s, j = back(author('a1', 'John Williams', description='t', imagePath='p'), [('author_image', None, URL, 'wikimedia commons: x')], WILLIAMS)
    assert s.writes == [('delete', 'a1', None)] and st['cleared'] == 1 and j[0][3:6] == ('author_image', URL, None) and '1924' in j[0][6]


def test_wrong_photo_is_replaced_when_another_one_is_proven(back):
    st, s, j = back(author('a1', 'John Williams', description='t', imagePath='p'), [('author_image', None, URL, 'wikimedia commons: x')], WILLIAMS, aud={'B000000001': ('John Williams', 'John Williams wrote The Red Fox.', 'http://p/1.jpg')}, links={'John Williams': {'B000000001'}})
    assert ('post', 'a1', {'url': 'http://p/1.jpg'}) in s.writes and not any(w[0] == 'delete' for w in s.writes) and j[0][4] == URL


@pytest.mark.parametrize('case', ['yours', 'undone', 'later', 'good', 'dry'])
def test_photo_stays(back, monkeypatch, case):
    e, lines = dict(WILLIAMS), [('author_image', None, URL, 'wikimedia commons: x')]
    if case == 'yours': back_ours[0] = False
    if case == 'undone': monkeypatch.setattr(M, 'undone', lambda *a: True)
    if case == 'later': lines.append(('author_image', URL, 'http://p/2.jpg', 'product'))   # replaced since
    if case == 'good': e['date'], e['said'] = '1970', ''
    assert not back(author('a1', 'John Williams', description='t', imagePath='p'), lines, e, dry=case == 'dry')[1].writes


def test_own_text_is_mended_yours_never(back):
    raw = 'Ruth Doe (BAY-dər; born 1950) is a novelist who lives in Leeds with her family.'
    st, s, j = back(author('a1', 'Ruth Doe', description=raw, imagePath='p'), [('author_description', None, raw, 'wikipedia')])
    assert st['mended'] == 1 and s.find('a1')['description'] == 'Ruth Doe (born 1950) is a novelist who lives in Leeds with her family.' and j[0][4] == raw
    st, s, _ = back(author('a1', 'Ruth Doe', description=raw + ' My words.', imagePath='p'), [('author_description', None, raw, 'wikipedia')]); assert not s.writes
    st, s, _ = back(author('a1', 'Ruth Doe', description=raw, imagePath='p'), []); assert not s.writes


def test_refused_text_goes_and_long_ones_are_no_fault(back):
    t = 'Ruth Doe is a novelist who lives in Leeds with her family.'
    st, s, _ = back(author('a1', 'Ruth Doe', description=t, imagePath='p'), [('author_description', None, t, 'product')], block={'Ruth Doe': {'bio': ['Ruth Doe is a novelist']}}); assert s.find('a1')['description'] is None and st['cleared'] == 1
    long = ' '.join(f'Ruth Doe, a novelist, wrote the book number {i} in Leeds.' for i in range(60)); assert not back(author('a1', 'Ruth Doe', description=long, imagePath='p'), [('author_description', None, long, 'advertising')])[1].writes


def test_a_rule_that_refuses_too_much_takes_nothing(back, monkeypatch):
    monkeypatch.setattr(M, 'TAKE_MAX', 0); assert not back(author('a1', 'John Williams', description='t', imagePath='p'), [('author_image', None, URL, 'x')], WILLIAMS)[1].writes


def test_still_ours(monkeypatch):
    import hashlib; M.A, M.E = A, E
    got = [b'one']; monkeypatch.setattr(A, 'abs_session', type('X', (), {'get': staticmethod(lambda u, **k: type('R', (), {'status_code': 200, 'content': got[0]})())})())
    c = {'img': {URL: {'sha': hashlib.sha1(b'one').hexdigest()}}}; monkeypatch.setattr(M, '_gap', lambda *a: None)
    import requests; monkeypatch.setattr(requests, 'get', lambda *a, **k: type('R', (), {'status_code': 200, 'content': b'one'})()); M.WM_STOP.clear()
    assert M.still_ours({'id': 'a', 'name': 'x'}, URL, c); monkeypatch.setattr(E, 'dhash763', lambda b: {b'one': 0, b'two': 7, b'yours': 2 ** 90 - 1}[b])
    got[0] = b'two'; assert M.still_ours({'id': 'a', 'name': 'x'}, URL, c); got[0] = b'yours'; assert not M.still_ours({'id': 'a', 'name': 'x'}, URL, c)
    monkeypatch.setattr(requests, 'get', lambda *a, **k: 1 / 0); assert not M.still_ours({'id': 'a', 'name': 'x'}, URL, c)


def test_old_answers_are_asked_once_more(monkeypatch):
    M.A, M.E = A, E; asked = []
    def get(url, params, accept, free=False):
        asked.append(url.split('/')[2]); c = lambda v: [{'mainsnak': {'datavalue': {'value': v}}}]
        if 'wikidata' in url: return {'entities': {'Q9': {'labels': {'en': {'value': 'John Williams'}}, 'claims': {'P31': c({'id': 'Q5'}), 'P18': c('J W.png'), 'P569': c({'time': '+1922-08-29T00:00:00Z', 'precision': 11}), 'P570': c({'time': '+1994-00-00T00:00:00Z', 'precision': 9})}}}}
        return {'query': {'pages': {'1': {'title': 'File:J W.png', 'imageinfo': [{'url': 'u', 'thumburl': URL, 'width': 900, 'mime': 'image/png', 'extmetadata': {'LicenseShortName': {'value': 'Public domain'}, 'DateTimeOriginal': {'value': '<time>1924</time>'}, 'ImageDescription': {'value': 'Published in 1924'}}}]}}}}
    monkeypatch.setattr(S.YS, '_get', get); monkeypatch.setattr(S.YS, 'ENABLED', True); monkeypatch.setattr(S.YS, 'SIMULATED', False)
    c = {'wdp': {'Q9': {'t': int(time.time()), 'url': URL, 'q5': True}, 'Q8': {'t': 1, 'url': 'other'}}}
    assert S.again(c, {URL}) and asked == ['www.wikidata.org', 'commons.wikimedia.org'] and (c['wdp']['Q9']['born'], c['wdp']['Q9']['died']) == (1922, 1994) and '1924' in S.portrait_fault(c['wdp']['Q9']) and 'why' not in c['wdp']['Q9']
    assert S.again(c, {URL}) and len(asked) == 2


def test_the_real_address_of_wikimedia():
    import net_guard; assert URL.startswith(M.WM_HOSTS) and 'thumb.wikimedia.org' in net_guard.OPTIONAL


# ------------------------------------------------------------------------------------------------------- second review 2026-12-25: right photos and sentences that would have been lost
def test_right_photos_stay():
    f = lambda **k: S.portrait_fault({'born': 1924, 'died': 1987, 'n': ['James Baldwin'], 'lic': 'James Baldwin.jpg, CC BY-SA 4.0, Ann Lens', 'date': '', 'said': '', **k})
    assert not f(said='Portrait of James Baldwin | Van Vechten, Carl, 1880-1964, photographer') and not f(said='James Baldwin, photo by Carl Van Vechten (1880–1964)')    # the photographer's life
    assert '1860' in f(said='James Baldwin (1860–1931), banker')
    assert not f(date='2009-05-01', up='2009-05-03 10:00:00') and not f(date='2009-05-01 10:22:11', up='2009-05-01') and 'after the death' in f(date='2009-05-01', up='2014-01-01')    # the day of the scan
    assert not f(born=1265, died=1321, date='2012-04-01', said='Dante Alighieri')                                                        # nobody took his photo: every picture is a copy
    assert not f(born=1929, died=1945, date='1941', said='Anne Frank') and not f(born=1929, died=1945, date='1940') and f(born=1929, died=1945, date='1920')    # she never got older than 15
    assert not f(born=1980, died=0, said='Jane Doe reading from 1984') and not f(born=1970, died=0, said='at the University of Vienna, founded in 1365') and not f(born=1970, died=0, lic='Jane Doe 1924.jpg, CC BY 2.0, x')
    assert not f(born=1960, died=0, date='1970s') and not f(born=1988, died=0, date='2000-01-01 00:00:00') and not f(born=1960, died=0, date='after 1970') and f(born=1960, died=0, date='1970')
    assert not f(born=0, died=0, date='2009', ten='Tom Doe is the author of The Orientalist (2005).') and f(born=0, died=0, date='1924', ten='Tom Doe (* 1950 in Bonn) is an author.')    # the year of a book is no birth


def test_same_file_at_another_address(monkeypatch):
    a, b = 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/02/J_W.png/500px-J_W.png', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/02/J_W.png/960px-J_W.png?utm_source=x'
    assert S.file_of(a) == S.file_of(b) == S.file_of('https://upload.wikimedia.org/wikipedia/commons/0/02/J_W.png') != S.file_of(a.replace('J_W', 'J_X')); asked = []
    monkeypatch.setattr(S.YS, 'ENABLED', True); monkeypatch.setattr(S.YS, 'SIMULATED', False); monkeypatch.setattr(S, '_people', lambda ask, *k: asked.append(ask))
    S.again({'wdp': {'Q9': {'url': b}, 'Q8': {'url': 'other'}, 'Q7': {}}}, {a}); assert asked == [['Q9']]


def test_photo_of_somebody_elses_entry_stays(back):
    assert not back(author('a1', 'Jane Doe', description='t', imagePath='p'), [('author_image', None, URL, 'wikimedia commons: x')], {**WILLIAMS, 'n': ['John Williams']})[1].writes


def test_picture_nobody_could_judge_waits(monkeypatch):
    monkeypatch.setattr(S, 'works_of', lambda b: ['Q1']); p = {'books': [], 'names': ['John Williams']}
    e = {'q5': True, 'n': ['John Williams'], 'lab': ['John Williams'], 'url': URL, 'lic': 'x.png, CC0'}
    assert S.person(p, {'wdw': {'Q1': {'a': ['Q9']}}, 'wdp': {'Q9': e}}) is None and S.person(p, {'wdw': {'Q1': {'a': ['Q9']}}, 'wdp': {'Q9': {**e, 'v': S.PV}}})['url'] == URL
    x = S.person(p, {'wdw': {'Q1': {'a': ['Q9']}}, 'wdp': {'Q9': {**e, **WILLIAMS, 'v': S.PV}}}); assert 'url' not in x and '1924' in x['why']    # taken away = not offered again


def test_second_run_changes_nothing(back):
    lines = [('author_image', None, URL, 'wikimedia commons: x'), ('author_image', URL, None, 'own photo taken away: x')]
    assert not back(author('a1', 'John Williams', description='t', imagePath=None), lines, WILLIAMS)[1].writes and not back(author('a1', 'John Williams', description='t', imagePath='yours'), lines, WILLIAMS)[1].writes    # nor a photo you put there afterwards


def test_sentences_that_stay():
    M.A, M.E = A, E; g = 'Jane Doe is a novelist.'
    for t in (g + ' It was named the Best Historical Novel of the Year by Goodreads.', g + ' In 2015 it was Goodreads Best Historical Fiction novel.', 'Er gewann den 1. „Preis der Stadt“ und den 2. „Preis des Landes“ und ist Autor.'): assert M.clean_bio(t) == t
    assert M.clean_bio(g + ' Find her on Goodreads.') == g and M.clean_bio(g + ' Photo from Goodreads.') == g
    assert M.clean_bio(g + ' She lives in Canada, in Victoria,  To find out more visit') == g + ' She lives in Canada, in Victoria.' and M.clean_bio(g + ' She grew up in Iran, Kenya, and the  Visit the author at , on facebook at.') == g + ' She grew up in Iran, Kenya.'
    assert M.clean_bio(g + ' Here are the Fox novels in series order: The Red Fox The Blue Fox She lives in Leeds with her two dogs.') == g + ' She lives in Leeds with her two dogs.'
    assert M.mend(f'Jane Doe ist eine Autorin (London). Sie gewann den Preis (3. Mai 2001 in Bonn). {S.WIKI}', 'Jane Doe') == f'Jane Doe ist eine Autorin (London). Sie gewann den Preis (3. Mai 2001 in Bonn). {S.WIKI}'    # no birth


def test_pronunciation_is_no_lost_beginning():
    M.A, M.E = A, E
    t = 'Stefan Zweig (/zwaɪɡ, swaɪɡ/; German: [tsvaɪk]; November 28, 1881 – 1942) was an Austrian novelist and playwright who lived in Vienna.'
    assert not M.rough(t, ['Stefan Zweig']) and M.shop_clean(t + ' Photo by s/a [Public domain], via Wikimedia Commons.', 'Stefan Zweig').endswith('Vienna.')


def test_sentence_an_older_rule_cut_comes_back(back):
    g = 'Ruth Doe is a novelist who lives in Leeds with her family.'; more = ' Her Fox was named the Best Novel of the Year by Goodreads.'
    st, s, j = back(author('a1', 'Ruth Doe', description=g, imagePath='p'), [('author_description', g + more + ' Follow her on Twitter.', g, 'advertising and remains of the page removed')])
    assert s.find('a1')['description'] == g + more and st['mended'] == 1


def test_same_text_again_is_not_written_every_run(back, monkeypatch):
    t = 'John Williams wrote The Red Fox and is a novelist who lives in Leeds.'; monkeypatch.setattr(M, 'blocked', lambda b, n, kind, v: '')
    real = M.bio_fault; monkeypatch.setattr(M, 'bio_fault', lambda c, names: 'refused' if __import__('sys')._getframe(1).f_code.co_name == 'revise' else real(c, names))
    st, s, _ = back(author('a1', 'John Williams', description=t, imagePath='p'), [('author_description', None, t, 'product')], aud={'B000000001': ('John Williams', t, '')}, links={'John Williams': {'B000000001'}}); assert not [w for w in s.writes if 'description' in w[2]] and s.find('a1')['description'] == t
