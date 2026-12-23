# Worldwide region directory — v1.96

FELLAGUE WORLD is globally distributed. The region list is **not** a list of supported countries, a fixed set of continents, or a maximum. The `regions` array in `server/region_endpoints.json` and the `regions` object in the fleet configuration are deployment registries: operators may add any number of uniquely named regions and independent server fleets without changing client code.

The sample entries (MENA, Europe, and other broad areas) are examples only. A publisher may split them into country, city, provider, or availability-zone fleets (for example, multiple independent locations inside one continent). Each entry may represent a single host or a regional gateway backed by many dedicated match servers. Capacity is controlled per configured fleet, not by a global hard-coded region count.

## Client behavior

- The client reads all enabled entries from `res://server/region_endpoints.json`.
- The preferred region is `default_region`; if unavailable, the first enabled valid entry is used.
- Duplicate IDs and empty IDs are ignored.
- If the directory is missing or has no enabled entries, the client shows that no public region is configured and does not silently invent MENA/Europe endpoints.
- Manual region selection remains available. A future global directory service can publish updated entries without a client code change.

## Server behavior

The fleet supervisor already discovers region IDs from the configuration dictionary. Each configured region has independent host, port range, capacity, credentials, health state, and match allocation. The preflight accepts any positive number of uniquely configured regions. Keep account and match tokens region-bound; do not migrate active players or matches between regions.

## Production requirements

Every enabled client endpoint must resolve to a deployed HTTPS/API and reachable UDP game fleet. Blank endpoints and `SET_*` values are placeholders, not playable servers. Configuration validation is not a live reachability test and does not deploy infrastructure.
