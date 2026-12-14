"""F686: a paused rating source is info only (no phone push)."""
import os
def test_source_down_is_normal():
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'abs_ratings.py'), encoding='utf-8').read()
    i = src.index('elif SOURCE_DOWN:'); blk = src[i:i + 600]
    assert '"normal"' in blk and '"alert"' not in blk
