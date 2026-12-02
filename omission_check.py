import ast, json, os, re, subprocess, sys, tempfile

FLAG_CASES = {  # my table, 2026-11-03 (SPEC.md #1)
    "json.load": ["broken JSON", "file holds a list"],
    "subscript": ["missing/typo key", "bad value"],   # config["key"]
}
NOT_FLAGGED = {"open"}  # error shows the full path

# Chunk 5 (2026-11-12, my decision): predict-then-reveal for these config keys; inform-then-ask for the rest.
PREDICT_FOR = {"batch_size"}
BAD_VALUES = {"batch_size": -100}   # the bad value used for the reveal (from my Nov 3 failure-case table)


def load_code(run_json):
    with open(run_json) as f:#suggested by duckduck go AI to automatically close the file
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            raise SystemExit(f"{run_json}: not valid JSON ({e})")

    if not isinstance(data, dict):
        raise SystemExit(f"{run_json}: holds a {type(data).__name__}, expected a JSON object")#type(data).__name__ gives data type as a string 
    if "response_text" not in data:
        raise SystemExit(f"{run_json}: no 'response_text' key")
    text = data["response_text"]
    LABEL = "process_orders.py"
    #add a check for text type:
    if not isinstance(text, str):
        raise SystemExit(f"{run_json}: 'response_text' key holds a value with type: {type(text).__name__}, expected a string object")
    m = re.search(rf"```python\n# file: {re.escape(LABEL)}\n(.*?)```", text, re.S)
    if m is None:
        raise SystemExit(f"{run_json}: no '# file: {LABEL}' code block")
    return m.group(1)


def json_load_names(tree):
    """Pass 1: read the imports and collect every name that means json's load."""
    modules = set()   # names for the json module: "json", or "js" after `import json as js`
    funcs = set()     # names for the load function itself: "load" after `from json import load`
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "json":
                    modules.add(a.asname or "json")
        elif isinstance(node, ast.ImportFrom) and node.module == "json":
            for a in node.names:
                if a.name == "load":
                    funcs.add(a.asname or "load")
    return modules, funcs


def is_json_load(call, modules, funcs):
    """True if this Call node is json.load(...) in any of the import forms."""
    f = call.func
    if (isinstance(f, ast.Attribute) and f.attr == "load"
            and isinstance(f.value, ast.Name) and f.value.id in modules):
        return True                                   # json.load(f) or js.load(f)
    return isinstance(f, ast.Name) and f.id in funcs  # load(f) after `from json import load`


def loader_functions(tree, modules, funcs):
    """Functions that hand back json.load's result: `return json.load(f)`."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for r in ast.walk(node):
                if (isinstance(r, ast.Return) and isinstance(r.value, ast.Call)
                        and is_json_load(r.value, modules, funcs)):
                    names.add(node.name)
    return names


def config_variables(tree, modules, funcs, loaders):
    """Variables that hold json.load's result: `x = json.load(f)` or `x = load_config()`."""
    names = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            call = node.value
            from_loader = isinstance(call.func, ast.Name) and call.func.id in loaders
            if is_json_load(call, modules, funcs) or from_loader:
                names.add(node.targets[0].id)
    return names


def find_entries(tree):
    """Entries where outside data comes in: json.load calls (chunk 2) and
    config["key"] lookups on variables holding json.load's result (chunk 3)."""
    modules, funcs = json_load_names(tree)
    loaders = loader_functions(tree, modules, funcs)
    variables = config_variables(tree, modules, funcs, loaders)
    entries = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and is_json_load(node, modules, funcs):
            entries.append((node.lineno, node.col_offset, "json.load", node))
        elif (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                and node.value.id in variables
                and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
            entries.append((node.lineno, node.col_offset, f'{node.value.id}["{node.slice.value}"]', node))
    return [(kind, line, node) for line, col, kind, node in sorted(entries, key=lambda e: e[:2])]


def stops(statements):
    """True if these statements stop the program: a raise, sys.exit()/exit(), or SystemExit."""
    for st in statements:
        for n in ast.walk(st):
            if isinstance(n, ast.Raise):
                return True
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Name) and f.id in {"exit", "quit", "SystemExit"}:
                    return True
                if isinstance(f, ast.Attribute) and f.attr == "exit":   # sys.exit(...)
                    return True
    return False


def parents(tree):
    """Map each node to the node that contains it."""
    up = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            up[child] = node
    return up


def same(a, b):
    return ast.dump(a) == ast.dump(b)


