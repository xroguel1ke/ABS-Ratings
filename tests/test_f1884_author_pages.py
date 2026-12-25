"""F1884 - F1887 (2026-12-25, 224 e-books of the 121 people without a biography read: 2 -> 26 found): 'About the author' without a heading, behind a photo credit, in small capitals; several people on one page; a cover flap."""
import os, sys
os.environ['CONFIG_DIR'] = __import__('tempfile').mkdtemp()
os.environ['DATA_DIR'] = __import__('tempfile').mkdtemp()

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_f773_authors import A, E, M  # noqa: E402
from test_f1670_author_sources import epub  # noqa: E402
import author_sources as S  # noqa: E402

M.A, M.E = A, E; S.bind(M)
J = 'Jane Doe is a novelist. She lives in Leeds.'
about = lambda L, o=(), n='Jane Doe', **k: S.about(L, [n], o, **k)


def test_credit_and_second_line_under_the_heading():
    for x in ('© Ann Lens', 'Photo: Ann Lens', '(c) ANN LENS 2019', 'Copyright Ann Lens'): assert about(['ABOUT THE AUTHOR', x, J]) == J
    assert about(['About the Author', '& Illustrator', J, 'Kathleen Roe was raised in Queensland. She lives in Brisbane.']) == J and about(['About the Author', J, '© 2020 Tor Books']) == J
    assert about(['About the Editors', 'RICHARD ROE is the founder of a magazine.', J], ['Richard Roe']) == J


def test_page_without_a_heading_only_where_the_file_calls_it_so():
    assert about([J], headed=True) == J and not about([J]) and not about(['Jane Doe went to the market and smiled.'], headed=True) and not about(['John Roe is a novelist.'], headed=True)
    assert about([J, 'JONATHAN ROE is the author of a dozen books. He wrote the introduction.'], headed=True) == J and about([J, '‘A hectic plot.’', 'Brian Roe'], headed=True) == J
    page = lambda x: f'<p>{x}</p>'
    many = [page('Chapter text about nothing.')] * 30
    assert S.read_about(epub([*many, page(J)], [(30, 'About the Author')]), [['Jane Doe']], []) == {M.key_of('Jane Doe'): J}
    assert S.read_about(epub([*many, '<p>A<small>BOUT</small> <i></i>T<small>HE</small> A<small>UTHOR</small></p>' + page(J)]), [['Jane Doe']], []) == {M.key_of('Jane Doe'): J}
    for f in ('Holm_9780_epub3_ata_r1.xhtml', '02_About_the_Author.xhtml', 'authorbio.xhtml'): assert S.RE_FILE.search(f)
    for f in ('data_1.xhtml', 'strata.xhtml', 'whatabout.xhtml', 'about_the_publisher.xhtml'): assert not S.RE_FILE.search(f)


def test_anthology_with_many_people():
    crowd = [f'Person Number{chr(97 + i % 26)} is the author of a great many books, and this sentence makes the paragraph as long as they are in such books, year after year.' for i in range(60)]
    assert about(['ABOUT THE AUTHORS', *crowd, 'JANE DOE is the author of forty books.', *crowd], ['Brian Roe']) == 'JANE DOE is the author of forty books.'


def test_several_people_in_one_paragraph():
    p = 'The Roes, a wife-and-husband team, cowrote Soonish. Dr. Jane Roe is a biologist at Rice University. Her research has been featured in Nature. Zach Roe makes a comic. The Roes live on a farm.'
    assert about(['About the Author', p], ['Zach Roe'], 'Jane Roe') == 'Dr. Jane Roe is a biologist at Rice University. Her research has been featured in Nature.' and about(['About the Author', p], ['Jane Roe'], 'Zach Roe') == 'Zach Roe makes a comic.'
    both = 'STEVEN DOE and GREGORY WHITE ROE graduated from Harvard Law School in 1977. Mr. Doe, who has written for periodicals, studied art history. Mr. Roe studied medieval music.'
    assert about(['ABOUT THE AUTHORS', both], ['Steven Doe'], 'Gregory White Roe') == both == about(['ABOUT THE AUTHORS', both], ['Gregory White Roe'], 'Steven Doe')
    alias = 'Christopher Roe, also known as Maxlex, is the author of the Phantasm series.'; assert about(['About the Author', alias], ['Christopher Roe'], 'Maxlex') == alias and not about(['About the Author', 'Christopher Roe is the author of the Phantasm series.'], ['Christopher Roe'], 'Maxlex')
    assert about(['About the Author', 'Andrew Roe was once a game designer.'], ['Andrew Roe'], 'Mallory Doe') == ''
    assert about(['About the Authors', 'Jane Doe', 'I am invincible, and I write books in Leeds.', 'John Roe', 'I am his.'], ['John Roe']).startswith('I am invincible')
    assert about(['About the Author', 'Abraham (Avi) Roe is a professor at Harvard University.'], n='Avi Roe')


