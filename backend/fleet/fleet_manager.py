"""Regional dedicated-server fleet supervisor and authenticated player matchmaking gateway for FELLAGUE WORLD.

One Godot process hosts one match (the v1.80 lifecycle contract). This service
allocates isolated processes, tracks load, restarts crashed matches, and exposes
a small authenticated control API. Put it behind a private network/reverse proxy.
"""
from __future__ import annotations
import argparse, base64, hashlib, hmac, json, os, secrets, subprocess, threading, time, uuid, tempfile, signal
from dataclasses import dataclass, asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

MAX_PLAYERS = 60

@dataclass
class MatchServer:
    match_id: str
    region: str
    host: str
    port: int
    pid: int
    state: str
    started_at: float
    last_seen: float
    restart_count: int = 0
    return_code: int | None = None
    drain_requested: bool = False

class FleetSupervisor:
    def __init__(self, config: dict, launcher=None, clock=time.time, process_scanner=None, process_terminator=None):
        self.config, self.launcher, self.clock = config, launcher, clock
        self.region_ids = tuple(config.get("regions", {}).keys())
        if not self.region_ids or len(set(self.region_ids)) != len(self.region_ids):
            raise ValueError("at least one uniquely named region is required")
        self.process_scanner = process_scanner or self._scan_owned_processes
        self.process_terminator = process_terminator or self._terminate_owned_process
        self.lock = threading.RLock()
        self.matches: dict[str, MatchServer] = {}
        self.processes: dict[str, subprocess.Popen] = {}
        self._next_port = {r: int(config["regions"][r]["port_start"]) for r in self.region_ids}
        self._last_restart = {}
        # Per-region circuit breakers prevent repeated launches into a failing region.
        self._region_health = {r: {"state": "healthy", "consecutive_failures": 0, "opened_at": 0.0, "last_error": ""} for r in self.region_ids}
        self._match_reservations: dict[str, dict[str, float]] = {}
        self._player_assignments: dict[str, str] = {}
        # Client-reported round-trip samples are account-authenticated and region-bound.
        self._player_rtt: dict[str, dict] = {}
        self.admission_enabled = True
        self._counters = {"matches_started": 0, "players_queued": 0, "players_reconnected": 0, "players_released": 0, "process_crashes": 0, "process_restarts": 0}
        self._state_path = Path(config["state_file"]) if config.get("state_file") else None
        self._journal_path = Path(config["journal_file"]) if config.get("journal_file") else None
        self._journal_seq = 0
        self._journal_hash = "0" * 64
        self._recent_events: list[dict] = []
        self._durability_integrity_ok = True
        self._durability_integrity_error = ""
        self._restore_durable_state()
        self._reconcile_orphan_processes()

    def _restore_durable_state(self):
        """Restore audit counters only; never pretend an old OS process/world is alive."""
        if not self._state_path or not self._state_path.exists():
            return
        try:
            data = json.loads(self._state_path.read_text(encoding="utf-8"))
            if data.get("schema") != 1:
                return
            saved = data.get("counters", {})
            for key in self._counters:
                self._counters[key] = max(0, int(saved.get(key, 0)))
            self._journal_seq = max(0, int(data.get("journal_seq", 0)))
            self._journal_hash = str(data.get("journal_hash", "0" * 64))
            self.admission_enabled = bool(data.get("admission_enabled", True))
            # Previous process ownership cannot be proven after supervisor restart.
            # Mark matches interrupted and discard seat reservations to avoid stale joins.
            for raw in data.get("matches", []):
                try:
                    record = MatchServer(**{k: raw[k] for k in MatchServer.__dataclass_fields__ if k in raw})
                    if record.state in ("starting", "running", "draining", "paused"):
                        record.state = "interrupted"
                        record.return_code = None
                    self.matches[record.match_id] = record
                except (KeyError, TypeError, ValueError):
                    continue
            self._recent_events = list(data.get("recent_events", []))[-100:]
            # A snapshot and its append-only journal are a matched recovery pair.
            # Never admit new players if the journal is missing, truncated, or divergent.
            if self._journal_path:
                valid, count, head = verify_event_journal(str(self._journal_path))
                if not valid:
                    self._durability_integrity_ok = False
                    self._durability_integrity_error = "journal_invalid"
                elif count != self._journal_seq or not hmac.compare_digest(head, self._journal_hash):
                    self._durability_integrity_ok = False
                    self._durability_integrity_error = "snapshot_journal_mismatch"
                if not self._durability_integrity_ok:
                    self.admission_enabled = False
                    self._recent_events.append({"type": "durability_integrity_failure",
                                                "at": self.clock(),
                                                "details": {"reason": self._durability_integrity_error}})
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            # A corrupt state file must not prevent the fleet from starting.
            self._recent_events.append({"type": "state_restore_failed", "at": self.clock()})

    def _persist(self, event_type: str, details: dict | None = None):
        """Append a hash-chained event and atomically replace the durable supervisor snapshot."""
        now = self.clock()
        event = {"seq": self._journal_seq + 1, "at": now, "type": event_type,
                 "details": details or {}, "previous_hash": self._journal_hash}
        canonical = json.dumps(event, sort_keys=True, separators=(",", ":")).encode("utf-8")
        event_hash = hashlib.sha256(canonical).hexdigest()
        event["hash"] = event_hash
        self._journal_seq += 1
        self._journal_hash = event_hash
        self._recent_events.append(event)
        self._recent_events = self._recent_events[-100:]
        if self._journal_path:
            try:
                self._journal_path.parent.mkdir(parents=True, exist_ok=True)
                with self._journal_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
                    stream.flush(); os.fsync(stream.fileno())
            except OSError:
                # Snapshot persistence below still provides the latest recoverable state.
                pass
        if self._state_path:
            payload = {"schema": 1, "saved_at": now, "journal_seq": self._journal_seq,
                       "journal_hash": self._journal_hash, "counters": self._counters,
                       "admission_enabled": self.admission_enabled,
                       "matches": [asdict(m) for m in self.matches.values()],
                       "recent_events": self._recent_events}
            try:
                self._state_path.parent.mkdir(parents=True, exist_ok=True)
                fd, temp_name = tempfile.mkstemp(prefix=self._state_path.name + ".", suffix=".tmp", dir=str(self._state_path.parent))
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(payload, stream, separators=(",", ":"), sort_keys=True)
                    stream.flush(); os.fsync(stream.fileno())
                os.replace(temp_name, self._state_path)
                try:
                    dir_fd = os.open(str(self._state_path.parent), os.O_DIRECTORY)
                    try: os.fsync(dir_fd)
                    finally: os.close(dir_fd)
                except (AttributeError, OSError):
                    pass
            except OSError:
                pass

    @staticmethod
    def _scan_owned_processes() -> dict[int, dict]:
        """Read explicit ownership markers from Linux /proc; never infer ownership from names alone."""
        found = {}
        proc_root = Path("/proc")
        try:
            entries = list(proc_root.iterdir())
        except OSError:
            return found
        for entry in entries:
            if not entry.name.isdigit():
                continue
            try:
                env = (entry / "environ").read_bytes().split(b"\0")
                values = {}
                for item in env:
                    if b"=" in item:
                        key, value = item.split(b"=", 1)
                        if key in (b"FELLAGUE_FLEET_MATCH_ID", b"FELLAGUE_FLEET_REGION", b"FELLAGUE_FLEET_PORT"):
                            values[key.decode()] = value.decode(errors="strict")
                if set(values) == {"FELLAGUE_FLEET_MATCH_ID", "FELLAGUE_FLEET_REGION", "FELLAGUE_FLEET_PORT"}:
                    found[int(entry.name)] = {"match_id": values["FELLAGUE_FLEET_MATCH_ID"],
                                              "region": values["FELLAGUE_FLEET_REGION"],
                                              "port": int(values["FELLAGUE_FLEET_PORT"])}
            except (OSError, ValueError, UnicodeError):
                continue
        return found

    @staticmethod
    def _terminate_owned_process(pid: int):
        os.kill(pid, signal.SIGTERM)

    def _reconcile_orphan_processes(self):
        """Terminate only a process whose explicit fleet marker matches a restored record exactly."""
        try:
            owned = self.process_scanner()
        except Exception as exc:
            self._recent_events.append({"type": "orphan_scan_failed", "at": self.clock(),
                                        "details": {"error": type(exc).__name__}})
            return
        with self.lock:
            by_id = {m.match_id: m for m in self.matches.values()}
            for pid, marker in owned.items():
                record = by_id.get(str(marker.get("match_id", "")))
                if not record or record.state != "interrupted":
                    continue
                if marker.get("region") != record.region or marker.get("port") != record.port:
                    continue
                try:
                    self.process_terminator(int(pid))
                    self._recent_events.append({"type": "orphan_process_termination_requested", "at": self.clock(),
                                                "details": {"match_id": record.match_id, "pid": int(pid)}})
                except ProcessLookupError:
                    self._recent_events.append({"type": "orphan_process_already_exited", "at": self.clock(),
                                                "details": {"match_id": record.match_id, "pid": int(pid)}})
                except (PermissionError, OSError) as exc:
                    self._recent_events.append({"type": "orphan_process_termination_failed", "at": self.clock(),
                                                "details": {"match_id": record.match_id, "pid": int(pid),
                                                            "error": type(exc).__name__}})

    def _launch(self, region: str, port: int, match_id: str | None = None):
        cfg = self.config
        command = [cfg["godot_binary"], "--headless", "--path", cfg["project_path"],
                   "--", "--server", f"--port={port}", f"--region={region}"]
        env = os.environ.copy()
        env.update(cfg.get("server_environment", {}).get(region, {}))
        if match_id:
            env.update({"FELLAGUE_FLEET_MATCH_ID": match_id, "FELLAGUE_FLEET_REGION": region,
                        "FELLAGUE_FLEET_PORT": str(port)})
        if self.launcher:
            return self.launcher(command, env)
        log_dir = Path(cfg.get("log_directory", "logs"))
        log_dir.mkdir(parents=True, exist_ok=True)
        log = open(log_dir / f"{region}-{port}.log", "ab", buffering=0)
        return subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)

    def _host_pressure(self) -> dict:
        cpu_count = max(1, os.cpu_count() or 1)
        try:
            load_1 = float(os.getloadavg()[0])
        except (AttributeError, OSError, IndexError):
            load_1 = None
        available_memory = None
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith("MemAvailable:"):
                    available_memory = int(line.split(":", 1)[1].strip().split()[0]) * 1024
                    break
        except (OSError, ValueError, IndexError):
            pass
        return {"cpu_count": cpu_count, "load_1": load_1,
                "load_per_cpu": (load_1 / cpu_count) if load_1 is not None else None,
                "available_memory_bytes": available_memory}

    @staticmethod
    def _process_resource_metrics(pid: int) -> dict:
        """Read bounded Linux process resource counters without requiring psutil."""
        status_path = Path(f"/proc/{int(pid)}/status")
        values = {}
        try:
            for line in status_path.read_text(encoding="utf-8").splitlines():
                if line.startswith(("VmRSS:", "VmHWM:", "Threads:")):
                    key, raw = line.split(":", 1)
                    parts = raw.strip().split()
                    if parts:
                        values[key] = int(parts[0])
        except (OSError, ValueError, IndexError):
            return {"available": False, "rss_bytes": None, "peak_rss_bytes": None, "threads": None}
        return {"available": "VmRSS" in values,
                "rss_bytes": values.get("VmRSS", 0) * 1024 if "VmRSS" in values else None,
                "peak_rss_bytes": values.get("VmHWM", 0) * 1024 if "VmHWM" in values else None,
                "threads": values.get("Threads")}

    def _match_performance(self, match: MatchServer, proc=None) -> dict:
        proc = proc if proc is not None else self.processes.get(match.match_id)
        if proc is None or proc.poll() is not None:
            return {"state": "unavailable", "resources": {"available": False}}
        resources = self._process_resource_metrics(int(match.pid))
        policy = self.config.get("match_performance", {})
        reasons = []
        max_rss = policy.get("max_rss_mb")
        max_threads = policy.get("max_threads")
        if resources.get("available") and max_rss is not None and resources.get("rss_bytes", 0) > float(max_rss) * 1024 * 1024:
            reasons.append("memory_limit_exceeded")
        if resources.get("threads") is not None and max_threads is not None and resources["threads"] > int(max_threads):
            reasons.append("thread_limit_exceeded")
        return {"state": "degraded" if reasons else ("healthy" if resources.get("available") else "unknown"),
                "reasons": reasons, "resources": resources}

    def _admission_allowed(self) -> tuple[bool, dict]:
        policy = self.config.get("admission", {})
        pressure = self._host_pressure()
        max_load = policy.get("max_load_per_cpu")
        min_memory = policy.get("min_available_memory_bytes")
        reasons = []
        if not self._durability_integrity_ok:
            reasons.append("durability_integrity_failure")
        if not self.admission_enabled:
            reasons.append("admission_paused_by_admin")
        if max_load is not None and pressure["load_per_cpu"] is not None and pressure["load_per_cpu"] >= float(max_load):
            reasons.append("cpu_load_high")
        if min_memory is not None and pressure["available_memory_bytes"] is not None and pressure["available_memory_bytes"] < int(min_memory):
            reasons.append("memory_low")
        return not reasons, {"pressure": pressure, "reasons": reasons}

    def _region_policy(self) -> dict:
        return self.config.get("regional_failover", {})

    def _record_region_failure(self, region: str, reason: str):
        health = self._region_health[region]
        health["consecutive_failures"] += 1
        health["last_error"] = reason
        threshold = max(1, int(self._region_policy().get("failure_threshold", 3)))
        if health["consecutive_failures"] >= threshold and health["state"] != "degraded":
            health["state"] = "degraded"
            health["opened_at"] = self.clock()
            self._persist("region_circuit_opened", {"region": region, "reason": reason,
                                                     "consecutive_failures": health["consecutive_failures"]})

    def _record_region_success(self, region: str):
        health = self._region_health[region]
        if health["state"] != "healthy" or health["consecutive_failures"]:
            self._persist("region_circuit_recovered", {"region": region})
        health.update({"state": "healthy", "consecutive_failures": 0, "opened_at": 0.0, "last_error": ""})

    def _region_circuit_allows(self, region: str) -> bool:
        if not bool(self._region_policy().get("enabled", True)):
            return True
        health = self._region_health[region]
        if health["state"] != "degraded":
            return True
        cooldown = max(1.0, float(self._region_policy().get("probe_cooldown_seconds", 30)))
        if self.clock() - float(health["opened_at"]) >= cooldown:
            # One caller may probe; the lock serializes allocation attempts.
            health["state"] = "half_open"
            return True
        return False

    def allocate(self, region: str) -> tuple[int, dict]:
        if region not in self.region_ids:
            return 400, {"error": "invalid_region"}
        with self.lock:
            if not self._region_circuit_allows(region):
                alternatives = [r for r in self.region_ids if r != region and self._region_health[r]["state"] == "healthy"]
                return 503, {"error": "region_temporarily_degraded", "region": region,
                             "retry_after_seconds": max(1, int(float(self._region_policy().get("probe_cooldown_seconds", 30)) - (self.clock() - self._region_health[region]["opened_at"]))),
                             "healthy_alternative_regions": alternatives,
                             "failover_note": "Cross-region player migration is not automatic; account tokens are region-bound."}
            allowed, pressure = self._admission_allowed()
            if not allowed:
                return 503, {"error": "host_overloaded", "retry_after_seconds": 10, **pressure}
            region_cfg = self.config["regions"][region]
            active = [m for m in self.matches.values() if m.region == region and m.state in ("starting", "running", "draining", "paused")]
            limit = int(region_cfg["max_instances"])
            if len(active) >= limit:
                return 503, {"error": "region_capacity_full", "region": region}
            port = self._next_port[region]
            end = int(region_cfg["port_end"])
            used = {m.port for m in self.matches.values() if m.region == region and m.state != "stopped"}
            while port in used and port <= end:
                port += 1
            if port > end:
                return 503, {"error": "no_free_ports", "region": region}
            self._next_port[region] = port + 1 if port < end else int(region_cfg["port_start"])
            match_id = f"{region}_{uuid.uuid4().hex[:20]}"
            try:
                proc = self._launch(region, port, match_id)
            except Exception as exc:
                self._record_region_failure(region, "server_launch_failed")
                return 503, {"error": "server_launch_failed", "detail": str(exc)[:160]}
            self._record_region_success(region)
            now = self.clock()
            record = MatchServer(match_id, region, region_cfg["public_host"], port,
                                 int(proc.pid), "starting", now, now)
            self.matches[match_id] = record
            self.processes[match_id] = proc
            self._counters["matches_started"] += 1
            self._persist("match_allocated", {"match_id": match_id, "region": region, "port": port})
            return 201, {"match_id": match_id, "region": region, "host": record.host,
                         "port": port, "transport": "udp", "max_players": MAX_PLAYERS,
                         "state": "starting"}

    @staticmethod
    def _decode_b64url(value: str) -> bytes:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

    def verify_player_token(self, token: str, region: str) -> dict:
        """Verify the regional account JWT without contacting the account DB."""
        if region not in self.region_ids or not isinstance(token, str) or len(token) > 4096:
            return {}
        secret = str(self.config.get("server_environment", {}).get(region, {}).get("FELLAGUE_AUTH_SECRET", ""))
        if len(secret.encode("utf-8")) < 32:
            return {}
        try:
            header_part, payload_part, signature_part = token.split(".")
            signing_input = f"{header_part}.{payload_part}"
            supplied = self._decode_b64url(signature_part)
            expected = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
            if not hmac.compare_digest(expected, supplied):
                return {}
            header = json.loads(self._decode_b64url(header_part))
            claims = json.loads(self._decode_b64url(payload_part))
            if header.get("alg") != "HS256" or header.get("typ") != "JWT":
                return {}
            if claims.get("iss") != "fellague-world-auth" or claims.get("aud") != "fellague-world":
                return {}
            if int(claims.get("exp", 0)) <= int(self.clock()) or claims.get("region") != region:
                return {}
            account_id = str(claims.get("sub", ""))
            uuid.UUID(account_id)
            return claims
        except (ValueError, TypeError, KeyError, UnicodeError, json.JSONDecodeError):
            return {}

    def _expire_reservations(self, now: float | None = None):
        now = self.clock() if now is None else now
        for match_id, reservations in list(self._match_reservations.items()):
            for account_id, expires_at in list(reservations.items()):
                if expires_at <= now:
                    reservations.pop(account_id, None)
                    if self._player_assignments.get(account_id) == match_id:
                        self._player_assignments.pop(account_id, None)
            if not reservations:
                self._match_reservations.pop(match_id, None)

    def _verified_account(self, token: str):
        try:
            parts = token.split(".")
            untrusted = json.loads(self._decode_b64url(parts[1]))
            region = str(untrusted.get("region", ""))
        except (ValueError, IndexError, TypeError, json.JSONDecodeError):
            return None
        claims = self.verify_player_token(token, region)
        if not claims:
            return None
        return str(claims["sub"]), region

    def queue_player(self, token: str) -> tuple[int, dict]:
        """Reserve one human seat in the least-loaded accepting match in their region."""
        verified = self._verified_account(token)
        if not verified:
            return 401, {"error": "invalid_or_expired_token"}
        account_id, region = verified
        with self.lock:
            now = self.clock()
            self._expire_reservations(now)
            assigned_id = self._player_assignments.get(account_id, "")
            if assigned_id:
                assigned = self.matches.get(assigned_id)
                if assigned and assigned.state in ("starting", "running"):
                    queue_window = float(self.config.get("matchmaking_queue_window_seconds", 22))
                    if now - assigned.started_at < queue_window:
                        return 200, self._allocation_payload(assigned, account_id, reused=True)
                    return 409, {"error": "match_join_window_closed", "match_id": assigned_id}
                # Keep the reservation through a bounded crash-recovery window.
                if assigned and assigned.state == "failed" and self._match_reservations.get(assigned_id, {}).get(account_id, 0) > now:
                    return 503, {"error": "match_recovering", "retry_after_seconds": 3, "match_id": assigned_id}
                self._player_assignments.pop(account_id, None)

            queue_window = float(self.config.get("matchmaking_queue_window_seconds", 22))
            candidates = []
            for match in self.matches.values():
                if match.region != region or match.state not in ("starting", "running") or match.drain_requested:
                    continue
                proc = self.processes.get(match.match_id)
                if proc is None or proc.poll() is not None or now - match.started_at >= queue_window:
                    continue
                reservations = self._match_reservations.setdefault(match.match_id, {})
                if account_id in reservations:
                    return 200, self._allocation_payload(match, account_id, reused=True)
                performance = self._match_performance(match, proc)
                if performance["state"] != "degraded" and len(reservations) < MAX_PLAYERS:
                    candidates.append((len(reservations), match.started_at, match))

            reused_match = bool(candidates)
            if candidates:
                _, _, selected = min(candidates, key=lambda item: (item[0], item[1]))
            else:
                status, allocation = self.allocate(region)
                if status != 201:
                    return status, allocation
                selected = self.matches[allocation["match_id"]]
                self._match_reservations[selected.match_id] = {}
            reservations = self._match_reservations.setdefault(selected.match_id, {})
            if len(reservations) >= MAX_PLAYERS:
                return 503, {"error": "match_capacity_full", "region": region}
            ttl = float(self.config.get("reservation_ttl_seconds", 120))
            reservations[account_id] = now + ttl
            self._player_assignments[account_id] = selected.match_id
            self._counters["players_queued"] += 1
            self._persist("player_reserved", {"match_id": selected.match_id, "region": region})
            return 200, self._allocation_payload(selected, account_id, reused=reused_match)

    def play_now(self, token: str) -> tuple[int, dict]:
        """One-tap player entry: authenticate, choose a suitable match, and reserve a seat.

        The client does not submit a region, host, port, or match ID. The authenticated
        account's assigned region remains authoritative; within it queue_player picks
        the least-loaded healthy match or starts one when capacity permits.
        """
        status, result = self.queue_player(token)
        if status in (200, 201):
            result = dict(result)
            result["entry_mode"] = "automatic"
            result["server_selection"] = "managed_by_matchmaking"
            result["player_server_choice_required"] = False
        return status, result

    def report_player_telemetry(self, token: str, rtt_ms: float, packet_loss_percent: float = 0.0, jitter_ms: float = 0.0) -> tuple[int, dict]:
        """Accept bounded connection-quality samples from an assigned, authenticated player."""
        verified = self._verified_account(token)
        if not verified:
            return 401, {"error": "invalid_or_expired_token"}
        account_id, region = verified
        try:
            sample = float(rtt_ms)
        except (TypeError, ValueError):
            return 400, {"error": "invalid_rtt_ms"}
        if not (0.0 <= sample <= 5000.0):
            return 400, {"error": "rtt_out_of_range"}
        try:
            loss = float(packet_loss_percent)
            jitter = float(jitter_ms)
        except (TypeError, ValueError):
            return 400, {"error": "invalid_connection_quality"}
        if not (0.0 <= loss <= 100.0):
            return 400, {"error": "packet_loss_out_of_range"}
        if not (0.0 <= jitter <= 5000.0):
            return 400, {"error": "jitter_out_of_range"}
        with self.lock:
            assigned_id = self._player_assignments.get(account_id)
            if not assigned_id or assigned_id not in self.matches:
                return 404, {"error": "player_not_assigned"}
            match = self.matches[assigned_id]
            if match.region != region:
                return 403, {"error": "region_mismatch"}
            self._player_rtt[account_id] = {"region": region, "rtt_ms": sample,
                                            "packet_loss_percent": loss, "jitter_ms": jitter,
                                            "sampled_at": self.clock()}
            quality = "poor" if loss >= 5.0 or jitter >= 100.0 or sample >= 250.0 else ("degraded" if loss >= 2.0 or jitter >= 60.0 or sample >= 150.0 else "good")
            return 200, {"status": "recorded", "region": region, "rtt_ms": sample,
                         "packet_loss_percent": loss, "jitter_ms": jitter, "quality": quality}

    def _region_telemetry(self, region: str) -> dict:
        now = self.clock()
        samples = [v["rtt_ms"] for v in self._player_rtt.values()
                   if v["region"] == region and now - v["sampled_at"] <= 90.0]
        regional = [v for v in self._player_rtt.values()
                    if v["region"] == region and now - v["sampled_at"] <= 90.0]
        samples.sort()
        median = samples[len(samples) // 2] if samples else None
        p95 = samples[min(len(samples) - 1, int((len(samples) - 1) * 0.95))] if samples else None
        losses = [v.get("packet_loss_percent", 0.0) for v in regional]
        jitters = [v.get("jitter_ms", 0.0) for v in regional]
        avg_loss = round(sum(losses) / len(losses), 2) if losses else None
        avg_jitter = round(sum(jitters) / len(jitters), 2) if jitters else None
        poor = sum(1 for v in regional if v.get("packet_loss_percent", 0.0) >= 5.0 or v.get("jitter_ms", 0.0) >= 100.0 or v["rtt_ms"] >= 250.0)
        quality = "no_data" if not regional else ("poor" if poor / len(regional) >= 0.25 else ("degraded" if (avg_loss or 0) >= 2.0 or (avg_jitter or 0) >= 60.0 or (median or 0) >= 150.0 else "good"))
        return {"rtt_sample_count": len(samples), "median_rtt_ms": median, "p95_rtt_ms": p95,
                "average_packet_loss_percent": avg_loss, "average_jitter_ms": avg_jitter,
                "poor_quality_player_count": poor, "connection_quality": quality,
                "telemetry_freshness_seconds": 90}

    def heartbeat_player(self, token: str) -> tuple[int, dict]:
        verified = self._verified_account(token)
        if not verified:
            return 401, {"error": "invalid_or_expired_token"}
        account_id, region = verified
        with self.lock:
            now = self.clock(); self._expire_reservations(now)
            match_id = self._player_assignments.get(account_id, "")
            match = self.matches.get(match_id)
            if not match or match.region != region or match.state not in ("starting", "running", "draining", "paused"):
                return 404, {"error": "reservation_not_found"}
            ttl = float(self.config.get("reservation_ttl_seconds", 120))
            self._match_reservations.setdefault(match_id, {})[account_id] = now + ttl
            self._persist("reservation_heartbeat", {"match_id": match_id})
            return 200, {"status": "active", "match_id": match_id, "expires_in_seconds": int(ttl)}

    def reconnect_player(self, token: str) -> tuple[int, dict]:
        """Return the original match endpoint while its recovery reservation is valid."""
        verified = self._verified_account(token)
        if not verified:
            return 401, {"error": "invalid_or_expired_token"}
        account_id, region = verified
        with self.lock:
            now = self.clock(); self._expire_reservations(now)
            match_id = self._player_assignments.get(account_id, "")
            match = self.matches.get(match_id)
            expiry = self._match_reservations.get(match_id, {}).get(account_id, 0)
            if not match or match.region != region or expiry <= now:
                return 404, {"error": "reconnect_window_expired"}
            if match.state == "failed":
                return 503, {"error": "match_recovering", "retry_after_seconds": 3}
            if match.state not in ("starting", "running", "draining", "paused"):
                return 404, {"error": "match_unavailable"}
            ttl = float(self.config.get("reservation_ttl_seconds", 120))
            self._match_reservations[match_id][account_id] = now + ttl
            self._counters["players_reconnected"] += 1
            self._persist("player_reconnected", {"match_id": match_id})
            return 200, self._allocation_payload(match, account_id, reused=True)

    def release_player(self, token: str) -> tuple[int, dict]:
        verified = self._verified_account(token)
        if not verified:
            return 401, {"error": "invalid_or_expired_token"}
        account_id, _region = verified
        with self.lock:
            match_id = self._player_assignments.pop(account_id, "")
            reservations = self._match_reservations.get(match_id, {})
            was_reserved = reservations.pop(account_id, None) is not None
            if was_reserved:
                self._counters["players_released"] += 1
            if not reservations:
                self._match_reservations.pop(match_id, None)
            self._persist("player_released", {"match_id": match_id or None})
            return 200, {"status": "released", "match_id": match_id or None}

    def _allocation_payload(self, match: MatchServer, account_id: str, reused: bool) -> dict:
        count = len(self._match_reservations.get(match.match_id, {}))
        return {"match_id": match.match_id, "region": match.region, "host": match.host,
                "port": match.port, "transport": "udp", "max_players": MAX_PLAYERS,
                "reserved_players": count, "state": match.state, "reused": reused,
                "account_id": account_id}

    def refresh(self):
        with self.lock:
            now = self.clock()
            self._expire_reservations(now)
            for mid, record in list(self.matches.items()):
                proc = self.processes.get(mid)
                if proc is None or record.state in ("stopped", "failed"):
                    continue
                code = proc.poll()
                if code is None:
                    if record.state == "starting" and now - record.started_at >= float(self.config.get("startup_grace_seconds", 15)):
                        record.state = "running"
                    record.last_seen = now
                    continue
                record.return_code = code
                record.state = "failed"
                self._record_region_failure(record.region, "match_process_crashed")
                self._counters["process_crashes"] += 1
                self._persist("match_process_crashed", {"match_id": mid, "return_code": code})
                policy = self.config.get("restart", {})
                max_restarts = int(policy.get("max_restarts", 2))
                if record.restart_count >= max_restarts:
                    for account_id in self._match_reservations.pop(mid, {}):
                        if self._player_assignments.get(account_id) == mid:
                            self._player_assignments.pop(account_id, None)
                    continue
                backoff = float(policy.get("backoff_seconds", 3)) * (2 ** record.restart_count)
                if now - self._last_restart.get(mid, 0) < backoff:
                    continue
                self._last_restart[mid] = now
                try:
                    replacement = self._launch(record.region, record.port, mid)
                    record.pid = int(replacement.pid)
                    record.restart_count += 1
                    self._counters["process_restarts"] += 1
                    record.state = "starting"
                    record.started_at = now
                    self.processes[mid] = replacement
                    self._record_region_success(record.region)
                    self._persist("match_process_restarted", {"match_id": mid, "restart_count": record.restart_count})
                except Exception:
                    record.restart_count += 1
                    self._record_region_failure(record.region, "match_restart_failed")
                    self._persist("match_restart_failed", {"match_id": mid, "restart_count": record.restart_count})

    def snapshot(self):
        self.refresh()
        with self.lock:
            rows = []
            for item in self.matches.values():
                row = asdict(item)
                proc = self.processes.get(item.match_id)
                row["process_alive"] = bool(proc and proc.poll() is None)
                row["reserved_players"] = len(self._match_reservations.get(item.match_id, {}))
                row["performance"] = self._match_performance(item, proc)
                rows.append(row)
            summary = {}
            for region in self.region_ids:
                group = [m for m in rows if m["region"] == region and m["state"] in ("starting", "running", "draining", "paused")]
                reserved_players = sum(m["reserved_players"] for m in group)
                region_limit = int(self.config["regions"][region]["max_instances"])
                scaling = self.config.get("capacity_planning", {})
                target_occupancy = max(1, min(MAX_PLAYERS, int(scaling.get("target_players_per_match", 45))))
                minimum_matches = max(0, int(scaling.get("minimum_active_matches", 0)))
                desired_matches = max(minimum_matches, (reserved_players + target_occupancy - 1) // target_occupancy)
                desired_matches = min(region_limit, desired_matches)
                idle_matches = [m["match_id"] for m in group
                                if m["reserved_players"] == 0 and m["state"] == "running"]
                summary[region] = {"active_matches": len(group),
                                   "configured_limit": region_limit,
                                   "active_players_capacity": len(group) * MAX_PLAYERS,
                                   "reserved_human_players": reserved_players,
                                   "capacity_planning": {
                                       "target_players_per_match": target_occupancy,
                                       "minimum_active_matches": minimum_matches,
                                       "desired_matches_for_current_demand": desired_matches,
                                       "scale_up_recommended": desired_matches > len(group),
                                       "idle_scale_down_candidates": idle_matches,
                                       "automatic_scale_down_enabled": False,
                                       "note": "Recommendations only; never stop or migrate a match automatically."},
                                   "health": dict(self._region_health[region]),
                                   "telemetry": self._region_telemetry(region)}
            memory = {}
            try:
                for line in Path("/proc/meminfo").read_text().splitlines():
                    key, value = line.split(":", 1)
                    if key in ("MemTotal", "MemAvailable"):
                        memory[key.lower()] = int(value.strip().split()[0]) * 1024
            except (OSError, ValueError):
                pass
            try:
                load_average = list(os.getloadavg())
            except (AttributeError, OSError):
                load_average = []
            return {"regions": summary, "matches": rows, "host": {
                        "load_average_1_5_15": load_average,
                        "memory_bytes": memory,
                        "process_count": len(rows),
                        "admission_pressure": self._host_pressure()},
                    "admission": {"enabled": self.admission_enabled},
                    "regional_failover": {"enabled": bool(self._region_policy().get("enabled", True)),
                                           "automatic_cross_region_migration": False,
                                           "policy": "new-match admission circuit breaker; region-bound player tokens remain isolated"},
                    "counters": dict(self._counters),
                    "durability": {"enabled": bool(self._state_path), "state_file_configured": bool(self._state_path),
                                   "journal_file_configured": bool(self._journal_path),
                                   "integrity_ok": self._durability_integrity_ok,
                                   "integrity_error": self._durability_integrity_error,
                                   "journal_sequence": self._journal_seq,
                                   "journal_head_hash": self._journal_hash, "recent_events": list(self._recent_events)},
                    "sampled_at": self.clock()}

    def public_region_directory(self):
        """Return a secret-free, dynamically sized region catalog for client discovery.

        This endpoint reports configured deployment metadata and local fleet state;
        it does not probe remote networks or claim that an unconfigured host is live.
        """
        with self.lock:
            regions = []
            for region_id in self.region_ids:
                cfg = self.config["regions"].get(region_id, {})
                health = self._region_health.get(region_id, {})
                active = [m for m in self.matches.values()
                          if m.region == region_id and m.state in ("starting", "running", "draining", "paused")]
                reserved = sum(len(self._match_reservations.get(m.match_id, {})) for m in active)
                host = str(cfg.get("public_host", "")).strip()
                port_start = int(cfg.get("public_port", cfg.get("port_start", 0)) or 0)
                configured = bool(host) and not host.startswith("SET_") and 1 <= port_start <= 65535
                enabled = bool(cfg.get("enabled", True))
                circuit_state = str(health.get("state", "unknown"))
                available = enabled and configured and circuit_state != "open" and self.admission_enabled
                regions.append({
                    "id": region_id,
                    "name": str(cfg.get("display_name", cfg.get("name", region_id))),
                    "short_name": str(cfg.get("short_name", region_id.upper())),
                    "host": host if configured else "",
                    "port": port_start if configured else None,
                    "enabled": enabled,
                    "configured": configured,
                    "available_for_new_matches": available,
                    "health": circuit_state,
                    "active_matches": len(active),
                    "reserved_human_players": reserved,
                    "max_instances": int(cfg.get("max_instances", 0) or 0),
                    "connection_quality": self._region_telemetry(region_id).get("connection_quality", "no_data"),
                })
            return {"schema": 1, "directory_type": "dynamic_global_region_catalog",
                    "region_count": len(regions), "regions": regions,
                    "sampled_at": self.clock(),
                    "selection_hint": "Player clients use the single global Play action; matchmaking and deployment ingress select the serving fleet automatically. Do not expose a server browser as the normal play flow.",
                    "cross_region_migration": False}

    def set_admission(self, enabled: bool):
        with self.lock:
            self.admission_enabled = bool(enabled)
            self._persist("admission_changed", {"enabled": self.admission_enabled})
            return {"admission_enabled": self.admission_enabled}

    def drain(self, match_id: str):
        """Stop assigning new players to a match while allowing existing players to finish."""
        with self.lock:
            record = self.matches.get(match_id)
            if not record or record.state not in ("starting", "running", "draining", "paused"):
                return False
            record.drain_requested = True
            record.state = "draining"
            self._persist("match_draining", {"match_id": match_id})
            return True

    def pause(self, match_id: str):
        """Pause new admission to one match without terminating its process."""
        with self.lock:
            record = self.matches.get(match_id)
            if not record or record.state not in ("starting", "running"):
                return False
            record.state = "paused"
            self._persist("match_paused", {"match_id": match_id})
            return True

    def resume(self, match_id: str):
        """Resume admission only for a live, non-draining match."""
        with self.lock:
            record = self.matches.get(match_id)
            if not record or record.state != "paused":
                return False
            proc = self.processes.get(match_id)
            if proc is None or proc.poll() is not None:
                return False
            record.state = "running"
            record.last_seen = self.clock()
            self._persist("match_resumed", {"match_id": match_id})
            return True

    def restart(self, match_id: str):
        """Restart only an empty match; never silently disconnect reserved players."""
        with self.lock:
            record = self.matches.get(match_id)
            if not record or record.state not in ("starting", "running", "paused"):
                return False
            if self._match_reservations.get(match_id):
                return False
            region, port = record.region, record.port
            proc = self.processes.get(match_id)
            if proc is not None and proc.poll() is None:
                proc.terminate()
            try:
                replacement = self._launch(region, port, match_id)
            except Exception:
                record.state = "failed"
                self._persist("match_manual_restart_failed", {"match_id": match_id})
                return False
            record.pid = int(replacement.pid)
            record.state = "starting"
            record.started_at = self.clock()
            record.last_seen = record.started_at
            record.restart_count += 1
            record.return_code = None
            self.processes[match_id] = replacement
            self._persist("match_manually_restarted", {"match_id": match_id})
            return True

    def stop(self, match_id: str):
        with self.lock:
            record = self.matches.get(match_id)
            if not record:
                return False
            proc = self.processes.get(match_id)
            if proc and proc.poll() is None:
                proc.terminate()
            record.state = "stopped"
            self._persist("match_stopped", {"match_id": match_id})
            for account_id in self._match_reservations.pop(match_id, {}):
                if self._player_assignments.get(account_id) == match_id:
                    self._player_assignments.pop(account_id, None)
            return True

def verify_event_journal(path: str) -> tuple[bool, int, str]:
    """Verify JSONL event sequence and SHA-256 hash chain without modifying it."""
    previous = "0" * 64
    expected_seq = 1
    try:
        with Path(path).open("r", encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                event = json.loads(line)
                supplied_hash = str(event.pop("hash"))
                if int(event.get("seq", -1)) != expected_seq or event.get("previous_hash") != previous:
                    return False, expected_seq - 1, previous
                canonical = json.dumps(event, sort_keys=True, separators=(",", ":")).encode("utf-8")
                calculated = hashlib.sha256(canonical).hexdigest()
                if not hmac.compare_digest(calculated, supplied_hash):
                    return False, expected_seq - 1, previous
                previous = supplied_hash
                expected_seq += 1
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return False, expected_seq - 1, previous
    return True, expected_seq - 1, previous


def deployment_preflight(config: dict) -> dict:
    """Read-only checks for any number of independently hosted worldwide regions."""
    checks, errors, warnings = [], [], []
    def check(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok: errors.append(name)
    regions = config.get("regions", {})
    region_ids = tuple(regions.keys())
    check("global_regions_defined", bool(region_ids), "Configure at least one playable region; add regions as global capacity grows")
    hosts = []
    for region in region_ids:
        item = regions.get(region, {})
        host = str(item.get("public_host", ""))
        check(f"{region}_public_host", bool(host) and not host.startswith("SET_"), "Configure a real DNS name or public IP")
        if host: hosts.append(host.lower())
        try:
            start, end = int(item.get("port_start", 0)), int(item.get("port_end", 0))
            valid_ports = 1 <= start <= end <= 65535
        except (TypeError, ValueError):
            valid_ports = False
        check(f"{region}_port_range", valid_ports, "UDP port range must be within 1..65535")
        try:
            positive_capacity = int(item.get("max_instances", 0)) > 0
        except (TypeError, ValueError):
            positive_capacity = False
        check(f"{region}_capacity", positive_capacity, "max_instances must be positive")
        env = config.get("server_environment", {}).get(region, {})
        for key in ("FELLAGUE_AUTH_SECRET", "FELLAGUE_INTERNAL_API_KEY"):
            value = str(env.get(key, ""))
            check(f"{region}_{key.lower()}", len(value.encode()) >= 32 and not value.startswith("SET_"), "Set a unique secret of at least 32 bytes; value is never displayed")
    check("regional_hosts_distinct", len(hosts) == len(set(hosts)) and len(hosts) == len(region_ids), "Every configured region must use its own public endpoint")
    if config.get("regional_failover", {}).get("enabled", True):
        warnings.append("Failover only redirects new-match admission; it does not migrate existing players across regions.")
    warnings.append("Worldwide access requires deploying and publishing at least one reachable game fleet; this preflight does not contact hosts, open firewall ports, launch Godot, or prove production reachability.")
    return {"ready": not errors, "region_count": len(region_ids), "regions": list(region_ids), "checks": checks, "errors": errors, "warnings": warnings}


def load_config(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    regions = data.get("regions", {})
    if not regions:
        raise ValueError("at least one region must be configured")
    for region, item in regions.items():
        if not item.get("public_host") or not 1 <= int(item["port_start"]) <= int(item["port_end"]) <= 65535:
            raise ValueError(f"invalid fleet configuration for {region}")
        if int(item["max_instances"]) < 1:
            raise ValueError(f"max_instances must be positive for {region}")
    return data

def make_handler(supervisor: FleetSupervisor, admin_key: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            print(f"[fleet] {self.client_address[0]} {fmt % args}")
        def send_json(self, status, data):
            raw = json.dumps(data, separators=(",", ":")).encode()
            self.send_response(status); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw))); self.send_header("Cache-Control", "no-store")
            self.end_headers(); self.wfile.write(raw)
        def authorized(self):
            supplied = self.headers.get("X-Fellague-Admin-Key", "")
            return bool(admin_key) and secrets.compare_digest(supplied, admin_key)
        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/health":
                self.send_json(200, {"status": "ok", "service": "fellague-fleet"}); return
            if path == "/v1/regions":
                self.send_json(200, supervisor.public_region_directory()); return
            if path in ("/admin", "/v1/fleet", "/v1/fleet/events"):
                if not self.authorized():
                    self.send_json(403, {"error": "forbidden"}); return
                if path == "/v1/fleet/events":
                    self.send_json(200, {"journal_sequence": supervisor._journal_seq,
                                         "journal_head_hash": supervisor._journal_hash,
                                         "events": list(supervisor._recent_events)}); return
                if path == "/admin":
                    body = DASHBOARD.encode()
                    self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
                    self.end_headers(); self.wfile.write(body); return
                self.send_json(200, supervisor.snapshot()); return
            self.send_json(404, {"error": "not_found"})
        def do_POST(self):
            path = urlparse(self.path).path
            if path in ("/v1/play", "/v1/matchmaking/queue", "/v1/matchmaking/heartbeat", "/v1/matchmaking/reconnect", "/v1/matchmaking/release", "/v1/matchmaking/telemetry"):
                auth = self.headers.get("Authorization", "")
                if not auth.startswith("Bearer "):
                    self.send_json(401, {"error": "missing_token"}); return
                token = auth[7:].strip()
                actions = {"/v1/play": supervisor.play_now,
                           "/v1/matchmaking/queue": supervisor.queue_player,
                           "/v1/matchmaking/heartbeat": supervisor.heartbeat_player,
                           "/v1/matchmaking/reconnect": supervisor.reconnect_player,
                           "/v1/matchmaking/release": supervisor.release_player}
                if path == "/v1/matchmaking/telemetry":
                    try:
                        size = int(self.headers.get("Content-Length", "0"))
                        if not 1 <= size <= 1024: raise ValueError()
                        body = json.loads(self.rfile.read(size))
                        if not isinstance(body, dict): raise ValueError()
                    except (ValueError, json.JSONDecodeError):
                        self.send_json(400, {"error": "invalid_json"}); return
                    status, result = supervisor.report_player_telemetry(token, body.get("rtt_ms"),
                                                                       body.get("packet_loss_percent", 0.0),
                                                                       body.get("jitter_ms", 0.0))
                else:
                    status, result = actions[path](token)
                self.send_json(status, result); return
            if not self.authorized():
                self.send_json(403, {"error": "forbidden"}); return
            if path == "/v1/admin/admission":
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 1 <= size <= 1024: raise ValueError()
                    body = json.loads(self.rfile.read(size))
                    if not isinstance(body, dict) or not isinstance(body.get("enabled"), bool): raise ValueError()
                except (ValueError, json.JSONDecodeError):
                    self.send_json(400, {"error": "invalid_json_or_enabled_flag"}); return
                self.send_json(200, supervisor.set_admission(body["enabled"])); return
            if path.startswith("/v1/matches/") and path.endswith("/drain"):
                mid = path[len("/v1/matches/"):-len("/drain")]
                if supervisor.drain(mid): self.send_json(200, {"status": "draining", "match_id": mid})
                else: self.send_json(404, {"error": "match_not_found_or_not_active"})
                return
            if path == "/v1/matches/allocate":
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 1 <= size <= 1024: raise ValueError()
                    body = json.loads(self.rfile.read(size))
                    if not isinstance(body, dict): raise ValueError()
                except (ValueError, json.JSONDecodeError):
                    self.send_json(400, {"error": "invalid_json"}); return
                status, result = supervisor.allocate(str(body.get("region", "")))
                self.send_json(status, result); return
            if path.startswith("/v1/matches/") and path.endswith("/stop"):
                mid = path[len("/v1/matches/"):-len("/stop")]
                if supervisor.stop(mid): self.send_json(200, {"status": "stopping", "match_id": mid})
                else: self.send_json(404, {"error": "match_not_found"})
                return
            self.send_json(404, {"error": "not_found"})
    return Handler

DASHBOARD = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>FELLAGUE WORLD Fleet</title><style>body{font:15px system-ui;background:#101923;color:#e9f0f5;margin:1rem}h1{color:#7dd3fc}.card{background:#1c2b38;padding:1rem;margin:1rem 0;border-radius:12px;overflow:auto}.bar{display:flex;gap:.6rem;flex-wrap:wrap}button{padding:.65rem 1rem;border:0;border-radius:8px;cursor:pointer;background:#2563eb;color:white}button.warn{background:#b45309}button.stop{background:#b91c1c}table{width:100%;border-collapse:collapse;min-width:680px}td,th{text-align:left;padding:.6rem;border-bottom:1px solid #405363}.muted{color:#a9bac8}.ok{color:#86efac}.bad{color:#fca5a5}</style></head><body><h1>FELLAGUE WORLD — Fleet Control v2.01</h1><p class=muted>Live regional dedicated-server monitoring · Human player reservations · Refresh every 3 seconds</p><div class=card><div class=bar><button id=pause>Pause matchmaking</button><button id=resume>Resume matchmaking</button><span id=auth class=muted></span></div></div><div id=summary class=card>Loading…</div><div id=host class=card></div><div class=card><table><thead><tr><th>Match</th><th>Region</th><th>State</th><th>PID</th><th>UDP</th><th>Players</th><th>Restarts</th><th>Actions</th></tr></thead><tbody id=rows></tbody></table></div><script>const key=prompt('Admin key');const headers={'X-Fellague-Admin-Key':key,'Content-Type':'application/json'};const el=s=>document.querySelector(s);async function post(path,data){const r=await fetch(path,{method:'POST',headers,body:JSON.stringify(data||{})});return r.json()}async function load(){try{const r=await fetch('/v1/fleet',{headers});if(!r.ok){el('#summary').textContent='Access denied';return}const d=await r.json();el('#auth').textContent=d.admission.enabled?'Matchmaking admission: ON':'Matchmaking admission: PAUSED';el('#auth').className=d.admission.enabled?'ok':'bad';el('#summary').textContent=Object.entries(d.regions).map(([k,v])=>k.toUpperCase()+': '+v.active_matches+'/'+v.configured_limit+' active matches · '+v.reserved_human_players+' real-player reservations · '+(v.health?.state||'unknown')).join(' | ');const p=d.host.admission_pressure.pressure||{};el('#host').textContent='Host load / CPU: '+(p.load_per_cpu??'n/a')+' · Available RAM: '+(p.available_memory_bytes??'n/a')+' bytes · Crashes: '+d.counters.process_crashes+' · Restarts: '+d.counters.process_restarts+' · Reconnects: '+d.counters.players_reconnected+' · Durable journal seq: '+d.durability.journal_sequence+' · Persistence: '+(d.durability.enabled?'configured':'disabled');const body=el('#rows');body.replaceChildren();for(const m of d.matches){const tr=document.createElement('tr');const vals=[m.match_id,m.region,m.state,m.pid,m.port,m.reserved_players+'/60',m.restart_count];for(const v of vals){const td=document.createElement('td');td.textContent=String(v);tr.appendChild(td)}const td=document.createElement('td');if(['starting','running'].includes(m.state)){const b=document.createElement('button');b.className='warn';b.textContent='Drain';b.onclick=async()=>{await post('/v1/matches/'+encodeURIComponent(m.match_id)+'/drain');load()};td.appendChild(b)}const stop=document.createElement('button');stop.className='stop';stop.textContent='Stop';stop.onclick=async()=>{if(confirm('Stop match '+m.match_id+'?')){await post('/v1/matches/'+encodeURIComponent(m.match_id)+'/stop');load()}};td.appendChild(stop);tr.appendChild(td);body.appendChild(tr)}}catch(e){el('#summary').textContent='Monitoring connection error'}}el('#pause').onclick=async()=>{await post('/v1/admin/admission',{enabled:false});load()};el('#resume').onclick=async()=>{await post('/v1/admin/admission',{enabled:true});load()};load();setInterval(load,3000)</script></body></html>"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="fleet_config.json")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--check-config", action="store_true", help="Run read-only regional deployment preflight and exit")
    args = parser.parse_args()
    config = load_config(args.config)
    if args.check_config:
        result = deployment_preflight(config)
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["ready"] else 2)
    key = os.environ.get("FELLAGUE_FLEET_ADMIN_KEY", "")
    if len(key.encode()) < 32:
        raise SystemExit("FELLAGUE_FLEET_ADMIN_KEY must be at least 32 bytes.")
    supervisor = FleetSupervisor(config)
    httpd = ThreadingHTTPServer((args.host, args.port), make_handler(supervisor, key))
    print(f"FELLAGUE fleet control listening on {args.host}:{args.port}")
    timer = threading.Thread(target=lambda: monitor_loop(supervisor), daemon=True); timer.start()
    httpd.serve_forever()

def monitor_loop(supervisor):
    while True:
        supervisor.refresh()
        time.sleep(2)

if __name__ == "__main__":
    main()
