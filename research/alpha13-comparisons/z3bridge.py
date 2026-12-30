"""Small Z3 C API binding for internally generated SMT-LIB obligations only."""
import os
import ctypes as c
from ctypes.util import find_library

_lib = c.CDLL(os.getenv("Z3_LIBRARY") or find_library("z3") or "libz3.so.4")
ptr = c.c_void_p
_handler = c.CFUNCTYPE(None, ptr, c.c_int)


def _api(name, result, *inputs):
    op = getattr(_lib, "Z3_" + name)
    op.argtypes = inputs
    op.restype = result
    return op


_config = _api("mk_config", ptr)
_free_config = _api("del_config", None, ptr)
_context = _api("mk_context", ptr, ptr)
_free_context = _api("del_context", None, ptr)
_on_error = _api("set_error_handler", None, ptr, _handler)
_eval = _api("eval_smtlib2_string", c.c_char_p, ptr, c.c_char_p)
version = _api("get_full_version", c.c_char_p)().decode()


def check(smtlib_without_check_sat):
    """Call from one thread. Never treat a timeout, error or unknown as a proof."""
    source = "(set-option :timeout 5000)\n" + smtlib_without_check_sat + "\n(check-sat)\n"
    errors = []
    handler = _handler(lambda ctx, code: errors.append(code))
    cfg = _config()
    try:
        ctx = _context(cfg)
    finally:
        _free_config(cfg)
    try:
        _on_error(ctx, handler)
        text = (_eval(ctx, source.encode()) or b"").decode().strip()
        if errors or text not in {"sat", "unsat"}:
            raise ValueError(f"unresolved Z3 obligation {errors} {text[:200]!r}")
        return text
    finally:
        _free_context(ctx)