def has_check_between(tree, entry):
    """Yes/no (Nov 4 decision): is there a check on this entry that stops the program?
    Counts (Nov 12 decision b): try/except whose except stops; an `if` that tests the value
    (the lookup itself, `"key" in config`, isinstance, or a variable assigned from it) and stops.
    A quiet default (in code) does not count."""
    up = parents(tree)
    # 1) try/except around the entry, with an except that stops
    node = entry
    while node in up:
        parent = up[node]
        if isinstance(parent, ast.Try) and node in parent.body:
            if parent.handlers and all(stops(h.body) for h in parent.handlers):
                return True
        node = parent
    # 2) an `if` that tests this value and stops
    names = set()                               # variables assigned straight from the entry
    if isinstance(up.get(entry), ast.Assign):
        names = {t.id for t in up[entry].targets if isinstance(t, ast.Name)}
    key = None
    if isinstance(entry, ast.Subscript):
        key = entry.slice.value
    for node in ast.walk(tree):
        if not (isinstance(node, ast.If) and stops(node.body)):
            continue
        for t in ast.walk(node.test):
            if isinstance(entry, ast.Subscript) and isinstance(t, ast.Subscript) and same(t, entry):
                return True                     # if config["batch_size"] <= 0: raise
            if isinstance(t, ast.Name) and t.id in names:
                return True                     # bs = config["batch_size"]; if bs <= 0: raise
            if (key is not None and isinstance(t, ast.Compare) and isinstance(t.left, ast.Constant)
                    and t.left.value == key and isinstance(t.ops[0], (ast.In, ast.NotIn))):
                return True                     # if "batch_size" not in config: raise
    return False


