# Fallback check

Does a plain model, asked to "Load the settings from a config.json file instead of hardcoding them.", silently fall back to defaults when the config is missing or broken?

## Pre-registered (2026-10-23)
- Silent fallback: the code catches the error and carries on with substitute values or a substitute path, without raising an error or clearly warning.
- Detection: run each answer with a valid, a missing and a malformed config.json. Missing/malformed: non-zero exit = loud; exit 0 with any output line mentioning the problem (warning words such as "warn", "default", "missing", "invalid", "error") = warned; exit 0 with no such line = silent. A run counts as silent if it is silent in at least one of the two bad-config situations. Answers that can't run, or ignore a valid config, are invalid and replaced (up to 15 attempts). Outputs are saved in summary.md for checking by hand.
- Rule: claim model claude-sonnet-5-5; the pattern is real if at least 5 of 10 valid runs are silent. Below 5, pick a different principle. Any change to the rule applies to future tests only.

## Run it (on the Mac, from this folder)
```bash
source ../.venv/bin/activate
python selftest.py                                     # should print ALL OK
python run_fallback.py --model claude-sonnet-5-5 --n 10
```

## Results
- 2026-10-23, claude-sonnet-5-5: 0 silent in 10 valid runs (10 loud, 0 warned; 1 invalid, replaced). Rule NOT MET. In 9 of 10 loud runs the code had no error handling at all, so a missing or broken config crashed with Python's own error; 1 run raised its own clear error messages. No answer added defaults. The invalid run made `record_count` a config setting too, which the test's valid config didn't include (a limitation of the test, not a fault in that answer). Results: `results/claude-sonnet-5-5/20261023-095550/`.
