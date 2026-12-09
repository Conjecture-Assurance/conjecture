"""One evaluator for every posture; the standing posture is anchored to the accepted baseline
(docs/console-assurance-lifecycle.md §3). Once the project file changes, the accepted declaration is
read back from Git at the revision the baseline recorded, so unaccepted changes are not counted."""
import subprocess

from conjecture_behaviour_runner import campaigns as cp
from conjecture_behaviour_runner import evaluation as ev
from conjecture_behaviour_runner.registry import load_project
from conjecture_behaviour_runner.registry_api import registry

TWO = "project: evdemo\nsystem: evdemo\nchecks: [{id: ck_a, lens: security, test: tests/test_a.py}, {id: ck_b, lens: safety, test: tests/test_b.py}]\n"
ONE = "project: evdemo\nsystem: evdemo\nchecks: [{id: ck_a, lens: security, test: tests/test_a.py}]\n"


def _assess(p):
    return {"policy": dict(p.assessment), "checks": [{"id": c["id"], "lens": "security", "state": "not_run"} for c in p.checks]}


def _git(root, *a):
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *a],
                   check=True, capture_output=True)


def _repo(tmp_path, text=TWO, commit=True):
    root = tmp_path / "r"
    root.mkdir()
    # One installation database serves the session: each test's project has its own name.
    name = "ev" + tmp_path.name[-20:].replace("_", "").lower()
    (root / "conjecture.yaml").write_text(text.replace("evdemo", name))
    _git(root, "init", "-q")
    if commit:
        _git(root, "add", ".")
        _git(root, "commit", "-qm", "declare")
    f = root / "conjecture.yaml"
    return f, load_project(f)


def _standing(f):
    return ev.standing(f, load_project(f), _assess, lambda x: registry(x or str(f)), load_project)


def test_without_an_accepted_baseline_the_standing_posture_is_provisional(tmp_path):
    f, _ = _repo(tmp_path)
    s = _standing(f)
    assert s["context"]["basis"] == "provisional" and "No baseline" in s["context"]["reason"]
    assert s["context"]["target_revision"] and s["checks"] == 2


def test_the_standing_posture_reads_the_accepted_declaration_back_from_git_once_the_file_changes(tmp_path):
    f, proj = _repo(tmp_path)
    acc = cp.accept_baseline(f, proj, "A. Owner")["baseline"]
    rev = subprocess.run(["git", "-C", str(f.parent), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert acc["config_revision"] == rev and "revision_note" not in acc
    s = _standing(f)
    assert s["context"]["basis"] == "accepted" and s["context"]["baseline_version"] == 1 and s["checks"] == 2
    f.write_text(ONE.replace("evdemo", proj.project))  # an unaccepted change: one check dropped
    s = _standing(f)
    assert s["context"]["basis"] == "accepted_revision" and s["context"]["declaration_changed"]
    assert s["checks"] == 2, "the accepted declaration is evaluated, not the unaccepted change"
    assert "Baseline v1" in s["context"]["reason"] and s["context"]["config_revision"] == rev
    # The software revision being assured is named apart from the accepted configuration revision.
    assert s["context"]["target_revision"] == rev
    _git(f.parent, "commit", "-qam", "unrelated software change")
    assert _standing(f)["context"]["target_revision"] != rev and _standing(f)["checks"] == 2


def test_a_baseline_accepted_from_uncommitted_files_says_it_cannot_be_read_back(tmp_path):
    f, proj = _repo(tmp_path, commit=False)
    acc = cp.accept_baseline(f, proj, "A. Owner")["baseline"]
    assert acc["config_revision"] is None and "cannot be read back" in acc["revision_note"]
    f.write_text(ONE.replace("evdemo", proj.project))
    s = _standing(f)
    assert s["context"]["basis"] == "provisional" and "names no committed revision" in s["context"]["reason"]
    assert s["checks"] == 1, "provisional is the current declaration, and says so"


def test_a_campaign_starts_from_a_copy_of_the_project_policy(tmp_path):
    f, _ = _repo(tmp_path)
    c = cp.create(f, {"name": "Release"}, standing={"max_evidence_age_days": 3, "unknown": 1})["campaign"]
    assert c["policy"] == {"rigor": "standard", "max_evidence_age_days": 3}
    assert cp.create(f, {"name": "Own", "policy": {"rigor": "strict"}}, standing={"max_evidence_age_days": 3})["campaign"]["policy"] == {"rigor": "strict"}


def test_declared_paths_names_every_file_the_project_file_points_at():
    doc = {"registries": [{"path": "a.yaml"}], "programs": {"path": "p.yaml"}, "engineering_context": [{"path": "AGENTS.md"}],
           "x": {"y": [{"path": "/abs"}, {"path": "https://h/x"}]}}
    assert cp.declared_paths(doc) == ["AGENTS.md", "a.yaml", "p.yaml"]
