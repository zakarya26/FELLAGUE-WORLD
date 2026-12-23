# Global Tournament Spectator Feed

`ClanTournamentService.get_spectator_feed(tournament_id)` returns a public,
privacy-filtered tournament view for the spectator UI. It includes tournament
status, public clan names/tags, bracket rounds, completed scores, upcoming
bracket pairings, a wins/seed leaderboard, and a champion/final spotlight after
completion.

The feed is **not** a live gameplay stream and does not expose player account
IDs, player coordinates, hidden positions, match-server secrets, or signatures.
Pending bracket pairings are not represented as scheduled kick-off times because
the tournament schema currently has no scheduling field. A live match clock,
stream URL, and live spectator camera session must be supplied by the separate
match/broadcast infrastructure; this API does not fabricate them.

Call through the authenticated application's public-read API boundary and apply
appropriate cache headers there. Do not expose organizer/admin mutation methods
through the spectator client.
