"""Durable, privacy-minimizing network quality intelligence.

Accepts bounded, deduplicated measurements and exposes rolling server/region
summaries plus advisory route recommendations. It never migrates live matches;
matchmaking/failover adapters remain responsible for applying safe decisions.
"""
from __future__ import annotations

import math
import sqlite3
import time
from pathlib import Path


class NetworkPerformanceIntelligence:
    def __init__(self, database_path: Path, *, window_seconds: float = 180.0,
                 freshness_seconds: float = 60.0, minimum_samples: int = 3,
                 clock=time.time):
        if isinstance(window_seconds, bool) or not isinstance(window_seconds, (int, float)) or not math.isfinite(window_seconds) or window_seconds < 10:
            raise ValueError("invalid_window_seconds")
        if isinstance(freshness_seconds, bool) or not isinstance(freshness_seconds, (int, float)) or not math.isfinite(freshness_seconds) or not 1 <= freshness_seconds <= window_seconds:
            raise ValueError("invalid_freshness_seconds")
        if isinstance(minimum_samples, bool) or not isinstance(minimum_samples, int) or not 1 <= minimum_samples <= 1000:
            raise ValueError("invalid_minimum_samples")
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.window = float(window_seconds)
        self.freshness = float(freshness_seconds)
        self.minimum_samples = minimum_samples
        self.clock = clock
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS network_samples (
                sample_id TEXT PRIMARY KEY, region TEXT NOT NULL, server_id TEXT NOT NULL,
                rtt_ms REAL NOT NULL, packet_loss REAL NOT NULL, jitter_ms REAL NOT NULL,
                sampled_at REAL NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_network_samples_scope_time ON network_samples(region,server_id,sampled_at)")

    def _db(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return _Connection(db)

    @staticmethod
    def _id(value):
        return isinstance(value, str) and 1 <= len(value) <= 128 and value.strip() == value

    def ingest(self, *, sample_id, region, server_id, rtt_ms, packet_loss_percent=0.0,
               jitter_ms=0.0, sampled_at=None):
        if not all(self._id(v) for v in (sample_id, region, server_id)):
            return {"status": 400, "error": "invalid_sample_identity"}
        try:
            rtt, loss, jitter = float(rtt_ms), float(packet_loss_percent), float(jitter_ms)
            at = float(self.clock() if sampled_at is None else sampled_at)
        except (TypeError, ValueError, OverflowError):
            return {"status": 400, "error": "invalid_network_metrics"}
        if not all(math.isfinite(v) for v in (rtt, loss, jitter, at)):
            return {"status": 400, "error": "non_finite_network_metrics"}
        if not 0 <= rtt <= 5000:
            return {"status": 400, "error": "rtt_out_of_range"}
        if not 0 <= loss <= 100:
            return {"status": 400, "error": "packet_loss_out_of_range"}
        if not 0 <= jitter <= 5000:
            return {"status": 400, "error": "jitter_out_of_range"}
        now = float(self.clock())
        if at > now + 5 or at < now - self.window:
            return {"status": 400, "error": "sample_timestamp_outside_window"}
        with self._db() as db:
            try:
                db.execute("INSERT INTO network_samples VALUES(?,?,?,?,?,?,?)",
                           (sample_id, region, server_id, rtt, loss, jitter, at))
            except sqlite3.IntegrityError:
                return {"status": 200, "result": "duplicate_ignored"}
            db.execute("DELETE FROM network_samples WHERE sampled_at < ?", (now - self.window,))
        return {"status": 202, "result": "recorded"}

    @staticmethod
    def _percentile(values, percentile):
        ordered = sorted(values)
        index = max(0, min(len(ordered) - 1, math.ceil(percentile * len(ordered)) - 1))
        return round(ordered[index], 2)

    def _summary(self, rows, now):
        fresh = [r for r in rows if now - r[3] <= self.freshness]
        if len(fresh) < self.minimum_samples:
            return {"sample_count": len(fresh), "status": "insufficient_data",
                    "freshness_seconds": self.freshness}
        rtts, losses, jitters = ([r[i] for r in fresh] for i in (0, 1, 2))
        median = self._percentile(rtts, .5)
        p95 = self._percentile(rtts, .95)
        avg_loss = round(sum(losses) / len(losses), 2)
        avg_jitter = round(sum(jitters) / len(jitters), 2)
        if avg_loss >= 5 or avg_jitter >= 100 or p95 >= 250:
            quality = "poor"
        elif avg_loss >= 2 or avg_jitter >= 60 or median >= 150:
            quality = "degraded"
        else:
            quality = "good"
        return {"status": "measured", "sample_count": len(fresh), "median_rtt_ms": median, "p95_rtt_ms": p95,
                "average_packet_loss_percent": avg_loss, "average_jitter_ms": avg_jitter,
                "quality": quality, "freshness_seconds": self.freshness,
                "oldest_sample_age_seconds": round(max(0, now - min(r[3] for r in fresh)), 2)}

    def snapshot(self):
        now = float(self.clock())
        with self._db() as db:
            rows = db.execute("SELECT region,server_id,rtt_ms,packet_loss,jitter_ms,sampled_at FROM network_samples WHERE sampled_at>=? ORDER BY sampled_at DESC",
                              (now - self.window,)).fetchall()
        grouped = {}
        for region, server, rtt, loss, jitter, at in rows:
            grouped.setdefault((region, server), []).append((rtt, loss, jitter, at))
        servers = [{"region": region, "server_id": server, **self._summary(samples, now)}
                   for (region, server), samples in sorted(grouped.items())]
        by_region = {}
        for row in servers:
            by_region.setdefault(row["region"], []).append(row)
        regions = []
        for region, items in sorted(by_region.items()):
            eligible = [x for x in items if x["status"] != "insufficient_data"]
            if not eligible:
                regions.append({"region": region, "status": "insufficient_data", "server_count": len(items)})
                continue
            regions.append({"region": region, "status": "measured", "server_count": len(items),
                            "measured_server_count": len(eligible),
                            "median_rtt_ms": self._percentile([x["median_rtt_ms"] for x in eligible], .5),
                            "worst_server_p95_rtt_ms": max(x["p95_rtt_ms"] for x in eligible),
                            "poor_server_count": sum(x["quality"] == "poor" for x in eligible)})
        return {"window_seconds": self.window, "minimum_samples": self.minimum_samples,
                "server_count": len(servers), "region_count": len(regions),
                "servers": servers, "regions": regions, "sampled_at": now}

    def recommend_server(self, candidates, *, max_p95_rtt_ms=250.0):
        """Return a measured advisory target; no live session is moved by this method."""
        try:
            ceiling = float(max_p95_rtt_ms)
        except (TypeError, ValueError):
            return {"selected_server": None, "reason": "invalid_latency_ceiling"}
        if not math.isfinite(ceiling) or ceiling <= 0 or not isinstance(candidates, list):
            return {"selected_server": None, "reason": "invalid_candidates"}
        snapshot = self.snapshot()
        measured = {(x["region"], x["server_id"]): x for x in snapshot["servers"]}
        ranked = []
        for candidate in candidates[:500]:
            if not isinstance(candidate, dict) or candidate.get("healthy") is not True:
                continue
            region, server = candidate.get("region"), candidate.get("server_id")
            if not self._id(region) or not self._id(server):
                continue
            metrics = measured.get((region, server))
            if not metrics or metrics.get("status") == "insufficient_data":
                continue
            slots = candidate.get("available_slots")
            if isinstance(slots, bool) or not isinstance(slots, int) or slots < 1:
                continue
            if metrics["p95_rtt_ms"] > ceiling or metrics["quality"] == "poor":
                continue
            score = metrics["p95_rtt_ms"] + metrics["average_jitter_ms"] * .5 + metrics["average_packet_loss_percent"] * 10
            ranked.append((score, -slots, region, server, metrics))
        ranked.sort(key=lambda x: x[:4])
        if not ranked:
            return {"selected_server": None, "reason": "no_fresh_healthy_measured_candidate", "ranked_candidates": []}
        best = ranked[0]
        return {"selected_server": best[3], "selected_region": best[2],
                "reason": "best_measured_quality_with_capacity", "advisory_only": True,
                "ranked_candidates": [{"server_id": x[3], "region": x[2], "score": round(x[0], 2),
                                       "p95_rtt_ms": x[4]["p95_rtt_ms"], "quality": x[4]["quality"]}
                                      for x in ranked]}


class _Connection:
    def __init__(self, db): self.db = db
    def __enter__(self): return self.db.__enter__()
    def __exit__(self, *args):
        try: return self.db.__exit__(*args)
        finally: self.db.close()
