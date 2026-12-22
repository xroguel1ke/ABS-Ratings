"""Review of package 11 (F813-F820, 2026-12-22): what still broke after a series rename, around midnight, and in the audio sentences."""
import json, os, sys, time
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A
import abs_series as S
import abs_undo as U
import ebook_meta as E
import year_source as Y
from test_f818_series_names import _it, _setup
E.A = A
JR = 'A Jack Ryan Novel (chronological order)'


def _files(monkeypatch, tmp_path, index=None):
    monkeypatch.setattr(A, 'SERIES_INDEX_FILE', str(tmp_path / 'ix.json')); monkeypatch.setattr(A, 'LAST_WRITTEN_FILE', str(tmp_path / 'lw.json'))
    monkeypatch.setattr(A, 'SERIES_INDEX', json.loads(json.dumps(index or {}))); (tmp_path / 'ix.json').write_text(json.dumps(index or {}))


def test_f818_index_and_watch_follow_the_rename(monkeypatch, tmp_path):
    objs = {'a': ('AU', 'Animus Series')}; _setup(monkeypatch, tmp_path, objs)
    _files(monkeypatch, tmp_path, {'AU': {'|animus': {'name': 'Animus Series', 'names': ['Animus Series'], 'authors': [S.author_key('Ann Bee')]}}})
    monkeypatch.setattr(A, 'LAST_WRITTEN', {'AU_1': {'series': {'ours': 'animus series #1, other #2', 'old': ''}}, 'EB_1': {'series': {'ours': 'animus series #1', 'old': ''}}})
    assert E.series_spelling788([('AU', _it('1', 'Animus Series #1'))], {}) == 1
    assert A.canonical_series('AU', 'The Animus', ['Ann Bee'])[0] == 'Animus'                # was 'Animus Series' from the old index
    assert json.loads((tmp_path / 'ix.json').read_text())['AU']['|animus']['name'] == 'Animus'
    assert A.LAST_WRITTEN['AU_1']['series']['ours'] == 'animus #1, other #2' and A.LAST_WRITTEN['EB_1']['series']['ours'] == 'animus series #1'
    it = _it('1', 'Animus #1, Other #2'); assert A.watch_changes('AU_1', it) is None         # no 'changed outside the script', no re-check at all sources


def test_f818_stale_index_goes_through_the_alias(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'AU': {'Animus Series': 'Animus'}})
    monkeypatch.setattr(A, 'SERIES_INDEX', {'AU': {'|animus': {'name': 'Animus Series', 'names': ['Animus Series'], 'authors': [S.author_key('Ann Bee')]}}})
    assert A.canonical_series('AU', 'The Animus', ['Ann Bee'])[0] == 'Animus'


def test_f818_audibles_old_name_is_the_renamed_series(monkeypatch):
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'AU': {JR: 'Jack Ryan'}})
    assert A.series_seq_conflict([{'name': 'Jack Ryan', 'sequence': '16'}], [{'name': JR, 'sequence': '3'}])      # another volume stays another volume
    assert not A.series_seq_conflict([{'name': 'Jack Ryan', 'sequence': '16'}], [{'name': JR, 'sequence': '16'}])
    # Audible confirms the number under its old name: two books share #16, the right one keeps it
    monkeypatch.setattr(A, 'clash_seq', lambda *a: True); monkeypatch.setattr(A, 'SERIES_FACTS', {})
    out, _ = A.series_cleanup('AU', {'relPath': 'x'}, [{'name': 'Jack Ryan', 'sequence': '16'}], [{'name': JR, 'sequence': '16'}], ['Mark Greaney'], frozenset(), True, 'English')
    assert out == [{'name': 'Jack Ryan', 'sequence': '16'}]


