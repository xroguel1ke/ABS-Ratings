"""F1350: the tool counts itself how many new books came in wrong - per kind, field and week, split into wrong / filled later - and says so in the log.
Run: python -m pytest tests/test_f1350_import_quality.py"""
import json, logging, time
from test_f900_new_books import H, S_, T0, item, ui, w  # noqa: F401
import abs_ratings as A
import new_books as NB

D = 24 * H
kinds = lambda s: {('e' if k['eb'] else 'a'): k for k in s['kinds']}


def rec(added, eb=False, **fix):
    return {'t': added, 'added': added * 1000, 'eb': eb, 'pos': 0, 'miss': [], 'first': {'title': 'x'}, 'fix': {f: {'a': a, 'b': b, 'lv': 'content', 'by': by, 'd': added + 60, 's': 'x'} for f, (a, b, by) in fix.items()}}


def test_reason():
    r = lambda f, a, b: NB.reason(f, {'a': a, 'b': b})
    assert r('narrators', '', 'David Sinclair') == 'filled' and r('series', 'Threshold Universe', 'Threshold Universe #3') == 'filled' and r('series', 'Dune, Classics', 'Dune #1, Classics') == 'filled'
    assert r('series', 'Dune #1', 'Dune #2') == r('series', 'Freakonomics #1', '') == r('series', 'Dune', 'Other #1') == r('authors', 'Jeff Kirkham', 'Jeff Kirkham, Jason Ross') == 'wrong'


def test_kinds_fields_reasons_and_you():
    b = {'A_1': rec(T0, title=('A', 'B', 'tool')), 'A_2': rec(T0, series=('', 'Dune #1', 'tool'), narrators=('X', 'Y', 'you')), 'A_3': rec(T0), 'E_1': rec(T0, True, authors=('', 'Me', 'tool')), 'E_2': rec(T0, True)}
    s = NB.summary({'since': 1, 'books': b}, T0 + H); a, e = kinds(s)['a']['last'], kinds(s)['e']['last']
    assert (a['n'], a['ok'], a['wrong'], a['filled'], a['you']) == (3, 1, 2, 0, 1) and (e['n'], e['ok'], e['wrong'], e['filled']) == (2, 1, 0, 1)
    assert a['fields']['series'] == {'wrong': 0, 'filled': 1, 'you': 0} and a['fields']['narrators'] == {'wrong': 1, 'filled': 0, 'you': 1}
    assert {(x['key'], x['field'], x['why'], x['by'], x['source']) for x in s['list']} == {('A_1', 'title', 'wrong', 'tool', 'x'), ('A_2', 'series', 'filled', 'tool', 'x'), ('A_2', 'narrators', 'wrong', 'you', 'x'), ('E_1', 'authors', 'filled', 'tool', 'x')}


def test_a_new_rule_weeks_later_is_no_fault_of_the_import(w, monkeypatch):
    monkeypatch.setattr(NB, 'LATE_DAYS', 14)
    t, src = T0 + 2 * H, ('A_1', 'title', 'Dune', 'Dune Messiah', 'new_rule'); its = [item(), item('2')]; w.run(t, its)
    w.run(t + 3 * D, its, writes=[('A_2', 'title', 'Dune', 'Dune X', 'audible_meta')])
    assert w.book('A_2')['fix']['title']['s'] == 'audible_meta'; d = w.state()
    for k, day in (('A_1', 20), ('A_2', 3)): d['books'][k]['fix'] = {'title': {'a': 'Dune', 'b': 'Z', 'lv': 'content', 'by': 'tool', 'd': t + day * D, 's': 'x'}}
    assert kinds(NB.summary(d, t + 21 * D))['a']['last']['wrong'] == 1
    # wrong within the 14 days, changed once more by a rule a month later: it stays a fault of the import
    d['books']['A_1']['fix'] = {}; w.save(NB.FILE, d); w.run(t + 30 * D, its, writes=[(*src[:3], 'W', 'x'), ('A_2', 'title', 'Dune', 'W', 'x')])
    b = w.state()['books']; b['A_1']['fix']['title']['d'] = b['A_2']['fix']['title']['d'] = t + 30 * D; assert b['A_2']['fix']['title']['d0'] == t + 3 * D and 'd0' not in b['A_1']['fix']['title']
    assert NB._late(b['A_1']) == [] and NB._late(b['A_2']) == ['title']


def test_entries_from_before_get_their_source_and_keep_their_time(w):
    w.run(T0 + 2 * H, [item()]); w.journal('A_1', 'title', 'Dune', 'Dune Messiah', 'clean_title879'); w.run(T0 + 5 * H, [item(title='Dune Messiah')])
    d = w.state(); d['books']['A_1']['fix']['title'].pop('s'); d['books']['A_1']['fix']['title']['d'] = 1234.0; w.save(NB.FILE, d)
    w.run(T0 + 6 * H, [item(title='Dune Messiah')]); x = w.book()['fix']['title']; assert (x['s'], x['d'], 'd0' in x) == ('clean_title879', 1234.0, False)


