
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
)

# Project root directory
PROJECT_DIR = Path(__file__).resolve().parents[2]

# Analytics reports directory
ANALYTICS_DIR = PROJECT_DIR / "data" / "analytics"


def get_latest_report():
    """Read the most recently generated analytics report."""

    if not ANALYTICS_DIR.exists():
        raise HTTPException(
            status_code=404,
            detail="Analytics directory not found.",
        )

    report_files = list(
        ANALYTICS_DIR.glob("*_analytics.json")
    )

    if not report_files:
        raise HTTPException(
            status_code=404,
            detail="No analytics reports available.",
        )

    latest_file = max(
        report_files,
        key=lambda file: file.stat().st_mtime,
    )

    try:
        with open(latest_file, "r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError) as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read analytics report: {error}",
        )


@router.get("/overview")
def dashboard_overview():
    """Return the main dashboard KPI information."""

    report = get_latest_report()

    analytics = report.get("analytics", {}).get("summary", {})
    safety = report.get("safety_monitoring", {})
    zones = report.get("zone_monitoring", {}).get("zones", {})

    return {
        "project": "SAFEFLOW.AI",
        "video": report.get("video"),
        "total_people_detected": analytics.get(
            "total_frame_detections", 0
        ),
        "unique_tracked_ids": analytics.get(
            "unique_tracked_ids", 0
        ),
        "current_crowd_count": analytics.get(
            "latest_frame_people", 0
        ),
        "maximum_crowd_count": analytics.get(
            "maximum_people_in_frame", 0
        ),
        "average_crowd_count": analytics.get(
            "average_people_per_frame", 0
        ),
        "crowd_trend": analytics.get(
            "crowd_count_trend", "unknown"
        ),
        "total_alerts": (
            safety.get("total_alerts", 0)
            + report.get("zone_monitoring", {}).get(
                "total_zone_alerts", 0
            )
        ),
        "high_severity_alerts": (
            safety.get("high_severity_alerts", 0)
            + report.get("zone_monitoring", {}).get(
                "high_severity_alerts", 0
            )
        ),
        "zones_monitored": len(zones),
    }


@router.get("/report")
def dashboard_report():
    """Return the complete analytics report."""

    return get_latest_report()


@router.get("/alerts")
def dashboard_alerts():
    """Return general and zone-specific safety alerts."""

    report = get_latest_report()

    safety_alerts = report.get(
        "safety_monitoring", {}
    ).get("alerts", [])

    zone_alerts = report.get(
        "zone_monitoring", {}
    ).get("alerts", [])

    all_alerts = safety_alerts + zone_alerts

    all_alerts.sort(
        key=lambda alert: alert.get(
            "timestamp_seconds", 0
        ),
        reverse=True,
    )

    return {
        "total_alerts": len(all_alerts),
        "alerts": all_alerts,
    }


@router.get("/zones")
def dashboard_zones():
    """Return zone occupancy information."""

    report = get_latest_report()

    zone_data = report.get(
        "zone_monitoring", {}
    )

    return {
        "zones": zone_data.get("zones", {}),
        "total_zone_alerts": zone_data.get(
            "total_zone_alerts", 0
        ),
    }


@router.get("/timeline")
def dashboard_timeline():
    """Return crowd-count timeline for charts."""

    report = get_latest_report()

    timeline = report.get(
        "analytics", {}
    ).get("timeline", [])

    return {
        "timeline": timeline
    }
