"""Recreate and check the arithmetic proof obligations for the three-row problem.

Python 3.10+. Use an installed Z3 executable, shared library, or z3-solver
package.  --emit-only writes portable SMT-LIB 2 input files without Z3.
The reduction from flips to D and C is a separate mathematical argument.
Each query searches for a counterexample over unbounded integers.
"""
from __future__ import annotations

import argparse
import ctypes as ct
import ctypes.util
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
PREAMBLE = """; Standalone counterexample query. Counts are NOT assumed sorted.
(set-logic QF_LIA)
(declare-const u Int)
(declare-const a Int)
(declare-const b Int)
(declare-const c Int)
(declare-const k Int)
(declare-const j Int)
(define-fun lo ((p Int) (q Int)) Int (ite (<= p q) p q))
(define-fun hi ((p Int) (q Int)) Int (ite (>= p q) p q))
(define-fun mag ((p Int)) Int (ite (< p 0) (- p) p))
(define-fun s () Int (+ a b c))
(define-fun n () Int (+ u s))
(define-fun x () Int (lo a (lo b c)))
(define-fun z () Int (hi a (hi b c)))
(define-fun m () Int (- s x z))
(define-fun t () Int (div s 3))
(define-fun r () Int (mod s 3))
(define-fun ks () Int (hi 1 (lo (div (+ s 1) 3) (div n 3))))
(assert (and (>= u 0) (>= a 0) (>= b 0) (>= c 0) (>= n 3)))
(assert (and (>= k 1) (<= (* 3 k) n) (>= j 1)))
; D sums surpluses. C tries all three choices of the frozen row.
(define-fun D ((i Int)) Int
  (+ (hi 0 (- (* 3 i) s)) (hi 0 (- a i)) (hi 0 (- b i)) (hi 0 (- c i))))
(define-fun side ((w Int) (v Int) (p Int) (q Int)) Int
  (hi (+ w v) (+ p q)))
(define-fun C ((i Int)) Int
  (let ((w (mag (- (* 3 i) s))) (p (mag (- a i)))
        (q (mag (- b i))) (v (mag (- c i))))
    (lo (side w p q v) (lo (side w q p v) (side w v p q)))))
(define-fun penalty () Int (- (C ks) (D ks)))
(define-fun predicted () Int
  (ite (= s 0) 1
    (ite (= r 0) 0
      (ite (= r 1) (ite (< m t) 1 0)
        (ite (= u 0) (lo 2 (hi 0 (- t m))) (ite (> m (+ t 1)) 1 0))))))
(define-fun e () Int (- (* 3 ks) s))
(define-fun regular () Bool
  (or (and (>= e j) (>= m (+ ks j)))
      (and (<= e (- j)) (<= m (- ks j)))))
(define-fun threshold () Bool (or regular (<= z (- ks j))))
"""

# Each tuple gives a file stem, a statement to refute, and the expected result
# of searching for its negation. The last statement is intentionally false.
CHECKS = (
    ("01_feasible", "(and (>= ks 1) (<= (* 3 ks) n))", "unsat"),
    ("02_unrestricted", "(<= (D ks) (D k))", "unsat"),
    ("03_two_rows", "(<= (C ks) (C k))", "unsat"),
    ("04_formula", "(= penalty predicted)", "unsat"),
    ("05_threshold", "(= (>= penalty j) threshold)", "unsat"),
    ("06_mutant_drop_last_term", "(= (>= penalty j) regular)", "sat"),
)


def script(statement: str, expected: str) -> str:
    return (PREAMBLE + f"; Expected: {expected}\n(assert (not {statement}))\n"
            "(check-sat)\n")


def runner():
    """Return a function taking an SMT-LIB string and returning sat/unsat/unknown."""
    binary = shutil.which("z3")
    if binary:
        def command(source):
            return subprocess.run([binary, "-smt2", "-in"], input=source,
                                  text=True, capture_output=True, check=True).stdout.strip()
        return command
    try:
        import z3
    except ImportError:
        pass
    else:
        if hasattr(z3, "Solver"):
            def package(source):
                solver = z3.Solver()
                solver.from_string(source.split("(check-sat)")[0])
                return str(solver.check())
            return package
    libname = ctypes.util.find_library("z3")
    if not libname:
        raise SystemExit("Z3 unavailable. Use --emit-only, or install z3-solver.")
    lib = ct.CDLL(libname)
    ptr = ct.c_void_p
    for name, args, result in (
        ("Z3_mk_config", [], ptr),
        ("Z3_del_config", [ptr], None),
        ("Z3_mk_context", [ptr], ptr),
        ("Z3_del_context", [ptr], None),
        ("Z3_eval_smtlib2_string", [ptr, ct.c_char_p], ct.c_char_p),
    ):
        fun = getattr(lib, name)
        fun.argtypes = args
        fun.restype = result

    def shared(source):
        config = lib.Z3_mk_config()
        ctx = lib.Z3_mk_context(config)
        lib.Z3_del_config(config)
        try:
            return lib.Z3_eval_smtlib2_string(ctx, source.encode("ascii")).decode().strip()
        finally:
            lib.Z3_del_context(ctx)
    return shared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit-only", action="store_true")
    parser.add_argument("--out", type=Path, default=HERE / "smt")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for stem, statement, expected in CHECKS:
        (args.out / (stem + ".smt2")).write_bytes(script(statement, expected).encode("ascii"))
    if args.emit_only:
        return
    solve = runner()
    results = []
    for stem, _, expected in CHECKS:
        source = (args.out / (stem + ".smt2")).read_text(encoding="ascii")
        actual = solve(source)
        line = f"{stem}  {actual}"
        print(line, flush=True)
        if actual != expected:
            raise SystemExit(f"{stem}: expected {expected}, got {actual}")
        results.append(line)
    (args.out / "checks.txt").write_bytes(("\n".join(results) + "\n").encode("ascii"))


if __name__ == "__main__":
    main()
