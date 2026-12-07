
import cv2
import json
from pathlib import Path

from app.ai.detector import PersonDetector
from app.ai.tracker import PersonTracker
from app.ai.analytics import CrowdAnalytics
from app.ai.safety_monitor import SafetyMonitor
from app.ai.zone_monitor import ZoneMonitor


class VideoProcessor:

    def __init__(self, frame_stride=2):
        self.detector = PersonDetector()
        self.tracker = PersonTracker()
        self.analytics = CrowdAnalytics()
        self.safety_monitor = SafetyMonitor()
        self.zone_monitor = ZoneMonitor()
        self.frame_stride = frame_stride

    def process_video(self, input_path, output_path, progress_callback=None):

        input_path = Path(input_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        project_dir = Path(__file__).resolve().parents[2]
        analytics_dir = project_dir / "data" / "analytics"
        analytics_dir.mkdir(parents=True, exist_ok=True)

        report_path = analytics_dir / f"{input_path.stem}_analytics.json"

        cap = cv2.VideoCapture(str(input_path))

        if not cap.isOpened():
            raise ValueError("Unable to open the input video.")

        # Get original video information
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        original_fps = cap.get(cv2.CAP_PROP_FPS)

        if original_fps <= 0:
            original_fps = 25.0

        original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Resize video for CPU-friendly processing
        max_width = 960

        if original_width > max_width:
            scale = max_width / original_width
            width = max_width
            height = int(original_height * scale)
        else:
            width = original_width
            height = original_height

        output_fps = max(original_fps / self.frame_stride, 1.0)

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")

        writer = cv2.VideoWriter(
            str(output_path),
            fourcc,
            output_fps,
            (width, height),
        )

        if not writer.isOpened():
            cap.release()
            raise RuntimeError("Unable to create output video.")

        frame_index = 0
        processed_frames = 0

        try:
            while True:

                success, frame = cap.read()

                if not success:
                    break

                frame_index += 1

                # Process frames according to frame stride
                if (frame_index - 1) % self.frame_stride != 0:
                    continue

                frame = cv2.resize(frame, (width, height))

                # 1. Person detection and tracking
                result = self.detector.track_frame(frame)

                people = self.tracker.extract_people(result)

                timestamp_seconds = (frame_index - 1) / original_fps

                # 2. Crowd analytics
                self.analytics.update(
                    people=people,
                    frame_number=frame_index,
                    timestamp_seconds=timestamp_seconds,
                )

                # 3. General safety monitoring
                new_alerts = self.safety_monitor.update(
                    people=people,
                    frame_number=frame_index,
                    timestamp_seconds=timestamp_seconds,
                )

                for alert in new_alerts:
                    print(
                        f"\n[{alert['severity'].upper()} ALERT] "
                        f"{alert['type']}: {alert['message']}"
                    )

                # 4. Zone-based monitoring
                zone_snapshot, zone_alerts = self.zone_monitor.update(
                    people=people,
                    frame_width=width,
                    frame_height=height,
                    timestamp_seconds=timestamp_seconds,
                    frame_number=frame_index,
                )

                for alert in zone_alerts:
                    print(
                        f"\n[ZONE {alert['severity'].upper()}] "
                        f"{alert['zone']}: {alert['message']}"
                    )

                # 5. Draw detection boxes and zone overlays
                annotated_frame = result.plot()

                annotated_frame = self.zone_monitor.draw_zones(
                    annotated_frame,
                    zone_snapshot,
                )

                writer.write(annotated_frame)

                processed_frames += 1

                # 6. Update processing progress
                if progress_callback:

                    progress = (
                        min(
                            99,
                            int((frame_index / total_frames) * 100)
                        )
                        if total_frames > 0
                        else 0
                    )

                    progress_callback({
                        "processed_frames": processed_frames,
                        "total_frames": total_frames,
                        "progress": progress,
                    })

                # Display processing information
                if processed_frames % 25 == 0:
                    print(
                        f"Processed frames: {processed_frames} | "
                        f"People: {len(people)} | "
                        f"General alerts: "
                        f"{len(self.safety_monitor.alerts)} | "
                        f"Zone alerts: "
                        f"{len(self.zone_monitor.alerts)}"
                    )

        finally:
            cap.release()
            writer.release()

        if processed_frames == 0:
            raise ValueError("No video frames were processed.")

        # 7. Generate analytics report
        analytics_report = self.analytics.generate_report(
            processed_frames=processed_frames
        )

        safety_report = self.safety_monitor.generate_report()

        zone_report = self.zone_monitor.generate_report()

        combined_report = {
            "project": "SAFEFLOW.AI",
            "video": input_path.name,
            "analytics": analytics_report,
            "safety_monitoring": safety_report,
            "zone_monitoring": zone_report,
        }

        # 8. Save combined analytics report
        with open(report_path, "w", encoding="utf-8") as file:
            json.dump(combined_report, file, indent=4)

        # 9. Mark processing as 100% completed
        if progress_callback:
            progress_callback({
                "processed_frames": processed_frames,
                "total_frames": total_frames,
                "progress": 100,
            })

        # 10. Return processing summary
        return {
            "status": "completed",
            **analytics_report["summary"],
            "total_alerts": safety_report["total_alerts"],
            "high_severity_alerts": (
                safety_report["high_severity_alerts"]
            ),
            "warning_alerts": safety_report["warning_alerts"],
            "total_zone_alerts": zone_report["total_zone_alerts"],
            "output_video": str(output_path),
            "analytics_report": str(report_path),
        }
