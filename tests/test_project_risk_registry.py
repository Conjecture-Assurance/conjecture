"""A project may adopt its own risk register, kept in its repository: ``risk_registries`` names a
folder (a path, with a slash) beside the installed names. Two adopted registries may not share a
risk id, because a check names a risk by id alone."""
from conjecture_behaviour_runner.registry import load_project

REG = ("registry: own\ntitle: Our risks\nkind: risk_registry\nrisks:\n"
       "  - {id: OWN-01, name: Our first risk, category: Ours, level: High}\n")


def _project(tmp_path, registries, risk_id="OWN-01"):
    d = tmp_path / ".conjecture" / "risks" / "own"
    d.mkdir(parents=True)
    (d / "risks.yaml").write_text(REG.replace("OWN-01", risk_id))
    (tmp_path / "conjecture.yaml").write_text(
        f"project: demo\nsystem: demo\nrisk_registries: {registries}\n"
        "checks:\n  - {id: a, name: A, lens: security, test: [tests/test_a.py], risks: [OWN-01]}\n")
    return load_project(tmp_path / "conjecture.yaml")


def test_a_project_folder_is_read_as_a_registry(tmp_path):
    proj = _project(tmp_path, "[.conjecture/risks/own]")
    assert not [p for p in proj.problems if "risk" in p], proj.problems
    from conjecture_behaviour_runner.assessment import project_risks
    regs, risks, _ = project_risks(proj.risk_registries, proj.root)
    assert regs[0]["title"] == "Our risks" and [r["id"] for r in risks] == ["OWN-01"]


def test_a_folder_outside_the_project_or_without_risks_is_a_problem(tmp_path):
    proj = _project(tmp_path, "[../elsewhere, .conjecture/risks/none]")
    assert sum("no risks.yaml" in p for p in proj.problems) == 2, proj.problems


def test_an_id_in_two_adopted_registries_is_a_problem(tmp_path):
    from conjecture_behaviour_runner.assessment import load_risk_registry
    shared = load_risk_registry("agentic_ai")["risks"][0]["id"]
    proj = _project(tmp_path, "[agentic_ai, .conjecture/risks/own]", risk_id=shared)
    assert any(f"risk {shared} is in both" in p for p in proj.problems), proj.problems
