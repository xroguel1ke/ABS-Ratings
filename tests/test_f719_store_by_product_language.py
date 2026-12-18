import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import abs_ratings as A


def _run(monkeypatch, lang_arg, answers):
    monkeypatch.setattr(A, 'USE_AUDIBLE_API', True)
    monkeypatch.setattr(A, 'get_audible_api', lambda asin, d: answers.get(d, 'missing'))
    monkeypatch.setattr(A, 'index_summary', lambda r: None)
    return A.get_audible_data('3844922164', lang_arg)


def _p(count, lang):
    return {'count': count, 'overall': '4.7', 'meta_raw': {'language': lang}}


def test_german_product_takes_de_numbers(monkeypatch):
    r = _run(monkeypatch, None, {'www.audible.com': _p(18, 'german'), 'www.audible.de': _p(2400, 'german')})
    assert r['count'] == 2400


def test_english_product_stays_on_com(monkeypatch):
    r = _run(monkeypatch, None, {'www.audible.com': _p(900, 'english'), 'www.audible.de': _p(40, 'english')})
    assert r['count'] == 900


def test_german_product_only_on_com(monkeypatch):
    r = _run(monkeypatch, None, {'www.audible.com': _p(18, 'german')})
    assert r['count'] == 18