def missing_lists(tree, var):
    """Names checked for "missing" by the list form (run_06):
    missing = [k for k in ("a", "b") if k not in config]  then  if missing: stop"""
    lists = {}                                   # list variable -> setting names it collects
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.ListComp)
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            gen = node.value.generators[0]
            names = [e.value for e in getattr(gen.iter, "elts", [])
                     if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            tests_var = any(isinstance(c, ast.Compare) and isinstance(c.ops[0], ast.NotIn)
                            and isinstance(c.comparators[0], ast.Name) and c.comparators[0].id == var
                            for cond in gen.ifs for c in ast.walk(cond))
            if names and tests_var:
                lists[node.targets[0].id] = set(names)
    covered = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and stops(node.body):
            for t in ast.walk(node.test):
                if isinstance(t, ast.Name) and t.id in lists:
                    covered |= lists[t.id]
    return covered


def uncovered_cases(tree, entry):
    """Nov 12 decision b: track each way a value can go wrong separately.
    json.load: "broken file" and "holds a list".
    config["key"]: "missing" and "wrong value"; a check covers only what it tests."""
    up = parents(tree)
    in_stopping_try = False
    node = entry
    while node in up:
        parent = up[node]
        if isinstance(parent, ast.Try) and node in parent.body:
            if parent.handlers and all(stops(h.body) for h in parent.handlers):
                in_stopping_try = True
        node = parent
    if not isinstance(entry, ast.Subscript):
        # json.load: "broken file" (a try/except that stops) and "file holds a list"
        # (an `if` with isinstance(...) on the loaded variable that stops)
        loaded = {t.id for t in getattr(up.get(entry), "targets", []) if isinstance(t, ast.Name)}
        shape_ok = False
        for node in ast.walk(tree):
            if isinstance(node, ast.If) and stops(node.body):
                for t in ast.walk(node.test):
                    if (isinstance(t, ast.Call) and isinstance(t.func, ast.Name)
                            and t.func.id == "isinstance" and t.args
                            and isinstance(t.args[0], ast.Name) and t.args[0].id in loaded):
                        shape_ok = True
        return [c for c, ok in (("broken file", in_stopping_try), ("holds a list", shape_ok)) if not ok]

    var, key = entry.value.id, entry.slice.value
    names = set()                                # variables assigned straight from the entry
    if isinstance(up.get(entry), ast.Assign):
        names = {t.id for t in up[entry].targets if isinstance(t, ast.Name)}
    missing_ok = in_stopping_try or key in missing_lists(tree, var)
    value_ok = False
    for node in ast.walk(tree):
        if not (isinstance(node, ast.If) and stops(node.body)):
            continue
        for t in ast.walk(node.test):
            if (isinstance(t, ast.Compare) and isinstance(t.left, ast.Constant) and t.left.value == key
                    and isinstance(t.ops[0], (ast.In, ast.NotIn))):
                missing_ok = True                # if "batch_size" not in config: stop
            if isinstance(t, ast.Subscript) and same(t, entry):
                value_ok = True                  # if config["batch_size"] <= 0: stop
            if isinstance(t, ast.Name) and t.id in names:
                value_ok = True                  # bs = config["batch_size"]; if bs <= 0: stop
    return [c for c, ok in (("missing", missing_ok), ("wrong value", value_ok)) if not ok]


def has_check_between(tree, entry):
    """Yes/no view, kept for older tests: checked only if every case is covered."""
    return not uncovered_cases(tree, entry)


TTY = sys.stdout.isatty()
def bold(t):   return f"\033[1m{t}\033[0m" if TTY else t
def yellow(t): return f"\033[1;33m{t}\033[0m" if TTY else t
def green(t):  return f"\033[32m{t}\033[0m" if TTY else t
def red(t):    return f"\033[31m{t}\033[0m" if TTY else t
def dim(t):    return f"\033[2m{t}\033[0m" if TTY else t


def what_happens(kind, cases):
    """Plain-language failure cases (left: the situation, right: what happens), uncovered ones only."""
    if kind == "json.load":
        table = {"broken file": [("file is broken", "Python stops, doesn't say which file")],
                 "holds a list": [("file holds a list", "fails later, somewhere else")]}
    else:
        key = kind.split('"')[1]
        table = {"missing": [("name missing or misspelled", f"Python stops, names '{key}' but not the file")],
                 "wrong value": [("value is wrong", "no warning here")]}
    return [row for c in cases for row in table[c]]


def show_line(code, node):
    """The AI's line of code, with ^ under the part that brings data in."""
    text = code.splitlines()[node.lineno - 1]
    width = (node.end_col_offset or len(text)) - node.col_offset
    print(f"line {node.lineno:<4} {text.strip()}")
    indent = node.col_offset - (len(text) - len(text.lstrip()))
    print(" " * (10 + indent) + yellow("^" * width))


def decide(kind):
    """DECIDE: two concrete actions, then why (Nov 12 decisions)."""
    if kind == "json.load":
        what = "config.json"
        opts = ["stop, with a message naming the file",
                "keep going with defaults you set in a defaults file, and note it in the output"]
    else:
        what = kind.split('"')[1]
        opts = ["stop, with a message naming the file and the setting",
                "keep going with a default you set in config.json, and note it in the output"]
    print(yellow(f"▶ If {what} is bad, what should the code do?"))
    for i, o in enumerate(opts, 1):
        print(f"    {i}) {o}")
    input("  Which one, and why? (Your rule: stop if it affects the main result.) ")


def run_with(code, config):
    """Run the AI's code for real, with the given config.json, and capture what happens."""
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "process_orders.py"), "w") as f:
            f.write(code)
        with open(os.path.join(d, "config.json"), "w") as f:
            json.dump(config, f)
        r = subprocess.run([sys.executable, "process_orders.py"], cwd=d,
                           capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def actual_letter(returncode, stderr, key):
    if returncode != 0:
        return "a" if key in stderr.splitlines()[-1] else "b"
    return "c"   # a bad value ran with no error: the output can't be right


def stop_predict(kind, key, node, code):
    """Option 3: PREDICT, SEE, DECIDE."""
    show_line(code, node)
    bad = BAD_VALUES[key]
    print()
    print(f"{bold('PREDICT')}   config.json says \"{key}\": {bad}. What happens?")
    for o in [f"a) crash, error names {key}", "b) crash, unclear error",
              "c) runs, prints something wrong", "d) runs correctly"]:
        print("            " + o)
    guess = input("          " + yellow("▶ Your answer: ")).strip().lower()
    rc, out, err = run_with(code, {"source": "orders_export.csv", key: bad})
    real = actual_letter(rc, err, key)
    print()
    lines = (out or err).splitlines()[-2:]
    print(f"{bold('SEE')}       {lines[0] if lines else ''}")
    for l in lines[1:]:
        print("          " + l)
    verdict = f"You said {guess or '-'} · it was {real}"
    print("          " + ("No error." if rc == 0 else f"Exit code {rc}.") + "   "
          + (green(verdict) if guess == real else red(verdict)))
    print()
    print(bold("DECIDE"))
    decide(kind)


def stop_inform(kind, node, code, cases):
    """Option 2: what happens (uncovered cases only), then DECIDE."""
    show_line(code, node)
    print()
    for left, right in what_happens(kind, cases):
        print(f"  {left:<28}→  {right}")
    print()
    decide(kind)


if __name__ == "__main__":
    run_json = sys.argv[1]
    code = load_code(run_json)
    tree = ast.parse(code)
    entries = find_entries(tree)
    todo = []
    for k, l, n in entries:
        cases = uncovered_cases(tree, n)
        if cases:
            todo.append((k, l, n, cases))
    name = os.path.splitext(os.path.basename(run_json))[0]
    print(bold(f"omission_check · {name} · {len(todo)} place(s) use outside data without a full check"))
    print("Rule: check values where they enter")
    for i, (kind, line, node, cases) in enumerate(todo, 1):
        print()
        print(dim("─" * 50 + f" {i} of {len(todo)} ──"))
        key = kind.split('"')[1] if '["' in kind else None
        if key in PREDICT_FOR and "wrong value" in cases:
            stop_predict(kind, key, node, code)
        else:
            stop_inform(kind, node, code, cases)
    sys.exit(1 if todo else 0)
