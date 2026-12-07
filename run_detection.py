
from pathlib import Path

from app.ai.video_processor import VideoProcessor


BASE_DIR = Path(__file__).resolve().parent

input_video = BASE_DIR / "data" / "videos" / "sample.mp4"
output_video = BASE_DIR / "data" / "processed" / "sample_detected.mp4"


def main():
    if not input_video.exists():
        print("ERROR: sample.mp4 was not found.")
        print(f"Place your test video here: {input_video}")
        return

    print("Starting SAFEFLOW.AI person detection...")
    print("Device: CPU")
    print("Input:", input_video)

    processor = VideoProcessor(frame_stride=2)

    try:
        result = processor.process_video(
            input_path=input_video,
            output_path=output_video,
        )

        print("\nDETECTION COMPLETED")
        print("-------------------")

        for key, value in result.items():
            print(f"{key}: {value}")

        print("\nOutput video:", output_video)

    except Exception as error:
        print("\nDetection failed:", str(error))


if __name__ == "__main__":
    main()
