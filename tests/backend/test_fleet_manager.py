import sys, unittest, base64, hashlib, hmac, json, uuid, threading, urllib.request, tempfile
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend" / "fleet"))
from fleet_manager import FleetSupervisor, make_handler, verify_event_journal, deployment_preflight

class FakeProcess:
    def __init__(self, pid, code=None): self.pid, self.code = pid, code
    def poll(self): return self.code
    def terminate(self): self.code = 0

class FleetTests(unittest.TestCase):
    def setUp(self):
        self.launched=[]
        def launch(command, env):
            p=FakeProcess(100+len(self.launched)); self.launched.append((command,env,p)); return p
        self.config={"godot_binary":"godot","project_path":"/project","startup_grace_seconds":10,
          "restart":{"max_restarts":1,"backoff_seconds":0},
          "server_environment":{"mena":{"FELLAGUE_AUTH_SECRET":"m"*40},"europe":{"FELLAGUE_AUTH_SECRET":"e"*40}},
          "matchmaking_queue_window_seconds":22,
          "regions":{"mena":{"public_host":"mena.test","port_start":24580,"port_end":24581,"max_instances":2},
                     "europe":{"public_host":"eu.test","port_start":24580,"port_end":24581,"max_instances":2}}}
        self.now=[1000.0]
        self.fleet=FleetSupervisor(self.config,launch,lambda:self.now[0])
    def test_allocate_is_region_scoped_and_unique(self):
        a,x=self.fleet.allocate("mena"); b,y=self.fleet.allocate("mena"); c,z=self.fleet.allocate("europe")
        self.assertEqual((a,b,c),(201,201,201))
        self.assertEqual((x["port"],y["port"],z["port"]),(24580,24581,24580))
        self.assertEqual(x["host"],"mena.test"); self.assertEqual(z["region"],"europe")
    def test_public_region_directory_is_dynamic_and_secret_free(self):
        from copy import deepcopy
        config = deepcopy(self.config)
        for index in range(3, 16):
            region_id = f"global_edge_{index:02d}"
            config["regions"][region_id] = {
                "public_host": f"{region_id}.example.test",
                "port_start": 25000, "port_end": 25020, "max_instances": 7,
                "display_name": f"Global Edge {index}", "short_name": f"EDGE-{index}"
            }
            config.setdefault("server_environment", {})[region_id] = {
                "FELLAGUE_AUTH_SECRET": "private-auth-secret-" * 3,
                "FELLAGUE_INTERNAL_API_KEY": "private-internal-key-" * 3
            }
        fleet = FleetSupervisor(config, self.fleet.launcher, lambda: self.now[0])
        directory = fleet.public_region_directory()
        self.assertEqual(directory["region_count"], 15)
        self.assertEqual(len(directory["regions"]), 15)
        edge = next(row for row in directory["regions"] if row["id"] == "global_edge_15")
        self.assertEqual(edge["host"], "global_edge_15.example.test")
        self.assertTrue(edge["available_for_new_matches"])
        self.assertNotIn("FELLAGUE_AUTH_SECRET", json.dumps(directory))
        self.assertNotIn("private-auth-secret", json.dumps(directory))
        self.assertFalse(directory["cross_region_migration"])

    def test_public_region_directory_marks_placeholder_endpoint_unavailable(self):
        self.config["regions"]["mena"]["public_host"] = "SET_REAL_HOST"
        directory = self.fleet.public_region_directory()
        mena = next(row for row in directory["regions"] if row["id"] == "mena")
        self.assertFalse(mena["configured"])
        self.assertFalse(mena["available_for_new_matches"])
        self.assertEqual(mena["host"], "")

    def test_capacity_is_enforced(self):
        self.fleet.allocate("mena"); self.fleet.allocate("mena")
        status,result=self.fleet.allocate("mena")
        self.assertEqual(status,503); self.assertEqual(result["error"],"region_capacity_full")
    def test_invalid_region_rejected(self):
        self.assertEqual(self.fleet.allocate("americas")[0],400)

    def test_configured_world_region_is_supported_without_code_changes(self):
        self.config["regions"]["north_america"] = {"public_host": "na.test", "port_start": 24580, "port_end": 24581, "max_instances": 2}
        self.config["server_environment"]["north_america"] = {"FELLAGUE_AUTH_SECRET": "n" * 40}
        fleet = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0])
        status, allocation = fleet.allocate("north_america")
        self.assertEqual(status, 201)
        self.assertEqual(allocation["region"], "north_america")
        self.assertIn("north_america", fleet.snapshot()["regions"])

    def test_global_preflight_accepts_any_number_of_independent_regions(self):
        from copy import deepcopy
        config = deepcopy(self.config)
        config["regions"]["asia_pacific"] = {"public_host": "ap.example.net", "port_start": 24580, "port_end": 24679, "max_instances": 5}
        config["server_environment"]["asia_pacific"] = {"FELLAGUE_AUTH_SECRET": "a" * 40, "FELLAGUE_INTERNAL_API_KEY": "A" * 40}
        for region in ("mena", "europe"):
            config["server_environment"][region]["FELLAGUE_INTERNAL_API_KEY"] = region.upper() * 10
            config["regions"][region]["public_host"] = region + ".example.net"
        result = deployment_preflight(config)
        self.assertTrue(result["ready"], result["errors"])
        self.assertEqual(result["region_count"], 3)

    def test_region_circuit_opens_after_consecutive_failures(self):
        for _ in range(3):
            self.fleet._record_region_failure("mena", "test_failure")
        status, result = self.fleet.allocate("mena")
        self.assertEqual(status, 503)
        self.assertEqual(result["error"], "region_temporarily_degraded")
        self.assertIn("europe", result["healthy_alternative_regions"])

    def test_region_circuit_allows_half_open_probe_after_cooldown(self):
        self.config["regional_failover"] = {"enabled": True, "failure_threshold": 2, "probe_cooldown_seconds": 5}
        for _ in range(2):
            self.fleet._record_region_failure("mena", "test_failure")
        self.now[0] += 6
        status, result = self.fleet.allocate("mena")
        self.assertEqual(status, 201)
        self.assertEqual(self.fleet._region_health["mena"]["state"], "healthy")

    def test_crashed_process_is_restarted(self):
        _,result=self.fleet.allocate("mena"); old=self.fleet.processes[result["match_id"]]
        old.code=9; self.fleet.refresh()
        record=self.fleet.matches[result["match_id"]]
        self.assertEqual(record.restart_count,1); self.assertEqual(record.state,"starting")
        self.assertNotEqual(record.pid,old.pid)
    def test_restart_limit_is_enforced(self):
        _,result=self.fleet.allocate("mena"); old=self.fleet.processes[result["match_id"]]
        old.code=9; self.fleet.refresh()
        new=self.fleet.processes[result["match_id"]]; new.code=9; self.fleet.refresh()
        self.assertEqual(self.fleet.matches[result["match_id"]].restart_count,1)
        self.assertEqual(self.fleet.matches[result["match_id"]].state,"failed")

    @staticmethod
    def _b64(data):
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    def _token(self, region="mena", account_id=None):
        account_id = account_id or str(uuid.uuid4())
        header = self._b64(json.dumps({"alg":"HS256","typ":"JWT"},separators=(",",":")).encode())
        payload = self._b64(json.dumps({"iss":"fellague-world-auth","aud":"fellague-world","sub":account_id,"region":region,"exp":int(self.now[0])+3600},separators=(",",":")).encode())
        secret = self.config["server_environment"][region]["FELLAGUE_AUTH_SECRET"].encode()
        signature = self._b64(hmac.new(secret,f"{header}.{payload}".encode(),hashlib.sha256).digest())
        return f"{header}.{payload}.{signature}", account_id

    def test_queue_reserves_and_reuses_same_match(self):
        token1, _ = self._token()
        token2, _ = self._token()
        a_status, a = self.fleet.queue_player(token1)
        b_status, b = self.fleet.queue_player(token2)
        self.assertEqual((a_status,b_status),(200,200))
        self.assertEqual(a["match_id"],b["match_id"])
        self.assertEqual(b["reserved_players"],2)
        self.assertTrue(b["reused"])

    def test_play_now_automatically_selects_match_without_client_server_choice(self):
        token, _ = self._token("mena")
        status, result = self.fleet.play_now(token)
        self.assertEqual(status, 200)
        self.assertEqual(result["entry_mode"], "automatic")
        self.assertEqual(result["server_selection"], "managed_by_matchmaking")
        self.assertFalse(result["player_server_choice_required"])
        self.assertEqual(result["region"], "mena")
        self.assertTrue(result["host"])
        self.assertGreater(result["port"], 0)

    def test_queue_is_idempotent_for_same_account(self):
        token, _ = self._token()
        _, first = self.fleet.queue_player(token)
        _, again = self.fleet.queue_player(token)
        self.assertEqual(first["match_id"],again["match_id"])
        self.assertEqual(again["reserved_players"],1)

    def test_queue_rejects_tampered_token(self):
        token, _ = self._token()
        token = token[:token.index(".", token.index(".") + 1) - 1] + ("A" if token[token.index(".", token.index(".") + 1) - 1] != "A" else "B") + token[token.index(".", token.index(".") + 1):]
        self.assertEqual(self.fleet.queue_player(token)[0],401)

    def test_queue_separates_regions(self):
        mena, _ = self._token("mena")
        europe, _ = self._token("europe")
        _, a = self.fleet.queue_player(mena)
        _, b = self.fleet.queue_player(europe)
        self.assertEqual(a["region"],"mena")
        self.assertEqual(b["region"],"europe")
        self.assertNotEqual(a["match_id"],b["match_id"])

    def test_queue_starts_new_match_after_queue_window(self):
        token1, _ = self._token()
        token2, _ = self._token()
        _, first = self.fleet.queue_player(token1)
        self.now[0] += 23
        _, second = self.fleet.queue_player(token2)
        self.assertNotEqual(first["match_id"],second["match_id"])


    def test_full_match_creates_another_dedicated_process(self):
        tokens = [self._token()[0] for _ in range(61)]
        allocations = [self.fleet.queue_player(token) for token in tokens]
        self.assertTrue(all(status == 200 for status, _ in allocations))
        self.assertEqual(allocations[59][1]["reserved_players"],60)
        self.assertNotEqual(allocations[59][1]["match_id"],allocations[60][1]["match_id"])
        self.assertEqual(len(self.launched),2)

    def test_repeat_queue_after_join_window_is_rejected(self):
        token, _ = self._token()
        _, first = self.fleet.queue_player(token)
        self.now[0] += 23
        status, result = self.fleet.queue_player(token)
        self.assertEqual(status,409)
        self.assertEqual(result["error"],"match_join_window_closed")
        self.assertEqual(result["match_id"],first["match_id"])


    def test_host_pressure_blocks_new_match_when_threshold_exceeded(self):
        self.config["admission"] = {"max_load_per_cpu":0.01}
        with patch("fleet_manager.os.getloadavg", return_value=(100.0,100.0,100.0)), patch("fleet_manager.os.cpu_count", return_value=1):
            status, result = self.fleet.allocate("mena")
        self.assertEqual(status,503)
        self.assertEqual(result["error"],"host_overloaded")
        self.assertEqual(len(self.launched),0)

    def test_stop(self):
        _,result=self.fleet.allocate("mena")
        self.assertTrue(self.fleet.stop(result["match_id"]))
        self.assertEqual(self.fleet.matches[result["match_id"]].state,"stopped")

    def test_heartbeat_extends_reservation_and_reconnects_to_same_match(self):
        token, _ = self._token()
        _, first = self.fleet.queue_player(token)
        self.now[0] += 100
        status, heartbeat = self.fleet.heartbeat_player(token)
        self.assertEqual(status, 200)
        self.assertEqual(heartbeat["match_id"], first["match_id"])
        self.now[0] += 30
        status, resumed = self.fleet.reconnect_player(token)
        self.assertEqual(status, 200)
        self.assertEqual(resumed["match_id"], first["match_id"])

    def test_expired_reservation_is_released(self):
        token, _ = self._token()
        _, first = self.fleet.queue_player(token)
        self.now[0] += 121
        status, result = self.fleet.reconnect_player(token)
        self.assertEqual(status, 404)
        self.assertEqual(result["error"], "reconnect_window_expired")
        self.assertNotIn(first["match_id"], self.fleet._match_reservations)

    def test_player_can_release_reservation(self):
        token, account_id = self._token()
        _, first = self.fleet.queue_player(token)
        status, result = self.fleet.release_player(token)
        self.assertEqual(status, 200)
        self.assertEqual(result["status"], "released")
        self.assertNotIn(account_id, self.fleet._player_assignments)
        self.assertEqual(self.fleet.snapshot()["matches"][0]["reserved_players"], 0)

    def test_crash_restart_keeps_reservation_for_reconnect(self):
        token, account_id = self._token()
        _, first = self.fleet.queue_player(token)
        self.fleet.processes[first["match_id"]].code = 9
        self.fleet.refresh()
        status, resumed = self.fleet.reconnect_player(token)
        self.assertEqual(status, 200)
        self.assertEqual(resumed["match_id"], first["match_id"])
        self.assertEqual(self.fleet._player_assignments[account_id], first["match_id"])


    def test_admin_can_pause_and_resume_matchmaking_admission(self):
        self.fleet.set_admission(False)
        token, _ = self._token()
        status, result = self.fleet.queue_player(token)
        self.assertEqual(status, 503)
        self.assertIn("admission_paused_by_admin", result["reasons"])
        self.fleet.set_admission(True)
        status, result = self.fleet.queue_player(token)
        self.assertEqual(status, 200)

    def test_draining_match_rejects_new_players_but_preserves_existing_reconnect(self):
        token1, _ = self._token()
        token2, _ = self._token()
        _, first = self.fleet.queue_player(token1)
        self.assertTrue(self.fleet.drain(first["match_id"]))
        status, second = self.fleet.queue_player(token2)
        self.assertEqual(status, 200)
        self.assertNotEqual(first["match_id"], second["match_id"])
        self.now[0] += 10
        status, resumed = self.fleet.reconnect_player(token1)
        self.assertEqual(status, 200)
        self.assertEqual(resumed["match_id"], first["match_id"])


    def test_capacity_planner_reports_scale_up_without_moving_players(self):
        self.config["capacity_planning"] = {"target_players_per_match": 10, "minimum_active_matches": 0}
        tokens = [self._token()[0] for _ in range(11)]
        for token in tokens:
            status, _ = self.fleet.queue_player(token)
            self.assertEqual(status, 200)
        snap = self.fleet.snapshot()
        plan = snap["regions"]["mena"]["capacity_planning"]
        self.assertEqual(plan["desired_matches_for_current_demand"], 2)
        self.assertTrue(plan["scale_up_recommended"])
        self.assertEqual(len(self.launched), 1)
        self.assertEqual(snap["regions"]["mena"]["reserved_human_players"], 11)

    def test_capacity_planner_never_automatically_scales_down(self):
        self.config["capacity_planning"] = {"target_players_per_match": 45}
        _, allocation = self.fleet.allocate("mena")
        self.now[0] += 11
        self.fleet.refresh()
        snap = self.fleet.snapshot()
        plan = snap["regions"]["mena"]["capacity_planning"]
        self.assertFalse(plan["automatic_scale_down_enabled"])
        self.assertIn(allocation["match_id"], plan["idle_scale_down_candidates"])
        self.assertEqual(self.fleet.matches[allocation["match_id"]].state, "running")

    def test_snapshot_exposes_operational_counters_and_admission_state(self):
        token, _ = self._token()
        self.fleet.queue_player(token)
        snap = self.fleet.snapshot()
        self.assertTrue(snap["admission"]["enabled"])
        self.assertEqual(snap["counters"]["players_queued"], 1)
        self.assertIn("admission_pressure", snap["host"])


    def test_durable_restart_restores_audit_but_never_claims_old_process_is_alive(self):
        with tempfile.TemporaryDirectory() as temp:
            state = str(Path(temp) / "state.json")
            journal = str(Path(temp) / "events.jsonl")
            self.config["state_file"] = state
            self.config["journal_file"] = journal
            first = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0])
            token, _ = self._token()
            status, allocation = first.queue_player(token)
            self.assertEqual(status, 200)
            first.set_admission(False)
            old_pid = first.matches[allocation["match_id"]].pid

            second = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0] + 1)
            restored = second.matches[allocation["match_id"]]
            self.assertEqual(restored.state, "interrupted")
            self.assertEqual(restored.pid, old_pid)
            self.assertEqual(second.snapshot()["matches"][0]["process_alive"], False)
            self.assertEqual(second.snapshot()["counters"]["players_queued"], 1)
            self.assertFalse(second.admission_enabled)
            self.assertGreater(second._journal_seq, 0)
            self.assertTrue(Path(journal).read_text(encoding="utf-8").strip())
            valid, event_count, _head = verify_event_journal(journal)
            self.assertTrue(valid)
            self.assertGreaterEqual(event_count, 2)
            # Old reservations are intentionally not restored after supervisor loss.
            self.assertEqual(second.snapshot()["matches"][0]["reserved_players"], 0)

    def test_corrupt_durable_state_does_not_prevent_startup(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "state.json"
            state.write_text("{broken", encoding="utf-8")
            self.config["state_file"] = str(state)
            restored = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0])
            self.assertEqual(restored.matches, {})
            self.assertEqual(restored.snapshot()["counters"]["matches_started"], 0)

    def test_play_http_endpoint_is_one_tap_and_needs_no_server_selection_body(self):
        token, _ = self._token("mena")
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.fleet, "admin-secret-" + "x" * 32))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            request = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/v1/play",
                data=b"{}", headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(request) as response:
                result = json.loads(response.read())
                self.assertEqual(response.status, 200)
                self.assertEqual(result["entry_mode"], "automatic")
                self.assertFalse(result["player_server_choice_required"])
                self.assertIn("host", result)
                self.assertIn("port", result)
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=2)

    def test_admin_http_controls_require_key_and_toggle_admission(self):
        key = "admin-secret-" + "x" * 32
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.fleet, key))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            with urllib.request.urlopen(base + "/v1/regions") as response:
                catalog = json.loads(response.read())
                self.assertEqual(response.status, 200)
                self.assertEqual(catalog["region_count"], 2)
                self.assertEqual({row["id"] for row in catalog["regions"]}, {"mena", "europe"})
            req = urllib.request.Request(base + "/v1/fleet")
            with self.assertRaises(urllib.error.HTTPError) as denied:
                urllib.request.urlopen(req)
            self.assertEqual(denied.exception.code, 403)
            req = urllib.request.Request(base + "/v1/admin/admission", data=b'{"enabled":false}',
                headers={"X-Fellague-Admin-Key": key, "Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req) as response:
                self.assertEqual(response.status, 200)
                self.assertFalse(json.loads(response.read())["admission_enabled"])
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=2)

    def test_corrupt_journal_fails_closed_and_disables_matchmaking(self):
        with tempfile.TemporaryDirectory() as temp:
            self.config["state_file"] = str(Path(temp) / "state.json")
            self.config["journal_file"] = str(Path(temp) / "events.jsonl")
            first = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0])
            first.set_admission(True)
            journal = Path(self.config["journal_file"])
            journal.write_text(journal.read_text(encoding="utf-8") + '{"tampered":true}\\n', encoding="utf-8")
            restored = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0] + 1)
            self.assertFalse(restored._durability_integrity_ok)
            self.assertFalse(restored.admission_enabled)
            self.assertEqual(restored.snapshot()["durability"]["integrity_error"], "journal_invalid")
            token, _ = self._token()
            status, result = restored.queue_player(token)
            self.assertEqual(status, 503)
            self.assertIn("durability_integrity_failure", result["reasons"])


    def test_restart_reconciliation_terminates_only_exactly_owned_orphan(self):
        with tempfile.TemporaryDirectory() as temp:
            self.config["state_file"] = str(Path(temp) / "state.json")
            self.config["journal_file"] = str(Path(temp) / "events.jsonl")
            first = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0])
            _, allocation = first.allocate("mena")
            stopped = []
            markers = {
                9001: {"match_id": allocation["match_id"], "region": "mena", "port": allocation["port"]},
                9002: {"match_id": allocation["match_id"], "region": "europe", "port": allocation["port"]},
                9003: {"match_id": "unknown_match", "region": "mena", "port": allocation["port"]},
            }
            restored = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0] + 1,
                                       process_scanner=lambda: markers,
                                       process_terminator=lambda pid: stopped.append(pid))
            self.assertEqual(stopped, [9001])
            self.assertEqual(restored.matches[allocation["match_id"]].state, "interrupted")
            self.assertEqual(restored.matches[allocation["match_id"]].port, allocation["port"])

    def test_launched_process_receives_explicit_fleet_ownership_markers(self):
        _, allocation = self.fleet.allocate("mena")
        env = self.launched[-1][1]
        self.assertEqual(env["FELLAGUE_FLEET_MATCH_ID"], allocation["match_id"])
        self.assertEqual(env["FELLAGUE_FLEET_REGION"], "mena")
        self.assertEqual(env["FELLAGUE_FLEET_PORT"], str(allocation["port"]))

    def test_snapshot_journal_head_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            self.config["state_file"] = str(Path(temp) / "state.json")
            self.config["journal_file"] = str(Path(temp) / "events.jsonl")
            first = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0])
            first.set_admission(True)
            state = Path(self.config["state_file"])
            payload = json.loads(state.read_text(encoding="utf-8"))
            payload["journal_seq"] += 1
            state.write_text(json.dumps(payload), encoding="utf-8")
            restored = FleetSupervisor(self.config, self.fleet.launcher, lambda: self.now[0] + 1)
            self.assertFalse(restored._durability_integrity_ok)
            self.assertEqual(restored._durability_integrity_error, "snapshot_journal_mismatch")
            self.assertFalse(restored.snapshot()["admission"]["enabled"])

    def test_player_rtt_telemetry_is_authenticated_and_region_scoped(self):
        token, _ = self._token("mena")
        _, allocation = self.fleet.queue_player(token)
        status, result = self.fleet.report_player_telemetry(token, 42.5)
        self.assertEqual(status, 200)
        self.assertEqual(result["region"], "mena")
        self.assertEqual(self.fleet.snapshot()["regions"]["mena"]["telemetry"]["median_rtt_ms"], 42.5)
        self.assertIsNone(self.fleet.snapshot()["regions"]["europe"]["telemetry"]["median_rtt_ms"])

    def test_rtt_telemetry_rejects_invalid_values_and_unassigned_players(self):
        token, _ = self._token("mena")
        self.assertEqual(self.fleet.report_player_telemetry(token, -1)[0], 400)
        self.assertEqual(self.fleet.report_player_telemetry(token, 5001)[0], 400)
        self.assertEqual(self.fleet.report_player_telemetry(token, 25)[0], 404)

    def test_rtt_telemetry_expires_from_regional_summary(self):
        token, _ = self._token("mena")
        self.fleet.queue_player(token)
        self.fleet.report_player_telemetry(token, 60)
        self.now[0] += 91
        self.assertEqual(self.fleet.snapshot()["regions"]["mena"]["telemetry"]["rtt_sample_count"], 0)

    def test_connection_quality_records_loss_jitter_and_classifies_player(self):
        token, _ = self._token("mena")
        self.fleet.queue_player(token)
        status, result = self.fleet.report_player_telemetry(token, 180, 6.5, 110)
        self.assertEqual(status, 200)
        self.assertEqual(result["quality"], "poor")
        telemetry = self.fleet.snapshot()["regions"]["mena"]["telemetry"]
        self.assertEqual(telemetry["average_packet_loss_percent"], 6.5)
        self.assertEqual(telemetry["average_jitter_ms"], 110.0)
        self.assertEqual(telemetry["poor_quality_player_count"], 1)

    def test_connection_quality_rejects_out_of_range_loss_and_jitter(self):
        token, _ = self._token("mena")
        self.fleet.queue_player(token)
        self.assertEqual(self.fleet.report_player_telemetry(token, 50, 101, 2)[0], 400)
        self.assertEqual(self.fleet.report_player_telemetry(token, 50, 1, -1)[0], 400)


    def test_degraded_match_is_excluded_from_new_human_assignments(self):
        first_token, _ = self._token()
        second_token, _ = self._token()
        _, first = self.fleet.queue_player(first_token)
        with patch.object(self.fleet, "_process_resource_metrics", return_value={
            "available": True, "rss_bytes": 3 * 1024 * 1024 * 1024,
            "peak_rss_bytes": 3 * 1024 * 1024 * 1024, "threads": 12
        }):
            self.config["match_performance"] = {"max_rss_mb": 2048, "max_threads": 256}
            status, second = self.fleet.queue_player(second_token)
        self.assertEqual(status, 200)
        self.assertNotEqual(first["match_id"], second["match_id"])

    def test_match_snapshot_reports_process_resource_health(self):
        _token, _ = self._token()
        _, allocation = self.fleet.allocate("mena")
        with patch.object(self.fleet, "_process_resource_metrics", return_value={
            "available": True, "rss_bytes": 512 * 1024 * 1024,
            "peak_rss_bytes": 600 * 1024 * 1024, "threads": 32
        }):
            self.config["match_performance"] = {"max_rss_mb": 2048, "max_threads": 256}
            row = next(x for x in self.fleet.snapshot()["matches"] if x["match_id"] == allocation["match_id"])
        self.assertEqual(row["performance"]["state"], "healthy")
        self.assertEqual(row["performance"]["resources"]["threads"], 32)

    def test_deployment_preflight_rejects_example_placeholders(self):
        from copy import deepcopy
        config = deepcopy(self.config)
        result = deployment_preflight(config)
        self.assertFalse(result["ready"])
        self.assertIn("mena_fellague_internal_api_key", result["errors"])
        self.assertIn("europe_fellague_internal_api_key", result["errors"])

    def test_deployment_preflight_accepts_distinct_configured_regions(self):
        from copy import deepcopy
        config = deepcopy(self.config)
        for region, host, prefix in (("mena", "mena.example.net", "m"), ("europe", "eu.example.net", "e")):
            config["regions"][region]["public_host"] = host
            config.setdefault("server_environment", {}).setdefault(region, {})["FELLAGUE_AUTH_SECRET"] = prefix * 40
            config["server_environment"][region]["FELLAGUE_INTERNAL_API_KEY"] = (prefix.upper() * 40)
        result = deployment_preflight(config)
        self.assertTrue(result["ready"], result["errors"])
        self.assertEqual(len(result["checks"]), 12)

    def test_deployment_preflight_rejects_shared_regional_endpoint(self):
        from copy import deepcopy
        config = deepcopy(self.config)
        for region in ("mena", "europe"):
            config["regions"][region]["public_host"] = "same.example.net"
            config.setdefault("server_environment", {}).setdefault(region, {})["FELLAGUE_AUTH_SECRET"] = region * 20
            config["server_environment"][region]["FELLAGUE_INTERNAL_API_KEY"] = (region + "x") * 20
        result = deployment_preflight(config)
        self.assertIn("regional_hosts_distinct", result["errors"])

if __name__ == "__main__": unittest.main()
