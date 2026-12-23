# Global Clan Tournaments — Service Contract

Use `ClanTournamentService(database_path, match_server_secret)` after authenticating the account at the API boundary. Configure a unique secret of at least 32 bytes shared only with trusted match-server services.

- `create_tournament(actor_id, name, now=None)` — create registration phase.
- `register_clan(actor_id, tournament_id, clan_id)` — only the clan leader can register; each clan once; maximum 128.
- `start_tournament(actor_id, tournament_id, now=None)` — creator starts with at least two registered clans; builds a seeded single-elimination bracket.
- `get_bracket(tournament_id)` — returns tournament state and ordered round/match records.
- `record_match_result(payload, signature)` — accepts only the exact payload keys `match_id`, `tournament_match_id`, `tournament_id`, `clan_a_score`, `clan_b_score`, `played_at`; signature is `sign_tournament_result(payload, secret)` from the trusted match server.

The service returns `(HTTP_status, response_dict)` tuples. Tie scores are rejected because this format is single elimination; the match server must apply its configured overtime/tiebreak rules and submit the final authoritative score. External match IDs are globally unique in this tournament database to prevent replay into another bracket match.

The module is not an HTTP server and does not itself authenticate tokens, provision match servers, schedule times, or provide a spectator feed. Those belong in the API gateway, fleet orchestrator and Godot UI integrations.
