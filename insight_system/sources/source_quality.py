from __future__ import annotations

from insight_system.models.source import Source


class SourceQualityService:
    def calculate(self, source: Source, signal_score: float = 50.0, noise_score: float = 0.0) -> dict:
        health_score = {"healthy": 90, "degraded": 55, "failed": 15, "unknown": 45}.get(source.health_status, 45)
        overall = 0.5 * source.trust_score + 0.3 * health_score + 0.2 * signal_score - 0.2 * noise_score
        return {
            "trust_score": source.trust_score,
            "signal_score": signal_score,
            "noise_score": noise_score,
            "health_score": health_score,
            "overall_source_score": round(max(0, min(100, overall)), 1),
        }
