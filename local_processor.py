import os
import json
import uuid
import argparse
import logging
import time
import google.generativeai as genai
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Configure the API key
try:
    genai.configure(api_key=os.environ["GEMINI_API_KEY"]) 
except KeyError:
    raise Exception("GEMINI_API_KEY not found in environment variables. Please set it in your .env file.")

DATA_DIR = "video_data"

def process_local_video(video_path: str):
    """
    Processes a local video file, analyzes it for topics, generates quizzes,
    and stores the results locally.
    """
    if not os.path.exists(video_path):
        logger.error(f"Video file not found at {video_path}")
        return

    os.makedirs(DATA_DIR, exist_ok=True)

    job_id = str(uuid.uuid4())
    
    logger.info(f"Processing video: {video_path}")
    
    try:
        # Upload the file
        logger.info(f"Uploading file to Gemini: {video_path}...")
        video_file = genai.upload_file(path=video_path)
        logger.info(f"File uploaded to Gemini: {video_file.name}. Waiting for it to become ACTIVE...")
        
        # Wait for file to be in ACTIVE state - using the exact approach from test.py
        while video_file.state.name == "PROCESSING":
            logger.info(f"⏳ Waiting for video processing...")
            time.sleep(10)  # Check the status every 10 seconds
            video_file = genai.get_file(name=video_file.name)

        if video_file.state.name == "FAILED":
            raise ValueError("Video processing failed.")
            
        logger.info(f"✅ Video is now ACTIVE and ready for use.")

        # This prompt is for topic-wise transcription with timestamps
        prompt = """
        You are an expert video analyst and transcriber. Your task is to analyze the 
        provided video and do the following: 
        
        IMPORTANT INSTRUCTIONS:
        1. Divide the content into EXACTLY 2 TOPICS ONLY.
        2. Divide the video where a quiz would be a good time to do so around at half the time of the whole video length.
        3. For longer videos (20-30 minutes), use at most 3 topics total.
        4. Choose natural transition point where a quiz would make sense.
        5. For each topic, provide a short, descriptive title.
        6. For each topic, provide the COMPLETE and ACCURATE transcription of the speech
           that occurs only within that topic's timeframe.
        7. Provide the start and end timestamps (in MM:SS format) for each topic.
        
        The final output MUST be a valid JSON array of objects WITHOUT any markdown formatting.
        DO NOT wrap the JSON in ```json or ``` tags. Return ONLY the raw JSON array.
        
        Each object in the array should strictly follow this schema: 
        { 
            "topic_id": "topic_01", 
            "title": "A short, descriptive title", 
            "transcription": "The full transcription for this segment...", 
            "start_time": "MM:SS", 
            "end_time": "MM:SS" 
        } 
        
        Ensure the 'topic_id' is sequential (topic_01, topic_02, etc.).
        """

        # Use the Flash model for speed
        model = genai.GenerativeModel(model_name="gemini-1.5-flash-latest")
        
        logger.info("Sending request to Gemini for transcription...")
        response = model.generate_content([prompt, video_file])
        

        # Log token usage
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            total_tokens = response.usage_metadata.total_token_count
            logger.info(f"📊 Total tokens used for video transcription: {total_tokens}")
        else:
            logger.warning("⚠️ Token usage information not available in the response.")
        
        # Clean up the uploaded file
        genai.delete_file(name=video_file.name)
        logger.info("Gemini transcription complete. Deleted uploaded file.")

        # Parse the JSON response - expecting an array of topic objects
        response_text = response.text.strip()
        
        # Remove any markdown code block formatting if present
        if response_text.startswith('```json'):
            response_text = response_text[7:]
        if response_text.endswith('```'):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        try:
            # Try to parse as JSON array
            transcription_data = json.loads(response_text)
            if not isinstance(transcription_data, list):
                logger.warning("Response is not a JSON array as expected. Using raw text.")
                transcription = response_text
            else:
                # Convert back to a properly formatted JSON string
                transcription = json.dumps(transcription_data, indent=2)
                logger.info(f"Successfully parsed response as JSON array with {len(transcription_data)} topics")
        except json.JSONDecodeError as e:
            # If not valid JSON, just use the raw text
            logger.warning(f"Could not parse response as JSON: {e}. Using raw text.")
            logger.warning(f"First 100 characters: {response_text[:100]}")
            transcription = response_text
        
        # Save transcription to a .txt file
        transcription_file = os.path.join(DATA_DIR, f"{job_id}.txt")
        with open(transcription_file, 'w', encoding='utf-8') as f:
            f.write(transcription)
        logger.info(f"Transcription saved to {transcription_file}")

        logger.info(f"\nProcessing complete for job ID: {job_id}")
        logger.info(f"Full transcription saved to: {transcription_file}")
        
        return job_id

    except Exception as e:
        logger.exception(f"An error occurred during video processing: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process a local video file for topics and quiz generation.")
    parser.add_argument("video_path", type=str, help="The path to the local video file.")
    args = parser.parse_args()
    
    process_local_video(args.video_path)