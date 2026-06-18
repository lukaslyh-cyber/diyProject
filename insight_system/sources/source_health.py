from __future__ import annotations

from insight_system.models.common import now_iso
from insight_system.models.source import Source


class SourceHealthMonitor:
    def record_success(self, source: Source, latency_ms: float = 0.0) -> Source:
        source.last_fetched_at = now_iso()
        source.last_success_at = source.last_fetched_at
        source.last_error = ""
        source.success_count += 1
        if latency_ms:
            if source.avg_fetch_latency_ms:
                source.avg_fetch_latency_ms = (source.avg_fetch_latency_ms + latency_ms) / 2
            else:
                source.avg_fetch_latency_ms = latency_ms
        source.health_status = "healthy"
        source.updated_at = now_iso()
        return source

    def record_failure(self, source: Source, error: str) -> Source:
        source.last_fetched_at = now_iso()
        source.last_error = error
        source.failure_count += 1
        source.health_status = self.classify(source)
        source.updated_at = now_iso()
        return source

    def classify(self, source: Source) -> str:
        if source.last_success_at and source.failure_count < 2:
            return "healthy"
        if source.failure_count >= 5:
            return "failed"
        if source.failure_count >= 2:
            return "degraded"
        return "unknown"
