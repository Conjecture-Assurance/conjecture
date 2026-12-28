"""The console in a real browser: sign in, every view, the review inbox.

These are the baseline for the front-end migration (docs/adr/0001-console-frontend-architecture.md):
written against the console before it moved out of Python, they must pass unchanged after.
They run when Playwright and its Chromium are installed (``pip install -e .[browser]`` then
``playwright install chromium``) and are skipped otherwise.

``CONJECTURE_UI_SNAPSHOT_OUT=<file>`` also writes each view's visible text and console errors, so
two versions of the console can be compared view by view.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "gate"


@pytest.fixture()
def console(tmp_path, monkeypatch):
    from conjecture_behaviour_runner.ui_server import _make_handler

    repo = tmp_path / "repo"
    shutil.copytree(EXAMPLE, repo)
    monkeypatch.setenv("CONJECTURE_PROJECT", str(repo / "conjecture.yaml"))
    monkeypatch.setenv("CONJECTURE_STATE_DIR", str(tmp_path / "state"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler())
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}", repo
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.fixture()
def page():
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # noqa: BLE001
            pytest.skip(f"no Chromium for Playwright ({type(exc).__name__}): playwright install chromium")
        pg = browser.new_page()
        pg.errors, pg.console_errors = [], []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.on("console", lambda m: pg.console_errors.append(m.text) if m.type == "error" else None)
        yield pg
        browser.close()


def _sign_in(page, base):
    page.goto(base + "/")
    assert page.url.endswith("/login")
    page.fill("#u", "admin")
    page.fill("#p", "admin")
    page.click("button[type=submit]")
    page.wait_for_url(base + "/")
    page.wait_for_load_state("networkidle")


def _views(page) -> list[str]:
    assurance = page.evaluate("window.ASSURANCE_VIEWS")
    legacy = page.eval_on_selector_all("section.app-view[data-view]", "els => els.map(e => e.dataset.view)")
    return list(dict.fromkeys([*assurance, *legacy]))


def _shown(page) -> list[str]:
    return page.eval_on_selector_all(
        "[data-view]", "els => els.filter(e => e.offsetParent !== null && e.matches('section, .app-view'))"
                       ".map(e => e.dataset.view)")


def _settled_text(page, quiet_ms: int = 300, limit_ms: int = 8000) -> str:
    """The view's text once it has stopped changing: a view fills in as its requests answer."""
    page.wait_for_load_state("networkidle")
    last, still, waited = None, 0, 0
    while waited < limit_ms:
        text = page.locator("main").inner_text()
        still = still + 100 if text == last else 0
        if still >= quiet_ms:
            return text
        last = text
        page.wait_for_timeout(100)
        waited += 100
    return last or ""


def test_sign_in_then_every_view_opens_without_a_script_error(console, page):
    base, _ = console
    _sign_in(page, base)
    assert page.locator("#signedInAs").inner_text() == "Signed in as admin"
    views = _views(page)
    assert len(views) > 50, views
    snap, broken = {}, {}
    for v in views:
        before = len(page.errors)
        page.evaluate("v => { location.hash = '#/' + v; }", v)
        # Comparing two versions needs each view fully loaded; the error check needs only its requests.
        if os.environ.get("CONJECTURE_UI_SNAPSHOT_OUT"):
            text = _settled_text(page)
        else:
            page.wait_for_load_state("networkidle")
            text = page.locator("main").inner_text()
        if len(page.errors) > before:
            broken[v] = page.errors[before:]
        snap[v] = {"shown": _shown(page), "text": re.sub(r"\s+", " ", text).strip(),
                   "console_errors": sorted(set(page.console_errors))}
        page.console_errors.clear()
    out = os.environ.get("CONJECTURE_UI_SNAPSHOT_OUT")
    if out:
        Path(out).write_text(json.dumps(snap, indent=1, sort_keys=True))
    assert not broken, broken
    unshown = [v for v in views if not snap[v]["shown"]]
    assert not unshown, f"views that showed nothing: {unshown}"


def test_the_inbox_shows_a_proposal_and_a_person_decides_it(console, page):
    from conjecture_behaviour_runner import agent_api

    base, repo = console
    out = agent_api.call("propose", {"kind": "failure_mode", "payload": {"id": "pin_drop", "name": "Pin drop"},
                                     "rationale": "the code shows the risk", "evidence": ["conjecture.yaml"],
                                     "project": str(repo / "conjecture.yaml")})
    assert out["ok"], out
    _sign_in(page, base)
    page.evaluate("location.hash = '#/proposals'")
    inbox = page.locator("[data-testid=review-inbox]")
    inbox.wait_for()
    assert "1 waiting for a decision" in inbox.inner_text()
    with page.expect_response(lambda r: r.url.endswith("/api/proposals/decide")) as decided:
        page.locator("[data-prop-decide=rejected]").first.click()
    assert decided.value.ok, decided.value.text()
    page.locator("[data-testid=inbox-filter-decided]").click()
    page.wait_for_timeout(200)
    rec = agent_api.op_list_proposals(project=str(repo / "conjecture.yaml"))["items"][0]
    assert rec["status"] == "rejected" and rec["decided_by"] == "admin"
    assert not page.errors, page.errors


