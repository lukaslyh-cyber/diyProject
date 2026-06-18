from __future__ import annotations

from flask import Blueprint, jsonify, request

from insight_system.db import Database
from insight_system.deep_dive import DeepDiveService
from insight_system.evidence import EvidenceBuilder
from insight_system.feedback import FeedbackService
from insight_system.knowledge_base import KnowledgeSearchService
from insight_system.pipeline import InsightPipeline


def create_insight_blueprint(db_path: str = "data/insights.db") -> Blueprint:
    blueprint = Blueprint("insights_api", __name__, url_prefix="/api")

    @blueprint.post("/insights/refresh")
    def refresh():
        pipeline = InsightPipeline(db_path)
        try:
            result = pipeline.refresh(request.get_json(force=True, silent=True) or [])
        finally:
            pipeline.close()
        return jsonify(result.__dict__)

    @blueprint.get("/events")
    def events():
        return _search_events_response(db_path)

    @blueprint.get("/search/events")
    def search_events():
        return _search_events_response(db_path)

    @blueprint.get("/events/<event_id>")
    def event_detail(event_id: str):
        db = Database(db_path)
        try:
            event = db.get_event(event_id)
            if not event:
                return jsonify({"error": "event not found"}), 404
            articles = db.get_articles_for_event(event_id)
            evidence = EvidenceBuilder().build_event_evidence(event, articles)
            score_details = [dict(row) for row in db.query("SELECT * FROM event_score_details WHERE event_id = ?", (event_id,))]
            feedback_summary = FeedbackService(db).get_feedback_summary("event", event_id)
            alerts = [dict(row) for row in db.query("SELECT * FROM alerts WHERE event_id = ? ORDER BY created_at DESC", (event_id,))]
            return jsonify(
                {
                    "event": event.__dict__,
                    "articles": [article.__dict__ for article in articles],
                    "evidence": evidence,
                    "score_details": score_details,
                    "feedback_summary": feedback_summary,
                    "alerts": alerts,
                }
            )
        finally:
            db.close()

    @blueprint.get("/reports")
    def reports():
        db = Database(db_path)
        try:
            service = KnowledgeSearchService(db)
            results = service.search_reports(query=request.args.get("query"), period_type=request.args.get("period_type"), limit=int(request.args.get("limit", 10)))
            return jsonify([report.__dict__ for report in results])
        finally:
            db.close()

    @blueprint.post("/feedback")
    def feedback():
        payload = request.get_json(force=True)
        db = Database(db_path)
        try:
            FeedbackService(db).add_feedback(payload["target_type"], payload["target_id"], payload["feedback_type"], payload.get("note"))
            return jsonify({"status": "ok"})
        finally:
            db.close()

    @blueprint.post("/events/<event_id>/deep-dive")
    def deep_dive(event_id: str):
        db = Database(db_path)
        try:
            return jsonify({"markdown": DeepDiveService(db).generate_deep_dive(event_id)})
        finally:
            db.close()

    @blueprint.get("/alerts")
    def alerts():
        db = Database(db_path)
        try:
            rows = db.query("SELECT * FROM alerts ORDER BY created_at DESC")
            return jsonify([dict(row) for row in rows])
        finally:
            db.close()

    return blueprint


def _search_events_response(db_path: str):
    db = Database(db_path)
    try:
        service = KnowledgeSearchService(db)
        results = service.search_events(
            query=request.args.get("query"),
            topic=request.args.get("topic"),
            grade=request.args.get("grade"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            limit=int(request.args.get("limit", 20)),
        )
        return jsonify([event.__dict__ for event in results])
    finally:
        db.close()
