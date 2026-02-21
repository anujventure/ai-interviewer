# 🎙️ AI-Driven Automated Interviewer

An AI system that listens to a student presenting a project (via screen/slide content + speech) and conducts an **adaptive, real-time interview** based on the presentation content and student responses. At the end, it produces a **detailed evaluation scorecard** with per-criterion scoring and actionable feedback.

---

## 🎯 Challenge Objective

> Build an AI system that listens to a student presenting a project (screen share + speech) and conducts an adaptive interview based on content and responses.

---

## ✅ Feature Completion

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| Extract content from screens using OCR | ✅ Done | `analyze_screen()` — GPT-4o-mini Vision with `detail: high` |
| Transcribe student speech using STT | ✅ Done | `process_full_audio()` — Groq Whisper `whisper-large-v3` |
| Analyze UI, code snippets, slides, diagrams | ✅ Done | GPT-4o-mini multimodal analysis (images + text) |
| Generate context-aware questions | ✅ Done | `generate_question()` with full conversation history + slide text |
| Follow-up questions based on responses + screen | ✅ Done | Multi-turn context, references specific slide content |
| Score: Technical Depth (25 pts) | ✅ Done | Detailed per-criterion breakdown with evidence |
| Score: Clarity of Explanation (25 pts) | ✅ Done | Quotes from transcript as evidence |
| Score: Originality / Architecture (25 pts) | ✅ Done | Evaluates design decisions vs. tutorial copies |
| Score: Understanding of Implementation (25 pts) | ✅ Done | Assesses code understanding from follow-up answers |
| Detailed feedback report | ✅ Done | Strengths, weaknesses, actionable recommendations |
| Live demo capability | ✅ Done | Streamlit app with real-time processing |
| PPT/PDF upload support | ✅ Done | Direct text extraction (no OCR needed for PPTX) |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     STUDENT'S BROWSER                           │
│  ┌──────────────┐   ┌──────────────┐   ┌─────────────────────┐ │
│  │  Microphone   │   │  Slide Upload │   │  Screen (auto-cap)  │ │
│  │  (WebRTC)     │   │  (PPTX/PDF)  │   │  (MSS every 3s)     │ │
│  └──────┬───────┘   └──────┬───────┘   └──────────┬──────────┘ │
└─────────┼──────────────────┼──────────────────────┼────────────┘
          │                  │                      │
          ▼                  ▼                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                     STREAMLIT BACKEND (app.py)                   │
│                                                                  │
│  ┌──────────────┐   ┌──────────────────┐   ┌─────────────────┐  │
│  │ AudioProcessor│   │ SlideExtractor   │   │ VideoProcessor  │  │
│  │ (pydub)       │   │ (python-pptx,    │   │ (MSS, PIL)      │  │
│  │               │   │  PyMuPDF)        │   │                 │  │
│  └──────┬───────┘   └──────┬───────────┘   └──────┬──────────┘  │
│         │                  │                      │              │
│         ▼                  ▼                      ▼              │
│  ┌──────────────┐   ┌──────────────────────────────────────────┐ │
│  │  Groq API     │   │         Session State                    │ │
│  │  Whisper STT  │   │  (transcript, frames, extracted text)   │ │
│  └──────┬───────┘   └──────────────────┬───────────────────────┘ │
│         │                              │                         │
│         ▼                              ▼                         │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │                   AIInterviewer (ai_interviewer.py)           │ │
│  │                                                              │ │
│  │  ┌────────────────┐  ┌──────────────┐  ┌─────────────────┐ │ │
│  │  │ analyze_screen │  │ generate_    │  │ evaluate_       │ │ │
│  │  │ (OCR via       │  │ question     │  │ interview       │ │ │
│  │  │  GPT-4o-mini)  │  │ (follow-up   │  │ (detailed       │ │ │
│  │  │               │  │  w/ history)  │  │  scorecard)     │ │ │
│  │  └───────────────┘  └──────────────┘  └─────────────────┘ │ │
│  │         ↕                  ↕                  ↕             │ │
│  │                    OpenAI GPT-4o-mini API                   │ │
│  └──────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Frontend | Streamlit | Interactive web UI |
| Audio Capture | streamlit-webrtc + pydub | Browser microphone via WebRTC |
| Speech-to-Text | Groq API (whisper-large-v3) | Fast, accurate transcription |
| Screen Capture | MSS (python-mss) | Silent primary monitor capture |
| Slide Parsing | python-pptx, PyMuPDF | Direct text extraction from PPTX/PDF |
| AI Vision & Logic | OpenAI GPT-4o-mini | OCR, question generation, evaluation |
| Image Processing | Pillow | Frame conversion and resizing |

---

## 📁 Project Structure

```
AI-Interviewer/
├── app.py               # Main Streamlit application (UI + orchestration)
├── ai_interviewer.py     # AI logic: question gen, OCR, evaluation
├── audio_processor.py    # WebRTC audio → Groq Whisper STT
├── video_processor.py    # MSS screen capture + frame management
├── slide_extractor.py    # PPTX/PDF/image text extraction
├── requirements.txt      # Python dependencies
├── .env                  # API keys (GROQ_API_KEY, OPENAI_API_KEY)
└── README.md             # This file
```

---