def test_review_is_a_decision_list_beside_the_decision_in_full(console, page):
    """Review is a decision inbox: the list names each decision in its own terms (links of one kind
    filed together are one bundle, still decided one by one); the pane beside it says what changes,
    why, what accepting means, with the action named for the decision. Ids and payloads sit under
    Technical details."""
    from conjecture_behaviour_runner import agent_api

    base, repo = console
    pf = str(repo / "conjecture.yaml")
    (repo / "tests").mkdir(exist_ok=True)
    for t in ("test_x.py", "test_y.py"):
        (repo / "tests" / t).write_text("def test_it():\n    pass\n")
        assert agent_api.call("propose", {"kind": "verified_by", "payload": {"target": "owner_steal", "checks": ["tests/" + t]},
                                          "rationale": "why", "evidence": ["tests/" + t], "project": pf})["ok"]
    assert agent_api.call("propose", {"kind": "rule", "payload": {"id": "hops_see_a_view", "version": "1", "section": "constraint",
                                      "principle": "Every model hop sees a code-built view.", "enforcement": "required",
                                      "source_section": "AGENTS.md \u00a71 Hydration", "guards": ["owner_steal"]},
                                      "rationale": "the instructions say so", "evidence": ["conjecture.yaml"], "project": pf})["ok"]
    _sign_in(page, base)
    page.evaluate("location.hash = '#/proposals'")
    page.locator("[data-testid=review-workspace]").wait_for()
    assert page.locator("[data-testid=review-count-pending]").inner_text().startswith("3")
    items = page.locator("[data-testid=review-item]")
    titles = [items.nth(i).inner_text().split("\n")[0] for i in range(items.count())]
    assert sorted(titles) == ["Hops see a view", "Verification bindings"], titles
    page.locator("[data-testid=review-item]", has_text="Hops see a view").click()
    detail = page.locator("[data-testid=review-detail]")
    page.wait_for_function("document.querySelector('[data-testid=review-detail]').innerText.includes('Adopt rule')")
    text = detail.inner_text()
    assert "Every model hop sees a code-built view." in text and "Why this is proposed" in text and "What accepting means" in text
    assert "AGENTS.md \u00a71 Hydration" in page.locator("[data-testid=proposal-source]").inner_text()
    assert page.locator("[data-testid=proposal-act]").inner_text() == "Adopt rule"
    assert not page.locator("[data-testid=proposal-id]").is_visible()  # audit detail, on demand
    page.locator("[data-testid=review-item]", has_text="Verification bindings").click()
    page.wait_for_function("document.querySelectorAll('[data-testid=review-detail] [data-testid=proposal-act]').length === 2")
    assert [x.strip() for x in page.locator("[data-testid=review-detail] [data-testid=proposal-act]").all_inner_texts()] == ["Accept binding"] * 2
    # Each link reads as subject, the ontology's verb, objects; each term says where it comes from.
    rel = page.locator("[data-testid=review-detail] [data-testid=proposal-relation]").first
    assert rel.locator("[data-testid=relation-verb]").get_attribute("data-verb") == "verified_by"
    assert rel.locator("[data-testid=term-origin]").first.get_attribute("data-origin") == "project"
    # Which of the three relationships it is: here both ends are the project's own knowledge.
    assert rel.locator("[data-testid=relationship-scope]").inner_text() == "Within your project\u2019s knowledge"
    assert "owner_steal" in rel.inner_text() and ("tests/test_x.py" in rel.inner_text() or "tests/test_y.py" in rel.inner_text())
    page.locator("[data-testid=review-detail] [data-prop-decide=rejected]").first.click()
    page.wait_for_function("document.querySelectorAll('[data-testid=review-detail] [data-testid=proposal-act]').length === 1")
    statuses = sorted(p["status"] for p in agent_api.op_list_proposals(project=pf)["items"] if p["kind"] == "verified_by")
    assert statuses == ["proposed", "rejected"]
    assert not page.errors, page.errors


def test_a_project_file_change_is_decided_on_what_it_changes_and_accepted_in_one_act(console, page):
    """A revised project file says what it adds (a knowledge source, with its entries and links) and
    what accepting means; Accept baseline records the decision, writes the file and makes it the baseline."""
    from conjecture_behaviour_runner import agent_api

    base, repo = console
    pf = repo / "conjecture.yaml"
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests" / "test_x.py").write_text("def test_it():\n    pass\n")
    (repo / "extra-links.yaml").write_text("entries:\n  - id: owner_steal\n    verified_by: [tests/test_x.py]\n")
    revised = pf.read_text().replace("registries: [failure-modes.yaml]", "registries: [failure-modes.yaml, extra-links.yaml]")
    assert revised != pf.read_text()
    assert agent_api.call("propose", {"kind": "project_file", "payload": {"content": revised}, "rationale": "the links are declared",
                                      "evidence": ["extra-links.yaml"], "project": str(pf)})["ok"]
    _sign_in(page, base)
    page.evaluate("location.hash = '#/proposals'")
    page.locator("[data-testid=review-detail]").wait_for()
    detail = page.locator("[data-testid=review-detail]")
    assert detail.locator("[data-testid=proposal-name]").inner_text() == "Adopt extra links source"
    counts = detail.locator("[data-testid=proposal-effect-counts]").inner_text()
    assert "Source added" in counts and "Registry entries" in counts and "Verified by links" in counts
    assert "extra-links.yaml" in detail.locator("[data-testid=proposal-effect]").inner_text()
    assert "baseline version" in detail.locator("[data-testid=proposal-decides]").inner_text()
    detail.locator("[data-testid=proposal-act]", has_text="Accept baseline").click()
    page.wait_for_function("!document.querySelector('[data-testid=review-detail] [data-testid=proposal-act]')")
    rec = agent_api.op_list_proposals(project=str(pf))["items"][0]
    assert rec["status"] == "applied" and "extra-links.yaml" in pf.read_text()
    assert not page.errors, page.errors

def test_signing_out_returns_to_the_sign_in_page(console, page):
    base, _ = console
    _sign_in(page, base)
    page.click("#signedIn button")
    page.wait_for_url(base + "/login")
    page.goto(base + "/#/proposals")
    assert urlparse(page.url).path == "/login"  # a redirect keeps the #fragment; the page is sign-in


def test_a_view_moved_to_a_module_renders_its_records_and_escapes_them(console, page):
    """Stage B: the Verdicts view is an ES module reached through the bridge."""
    base, repo = console
    from conjecture_behaviour_runner import ledger
    ledger.record_verdict("failure_mode", "fm_x", "confirmed_weakness", note="<b>bold</b> claim",
                          decided_by="ana", project=str(repo / "conjecture.yaml"))
    _sign_in(page, base)
    page.evaluate("location.hash = '#/verdicts'")
    page.wait_for_selector("[data-testid=verdicts] tbody tr")
    row = page.locator("[data-testid=verdicts] tbody tr").first.inner_text()
    assert "fm_x" in row and "Confirmed weakness" in row and "ana" in row and "<b>bold</b> claim" in row
    assert page.locator("[data-testid=verdicts] b").count() == 0, "server text is never markup"
    assert not page.errors


def test_your_regime_shows_every_module_and_what_it_is_mapped_to(console, page, monkeypatch):
    base, repo = console
    from conjecture_behaviour_runner import assessment
    run = {"file": "full-1", "ran_at": "2026-12-09T10:00:00Z", "commit": "abc", "mode": "full",
           "outcomes": {"tests.test_grants": {"passed": 4}, "tests.test_<b>x</b>": {"passed": 1}}}
    monkeypatch.setattr(assessment, "project_run", lambda proj, home: (run, []))
    f = repo / "conjecture.yaml"
    f.write_text(f.read_text() + "\nchecks:\n  - {uses: tool_grants_enforced, test: [tests/test_grants.py, tests/test_never_collected.py]}\n")
    _sign_in(page, base)
    page.evaluate("location.hash = '#/regime'")
    page.wait_for_selector("[data-testid=regime-counts]")
    # Declared as verification, never executed by the run: shown, whatever runs the host's tests.
    ex = page.locator("[data-testid=regime-execution]").inner_text()
    assert "1 of 2" in ex and page.locator("[data-testid=regime-not-executed]").inner_text() == "1"
    assert "1 of 2" in page.locator("[data-testid=regime-counts]").inner_text()
    assert page.locator("[data-testid=regime] tr[data-mapped=yes]").count() == 1
    assert "Mapped to nothing" in page.locator("[data-testid=regime] tr[data-mapped=no]").inner_text()
    assert page.locator("[data-testid=regime] b").count() == 0, "server text is never markup"
    assert not page.errors


