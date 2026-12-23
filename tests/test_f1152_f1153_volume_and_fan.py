"""F1152: the volume a file names in its chapter headings. F1153: fan translations -> ebook_fan.json / review.json. All books and texts here are made up."""
import json, os, sys, tempfile
os.environ.setdefault('DATA_DIR', tempfile.mkdtemp(prefix='f1152_'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__))
import pytest
import abs_ratings as A, ebook_content as C
from test_f1000_ebook_content import epub, book, w, FILL

SER = 'Legend of the Saltmage'
VOLS = [book(f'v{n}', t, 'Mick Sharrow', [(SER, str(n))]) for n, t in ((4, 'The Harbour Oath'), (13, 'Coalition Navy'), (14, 'Brightsteel'), (15, 'Before the Ebb'))]
LIB = C.Library(VOLS); V14 = VOLS[2]


def judge(b, heads, front=(SER, 'Mick Sharrow'), title='x', **k):
    body = ' '.join(FILL * 25); extra = {f'h{i}.xhtml': f'<h2>{h}</h2><p>{body}</p>' for i, h in enumerate(heads)}
    d = C.read(epub(title, 'Mick Sharrow', front=list(front), html_title='', extra=extra, pages=8, **k)); r, p = C.judge(d, b, LIB), C.judge(C.unpack(C.pack(d)), b, LIB); assert r['v'] == p['v']; return r


def heads(n, k=12): return [f'VOLUME {n}: CHAPTER {i + 1}' for i in range(k)]


def test_the_case_our_volume_in_the_headings():
    r = judge(V14, heads(14)); assert r['v'] == 'right' and 'volume 14' in r['why']
    assert judge(V14, heads(14), front=(SER, 'Coalition Navy', 'Mick Sharrow'))['v'] == 'right'           # a line that is another volume's title
    assert judge(V14, heads(14) + heads(15, 2))['v'] == 'right'                                            # an excerpt of the next one


def test_another_number_alone_is_only_a_doubt(): r = judge(V14, heads(4)); assert r['v'] == 'unclear' and 'volume 4' in r['why'] and 'not 14' in r['why']


def test_parts_of_a_novel_are_no_volume():
    assert C.inside_numbers({'inside': {1.0: 5, 2.0: 5, 3.0: 4}}, V14) == (None, '') and C.inside_numbers({'inside': {14.0: 1}}, V14) == (None, '')


@pytest.mark.parametrize('x,q', [('VOLUME 14: CHAPTER 1', 14), ('Book Six - Prologue', 6), ('Vol. 3, Chapter Two', 3), ('Band 2: Kapitel 5', 2), ('Chapter 14: Volume', None), ('Book of Chapter 3', None), ('Volume 14', None), ('Book One: The Harbour', None)])
def test_heading(x, q): assert C.heading_volume(x) == q


def _beside(line, b=V14): return judge(b, [], front=(line, 'Mick Sharrow'))


def test_book_n_beside_the_name_of_the_series():
    assert _beside(f'{SER} Book Fourteen')['v'] == 'right'
    for x in (f'Previously in {SER} (Book 13)', f'An excerpt from Before the Ebb, Volume 15 in {SER}'): assert 'counts itself' not in _beside(x)['why']


# ---- F1153
FAN = [(['Translator - Baka-Tsuki'], 'fan'), (['Credits', 'Baka-Tsuki'], 'fan'), (['Translated by NanoDesu Translations'], 'fan'), (['This is a fan translation, please support the author', 'Version 1.2 (epub)'], 'phrase'),
       (['Translated by fans for fans'], 'phrase'), (['Translation: owl7', 'ePUB Formatting: heron2000'], 'phrase'), (['Made with EpubPress'], 'web')]


@pytest.mark.parametrize('L,kind', FAN)
def test_signs(L, kind): assert C.fan_sign(L)[0] == kind


def test_record_of_the_file():
    assert C.fan_sign([], '<dc:contributor opf:role="trl">Baka-Tsuki</dc:contributor>')[0] == 'fan' and C.fan_sign([], '<title>EpubPress - Fri May 04 2018</title>')[0] == 'web'
    assert C.fan_sign([], '<dc:description>once a fan translation at Baka-Tsuki</dc:description>') is None


