"""F2240 - F2247 (control set 5 and the plan point P5.4, 2026-12-26)."""
import json, os, time, zipfile
import pytest
import abs_ratings as A, abs_series as S, ebook_meta as E
import weekly_check as W
E.A = A


def item(path, title='x', series=(), iid='i'): return {'id': iid, 'libraryId': 'eb', 'path': path, 'media': {'metadata': {'title': title, 'authors': [{'name': 'B.M. Clemton'}], 'series': [dict(x) for x in series]}, 'tags': []}}


BV = '/media/ebooks/B.M. Clemton/Black Veil University/01 - Knight Ascending'
SER = [{'name': 'Black Veil University', 'sequence': '1'}]


# ---- F2240 the title is only the series' name
def test_title_of_the_folder_is_asked():
    f = lambda t, p, ser=SER: E.series_title2240(t, {'series': ser}, item(p))
    assert f('Black Veil University', BV) == 'Knight Ascending' and f('Black Veil University', BV, []) == 'Knight Ascending'
    assert f('Knight Ascending', BV) == '' and f('Black Veil University', BV.replace('01 - ', '')) == '' and f('Black Veil University', BV, [{'name': 'Black Veil University', 'sequence': '2'}]) == ''
    for last in ('01 - Black Veil University', '01 - Black Veil University Book One', '01 - Band 1', '01 - The Complete Black Veil University'): assert f('Black Veil University', BV.rsplit('/', 1)[0] + '/' + last) == '', last


@pytest.mark.parametrize('answers, title', [({'Knight Ascending': 'Knight Ascending'}, 'Knight Ascending'), ({'Knight Ascending': 'Another Book'}, 'Black Veil University'), ({}, 'Black Veil University'),
                                            ({'Black Veil University': 'Black Veil University', 'Knight Ascending': 'Knight Ascending'}, 'Black Veil University')])
def test_hardcover_decides(monkeypatch, answers, title):
    it = item(BV, 'Black Veil University', SER); wrote = {}; asked = []
    def match(key, em, path, targets, clean_):
        asked.append(em['title']); t = answers.get(em['title']); return ({'title': t} if t else None), bool(t), 'x'
    class Stop(Exception): pass
    def stop(*a, **k): raise Stop
    monkeypatch.setattr(E, 'full', lambda i: it); monkeypatch.setattr(E, 'hc_match762', match); monkeypatch.setattr(E, 'folder_author1431', lambda *a: None); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    monkeypatch.setattr(A, 'yours981', lambda *a: False); monkeypatch.setattr(E, 'review758', stop); monkeypatch.setitem(E._HCF760, 'failed', False)
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, em, src, **kw: wrote.update(up, src=src) or True)
    with pytest.raises(Stop): E.hc_step('eb', 'i', {})
    assert wrote == ({'title': title, 'src': 'series_title2240'} if title != 'Black Veil University' else {})


# ---- F2241 a file code behind the title
def test_code_with_the_volume_number():
    f = E.tail_code2241
    assert f('Silent Night tpt-5.5', 'Silent Night', '5.5') == 'Silent Night' and f('The Dark tidc-01', 'The Dark', '1') == 'The Dark'
    for t, ft, n in (('Silent Night tpt-5.5', 'Silent Night', '5'), ('Silent Night tpt-5.5', 'Silent Night tpt-5.5', '5.5'), ('Silent Night part-2', 'Silent Night', '2'), ('Apollo 13', 'Apollo', '13'), ('Silent Night', 'Silent Night', '5.5'), ('Silent Night tpt-5.5', '', '5.5')): assert f(t, ft, n) == '', (t, ft, n)


def test_code_goes_in_the_folder_step():
    it = item('/media/ebooks/Deanna Raybourn/Lady Julia Grey/5.5 - Silent Night', 'Silent Night tpt-5.5')
    assert E._fields_all733('Silent Night tpt-5.5', ['Deanna Raybourn'], '2012', [('Lady Julia Grey', '5.5')], it)[0].get('title') == 'Silent Night'