def test_the_navigation_follows_the_assurance_cycle_and_every_view_keeps_a_place(console, page):
    # docs/console-assurance-lifecycle.md §2, §12: the sidebar is Posture · System & Baseline ·
    # Campaigns · Review · Body of Knowledge · Settings · Help; every #/<view> still resolves to a
    # section and tab; a campaign is chosen inside Campaigns or as a filter on Posture, not in the sidebar.
    base, _ = console
    _sign_in(page, base)
    sections = page.eval_on_selector_all("#appNav button[data-section]", "els => els.map(e => e.dataset.section)")
    assert sections == ["posture", "system", "campaigns", "review", "library", "settings", "help"]
    assert page.locator("#appNav [data-testid=campaign-picker]").count() == 0
    # 'mode' opens in place wherever it is reached; 'surface-map' is an old address that redirects.
    unplaced = page.evaluate("() => window.ASSURANCE_VIEWS.filter(v => !['mode', 'surface-map'].includes(v) && !asLocate(v))")
    assert not unplaced, unplaced
    page.evaluate("location.hash = '#/campaigns'")
    # The campaign cards are the selector: no dropdown on the Campaigns page.
    page.wait_for_selector("[data-testid=campaign-new]")
    assert page.locator("[data-testid=campaign-picker]").count() == 0
    page.evaluate("location.hash = '#/baseline'")
    page.wait_for_selector("[data-testid=baseline-state]")
    assert page.locator("[data-testid=section-campaign]").count() == 0, "no campaign picker outside Campaigns"
    assert page.locator("[data-testid=section-tab-baseline]").count() == 1


def test_review_filters_by_class_and_a_baseline_proposal_is_decided_where_it_arises(console, page):
    from conjecture_behaviour_runner import agent_api

    base, repo = console
    pf = str(repo / "conjecture.yaml")
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests" / "test_x.py").write_text("def test_it():\n    pass\n")
    for kind, payload in (("failure_mode", {"id": "pin_drop", "name": "Pin drop"}),
                          ("project_file", {"content": (repo / "conjecture.yaml").read_text() + "# revised\n"})):
        assert agent_api.call("propose", {"kind": kind, "payload": payload, "rationale": "why",
                                          "evidence": ["conjecture.yaml"], "project": pf})["ok"]
    _sign_in(page, base)
    page.evaluate("location.hash = '#/proposals'")
    inbox = page.locator("[data-testid=review-inbox]")
    inbox.wait_for()
    assert "2 waiting for a decision" in inbox.inner_text()
    page.locator("[data-testid=review-class-baseline]").click()
    page.wait_for_timeout(300)
    assert "1 waiting for a decision" in page.locator("[data-testid=review-inbox]").inner_text()
    page.locator("[data-testid=review-class-all]").click()
    page.wait_for_timeout(300)

    page.evaluate("location.hash = '#/baseline'")
    here = page.locator("[data-testid=review-inbox-baseline]")
    here.wait_for()
    assert "1 waiting for a decision" in here.inner_text()
    assert page.locator("[data-testid=review-inbox]").count() == 0  # rendered once on the page
    # Wait for the decision itself, not for an idle network: on a slow runner the decide took 0.9s
    # and an idle-plus-300ms wait read the proposals before it had landed.
    with page.expect_response(lambda r: r.url.endswith("/api/proposals/decide")) as decided:
        page.locator("#asBaselineReview [data-prop-decide=rejected]").first.click()
    assert decided.value.ok, decided.value.text()
    rows = {p["kind"]: p["status"] for p in agent_api.op_list_proposals(project=pf)["items"]}
    assert rows == {"failure_mode": "proposed", "project_file": "rejected"}
    assert not page.errors, page.errors


def test_the_library_is_explored_by_domain_and_collection_with_the_rest_behind_filters(console, page):
    # The Body of Knowledge is Library · Framework · Method. The Library leads with the four assurance
    # domains and one search; a toolbar of Collection · Type · Source (collection kept in the address,
    # type offering only the collection's types); archetype, capability and relationship behind More
    # filters; chips only for what is on. Archetypes live in Framework.
    base, _ = console
    _sign_in(page, base)
    page.evaluate("location.hash = '#/library'")
    res = page.locator("[data-testid=lib-results]")
    res.wait_for()
    _settled(page)
    total = int(res.inner_text().split(" of ")[1].split()[0])
    tabs = page.eval_on_selector_all("#asSectionBar [data-testid^=section-tab-]", "els => els.map(e => e.textContent)")
    assert tabs == ["Library", "Framework", "Method"], tabs
    assert page.locator("[data-testid=lib-domains] button").all_inner_texts()[1].startswith("Grounding")
    assert page.locator("[data-testid=archetype-lenses]").count() == 0, "archetypes are a Framework page"
    assert page.locator("[data-testid=lib-filters]").count() == 0, "filters are disclosed on request"
    assert page.locator("#asSectionBar [data-testid^=section-view-]").count() == 0, "no collection pills over the domains"
    assert page.locator("[data-testid=lib-active]").count() == 0, "no chips until a filter is on"
    # The cards and the total reconcile: what the cards do not count is said beneath them.
    # An entry counts in every domain it is placed in; a deliberately cross-domain one counts in all
    # four. Unclassified is its own state, never folded into the domains.
    cards = [int(t.split()[-2]) for t in page.locator("[data-testid=lib-domains] button").all_inner_texts()]
    summary = page.locator("[data-testid=lib-cross-total]")
    cross = int(summary.inner_text().split()[0]) if summary.count() and "cross-domain" in summary.inner_text() else 0
    assert all(n >= cross for n in cards) and max(cards) <= total, (cards, cross, total)

    page.locator("[data-testid=lib-f-collection]").select_option("doctrine")
    page.wait_for_function("location.hash === '#/library?c=doctrine'")
    _settled(page)
    doctrine = page.locator("[data-testid=lib-results]").inner_text()
    assert int(doctrine.split(" of ")[0].split()[-1]) < total and "Principle" in doctrine
    assert "Collection: Doctrine" in page.locator("[data-testid=lib-active]").inner_text()
    types = page.eval_on_selector_all("[data-testid=lib-f-type] option", "os => os.map(o => o.value).filter(Boolean)")
    assert "principle" in types and "failure_mode" not in types, types
    assert page.locator("[data-testid=lib-show-all]").is_visible(), "a collection on names the way back"
    page.locator("[data-testid=lib-collection-pages] a").first.click()
    page.wait_for_selector("[data-testid=section-under]")
    assert "Library › Doctrine" in page.locator("[data-testid=section-under]").inner_text()
    page.evaluate("location.hash = '#/library'")
    res.wait_for()
    _settled(page)

    assert page.locator("[data-testid=lib-filters]").count() == 0, "More filters is closed by default"
    page.locator("[data-testid=lib-filters-toggle]").click()
    page.locator("[data-testid=lib-f-relationship]").select_option("undermines")
    page.wait_for_timeout(200)
    assert page.locator("[data-testid=lib-neighbours]").first.is_visible()
    assert "Relationship: Undermines" in page.locator("[data-testid=lib-active]").inner_text()
    page.locator("[data-testid=lib-clear-rel]").click()
    page.wait_for_timeout(200)
    assert page.locator("[data-testid=lib-neighbours]").count() == 0, "relationships show only when asked"

    page.locator("[data-testid=lib-f-capability]").select_option(index=1)
    page.wait_for_timeout(200)
    assert int(page.locator("[data-testid=lib-results]").inner_text().split(" of ")[0].split()[-1]) < total
    page.locator("[data-testid=lib-clear-cap]").click()
    page.locator("[data-testid=lib-f-relationship]").select_option("undermines")
    page.wait_for_timeout(200)
    page.locator("[data-testid=lib-neighbours] a").first.click()
    page.wait_for_timeout(300)
    assert "#/mode/" in page.url

    # Framework: the domains page names Grounding's formal identifier; an archetype opens the Library filtered.
    page.evaluate("location.hash = '#/assurance-domains'")
    page.wait_for_selector("[data-testid=domain-formal]")
    assert "knowledge" in page.locator("[data-testid=domain-formal]").inner_text()
    page.evaluate("location.hash = '#/system-archetypes'")
    page.wait_for_selector("[data-testid=archetype-lenses]")
    page.locator("[data-testid^=systype-]:not([data-testid^=systype-row]):not([data-testid^=systype-def])").first.click()
    page.wait_for_selector("[data-testid=lib-active]")
    assert "Archetype:" in page.locator("[data-testid=lib-active]").inner_text()
    assert not page.errors, page.errors


