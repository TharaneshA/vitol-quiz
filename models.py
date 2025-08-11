from typing import List
from pydantic import BaseModel, Field

# --- Models for Video Processing ---

class Topic(BaseModel):
    """Data model for a single topic segment from the video."""
    topic_id: str = Field(..., description="A unique identifier for the topic, e.g., 'topic_01'.")
    title: str = Field(..., description="A concise title for the topic.")
    transcription: str = Field(..., description="The full transcription for this specific topic segment.")
    start_time: str = Field(..., description="The start timestamp in MM:SS format.")
    end_time: str = Field(..., description="The end timestamp in MM:SS format.")

class VideoProcessResponse(BaseModel):
    """Response model after a video has been successfully processed."""
    job_id: str = Field(..., description="The unique ID for the processing job.")
    topics: List[Topic] = Field(..., description="A list of topics identified in the video.")

# --- Models for Quiz Generation ---

class QuizQuestion(BaseModel):
    """Data model for a single quiz question."""
    question: str
    options: List[str]
    answer: str

class QuizGenerationResponse(BaseModel):
    """Response model for a generated quiz."""
    topic_title: str
    quiz: List[QuizQuestion]