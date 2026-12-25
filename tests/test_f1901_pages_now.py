"""F1901: CREDIT_PAGES_NOW = the first pages of the stock are read by day, in one run started on purpose."""
import io, json, time, zipfile

import pytest
import abs_ratings as A, ebook_content, ebook_meta as E, first_credits as FC


def setup(monkeypatch, n=0, night=False, waits=False):
    monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(ebook_content, 'night', lambda: night); monkeypatch.setattr(A, 'CREDIT_PAGES_NOW', n); monkeypatch.setattr(E, '_PAGES1901', {'t': 0, 'bad': 0, 'n': 0, 'last': (None, b''), 'dry': True, 'kept': 0}); monkeypatch.setattr(E, '_book_waits1901', lambda: waits)


def test_without_the_setting_nothing_changes(monkeypatch):
    setup(monkeypatch); assert E.pages_now1901() == 0 and not E.night1190()
    setup(monkeypatch, night=True); assert E.pages_now1901() == 0 and E.night1190()


def test_by_day_with_the_setting_until_time_or_a_new_book(monkeypatch):
    setup(monkeypatch, 3000); assert E.pages_now1901() == 3000 and E.night1190()
    E._PAGES1901['t'] = time.time() - E.PAGES_SEC1901 - 1; assert E.pages_now1901() == 0 and not E.night1190()
    setup(monkeypatch, 3000, waits=True); assert E.pages_now1901() == 0 and not E.night1190()


def test_only_a_full_run_started_on_purpose(monkeypatch):
    from test_behaviour_r134 import _runner_env
    f = lambda rs, kind='full', **k: _runner_env(monkeypatch, 14, kind, run_settings=rs, **{'only': (), **k})
    assert f({'CREDIT_PAGES_NOW': 3000}, pending_key='x')['CREDIT_PAGES_NOW'] == '3000'
    for rs in ({'CREDIT_PAGES_NOW': 0}, {'CREDIT_PAGES_NOW': 'x'}, {}, None): assert 'CREDIT_PAGES_NOW' not in f(rs)
    assert all('CREDIT_PAGES_NOW' not in f({'CREDIT_PAGES_NOW': 9}, **k) for k in ({'trigger': 'schedule'}, {'trigger': 'quick'}, {'only': ('a',)}))


def test_a_new_book_is_noticed(monkeypatch):
    new = [0]; at = E._book_waits1901.__defaults__[0]; monkeypatch.setattr(E, 'A', A); monkeypatch.setattr(A, 'LIBRARY_IDS', ['l']); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', [])
    R = type('R', (), {'json': lambda self: {'results': [{'addedAt': new[0]}]}}); monkeypatch.setattr(A, 'abs_session', type('X', (), {'get': staticmethod(lambda u, **k: R())}))
    at[:] = [0, False]; assert not E._book_waits1901()
    new[0] = (A.PROC_START + 60) * 1000; at[0] = 0; assert E._book_waits1901(); at[:] = [0, False]


def epub(title, author):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    z.writestr('c.opf', f'<package><metadata><dc:title>{title}</dc:title><dc:creator>{author}</dc:creator></metadata><manifest><item id="a" href="a.xhtml"/></manifest><spine><itemref idref="a"/></spine></package>')
    z.writestr('a.xhtml', f'<html><body><p>{title}</p><p>{author}</p></body></html>'); z.close(); return b.getvalue()


@pytest.fixture
def stock(monkeypatch, tmp_path):
    """run(n files allowed) reads a stock of 30 e-books by day; X.got: the files ABS was asked for, X.bad: those it does not give."""
    class X: got, bad, hook = [], set(), staticmethod(lambda i: None)
    X.got, X.bad, X.tmp = [], set(), tmp_path; monkeypatch.setattr(E, 'A', A); its = {str(i): {'id': str(i), 'path': f'/data/books/ebooks/Ann Bee/T{i} Story', 'size': 1, 'mtimeMs': 2, 'addedAt': 0, 'media': {'tags': [], 'metadata': {'title': f'T{i} Story', 'authorName': 'Ann Bee', 'seriesName': ''}}} for i in range(30)}
    for n, v in {'DRY_RUN': False, 'SCRIPT_DIR': str(tmp_path), 'CO_AUTHORS889': {}, 'SIDE_CREDIT868': {}, 'LIB_SERIES_NAMES': {'e': set()}, 'LIBRARY_IDS': ['a'], 'MANUAL_FIELDS': {}, 'USER_DROPS': {}, 'OVERRIDES': {}, 'HC_CACHE': {}, '_JOURNAL_LAST': {'_': True}, '_UNDONE_VAL': {}, 'SOURCE_STATE': {}, 'ROLE_NAMES': set()}.items(): monkeypatch.setattr(A, n, v)
    for n, v in {'_AUDIO_BY750': {}, '_CTX759': {}, '_OPF871': {'d': None, 'new': 0, 'changed': False}}.items(): monkeypatch.setattr(E, n, v)
    class S:
        def get(self, u, **k):
            i = u.split('/')[-2]; X.got.append(i); X.hook(i); return type('R', (), {'status_code': 500 if i in X.bad else 200, 'content': b'' if i in X.bad else epub(f'T{i} Story', 'Ann Bee')})()
    monkeypatch.setattr(A, 'abs_session', S())
    def run(n=0, **k): setup(monkeypatch, n, **k); E.co_pass889([('e', x) for x in its.values()], [], {}, None, False); d = E._OPF871['d'] or {}; E.save_opf871(False); return {i for i, e in d.items() if any(x.endswith('|1820') for x in e.get('tp') or {})}
    X.run = staticmethod(run); return X


def test_each_file_is_fetched_once_and_never_again(stock):
    assert stock.run() == set() and not stock.got                                                     # by day without the setting: no file
    assert len(stock.run(3000)) == 30 and len(stock.got) == 30 == len(set(stock.got)); stock.got.clear()   # its record and its pages: one fetch
    assert len(stock.run(3000)) == 30 and not stock.got


def test_so_many_files_and_no_more(stock): assert len(stock.run(27)) == 27


def test_the_time_ends_it(stock):
    stock.hook = lambda i: len(stock.got) == 12 and E._PAGES1901.update(t=1); assert len(stock.run(3000)) == 12 == len(stock.got)


def test_the_time_begins_with_the_step(stock, monkeypatch):
    setup(monkeypatch, 3000); assert E.night1190() and E.passes_due1291() and not E._PAGES1901['t']


def test_a_stopped_run_keeps_what_was_read(stock, monkeypatch):
    def hook(i):
        E._PAGES1901['kept'] = 0
        if len(stock.got) == 20: raise KeyboardInterrupt
    stock.hook = hook
    with pytest.raises(KeyboardInterrupt): stock.run(3000)
    d = json.loads((stock.tmp / E.OPF_FILE871).read_text()); assert sum(any(x.endswith('|1820') for x in e.get('tp') or {}) for e in d.values()) >= 18


def test_one_odd_file_does_not_end_it(stock, monkeypatch):
    more = FC.more1820; monkeypatch.setattr(FC, 'more1820', lambda t, *a: 1 / 0 if t == 'T3 Story' else more(t, *a)); stock.bad = {'5'}
    assert len(stock.run(3000)) == 28; stock.got.clear(); assert len(stock.run(3000)) == 28 and not stock.got        # both again after a day


def test_abs_is_away(stock):
    stock.bad = {str(i) for i in range(30)}; assert stock.run(3000) == set() and len(stock.got) == E.BAD1901