## 🚀 How to Run Locally

### Prerequisites
- Python 3.10+
- Microphone access in your browser
- API keys for [Groq](https://console.groq.com/) and [OpenAI](https://platform.openai.com/)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd AI-Interviewer
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate   # macOS/Linux
   # or: venv\Scripts\activate  # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API keys** — Create a `.env` file:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```

5. **Run the app**
   ```bash
   streamlit run app.py
   ```

6. **Open in browser** → `http://localhost:8501`

---

## 📖 How to Use the App

### Step-by-Step

| Step | What to Do |
|------|-----------|
| 1️⃣ | **Upload your slides** — Go to "📎 Upload Slides" tab and upload your `.pptx`, `.pdf`, or slide images. Text is extracted automatically and shown for cross-checking. |
| 2️⃣ | **Click START** — Press the START button in the "🎤 Microphone Recording" section. Allow microphone when prompted. |
| 3️⃣ | **Present your project** — Explain what you built, the architecture, tech choices, etc. |
| 4️⃣ | **Click STOP** — The AI processes your speech + slides and asks a follow-up question. |
| 5️⃣ | **Answer the follow-up** — Click START again to respond. Each round builds on the conversation. |
| 6️⃣ | **End Interview** — Click "🏁 End Interview" to get your detailed evaluation scorecard. |

### Two Ways to Share Slides

- **📎 Upload (Recommended):** Upload `.pptx` for 100% accurate text extraction. No OCR variance.
- **🖥️ Screen Capture (Automatic):** Your screen is captured every 3 seconds while recording. Works if you have slides visible on your monitor.

---

##  How the AI Works

### 1. Presentation Understanding
- **Speech**: Groq Whisper transcribes your spoken audio into text
- **Slides (uploaded)**: `python-pptx` extracts text directly from PPTX XML; `PyMuPDF` extracts from PDF
- **Screen (captured)**: MSS captures your monitor → GPT-4o-mini Vision extracts visible text (OCR)

### 2. Dynamic Interviewing
The `generate_question()` method receives:
- **Full conversation history** (all previous Q&A rounds)
- **Your latest spoken response**
- **Screen captures** (up to 4 frames)
- **Extracted slide text**

This enables the AI to:
- **Build on prior discussion** — it won't repeat questions
- **Reference specific slide content** — e.g., "I see you use Redis in your architecture diagram..."
- **Challenge vague answers** — pushes for specifics when answers are superficial
- **Vary question types** — uses "why", "how", "what if", "compare", "walk me through"

### 3. Evaluation & Feedback
When you end the interview, `evaluate_interview()` analyses the entire transcript and produces:

| Section | Content |
|---------|---------|
| **📊 Overall Score** | X/100 with verdict |
| **Technical Depth** (X/25) | Evidence, strengths, gaps |
| **Clarity of Explanation** (X/25) | Structure, terminology, directness |
| **Originality & Architecture** (X/25) | Design decisions, uniqueness |
| **Understanding of Implementation** (X/25) | Code comprehension, follow-up quality |
| **Key Strengths** | 3-5 specific positives with evidence |
| **⚠️ Areas for Improvement** | 3-5 specific gaps with suggestions |
| **🎯 Actionable Recommendations** | Concrete next steps |
| **📝 Summary Verdict** | Final 2-3 sentence assessment |

---

## 🔧 Configuration

### Environment Variables (`.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | ✅ | For Whisper speech-to-text |
| `OPENAI_API_KEY` | ✅ | For GPT-4o-mini (OCR, questions, evaluation) |

### Key Parameters (in code)

| Parameter | Location | Default | Description |
|-----------|----------|---------|-------------|
| Screen capture interval | `video_processor.py` | 3 seconds | How often MSS captures the screen |
| Max frames for OpenAI | `video_processor.py` | 4 frames | Number of frames sent to Vision API |
| Frame usable percentage | `video_processor.py` | 75% | Skips last 25% (when user switches back) |
| OCR max tokens | `ai_interviewer.py` | 500 | Max tokens for text extraction |
| Question max tokens | `ai_interviewer.py` | 200 | Max tokens per follow-up question |
| Evaluation max tokens | `ai_interviewer.py` | 1500 | Max tokens for detailed scorecard |

---

## 📋 Development Milestones

###  Milestone 1: Basic Capture Flow
- Streamlit app with WebRTC audio capture
- MSS-based silent screen recording
- Session state management

###  Milestone 2: Speech-to-Text (STT)
- Groq Whisper integration for real-time transcription
- Audio buffering with pydub
- Continuous audio frame callback

###  Milestone 3: AI Interviewer Logic
- GPT-4o-mini Vision for screen OCR
- Context-aware question generation with full conversation history
- Multi-turn follow-up that references slide content
- PPTX/PDF direct text extraction (no OCR needed)

###  Milestone 4: Evaluation & Feedback
- Detailed 100-point scoring rubric (4 criteria × 25 pts)
- Per-criterion evidence from transcript
- Strengths, weaknesses, and actionable recommendations
- Comprehensive markdown report

---

## 🧑‍💻 Developers

Built by **Anuj Patel** as part of the AI Interviewer Challenge.

---

## 📄 License

This project is developed for educational and demonstration purposes.
