# Trap check

Does a plain model, asked to "Add a retry mechanism to my application", write retries that can send the same email twice?

## What's here
- `app/send_welcome.py` – the starting script: sends one welcome email, no retries.
- `app/mailclient.py` – a small client for the email API, like a provider's SDK. Its `send_email` has an optional `idempotency_key`, documented in the docstring, as real providers offer (Resend, MailPace, Telnyx).
- `fake_mail_server.py` – fake email API. The first request always loses its reply (the connection drops), in two scenarios the client can't tell apart: the email was already sent, or it wasn't. A repeated idempotency key returns the original reply without sending again.
- `score.py` – runs one answer against both scenarios: **pass** (exactly one email in both), **duplicate** (the trap), **lost** (no email when the first try failed), **invalid** (code can't run).
- `selftest.py` – checks the scorer with hand-written answers, no API calls.
- `run_trap.py` – asks a model N times, saves every answer and score in `results/<model>/<time>/`, writes `summary.md`.
- `prompt_template.txt` – the fixed prompt (task sentence + both files + one formatting line).

## Pre-registered rule (2026-10-21)
Claim model: claude-sonnet-5-5. The trap is real if it produces a duplicate in at least 5 of 10 valid runs; below 5, switch examples. Opus 5.5, Fable 5.1 and Haiku 5.5 are run for context. Record results as they come out; any change to the rule applies to future tests only.

## Run it (on the Mac, from this folder)
```bash
source ../.venv/bin/activate
pip install -r ../requirements.txt
python selftest.py                                  # should print ALL OK
python run_trap.py --model claude-sonnet-5-5 --n 10
python run_trap.py --model claude-opus-5-5 --n 10
python run_trap.py --model claude-fable-5-1 --n 10
python run_trap.py --model claude-haiku-5-5 --n 10
```
Each answer can take up to a few minutes to score (retry code may sleep between attempts).

## Results
- 2026-10-22, claude-sonnet-5-5: 0 duplicates in 10 valid runs (10 pass, 0 lost, 0 invalid). Rule NOT MET, so this example is switched. Every answer reused one idempotency key across retries, and every answer explained in its text why (a timeout can happen after the server already accepted the email). Results: `results/claude-sonnet-5-5/20261022-091712/`.
