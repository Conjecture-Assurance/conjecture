# Remediation

How a defect in Conjecture is diagnosed, fixed and kept fixed. The same discipline Conjecture asks
of the systems it assures, applied to itself.

## Diagnose before changing anything

1. **Reproduce it on the path where it was seen** — the same command, console view or API call,
   with the same project. A defect you have not reproduced is a hypothesis.
2. **Find what produced it.** Search for the exact message or value the person saw, not the module
   it sounds like. Then ask whether anything else could produce the same thing: two causes can
   give one symptom, and fixing the first then changes nothing visible.
3. **Name the class.** Say what kind of failure this is — a failure mode, if one fits — before
   writing the fix. The fix is for the class; the reported case is one instance of it.

## Fix the class, not the instance

- When the change is to a rule that several places apply (what may be written, who decides, what
  counts as evidence), list every place that applies it before changing one, and say in the commit
  which were changed and which were considered and left. A rule held at three of four places is a
  trap on the fourth.
- A decision has one owner. Fix the owner; never add a second place that overrules it.
- Do not decide what free text means with a list of phrases. Use a structured label or ask.
- Same failure twice after two fixes: stop and write down what is known — the symptom, each place
  it passes through, the class — before a third attempt.

## Say only what you established

- An error says what happened and what the person can do about it. It never names a cause that was
  not established, and never shows internal detail the person cannot act on.
- A report of a fix says what was verified and how. "Changed X; X now does Y; the original case not
  re-run" is a useful report. "Fixed" claims the original case is gone.

## Keep it fixed

- A fix lands with a test that fails without it, on the path the defect was seen: it calls the
  code and checks the outcome. Pinning the fix's own source text is not such a test.
- A sanity run on the real path proves the change once; it is not a regression test until it is
  committed with a test that runs it. Say which one you have.
- A finding not measured in this session is re-checked before it is acted on: conclusions decay
  even when measurements were right.
