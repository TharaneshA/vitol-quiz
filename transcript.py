import json
from pathlib import Path

import ffmpeg
import whisper


def get_video_duration(file_path: Path) -> float:
    """Return duration of a media file in seconds using ffmpeg-python."""
    probe = ffmpeg.probe(str(file_path))
    return float(probe["format"]["duration"])


videos_dir = Path("videos")
output_dir = Path("transcriptions")
output_dir.mkdir(parents=True, exist_ok=True)

model = whisper.load_model("large", device="cuda")

for video_file in videos_dir.glob("*.mp4"):
    print(f"Processing: {video_file.name}")
    duration = get_video_duration(video_file)

    result = model.transcribe(str(video_file), verbose=False)

    json_data = {
        "language": result.get("language", None),
        "duration": duration,
        "segments": [
            {"start": seg["start"], "end": seg["end"], "text": seg["text"].strip()}
            for seg in result["segments"]
        ],
    }

    json_path = output_dir / f"{video_file.stem}.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)

    print(f"Transcription saved to {json_path}")
