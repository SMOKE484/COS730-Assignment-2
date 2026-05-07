import time
import io
import sys
import ast
import random
import importlib.util
import os

# Base directory is wherever benchmark.py is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# =============================================================================
# HELPERS
# =============================================================================

def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def suppress_and_count(func):
    """Run func with stdout suppressed. Returns (result, interaction_count)."""
    buf = io.StringIO()
    old = sys.stdout
    sys.stdout = buf
    result = func()
    sys.stdout = old
    lines = [l for l in buf.getvalue().splitlines() if l.strip().startswith("[")]
    return result, len(lines)


def time_runs(func, n=1000):
    """Run func n times with output suppressed. Returns average seconds."""
    buf = io.StringIO()
    old = sys.stdout
    sys.stdout = buf
    start = time.perf_counter()
    for _ in range(n):
        func()
    elapsed = time.perf_counter() - start
    sys.stdout = old
    return elapsed / n



baseline  = load_module(os.path.join(BASE_DIR, "Original.py"),          "baseline")
optimised = load_module(os.path.join(BASE_DIR, "Optimised.py"), "optimised")

VALID_DATA = {
    "title":    "Deep Learning for Code Review Automation",
    "abstract": "This paper proposes a novel deep learning approach...",
    "author":   "J. Smith",
    "content":  "1. Introduction\n2. Methodology\n3. Results\n4. Conclusion"
}
INVALID_DATA = {
    "title":  "Incomplete Paper",
    "author": "J. Doe",
    "content": "Some content here"
}

random.seed(42)


# METRIC 1: INTERACTION COUNT
print("METRIC 1: NUMBER OF INTERACTIONS (METHOD CALLS)")
print("=" * 60)

def run_baseline_valid():
    random.seed(42)
    ui = baseline.build_system()
    ui.submit_research_output(VALID_DATA)

def run_optimised_valid():
    random.seed(42)
    ui = optimised.build_system()
    ui.submit_research_output(VALID_DATA)

def run_baseline_invalid():
    ui = baseline.build_system()
    ui.submit_research_output(INVALID_DATA)

def run_optimised_invalid():
    ui = optimised.build_system()
    ui.submit_research_output(INVALID_DATA)

_, b_valid_count   = suppress_and_count(run_baseline_valid)
_, o_valid_count   = suppress_and_count(run_optimised_valid)
_, b_invalid_count = suppress_and_count(run_baseline_invalid)
_, o_invalid_count = suppress_and_count(run_optimised_invalid)

print(f"  Valid submission   — Baseline:  {b_valid_count} interactions")
print(f"  Valid submission   — Optimised: {o_valid_count} interactions")
print(f"  Reduction:           {b_valid_count - o_valid_count} fewer interactions "
      f"({((b_valid_count - o_valid_count)/b_valid_count)*100:.1f}%)")
print()
print(f"  Invalid submission — Baseline:  {b_invalid_count} interactions")
print(f"  Invalid submission — Optimised: {o_invalid_count} interactions")


# METRIC 2: EXECUTION TIME
print()
print("METRIC 2: EXECUTION TIME (average over 1000 runs)")
print("=" * 60)

b_valid_time   = time_runs(run_baseline_valid,   1000)
o_valid_time   = time_runs(run_optimised_valid,  1000)
b_invalid_time = time_runs(run_baseline_invalid, 1000)
o_invalid_time = time_runs(run_optimised_invalid,1000)

print(f"  Valid submission   — Baseline:  {b_valid_time*1000:.4f} ms")
print(f"  Valid submission   — Optimised: {o_valid_time*1000:.4f} ms")
diff_valid = ((b_valid_time - o_valid_time) / b_valid_time) * 100
print(f"  Difference: {diff_valid:.1f}%")
print()
print(f"  Invalid submission — Baseline:  {b_invalid_time*1000:.4f} ms")
print(f"  Invalid submission — Optimised: {o_invalid_time*1000:.4f} ms")
diff_invalid = ((b_invalid_time - o_invalid_time) / b_invalid_time) * 100
print(f"  Difference: {diff_invalid:.1f}%")


# METRIC 3: CODE COMPLEXITY
print()
print("METRIC 3: CODE COMPLEXITY")
print("=" * 60)