# ---- F2242 remarks in the name of a series
@pytest.mark.parametrize('name, clean', [('Firstborn (abridged)', 'Firstborn'), ('Meant to Be (Various)', 'Meant to Be'), ('Drachen [German Edition]', 'Drachen'), ('Rizzoli & Isles (Gekürzt)', 'Rizzoli & Isles'), ('Lit (Portuguese Edition)', 'Lit')])
def test_remark_is_no_name(name, clean):
    assert S.strip_series_format(name) == clean and E.clean_series818(name) == clean
    assert E.series_fix732('Some Title', ['Jesse Q. Sutanto'], [(name, '5')], {}, {}, None, (), False, 'english', '', None, '')[0] == [(clean, '5')]


@pytest.mark.parametrize('name', ['Harry Potter (Full-Cast Editions)', 'Harry Potter (Narrated by Stephen Fry)', 'Night Angel (Deutsch)', 'Tales of Witness (Malazan Universe)', 'The Wandering Inn (Web)', 'your name. (Novel)', 'Eden (Graceffa)', 'Star Wars (Zahn)',
                                  'Vorkosigan Saga (chronological)', 'Pern Novels [chronological order]', 'Corvis Rebaine [Dramatized]', 'The Various', 'Variety (Abridged Lives)'])
def test_other_brackets_stay(name): assert S.RE_REMARK2242.sub('', name) == name and S.strip_series_format(name) == name


def test_two_names_become_one_entry():
    assert E.series_fix732('Forever', ['Karen Kingsbury'], [('Firstborn', '5'), ('Firstborn (abridged)', '5')], {}, {}, None, (), False, 'english', '', None, '')[0] == [('Firstborn', '5')]


# ---- F2243 a year set by hand that our own proof gives
@pytest.fixture
def hand(monkeypatch, tmp_path):
    monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, '_YEAR_WRITES666', {}); monkeypatch.setattr(A, 'HAND2243', {}); monkeypatch.setattr(A, 'MANUAL_FIELDS', {})
    monkeypatch.setattr(A, 'AUDIOBOOK_YEAR', 'first'); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'HC_CACHE', {}); monkeypatch.setattr(A, '_EY840', {}); monkeypatch.setattr(A, 'PAGE_YEARS2072', {}); monkeypatch.setattr(A.YS, 'ENABLED', True)
    (tmp_path / 'changes.jsonl').write_text(json.dumps({'ts': '2026-12-13T08:00:00', 'item': 'i', 'key': 'l_i', 'field': 'publishedYear', 'old': '2016', 'new': '2018', 'source': 'manual: review'}) + '\n')
    monkeypatch.setattr(E, 'recorded1404', lambda k: None); monkeypatch.setattr(A, 'guard867', lambda *a: True); monkeypatch.setattr(A, 'year_later1573', lambda *a: ''); wrote = []
    def go(year, tags=(), outside=False, cur='2018'):
        monkeypatch.setattr(A.YS, 'lookup', lambda *a, **k: ({}, False)); monkeypatch.setattr(A.YS, 'decide', lambda *a, **k: (year, 'year_hc_ol', 'test') if year else (None, '', 'nothing'))
        return A.year690('i', 'l_i', 'The Book of Humans', {'title': 'The Book of Humans', 'publishedYear': cur}, list(tags), ['The Book of Humans'], ['Adam Rutherford'], 2019, None, True, outside, lambda i, k, t, up, m, s: wrote.append(up) or True)
    go.wrote = wrote; go.dir = tmp_path; return go


def test_same_year_frees_it(hand):
    assert hand('2018') is True and hand.wrote == [] and A.HAND2243['l_i']['y'] == '2018' and json.load(open(hand.dir / 'hand_years2243.json'))['l_i']['by'] == 'year_hc_ol'
    assert A.user_year666('l_i', '2018')  # the older Hardcover steps still leave it alone
    assert hand('2017') is True and hand.wrote == [{'publishedYear': '2017'}]  # from now on the sources decide


def test_other_or_no_answer_keeps_it(hand):
    for y in ('2016', None): assert hand(y) is False and hand.wrote == [] and A.HAND2243 == {}


def test_lock_or_your_own_stays(hand, monkeypatch):
    assert hand('2018', ['lock_year']) is False and hand('2018', outside=True) is False and A.HAND2243 == {}
    monkeypatch.setattr(A, 'MANUAL_FIELDS', {'l_i': {'publishedYear': 1}}); assert hand('2018') is False and A.HAND2243 == {}


