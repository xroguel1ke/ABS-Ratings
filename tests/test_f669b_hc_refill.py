"""F669b: the Hardcover subtitle fill never writes back the subtitle the book had at the start of the run (dropped by a rule)."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('CONFIG_DIR', tempfile.mkdtemp())
import abs_ratings as A


def test_fill_skips_the_subtitle_dropped_this_run():
    src = open(A.__file__, encoding='utf-8').read()
    i = src.index("and not sub_repeats667(hs_, meta.get('title') or title, meta.get('series'))")
    blk = src[i:i + 600]
    assert "normalize_title_text(hs_) != normalize_title_text(locals().get('sub_start669_') or '')" in blk
    assert "sub_start669_ = str(meta.get('subtitle') or '')" in src
    assert blk.index('normalize_title_text(hs_) !=') < blk.index("'hardcover_subtitle'")
