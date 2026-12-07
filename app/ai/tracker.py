
class PersonTracker:
    """
    Extracts person tracking information from YOLO results.
    """

    @staticmethod
    def extract_people(result):
        people = []

        if result.boxes is None:
            return people

        boxes = result.boxes

        for index in range(len(boxes)):
            coordinates = boxes.xyxy[index].cpu().tolist()
            confidence = float(boxes.conf[index].cpu())

            track_id = None

            if boxes.id is not None:
                track_id = int(boxes.id[index].cpu())

            people.append({
                "track_id": track_id,
                "confidence": round(confidence, 3),
                "bounding_box": [
                    round(value, 2) for value in coordinates
                ],
            })

        return people
