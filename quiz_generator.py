import argparse
import json
import os
import time
import re
import google.generativeai as genai
from dotenv import load_dotenv

VIDEO_DATA_DIR = "video_data"
QUIZ_DIR = os.path.join(VIDEO_DATA_DIR, "quizzes")

# Load environment variables
load_dotenv()

# Configure the API key
try:
    genai.configure(api_key=os.environ["GEMINI_API_KEY"]) 
except KeyError:
    raise Exception("GEMINI_API_KEY not found in environment variables. Please set it in your .env file.")

def generate_quiz(transcription, topic_title):
    """
    Generates a quiz for a specific topic using Gemini API.
    """

    prompt = f"""
    You are creating interactive quizzes for a learning platform that appear during video lessons.
    Based ONLY on the content about '{topic_title}', create a multiple-choice quiz with exactly 5 questions.

    For each question:
    - Phrase questions naturally as if you're directly asking the student
    - Provide 4 options (A, B, C, D) 
    - Clearly indicate the correct answer
    - DO NOT use phrases like "according to the text" or "as described in the video"
    - Make questions feel like a natural part of the learning experience
    - Focus on testing understanding of key concepts

    Output the quiz in a JSON array format, where each element is a question object with the following keys:
    - "question": The question text.
    - "options": An array of strings for the options (e.g., ["A) Option A", "B) Option B", "C) Option C", "D) Option D"]).
    - "correct_answer": The letter of the correct option (e.g., "C").

    *EXAMPLE FORMAT TO FOLLOW* :
    ```json
    [
      {{
        "question": "What is the best example of a material aspect of culture?",
        "options": [
          "A) The belief in reincarnation",
          "B) A traditional folk song",
          "C) A family's collection of antique furniture",
          "D) The moral code of a society"
        ],
        "correct_answer": "C"
      }}
    ]
    ```

    Create questions that feel like they're integrated into the learning flow, not referencing external material.

    Here is the content to base your questions on:
    ---
    {transcription}
    ---
    """
    
    # Use the Flash model for speed
    model = genai.GenerativeModel(model_name="gemini-2.5-flash-lite")
    
    print("🧠 Generating quiz... This may take a moment.")
    response = model.generate_content(prompt)
    
    # Log token usage
    if hasattr(response, 'usage_metadata') and response.usage_metadata:
        total_tokens = response.usage_metadata.total_token_count
        print(f"📊 Total tokens used for quiz generation: {total_tokens}")
    else:
        print("⚠️ Warning: Token usage information not available in the quiz generation response.")
    
    print("✅ Quiz generation complete.")
    
    quiz_json_str = response.text
    # Remove markdown code block formatting if present
    if quiz_json_str.startswith('```json'):
        quiz_json_str = quiz_json_str[7:]
    if quiz_json_str.endswith('```'):
        quiz_json_str = quiz_json_str[:-3]
    quiz_json_str = quiz_json_str.strip()

    try:
        # Use regex to find the first JSON array in the string
        match = re.search(r'\[[\s\S]*\]', quiz_json_str)
        if match:
            json_content = match.group(0)
            quiz_data = json.loads(json_content)
            # Ensure it's a list of questions
            if not isinstance(quiz_data, list):
                print("Warning: Expected a JSON array of questions, but got a different type.")
                return None
        else:
            print("Error: No JSON array found in the response.")
            print(f"Raw response text: {quiz_json_str[:500]}...")
            return None
        return quiz_data
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from Gemini API: {e}")
        print(f"Raw response text: {quiz_json_str[:500]}...") # Print first 500 chars for debugging
        return None



def main():
    parser = argparse.ArgumentParser(description="Generate quizzes for each topic in a transcription file.")
    parser.add_argument("job_id", type=str, help="Job ID of the processed video (used to locate transcription file).")
    args = parser.parse_args()

    job_id = args.job_id
    transcription_file_path = os.path.join(VIDEO_DATA_DIR, f"{job_id}.txt")

    if not os.path.exists(transcription_file_path):
        print(f"Error: Transcription file not found at {transcription_file_path}")
        return

    try:
        with open(transcription_file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        if not content:
            print(f"Error: Transcription is empty in {transcription_file_path}")
            return

        # Parse the JSON content
        try:
            # Remove any markdown code block formatting if present
            content = content.strip()
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            content = content.strip()
            
            # Parse the JSON
            topics = json.loads(content)
            if not isinstance(topics, list):
                print(f"Error: Expected a JSON array of topics, but got {type(topics)}")
                return
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}")
            print("First 100 characters of content:")
            print(content[:100] if content else "<empty>")
            return

        print(f"Found {len(topics)} topics in the transcription")
        os.makedirs(QUIZ_DIR, exist_ok=True)
        
        # Create a file to store all quizzes with timestamps
        all_quizzes_file_path = os.path.join(QUIZ_DIR, f"{job_id}_all_quizzes.json")
        all_quizzes = []

        # Generate a quiz for each topic
        for topic in topics:
            topic_id = topic.get("topic_id", "unknown")
            title = topic.get("title", "Untitled Topic")
            transcription = topic.get("transcription", "")
            start_time = topic.get("start_time", "00:00")
            end_time = topic.get("end_time", "00:00")
            
            if not transcription:
                print(f"Skipping topic {topic_id}: {title} - No transcription available")
                continue
                
            print(f"\nGenerating quiz for topic {topic_id}: {title} ({start_time} - {end_time})")
            quiz_data = generate_quiz(transcription, title)
            if quiz_data is None:
                print(f"Skipping quiz for topic {topic_id} due to generation error.")
                continue
            
            # Save individual quiz (as text)
            topic_quiz_file_path = os.path.join(QUIZ_DIR, f"{job_id}_{topic_id}_quiz.txt")
            with open(topic_quiz_file_path, 'w', encoding='utf-8') as f:
                f.write(json.dumps(quiz_data, indent=2))
            
            # Add to the collection of all quizzes
            all_quizzes.append({
                "topic_id": topic_id,
                "title": title,
                "quiz": quiz_data,
                "start_time": start_time,
                "end_time": end_time
            })
            
            print(f"Quiz for topic {topic_id} saved to {topic_quiz_file_path}")
        
        # Save all quizzes with their timestamps
        with open(all_quizzes_file_path, 'w', encoding='utf-8') as f:
            json.dump(all_quizzes, f, indent=2)
            
        print(f"\n🎉 --- ALL QUIZZES GENERATED --- 🎉")
        print(f"All quizzes with timestamps saved to {all_quizzes_file_path}")
        print(f"Generated quizzes for {len(all_quizzes)} topics")
        
        # Print a summary of the topics and their timestamps
        print("\nSummary of topics:")
        for i, topic in enumerate(topics, 1):
            print(f"{i}. {topic.get('title')} ({topic.get('start_time')} - {topic.get('end_time')})")

    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
     main()