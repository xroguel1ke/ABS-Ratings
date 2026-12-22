"""F846: a book whose own title names LitRPG has the genre, and no later write takes it off."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import ebook_meta as E


def _set(mp, tmp_path, rows):
    f = tmp_path / 'changes.jsonl'; f.write_text('\n'.join(json.dumps(dict({'run': 'r', 'item': 'i', 'ts': 't', 'dry_run': False}, **r)) for r in rows), encoding='utf-8')
    mp.setattr(A, 'CHANGES_FILE', str(f)); mp.setattr(A, '_LITRPG846', {}); mp.setattr(A, '_undone_ids', lambda: set()); mp.setattr(A, 'GENRE_MAX', 6)
    mp.setattr(A, 'library_fiction756', lambda l: l != 'NF')


def test_known(monkeypatch, tmp_path):
    _set(monkeypatch, tmp_path, [
        {'key': 'L_1', 'field': 'title', 'old': 'Induction: A Litrpg Apocalypse (Welcome to the Multiverse Book 1)', 'new': 'Induction', 'source': 'ebook_fields733'},
        {'key': 'L_2', 'field': 'title', 'old': 'Other Book: A LitRPG Adventure', 'new': 'Dune', 'source': 'ebook_opf731'}])      # another book's file
    g = ['Fantasy', 'Epic Fantasy']
    assert A.litrpg846('L_1', g, 'Induction') == g + ['LitRPG'] and A.litrpg846('L_2', g, 'Dune') == g and A.litrpg846('NF_1', g, 'Write LitRPG') == g
    assert A.litrpg846('L_3', g, 'Dorsay', 'An Isekai LitRPG')[-1] == 'LitRPG'
    assert A.litrpg846('L_1', list('abcdef'), '') == list('abcde') + ['LitRPG'] and A.litrpg846('L_1', ['litRPG'], '') == ['litRPG']


def test_pass_and_twin(monkeypatch, tmp_path):
    _set(monkeypatch, tmp_path, [{'key': 'E_e', 'field': 'title', 'old': 'Voidgod: A LitRPG Adventure', 'new': 'Voidgod', 'source': 'ebook_fields733'}])
    it = lambda i, t, p, g: {'id': i, 'path': p, 'media': {'metadata': {'title': t, 'genres': g}, 'tags': []}}
    its = {x['id']: x for x in (it('a', 'Voidgod', '/audiobooks/B/S/03 - Voidgod {N}', ['Fantasy']), it('e', 'Voidgod', '/books/B/S/03 - Voidgod', ['Fantasy']),
                                it('x', 'Dune', '/books/H/Dune', ['Science Fiction']), it('y', 'New: A LitRPG Tale', '/books/N/New', []))}; wr = []
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: its[i]); monkeypatch.setattr(E, 'folder_key739', lambda p: p.split('/', 2)[2].split(' {')[0])
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, u, o, s, **kw: wr.append((i, u['genres'], s)) or True)
    prs = [('A', its['a']), ('E', its['e']), ('E', its['x']), ('E', its['y'])]
    E.litrpg_pass846(prs, {}, False); assert wr == [('a', ['Fantasy', 'LitRPG'], 'litrpg846'), ('e', ['Fantasy', 'LitRPG'], 'litrpg846')]
    wr.clear(); E.litrpg_pass846(prs, {}, False); assert wr == []
    assert A.litrpg846('A_a', ['Fantasy'], 'Voidgod') == ['Fantasy', 'LitRPG']       # the audiobook keeps it at the next Audible answer


T = {'field': 'title', 'source': 'ebook_fields733'}


def test_another_books_title_is_no_proof(monkeypatch, tmp_path):
    _set(monkeypatch, tmp_path, [
        # ABS had shown another book (F731): title AND subtitle of that write belong to it, and so does everything before
        dict(T, key='L_1', old='Voidgod: A LitRPG Adventure', new='Voidgod'),
        {'key': 'L_1', 'field': 'title', 'old': 'Voidgod', 'new': 'Dune', 'source': 'ebook_opf731', 'ts': 't2'},
        {'key': 'L_1', 'field': 'subtitle', 'old': 'A LitRPG Adventure', 'new': '', 'source': 'ebook_opf731', 'ts': 't2'},
        {'key': 'L_2', 'field': 'subtitle', 'old': 'A LitRPG Adventure', 'new': '', 'source': 'ebook_opf731'},
        dict(T, key='L_3', old='Unity: A LitRPG Tale', new='It')])                      # 'it' stands in no word of its own there
    assert [A.litrpg_known846(f'L_{i}') for i in (1, 2, 3)] == [False, True, False]


def _writes(mp):
    sent = []
    class R: status_code = 200; text = ''
    mp.setattr(A, 'DRY_RUN', False); mp.setattr(A, 'journal_change', lambda *a, **k: None); mp.setattr(A, 'USER_DROPS', {}); mp.setattr(A, 'GENRE_MAX', 6)
    mp.setattr(A.abs_session, 'patch', lambda u, **k: sent.append(k['json']['metadata']) or R()); return sent


def test_write_that_makes_it_another_book(monkeypatch, tmp_path):
    _set(monkeypatch, tmp_path, [dict(T, key='L_1', old='Voidgod: A LitRPG Adventure', new='Voidgod')]); monkeypatch.setattr(A, 'journal_last', lambda k, f: None); sent = _writes(monkeypatch)
    old = {'title': 'Voidgod', 'subtitle': 'A LitRPG Adventure', 'genres': []}
    A.abs_update('1', 'L_1', 'Voidgod', {'title': 'Dune', 'genres': ['Science Fiction']}, old, 'x'); assert sent[-1]['genres'] == ['Science Fiction']
    A.abs_update('1', 'L_1', 'Voidgod', {'genres': ['Fantasy']}, old, 'x'); assert sent[-1]['genres'] == ['Fantasy', 'LitRPG']


def test_your_decision_counts(monkeypatch, tmp_path):
    rows = [dict(T, key=f'L_{i}', old='Voidgod: A LitRPG Adventure', new='Voidgod') for i in range(1, 6)] + [{'key': 'L_1', 'field': 'genres', 'old': ['Fantasy'], 'new': ['Fantasy', 'LitRPG'], 'source': 'litrpg846', 'ts': 'u'}]
    _set(monkeypatch, tmp_path, rows); monkeypatch.setattr(A, '_undone_ids', lambda: {'r|i|genres|u'}); monkeypatch.setattr(A, 'USER_DROPS', {'L_2': {'genres': ['litrpg']}})
    last = {'L_3': {'source': 'applied:x', 'old': ['Fantasy', 'LitRPG'], 'new': ['Fantasy']}, 'L_4': {'source': 'manual:x', 'old': ['Fantasy', 'Epic'], 'new': ['Fantasy']}}
    monkeypatch.setattr(A, 'journal_last', lambda k, f: last.get(k))
    assert [A.litrpg846(f'L_{i}', ['Fantasy'], 'Voidgod')[-1] for i in range(1, 6)] == ['Fantasy', 'Fantasy', 'Fantasy', 'LitRPG', 'LitRPG']     # undone, review list, taken out by you; another genre / nothing
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'MANUAL_FIELDS', {'L_5': {'genres': 1}}); monkeypatch.setattr(E, 'folder_key739', lambda p: None); wr = []
    its = {str(i): {'id': str(i), 'path': '', 'media': {'metadata': {'title': 'Voidgod', 'genres': ['Fantasy']}, 'tags': []}} for i in range(1, 6)}
    monkeypatch.setattr(E, 'full', lambda i: its[i]); monkeypatch.setattr(A, 'abs_update', lambda i, *a, **k: wr.append(i) or True)
    E.litrpg_pass846([('L', x) for x in its.values()], {}, False); assert wr == ['4']


def test_full_list_keeps_the_important_ones(monkeypatch):
    monkeypatch.setattr(A, 'GENRE_MAX', 6)
    assert A.with_litrpg846(['Fantasy', 'Epic Fantasy', 'Paranormal', 'Humorous', 'Young Adult', 'Light Novel']) == ['Fantasy', 'Epic Fantasy', 'Humorous', 'Young Adult', 'Light Novel', 'LitRPG']


def test_threads_wait_for_the_whole_journal(monkeypatch, tmp_path):
    import threading, time
    _set(monkeypatch, tmp_path, [dict(T, key='L_1', old='Voidgod: A LitRPG Adventure', new='Voidgod')]); real = json.loads
    monkeypatch.setattr(A.json, 'loads', lambda s, *a, **k: (time.sleep(0.2), real(s, *a, **k))[1]); out = []
    ts = [threading.Thread(target=lambda: out.append(A.litrpg_known846('L_1'))) for _ in range(3)]
    for t in ts: t.start(); time.sleep(0.05)
    for t in ts: t.join()
    assert out == [True] * 3


def test_dry_pass_writes_nothing(monkeypatch, tmp_path):
    _set(monkeypatch, tmp_path, [dict(T, key='E_e', old='Voidgod: A LitRPG Adventure', new='Voidgod')]); monkeypatch.setattr(A, 'journal_last', lambda k, f: None)
    it = {'id': 'e', 'path': '', 'media': {'metadata': {'title': 'Voidgod', 'genres': ['Fantasy']}, 'tags': []}}; st = {}
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(E, 'full', lambda i: it); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(A, 'abs_update', lambda *a, **k: 1 / 0); E.litrpg_pass846([('E', it)], st, True); assert st == {'litrpg': 1}