# ---- F2244 the weekly look
def book(iid, title='A', series='S #1', year='2001', days=30): return {'id': iid, 'addedAt': (time.time() - days * 86400) * 1000, 'media': {'metadata': {'title': title, 'authorName': 'X Y', 'seriesName': series, 'publishedYear': year}}}


@pytest.fixture
def week(monkeypatch, tmp_path):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'CHANGES_FILE', str(tmp_path / 'changes.jsonl')); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'ONLY_ITEMS', None)
    now = time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())
    def go(before, after, journal=()):
        for f in os.listdir(tmp_path):
            if f.endswith(('.json', '.jsonl')): os.remove(tmp_path / f)
        assert W.run(A, [('l', b) for b in before]) is True and W.run(A, [('l', b) for b in after]) is None  # once a week
        v = json.load(open(tmp_path / W.VALUES)); v['at'] -= 7 * 86400; json.dump(v, open(tmp_path / W.VALUES, 'w'))
        (tmp_path / 'changes.jsonl').write_text(''.join(json.dumps({'ts': now, 'item': i, 'key': 'l_' + i, 'field': f, 'old': a, 'new': b, 'source': s}) + '\n' for i, f, a, b, s in journal))
        assert W.run(A, [('l', b) for b in after]) is True; return json.load(open(tmp_path / W.FILE))['weeks'][0]
    return go


def test_every_change_needs_its_line(week, caplog):
    r = week([book('1'), book('2'), book('3')], [book('1', 'B'), book('2', year='2002'), book('3')], [('1', 'title', 'A', 'B', 'title_rules755')])
    assert r['books'] == 3 and r['by'] == {'title_rules755 / title': 1} and r['unexplained'] == [['l_2', 'A', 'publishedYear', '2001', '2002']] and r['back_n'] == 0 and 'without a line' in caplog.text


def test_order_of_the_series_is_no_change(week):
    assert week([book('1', series='S #1, T #2')], [book('1', series='T #2, S #1')])['unexplained_n'] == 0


def test_quiet_week_has_no_warning(week, caplog):
    r = week([book('1')], [book('1', 'B'), book('9', days=1)], [('1', 'title', 'A', 'B', 'manual: x')]); assert r['unexplained_n'] == r['back_n'] == 0 and not [x for x in caplog.records if x.levelname == 'WARNING']


def test_back_and_forth(week, caplog):
    j = [('1', 'publishedYear', '2001', '2003', 'year_a'), ('1', 'publishedYear', '2003', '2001', 'year_b')]; r = week([book('1')], [book('1')], j)
    assert r['back_and_forth'][0][3] == "'2001' -> '2003' -> '2001' (year_a, year_b)" and 'back and forth' in caplog.text
    assert week([book('1')], [book('1')], [j[0], j[1][:4] + ('undo',)])['back_n'] == 0


def test_half_a_listing_is_not_compared(week, monkeypatch, tmp_path):
    assert W.run(A, [('l', book(str(i))) for i in range(10)]); v = json.load(open(tmp_path / W.VALUES)); v['at'] -= 8 * 86400; json.dump(v, open(tmp_path / W.VALUES, 'w'))
    assert W.run(A, [('l', book('1'))]) is None and len(json.load(open(tmp_path / W.VALUES))['books']) == 10
    monkeypatch.setattr(A, 'ONLY_ITEMS', ['x']); assert W.run(A, [('l', book(str(i))) for i in range(10)]) is None


# ---- F2245 the copy of the proof files
def test_lost_file_comes_back(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); p = tmp_path / 'series_proofs1610.json'; q = tmp_path / 'page_years2072.json'; p.write_text(json.dumps({'k' * 50 + str(i): i for i in range(99)})); q.write_text('{"a": 1}'); was = p.read_text()
    assert W.restore(str(tmp_path)) == [] and W.backup(A) and W.restore(str(tmp_path)) == []
    q.write_text('{"a": 2}'); p.unlink(); assert W.restore(str(tmp_path), True) == ['series_proofs1610.json'] and not p.exists()
    assert W.restore(str(tmp_path)) == ['series_proofs1610.json'] and p.read_text() == was and q.read_text() == '{"a": 2}'  # a whole file is never touched
    monkeypatch.setattr(W, 'WAIT', 0, raising=False); p.write_text(was[:300]); assert W.restore(str(tmp_path)) == ['series_proofs1610.json'] and p.read_text() == was and (tmp_path / 'series_proofs1610.json.damaged').exists()
    p.write_text('{}'); assert W.restore(str(tmp_path)) == []  # emptied by a run on purpose


