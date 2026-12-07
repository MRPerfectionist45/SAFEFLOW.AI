
from ultralytics import YOLO


class PersonDetector:
    """
    Detects people in video frames using a pretrained YOLO model.
    ByteTrack is used by the tracking interface.
    """

    def __init__(
        self,
        model_path: str = "yolo11n.pt",
        confidence: float = 0.35,
        device: str = "cpu",
    ):
        self.model = YOLO(model_path)
        self.confidence = confidence
        self.device = device

    def track_frame(self, frame):
        """
        Detect and track people in one frame.
        COCO class 0 represents a person.
        """

        results = self.model.track(
            source=frame,
            persist=True,
            tracker="bytetrack.yaml",
            classes=[0],
            conf=self.confidence,
            imgsz=640,
            device=self.device,
            verbose=False,
        )

        return results[0]
