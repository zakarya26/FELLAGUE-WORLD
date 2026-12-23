# Network Resilience — v1.85

## Network quality
The client sends an unreliable ENet probe to the authoritative server every two seconds. The server echoes the sequence number. The client derives a smoothed RTT, a smoothed inter-sample jitter estimate, and an approximate missed-probe percentage. The lobby exposes these values through `NetSession.network_quality_changed`.

These figures are diagnostic estimates. They do not replace full transport telemetry and are not currently uploaded to the fleet dashboard.

## Reservation lifecycle
`MatchmakingClient` refreshes an active reservation every 30 seconds. When the ENet connection drops or its first connection attempt fails, it asks the regional matchmaking gateway for the existing reservation and attempts to reconnect to the returned endpoint. Retries are bounded.

## Live-match reconnect
The dedicated server keeps an in-memory snapshot for an authenticated living player who disconnects during a live match. The snapshot contains the server-owned player state, combat state, inventory, and loadout. The account has 45 seconds to reconnect to that same process. A successful reconnect remaps the account's match record to its new ENet peer ID.

After the grace period expires, the player is eliminated once and normal match placement processing continues.

## Process crash boundary
This is not durable match recovery. If the dedicated-server process itself exits, its in-memory world and combat state are lost. The fleet manager may restart a process and the matchmaking service may retain the player's reservation, but that new process cannot recreate the prior fight. Durable snapshots/event journaling are a separate future stage.