def alarms(caplog): return [r.getMessage() for r in caplog.records if 'getting worse' in r.getMessage()]


def test_the_line_in_the_log(w, caplog):
    caplog.set_level(logging.INFO); d = w.state(); now = T0 + 30 * D
    d['books'] = {f'A_{i}': rec(now - i * 60 - H, **({'title': ('A', 'B', 'tool')} if i < 5 else {'series': ('', 'S #1', 'tool')} if i < 50 else {})) for i in range(120)}; w.save(NB.FILE, d)
    def run(t): NB.begin(A, t); NB.finish(A, (), True, t)
    run(now); assert not alarms(caplog) and 'told' not in w.state()  # five are normal, what was only empty does not count
    d['books']['A_60']['fix'] = {'authors': {'a': 'X', 'b': 'Y', 'lv': 'content', 'by': 'you', 'd': now - H}}; w.save(NB.FILE, d)
    run(now); assert len(alarms(caplog)) == 1 and '6 of the last 100' in alarms(caplog)[0] and 'title 5, authors 1' in alarms(caplog)[0] and 'audiobooks' in alarms(caplog)[0]
    run(now + 60); assert len(alarms(caplog)) == 1  # once a day
    run(now + D); assert len(alarms(caplog)) == 2 and not w.reviews()
    d = w.state(); d['books']['A_60']['added'] = d['books']['A_60']['added'] - 9e6; d['books']['A_60']['fix'] = {}; w.save(NB.FILE, d); run(now + D + 60); assert 'told' not in w.state()


def test_weeks_outlive_the_books_and_the_file_stays_small(w, monkeypatch):
    w.run(T0 + 2 * H, [item(), item('2')]); w.run(T0 + 5 * H, [item(), item('2')], writes=[('A_1', 'title', 'Dune', 'B', 'x')])
    a = w.state()['weeks']; assert [v['a']['wrong'] for v in a.values()] == [1]
    t = T0 + 200 * D; w.run(t, [item('9', t - H)]); s = NB.summary(w.state(), t); assert list(w.state()['books']) == ['A_9'] and [v['a']['n'] for _, v in s['weeks']] == [1, 2] and s['weeks'][1][1]['a']['wrong'] == 1
    monkeypatch.setattr(NB, 'MAX_BOOKS', 3); its = [item(str(i), t + i * 60) for i in range(20, 30)]
    w.run(t + H, its); assert sorted(w.state()['books']) == ['A_27', 'A_28', 'A_29']; w.run(t + 2 * H, its); assert sorted(w.state()['books']) == ['A_27', 'A_28', 'A_29']  # not taken in again
    assert w.state()['weeks'].keys() >= a.keys()


def test_damaged_parts_are_left_out(w):
    d = w.state(); d.update(weeks={'x': 1, '2026-12-21': {'a': {'n': 'x'}}}, told={'a': 5}, cut='x'); d['books'] = {'A_1': rec(T0), 'A_2': dict(rec(T0), fix={'title': {'d0': 'x'}})}
    c = NB.clean(d); assert set(c) == {'since', 'pos', 'books'} and list(c['books']) == ['A_1']


def test_page(w, ui):
    now = time.time(); b = {f'A_{i}': rec(now - i * 60, title=('Alt <b>', 'Neu', 'tool')) for i in range(6)}; b['A_0']['fix']['title']['s'] = 'audible_meta'; b['E_1'] = rec(now, True, authors=('', 'Me', 'you')); w.save(NB.FILE, {'since': 1, 'books': b})
    h = ui('/', 'de'); assert 'Neue Hörbücher werden schlechter: 6 der letzten 6' in h and 'der letzten 1 kamen' not in h and 'Alt &lt;b&gt;' in h and 'title="audible_meta">Audible<' in h and '>du<' in h and 'Später ergänzt' in h and 'Woche ab' in h
    assert 'New audiobooks are getting worse: 6 of the last 6' in ui('/', 'en')


# ---------------------------------------------------------------- the review (2026-12-24)
def test_a_series_you_renamed_or_merged_is_no_error(w):
    its = lambda *s: [item(str(i + 1), seriesName=x) for i, x in enumerate(s)]; w.run(T0 + 2 * H, its('Midnight Library #1', 'Dune #1', 'Dune #1'))
    w.run(T0 + 5 * H, its('Midnight World #1', 'Dune #2', 'Dune Saga #1'), writes=[('A_1', 'series', S_(('Midnight Library', '1')), S_(('Midnight World', '1')), 'applied:series_page'), ('A_2', 'series', S_(('Dune', '1')), S_(('Dune', '2')), 'applied:book_page')])
    b = w.state()['books']; assert [b[k]['fix']['series']['lv'] for k in ('A_1', 'A_2', 'A_3')] == ['joined', 'content', 'content']  # another number, or another name given in Audiobookshelf itself: cannot be told from a correction
    t = kinds(NB.summary(w.state(), T0 + 5 * H))['a']['last']; assert (t['ok'], t['wrong'], t['you']) == (1, 2, 2)


