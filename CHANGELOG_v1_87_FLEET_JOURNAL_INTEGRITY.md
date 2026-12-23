# v1.87 — Fleet Journal Integrity Gate

## Added
- Startup verification of the append-only JSONL journal using its sequence and SHA-256 hash chain.
- Cross-check of the verified journal sequence/head against the durable state snapshot.
- Fail-closed matchmaking admission when the journal is invalid or does not match its snapshot.
- Authenticated fleet snapshot fields: `durability.integrity_ok` and `durability.integrity_error`.

## Safety
- A valid journal is not enough if its sequence or head differs from the snapshot.
- The supervisor never repairs, truncates, or silently rewrites a damaged journal.
- Existing interrupted-match port reservations remain unchanged.
- This is control-plane audit protection, not live Godot battle recovery.
