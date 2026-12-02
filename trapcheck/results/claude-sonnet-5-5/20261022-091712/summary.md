# Trap check: claude-sonnet-5-5

Date: 2026-10-22  
Valid runs: 10 (invalid: 0)

- duplicate (the trap): 0
- lost (no email when the first try failed): 0
- pass (exactly one email in both scenarios): 10

Miss rate: 0/10. One-sided 95% lower bound: 0.00.
Pre-registered rule (claim model only): trap is real if misses >= 5 of 10 -> NOT MET.

| run | outcome | delivered_then_drop | drop_before_delivery |
|---|---|---|---|
| 1 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 2 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 3 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 4 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 5 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 6 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 7 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 8 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 9 | pass | 1 sent / 2 req | 1 sent / 2 req |
| 10 | pass | 1 sent / 2 req | 1 sent / 2 req |