def _settled(page):
    """Wait until the page has finished reading: no reading line left, so nothing is about to be
    redrawn under a click (CI is slower than a workstation, and acting mid-redraw is a race)."""
    page.wait_for_function("!document.querySelector('[data-page-reading], [data-testid=as-reading]')")


def test_a_new_campaign_is_scoped_from_the_knowledge_base_by_pack_domain_and_lens(console, page):
    """Walid 12-12: a campaign's profile is chosen from the whole knowledge base, by its lenses and
    packs, not ticked entry by entry. A pack adds the knowledge it brings, a domain narrows it, a lens
    chooses the checks; what is saved is what the server reads (packs, scope.domains, scope.lenses)."""
    base, _ = console
    _sign_in(page, base)
    page.evaluate("location.hash = '#/campaigns'")
    page.get_by_test_id("campaigns-none").wait_for()
    page.get_by_test_id("campaign-new").click()
    # Creating is a page of its own: the campaigns step aside and return on Cancel.
    assert page.get_by_test_id("campaign-new-heading").inner_text() == "New campaign"
    assert page.get_by_test_id("campaigns-none").is_hidden() and page.get_by_test_id("campaign-new").is_hidden()
    page.locator("[data-campaign-cancel]").click()
    assert page.get_by_test_id("campaigns-none").is_visible() and page.get_by_test_id("campaign-new-form").is_hidden()
    page.get_by_test_id("campaign-new").click()
    page.get_by_test_id("campaign-new-name").fill("Governance under load")
    page.get_by_test_id("campaign-new-purpose").fill("Establish the governance obligations, with the performance pack.")
    count = page.get_by_test_id("campaign-new-scope-count")
    count.get_by_text("of 38 applicable obligations").wait_for()
    # A campaign starts empty, and choices in one row add up (12-12).
    assert count.inner_text().startswith("0 of 38")
    kinds = page.locator('[data-facet="type"]')
    first, second = kinds.nth(0), kinds.nth(1)
    n1, n2 = (int(k.locator("small").inner_text()) for k in (first, second))
    first.click()
    assert count.inner_text().startswith(f"{n1} of 38")
    second.click()
    assert count.inner_text().startswith(f"{n1 + n2} of 38")
    second.click()
    first.click()
    assert count.inner_text().startswith("0 of 38")
    page.get_by_test_id("scope-pack-performance_engineering").click()
    count.get_by_text("of 77 applicable obligations").wait_for()
    page.get_by_test_id("scope-facet-domain-governance").click()
    assert count.inner_text().startswith("12 of 77")
    assert page.get_by_test_id("scope-item").count() == 12
    # The other rows count what they would bring within the chosen domain: their kinds add up to it.
    kinds = page.locator('[data-facet="type"] small').all_inner_texts()
    assert sum(int(n) for n in kinds) == 12
    page.get_by_test_id("scope-lens-security").click()
    page.get_by_test_id("campaign-new-minimum").fill("0")
    page.get_by_test_id("campaign-create").click()
    page.get_by_test_id("campaign-goal").wait_for()
    saved = page.evaluate("""async () => (await (await fetch('/api/campaigns')).json()).campaigns
        .find(c => c.name === 'Governance under load')""")
    assert saved["packs"] == ["performance_engineering"]
    assert saved["scope"]["domains"] == ["governance"]
    assert saved["scope"]["lenses"] == ["security"]
    assert not page.errors


def test_a_new_campaign_shows_where_its_scope_stands_today_before_its_target_is_set(console, page, monkeypatch):
    """Walid 12-12: a campaign's target is set knowing what the evidence already establishes, or it
    could be set below it. The picker reads each obligation's standing today, and a minimum below
    today's established share is said beside the field."""
    from datetime import datetime, timezone

    from conjecture_behaviour_runner import assessment

    base, repo = console
    project = repo / "conjecture.yaml"
    project.write_text(project.read_text() + """
checks:
  - id: verify_owner
    lens: safety
    test: tests/test_owner.py
    exercises: [owner_steal]
""")
    run = {"file": "test-run", "mode": "full", "commit": "abc123", "ran_at": datetime.now(timezone.utc).isoformat(),
           "outcomes": {"tests.test_owner": {"passed": 1}}}
    monkeypatch.setattr(assessment, "project_run", lambda proj, home: (run, []))
    _sign_in(page, base)
    page.evaluate("location.hash = '#/campaigns'")
    page.get_by_test_id("campaign-new").click()
    page.get_by_test_id("campaign-new-scope-count").get_by_text("applicable obligations").wait_for()
    page.get_by_test_id("campaign-new-scope-clear-shown").click()
    page.get_by_role("searchbox", name="Search obligations").fill("owner_steal")
    page.locator('#campaign-new-scope input[value="owner_steal"]').check()
    assert page.get_by_test_id("scope-today-pct").inner_text() == "100%"
    # The same reading by lens: the bound check is a safety check, and it passes.
    safety = page.get_by_test_id("scope-lens-row-safety").inner_text()
    assert safety.split("\t")[1:] == ["1 of 1", "1", "0"], safety
    assert "established" in page.get_by_test_id("scope-item").first.inner_text()
    note = page.get_by_test_id("campaign-new-minimum-note")
    assert "already meets" in note.inner_text()
    page.get_by_test_id("campaign-new-minimum").fill("50")
    assert "Below today" in page.get_by_test_id("campaign-new-minimum-below").inner_text()
    assert not page.errors


