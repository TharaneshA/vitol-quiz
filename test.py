import google.generativeai as genai
import os
import time
from dotenv import load_dotenv

# --- 1. SETUP ---
# This part loads your secret API key from the .env file.
print("Loading environment variables...")
load_dotenv()

# Configure the Gemini API with your key
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    # This error will tell you if the .env file is missing or misconfigured.
    raise ValueError("GEMINI_API_KEY not found. Please create a .env file and add your key.")
genai.configure(api_key=api_key)


# --- 2. THE MAIN FUNCTION ---
def generate_quiz_from_video(video_file_path):
    """
    Uploads a local video file, processes it, and generates a quiz.

    Args:
        video_file_path (str): The full path to the local video file.
    """
    try:
        # --- UPLOAD THE FILE ---
        print(f"Uploading file: {video_file_path}...")
        video_file = genai.upload_file(path=video_file_path)
        print(f"Completed upload. File name: {video_file.name}")

        # --- WAIT FOR PROCESSING ---
        # We must wait for the video to be processed before we can use it.
        while video_file.state.name == "PROCESSING":
            print("⏳ Waiting for video processing...")
            time.sleep(10)  # Check the status every 10 seconds
            video_file = genai.get_file(name=video_file.name)

        if video_file.state.name == "FAILED":
            raise ValueError("Video processing failed.")
        
        print(f"✅ Video is ready for use!")

        # --- GENERATE THE QUIZ ---
        # This prompt tells the AI exactly what we want.
        prompt = """
        Analyze this video in detail.
        Your task is to generate a multiple-choice quiz with exactly 5 questions
        that cover the key concepts explained in the video.

        For each of the 5 questions, you must provide:
        1. The question.
        2. Four possible answers labeled A, B, C, and D.
        3. The letter of the correct answer.
        4. The approximate start timestamp (in MM:SS format) where the answer can be found.
        """

        # --- MODEL CHANGE IS HERE ---
        # Switched to 1.5 Flash. It's faster and better for the free tier limits.
        model = genai.GenerativeModel(model_name="gemini-1.5-flash-latest")

        print("\n🧠 Generating quiz... This may take a moment.")
        response = model.generate_content([prompt, video_file])

        print("\n🎉 --- QUIZ GENERATED --- 🎉")
        print(response.text)

        # --- CLEANUP ---
        # It's good practice to delete the file from the server after you're done.
        print(f"\n🗑️ Deleting uploaded file reference: {video_file.name}")
        genai.delete_file(name=video_file.name)

    except FileNotFoundError:
        print(f"\nERROR: File not found at the specified path: {video_file_path}")
        print("Please make sure the file path is correct and the file exists.")
    except Exception as e:
        # This will catch other potential errors, like API issues.
        print(f"\nAn error occurred: {e}")


# --- 3. RUN THE SCRIPT ---
if __name__ == "__main__":
    # Your specific file path is placed here using a raw string (the r prefix).
    my_video_path = r"C:\project\vitol\videos\youtube_VITOL.mp4"
    generate_quiz_from_video(video_file_path=my_video_path)