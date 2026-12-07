
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.ai.video_processor import VideoProcessor


router = APIRouter(
    prefix="/api/v1/processing",
    tags=["Video Processing"],
)

PROJECT_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = PROJECT_DIR / "data" / "videos" / "uploads"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

jobs = {}
job_lock = Lock()
processing_active = False


def current_time():
    return datetime.now(timezone.utc).isoformat()


def run_processing_job(job_id: str, input_path: str, output_path: str):
    global processing_active

    with job_lock:
        jobs[job_id]["status"] = "processing"
        jobs[job_id]["started_at"] = current_time()

    try:
        def update_progress(progress_data):
            with job_lock:
                jobs[job_id].update(progress_data)

        processor = VideoProcessor(frame_stride=2)

        result = processor.process_video(
            input_path=input_path,
            output_path=output_path,
            progress_callback=update_progress,
        )

        with job_lock:
            jobs[job_id].update({
                "status": "completed",
                "progress": 100,
                "result": result,
                "video_url": f"/api/v1/processing/jobs/{job_id}/video",
                "completed_at": current_time(),
            })

    except Exception as error:
        with job_lock:
            jobs[job_id].update({
                "status": "failed",
                "error": str(error),
                "completed_at": current_time(),
            })

    finally:
        with job_lock:
            processing_active = False


@router.post("/upload")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    global processing_active

    filename = Path(file.filename or "").name

    if not filename.lower().endswith(".mp4"):
        raise HTTPException(
            status_code=400,
            detail="Only MP4 video files are supported.",
        )

    with job_lock:
        if processing_active:
            raise HTTPException(
                status_code=409,
                detail="Another video is currently being processed.",
            )
        processing_active = True

    job_id = str(uuid4())

    input_path = UPLOAD_DIR / f"{job_id}.mp4"
    output_path = PROCESSED_DIR / f"{job_id}_detected.mp4"

    try:
        total_size = 0
        max_size = 500 * 1024 * 1024

        with open(input_path, "wb") as destination:
            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > max_size:
                    raise HTTPException(
                        status_code=413,
                        detail="Video exceeds the 500 MB upload limit.",
                    )

                destination.write(chunk)

    except Exception:
        input_path.unlink(missing_ok=True)

        with job_lock:
            processing_active = False

        raise

    finally:
        await file.close()

    with job_lock:
        jobs[job_id] = {
            "job_id": job_id,
            "filename": filename,
            "status": "queued",
            "progress": 0,
            "processed_frames": 0,
            "total_frames": 0,
            "created_at": current_time(),
        }

    background_tasks.add_task(
        run_processing_job,
        job_id,
        str(input_path),
        str(output_path),
    )

    return {
        "message": "Video uploaded successfully.",
        "job": jobs[job_id],
    }


@router.get("/jobs/{job_id}")
def get_processing_status(job_id: str):
    with job_lock:
        job = jobs.get(job_id)

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Processing job not found.",
            )

        return dict(job)


@router.get("/jobs/{job_id}/video")
def get_processed_video(job_id: str):
    with job_lock:
        job = jobs.get(job_id)

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Processing job not found.",
            )

        if job.get("status") != "completed":
            raise HTTPException(
                status_code=409,
                detail="Processed video is not ready yet.",
            )

    video_path = PROCESSED_DIR / f"{job_id}_detected.mp4"

    if not video_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Processed video file not found.",
        )

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=f"{job_id}_detected.mp4",
    )