def analyse_file(path):
    with open(path) as f:
        source = f.read()
    tree = ast.parse(source)

    classes = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            methods = [n for n in ast.walk(node) if isinstance(n, ast.FunctionDef)]
            lines   = node.end_lineno - node.lineno + 1
            deps    = set()
            for n in ast.walk(node):
                if isinstance(n, ast.Name) and n.id[0].isupper():
                    deps.add(n.id)
            deps.discard(node.name)
            classes[node.name] = {
                "methods":  len(methods),
                "lines":    lines,
                "deps":     len(deps)
            }
    total_lines   = sum(c["lines"]   for c in classes.values())
    total_methods = sum(c["methods"] for c in classes.values())
    total_deps    = sum(c["deps"]    for c in classes.values())
    return classes, total_lines, total_methods, total_deps

b_classes, b_lines, b_methods, b_deps = analyse_file(
    os.path.join(BASE_DIR, "Original.py"))
o_classes, o_lines, o_methods, o_deps = analyse_file(
    os.path.join(BASE_DIR, "Optimised.py"))

print(f"\n  {'Class':<25} {'B Methods':>10} {'O Methods':>10} "
      f"{'B Lines':>8} {'O Lines':>8} {'B Deps':>7} {'O Deps':>7}")
print(f"  {'-'*75}")

all_classes = sorted(set(list(b_classes.keys()) + list(o_classes.keys())))
for cls in all_classes:
    b = b_classes.get(cls, {"methods": 0, "lines": 0, "deps": 0})
    o = o_classes.get(cls, {"methods": 0, "lines": 0, "deps": 0})
    print(f"  {cls:<25} {b['methods']:>10} {o['methods']:>10} "
          f"{b['lines']:>8} {o['lines']:>8} {b['deps']:>7} {o['deps']:>7}")

print(f"  {'-'*75}")
print(f"  {'TOTAL':<25} {b_methods:>10} {o_methods:>10} "
      f"{b_lines:>8} {o_lines:>8} {b_deps:>7} {o_deps:>7}")

print(f"\n  Total lines:   Baseline={b_lines},  Optimised={o_lines}")
print(f"  Total methods: Baseline={b_methods}, Optimised={o_methods}")
print(f"  Total deps:    Baseline={b_deps},  Optimised={o_deps}")



# METRIC 4: MAINTAINABILITY — DEPENDENCIES PER CLASS
print()
print("METRIC 4: MAINTAINABILITY — DEPENDENCIES PER CLASS")
print("=" * 60)

key_classes = ["SubmissionController", "ReviewerManager",
               "EvaluationManager", "Reviewer", "UI"]

print(f"\n  {'Class':<25} {'Baseline Deps':>14} {'Optimised Deps':>15}")
print(f"  {'-'*55}")
for cls in key_classes:
    b_d = b_classes.get(cls, {}).get("deps", 0)
    o_d = o_classes.get(cls, {}).get("deps", 0)
    print(f"  {cls:<25} {b_d:>14} {o_d:>15}")

print()
print("SUMMARY TABLE")
print("=" * 60)
print(f"  {'Metric':<40} {'Baseline':>10} {'Optimised':>10} {'Change':>10}")
print(f"  {'-'*72}")
print(f"  {'Interactions (valid submission)':<40} {b_valid_count:>10} "
      f"{o_valid_count:>10} {b_valid_count-o_valid_count:>+10}")
print(f"  {'Exec time valid (ms)':<40} {b_valid_time*1000:>10.4f} "
      f"{o_valid_time*1000:>10.4f} "
      f"{(b_valid_time-o_valid_time)*1000:>+10.4f}")
print(f"  {'Total methods across all classes':<40} {b_methods:>10} "
      f"{o_methods:>10} {b_methods-o_methods:>+10}")
print(f"  {'Total lines of code':<40} {b_lines:>10} "
      f"{o_lines:>10} {b_lines-o_lines:>+10}")
print(f"  {'SubmissionController dependencies':<40} "
      f"{b_classes['SubmissionController']['deps']:>10} "
      f"{o_classes['SubmissionController']['deps']:>10} "
      f"{b_classes['SubmissionController']['deps']-o_classes['SubmissionController']['deps']:>+10}")