# FELLAGUE WORLD v2.30 — Shot Request Replay Protection

## Changes
- Added a monotonically increasing client shot-request sequence to authoritative fire requests.
- The server rejects zero, negative, duplicate, and out-of-order request sequence values per peer.
- The server consumes each new request ID before cadence and ammunition checks, so retrying a rejected request cannot later create an unintended shot.
- Request sequence state is cleared when a peer disconnects and when the match/session state is reset.
- Weapon cadence, ammunition, target selection, terrain obstruction checks, damage, and combat event publication remain server-authoritative.

## Validation scope
- Added source-contract tests for client sequence generation, server replay rejection, request consumption order, and cleanup.
- Full backend test suite and static validation results are recorded in the accompanying v2.30 test report.
- Godot 4.8 runtime and real multi-client packet-replay testing require a Godot runtime and network test environment.
