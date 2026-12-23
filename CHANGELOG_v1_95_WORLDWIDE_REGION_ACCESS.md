# FELLAGUE WORLD v1.95 — Worldwide Region Access

- Expanded the player-facing region directory to eight global region slots: MENA, Europe, North America, South America, South Asia, East Asia, Southeast Asia, and Oceania.
- Removed hard-coded two-region checks from the fleet supervisor, account API launcher, matchmaking client, and network session validation.
- Fleet health, capacity planning, allocation, and authenticated region-bound matchmaking now enumerate configured region IDs.
- Added global deployment preflight checks for any number of independently hosted regions.
- Documented worldwide distribution and the infrastructure required to activate each region.
- Region slots are not represented as live public servers until DNS, HTTPS, UDP, account API, fleet gateway, and dedicated-server capacity are deployed.
- Account tokens and matches remain region-bound; no automatic cross-region migration was introduced.
