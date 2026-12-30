## Summary

-

## Design notes

<!-- Key decisions, trade-offs, or links to related changes. Remove this section if not needed. -->

## How to test

```bash
# Commands to verify the change locally
python3 scripts/validate_skills.py
python3 scripts/run_skill_evals.py --validate-only
python3 -m unittest discover -s tests -v
```

## Verification

- [ ] `python3 scripts/validate_skills.py`
- [ ] `python3 scripts/run_skill_evals.py --validate-only`
- [ ] `python3 -m unittest discover -s tests -v`
- [ ] Functional skill evals when a skill changes (`python3 scripts/run_skill_evals.py --skill <skill-name>`)
