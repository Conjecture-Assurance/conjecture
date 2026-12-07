"""Every capability reads whole: its label and every concern it makes possible.

An unquoted comma inside a flow mapping split each capability's concerns into stray keys,
so every reader saw only the first concern ("State corruption" of three)."""
from conjecture_behaviour_runner.registry import taxonomy


def test_each_capability_has_only_a_label_and_its_concerns():
    for key, cap in taxonomy()["capabilities"].items():
        assert set(cap) <= {"label", "risks", "domain", "status", "family", "definition"}, (key, sorted(cap))
        assert cap["domain"] in {"cognition", "knowledge", "operations", "governance"}, key
        assert cap.get("status", "accepted") in {"accepted", "proposed"}, key
        assert cap["label"] and cap["risks"], key


def test_a_capability_keeps_every_concern_it_names():
    assert taxonomy()["capabilities"]["persistent_task_state"]["risks"] == (
        "State corruption, lost continuity, stale state")


def test_the_ten_original_capabilities_keep_their_keys_and_new_ones_arrive_proposed():
    caps = taxonomy()["capabilities"]
    original = {"persistent_task_state", "conversational_interaction", "modifies_source_code", "executes_external_actions",
                "delegates_to_other_agents", "retrieves_external_knowledge", "runs_asynchronously", "operates_autonomously",
                "uses_computer_interfaces", "operates_across_tenants"}
    assert original <= set(caps) and not any(caps[k].get("status") for k in original)
    assert all(caps[k].get("status") == "proposed" for k in set(caps) - original)


def test_an_application_domain_is_a_context_dimension_not_an_archetype():
    tx = taxonomy()
    domains = set(tx["context_dimensions"]["application_domain"]["values"])
    assert {"robotics", "autonomous_mobility", "industrial_process", "clinical_medical"} <= domains
    assert not domains & set(tx["system_types"])


def test_twelve_archetypes_each_defined_and_each_under_one_lens():
    tx = taxonomy()
    assert len(tx["system_types"]) == 12 and all(t.get("definition") for t in tx["system_types"].values())
    placed = [a for d in tx["archetype_dimensions"].values() for a in d["archetypes"]]
    assert sorted(placed) == sorted(tx["system_types"])
    assert len(tx["classification_rules"]) == 12


def test_the_adaptive_family_is_explicit_and_recursive_improvement_stands_alone():
    caps = taxonomy()["capabilities"]
    adaptive = {k for k, c in caps.items() if c.get("family") == "adaptive"}
    assert adaptive == {"contextual_adaptation", "persistent_learning", "self_evaluation", "self_correction",
                        "self_optimization", "self_modification", "recursive_self_improvement"}
    assert all(caps[k].get("definition") for k in adaptive)
    # A self-evolving agent is not defined by recursive self-improvement.
    assert "recursive_self_improvement" not in taxonomy()["system_types"]["self_evolving"]["defining_capabilities"]


def test_coordination_arrangements_relate_to_archetypes_and_are_not_archetypes():
    tx = taxonomy()
    arr = tx["coordination_arrangements"]
    assert not set(arr) & set(tx["system_types"])
    assert all(set(a["relates_to"]) <= set(tx["system_types"]) for a in arr.values())
