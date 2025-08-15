import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(api_version="v1alpha"),
)

TRANSCRIPTS_DIR = Path("transcriptions")
OUTPUT_DIR = Path("segmented_outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

for transcript_file in TRANSCRIPTS_DIR.glob("*.json"):
    with transcript_file.open("r", encoding="utf-8") as f:
        transcript_data = json.load(f)

    prompt = f"""
    You are an expert assistant that processes transcripts into structured JSON.
    Given a list of transcription segments, group them into logical topics.

    EXAMPLE INPUT:
    [
    {{"start": 0.0, "end": 4.5, "text": "Welcome..."}},
    {{"start": 4.5, "end": 9.2, "text": "Today..."}},
    {{"start": 9.2, "end": 15.0, "text": "Our first topic is ancient civilizations."}}
    ]

    EXAMPLE OUTPUT:
    [
    {{
        "start_time": 0.0,
        "topic_title": "Introduction",
        "combined_text": "Welcome... Today..."
    }}
    ]

    Now process the following transcription data.
    Respond ONLY with a valid JSON array and no explanation or extra text:

    {json.dumps(transcript_data.get("segments", []), ensure_ascii=False)}
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        ),
    )

    match = re.search(r"\[.*\]", response.text, re.DOTALL)
    if not match:
        continue
    output = json.loads(match.group(0))
    output_path = OUTPUT_DIR / f"{transcript_file.stem}_topics.json"
    with output_path.open("w", encoding="utf-8") as out_f:
        json.dump(output, out_f, ensure_ascii=False, indent=2)
