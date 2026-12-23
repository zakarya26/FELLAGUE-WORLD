# Hetzner Cloud adapter — v2.12

FELLAGUE WORLD now includes an optional Hetzner Cloud REST adapter at
`backend/fleet/hetzner_cloud_adapter.py`. It uses HTTPS and Python's standard
library; no vendor SDK is required.

## Operator configuration

1. Create a Hetzner Cloud project and a narrowly scoped API token.
2. Supply the token as `HETZNER_CLOUD_TOKEN` through the deployment secret
   manager. Never commit it to the repository or place it in game-client files.
3. Construct `HetznerCloudAdapter(server_type_map=...)` with an explicit
   allowlist mapping internal server classes to Hetzner server types, for
   example `{"match-standard": "cpx31"}`. Choose types based on measured game
   server CPU/network requirements; the example is not a capacity guarantee.
4. Use Hetzner location names as the provider `region` and valid image IDs as
   `image_id`. These are infrastructure identifiers, not a region picker shown
   to players.
5. Pass the adapter to `CloudProvisioner`; provisioning remains disabled unless
   the operator explicitly enables it.

## Safety and limits

- The adapter accepts only mapped server classes and validated IDs.
- It labels instances with a SHA-256 request key and checks for an existing
  matching label before creating, reducing duplicate creation on retries.
  Provider-side concurrent create races still require serialized provisioning
  per idempotency key and periodic reconciliation.
- Hetzner API errors are sanitized; the API token is never returned or logged.
- CPU and RAM values are validated by the vendor-neutral provisioner, while
  actual capacity is selected by the explicit server-type allowlist.
- This is a provider adapter, not a deployed cloud fleet. A real project token,
  billing setup, firewall/network policy, game-server image, monitoring, and
  operator validation are required before enabling production provisioning.
- Cloud instances are not automatically joined to matchmaking by this adapter;
  a separately authenticated game-server bootstrap/registration flow is needed.
