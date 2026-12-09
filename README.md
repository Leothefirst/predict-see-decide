# Predict → See → Decide

[![tests](https://github.com/Leothefirst/predict-see-decide/actions/workflows/tests.yml/badge.svg)](https://github.com/Leothefirst/predict-see-decide/actions/workflows/tests.yml)

Testing AI-written Python for missing input checks.

AI-written code can run without an error and still give a wrong answer. This repo is a worked example of catching that in code Claude Sonnet wrote, and of practising the decisions it leaves out.

## What I built

- **An evaluation of AI-written code.** Ran two tests of Claude Sonnet (10 runs each), with the pass rule written before each run. Found that it avoided the obvious mistakes I tested for, but in the config-loading test 9 of 10 programs had no error handling at all, which set the direction for the checker.
- **A checker in Python** (`ast`, standard library only) that finds where outside data enters a program without a working check, and, for a setting like `batch_size`, runs the code with a bad value to show what really happens. It found the same places I predicted on both test programs (3 and 2), and running the code exposed a bad value (`true`) that a check in the code let through.
- **An interactive predict → see → decide loop** that records your predictions and choices, and shows whether each prediction matched what the code did.
- **Unit tests** with pytest: 10 pass, and 1 known gap is kept as an expected failure.

Skills shown: Python, static analysis (`ast`), testing (pytest), experiment design, evaluation of LLM-written code, clear write-up of results.

## Try it

Test-run this repo to experience the whole predict → see → decide cycle. It shows how this system is designed for calibration: checking whether your predictions match what the code really does.

You need Python 3.9 or later (tested on 3.9.6 locally; 3.10 and 3.13 in CI). No installs, no API key.

```bash
git clone https://github.com/Leothefirst/predict-see-decide.git && cd predict-see-decide
python3 omission_check.py fallbackcheck/results/claude-sonnet-5-5/20261023-095550/run_02.json
```

run_02 is code that Claude Sonnet wrote when asked: "Load the settings from a config.json file instead of hardcoding them." The checker reads it and stops at the 3 places where data from config.json enters the program without a full check.

- At each stop, you decide what the code should do: type 1 (stop with a clear message) or 2 (keep going with a default), then your reason, on one line.
- At the `batch_size` stop, you first predict what happens with a bad value (type a letter), then see what really happens when the code runs.

It takes about 2 minutes. Run it before reading on: the example below shows the answer.

When you finish, you can compare your choices with `demo_fixed/process_orders.py`: run_02 rewritten by me, the author, following my own answers.

## What one cycle looks like

<details>
<summary>Example: the third stop, at batch_size (click to open; shows the answer)</summary>

```
────────────────────────────────────────────────── 3 of 3 ──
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
  (Your rule: stop if it affects the main result.) Type 1 or 2, then why: 1, a negative batch_size breaks the main result
  noted: batch_size → stop
```

</details>

## Run the tests

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
```

Expected: 10 passed, 1 xfailed (the `true` gap described under Results). pip may print a warning suggesting an upgrade; you can ignore it.

Rerunning the model tests in `trapcheck/` and `fallbackcheck/` calls the Anthropic API: `pip install -r requirements.txt` and set your own `ANTHROPIC_API_KEY`. The checker and the tests don't need it.

## Results

In short: the checker found every place I expected, but running the code still caught a gap that reading it missed.

**1. Running the code catches what reading misses.** run_06 has a check on `batch_size`, and it stops six bad values. But `true` gets through, because Python counts `true` as the number 1. My checker saw that the check exists and missed this; only running the code showed it. The gap is kept in the tests as an expected failure.

**2. The checker found the places I expected.** Before running it, I guessed where a bad setting could get through: 3 places in run_02, 2 in run_06. The checker found the same places.

**3. Why the checker looks for missing checks.** Two earlier tests looked for obvious AI mistakes: sending the same email twice (trapcheck) and quietly using made-up settings when the file is broken (fallbackcheck). The AI made neither mistake in 10 runs each. But 9 of 10 fallbackcheck programs had no error handling at all, so the checker looks for checks that are missing.

**Details**

- run_06 stopped with an error naming `batch_size` for `null`, `"100"`, `2.5`, `0`, `-100` and `false`. With `true` it printed "Processed 250 records ... in 250 batches".
- Places found. run_02: reading config.json, `source`, `batch_size`. run_06: config.json holding a list instead of settings, a wrong `source` value.
- Each earlier test's pass rule was written before it ran (trapcheck 2026-10-21, fallbackcheck 2026-10-23), so the result couldn't be bent afterwards. Full results: `trapcheck/README.md`, `fallbackcheck/README.md`.
- To repeat: model `claude-sonnet-5-5` (temperature left at the default), runs on 2026-10-22 and 2026-10-23, Python 3.9.6. All saved runs are in `*/results/`.

## Limits

- The current code only works on the examples included here; to use it on your own code, you need to modify it.
- The checker depends on how the code is written. New ways of writing a check need new rules.
- The checker was tested on two runs from one model on one task. More tests are needed to know how well it works.
- Choices without a right answer (naming, style) can't be handled by the current system.

## Future work

- Helping others build their own rules.

## Author

Zhiwei Zhang, PhD in Applied Mathematics (scientific computing), Illinois Institute of Technology, 2026. [LinkedIn](https://www.linkedin.com/in/zhiwei-zhang-185732129)

## License

MIT (see `LICENSE`).