def test_old_copies(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); p = tmp_path / 'series_proofs1610.json'; big = json.dumps({'k' * 50 + str(i): i for i in range(99)}); p.write_text(big); d = tmp_path / W.FOLDER; d.mkdir()
    def old(*days):
        for x in days:
            with zipfile.ZipFile(d / f'proofs_2026-0{x}-01.zip', 'w') as z: z.writestr('series_proofs1610.json', big)
    old(1, 2, 3, 4); assert W.backup(A) and len(W.copies(str(tmp_path))) == W.KEEP
    p.write_text('{}'); old(1, 2, 3, 4); assert W.backup(A) and len(W.copies(str(tmp_path))) >= 4 and 'much smaller' in caplog.text  # nothing thrown away while a file is damaged


def test_every_proof_file_is_a_name_of_the_tool():
    src = ''.join(open(os.path.join(os.path.dirname(A.__file__), f), encoding='utf-8').read() for f in os.listdir(os.path.dirname(A.__file__)) if f.endswith('.py') and f != 'weekly_check.py')
    assert [s for s in W.STORES if s not in src] == []


def test_renamed_series_is_one_change():
    r = W.grouped([(f'l_{i}', 'series', f'shannara (chronological order) #{i}', f'shannara #{i}') for i in range(9)] + [('l_x', 'title', 'a', 'b')], lambda k: k)
    assert r == ["series 'shannara (chronological order)' -> 'shannara' (9 books)", "'l_x' title: 'a' -> 'b'"]


# ---- F2246 / F2247 lines that praise the book or belong to an edition
@pytest.mark.parametrize('t, x', [('Das Geheimnis des Toten: Ein historischer Cosy Krimi mit typisch britischem Humor', 'Das Geheimnis des Toten'), ('Das Klassentreffen: Ein Psychothriller voller nervenaufreibender Spannung', 'Das Klassentreffen'),
                                  ('Der Fehler: Ein Psychothriller mit einem Twist, der den Atem raubt', 'Der Fehler'), ('Die gefallene Fee. Ein spannender Märchenroman', 'Die gefallene Fee'), ('Ein perfekter Urlaub: Ein hochspannender Psychothriller', 'Ein perfekter Urlaub')])
def test_praise_behind_the_title(t, x):
    import first_run as FR
    assert FR.praise2246(t) == x and FR.genre_tail(t, []) == (x, '')


@pytest.mark.parametrize('t', ['Das Ziel. Ein Roman über Prozessoptimierung', 'Oracle: Ein Politthriller über Sabotage und Macht', 'Zeit der weißen Lilien: Ein historischer Roman um ein Familiengeheimnis in Südengland', 'Das Geheimnis der sprechenden Puppe: Ein Krimi für Kinder', 'Magus: Ein LitRPG-Roman',
                               'Göttin: Ein packender Fantasy-LitRPG-Roman', 'Spätsommertod. Ein Schwedenkrimi mit August Strindberg', 'Die Terroristen: Ein Kommissar-Beck-Roman', 'Ein fesselnder Roman'])
def test_what_says_something_stays(t):
    import first_run as FR
    assert FR.praise2246(t) == ''


def test_line_of_an_edition():
    f = lambda t, s: A.hc_subtitle_fill666({'_cc_ok': True, 'title': t, 'subtitle': s}, t, [], 'English')
    for t, s in (('Paradise Lost', 'An Authoritative Text, Backgrounds and Sources, Criticism'), ('The Grapes of Wrath', 'Text and Criticism'), ('The Sword in the Stone', 'Essential Modern Classics'), ('War and Peace', 'Original Version')): assert f(t, s) is None, t
    for t, s in (('The Intelligent Investor', 'The Classic Text on Value Investing'), ('The Last Unicorn', 'The Lost Version'), ('The Crusades', 'The Authoritative History of the War for the Holy Land')): assert f(t, s) == s, t


