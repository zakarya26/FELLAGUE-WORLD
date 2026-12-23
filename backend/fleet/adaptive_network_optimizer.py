"""Bounded adaptive client-network policy; server simulation remains authoritative."""
from __future__ import annotations

import math


_POLICIES = {
    "excellent": {"snapshot_rate_hz": 20, "interpolation_buffer_ms": 100,
                  "redundant_input_packets": 1, "client_prediction_limit_ms": 80},
    "stable": {"snapshot_rate_hz": 15, "interpolation_buffer_ms": 140,
               "redundant_input_packets": 2, "client_prediction_limit_ms": 120},
    "constrained": {"snapshot_rate_hz": 10, "interpolation_buffer_ms": 200,
                    "redundant_input_packets": 3, "client_prediction_limit_ms": 160},
}


class AdaptiveNetworkOptimizer:
    """Produces advisory, bounded replication settings with hysteresis.

    It never changes authoritative server tick rate, hit validation, movement
    limits, or match ownership. Integrators must apply policies only to the
    receiving client's replication/visual smoothing path.
    """
    def __init__(self, *, degrade_after: int = 2, recover_after: int = 4):
        if isinstance(degrade_after, bool) or not isinstance(degrade_after, int) or not 1 <= degrade_after <= 10:
            raise ValueError("invalid_degrade_after")
        if isinstance(recover_after, bool) or not isinstance(recover_after, int) or not 1 <= recover_after <= 20:
            raise ValueError("invalid_recover_after")
        self.degrade_after = degrade_after
        self.recover_after = recover_after
        self.tier = "excellent"
        self._bad_streak = 0
        self._good_streak = 0
        self._revision = 0

    @staticmethod
    def _tier(rtt_ms, loss_percent, jitter_ms):
        vals = (rtt_ms, loss_percent, jitter_ms)
        if any(isinstance(v, bool) for v in vals):
            raise ValueError("invalid_network_metrics")
        try:
            rtt, loss, jitter = map(float, vals)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("invalid_network_metrics")
        if not all(math.isfinite(v) for v in (rtt, loss, jitter)):
            raise ValueError("non_finite_network_metrics")
        if not 0 <= rtt <= 5000 or not 0 <= loss <= 100 or not 0 <= jitter <= 5000:
            raise ValueError("network_metrics_out_of_range")
        if loss >= 5 or jitter >= 100 or rtt >= 250:
            return "constrained"
        if loss >= 2 or jitter >= 60 or rtt >= 150:
            return "stable"
        return "excellent"

    def update(self, *, rtt_ms, packet_loss_percent, jitter_ms):
        observed = self._tier(rtt_ms, packet_loss_percent, jitter_ms)
        order = {"excellent": 0, "stable": 1, "constrained": 2}
        current = order[self.tier]
        target = order[observed]
        changed = False
        if target > current:
            self._bad_streak += 1
            self._good_streak = 0
            if self._bad_streak >= self.degrade_after:
                self.tier = observed
                self._bad_streak = 0
                changed = True
        elif target < current:
            self._good_streak += 1
            self._bad_streak = 0
            if self._good_streak >= self.recover_after:
                # Recover only one tier at a time to avoid oscillation.
                self.tier = ("excellent", "stable", "constrained")[current - 1]
                self._good_streak = 0
                changed = True
        else:
            self._bad_streak = self._good_streak = 0
        if changed:
            self._revision += 1
        return {"tier": self.tier, **_POLICIES[self.tier],
                "policy_revision": self._revision, "changed": changed,
                "advisory_only": True,
                "authority": "server_authoritative_simulation_unchanged"}

    def current(self):
        return {"tier": self.tier, **_POLICIES[self.tier],
                "policy_revision": self._revision, "changed": False,
                "advisory_only": True,
                "authority": "server_authoritative_simulation_unchanged"}
