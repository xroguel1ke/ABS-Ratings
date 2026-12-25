"""F1664: the tests leave nothing in the program folder (after every release test cover_state.json, review_queue.json, reports/planned_changes_... lay in the repository)."""
import os, subprocess, sys, shutil
import conftest as C
import abs_ratings as A


def test_the_data_folder_is_not_the_program(): assert os.path.realpath(A.SCRIPT_DIR) != os.path.realpath(C.ROOT) and os.environ['DATA_DIR']


def test_what_is_new_or_changed_is_seen(tmp_path):
    (tmp_path / 'reports').mkdir(); (tmp_path / 'a.py').write_text('1'); a = C.program_folder(str(tmp_path)); assert C.left_behind(a, C.program_folder(str(tmp_path))) == []
    (tmp_path / 'cover_state.json').write_text('{}'); (tmp_path / 'reports' / 'x.jsonl').write_text(''); (tmp_path / 'a.py').write_text('22'); assert C.left_behind(a, C.program_folder(str(tmp_path))) == ['a.py', 'cover_state.json', 'reports/x.jsonl']


def test_a_test_file_that_litters_fails(tmp_path):
    """A small program folder of its own with this conftest.py: green, and red as soon as a test writes beside the program."""
    (tmp_path / 'tests').mkdir(); shutil.copy(C.__file__, tmp_path / 'tests' / 'conftest.py'); t = tmp_path / 'tests' / 'test_x.py'; env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}; env.pop('DATA_DIR')
    go = lambda: subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', str(t)], cwd=tmp_path, env=env, capture_output=True, text=True)
    t.write_text("import os\ndef test_a(): open(os.path.join(os.environ['DATA_DIR'], 'cover_state.json'), 'w').close()\n"); assert go().returncode == 0
    t.write_text("def test_a(): open('cover_state.json', 'w').close()\n"); r = go(); assert r.returncode == 1 and 'cover_state.json' in r.stdout