def test_f818_missing_volumes_keep_audibles_list(monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(A, 'SERIES_ALIASES', {'AU': {JR: 'Jack Ryan'}}); monkeypatch.setattr(A, 'SERIES_ASINS', {JR: {'BCHRON'}, 'Jack Ryan': {'AOTHER'}})
    monkeypatch.setattr(A, 'SERIES_BOOKS', {('AU', 'jack ryan'): [{'name': 'Jack Ryan', 'lang': 'English', 'num': '1', 'title': 'Patriot Games', 'asin': 'B1'}]})
    monkeypatch.setattr(A, 'SERIES_MEMBERS_FILE', str(tmp_path / 'm.json')); monkeypatch.setattr(A, 'REPORT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path))
    monkeypatch.setattr(A, 'LISTING_FAILED', set()); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', []); monkeypatch.setattr(A, 'BOOK_LANGUAGES', [])
    monkeypatch.setattr(A, 'prefetch_series_relationships', lambda *a: None)
    monkeypatch.setattr(A, 'series_members_full', lambda h, sa, c: asked.append(sa) or [{'asin': 'B1', 'title': 'Patriot Games', 'num': '1'}])
    A.missing_in_series_task(); assert asked and set(asked) == {'BCHRON'}


def test_f818_both_orders_on_one_book_stay():
    row = lambda sn, it: (sn, sn, 'AU', it, it['media']['metadata'], False)
    E_l = E.lib_series_names732; E.lib_series_names732 = lambda l: None
    try:
        b = _it('1', 'Saga X #1, Saga X (chronological order) #4')
        assert E.order_clash818([row('Saga X', b), row('Saga X (chronological order)', b)])                        # number 1 or 4 would be lost
        a, c = _it('1', 'Saga X #1.0', title='One'), _it('2', 'Saga X (chronological order) #1', title='Two')
        assert E.order_clash818([row('Saga X', a), row('Saga X (chronological order)', c)])                        # '1.0' = '1'
    finally: E.lib_series_names732 = E_l


def test_f818_undo_stays_undone(monkeypatch, tmp_path):
    objs = {'a': ('AU', 'Animus Series')}; calls = _setup(monkeypatch, tmp_path, objs); _files(monkeypatch, tmp_path)
    assert E.series_spelling788([('AU', _it('1', 'Animus Series #1'))], {}) == 1
    (tmp_path / 'series_aliases.json').write_text(json.dumps(A.SERIES_ALIASES)); monkeypatch.setattr(U, 'LAST_WRITTEN_FILE', str(tmp_path / 'lw.json'))
    U.keep_name818({'lib': 'AU', 'old': 'Animus Series', 'new': 'Animus'}); objs['a'] = ('AU', 'Animus Series')
    assert 'Animus Series' not in json.loads((tmp_path / 'series_aliases.json').read_text())['AU']
    assert E.series_spelling788([('AU', _it('1', 'Animus Series #1'))], {}) == 0 and len(calls) == 1


def test_f818_labels_of_the_old_name():
    hp, jr = [{'name': 'Hercule Poirot', 'sequence': '17'}], [{'name': 'Jack Ryan', 'sequence': '16'}]
    assert E.sub_series761('A Hercule Poirot Mystery', hp) and E.sub_series761('A Hercule Poirot Mystery, Book 17', hp)
    assert S.own_title810('Death on the Nile: A Hercule Poirot Mystery', hp) == 'Death on the Nile'
    assert S.clean_series_label_subtitle(f'{JR}, Book 16', jr) == '' and S.label_sub810('A Jack Ryan Novel, Book 16', jr)
    assert S.clean_series_label_subtitle('A Murder Mystery (chronological order)', jr) != ''


def test_f814_other_settings(monkeypatch):
    due = A.backup_due814
    for h, night, day in ((1, 1, 1), (6, 6, 6), (24, 12, 36), (48, 36, 60)):
        monkeypatch.setattr(A, 'ABS_BACKUP_HOURS', float(h))
        assert due(night, 3) and not due(night - .1, 3) and due(day, 12) and not due(day - .1, 12)


def test_f817_yesterdays_window(monkeypatch, tmp_path):
    mid = 86400 * int(time.time() // 86400)
    class R:
        status_code = 200; text = ''; headers = {'X-Ratelimit-Daily-Remaining': '30', 'X-Ratelimit-Daily-Reset': str(mid)}
        def json(s): return {'data': {'ok': 1}}
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'HC_USAGE_FILE', str(tmp_path / 'u.json')); monkeypatch.setattr(A, 'HC_DAILY_LIMIT', 5000)
    monkeypatch.setattr(A, 'throttle', lambda *a, **k: None); monkeypatch.setitem(A.MIN_INTERVAL, 'hardcover', 0); monkeypatch.setattr(A.requests, 'post', lambda *a, **k: R())
    monkeypatch.setattr(A, 'HC_USAGE', {'day': '', 'requests': 0}); monkeypatch.setattr(A, 'HC_STATE', {'disabled': None, 'requests': 0, 'daily_left': None, 'cooldowns': 0})
    A.hc_query('q'); assert A.hc_usage_today() == 1                                          # the window that ended at 00:00
    R.headers = dict(R.headers, **{'X-Ratelimit-Daily-Reset': str(mid + 86400)}); A.hc_query('q'); assert A.hc_usage_today() == 4970


def test_f815_stale_owner_is_replaced(monkeypatch):
    monkeypatch.setattr(Y, 'CACHE', {'A': {'sig': 'new | x', 'wd': [], 'wd_ts': 1}, 'B': {'sig': 't | x', 'wd': [], 'wd_ts': 1}}); monkeypatch.setattr(Y, '_SIG815', {'t | x': 'A'})
    assert Y.shared815('t | x', 'C') is None and 't | x' not in Y._SIG815                    # A has another title now; the next answer registers itself


def test_f816_bare_volume_number():
    w = {'lb': ['mushoku tensei', 'mushoku tensei jobless reincarnation']}
    assert Y.foreign816('mushoku tensei 6', w) and not Y.foreign816('mushoku tensei', w)
    assert not Y.foreign816('fahrenheit 451', {'lb': ['fahrenheit 451']}) and not Y.foreign816('mushoku tensei 1', w)


PL = 'Die Reise durch das alte Land war lang und die Kinder wussten nicht, ob sie ihre Mutter je wieder sehen würden. ' * 4


def test_f820_plot_and_abbreviations(monkeypatch):
    f = E.audio_sentences820
    assert f('<p>Rufus Beck liest Band 3 von Harry Potter. ' + PL + '</p>', 'German')
    assert f('<p>' + PL + 'Anna liest Das Tagebuch der Anne Frank und erkennt sich darin wieder.</p>', 'German') == ''    # plot
    assert f('<p>Dr. Smith liest Band 3. ' + PL + '</p>', 'German') == ''                                                  # 'Dr.' stayed behind
    en = 'The long journey through the old country was hard and the children did not know whether they would see their mother again. ' * 4
    assert f('<p>Narrated by Samuel St. John. ' + en + '</p>', 'English') == ''                                            # 'John.' stayed behind
    assert f('<p>Read by Ann Lee. She has won many prizes. ' + en + '</p>', 'English') == ''                               # 'She' without Ann Lee
    assert f("<p>Performed by Shakespeare's company in 1603, the play was a success. " + en + '</p>', 'English') == ''
    assert f('<p>Read by Ann Lee. ' + en + '</p>', 'English') == '<p>' + en.strip() + '</p>' or f('<p>Read by Ann Lee. ' + en + '</p>', 'English') == '<p>' + en + '</p>'
