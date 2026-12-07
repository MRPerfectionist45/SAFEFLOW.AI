
from collections import deque


class SafetyMonitor:
    """
    Rule-based crowd safety monitoring.

    Generates warning indicators for:
    1. Overcrowding
    2. Rapid increase in crowd count
    3. Persistent high crowd count

    These alerts indicate conditions requiring attention.
    They do not independently confirm an emergency.
    """

    def __init__(
        self,
        overcrowding_limit=10,
        surge_increase=5,
        surge_window_seconds=5,
        congestion_duration_seconds=10,
        alert_cooldown_seconds=10,
    ):
        self.overcrowding_limit = overcrowding_limit
        self.surge_increase = surge_increase
        self.surge_window_seconds = surge_window_seconds
        self.congestion_duration_seconds = congestion_duration_seconds
        self.alert_cooldown_seconds = alert_cooldown_seconds

        self.history = deque()
        self.alerts = []
        self.last_alert_time = {}

        self.high_crowd_start = None
        self.alert_counter = 0

    def _create_alert(
        self,
        alert_type,
        severity,
        message,
        timestamp_seconds,
        frame_number,
        people_count,
    ):
        last_time = self.last_alert_time.get(alert_type)

        if (
            last_time is not None
            and timestamp_seconds - last_time
            < self.alert_cooldown_seconds
        ):
            return None

        self.alert_counter += 1

        alert = {
            "alert_id": f"SAFE-{self.alert_counter:04d}",
            "type": alert_type,
            "severity": severity,
            "message": message,
            "timestamp_seconds": round(timestamp_seconds, 2),
            "frame_number": frame_number,
            "people_count": people_count,
            "status": "active",
        }

        self.alerts.append(alert)
        self.last_alert_time[alert_type] = timestamp_seconds

        return alert

    def update(self, people, frame_number, timestamp_seconds):
        current_count = len(people)
        new_alerts = []

        # Keep only recent crowd-count observations.
        self.history.append((timestamp_seconds, current_count))

        while (
            self.history
            and timestamp_seconds - self.history[0][0]
            > self.surge_window_seconds
        ):
            self.history.popleft()

        # Rule 1: Overcrowding
        if current_count >= self.overcrowding_limit:
            alert = self._create_alert(
                alert_type="overcrowding",
                severity="high",
                message=(
                    "Crowd count has reached or exceeded "
                    "the configured overcrowding limit."
                ),
                timestamp_seconds=timestamp_seconds,
                frame_number=frame_number,
                people_count=current_count,
            )

            if alert:
                new_alerts.append(alert)

        # Rule 2: Rapid increase in crowd count
        if len(self.history) >= 2:
            previous_count = self.history[0][1]
            increase = current_count - previous_count

            if increase >= self.surge_increase:
                alert = self._create_alert(
                    alert_type="rapid_crowd_increase",
                    severity="warning",
                    message=(
                        "Crowd count increased rapidly within "
                        "the configured monitoring window."
                    ),
                    timestamp_seconds=timestamp_seconds,
                    frame_number=frame_number,
                    people_count=current_count,
                )

                if alert:
                    new_alerts.append(alert)

        # Rule 3: Persistent high crowd count
        if current_count >= self.overcrowding_limit:
            if self.high_crowd_start is None:
                self.high_crowd_start = timestamp_seconds

            duration = timestamp_seconds - self.high_crowd_start

            if duration >= self.congestion_duration_seconds:
                alert = self._create_alert(
                    alert_type="persistent_high_crowd",
                    severity="high",
                    message=(
                        "High crowd count has persisted for "
                        "the configured duration."
                    ),
                    timestamp_seconds=timestamp_seconds,
                    frame_number=frame_number,
                    people_count=current_count,
                )

                if alert:
                    new_alerts.append(alert)
        else:
            self.high_crowd_start = None

        return new_alerts

    def generate_report(self):
        severity_counts = {
            "high": 0,
            "warning": 0,
        }

        for alert in self.alerts:
            severity_counts[alert["severity"]] += 1

        return {
            "total_alerts": len(self.alerts),
            "high_severity_alerts": severity_counts["high"],
            "warning_alerts": severity_counts["warning"],
            "alerts": self.alerts,
        }