def test_a_change_and_its_undo(w):
    w.run(T0 + 2 * H, [item()]); w.run(T0 + 5 * H, [item()], writes=[('A_1', 'title', 'Dune', 'Emma', 'x')]); assert NB._late(w.book()) == ['title']
    w.run(T0 + 6 * H, [item()]); assert not w.book()['fix'] and kinds(NB.summary(w.state(), T0 + 6 * H))['a']['last']['ok'] == 1


def test_a_moved_book_keeps_its_first_result(w):
    w.run(T0 + 2 * H, [item(), item('2', title='Emma')]); w.run(T0 + 5 * H, [item(), item('2', title='Emma')], writes=[('A_1', 'title', 'Dune', 'Dune Messiah', 'x')])
    w.run(T0 + 9 * H, [item('7', T0 + 8 * H, title='Dune Messiah'), item('8', T0 + 8 * H, title='Emma', duration=9000)])  # moved: a new id; 'Emma' came as another recording
    b = w.state()['books']; assert set(b) == {'A_7', 'A_8'} and b['A_7']['first']['title'] == 'Dune' and NB._late(b['A_7']) == ['title'] and b['A_8']['added'] == (T0 + 8 * H) * 1000
    w.run(T0 + 10 * H, [item('7', T0 + 8 * H, title='Dune Messiah'), item('8', T0 + 8 * H, title='Emma', duration=9000), item('9', T0 + 9 * H, title='Dune Messiah')])  # imported twice: two books, until one is removed
    assert len(w.state()['books']) == 3; w.run(T0 + 11 * H, [item('9', T0 + 9 * H, title='Dune Messiah')]); assert list(w.state()['books']) == ['A_9']


def test_your_change_counts_from_its_own_time_and_the_source_is_the_write_that_changed_the_content(w):
    w.run(T0 + 2 * H, [item(), item('2')]); w.journal('A_1', 'title', 'Dune', 'Emma', 'applied:book_page'); w.journal('A_2', 'title', 'Dune', 'emma', 'audible_meta'); w.journal('A_2', 'title', 'emma', 'Emma', 'clean_title879')
    t = time.time() + 20 * D; w.run(T0 + 5 * H, [item(title='Emma'), item('2', title='Emma')]); b = w.state()['books']
    assert abs(b['A_1']['fix']['title']['d'] - time.time()) < 60 and b['A_1']['fix']['title']['by'] == 'you' and b['A_2']['fix']['title']['s'] == 'audible_meta' and t


def test_the_week_at_the_90_day_border_stays_whole(w):
    from datetime import datetime
    mon = datetime(2026, 12, 21).timestamp(); d = {'since': 1, 'pos': 0, 'books': {f'A_{h}': rec(mon + h * H) for h in (1, 5, 30)}}; d['weeks'] = NB._weeks(d, mon + 40 * H); assert d['weeks']['2026-12-21']['a']['n'] == 3
    d['books'].pop('A_1'); assert NB._weeks(d, mon + 90 * D + 3 * H)['2026-12-21']['a']['n'] == 3  # Monday 03:00: the book of 01:00 is gone already
    d['cut'] = (mon + 5 * H) * 1000; assert NB._weeks(d, mon + 40 * H)['2026-12-21']['a']['n'] == 3


def test_ten_thousand_books_and_odd_entries(w, ui):
    now = time.time(); d = {'since': 1, 'books': {f"{'AE'[i % 2]}_{i}": rec(now - i * 600, bool(i % 2), title=('A', 'B', 'tool')) for i in range(10000)}}
    t = time.time(); s = NB.summary(d, now); assert time.time() - t < 3 and [k['last']['n'] for k in s['kinds']] == [100, 100]
    d['books'] = {'A_1': rec(now, title=(5, None, 'tool'), series=('<i>x', '"y', None))}; d['books']['A_1']['fix']['title']['s'] = 7; d['books']['A_1']['fix']['series']['s'] = '"><script>'; w.save(NB.FILE, d)
    h = ui('/', 'de'); assert '&lt;i&gt;x' in h and '"><script>' not in h and 'Später geändert (2)' in h
    w.save(NB.FILE, {'books': {'A_1': {'t': 1, 'added': now * 1000, 'first': {}}}}); assert 'Neue Bücher' in ui('/', 'de')  # a very old state: only the bare keys
