
from datetime import datetime, timezone
from statistics import mean


class CrowdAnalytics:
    """
    Converts person detection and tracking results
    into useful crowd analytics.
    """

    def __init__(self):
        self.frame_records = []
        self.unique_track_ids = set()
        self.total_detections = 0
        self.max_people = 0
        self.peak_timestamp = 0.0

    def update(self, people, frame_number, timestamp_seconds):
        current_count = len(people)

        self.total_detections += current_count

        for person in people:
            track_id = person.get("track_id")

            if track_id is not None:
                self.unique_track_ids.add(track_id)

        if current_count > self.max_people:
            self.max_people = current_count
            self.peak_timestamp = timestamp_seconds

        self.frame_records.append({
            "frame_number": frame_number,
            "timestamp_seconds": round(timestamp_seconds, 2),
            "people_count": current_count,
        })

    def generate_report(self, processed_frames):
        counts = [
            record["people_count"]
            for record in self.frame_records
        ]

        average_count = mean(counts) if counts else 0
        first_count = counts[0] if counts else 0
        latest_count = counts[-1] if counts else 0

        if latest_count > first_count:
            trend = "increasing"
        elif latest_count < first_count:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "processed_frames": processed_frames,
                "total_frame_detections": self.total_detections,
                "unique_tracked_ids": len(self.unique_track_ids),
                "maximum_people_in_frame": self.max_people,
                "average_people_per_frame": round(average_count, 2),
                "first_frame_people": first_count,
                "latest_frame_people": latest_count,
                "crowd_count_trend": trend,
                "peak_crowd_timestamp_seconds": round(
                    self.peak_timestamp, 2
                ),
            },
            "timeline": self.frame_records,
        }
