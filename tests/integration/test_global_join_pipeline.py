"""Cross-service integration tests for the automatic global join pipeline.

Exercises the real identity -> federation ticket -> dynamic fleet catalog ->
regional reservation -> gateway response -> durable reconnect path using only
local SQLite databases and deterministic in-process adapters.
"""
from __future__ import annotations

import tempfile
import time
import unittest
import uuid
from pathlib import Path

from backend.auth.global_identity import GlobalIdentityDirectory
from backend.fleet.game_server_registry import GameServerRegistry
from backend.fleet.global_matchmaking_fleet import GlobalMatchmakingFleet
from backend.fleet.global_match_sessions import GlobalMatchSessions
from backend.fleet.global_play_gateway import GlobalPlayGateway


class GlobalJoinPipelineIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.now = time.time()
        self.identity = GlobalIdentityDirectory(
            self.root / "identity.sqlite3", b"integration-secret-at-least-32-bytes"
        )
        status, identity = self.identity.register_identity(
            str(uuid.uuid4()), "PipelinePlayer", "home"
        )
        self.assertEqual(status, 201)
        self.subject = identity["global_subject"]
        status, ticket = self.identity.issue_ticket(self.subject)
        self.assertEqual(status, 200)
        self.ticket = ticket["federation_ticket"]

        self.registry = GameServerRegistry(
            self.root / "registry.sqlite3", clock=lambda: self.now, heartbeat_ttl=30
        )
        bootstrap = self.registry.issue_bootstrap("match-node-1", "zone-antarctic")
        status, registered = self.registry.register(
            "match-node-1", "zone-antarctic", bootstrap["bootstrap_token"],
            build="integration-build",
        )
        self.assertEqual(status, 201)
        self.server_secret = registered["server_secret"]
        status, _ = self.registry.heartbeat(
            "match-node-1", self.server_secret, state="ready", latency_ms=18,
            active_players=4, active_matches=1,
        )
        self.assertEqual(status, 200)

        self.reservations = []

        def reserve(identity_data, server, request_id):
            self.reservations.append((identity_data["global_subject"], server["server_id"], request_id))
            return 201, {
                "match_id": "match_pipeline_0001",
                "region": server["region"],
                "host": "127.0.0.1",
                "port": 29000,
                "join_token": "short-lived-join-secret",
                "server_secret": "must-never-reach-client",
            }

        self.fleet = GlobalMatchmakingFleet(self.registry, reserve)
        self.sessions = GlobalMatchSessions(
            self.root / "sessions.sqlite3", clock=lambda: self.now,
            refresh_join_credentials=lambda session: {
                "join_token": "fresh-reconnect-token",
                "host": "127.0.0.1", "port": 29000,
            },
        )
        self.gateway = GlobalPlayGateway(
            self.identity, self.fleet.region_catalog, self.fleet.regional_admitters(),
            clock=lambda: self.now, match_sessions=self.sessions,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_automatic_join_reserves_real_ready_server_and_registers_reconnect(self):
        status, response = self.gateway.play(
            self.ticket, {"zone-antarctic": 18}, sample_timestamp=self.now,
            request_id="pipeline_request_0001",
        )
        self.assertEqual(status, 201)
        self.assertEqual(response["entry_mode"], "automatic")
        self.assertFalse(response["player_server_choice_required"])
        self.assertEqual(response["selected_region"], "zone-antarctic")
        self.assertEqual(self.reservations[0][1], "match-node-1")
        self.assertNotIn("server_secret", response)
        self.assertNotIn("federation_ticket", response)
        self.assertTrue(response["reconnect_available"])

        reconnect_status, reconnect = self.sessions.reconnect(response["reconnect_token"])
        self.assertEqual(reconnect_status, 200)
        self.assertEqual(reconnect["match_id"], "match_pipeline_0001")
        self.assertEqual(reconnect["join_token"], "fresh-reconnect-token")

    def test_stale_server_is_not_admitted_by_global_join_pipeline(self):
        self.now += 31
        status, response = self.gateway.play(
            self.ticket, {"zone-antarctic": 18}, sample_timestamp=self.now,
            request_id="pipeline_request_0002",
        )
        self.assertEqual(status, 503)
        self.assertEqual(response["error"], "no_eligible_region")
        self.assertEqual(self.reservations, [])

    def test_revoked_identity_cannot_enter_pipeline(self):
        self.identity.set_active(self.subject, False)
        status, response = self.gateway.play(
            self.ticket, {"zone-antarctic": 18}, sample_timestamp=self.now,
            request_id="pipeline_request_0003",
        )
        self.assertEqual(status, 401)
        self.assertEqual(response["error"], "invalid_federation_ticket")
        self.assertEqual(self.reservations, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