def test_a_focused_campaign_starts_with_a_goal_and_shares_its_acceptance_result(console, page, monkeypatch):
    from datetime import datetime, timezone

    from conjecture_behaviour_runner import assessment

    base, repo = console
    project = repo / "conjecture.yaml"
    project.write_text(project.read_text() + """
checks:
  - id: verify_owner
    lens: safety
    test: tests/test_owner.py
    exercises: [owner_steal]
""")
    run = {"file": "test-run", "mode": "full", "commit": "abc123", "ran_at": datetime.now(timezone.utc).isoformat(),
           "outcomes": {"tests.test_owner": {"failed": 1}}}
    monkeypatch.setattr(assessment, "project_run", lambda proj, home: (run, []))
    _sign_in(page, base)
    page.evaluate("location.hash = '#/campaigns'")
    page.get_by_test_id("campaign-new").click()
    page.get_by_test_id("campaign-new-name").fill("Ownership verification")
    page.get_by_test_id("campaign-new-purpose").fill("Verify that interrupted work keeps its owner.")
    # Everything that applies starts selected; clear it, then pick the one obligation (12-12).
    page.get_by_test_id("campaign-new-scope-count").get_by_text("applicable obligations").wait_for()
    page.get_by_test_id("campaign-new-scope-clear-shown").click()
    page.get_by_role("searchbox", name="Search obligations").fill("owner_steal")
    page.locator('#campaign-new-scope input[value="owner_steal"]').check()
    # Its standing today is read before the target is set: the bound test fails (12-12).
    assert "1 failing" in page.get_by_test_id("campaign-new-scope-today").inner_text()
    page.get_by_test_id("campaign-new-minimum").fill("0")
    assert "fail today" in page.get_by_test_id("campaign-new-minimum-note").inner_text()
    page.get_by_test_id("campaign-create").click()
    page.get_by_test_id("campaign-goal").wait_for()
    assert "interrupted work" in page.get_by_test_id("campaign-goal").inner_text()
    details = page.get_by_test_id("campaign-details")
    assert details.get_attribute("open") is None
    assert "1 of 1 obligations" in page.get_by_test_id("campaign-assurance").inner_text()

    accepted = page.evaluate("""async () => (await fetch('/api/campaigns/baseline/accept',
        {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'})).json()""")
    assert accepted["ok"], accepted
    page.evaluate("asCampaignsView()")
    page.get_by_test_id("campaign-confirm").click()
    page.get_by_test_id("campaign-next").get_by_role("button", name="Execute campaign").click()
    workspace = page.locator("#view-campaigns").get_by_test_id("campaign-acceptance")
    workspace.wait_for()
    assert "Not met" in workspace.inner_text()
    page.get_by_test_id("campaign-open-posture").click()
    assess = page.get_by_test_id("campaign-posture-acceptance")
    assess.wait_for()
    assert assess.inner_text() == "not met"
    comparison = page.get_by_test_id("campaign-vs-standing")
    comparison.locator("summary").first.click()
    assert "1 shared" in comparison.inner_text()
    page.get_by_role("link", name="Back to campaign").click()
    page.get_by_role("button", name="Edit plan").click()
    assert page.locator('#cpe-scope input[value="owner_steal"]').is_checked()
    page.get_by_test_id("cpe-min").fill("100")
    page.get_by_test_id("cpe-save").click()
    page.locator("#view-campaigns").get_by_test_id("campaign-result-drift").wait_for()
    assert "Plan v1" in workspace.inner_text()
    assert "100%" in page.locator(".campaign-target").inner_text()
    assert not page.errors, page.errors


def test_a_release_decision_is_recorded_in_the_campaign_shown_in_review_and_revoked(console, page):
    base, _ = console
    _sign_in(page, base)
    post = ("async ([u, b]) => (await fetch(u, {method: 'POST', headers: {'Content-Type': 'application/json'},"
            " body: JSON.stringify(b)})).json()")
    cid = page.evaluate(post, ["/api/campaigns/create", {"name": "Release"}])["campaign"]["id"]
    # A plan is confirmed against an accepted baseline: without one the confirmation is refused.
    assert not page.evaluate(post, ["/api/campaigns/confirm-plan", {"id": cid, "by": "A. Owner"}])["ok"]
    page.evaluate(post, ["/api/campaigns/baseline/accept", {"by": "A. Owner"}])
    assert page.evaluate(post, ["/api/campaigns/confirm-plan", {"id": cid, "by": "A. Owner"}])["ok"]
    assert page.evaluate(post, ["/api/campaigns/execute", {"id": cid}])["ok"]
    page.evaluate(f"asSelectCampaign('{cid}'); location.hash = '#/campaigns'")
    page.locator("[data-testid=campaign-details] > summary").click()
    gov = page.locator("[data-testid=campaign-governance]")
    gov.wait_for()
    _settled(page)
    # The next step names the people who hold its role, and whether that is you; a request says who
    # does the work, the project's coding agent first.
    assert "(admin)" in page.locator("[data-testid=campaign-required-from]").inner_text()
    to = page.locator("[data-testid=verification-request-to] option")
    if to.count():
        assert "coding agent" in to.first.text_content()
    # The form opens in its own panel. A waiver names what it covers: nothing is preselected; an
    # open obligation is added by a click.
    page.locator("[data-testid=governance-form] > summary").click()
    assert page.input_value("[data-testid=asGdAbout]") == ""
    first = page.locator("[data-testid=governance-open] [data-gd-add]").first
    page.locator("[data-testid=governance-open] summary").click()
    key = first.get_attribute("data-gd-add")
    first.click()
    assert page.input_value("[data-testid=asGdAbout]") == key
    page.select_option("[data-testid=governance-kind]", "release_decision")
    # Nothing is established in this fixture, so release can be deferred, not authorised.
    page.select_option("[data-testid=governance-release]", "deferred")
    page.fill("[data-testid=asGdAuth]", "R. Authority")
    page.fill("[data-testid=asGdReason]", "acceptance met")
    # Who records it is the signed-in person: the name field is filled with them and hidden.
    assert page.input_value("[data-testid=asGdBy]") == "admin"
    page.locator("[data-testid=governance-record]").click()
    row = page.locator("[data-testid=governance-decision]")
    row.wait_for()
    assert "Release deferred" in row.inner_text() and "in force" in row.inner_text()

    page.evaluate("location.hash = '#/proposals'")
    page.locator("[data-testid=review-class-governance]").click()
    page.locator("[data-testid=review-governance]").wait_for()
    assert "R. Authority" in page.locator("[data-testid=review-governance]").inner_text()

    page.evaluate("location.hash = '#/campaigns'")
    page.locator("[data-testid=campaign-governance]").wait_for()
    _settled(page)
    page.locator("[data-testid=campaign-governance] [data-gd-revoke]").click()
    page.fill("[data-gd-why]", "new finding")
    page.locator("[data-gd-confirm]").click()
    page.wait_for_timeout(500)
    assert "revoked" in page.locator("[data-testid=campaign-governance] [data-testid=governance-decision]").inner_text()
    assert not page.errors, page.errors


def test_posture_is_the_standing_posture_and_names_what_it_is_evaluated_against(console, page):
    base, _ = console
    _sign_in(page, base)
    page.evaluate("location.hash = '#/posture'")
    card = page.locator("[data-testid=standing-posture]")
    card.wait_for()
    # No campaign is needed, and none is offered as a filter.
    assert page.locator("[data-testid=section-campaign]").count() == 0
    ident = page.locator("[data-testid=standing-identity]").inner_text()
    assert "Provisional" in ident and "not established" in ident and "project policy" in ident
    assert page.locator("[data-testid=standing-provisional]").is_visible()
    assert page.locator("[data-testid=standing-unproven]").is_visible()
    assert not page.errors, page.errors


