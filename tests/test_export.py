import os
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from vo_conformance.export import build

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "export"
IDENTITY = dict.fromkeys(["GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"], "test")


def commit(repo, when):
    env = {**os.environ, **IDENTITY, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-qm", when], cwd=repo, env=env, check=True)


@pytest.fixture
def repo(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    commit(tmp_path, "2026-12-20T08:12:03+02:00")
    with (tmp_path / "README.md").open("a") as f:
        f.write("\n")
    commit(tmp_path, "2026-12-20T09:00:00Z")
    return tmp_path


def test_build_matches_expected(repo):
    assert build(repo, date(2026, 12, 20)).encode() == (FIXTURES / "vo_conformance.json").read_bytes()


def test_build_without_results_raises(repo):
    with pytest.raises(ValueError) as e:
        build(repo, date(2026, 11, 19))
    assert str(e.value) == "vo_conformance.json: no results since 2026-10-21"


def test_build_without_description_raises(repo):
    (repo / "README.md").write_text("Behaviour `async_jobs`: x\n")
    with pytest.raises(ValueError) as e:
        build(repo, date(2026, 12, 20))
    assert str(e.value) == "vo_conformance.json: no description for error_documents"
