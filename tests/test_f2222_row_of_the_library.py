"""F2222: a volume of a dramatized row takes the series name the other libraries carry for the publisher's other volumes, whatever comes first ('Shadow's Son' alone = 'Shadow Saga', the e-books of 2 and 3 = 'Shadow')."""
import itertools, os, sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graphic_audio as G  # noqa: E402
from test_f1970_graphic_audio import w, html_, item  # noqa: E402,F401

JS = ('Jon Sprunk',); T = {1: "Shadow's Son", 2: "Shadow's Lure", 3: "Shadow's Master"}
ser = lambda w, i: [(s['name'], s['sequence']) for s in w.m(i)['series']]
ed = lambda no, s='Shadow', q=None, au=JS[0], t=None: item(f'o{no}', t or T[no], 600, (au,), series=[(s, q or str(no))], meta={'authorName': au, 'seriesName': f'{s} #{q or no}'})


def vol(w, no):
    w.map[:] = [(f's{n}.html', f'Shadow Saga {n}: {t}') for n, t in T.items()]; w.pages[f's{no}.html'] = html_('Shadow Saga', T[no], JS[0], 'Jul 24, 2019', 6 + no, 'Colleen Delany as X, Kimberly Gilbert as Narrator', isbn=f'978164541913{no}')
    w.its[f'v{no}'] = item(f'v{no}', f'{T[no]} [Dramatized Adaptation]', 60 * (6 + no), JS, path=f'Jon Sprunk/Shadow/0{no} - {T[no]} [Dramatized Adaptation] {{Full Cast}}', readers=('Full Cast',), series=[('Shadow', str(no))])


@pytest.mark.parametrize('order', list(itertools.permutations((1, 2, 3))))
def test_any_order_never_another_name(w, order):
    w.other = [ed(2), ed(3)]
    for no in order:
        vol(w, no); w.run(only_new=True); assert all(ser(w, f'v{x}') == [('Shadow', str(x))] for x in order[:order.index(no) + 1])
    w.run(); w.wrote.clear(); w.run(); assert not w.wrote and not any('Shadow Saga' in str(u.get('series')) for _, u in w.wrote)


def test_a_book_named_before_is_healed(w):
    vol(w, 1); w.run(); assert ser(w, 'v1') == [('Shadow Saga', '1')]; w.other = [ed(2)]; w.run(); assert ser(w, 'v1') == [('Shadow', '1')]; w.wrote.clear(); w.run(); assert not w.wrote


@pytest.mark.parametrize('o', [ed(2, au='Somebody Else'), ed(2, q='7'), ed(2, t='Another Title'), ed(2, s='Shadow Saga')], ids=['another author', 'counted otherwise', 'no volume of the publisher', 'the same name'])
def test_what_does_not_name_it(w, o): w.other = [o]; vol(w, 1); w.run(); assert ser(w, 'v1') == [('Shadow Saga', '1')]


def test_two_names_no_vote(w): w.other = [ed(2), ed(3, s='Shadows')]; vol(w, 1); w.run(); assert ser(w, 'v1') == [('Shadow Saga', '1')]


@pytest.mark.parametrize('lang, want', [('German', 'Shadow Saga'), ('English', 'Shadow')])
def test_a_translation_does_not_name_it(w, lang, want): x = ed(2); x['media']['metadata']['language'] = lang; w.other = [x]; vol(w, 1); w.run(); assert ser(w, 'v1') == [(want, '1')]
