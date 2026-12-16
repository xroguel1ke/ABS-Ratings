"""F703: the description naming this edition a full-cast production marks it full cast; a title-repeating subtitle is never kept."""
import abs_series as S


def test_desc_full_cast():
    assert S.RE_DESC_FULL_CAST703.search('A full-cast audio edition of a perennial favorite')
    assert S.RE_DESC_FULL_CAST703.search('This full cast production brings ...')
    assert not S.RE_DESC_FULL_CAST703.search('The cast was full of surprises; a gripping audio edition')
