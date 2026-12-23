# Test report — v2.11

Automated backend unit tests cover the cloud provisioning boundary: disabled-by-default behavior, valid create, idempotent replay, idempotency conflict, strict schema, resource bounds, durable status, provider-state refresh, sanitized provider failures, and unknown requests.

Runtime against a commercial cloud provider and Godot engine was not performed. Such validation requires operator-owned provider credentials, account configuration, a concrete provider adapter, and the Godot 4.8 runtime.
