"""F724 (live import 2026-12-19): 'Night Angel Nemesis' got Hardcover's subtitle 'Kylar Chronicles Bk 1' (Audible: Night Angel,
sequence '1, Kylar Chronicles') - a series label with a volume number is no subtitle."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('DATA_DIR', '/tmp/f724_test'); os.makedirs(os.environ['DATA_DIR'], exist_ok=True)
import abs_ratings as A  # noqa: E402

SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()


def test_labels():
    for s in ['Kylar Chronicles Bk 1', 'Kylar Chronicles, Book 1', 'The Kylar Chronicles Bk. 1', 'Wayward Pines #2', 'Die Chroniken Band 3',
              'Expanse Vol. 2', 'The Stormlight Archive, Book 2.5']:
        assert A.RE_SERNUM724.match(s), s


def test_real_subtitles():
    for s in ['The Perfect Killer Has No Past', 'Or the Necessity of Violence', 'Bones of the Hills', 'A Novel', 'Book One: The Wall',
              'Tales By Masters of Fantasy', 'Volume 1', 'Birth of an Empire', '1984 Revisited', 'Man Out of Time']:
        assert not A.RE_SERNUM724.match(s), s


def test_hc_sub_ok_refuses():
    assert A.hc_sub_ok697('Kylar Chronicles Bk 1', {'series': [{'name': 'Night Angel', 'sequence': '4'}]}, {}, 'English', 'Night Angel Nemesis', ['Brent Weeks']) is None


def test_wiring():
    assert "RE_SERNUM724.match(str(meta.get('subtitle') or '').strip())" in SRC
    assert SRC.index("if RE_SERNUM724.match(str(hs).strip()):") < SRC.index("if hc_sub_weak709(hs):")