# ---- F2248 one series in two rows
def test_shelf_word_behind_the_same_name():
    f = lambda *r: [(x['name'], x['part']) for x in S.one_row2248([{'name': n, 'part': q} for n, q in r])]
    assert f(("Women's Murder Club BookShots", '11'), ("Women's Murder Club", '11')) == [("Women's Murder Club", '11')] and f(('Armstrong and Oscar', '3'), ('Armstrong and Oscar Cozy Mysteries', '3')) == [('Armstrong and Oscar', '3')]
    assert f(('Amelia Peabody', '4'), ('Amelia Peabody', '4')) == [('Amelia Peabody', '4')]
    for rows in ((('Discworld', '1'), ('Discworld: Rincewind', '1')), (('The Witcher', '3'), ('The Witcher (Full-Cast Editions)', '3')), (('The Elite', '1'), ('The Elite Series', '2')), (('The Elite', None), ('The Elite Series', None)), (("Women's Murder Club BookShots", '20'),)):
        assert f(*rows) == list(rows), rows


def test_a_bracket_in_front_of_the_remark_keeps_its_end():
    assert S.strip_series_format('Drachenbrut-Trilogie (Dracwyn Teil 1) [German Edition]') == 'Drachenbrut-Trilogie (Dracwyn Teil 1)'


# ---- F2249 half an advert in front of the author's credit
def test_author_pitch():
    f = lambda s: A.new_book_subtitle(s, [], [], 'English', 'X')
    for s in ('addictive billionaire romance from the bestselling author of the Twisted series', 'gripping and unforgettable WW2 historical fiction from the acclaimed author of The Liberation', 'A laugh-out-loud romantic comedy full of friendship and flirting from the author of The D*cktionary Club',
              'A sizzling summer holiday read from the author of HOT GIRL SUMMER', 'A powerful and prescient crime thriller from the author of The Lewis Trilogy'): assert not f(s), s
    for s, w in (('A Novel of Pagan Terror from the Author of the Ritual', 'A Novel of Pagan Terror'), ('Collected short stories from the bestselling author of the Discworld series', 'Collected short stories'),
                 ('A retelling of the classic Greek myth from the Booker Prize-winning author of The Silence of the Girls', 'A retelling of the classic Greek myth')): assert f(s) == w, s


def test_new_book_with_the_longer_name():
    rows = lambda *r: [{'name': n, 'sequence': q} for n, q in r]; aud = [{'name': "Women's Murder Club", 'part': '11'}]
    assert S.plain_name2248(rows(("Women's Murder Club BookShots", '11')), aud) == rows(("Women's Murder Club", '11')) == S.plain_name2248(rows(("Women's Murder Club", '11'), ("Women's Murder Club BookShots", '11')), aud)
    for r in (rows(("Women's Murder Club BookShots", '12')), rows(("Women's Murder Club", '11')), rows(("Women's Murder Club: Rincewind", '11')), rows(("Women's Murder Club BookShots", None)), []): assert S.plain_name2248(r, aud) is None, r


# ---- the review of this package
def test_own_copy_is_newer_than_last_weeks(tmp_path, monkeypatch):
    """year_both.json has its own copy beside it: last week's from the zip took the audio years written since."""
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); p = tmp_path / 'year_both.json'; p.write_text('{"l_i": {"b": "1990", "s": "2020"}}'); assert W.backup(A)
    p.unlink(); (tmp_path / 'year_both.json.copy').write_text('{"l_i": {"b": "1991", "s": "2021"}}')
    assert W.restore(str(tmp_path)) == [] and not p.exists() and A.AY.store(str(tmp_path))['l_i']['s'] == '2021'


def test_damaged_copy_costs_only_itself(tmp_path, monkeypatch):
    monkeypatch.setattr(W, 'WAIT', 0, raising=False); d = tmp_path / W.FOLDER; d.mkdir(); (d / 'proofs_2026-02-01.zip').write_bytes(b'\0' * 500)
    with zipfile.ZipFile(d / 'proofs_2026-01-01.zip', 'w') as z: z.writestr('series_proofs1610.json', '{"a": 1}'); z.writestr('page_years2072.json', '{"b": 1}')
    assert W.restore(str(tmp_path)) == ['series_proofs1610.json', 'page_years2072.json']