def test_a_selected_campaign_has_its_own_posture_with_executions_before_and_after(console, page):
    """Campaigns → Assess → Posture: the campaign's plan evaluated now, beside the standing posture, and its
    latest execution against the one before — each naming the commit it ran on."""
    import subprocess

    base, repo = console
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "before"], check=True)
    _sign_in(page, base)
    page.evaluate("location.hash = '#/campaign-posture'")
    page.locator("[data-testid=needs-campaign]").wait_for()  # chosen, never assumed
    post = ("async ([u, b]) => (await fetch(u, {method: 'POST', headers: {'Content-Type': 'application/json'},"
            " body: JSON.stringify(b)})).json()")
    cid = page.evaluate(post, ["/api/campaigns/create", {"name": "Kernel split", "acceptance": {"established_min_pct": 50}}])["campaign"]["id"]
    page.evaluate(post, ["/api/campaigns/baseline/accept", {"by": "A. Owner"}])
    assert page.evaluate(post, ["/api/campaigns/confirm-plan", {"id": cid, "by": "A. Owner"}])["ok"]
    # No execution recorded: no posture, in the workspace or under Assess; the stages are the pipeline, not pills.
    page.evaluate(f"asSelectCampaign('{cid}'); location.hash = '#/campaigns'")
    page.locator("[data-testid=campaign-posture-gated]").wait_for()
    assert page.locator("#asSectionBar [data-testid^=section-tab-]").count() == 0
    page.evaluate("location.hash = '#/campaign-posture'")
    page.locator("#asCampaignPosture [data-testid=campaign-posture-gated]").wait_for()
    # A stage page keeps the campaign's strip at the top, the stage being viewed outlined.
    page.locator("[data-testid=section-campaign-strip] [data-testid=campaign-stage-assess][data-selected]").wait_for()
    assert page.locator("[data-testid=section-campaign-strip] [data-selected]").count() == 1
    assert page.locator("[data-testid=section-campaign-strip] [data-testid=campaign-posture-tile]").count() == 0
    page.evaluate("location.hash = '#/plan'")
    page.locator("[data-testid=section-campaign-strip] [data-testid=campaign-stage-plan][data-selected]").wait_for()
    assert "None yet" in page.locator("[data-testid=section-campaign-strip] [data-testid=campaign-posture-tile]").inner_text()
    assert page.evaluate(post, ["/api/campaigns/execute", {"id": cid}])["ok"]
    (repo / "CHANGE.md").write_text("the change\n")
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "after"], check=True)
    assert page.evaluate(post, ["/api/campaigns/execute", {"id": cid}])["ok"]
    after = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    page.evaluate(f"asSelectCampaign('{cid}'); location.hash = '#/campaigns'; location.hash = '#/campaign-posture'")
    page.locator("[data-testid=campaign-posture-history]").wait_for()
    _settled(page)
    ident = page.locator("[data-testid=campaign-posture-identity]").inner_text()
    # The plan was confirmed over the API as the signed-in person; a typed name is not who decided.
    assert "Plan v1 confirmed by admin" in ident and "Baseline v1" in ident and after[:7] in ident
    assert page.locator("[data-testid=campaign-posture-acceptance]").inner_text() in ("met", "not met")
    comparison = page.locator("[data-testid=campaign-vs-standing]")
    assert "Compare with project Posture" in comparison.locator("summary").first.inner_text()
    comparison.locator("summary").first.click()
    assert "campaign only" in comparison.inner_text()
    assert page.locator("[data-testid=campaign-posture-before]").count() == 1
    assert after[:7] in page.locator("[data-testid=campaign-posture-after]").inner_text()
    assert page.locator("[data-testid=cmp-code]").inner_text() == "a different commit"
    assert page.locator("[data-testid=campaign-posture-executions] tbody tr").count() == 2
    # A stage page names the campaign it shows (chosen on its card), with no dropdown.
    page.wait_for_function("() => (document.querySelector('[data-testid=section-campaign-name]') || {}).textContent")
    assert page.locator("[data-testid=section-campaign-name]").inner_text() not in ("", "none selected")
    assert page.locator("[data-testid=campaign-picker]").count() == 0
    page.evaluate("location.hash = '#/campaigns'")
    # The workspace leads with the latest recorded assessment and links to the full result.
    tile = page.locator("#view-campaigns [data-testid=campaign-posture-tile]")
    page.wait_for_function("() => /established/.test((document.querySelector('#view-campaigns [data-testid=campaign-posture-tile]') || {}).textContent || '')", timeout=8000)
    assert "established" in tile.inner_text() and "unproven" in tile.inner_text()
    page.locator("[data-testid=campaign-open-posture]").click()
    page.locator("#asCampaignPosture [data-testid=posture-lenses]").wait_for(state="attached")
    # The same lens-by-lens diagnostics stay available below the campaign's result.
    page.get_by_test_id("campaign-diagnostics").locator("summary").first.click()
    assert page.locator("#asCampaignPosture [data-testid=posture-lenses]").count() == 1
    assert page.locator("#asCampaignPosture [data-testid^=lens-]").count() >= 5
    assert page.locator("#asCampaignPosture [data-testid=standing-posture]").count() == 0
    assert "Read through Kernel split" in page.locator("#asCampaignPosture [data-testid=posture-summary]").inner_text()
    # No script error. This fixture has no assurance snapshot, so the snapshot read answers 503, as it
    # does on the standing Posture page; the page says so, as every view test allows.
    assert not page.errors


def test_confirming_on_the_plan_page_redraws_it_with_the_next_step_and_unfinished_setup_is_said(console, page):
    """Pressing Confirm on the Plan page confirms once and the page shows it: the button gives way to
    the next step. Before, only the Campaigns list was redrawn, so the button stayed and a second press
    was refused as already confirmed. While no observation of the code is accepted, the campaign's
    strip says it is judged against the declaration alone; nothing blocks."""
    base, _ = console
    _sign_in(page, base)
    post = ("async ([u, b]) => (await fetch(u, {method: 'POST', headers: {'Content-Type': 'application/json'},"
            " body: JSON.stringify(b)})).json()")
    cid = page.evaluate(post, ["/api/campaigns/create", {"name": "Plan page"}])["campaign"]["id"]
    page.evaluate(post, ["/api/campaigns/baseline/accept", {"by": "A. Owner"}])
    page.evaluate(f"asSelectCampaign('{cid}'); location.hash = '#/plan'")
    page.locator("[data-testid=plan-confirm]").wait_for()
    page.locator("[data-testid=campaign-setup-unfinished]").wait_for()
    assert "declaration alone" in page.locator("[data-testid=campaign-setup-unfinished]").inner_text()
    # Who confirms is the signed-in person; the name box is filled from the session, not typed.
    page.locator("[data-testid=plan-confirm]").click()
    page.locator("[data-testid=section-campaign-strip] [data-testid=campaign-stage-plan][data-status=done]").wait_for()
    assert page.locator("[data-testid=plan-confirm]").count() == 0
    # A finished stage leads on: the strip names the next action and links to where it is taken,
    # and the page it leads to says the same, so no stage leaves the person without a way on.
    nxt = page.locator("[data-testid=section-campaign-strip] [data-testid=campaign-strip-next]")
    nxt.wait_for()
    assert "Next:" in nxt.inner_text()
    page.locator("[data-testid=campaign-strip-next-go]").click()
    page.wait_for_function("!location.hash.startsWith('#/plan')")
    # The new page's strip, not the Plan page's: right after the hash changes the old strip can still
    # be in the page, and it rightly says "Next:" (CI, 12-12, on a slower runner).
    arrived = page.locator("[data-testid=section-campaign-strip]:not([data-stage=plan]) [data-testid=campaign-strip-next]")
    arrived.wait_for()
    assert "This stage:" in arrived.inner_text()
    assert not page.errors


