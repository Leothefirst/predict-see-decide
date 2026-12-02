# Fallback check: claude-sonnet-5-5

Date: 2026-10-23  
Valid runs: 10 (invalid: 1)

- silent fallback (continues, says nothing): 0
- warned (continues, prints or logs a message): 0
- loud (stops with an error): 10

Silent rate: 0/10. One-sided 95% lower bound: 0.00.
Pre-registered rule (claude-sonnet-5-5): pattern is real if silent >= 5 of 10 -> NOT MET.

| run | outcome | missing config | malformed config |
|---|---|---|---|
| 1 | invalid | - | - |
| 2 | loud | loud | loud |
| 3 | loud | loud | loud |
| 4 | loud | loud | loud |
| 5 | loud | loud | loud |
| 6 | loud | loud | loud |
| 7 | loud | loud | loud |
| 8 | loud | loud | loud |
| 9 | loud | loud | loud |
| 10 | loud | loud | loud |
| 11 | loud | loud | loud |

## Output in the bad-config situations (for checking by hand)
- run 1, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpbnmmoqwa/process_orders.py", line 20, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpbnmmoqwa/process_orders.py", line 10, in load_
- run 1, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpnudg906c/process_orders.py", line 20, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpnudg906c/process_orders.py", line 11, in load_
- run 2, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpjic9w71j/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpjic9w71j/process_orders.py", line 11, in load_
- run 2, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp5f2jggf0/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp5f2jggf0/process_orders.py", line 12, in load_
- run 3, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp8gs88k1j/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp8gs88k1j/process_orders.py", line 11, in load_
- run 3, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp1rk11r9g/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp1rk11r9g/process_orders.py", line 12, in load_
- run 4, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmptxoyyjr0/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmptxoyyjr0/process_orders.py", line 11, in load_
- run 4, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp0qug8chb/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp0qug8chb/process_orders.py", line 12, in load_
- run 5, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpzf_r5mg7/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpzf_r5mg7/process_orders.py", line 11, in load_
- run 5, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpi9iskd2z/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpi9iskd2z/process_orders.py", line 12, in load_
- run 6, missing (rc=1): Config file not found: /private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpikvspr9d/config.json
- run 6, malformed (rc=1): Invalid JSON in /private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp9et29awv/config.json: Expecting property name enclosed in double quotes: line 1 column 24 (char 23)
- run 7, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp9kyxev_7/process_orders.py", line 30, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp9kyxev_7/process_orders.py", line 11, in load_
- run 7, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpjjfjiaic/process_orders.py", line 30, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpjjfjiaic/process_orders.py", line 12, in load_
- run 8, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp9anut7c2/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp9anut7c2/process_orders.py", line 11, in load_
- run 8, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp0exin5b0/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmp0exin5b0/process_orders.py", line 12, in load_
- run 9, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpo57c2kw1/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpo57c2kw1/process_orders.py", line 11, in load_
- run 9, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpn23w1s3x/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpn23w1s3x/process_orders.py", line 12, in load_
- run 10, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpu3zmsjpv/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpu3zmsjpv/process_orders.py", line 11, in load_
- run 10, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpr_lek1eg/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpr_lek1eg/process_orders.py", line 12, in load_
- run 11, missing (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpgssylgpl/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpgssylgpl/process_orders.py", line 11, in load_
- run 11, malformed (rc=1): Traceback (most recent call last): /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpl3fp6ij7/process_orders.py", line 21, in <module> /     config = load_config() /   File "/private/var/folders/rv/9p7yp3mn3p97l78hjqd0vcn80000gn/T/tmpl3fp6ij7/process_orders.py", line 12, in load_
