# Test report — v1.78 Regional Accounts

## Automated checks executed

- Regional account static audit: **10/10 passed**.
- Previous regional server configuration audit: **6/6 passed**.
- Account backend unit tests: **6/6 passed**.
  - Registration and signed-token profile lookup.
  - Case-insensitive duplicate username rejection.
  - Correct password login and wrong-password rejection.
  - MENA token rejected by the separate Europe account store.
  - Username/password policy validation.
  - Tampered-token rejection.
- Python bytecode compilation: passed.
- Existing project static check: **335 passed, 0 failed**.
- ZIP integrity: checked after packaging.

## Not executed

- Godot 4.8 import/parser/runtime test: Godot executable is not available in this environment.
- Live HTTPS API deployment and certificate validation.
- Live MENA/Europe dedicated-server authentication over public ENet.
- Android device UI test and multiple-device account login.
- Production load, penetration, backup/restore and operational security tests.

## Deployment status

No public account API or game server was provisioned. `auth_endpoint` and game `endpoint` remain blank by design. The account API must be deployed behind HTTPS, and the matching regional dedicated server must receive the same private `FELLAGUE_AUTH_SECRET` as that region's account API. Never include that secret in the client build.
