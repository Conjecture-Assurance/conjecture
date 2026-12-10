# ADR 0001: The console front end is modular vanilla JavaScript, with no framework in v1

- Status: accepted
- Date: 2026-12-09
- Decided by: the maintainer

## Context

The console is a single page served by Conjecture's own Python server (`ui_server`). Until this
decision its whole front end lived inside Python string literals: about 445 lines of CSS, 1,200
lines of markup and 8,400 lines of JavaScript across `ui_server.py` and `assurance_console.py`,
assembled per request by string replacement. Nothing could lint, type-check or test that JavaScript
except by loading the page; state was kept in roughly 120 `window._…` globals and 40 inline event
handlers.

Conjecture is installed into or beside other teams' engineering environments. Its console must stay
lightweight, self-contained and easy to deploy, and remain maintainable by contributors and by
coding agents.

The problem to solve is the front end being embedded in Python, not that it is vanilla JavaScript.

## Decision

1. **No front-end framework in v1.** Not React, not Preact, not another. A framework is adopted, if
   ever, as a deliberate decision of its own that replaces the presentation layer, never as a
   partial step beside the existing code.
2. **Zero-build runtime.** The console is HTML, CSS and native ES modules, served as static files
   packaged in the Python distribution. `pip install` remains the whole installation. No CDN or
   other network dependency at runtime.
3. **A clear boundary.** The front end talks to the backend only through the HTTP/JSON API. Business
   logic, authorization, assurance decisions and persistence stay entirely on the backend; the
   front end renders and asks. Nothing the server knows reaches the page by string substitution:
   it comes from the API.
4. **Structure inside the front end**, under `static/console/`:

   | Concern | Decision |
   |---|---|
   | Page | one static shell, `index.html` |
   | Styles | shared design tokens (CSS custom properties) and component styles |
   | API access | one client module: every request, the 401-to-sign-in rule, errors |
   | State | explicit, scoped per area; no new `window` globals |
   | Routing | hash routing, kept |
   | Components | reusable tables, cards, dialogs, status indicators |
   | Views | one module per area (knowledge, evidence, operations, governance, coverage, settings) |
   | Events | delegated listeners; no new inline handlers |

5. **Quality gates.** ESLint, type checking from JSDoc annotations (`tsc --checkJs`, a development
   tool only; no compile step ships), and Playwright browser tests run by pytest. Node is needed to
   run the linters during development and in CI, never to install or run Conjecture.

## Migration

- **Stage A.** Move the existing front end out of Python unchanged: shell, stylesheet and scripts
  become packaged static files; the values the server used to substitute come from
  `/api/console/bootstrap`. Browser tests written before the move prove the console behaves the
  same, and a test installs the built distribution and loads the console from it.
- **Stage B.** One area at a time, convert to ES modules with the structure above, replacing its
  globals and inline handlers, under the same browser tests. Functionality and appearance are
  preserved; this is not a redesign.

  **Progress.** The foundation is in place: `js/lib/api.js` (every request; 401 goes to sign in;
  an `ApiError` otherwise), `js/lib/html.js` (a tagged template that escapes every value it is
  given), `js/lib/format.js`, design tokens and component classes in `console.css`, and
  `js/main.js`, the module entry. Until the last view has moved, the classic scripts reach a
  moved view through one bridge, `window.ConsoleViews`, which `boot.js` declares with the names of
  the moved views; `tests/test_console_modules.py` holds the two lists equal. ESLint and
  `tsc --checkJs` (`npm run check`) run on the modules in CI. Moved: Findings → Verdicts. Written as a
  module from the start: Campaigns → Posture.

## When we would reconsider

Adopting a framework is worth a new decision when one of these holds:

- a heavily interactive surface is needed that is costly to build and keep correct by hand — for
  example editing failure-mode relationships or knowledge graphs visually, assurance campaign
  planning, or evidence exploration with linked views;
- the amount of client-side state shared between views outgrows explicit per-area state;
- several contributors work on the console regularly and component conventions alone no longer keep
  it consistent.

Deployment topology does not decide it: a locally installed console can justify a framework, and a
hosted one may not need it. If a framework is adopted, its built assets are packaged the same way
(no Node for users), and the API boundary in this decision is what lets it replace the presentation
layer without touching the assurance engine, storage or authorization.

## Consequences

- Contributors can change the console with an editor and a browser; linting and type checking
  need Node, which is a development dependency only.
- Some patterns a framework gives for free (component lifecycle, reactive state) are written by
  hand, kept small, and documented in the component modules.
- The migration costs several changes with no visible difference; its return is that front-end
  mistakes are caught by tests instead of by the person clicking.