def test_full_disk_changes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(W, 'WAIT', 0, raising=False); p = tmp_path / 'series_proofs1610.json'; p.write_text('{"a": 1}'); assert W.backup(A); p.write_text('{"a": 1')
    def full(*a): raise OSError(28, 'No space left on device')
    monkeypatch.setattr(zipfile.ZipFile, 'read', full); assert W.restore(str(tmp_path)) == [] and p.read_text() == '{"a": 1' and sorted(os.listdir(tmp_path)) == ['proof_backup', 'series_proofs1610.json']
    monkeypatch.setattr(zipfile.ZipFile, 'write', full); p.write_text('{"a": 2}')
    with pytest.raises(OSError): W.backup(A)
    assert not [f for f in os.listdir(tmp_path / W.FOLDER) if f.endswith('.tmp')]


def test_rights_and_cut_inside(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(W, 'WAIT', 0, raising=False); p = tmp_path / 'spoken_narrators.json'; p.write_text('{"a": {"b": 1}, "c": {"d": 1}}'); p.chmod(0o666); assert W.backup(A)
    p.write_text('{"a": {"b": 1}'); assert W.restore(str(tmp_path)) == ['spoken_narrators.json'] and p.stat().st_mode & 0o777 == 0o666  # cut behind an inner bracket


def test_file_that_is_being_written(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); p = tmp_path / 'spoken_narrators.json'; p.write_text('{"a": 1}'); assert W.backup(A); p.write_text('{"a": 1, "b"')
    monkeypatch.setattr(W.time, 'sleep', lambda s: p.write_text('{"a": 1, "b": 2}')); assert W.restore(str(tmp_path)) == [] and json.loads(p.read_text())['b'] == 2


def test_year_that_only_proves_itself(hand, monkeypatch):
    """The sources say 2018 only because it stands there: no proof."""
    monkeypatch.setattr(A.YS, 'lookup', lambda *a, **k: ({}, False)); go = lambda: A.year690('i', 'l_i', 'T', {'title': 'T', 'publishedYear': '2018'}, [], ['T'], ['A'], 2019, None, True, False, lambda *a: True)
    monkeypatch.setattr(A.YS, 'decide', lambda *a, cur=None, **k: ('2018', 'year_hc_ol', 'x') if cur == '2018' else (None, 'unclear840', 'x')); assert go() is False and A.HAND2243 == {}
    monkeypatch.setattr(A.YS, 'decide', lambda *a, **k: (None, None, 'x')); monkeypatch.setattr(A.FK, 'before_series2073', lambda *a: True)
    assert A.year690('i', 'l_i', 'T', {'title': 'T', 'publishedYear': '2018'}, [], ['T'], ['A'], 2018, 2017, True, False, lambda *a: True) is False and A.HAND2243 == {}


def test_year_you_put_back_in_abs(hand):
    with open(hand.dir / 'changes.jsonl', 'a') as f: f.write(json.dumps({'ts': '2026-12-20T08:00:00', 'item': 'i', 'key': 'l_i', 'field': 'publishedYear', 'old': '2018', 'new': '2016', 'source': 'year_hc_ol'}) + '\n')
    assert hand('2018') is False and A.HAND2243 == {}


def test_series_number_behind_the_praise_stays():
    import first_run as FR
    assert FR.praise2246('Die Geliebte des Arztes: Ein Psychothriller voller Twists (Die Frau des Arztes 3)') == 'Die Geliebte des Arztes (Die Frau des Arztes 3)'
    assert FR.praise2246('Das Geheimnis des Toten: Ein historischer Cosy Krimi mit typisch britischem Humor: Ein Fall für Miss Fitzgerald-Reihe 2') == ''
    assert FR.praise2246('Die stumme Braut: Ein Psychothriller voller Spannung (German Edition)') == 'Die stumme Braut'


def test_new_version_is_a_subtitle():
    assert A.hc_subtitle_fill666({'_cc_ok': True, 'title': 'Gilgamesh', 'subtitle': 'A New English Version'}, 'Gilgamesh', [], 'English') == 'A New English Version'