@pytest.mark.parametrize('L', [['Translation by Ann Reader', 'English translation © 2016 by Yen Press, LLC', 'She began at Baka-Tsuki as a translator'], ['Translated by Jan Porter', 'J-Novel Club'], ['Translation: Jan Porter', 'Published by Seven Seas'],
                               ['He was a fan of translation theory and of the sea'], ['Translated from the Korean by M. Kang'], ['The spell was a poor translation, said the fans.']])
def test_official_and_ordinary_texts(L): assert C.fan_sign(L) is None


def _fan(w, page, **md):
    w.its['new']['media']['metadata'].update(md); w.abs.files['new'] = epub('The Glass Harbour', 'Ada Quill', extra={'z.xhtml': f'<p>{page}</p>'}).read(); w.go(new_only=True); return w.json(C.FAN_FILE)


def test_run_lists_it_for_the_chain(w):
    o = _fan(w, 'Translator - Baka-Tsuki')['L_new']; assert o['kind'] == 'ebook_fan_edition' and o['media'] == 'ebook' and 'Baka-Tsuki' in o['reason'] and o['path'].endswith('The Glass Harbour')
    assert w.json(C.FILE)['books']['L_new']['v'] == 'right' and 'L_new' not in w.json('faults.json')            # the right book, never a wrong one
    w.go(); assert list(w.json(C.FAN_FILE)) == ['L_new']
    w.its['new']['media']['tags'] = ['lock_all']; w.go(); assert not w.json(C.FAN_FILE); w.its['new']['media']['tags'] = []; w.go(); assert w.json(C.FAN_FILE)
    w.abs.files['new'] = epub('The Glass Harbour', 'Ada Quill').read(); w.its['new'].update(size=2000); w.go(); assert w.read() == ['new'] and not w.json(C.FAN_FILE)


def test_run_web_pages_count_only_for_light_novels(w): assert not _fan(w, 'Made with EpubPress') and not w.json(C.FAN_FILE)
def test_run_web_pages_of_a_light_novel(w): assert 'web pages' in _fan(w, 'Made with EpubPress', publisher='Yen On')['L_new']['reason']
def test_run_dry(w): w.mp.setattr(A, 'DRY_RUN', True); w.abs.files['new'] = epub('The Glass Harbour', 'Ada Quill', extra={'z.xhtml': '<p>Translator - Baka-Tsuki</p>'}).read(); w.go(dry=True); assert not w.json(C.FAN_FILE)


def test_seed_of_a_book_judged_before_stays_until_the_file_changes(w):
    w.go(new_only=True); s = w.json(C.FILE); e = s['books']['L_new']; e.pop('fv', None); A.rw_json(str(w.tmp / C.FILE), s)
    seed = {'L_new': {'kind': 'ebook_fan_edition', 'media': 'ebook', 'title': 'The Glass Harbour', 'reason': 'r', 'p': [e['p'][0], 1]}}
    A.rw_json(str(w.tmp / C.FAN_FILE), seed); w.go(); assert w.json(C.FAN_FILE) == seed
    A.rw_json(str(w.tmp / C.FAN_FILE), {'L_new': dict(seed['L_new'], p=[5, 1])}); w.go(); assert not w.json(C.FAN_FILE)


def test_review_json(monkeypatch, tmp_path):
    for n in ('REVIEW_FILE', 'REDOWNLOAD_FILE', 'EBOOK_FAULTS_FILE', 'REVIEW_EXPORT_FILE', 'REDOWNLOAD_STATUS_FILE'): monkeypatch.setattr(A, n, str(tmp_path / n))
    monkeypatch.setattr(A, 'SCRIPT_DIR', str(tmp_path)); monkeypatch.setattr(A, 'DRY_RUN', False); monkeypatch.setattr(A, 'EBOOK_LIBRARY_IDS', ['E'])
    o = {'item_id': 'n', 'title': 'T', 'authors': ['B'], 'path': '/p', 'media': 'ebook', 'kind': 'ebook_fan_edition', 'since': '2026-12-23 10:00', 'p': [5, 1], 'reason': 'fan translation'}
    json.dump({'E_n': o, 'E_b': o}, open(tmp_path / 'ebook_fan.json', 'w')); json.dump({'E_b': dict(o, kind='ebook_wrong_file')}, open(A.EBOOK_FAULTS_FILE, 'w')); A.export_review()
    out = json.load(open(A.REVIEW_EXPORT_FILE)); assert out['E_n']['kind'] == 'ebook_fan_edition' and out['E_n']['fix'] == 'download' and 'p' not in out['E_n'] and out['E_b']['kind'] == 'ebook_wrong_file'
