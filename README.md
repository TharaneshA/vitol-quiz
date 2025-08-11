# VITOL - Video to Quiz Learning Platform
utomates the process of transcribing educational videos, intelligently identifying key topics, and generating dynamic, context-aware quizzes. This ensures that learners can engage with video material more effectively, reinforcing their understanding through timely and relevant assessments. Our goal is to enhance the learning journey by making video content more interactive and knowledge retention more efficient.

## Features
- **Video Transcription**: Uploads local video files to Gemini for accurate, topic-wise transcription with timestamps.
- **Quiz Generation**: Creates 5-question multiple-choice quizzes for each identified topic, designed to be natural and integrated into a learning flow.
- **Token Usage Logging**: Logs the token usage for both video transcription and quiz generation processes.

## Setup

### Prerequisites
- Python 3.8+
- Google Gemini API Key

### Installation
1. Clone the repository:
   ```bash
   git clone <repository_url>
   cd vitol
   ```
2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate  # On Windows
   source venv/bin/activate  # On macOS/Linux
   ```
3. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up your Gemini API Key:
   Create a `.env` file in the root directory of the project and add your Gemini API key:
   ```
   GEMINI_API_KEY='YOUR_GEMINI_API_KEY'
   ```

## Usage

### 1. Process a Local Video
To transcribe a video and generate topic-wise data:

```bash
python local_processor.py <path_to_your_video_file>
```
Example:
```bash
python local_processor.py .\videos\youtube_VITOL.mp4
```
This will upload the video, process it, and save the transcription data (including topic details and timestamps) to a `.txt` file in the `video_data/` directory. The output will include a `job_id` which you will use for quiz generation.

### 2. Generate Quizzes
Once the video is processed and transcription data is generated, you can generate quizzes using the `job_id`:

```bash
python quiz_generator.py <job_id>
```
Example (replace `<job_id>` with the actual ID from `local_processor.py` output):
```bash
python quiz_generator.py 71bf7e57-4c3f-41fb-b5a0-67d60cbd008c
```
This will generate quizzes for each topic identified in the transcription and save them in the `video_data/quizzes/` directory. An `_all_quizzes.json` file will also be created, containing all generated quizzes with their respective timestamps.