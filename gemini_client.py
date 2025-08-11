import google.generativeai as genai
import os
import json
import time
import logging
import google.generativeai as genai
from dotenv import load_dotenv
from models import QuizQuestion

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# Load environment variables from .env file
load_dotenv()

# Configure the API key from environment variables
try:
    genai.configure(api_key=os.environ["GEMINI_API_KEY"]) 
except KeyError:
    raise Exception("GEMINI_API_KEY not found in environment variables. Please set it in your .env file.")

# Use the lighter Flash model as requested for speed and free-tier friendliness
generation_config = genai.GenerationConfig(
    response_mime_type="application/json", # Force Gemini to output JSON
)
model = genai.GenerativeModel(
    "gemini-1.5-flash-latest",
    generation_config=generation_config
)

def analyze_video_for_topics(video_file_path: str) -> str:
    """
    Analyzes a video to get its full transcription.

    Args:
        video_file_path: The local path to the video file.

    Returns:
        The full transcription of the video as a string.
    """
    logger.info(f"Uploading file to Gemini: {video_file_path}...")
    video_file = genai.upload_file(path=video_file_path)
    logger.info(f"File uploaded to Gemini: {video_file.name}. Waiting for it to become ACTIVE...")
    
    # Wait for file to be in ACTIVE state
    while True:
        file_status = genai.get_file(name=video_file.name)
        if file_status.state == "ACTIVE":
            logger.info(f"File {file_status.name} is now ACTIVE.")
            break
        logger.info(f"File {file_status.name} is in state: {file_status.state}. Waiting...")
        time.sleep(5) # Increased sleep to 5 seconds for less verbose logging during polling

    # This prompt is crucial. It instructs the model to act as an expert
    # and return a structured JSON that matches our Pydantic model.
    prompt = """
    You are an expert video transcriber. Your task is to analyze the
    provided video and provide the COMPLETE and ACCURATE transcription of the speech.

    The final output MUST be a valid JSON object with a single key "transcription" and its value being the full transcription.
    {
        "transcription": "The full transcription of the video..."
    }
    """

    logger.info("Sending request to Gemini for full transcription...")
    response = model.generate_content([prompt, video_file])
    
    # Clean up the uploaded file
    genai.delete_file(name=video_file.name)
    logger.info("Gemini transcription complete. Deleted uploaded file.")

    # Parse the JSON response text into a dictionary
    response_data = json.loads(response.text)
    
    # Return the full transcription string
    return response_data.get("transcription", "")


def generate_quiz_from_text(context: str, title: str) -> list:
    """
    Generates a 5-question MC quiz from a given text context.

    Args:
        context: The text (transcription) to generate the quiz from.
        title: The title for the quiz (e.g., "Full Video Content").

    Returns:
        A list of QuizQuestion objects.
    """
    quiz_model = genai.GenerativeModel("gemini-1.5-flash-latest")
    
    prompt = f"""
    You are a helpful assistant who creates educational quizzes. Based ONLY on the
    following text from the video titled '{title}', create a multiple-choice
    quiz with exactly 5 questions.

    For each question, provide 4 options (A, B, C, D) and clearly indicate the correct answer.

    The output MUST be a valid JSON array of objects. Each object in the
    array should strictly follow this schema:
    {{
        "question": "The question text",
        "options": ["Option A", "Option B", "Option C", "Option D"],
        "answer": "The correct answer (e.g., 'Option A')"
    }}

    Do not use any information outside of the provided text context.

    Here is the text:
    ---
    {context}
    ---
    """

    logger.info(f"Sending request to Gemini for quiz generation on: {title}")
    response = quiz_model.generate_content(prompt)
    logger.info("Quiz generation complete.")

    try:
        quiz_data = json.loads(response.text)
        # Validate the data using our Pydantic model
        validated_quiz = [QuizQuestion(**q) for q in quiz_data]
        return validated_quiz
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse quiz JSON from Gemini: {e}. Raw response: {response.text}")
        raise
    except Exception as e:
        logger.exception(f"An error occurred during quiz data validation: {e}")
        raise
