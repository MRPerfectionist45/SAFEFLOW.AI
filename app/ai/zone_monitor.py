
import cv2
import numpy as np


class ZoneMonitor:
    """
    Zone-based crowd monitoring for SAFEFLOW.AI.

    Features:
    - Configurable polygon zones
    - People counting inside each zone
    - Occupancy percentage calculation
    - Zone risk classification
    - Zone-specific alerts
    - Zone visualization on video

    Note:
    Default capacities are demonstration values.
    They must be calibrated for the actual venue.
    """

    def __init__(self, alert_cooldown_seconds=10):

        self.alert_cooldown_seconds = alert_cooldown_seconds

        # Normalized polygon coordinates (0.0 to 1.0).
        # These four zones divide the camera view into quadrants.

        self.zones = {
            "Zone A": {
                "polygon": [
                    (0.00, 0.00),
                    (0.50, 0.00),
                    (0.50, 0.50),
                    (0.00, 0.50),
                ],
                "capacity": 8,
            },

            "Zone B": {
                "polygon": [
                    (0.50, 0.00),
                    (1.00, 0.00),
                    (1.00, 0.50),
                    (0.50, 0.50),
                ],
                "capacity": 8,
            },

            "Zone C": {
                "polygon": [
                    (0.00, 0.50),
                    (0.50, 0.50),
                    (0.50, 1.00),
                    (0.00, 1.00),
                ],
                "capacity": 8,
            },

            "Zone D": {
                "polygon": [
                    (0.50, 0.50),
                    (1.00, 0.50),
                    (1.00, 1.00),
                    (0.50, 1.00),
                ],
                "capacity": 8,
            },
        }

        # Zone statistics
        self.stats = {
            name: {
                "latest_count": 0,
                "peak_count": 0,
                "frames_monitored": 0,
                "frames_over_capacity": 0,
            }
            for name in self.zones
        }

        self.alerts = []
        self.last_alert_time = {}
        self.alert_counter = 0

    # --------------------------------------------------
    # Convert normalized polygon coordinates to pixels
    # --------------------------------------------------

    def _pixel_polygon(self, polygon, width, height):

        return np.array(
            [
                (int(x * width), int(y * height))
                for x, y in polygon
            ],
            dtype=np.int32,
        )

    # --------------------------------------------------
    # Check whether a point belongs to a zone
    # --------------------------------------------------

    def _point_inside(self, point, polygon):

        return cv2.pointPolygonTest(
            polygon,
            (float(point[0]), float(point[1])),
            False,
        ) >= 0

    # --------------------------------------------------
    # Generate zone alert
    # --------------------------------------------------

    def _create_alert(
        self,
        zone_name,
        severity,
        count,
        capacity,
        occupancy,
        timestamp_seconds,
        frame_number,
    ):

        alert_key = (zone_name, severity)

        last_time = self.last_alert_time.get(alert_key)

        # Prevent repeated alerts within cooldown period
        if (
            last_time is not None
            and timestamp_seconds - last_time
            < self.alert_cooldown_seconds
        ):
            return None

        self.alert_counter += 1

        alert = {
            "alert_id": f"ZONE-{self.alert_counter:04d}",
            "type": "zone_capacity",
            "zone": zone_name,
            "severity": severity,
            "message": (
                f"{zone_name} occupancy is "
                f"{occupancy:.1f}% "
                f"({count}/{capacity} people)."
            ),
            "timestamp_seconds": round(timestamp_seconds, 2),
            "frame_number": frame_number,
            "people_count": count,
            "capacity": capacity,
            "occupancy_percentage": round(occupancy, 2),
            "status": "active",
        }

        self.alerts.append(alert)
        self.last_alert_time[alert_key] = timestamp_seconds

        return alert

    # --------------------------------------------------
    # Main zone monitoring function
    # --------------------------------------------------

    def update(
        self,
        people,
        frame_width,
        frame_height,
        timestamp_seconds,
        frame_number,
    ):

        # Convert all zone polygons to pixel coordinates
        pixel_zones = {
            name: self._pixel_polygon(
                config["polygon"],
                frame_width,
                frame_height,
            )
            for name, config in self.zones.items()
        }

        counts = {
            name: 0
            for name in self.zones
        }

        # Assign each person to one zone using
        # the bottom-centre of their bounding box.

        for person in people:

            box = person.get("bounding_box")

            if not box or len(box) != 4:
                continue

            x1, y1, x2, y2 = box

            foot_point = (
                (x1 + x2) / 2,
                y2,
            )

            for zone_name, polygon in pixel_zones.items():

                if self._point_inside(
                    foot_point,
                    polygon,
                ):
                    counts[zone_name] += 1
                    break

        snapshot = {}
        new_alerts = []

        # Calculate occupancy and risk for every zone
        for zone_name, config in self.zones.items():

            count = counts[zone_name]
            capacity = config["capacity"]

            occupancy = (
                count / capacity
            ) * 100

            stats = self.stats[zone_name]

            stats["latest_count"] = count

            stats["peak_count"] = max(
                stats["peak_count"],
                count,
            )

            stats["frames_monitored"] += 1

            if count > capacity:
                stats["frames_over_capacity"] += 1

            # Classify zone status
            if count >= capacity:

                status = "critical"
                severity = "high"

            elif occupancy >= 80:

                status = "warning"
                severity = "warning"

            else:

                status = "normal"
                severity = None

            snapshot[zone_name] = {
                "people_count": count,
                "capacity": capacity,
                "occupancy_percentage": round(
                    occupancy,
                    2,
                ),
                "status": status,
            }

            # Generate alert if necessary
            if severity:

                alert = self._create_alert(
                    zone_name=zone_name,
                    severity=severity,
                    count=count,
                    capacity=capacity,
                    occupancy=occupancy,
                    timestamp_seconds=timestamp_seconds,
                    frame_number=frame_number,
                )

                if alert:
                    new_alerts.append(alert)

        return snapshot, new_alerts

    # --------------------------------------------------
    # Draw zones on processed video
    # --------------------------------------------------

    def draw_zones(self, frame, snapshot):

        height, width = frame.shape[:2]

        overlay = frame.copy()

        for zone_name, config in self.zones.items():

            polygon = self._pixel_polygon(
                config["polygon"],
                width,
                height,
            )

            zone_data = snapshot.get(
                zone_name,
                {},
            )

            status = zone_data.get(
                "status",
                "normal",
            )

            # Colors are in OpenCV BGR format
            if status == "critical":

                color = (0, 0, 255)

            elif status == "warning":

                color = (0, 165, 255)

            else:

                color = (0, 200, 0)

            # Draw transparent zone overlay
            cv2.fillPoly(
                overlay,
                [polygon],
                color,
            )

            # Draw zone boundary
            cv2.polylines(
                frame,
                [polygon],
                True,
                color,
                2,
            )

            x, y = polygon[0]

            count = zone_data.get(
                "people_count",
                0,
            )

            capacity = zone_data.get(
                "capacity",
                0,
            )

            occupancy = zone_data.get(
                "occupancy_percentage",
                0,
            )

            label = (
                f"{zone_name}: "
                f"{count}/{capacity} "
                f"({occupancy:.0f}%)"
            )

            cv2.putText(
                frame,
                label,
                (x + 10, y + 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2,
            )

        # Blend overlay with original frame
        cv2.addWeighted(
            overlay,
            0.10,
            frame,
            0.90,
            0,
            frame,
        )

        return frame

    # --------------------------------------------------
    # Generate zone monitoring report
    # --------------------------------------------------

    def generate_report(self):

        severity_counts = {
            "high": 0,
            "warning": 0,
        }

        for alert in self.alerts:

            severity_counts[
                alert["severity"]
            ] += 1

        zone_report = {}

        for name, stats in self.stats.items():

            capacity = self.zones[name]["capacity"]

            zone_report[name] = {
                "capacity": capacity,
                "latest_count": stats["latest_count"],
                "peak_count": stats["peak_count"],
                "frames_monitored": stats["frames_monitored"],
                "frames_over_capacity": stats["frames_over_capacity"],
                "latest_occupancy_percentage": round(
                    stats["latest_count"] / capacity * 100,
                    2,
                ),
                "peak_occupancy_percentage": round(
                    stats["peak_count"] / capacity * 100,
                    2,
                ),
            }

        return {
            "total_zone_alerts": len(self.alerts),
            "high_severity_alerts": severity_counts["high"],
            "warning_alerts": severity_counts["warning"],
            "zones": zone_report,
            "alerts": self.alerts,
        }