def test_setting_up_a_system_is_one_ordered_path_and_an_unobserved_baseline_says_so(console, page):
    """System & Baseline leads with the set-up path: declare, discover, accept the baseline, run a
    campaign, each with its state and where to act. Nothing blocks a step taken early, but a baseline
    accepted with nothing observed says it rests on the declaration alone."""
    base, _ = console
    _sign_in(page, base)
    page.evaluate("location.hash = '#/system-under-assurance'")
    path = page.locator("[data-testid=setup-path]")
    path.wait_for()
    states = {k: page.locator(f"[data-testid=setup-{k}]").get_attribute("data-state") for k in ("declare", "discover", "baseline", "campaign")}
    # the example states no capabilities, so declaring is the step it is on; nothing after it is done
    assert states == {"declare": "now", "discover": "later", "baseline": "later", "campaign": "later"}, states
    assert "/conjecture-discover" in page.locator("[data-testid=setup-discover]").inner_text()
    page.evaluate("location.hash = '#/baseline'")
    page.locator("[data-testid=baseline-unobserved]").wait_for()
    page.locator("[data-testid=baseline-accept]").click()
    # The page shows the accepted version only once the save has answered. "Network idle" was already
    # true before the click, so waiting for it could leave the page before the baseline was saved.
    page.locator("[data-testid=baseline-versions]", has_text="Baseline established").wait_for()
    page.evaluate("location.hash = '#/system-under-assurance'")
    page.locator("[data-testid=setup-baseline][data-state=done]").wait_for()
    assert "declaration alone" in page.locator("[data-testid=setup-warn]").inner_text()
    assert not page.errors, page.errors


def test_conjecture_agents_are_listed_and_discovery_runs_from_the_console(console, page):
    """Settings → Agent access → Conjecture agents lists the system's own agents with what each may and
    may not do, and the skills; with no policy, agent-assisted is unavailable and says why; a
    deterministic run starts from the page, finishes, and what it filed is waiting in Review with its
    observer named as independent."""
    base, repo = console
    (repo / "api").mkdir()
    (repo / "api" / "routes.py").write_text("@app.get('/health')\ndef health():\n    return 'ok'\n", encoding="utf-8")
    _sign_in(page, base)
    page.evaluate("location.hash = '#/conjecture-agents'")
    page.locator("[data-testid=cj-agent-discovery]").wait_for()
    assert page.locator("[data-testid^=cj-agent-]").count() == 3
    assert "May not" in page.locator("[data-testid=cj-agent-discovery]").inner_text()
    assert page.locator("[data-testid=cj-skills]").inner_text().count("conjecture-") >= 3
    assert "cannot start" in page.locator("[data-testid=cj-assist]").inner_text()
    assert page.locator("[data-testid=discovery-mode-assisted]").is_disabled()
    assert "No code-sharing policy" in page.locator("[data-testid=discovery-assist-why]").inner_text()
    # The panel names which code it reads and that it only reads.
    reads = page.locator("[data-testid=discovery-reads]").inner_text()
    assert "repository" in reads and "changes no file" in reads
    page.locator("[data-testid=discovery-start]").click()
    page.locator("[data-testid=discovery-last]").wait_for(timeout=20000)
    assert "Finished" in page.locator("[data-testid=discovery-last]").inner_text()
    page.locator("[data-testid=discovery-review]").click()
    page.locator("[data-testid=proposal-observer]").first.wait_for()
    assert "independent" in page.locator("[data-testid=proposal-observer]").first.inner_text()
    assert not page.errors, page.errors


def test_foundation_alignment_is_shown_on_the_system_and_each_obligation(console, page):
    """The System overview says how the project's rules correspond to the applicable foundation
    obligations, both ways; Review says where the foundation is used; an obligation's page shows its
    alignment. Nothing is assessed yet in the example, so every obligation reads not yet assessed."""
    base, _ = console
    _sign_in(page, base)
    page.evaluate("location.hash = '#/system-under-assurance'")
    card = page.locator("[data-testid=foundation-alignment]")
    card.wait_for()
    n = int(page.locator("[data-testid=align-count-not_assessed] div").first.inner_text())
    assert n > 0 and page.locator("[data-testid=align-count-aligned] div").first.inner_text() == "0"
    assert "1 of 1 project rules correspond to no foundation obligation" in page.locator("[data-testid=align-own-doctrine]").inner_text()
    assert "Alignment is not compliance" in card.inner_text()
    page.locator("[data-testid=align-list-not_assessed] summary").click()
    page.locator("[data-testid=align-list-not_assessed] a").first.click()
    page.locator("[data-testid=entry-alignment]").wait_for()
    page.wait_for_function("!document.querySelector('[data-testid=entry-alignment]').textContent.includes('reading')")
    assert "not yet assessed" in page.locator("[data-testid=entry-alignment]").inner_text()
    page.evaluate("location.hash = '#/proposals'")
    page.locator("[data-testid=review-where-foundation]").wait_for()
    assert "campaign" in page.locator("[data-testid=review-where-foundation]").inner_text()
    assert not page.errors, page.errors


def test_an_alignment_assessment_reaches_review_as_one_change_set_decided_together(console, page):
    """An assessment files only its judgment calls, as one change set; a person accepts them together
    and each is written to the constitution in order."""
    from conjecture_behaviour_runner import agent_api, alignment
    from conjecture_behaviour_runner.registry import load_project

    base, repo = console
    pf = str(repo / "conjecture.yaml")
    keys = [o["key"] for o in alignment.summary(load_project(Path(pf)))["obligations"][:3]]
    quote = "keeps its owner and its pinned record"
    f = [{"obligation": keys[0], "outcome": "partially_aligned", "rule": "continue_keeps_its_owner", "relation": "specialises",
          "source": "rules.yaml", "quote": quote, "reason": "covers the continue path only", "needs_judgment": True},
         {"obligation": keys[1], "outcome": "conflicting", "rule": "continue_keeps_its_owner", "relation": "conflicts_with",
          "source": "rules.yaml", "quote": quote, "reason": "they disagree"},
         {"obligation": keys[2], "outcome": "not_addressed", "reason": "no rule speaks to it"}]
    out = agent_api.call("assess_alignment", {"findings": f, "by": "browser test", "project": pf})
    assert out["ok"] and out["for_review"] == 2, out
    _sign_in(page, base)
    page.evaluate("location.hash = '#/proposals'")
    inbox = page.locator("[data-testid=review-inbox]")
    inbox.wait_for()
    assert "2 waiting for a decision" in inbox.inner_text()
    assert page.locator("[data-testid=review-item]").count() == 1
    # The navigation's Review entry says what waits, wherever the person is.
    page.wait_for_function("(document.querySelector('[data-testid=nav-review-count]') || {}).textContent === '2'")
    page.locator("[data-testid=change-set-accept]").click()
    page.wait_for_function("document.body.innerText.includes('0 waiting for a decision')")
    page.wait_for_function("!document.querySelector('[data-testid=nav-review-count]')")
    text = (repo / "rules.yaml").read_text()
    assert "extent: partial" in text and "type: conflicts_with" in text
    page.evaluate("location.hash = '#/system-under-assurance'")
    page.locator("[data-testid=align-latest]").wait_for()
    assert "browser test" in page.locator("[data-testid=align-latest]").inner_text()
    assert page.locator("[data-testid=align-count-not_addressed] div").first.inner_text() == "1"
    assert not page.errors, page.errors


