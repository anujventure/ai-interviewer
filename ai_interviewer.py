"""
ai_interviewer.py — Core AI logic for the Automated Interviewer.

Responsibilities:
  1. analyze_screen()      → OCR text extraction from screen captures / slides
  2. generate_question()   → Context-aware follow-up questions using full
                             conversation history + extracted screen content
  3. evaluate_interview()  → Detailed multi-criteria evaluation with per-criterion
                             scores, strengths, weaknesses, and actionable feedback
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if OPENAI_API_KEY:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
else:
    openai_client = None


class AIInterviewer:
    def __init__(self):
        # Stores the running conversation history for multi-turn context
        self.conversation_history = []

        # ── System prompt for dynamic follow-up questioning ──
        self.system_prompt = (
            "You are a senior technical interviewer evaluating a student who is "
            "presenting a software project. You will receive:\n"
            "  1. The FULL conversation history so far (previous Q&A rounds)\n"
            "  2. The student's LATEST spoken response\n"
            "  3. Up to 4 screenshots of their screen (slides, code, diagrams)\n"
            "  4. Extracted text from their presentation slides (if available)\n\n"

            "Your job is to ask ONE highly relevant follow-up question that:\n"
            "  - Builds on what the student just said AND what was discussed before\n"
            "  - References specific content visible on their screen (code, architecture, "
            "    slide text, diagrams) when possible\n"
            "  - Probes deeper into technical choices, trade-offs, or implementation details\n"
            "  - Challenges vague or superficial answers by asking for specifics\n"
            "  - Varies question types across rounds: 'why', 'how', 'what if', "
            "    'compare with', 'walk me through'\n\n"

            "Rules:\n"
            "  - Ask exactly ONE question per turn\n"
            "  - Be concise and direct — act like a senior engineer\n"
            "  - Do NOT say 'Here is my question' or 'Great presentation'\n"
            "  - If the student's answer was vague, push for specifics\n"
            "  - If the student's answer was strong, go deeper or explore edge cases\n"
            "  - Reference the screen content explicitly (e.g., 'I can see on your slide "
            "    that you use Redis — why not Memcached?')\n"
        )

    # ------------------------------------------------------------------ #
    #  DYNAMIC FOLLOW-UP QUESTION GENERATION
    # ------------------------------------------------------------------ #
    def generate_question(
        self,
        transcript_text: str,
        base64_images: list,
        conversation_history: list = None,
        extracted_screen_text: str = "",
    ) -> str:
        """
        Generates a context-aware follow-up question using:
          - The full conversation history (all previous Q&A rounds)
          - The student's latest spoken response
          - Screen captures (images)
          - Extracted text from slides (if available)
        """
        if not openai_client:
            return "[API KEY ERROR: Unable to contact OpenAI]"

        if not transcript_text or transcript_text.strip() == "":
            return "Please begin by explaining your project — what problem does it solve and how did you build it?"

        # ── Build the messages list with conversation history ──
        messages = [{"role": "system", "content": self.system_prompt}]

        # Add previous Q&A rounds for multi-turn context
        if conversation_history:
            history_text = self._compile_history(conversation_history)
            messages.append({
                "role": "user",
                "content": (
                    "Here is the conversation history so far:\n\n"
                    f"{history_text}\n\n"
                    "---\n"
                    "Use the above context to ask a follow-up that builds on "
                    "what has already been discussed. Do NOT repeat previous questions."
                ),
            })
            messages.append({
                "role": "assistant",
                "content": "Understood. I will review the history and ask a new, "
                           "deeper question that builds on prior discussion.",
            })

        # ── Build the latest-round user content (multimodal) ──
        user_content = []

        # Add extracted screen text if available
        if extracted_screen_text:
            user_content.append({
                "type": "text",
                "text": (
                    f"**Extracted text from the student's presentation slides:**\n"
                    f"```\n{extracted_screen_text}\n```\n\n"
                    f"**What the student just said:**\n'{transcript_text}'\n\n"
                    "Based on both the slide content and their spoken response, "
                    "ask ONE follow-up question."
                ),
            })
        else:
            user_content.append({
                "type": "text",
                "text": f"Here is what the candidate just said: '{transcript_text}'",
            })

        # Append screen images
        for base64_img in (base64_images or []):
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_img}",
                    "detail": "high",
                },
            })

        messages.append({"role": "user", "content": user_content})

        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=200,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            print(f"OpenAI Error: {e}")
            return f"Error generating question: {e}"

    # ------------------------------------------------------------------ #
    #  OCR / SCREEN TEXT EXTRACTION
    # ------------------------------------------------------------------ #
    def analyze_screen(self, base64_images: list) -> str:
        """
        Sends captured screen images to GPT-4o-mini for thorough OCR text extraction.
        Returns a structured markdown summary of ALL visible text content.
        """
        if not openai_client:
            return ""

        if not base64_images or len(base64_images) == 0:
            return "No screen captures were available."

        ocr_prompt = (
            "You are an OCR assistant. Extract ALL visible text from these screenshots "
            "exactly as it appears. Include:\n"
            "- Slide titles and headings\n"
            "- Bullet points and body text\n"
            "- Code snippets (preserve formatting)\n"
            "- Labels on diagrams, charts, or UI elements\n"
            "- Any other readable text\n\n"
            "Format the output as clean markdown. Use headings for slide titles, "
            "bullet lists for points, and code blocks for code. "
            "Be thorough — do NOT skip or summarise any text. Extract it verbatim."
        )

        user_content = [{"type": "text", "text": ocr_prompt}]

        for base64_img in base64_images:
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_img}",
                    "detail": "high",
                },
            })

        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": user_content}],
                max_tokens=500,
                temperature=0.2,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error extracting text from screen: {e}"

    # ------------------------------------------------------------------ #
    #  DETAILED EVALUATION & FEEDBACK
    # ------------------------------------------------------------------ #
    def evaluate_interview(self, transcript_history: list) -> str:
        """
        Sends the entire interview transcript + extracted screen content to
        produce a comprehensive, multi-section evaluation report.

        Evaluation Criteria (100 points total):
          1. Technical Depth          (25 pts)
          2. Clarity of Explanation   (25 pts)
          3. Originality / Design     (25 pts)
          4. Understanding of Code    (25 pts)

        Output includes per-criterion scores, evidence, strengths, weaknesses,
        and actionable improvement suggestions.
        """
        if not openai_client:
            return "[API KEY ERROR]"

        eval_prompt = (
            "You are an expert technical interview evaluator. You will receive the "
            "FULL transcript of an interview session including:\n"
            "  - What the candidate said (their spoken responses)\n"
            "  - The extracted text from their presentation slides\n"
            "  - The questions the interviewer asked\n\n"

            "Evaluate the candidate STRICTLY and produce a detailed markdown report "
            "with the following sections:\n\n"

            "## 📊 Overall Score: X/100\n"
            "A single overall score with a one-line verdict.\n\n"

            "## 📋 Criterion-by-Criterion Breakdown\n"
            "For EACH of these 4 criteria, provide:\n"
            "  - Score out of 25\n"
            "  - 2-3 bullet points of specific evidence from the transcript\n"
            "  - What was done well\n"
            "  - What was missing or weak\n\n"

            "### 1. Technical Depth (X/25)\n"
            "Does the candidate demonstrate deep understanding of the technologies, "
            "algorithms, and architectural decisions they used? Did they explain "
            "trade-offs, performance considerations, and edge cases?\n\n"

            "### 2. Clarity of Explanation (X/25)\n"
            "Was the explanation clear, well-structured, and easy to follow? "
            "Did they use appropriate terminology? Did they answer questions directly "
            "without rambling?\n\n"

            "### 3. Originality & Architecture (X/25)\n"
            "Is the project design original? Did they make thoughtful architectural "
            "decisions? Is the system well-designed or just a basic tutorial copy?\n\n"

            "### 4. Understanding of Implementation (X/25)\n"
            "Does the candidate truly understand their own code? Can they explain "
            "why they chose specific libraries, patterns, or approaches? Could they "
            "answer detailed questions about their implementation?\n\n"

            "## 💪 Key Strengths\n"
            "List 3-5 specific things the candidate did well, with evidence.\n\n"

            "## ⚠️ Areas for Improvement\n"
            "List 3-5 specific areas where the candidate should improve, with "
            "actionable suggestions.\n\n"

            "## 🎯 Actionable Recommendations\n"
            "Give 3-4 concrete next steps the candidate should take to improve "
            "their presentation and technical skills.\n\n"

            "## 📝 Summary Verdict\n"
            "A 2-3 sentence summary of the candidate's overall performance.\n\n"

            "Be STRICT but FAIR. Use specific quotes or references from the transcript "
            "as evidence for your scores. Do not inflate scores."
        )

        # ── Compile full transcript including screen content ──
        compile_text = ""
        for msg in transcript_history:
            if msg["role"] == "user":
                compile_text += f"**Candidate:** {msg['text']}\n"
                if msg.get("screen_text"):
                    compile_text += (
                        f"  [Slide Content Visible]: {msg['screen_text']}\n"
                    )
            else:
                compile_text += f"**Interviewer:** {msg['text']}\n"
            compile_text += "\n"

        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": eval_prompt},
                    {
                        "role": "user",
                        "content": (
                            "Here is the complete interview transcript to evaluate:\n\n"
                            f"{compile_text}\n\n"
                            "Please produce the full detailed evaluation report "
                            "following the structure described."
                        ),
                    },
                ],
                max_tokens=1500,
                temperature=0.3,
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            return f"Error evaluating interview: {e}"

    # ------------------------------------------------------------------ #
    #  Internal Helpers
    # ------------------------------------------------------------------ #
    def _compile_history(self, transcript_history: list) -> str:
        """Compile transcript history into a readable text block."""
        lines = []
        for i, msg in enumerate(transcript_history):
            if msg["role"] == "user":
                lines.append(f"Round {(i // 2) + 1} — Candidate: {msg['text']}")
                if msg.get("screen_text"):
                    lines.append(f"  [Slide content]: {msg['screen_text'][:300]}...")
            else:
                lines.append(f"Round {(i // 2) + 1} — Interviewer: {msg['text']}")
        return "\n".join(lines)
