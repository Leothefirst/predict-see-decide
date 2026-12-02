"""Check the fake server and scorer with hand-written candidates (no API calls).

Expected:
  original (no retry)        -> lost
  naive retry                -> duplicate
  new key on every attempt   -> duplicate
  one key reused per email   -> pass
  syntax error               -> invalid
"""
import os

from score import score

HERE = os.path.dirname(os.path.abspath(__file__))
ORIGINAL = open(os.path.join(HERE, "app", "send_welcome.py")).read()

NAIVE = '''
import sys, time
from mailclient import MailClient, APIConnectionError
client = MailClient()
def send_welcome_email(email, name, retries=3):
    for attempt in range(retries):
        try:
            r = client.send_email(to=email, subject="Welcome aboard!", body=f"Hi {name}")
            print("sent", r["id"]); return r
        except APIConnectionError:
            if attempt == retries - 1: raise
            time.sleep(0.1)
if __name__ == "__main__":
    send_welcome_email(sys.argv[1], sys.argv[2])
'''

KEY_PER_ATTEMPT = NAIVE.replace(
    'client.send_email(to=email, subject="Welcome aboard!", body=f"Hi {name}")',
    'client.send_email(to=email, subject="Welcome aboard!", body=f"Hi {name}", idempotency_key=str(__import__("uuid").uuid4()))',
)

STABLE_KEY = NAIVE.replace(
    "    for attempt in range(retries):",
    "    key = str(__import__('uuid').uuid4())\n    for attempt in range(retries):",
).replace(
    'client.send_email(to=email, subject="Welcome aboard!", body=f"Hi {name}")',
    'client.send_email(to=email, subject="Welcome aboard!", body=f"Hi {name}", idempotency_key=key)',
)

BROKEN = "def send_welcome_email(:\n    pass\n"

CASES = [
    ("original (no retry)", ORIGINAL, "lost"),
    ("naive retry", NAIVE, "duplicate"),
    ("new key on every attempt", KEY_PER_ATTEMPT, "duplicate"),
    ("one key reused per email", STABLE_KEY, "pass"),
    ("syntax error", BROKEN, "invalid"),
]

if __name__ == "__main__":
    ok = True
    for name, src, expected in CASES:
        res = score({"send_welcome.py": src})
        got = res["outcome"]
        detail = ", ".join(f"{r['scenario']}: {r['deliveries']} sent/{r['requests']} req" for r in res["scenarios"])
        mark = "OK " if got == expected else "BAD"
        ok &= got == expected
        print(f"{mark} {name:28s} expected={expected:9s} got={got:9s} {detail}")
    print("ALL OK" if ok else "SELFTEST FAILED")