def test_cover_flap():
    f = 'Ryo Doe is an award-winning novelist as well as a game designer of repute and a member of the Group SNE collective.'
    assert S.flap(['Volume 1', f'Author {f}'], ['Ryo Doe']) == f and S.flap([f], ['Ryo Doe']) == f
    assert not S.flap([f, '© 2014 Kodansha'], ['Ryo Doe']) and not S.flap([f] + ['x' * 3000], ['Ryo Doe']) and not S.flap(['Ryo Doe is a boy who fell into another world and now has to fight the king of the demons with nothing but a wooden spoon.'], ['Ryo Doe']) and not S.flap([f'“{f}”'], ['Ryo Doe'])
    assert S.read_about(epub([f'<p>{f}</p>', '<p>x</p>', f'<p>About the Author</p><p>{f} He lives in Leeds.</p>']), [['Ryo Doe']], [])[M.key_of('Ryo Doe')].endswith('Leeds.')   # the page with a heading goes first


@pytest.mark.parametrize('why, asks', [('the author ID in ABS is not confirmed by a book', True), ('the proven records have no photo', False)])
def test_a_page_as_witness_for_a_photo(monkeypatch, why, asks):
    got = []; monkeypatch.setattr(S, 'ebooks', lambda people, *a: got.extend(people) or 0); monkeypatch.setattr(S.YS, 'ENABLED', False); monkeypatch.setattr(M, 'plan_person', lambda *a: plan)
    plan = {'bio': '', 'image': '', 'why_image': why, 'why_bio': '', 'bio_src': '', 'image_src': '', 'asin': '', 'wrong': {}}
    p = {'names': ['Jane Doe'], 'books': [], 'hc': [], 'objs': [{'a': {'id': 'a1', 'name': 'Jane Doe', 'description': 'x', 'imagePath': None}, 'hc': []}]}
    M.more_sources([(p, plan)], {'a1'}, {}, {'eb': {}}, {}, __import__('collections').Counter(), True); assert bool(got) == asks


# ----------------------------------------------------------------------------------------------------------- second review
def test_review_somebody_else_on_the_page():
    other = 'John Roe is the author of the Fox series, written with Jane Doe. He lives in York.'
    assert not about(['About the Author', other]) and not about([other], headed=True) and not about(['About the Authors', other]) and not about(['About the Authors', other], ['Ann Poe'])   # advertised at the end of the book, the foreword's writer
    assert about(['About the Author', J, 'Jeff Kirk (editor/consultant) served as a Green Beret.']) == J == about(['About the Author', J, 'BEN MCROE is an illustrator whose work has appeared elsewhere.'])
    for t in ('Miles Roe writes as Jane Doe and lives in York.', 'Miles Roe is a writer, better known as Jane Doe.', 'Wall Street Journal bestselling author Jane Doe is a novelist.'): assert about(['About the Author', t]) == t
    two = ['About the Author', J, 'Mrs. Doe has a grown daughter.', 'The Good Guys is a series she writes.']; assert about(two) == '\n'.join(two[1:])


def test_review_the_other_author_by_his_first_name():
    p = 'Jane Doe is a biologist at Rice University. Her work is known. Zach makes a comic about cats.'
    assert about(['About the Authors', f'The team wrote Soonish. {p}'], ['Zach Roe']) == 'Jane Doe is a biologist at Rice University. Her work is known.'
    assert about(['About the Authors', J, 'Zach makes a comic about cats.'], ['Zach Roe']) == J and about(['About the Authors', J, 'Doe has two cats.'], ['Todd Doe']).endswith('cats.')


def test_review_imprint_and_praise():
    imprint = 'Copyright © 2020 by the publisher. All rights reserved. No part of this publication may be reproduced, stored or transmitted in any form without the written permission of the publisher, except for short quotations in a review of the book.' + ' x' * 20
    assert about(['About the Authors', J, imprint], ['John Roe']) == J
    long = 'Jane Doe is a novelist from Leeds who has written the script of The Phantom Menace© and many other films, books and plays for children; her first novel was first published in 1999, and the others followed it year after year without a pause until today, in Leeds.'
    assert about(['About the Authors', long], ['John Roe']) == long
    for L in (['Jane Doe has written a masterpiece about a professor and his many lost children, and nobody will ever forget it. —Ann Poe, bestselling author of Foxes'], ['Jane Doe is a novelist of rare gifts, and this is by far the best of her books, a story that nobody will ever forget again.', '—The Leeds Times'], ['Jane Doe is a novelist of rare gifts, and this is by far the best of her books, a story that nobody will ever forget again.', 'The New York Times Book Review']):
        assert not S.flap(L, ['Jane Doe']), L
