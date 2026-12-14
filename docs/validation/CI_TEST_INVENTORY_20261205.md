# Composed test inventory repair — 2026-12-05

At commit `d4279459092c2cab5168059154b2b7eeb086c3ed`, GitHub Actions run `47536736484`, job `145725739924`, failed before aggregate test execution:

```
AssertionError: Unaccounted/missing test modules: {'test_form_from_file'}
```

The preceding finite form-lookup change added nine tests but omitted their module from the runner's explicit inventory. The repair registers that module in the current-source group. Classification, historical routing, execution, failure and skip policy are unchanged; no workflow was changed.

The existing accounting regression now discovers the real suite. It requires all nine lookup tests in the current group and demonstrates that reverting the inventory entry fails. Unknown modules, duplicate IDs and removal of a required historical test still fail. The historical-ID mutation removes one real ID, preserving its module so that it reaches the intended guard.

Validation: the nine lookup contract tests passed; the revised accounting regression passed in 22.034 seconds. Sam independently reviewed the exact two-file source diff. This fixes the observed discovery blocker; it does not establish a passing full aggregate or native game behavior. Earlier aggregate failures remain unresolved until a new complete run proves otherwise.
