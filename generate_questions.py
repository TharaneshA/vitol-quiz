import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.5-flash"
SEGMENTED_DIR = Path("segmented_outputs")
OUTPUT_DIR = Path("mcq_outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

N_QUESTIONS = 10
CURRENT_RATIO = 0.6
CUMULATIVE_RATIO = 0.4


def distribute_counts(total, cur_ratio):
    n_current = int(round(total * cur_ratio))
    n_cumulative = total - n_current
    return n_current, n_cumulative


def accumulate_previous(segments, idx, max_chars=4000):
    text_parts = []
    total_chars = 0
    for seg in reversed(segments[:idx]):
        t = seg.get("combined_text", "").strip()
        if total_chars + len(t) > max_chars:
            break
        text_parts.append(t)
        total_chars += len(t) + 1
    return " ".join(reversed(text_parts))


def build_prompt(current_seg, cumulative_text, n_total, n_current, n_cumulative):
    start = current_seg.get("start_time", 0.0)
    end = current_seg.get("end_time", 0.0)
    return f"""
You are an expert item writer. Create multiple-choice questions (MCQs) from lecture transcripts.

Constraints:
- Total MCQs: {n_total}
- Exactly {n_current} MCQs must be sourced ONLY from the CURRENT SEGMENT text.
- Exactly {n_cumulative} MCQs must be sourced from the CUMULATIVE CONTEXT (previous segments) and may integrate the current segment when helpful.
- Prefer factual/definition/recall questions. Use completion-style and numericals if appropriate.
- Avoid ambiguity. Each question must be answerable from the provided text.
- Provide 4 options per question: one correct, three plausible distractors.
- Do not invent facts that contradict the text. Conceptual inference is allowed if clearly supported by context.

Return ONLY a JSON array with this exact schema:
[
  {{
    "source": "current" | "cumulative",
    "start_time": float,
    "end_time": float,
    "question": string,
    "options": [string, string, string, string],
    "correct_option": 0 | 1 | 2 | 3
  }}
]

Where:
- "start_time" and "end_time" MUST be the CURRENT SEGMENT timestamps: start_time={start}, end_time={end}.
- "correct_option" is the index of the correct answer in "options".
- No explanations or extra fields.

CURRENT SEGMENT:
{json.dumps(current_seg, ensure_ascii=False, indent=2)}

CUMULATIVE CONTEXT:
{cumulative_text}
"""


def extract_json(text):
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON array found")
    return json.loads(match.group(0))


def main():
    if not API_KEY:
        raise EnvironmentError("Missing GEMINI_API_KEY in .env")
    client = genai.Client(
        api_key=API_KEY, http_options=types.HttpOptions(api_version="v1alpha")
    )

    for file in SEGMENTED_DIR.glob("*.json"):
        with file.open("r", encoding="utf-8") as f:
            segments = json.load(f)
        if not segments:
            continue

        n_current, n_cumulative = distribute_counts(N_QUESTIONS, CURRENT_RATIO)
        all_items = []
        total_segments = len(segments)

        print(f"\nProcessing file: {file.name} ({total_segments} segments)")

        for i, seg in enumerate(segments, start=1):
            progress_pct = (i / total_segments) * 100
            print(f"  Segment {i}/{total_segments} ({progress_pct:.1f}%)...")

            cumulative_text = accumulate_previous(segments, i - 1)
            prompt = build_prompt(
                seg, cumulative_text, N_QUESTIONS, n_current, n_cumulative
            )

            resp = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    thinking_config=types.ThinkingConfig(thinking_budget=0)
                ),
            )

            try:
                mcqs = extract_json(resp.text)
            except Exception as e:
                print(f"    Failed on segment {i}: {e}")
                continue

            all_items.append(
                {
                    "start_time": seg.get("start_time", 0.0),
                    "end_time": seg.get("end_time", 0.0),
                    "mcqs": mcqs,
                }
            )

        out_path = OUTPUT_DIR / f"{file.stem}_mcqs.json"
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(all_items, f, ensure_ascii=False, indent=2)
        print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
