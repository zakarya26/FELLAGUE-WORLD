# v2.68 — Real-Time Adaptive Network Optimization

## Added
- Added a bounded adaptive replication-policy controller driven by RTT, packet loss, and jitter.
- Added three policy tiers: excellent, stable, and constrained.
- Added degradation/recovery hysteresis to reduce rapid policy oscillation.
- Added policy revisions so an integration layer can detect actual changes and avoid redundant updates.
- Kept authoritative server simulation, combat validation, and hit registration outside the adaptive policy.
- Added strict validation for non-finite, boolean, malformed, and out-of-range metrics.

## Safety boundaries
- The controller returns advisory settings only. It does not migrate matches, change server tick rate, relax movement/combat validation, or make client state authoritative.
- Snapshot rate and interpolation settings must be applied by the networking integration layer and validated under real load before production rollout.
- The current change is backend policy logic; live Godot 4.8 and Android integration remains a separate validation step.
