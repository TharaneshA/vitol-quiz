import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

import uuid
import json
import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

# Import our custom modules
import gemini_client
from models import Quiz, QuizQuestion

app = FastAPI(
    title="Vitol - Video Quiz Generator",
    description="API for processing videos to generate topic-based quizzes.",
    version="1.0.0"
)

# Define the directory to store our JSON data "database"
DATA_DIR = "video_data"
# Define a temporary directory for video uploads
TEMP_UPLOAD_DIR = "temp_uploads"
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(TEMP_UPLOAD_DIR, exist_ok=True)


@app.post("/process-video/", status_code=200)
async def process_video(file: UploadFile = File(...)):
    """
    Accepts a video upload, processes it to get a full transcription,
    and saves the result.

    NOTE: This is a synchronous, long-running endpoint. It will block until
    processing is complete.
    """
    job_id = str(uuid.uuid4())
    temp_file_path = os.path.join(TEMP_UPLOAD_DIR, f"{job_id}_{file.filename}")
    output_json_path = os.path.join(DATA_DIR, f"{job_id}_transcription.json")
    
    # 1. Save the uploaded video temporarily to disk
    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        file.file.close()

    # 2. Call the Gemini client to analyze the video
    try:
        print(f"Starting video transcription for {file.filename}...")
        full_transcription = gemini_client.analyze_video_for_topics(temp_file_path)
        print(f"Transcription complete.")

        # 3. Save the full transcription to a JSON file
        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump({"full_transcription": full_transcription}, f, ensure_ascii=False, indent=4)
        print(f"Full transcription saved to {output_json_path}")

        return JSONResponse(content={"job_id": job_id, "message": "Video processed and transcription saved.", "transcription_file": output_json_path})

    except Exception as e:
        print(f"Error during video processing: {e}")
        raise HTTPException(status_code=500, detail=f"Video processing failed: {e}")
    finally:
        # Clean up the temporary video file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            print(f"Cleaned up temporary file: {temp_file_path}")


@app.post("/generate-quiz/{job_id}", response_model=Quiz)
async def generate_quiz(job_id: str):
    """
    Generates a multiple-choice quiz for a given job ID's transcription.
    """
    transcription_file_path = os.path.join(DATA_DIR, f"{job_id}_transcription.json")
    if not os.path.exists(transcription_file_path):
        raise HTTPException(status_code=404, detail="Transcription not found for this job ID.")

    try:
        with open(transcription_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            full_transcription = data.get("full_transcription")

        if not full_transcription:
            raise HTTPException(status_code=404, detail="'full_transcription' not found in the transcription file.")

        quiz_result = gemini_client.generate_quiz_from_text(full_transcription, "Full Video Content")
        # Assuming quiz_result contains the JSON for the quiz directly
        return Quiz(title="Quiz for " + job_id, questions=quiz_result)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Error decoding JSON from transcription file or quiz result: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Quiz generation failed: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)