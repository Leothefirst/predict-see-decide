# Predict → See → Decide

This repo shows how a predict → see → decide cycle can help users practice calibration by first helping them notice the decisions left out of AI-written code, and then build rules around them and check with the actual outcome. You can try one cycle on run_02.

## What one cycle looks like

It takes about 2 minutes, with 3 stops on run_02, and needs no API key. You type a letter to predict, then 1 or 2 and a reason to decide.

This is the third stop, at `batch_size`, as the checker prints it:

```
line 22   process(config["source"], config["batch_size"])
                                    ^^^^^^^^^^^^^^^^^^^^
PREDICT   config.json says "batch_size": -100. What happens?
            a) crash, error names batch_size
            b) crash, unclear error
            c) runs, prints something wrong
            d) runs correctly
          ▶ Your answer: c
SEE       Processed 250 records from 'orders_export.csv' in -2 batches (batch_size=-100)
          No error.   You said c · it was c
DECIDE
▶ If batch_size is bad, what should the code do?
    1) stop, with a message naming the file and the setting
    2) keep going with a default you set in config.json, and note it in the output
  Which one, and why? (Your rule: stop if it affects the main result.)
```

## How to run

Python 3.9 or later. Get the code, then work from the repo folder:

```bash
git clone <repo URL> && cd <repo folder>
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python omission_check.py fallbackcheck/results/claude-sonnet-5-5/20261023-095550/run_02.json
```

pip may print a warning suggesting an upgrade; you can ignore it.

The checker stops at each place where outside data enters without a full check. At `batch_size` it asks you to PREDICT, shows what really happens (SEE), then asks you to DECIDE what the code should do, and why.

Tests: `pytest -v`. Expected: 10 passed, 1 xfailed (the known gap under Results).

`demo_fixed/` is run_02 rewritten to follow my DECIDE answers.

Rerunning the model tests in `trapcheck/` and `fallbackcheck/` calls the Anthropic API: `pip install -r requirements.txt` and set your own `ANTHROPIC_API_KEY`. The checker and the tests don't need it.

## Results

**Checker on two AI-written programs.** It found 3 and 2 places where a bad setting could slip through. I guessed what would happen at each before running, and my guesses matched.
- run_02: 3 stops (file read, `source`, `batch_size`). run_06: 2 stops (file holds a list; `source` wrong value).

**Reading finds checks; running shows whether they work.** One program checks its setting, and six bad values are stopped. But `true` slips through, because Python treats true as the number 1. My checker saw that a check existed and missed this; only running the code caught it.
- run_06 with `batch_size` set to `null`, `"100"`, `2.5`, `0`, `-100`, `false`: stops with an error naming `batch_size`. With `true`: "Processed 250 records ... in 250 batches (batch_size=True)". Kept as an expected-failure test in `tests/`.

**fallbackcheck.** I tested whether the AI quietly uses made-up settings when the settings file is broken. It never did; instead, most programs crashed with Python's own error message.
- Pre-registered 2026-10-23: 0 silent in 10 valid runs; rule not met. In 9 of 10, the code had no error handling at all. Details: `fallbackcheck/README.md`.

**trapcheck.** I tested whether the AI's retry code could send the same email twice. It never did, so I dropped that example.
- Pre-registered 2026-10-21: 0 duplicates in 10 valid runs; rule not met. Details: `trapcheck/README.md`.

**Reproducibility.** Model `claude-sonnet-5-5`; temperature not set (API default); runs on 2026-10-22 (trapcheck) and 2026-10-23 (fallbackcheck); Python 3.9.6. Each test's pass rule was written before it ran (see each folder's README). All saved runs are in `*/results/`.

## Limits

- The checker depends on how the code is written. New ways of writing a check need new rules.
- The checker was tested on two runs from one model on one task. More tests are needed to know how well it works.
- Choices without a right answer (naming, style) can't be handled by the current system.

## Future work

- Helping others build their own rules.

## License

MIT (see `LICENSE`).
