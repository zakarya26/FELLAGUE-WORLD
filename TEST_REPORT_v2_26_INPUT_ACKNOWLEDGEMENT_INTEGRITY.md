# TEST REPORT — v2.26 INPUT ACKNOWLEDGEMENT INTEGRITY

## Automated contract coverage
- Future acknowledgements beyond the locally issued input sequence are rejected.
- Acknowledgement advancement is monotonic.
- Missing entries caused by bounded-history rollover fall back to the authoritative pose baseline.
- Prediction history retirement occurs only after acknowledgement validation.
- New-session reset clears acknowledgement diagnostics.

## Runtime status
Static/backend tests can verify the source contracts, but they cannot establish Godot 4.8 parser/runtime correctness or real-world latency behavior. Those remain required integration checks.
