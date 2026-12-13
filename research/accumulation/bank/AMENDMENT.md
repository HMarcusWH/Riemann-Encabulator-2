# Pre-admission implementation correction

The first generator run aborted during matrix construction before emitting a bank. SymPy 1.14 cannot cast a relational BooleanFalse to int via int(i>j). Explicitly convert the relation to a native Boolean with int(bool(i>j)). This is the only source change. Keep the first private seed unchanged and preserve the original digest in FIRST.sha256. The original generator can be reconstructed by reversing this one replacement. No checker or protocol changed.
