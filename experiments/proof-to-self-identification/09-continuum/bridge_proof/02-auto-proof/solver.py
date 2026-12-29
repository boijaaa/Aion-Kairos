"""Evaluate complete SMT-LIB scripts with an installed solver."""
import ctypes as ct
import ctypes.util
import shutil,subprocess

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

