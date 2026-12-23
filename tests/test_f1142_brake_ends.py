"""F1142: a held rule never waits for ever: another spelling of the same publishing house goes on in daily portions, any other hold is dropped after 7 days."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime, timedelta
import pytest
from test_f922_brake import A, B, LIB, run, put, load, decide, wave  # noqa: F401  (run = the fixture: a new process on the same data)


def back(run, days):
    """The clock goes on: the holds, the counted writes and the waiting books are `days` older."""
    b = load(run, 'brake.json'); d = timedelta(days=days)
    for v in b['rules'].values():
        if 'since' in v: v['since'] = (datetime.fromisoformat(v['since']) - d).isoformat(sep=' ', timespec='minutes')
    for v in b.get('later', {}).values(): v['day'] = (datetime.fromisoformat(v['day']) - d).date().isoformat()
    json.dump(b, open(run.dir / 'brake.json', 'w')); p = run.dir / 'changes.jsonl'; lines = [json.loads(x) for x in open(p)]
    for x in lines: x['ts'] = (datetime.fromisoformat(x['ts']) - d).isoformat(timespec='seconds')
    open(p, 'w').writelines(json.dumps(x) + '\n' for x in lines)


@pytest.mark.parametrize('old,new,same', [
    ('AETHON', 'Aethon Books', True), ('HarperCollins Publishers', 'HarperCollins', True), ('Tantor media', 'Tantor Media', True), ('Podium Audio, Inc.', 'Podium Audio', True),
    ('Aethon Books', 'Aethon Audio', False), ('Tor Books', 'Tom Doherty Associates', False), ('HarperCollins', 'HarperCollins UK', False), ('Orbit', '', False), ('', 'Orbit', False),
    ('Penguin Books', 'Penguin Publishing Group', False), ('Unknown House', 'Unknown Houses', False), (None, 'Orbit', False), ('?', '!', False)])
def test_the_same_house(old, new, same):
    assert B.same_house1142('publisher', old, new) is same and not B.same_house1142('title', 'Orbit', 'orbit')


def house(i, src='spelling790', **k): return put(i, {'publisher': 'Aethon Books'}, src, {'publisher': 'AETHON'}, **k)


def test_spellings_go_on_in_daily_portions(run):
    left, days = [f'o{i}' for i in range(250)], []
    for d in range(4):
        run(f'd{d}'); done = [i for i in left if house(i)]; B.finish(A); days.append(len(done)); left = [i for i in left if i not in done]
        assert not B.RUN.held and not os.path.exists(run.dir / 'review_queue.json')  # nothing for the user
        if d == 0: assert B.held(f'{LIB}_o200', 'spelling790') and load(run, 'brake.json')['later']['spelling790|publisher']['keys'][0] == f'{LIB}_o100'
        run(f'd{d}b'); assert not any(house(i) for i in left[:20]) or not left; B.finish(A)  # the same day: nothing more
        back(run, 1.1)
    assert days == [100, 100, 50, 0]
    run('end'); B.finish(A); assert 'later' not in load(run, 'brake.json') and B.reopen(A, lambda k: True) == []  # a pass over the library writes them by itself


def test_books_of_other_rules_are_due_again_a_portion_at_a_time(run):
    run('r1'); assert [house(f'o{i}', 'audible') for i in range(280)].count(False) == 180; B.finish(A)
    run('same_day'); assert B.reopen(A, lambda k: True) == []
    back(run, 1); run('r2'); due = B.reopen(A, lambda k: True); assert len(due) == 100
    B.taken(A, due); run('r3'); assert B.reopen(A, lambda k: True) == [] and len(load(run, 'brake.json')['later']['audible|publisher']['keys']) == 80
    back(run, 1); run('r4'); assert len(B.reopen(A, lambda k: True)) == 80


def test_a_real_change_stays_held_beside_the_spellings(run):
    run('r1'); [put(f'o{i}', {'publisher': 'Junk House'}, 'spelling790', {'publisher': 'Orbit'}) for i in range(120)]; assert not house('o200'); B.finish(A)  # the day's portion is used up
    back(run, 1.1); run('r2'); assert put('o150', {'publisher': 'Junk House'}, 'spelling790', {'publisher': 'Orbit'}) is False
    assert [house(f'o{i}') for i in range(150, 280)].count(True) == 100 and put('o299', {'publisher': 'Junk House', 'title': 'x'}, 'spelling790', {'publisher': 'Orbit'}) is False
    B.finish(A); q = load(run, 'review_queue.json'); assert len(q) == 1 and q[0]['ctx']['n'] == 22


def test_never_half_a_write(run):
    run('r1'); [put(f'o{i}', {'title': 'Junk'}) for i in range(41)]
    s = run('r2'); assert put('o100', {'title': 'Junk', 'publisher': 'Aethon Books'}, old={'publisher': 'AETHON'}) is False and not s.writes and not B.RUN.later


def test_a_hold_without_an_answer_ends_after_7_days(run, caplog):
    wave(run); back(run, 6.9); run('r2'); assert put('o100', {'title': 'Junk'}) is False; B.finish(A)
    back(run, 0.2); caplog.clear(); s = run('r3')
    assert 'rule|title' not in load(run, 'brake.json')['rules'] and sum('dropped' in r.message for r in caplog.records) == 1 and '6 changes dropped (time no. 1' in caplog.text
    assert B.ended(A, load(run, 'review_queue.json')[0]) and B.reopen(A, lambda k: True) == [] and not s.writes  # nothing was written for it
    # review: the books of the dropped hold keep their values (a wrong rule wrote 40 more of them every week), the rule is free for others, with the brake
    ice = [x.partition('_')[2] for x in load(run, 'brake.json')['frozen']['rule|title']['keys']]; assert len(ice) == 6 and not any(put(i, {'title': 'Junk'}) for i in ice)
    assert B.held(f'{LIB}_{ice[0]}', 'rule') and B.waits(A, f'{LIB}_{ice[0]}', 'rule', 'title') and not B.waits(A, f'{LIB}_o1', 'rule', 'title') and 'rule|title' not in B.RUN.held and put(ice[0], {'title': 'Junk'}, 'other_rule')
    more = [f'o{i}' for i in range(200, 260)]; assert [put(i, {'title': 'Junk'}) for i in more].count(False) == 20; B.finish(A)
    b = load(run, 'brake.json'); assert b['rules']['rule|title']['wave'] == 'r3' and b['dropped'] == {'rule|title': 1}
    back(run, 8); run('r4'); b = load(run, 'brake.json'); assert b['dropped'] == {'rule|title': 2} and len(b['frozen']['rule|title']['keys']) == 26
    assert not any(put(i, {'title': 'Junk'}) for i in ice + more[40:])
    b['frozen']['rule|title']['until'] = '2026-01-01T00:00:00'; json.dump(b, open(run.dir / 'brake.json', 'w')); run('r5'); assert put(ice[0], {'title': 'Junk'}) and 'frozen' not in load(run, 'brake.json')  # counted anew


def test_two_rules_that_flip_a_spelling_are_stopped(run):
    a, b = 'Smith & Sons', 'Smith and Sons'; assert B.same_house1142('publisher', a, b)
    run('r1'); assert sum(put(f'o{i}', {'publisher': b}, 'x', {'publisher': a}) for i in range(150)) == 100 and not B.RUN.held; B.finish(A)
    back(run, 1.1); run('r2'); [put(f'o{i}', {'publisher': 'Orbit'}, 'y', {'publisher': 'Junk House'}) for i in range(180, 280)]
    assert put('o3', {'publisher': a}, 'y', {'publisher': b}) is False and 'y|publisher' in B.RUN.held  # takes back what x wrote: an ordinary change, held
    assert put('o140', {'publisher': b}, 'z', {'publisher': a})  # never written before: only a spelling


def test_one_spelling_for_the_pair_that_flipped():
    from abs_series import apply_spellings790 as ap
    for m in ({}, {'publisher': {'littlebrownandcompany': 'Little, Brown and Company', 'independentlypublished': 'Independently Published'}}):
        for x in ('Little, Brown & Company', 'Little, Brown and Company', 'LITTLE, BROWN & COMPANY'): assert ap({'publisher': x}, m)['publisher'] == 'Little, Brown & Company'
        assert ap({'publisher': 'Independently Published'}, m)['publisher'] == 'Independently published' and ap({'publisher': 'Little, Brown'}, m)['publisher'] == 'Little, Brown'


def test_your_answer_counts_as_before(run):
    wave(run); decide(run, 'reject'); back(run, 9); run('r2'); assert put('o100', {'title': 'Junk'}) is False and 'dropped' not in load(run, 'brake.json')
    decide(run, 'accept'); run('r3'); assert put('o100', {'title': 'Junk'}) and len(B.reopen(A, lambda k: True)) == 6


def test_a_dry_run_keeps_the_file(run):
    wave(run); back(run, 9); before = load(run, 'brake.json'); run('d', dry=True); assert not B.RUN.held and load(run, 'brake.json') == before
    [house(f'o{i}') for i in range(150)]; B.finish(A); assert load(run, 'brake.json') == before


def test_damaged_dates_and_entries(run):
    json.dump({'rules': {'a|title': {'wave': 'x', 'since': 'soon', 'limit': 1, 'ex': [], 'keys': []}}, 'reopen': [], 'later': {'a|b': 3, 'c': {}, 'd|publisher': {'keys': [1, 'lib_o1']}}, 'dropped': [1]}, open(run.dir / 'brake.json', 'w'))
    run('r1'); assert 'wave' in B.RUN.held['a|title'] and datetime.now() - datetime.fromisoformat(B.RUN.held['a|title']['since']) < timedelta(minutes=2) and B.reopen(A, lambda k: True) == ['lib_o1']