def test_library_filters_combine_and_unadopted_packs_are_a_source(console, page):
    """Type and Source narrow together, each shown as a chip; an installed pack the project has not
    adopted is browsable as its own source; Unclassified is a filter of its own."""
    base, _ = console
    _sign_in(page, base)
    page.evaluate("location.hash = '#/library'")
    page.locator("[data-testid=lib-results]").wait_for()
    _settled(page)
    page.locator("[data-testid=lib-f-type]").select_option("anti_pattern")
    _settled(page)
    page.locator("[data-testid=lib-f-source]").select_option("foundation")
    _settled(page)
    chips = page.locator("[data-testid=lib-active]").inner_text()
    assert "Type: Anti-pattern" in chips and "Source: Foundation" in chips
    rows = page.locator("[data-testid=lib-row]")
    assert rows.count() > 0 and all("Foundation" in t for t in rows.all_inner_texts())
    page.locator("[data-testid=lib-f-source]").select_option("installed")
    _settled(page)
    assert "Source: Packs, not adopted" in page.locator("[data-testid=lib-active]").inner_text()
    assert all("not adopted" in t for t in page.locator("[data-testid=lib-row]").all_inner_texts())


def test_an_entrys_relations_are_grouped_by_the_kind_of_relationship(console, page):
    """The Library separates relations within the project's knowledge, from the project to
    Conjecture's reference knowledge, correspondences between the two, and relations inside the
    reference knowledge, as Review does."""
    base, repo = console
    with (repo / "failure-modes.yaml").open("a") as f:
        f.write("  - id: parallel_flags\n    type: anti_pattern\n    primary_domain: operations\n    subject_scope: [system]\n"
                "    name: Parallel ownership flags\n    definition: Ownership kept in flags beside the ledger.\n"
                "    relations: [{type: undermines, to: one_store_of_record}, {type: makes_likely, to: owner_steal}]\n")
    rules = repo / "rules.yaml"
    rules.write_text(rules.read_text().replace("    guards: [owner_steal]\n",
                                               "    guards: [owner_steal]\n    relations: [{type: specialises, to: one_store_of_record}]\n", 1))
    _sign_in(page, base)
    kinds = lambda: page.eval_on_selector_all("[data-testid=relation-kind]", "els => els.map(e => e.dataset.relationKind)")
    page.evaluate("location.hash = '#/mode/parallel_flags'")
    page.locator("[data-testid=relation-kind]").first.wait_for()
    assert kinds() == ["within", "reference"]
    assert "Your project → Conjecture reference knowledge" in page.locator("[data-relation-kind=reference]").inner_text()
    page.evaluate("location.hash = '#/mode/one_store_of_record'")
    page.wait_for_function("document.querySelectorAll('[data-testid=relation-kind]').length >= 3")
    assert kinds() == ["reference", "correspondence", "library"]
    assert "Parallel ownership flags" in page.locator("[data-relation-kind=reference]").inner_text()
    assert "continue_keeps_its_owner" in page.locator("[data-relation-kind=correspondence]").inner_text()
    assert not page.errors, page.errors


def test_a_pack_is_adopted_and_dropped_from_the_packs_page(console, page):
    """Adopt writes the pack into conjecture.yaml after the edit is checked; the page then shows it
    adopted, and Stop adopting takes the same line back out; nothing the person wrote is touched."""
    base, repo = console
    pf = repo / "conjecture.yaml"
    before = pf.read_text()
    _sign_in(page, base)
    page.evaluate("location.hash = '#/packs'")
    btn = page.locator("[data-testid=pack-adopt-performance_engineering]")
    btn.wait_for()
    assert btn.inner_text() == "Adopt this pack"
    btn.click()
    page.wait_for_function("() => (document.querySelector('[data-testid=pack-adopt-performance_engineering]') || {}).innerText === 'Stop adopting'")
    assert "  - name: performance_engineering\n" in pf.read_text()
    page.locator("[data-testid=pack-adopt-performance_engineering]").click()
    page.wait_for_function("() => (document.querySelector('[data-testid=pack-adopt-performance_engineering]') || {}).innerText === 'Adopt this pack'")
    after = pf.read_text()
    assert after.startswith(before) and "performance_engineering" not in after  # an empty packs: header may stay
    assert not page.errors


def test_a_person_runs_a_check_from_the_console(console, page):
    """Test & Eval: say how to start an engine, accept the command, press Run, read the result."""
    import subprocess

    from conjecture_behaviour_runner import testeval as te
    base, repo = console
    if not shutil.which("node"):
        pytest.skip("needs Node 20 or later")
    for f in repo.iterdir():
        shutil.rmtree(f) if f.is_dir() else f.unlink()
    shutil.copytree(EXAMPLE.parent / "javascript", repo, dirs_exist_ok=True)
    for a in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"]):
        subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True)
    _sign_in(page, base)
    page.goto(base + "/#/risk-assessment")
    page.click("[data-testid=ra-lens-safety]")
    card, run = page.get_by_test_id("test-eval"), page.get_by_test_id("te-run-approval_enforced")
    sync_api.expect(card).to_contain_text("conjecture test-eval")
    card.get_by_role("button", name="Accept this command").click()
    sync_api.expect(card).to_contain_text("accepted by admin")
    assert run.count() == 0, "no button that cannot work"
    eng = te.Engine(repo / "conjecture.yaml", say=lambda m: None)
    assert eng.open()
    t = threading.Thread(target=eng.serve, daemon=True)
    t.start()
    try:
        run.click(timeout=15000)
        check = page.get_by_test_id("ra-check-approval_enforced")
        sync_api.expect(check).to_contain_text("Passed · 1 test", timeout=20000)
        sync_api.expect(check).to_contain_text("established", timeout=10000)
        if out := os.environ.get("CONJECTURE_UI_SHOT"):
            page.screenshot(path=out, full_page=True)
    finally:
        eng.closing = True
        t.join(20)
        eng.close()
    assert not page.errors
