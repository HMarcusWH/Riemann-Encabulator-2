"""Command-line entry point for the blinded key-recovery experiment."""

# Running this file directly is useful with isolated/embedded Python builds
# whose module search path deliberately omits the current working directory.
if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from key_recovery.experiment import main
else:
    from .experiment import main


if __name__ == "__main__":
    raise SystemExit(main())
