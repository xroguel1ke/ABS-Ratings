import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abs_ratings as A, ebook_meta as E
E.A = A
PLOT = 'A young mage leaves her village and finds an old tower full of secrets. Every night the walls move, and the people who built them are not as dead as the stories say. She has seven days to learn their language before the gates close.'


def _p(text, narr='Travis Baldree'): return {'asin': 'B0', 'title': 'The Tower', 'authors': [{'name': 'Ann Author'}], 'narrators': [{'name': narr}], 'publisher_summary': text}


def test_text_without_the_recording():
    t = E.audible_text829([_p(f'<p>{PLOT}</p><p>Narrated by Travis Baldree, winner of the Audie Award.</p>')], 'English')
    assert 'old tower' in t and 'Baldree' not in t and 'Audie' not in t
    assert E.audible_text829([_p('')], 'English') == '' and E.audible_text829([], 'English') == '' and E._NARR755['rx'] is None
    assert E.audible_text829([_p(''), _p(f'<p>{PLOT}</p>')], 'English')


def test_step(monkeypatch):
    it = lambda i, d='': ('L', {'id': i, 'media': {'metadata': {'title': i, 'authorName': 'Ann Author', 'language': 'English', 'description': d}}})
    ok_ = {'t': 1, 'sv': E.SERIES_VERSION732, 'iv': E.ISBN_VERSION755}; state = {'tower': dict(ok_), 'full': dict(ok_), 'locked': dict(ok_), 'new': {'t': 1}, 'out': dict(ok_)}
    al = [it('tower'), it('full', f'<p>{PLOT}</p>'), it('locked'), it('new'), it('out')]; asked, wrote = [], []
    monkeypatch.setattr(E, 'audible_books829', lambda t, *a: asked.append(t) or ([_p(f'<p>{PLOT}</p>')], t != 'out')); monkeypatch.setattr(A, 'DRY_RUN', False)
    monkeypatch.setattr(E, 'full', lambda i: {'media': {'tags': ['lock_description'] if i == 'locked' else [], 'metadata': {'title': i, 'description': ''}}})
    monkeypatch.setattr(A, 'abs_update', lambda i, k, t, up, *a, **kw: wrote.append((i, up)) or True); monkeypatch.setattr(E, '_EB_TEXT792', {})
    st = {}; E.text_audible829(al, state, set(), False, st)
    assert asked == ['tower', 'locked', 'out'] and [w[0] for w in wrote] == ['tower'] and 'old tower' in wrote[0][1]['description'] and st == {'text829': 1}
    assert state['tower']['at'] and state['locked']['at'] and 'at' not in state['out']  # an outage is asked again
    E.text_audible829(al[:3], state, set(), False, {}); assert len(asked) == 3
    b = ('L', {'id': 'b', 'media': {'metadata': dict(al[0][1]['media']['metadata'], title='castle', description='')}}); state['b'] = dict(ok_)
    monkeypatch.setattr(E, '_EB_INFO792', {'L_tower': 'tower'}); E.text_audible829([b], state, set(), False, {}); assert len(wrote) == 1  # the text of another volume
