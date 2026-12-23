import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abs_ratings as A, ebook_meta as E
from test_f825_review_package12 import world  # noqa: F401 (fixture)
from test_f830_review_package14 import PLOT, ed, step
E.A = A
POD, TAN = '9781039414501', '9781666146202'


def test_cut_is_no_half_sentence():
    f = E.audio_tail831
    assert f(f'{PLOT} Den 9. Rath-Roman liest Bodo Primus als ungekürztes Hörbuch.', 'English') == PLOT
    assert f(f'{PLOT} This audiobook is fun. It is long.', 'English') == PLOT
    assert f(f'{PLOT} Dr. Smith has narrated it as an audiobook.', 'English') == PLOT


def test_no_open_quote_stays():
    f = lambda h: E.audio_tail831(h, 'English')
    assert f(PLOT + ' "A triumphant close … a grand recording."—Daily Telegraph This unabridged recording is new.') == PLOT
    assert f(PLOT + " 'This is one of Pratchett's best books. Hilarious on Audible' The Times (P) Penguin Audio 2023") == PLOT
    assert f(PLOT + ' “Delightful . . . A tale of audiobook mayhem.” —Someone') == PLOT
    whole = PLOT + ' “If it is a devil you seek, then it is a devil you shall have!”'
    assert f(whole + ' A Macmillan Audio production from Tor') == whole
    assert E.open_quote831("It's the dogs' day. 'We live for them,' he says.") == "It's the dogs' day. 'We live for them,' he says."
    assert E.open_quote831('<p class="x">She said "go".') == '<p class="x">She said "go".'


def test_list_tags_closed():
    r = E.audio_tail831(f'<p>{PLOT}</p><ul><li>One tower with many doors. This audiobook is new.</li></ul>', 'English')
    assert r.endswith('<ul><li>One tower with many doors.</li></ul>')


def test_print_isbn_shared_with_the_audiobook_stays():
    f = lambda i, pub='', tp='Podium Audio': E.isbn_pub755(i, pub, [], 'English', own=[], twin_isbn=i, hc_id=7, title='T', twin_pub=tp)[0]
    assert 'isbn' not in f('9780451119612', tp='Simon & Schuster Audio')  # 'The Dead Zone': Signet's print number on both
    assert 'isbn' not in f('9781718369146', 'J-Novel Club', 'Tantor Media') and 'isbn' not in f('9798891731325', 'Mango Media LLC')
    assert 'isbn' not in f(POD, 'Podium Publishing')  # Podium's own e-book
    assert f(POD, 'Aethon Books') == {'isbn': ''} and f(TAN, 'Ace', 'Tantor Audio') == {'isbn': ''}


def _twin(lib, isbn, pub):
    eb = lib['EB'][0]; eb['path'] = '/ebooks/Ann Author/S/01 - T'; eb['media']['metadata'].update(isbn=isbn, genres=['Fantasy'], description=PLOT, subtitle='')
    lib['AB'].append({**eb, 'id': 'a', 'path': '/audiobooks/Ann Author/S/01 - T {X Y}', 'media': {'metadata': dict(eb['media']['metadata'], publisher=pub)}})


def test_look_once_and_again_after_an_outage(monkeypatch, world):
    lib, sf, done = world; _twin(lib, POD, 'Podium Audio'); seen, ok = [], [False]
    monkeypatch.setattr(E, 'isbn_pub_step755', lambda l, it, *a: seen.append(it['id']) or ok[0])
    E.run_task(A, ['EB'], sf); assert seen == ['b'] and A.rw_json(sf)['b']['iv'] == 0
    ok[0] = True
    for _ in range(3): E.run_task(A, ['EB'], sf)
    assert seen == ['b', 'b'] and not done


def test_print_number_is_not_looked_at(monkeypatch, world):
    lib, sf, done = world; _twin(lib, '9780451119612', 'Simon & Schuster Audio'); seen = []
    monkeypatch.setattr(E, 'isbn_pub_step755', lambda l, it, *a: seen.append(it['id']) or True)
    E.run_task(A, ['EB'], sf); assert not seen


def test_step_no_answer_or_lock(monkeypatch):
    em = {'title': 'T', 'isbn': TAN, 'publisher': '', 'description': f'<p>{PLOT}</p>'}
    real = E.folder_key739; monkeypatch.setattr(E, 'folder_key739', lambda p: real(p) or ('k',))
    def run(eds, **k):
        orig = E.isbn_pub755; monkeypatch.setattr(E, 'isbn_pub755', lambda *a, **kw: orig(*a[:6], TAN, *a[7:9], 'Tantor Audio', **kw))
        try: return step(monkeypatch, em, eds, **k)
        finally: monkeypatch.setattr(E, 'isbn_pub755', orig)
    assert run(None) == ({}, False) and run([], tags=['lock_isbn'])[0] == {} and run([])[0] == {'isbn': ''}
    assert run([ed('9780399244551', 'Philomel Books')])[0] == {'isbn': '9780399244551', 'publisher': 'Philomel Books'}
