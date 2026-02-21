import streamlit as st
import os
import io
import base64
from io import BytesIO
from PIL import Image
from streamlit_webrtc import webrtc_streamer, WebRtcMode
from audio_processor import AudioProcessor
from video_processor import VideoProcessor
from ai_interviewer import AIInterviewer
from slide_extractor import (
    extract_text_from_pptx,
    extract_text_from_pdf,
    pdf_pages_to_base64,
    image_to_base64,
)
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="AI Automated Interviewer",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────
st.markdown("""
<style>
    .extracted-text-box {
        background: linear-gradient(135deg, #1e1e2f 0%, #2d2d44 100%);
        border-left: 4px solid #00c9a7;
        padding: 1.2rem 1.4rem;
        border-radius: 8px;
        color: #e0e0e0;
        font-family: 'Segoe UI', sans-serif;
        font-size: 0.95rem;
        line-height: 1.55;
        white-space: pre-wrap;
        max-height: 400px;
        overflow-y: auto;
        margin-bottom: 0.5rem;
    }
    .extracted-text-box h4 {
        color: #00c9a7;
        margin: 0 0 0.6rem 0;
        font-size: 1.05rem;
    }
    .step-box {
        background: #1a1a2e;
        border: 1px solid #16213e;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.5rem;
        color: #e0e0e0;
    }
    .step-box strong { color: #00c9a7; }
    .badge-ok  { color: #00c9a7; font-weight: 600; }
    .badge-err { color: #ff6b6b; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# ── Session State ───────────────────────────────────────────────────────
for key, default in {
    "transcript": [],
    "is_recording": False,
    "evaluation_report": None,
    "live_extracted_text": "",
    "live_extraction_status": "",
    "captured_frames_preview": [],
    "uploaded_slide_text": "",
    "uploaded_slide_images_b64": [],
    "interview_round": 0,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if "audio_proc" not in st.session_state:
    st.session_state.audio_proc = AudioProcessor()
if "video_proc" not in st.session_state:
    st.session_state.video_proc = VideoProcessor()
if "interviewer" not in st.session_state:
    st.session_state.interviewer = AIInterviewer()


# ── Header ──────────────────────────────────────────────────────────────
st.title("🎙️ AI-Driven Automated Interviewer")

# ── How to Use — clear step-by-step guide ──
with st.expander("📖 How to Use This App — Click to Expand", expanded=False):
    st.markdown("""
### 🚀 Quick Start Guide

| Step | Action | Details |
|------|--------|---------|
| **1** | **Upload your slides** | Go to the **"📎 Upload Slides"** tab on the left. Upload your `.pptx`, `.pdf`, or slide images. Text is extracted automatically. |
| **2** | **Click START** | Press the **START** button in the **"🎤 Microphone Recording"** section. Allow microphone access when prompted. |
| **3** | **Present & speak** | Explain your project while your slides are loaded. Your screen is also captured automatically as a backup. |
| **4** | **Click STOP** | When done explaining, click **STOP**. The AI will process your speech + slides and ask a follow-up question. |
| **5** | **Repeat** | Click START again to answer the follow-up. Each round builds on the previous conversation. |
| **6** | **End Interview** | Click **"🏁 End Interview"** to get your detailed evaluation scorecard. |

### 📝 Two Ways to Share Your Presentation

- **📎 Upload (Recommended):** Upload your `.pptx` or `.pdf` file directly. Text is extracted with 100% accuracy — no OCR needed.
- **🖥️ Screen Capture (Auto):** Your screen is captured every 3 seconds automatically while recording. Best if you have your slides open on screen.

### 💡 Tips for the Best Experience
- Upload your **PPTX file** for the most accurate text extraction
- Speak **clearly and in detail** — the AI evaluates depth of explanation
- **Answer follow-up questions thoroughly** — vague answers will lower your score
- The AI references **specific content from your slides** in its questions
    """)

st.caption(
    "Upload slides → Click START → Speak → Click STOP → AI asks follow-up → "
    "Repeat → End Interview for detailed scorecard."
)

# ── Sidebar ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Configuration")
    st.write("API keys loaded from `.env`.")
    st.markdown("---")

    # Interview progress
    st.subheader("📊 Interview Progress")
    round_num = st.session_state.interview_round
    st.metric("Rounds Completed", round_num)
    if round_num == 0:
        st.caption("Start your first round by clicking START.")
    elif round_num < 3:
        st.caption("Keep going! More rounds = better evaluation.")
    else:
        st.caption("✅ Good depth! You can end the interview anytime.")

    st.markdown("---")

    # ── Live Extracted Text panel ──
    st.subheader("📄 Extracted Slide Text")
    st.caption("Cross-check: This is what the AI read from your slides.")

    if st.session_state.live_extraction_status:
        st.markdown(st.session_state.live_extraction_status, unsafe_allow_html=True)

    if st.session_state.live_extracted_text:
        st.markdown(
            f'<div class="extracted-text-box">'
            f'<h4>📝 Extracted Content</h4>'
            f'{st.session_state.live_extracted_text}'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("No text extracted yet. Upload slides or start a recording.")


# ── Main Layout ─────────────────────────────────────────────────────────
col1, col2 = st.columns([1, 1], gap="medium")

with col1:
    st.subheader("📺 Presentation Input")

    tab_upload, tab_screen = st.tabs([
        "📎 Upload Slides (PPT / PDF / Images)",
        "🖥️ Live Screen Capture",
    ])

    # ━━━━ TAB 1: UPLOAD SLIDES ━━━━
    with tab_upload:
        st.info(
            "📎 Upload your presentation file. Supported formats:\n"
            "- **PPTX** → Text extracted directly (best accuracy, no OCR)\n"
            "- **PDF** → Text extracted + pages rendered as images\n"
            "- **PNG / JPG** → Sent to AI for OCR text extraction"
        )

        uploaded_file = st.file_uploader(
            "Upload your presentation",
            type=["pptx", "pdf", "png", "jpg", "jpeg"],
            accept_multiple_files=False,
            key="slide_upload",
        )

        if uploaded_file:
            file_bytes = uploaded_file.read()
            file_name = uploaded_file.name.lower()

            with st.spinner(f"📄 Processing {uploaded_file.name}…"):
                if file_name.endswith(".pptx"):
                    extracted = extract_text_from_pptx(file_bytes)
                    st.session_state.uploaded_slide_text = extracted
                    st.session_state.uploaded_slide_images_b64 = []
                    st.session_state.live_extracted_text = extracted
                    st.session_state.live_extraction_status = (
                        '<span class="badge-ok">✅ Text extracted from PPTX</span>'
                    )

                elif file_name.endswith(".pdf"):
                    extracted = extract_text_from_pdf(file_bytes)
                    page_images = pdf_pages_to_base64(file_bytes, max_pages=6)
                    st.session_state.uploaded_slide_text = extracted
                    st.session_state.uploaded_slide_images_b64 = page_images
                    st.session_state.live_extracted_text = extracted
                    st.session_state.live_extraction_status = (
                        '<span class="badge-ok">✅ Text extracted from PDF</span>'
                    )

                else:
                    img_b64 = image_to_base64(file_bytes)
                    st.session_state.uploaded_slide_images_b64 = [img_b64]
                    st.session_state.uploaded_slide_text = ""
                    st.session_state.live_extraction_status = (
                        '<span class="badge-ok">✅ Image loaded — OCR on next round</span>'
                    )

            if st.session_state.uploaded_slide_text:
                st.success("✅ Text extracted! Review below, then START recording.")
                st.markdown(
                    f'<div class="extracted-text-box">'
                    f'<h4>📝 Extracted from {uploaded_file.name}</h4>'
                    f'{st.session_state.uploaded_slide_text}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            if st.session_state.uploaded_slide_images_b64:
                st.caption("📷 Slide previews:")
                preview_cols = st.columns(
                    min(len(st.session_state.uploaded_slide_images_b64), 3)
                )
                for idx, b64 in enumerate(
                    st.session_state.uploaded_slide_images_b64[:3]
                ):
                    with preview_cols[idx]:
                        st.image(
                            f"data:image/jpeg;base64,{b64}",
                            caption=f"Slide {idx + 1}",
                            use_column_width=True,
                        )

    # ━━━━ TAB 2: LIVE SCREEN CAPTURE ━━━━
    with tab_screen:
        st.info(
            "🖥️ Your **primary monitor** is captured every 3 seconds while recording.\n\n"
            "**How it works:**\n"
            "1. Open your slides on screen BEFORE clicking START\n"
            "2. Click START and present\n"
            "3. When you click STOP, the system uses frames from the "
            "first 75% of the recording (skips the last few when you "
            "switched back to click STOP)\n\n"
            "💡 **Tip:** Uploading your PPTX directly is more reliable!"
        )

    # ── WebRTC: AUDIO ONLY (no webcam!) ──
    st.markdown("---")
    st.subheader("🎤 Microphone Recording")

    webrtc_ctx = webrtc_streamer(
        key="audio-stream",
        mode=WebRtcMode.SENDONLY,
        audio_frame_callback=st.session_state.audio_proc.frame_callback,
        media_stream_constraints={
            "video": False,
            "audio": True,
        },
        rtc_configuration={
            "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
        },
        async_processing=True,
    )

    # ── Recording state machine ──
    if webrtc_ctx.state.playing:
        if not st.session_state.is_recording:
            st.session_state.is_recording = True
            st.session_state.video_proc.start_recording()

        round_display = st.session_state.interview_round + 1
        st.success(
            f"🔴 **Round {round_display} — Recording…** Speak your answer now.\n\n"
            "Your **screen is being captured** every 3 seconds. "
            "Press **STOP** when finished."
        )

    else:
        if st.session_state.interview_round == 0:
            st.info(
                "👆 Click **START** above to begin your interview. "
                "Allow microphone access when prompted."
            )
        else:
            st.info(
                f"✅ {st.session_state.interview_round} round(s) completed. "
                "Click **START** to answer the follow-up, or **End Interview** below."
            )

        # ---- JUST STOPPED → process everything ----
        if st.session_state.is_recording:
            st.session_state.is_recording = False
            st.session_state.video_proc.stop_recording()

            with st.spinner("⏳ Processing audio & screen captures…"):

                # 1️⃣  Speech → Text via Groq Whisper
                user_text = st.session_state.audio_proc.process_full_audio()

                # 2️⃣  Determine slide content source
                slide_text_from_upload = st.session_state.uploaded_slide_text
                uploaded_images = st.session_state.uploaded_slide_images_b64
                screen_frames = st.session_state.video_proc.get_base64_frames(
                    max_frames=4
                )

                images_for_ai = uploaded_images if uploaded_images else screen_frames

                st.session_state.captured_frames_preview = (
                    images_for_ai[:4] if images_for_ai else []
                )

                extracted_text = ""

                if user_text and "No audio was recorded." not in user_text:
                    st.session_state.transcript.append({
                        "role": "user",
                        "text": user_text,
                        "screen_text": "",
                    })

                    # 3️⃣  Extract text from slides
                    if slide_text_from_upload:
                        extracted_text = slide_text_from_upload
                        st.session_state.transcript[-1]["screen_text"] = extracted_text
                        st.session_state.live_extracted_text = extracted_text
                        st.session_state.live_extraction_status = (
                            '<span class="badge-ok">✅ Text from uploaded file</span>'
                        )
                    elif images_for_ai:
                        with st.spinner("🔍 Extracting text from slides via AI…"):
                            extracted_text = (
                                st.session_state.interviewer.analyze_screen(
                                    images_for_ai
                                )
                            )
                            st.session_state.transcript[-1][
                                "screen_text"
                            ] = extracted_text
                            st.session_state.live_extracted_text = extracted_text
                            st.session_state.live_extraction_status = (
                                '<span class="badge-ok">✅ Text extracted via OCR</span>'
                            )
                    else:
                        st.session_state.live_extraction_status = (
                            '<span class="badge-err">⚠️ No slides found.</span>'
                        )

                    # 4️⃣  AI generates a follow-up question
                    #      NOW passes full conversation history + screen text
                    with st.spinner(
                        "🤖 Interviewer is reviewing your answer & slides…"
                    ):
                        ai_response = (
                            st.session_state.interviewer.generate_question(
                                transcript_text=user_text,
                                base64_images=images_for_ai,
                                conversation_history=st.session_state.transcript[:-1],
                                extracted_screen_text=extracted_text,
                            )
                        )
                        st.session_state.transcript.append({
                            "role": "assistant",
                            "text": ai_response,
                        })

                    st.session_state.interview_round += 1

            # Reset processors for the next round
            st.session_state.audio_proc = AudioProcessor()
            st.session_state.video_proc = VideoProcessor()
            st.rerun()

    # ── End Interview ──
    if (
        len(st.session_state.transcript) > 0
        and st.session_state.evaluation_report is None
    ):
        st.markdown("---")
        if st.button(
            "🏁 End Interview & Generate Detailed Feedback Scorecard",
            type="primary",
        ):
            with st.spinner("📊 AI is generating your detailed evaluation…"):
                report = st.session_state.interviewer.evaluate_interview(
                    st.session_state.transcript
                )
                st.session_state.evaluation_report = report
                st.rerun()


# ── Right column — Transcript ───────────────────────────────────────────
with col2:
    st.subheader("💬 Interview Transcript")

    if not st.session_state.transcript:
        st.write("Transcript will appear here after your first recording round.")

    chat_container = st.container(height=600)
    with chat_container:
        round_counter = 0
        for msg in st.session_state.transcript:
            if msg["role"] == "user":
                round_counter += 1
                with st.chat_message("user"):
                    st.markdown(f"**Round {round_counter}**")
                    st.write(f"🧑‍💻 **You said:** {msg['text']}")

                    if msg.get("screen_text"):
                        with st.expander("📄 Extracted Slide Text (click to expand)"):
                            st.markdown(
                                f'<div class="extracted-text-box">'
                                f'{msg["screen_text"]}</div>',
                                unsafe_allow_html=True,
                            )
                            st.caption(
                                "👆 Cross-check: This is what the AI read from your slides."
                            )
            else:
                with st.chat_message("assistant"):
                    st.write(f"🤖 **Interviewer:** {msg['text']}")


# ── Full-width: Captured Frames Preview ─────────────────────────────────
if st.session_state.captured_frames_preview:
    st.markdown("---")
    st.subheader("🖼️ Captured / Uploaded Frames")
    st.caption("These frames were sent to OpenAI for analysis.")
    frame_cols = st.columns(
        min(len(st.session_state.captured_frames_preview), 4)
    )
    for idx, b64_img in enumerate(st.session_state.captured_frames_preview):
        with frame_cols[idx % len(frame_cols)]:
            st.image(
                f"data:image/jpeg;base64,{b64_img}",
                caption=f"Frame {idx + 1}",
                use_column_width=True,
            )

# ── Full-width: Extracted Text Cross-Check ──────────────────────────────
if st.session_state.live_extracted_text:
    st.markdown("---")
    st.subheader("📄 Extracted Slide Text — Cross-Check Panel")
    st.caption(
        "Review below to verify the AI correctly read your slides. "
        "This text was sent to OpenAI along with your speech."
    )
    st.markdown(
        f'<div class="extracted-text-box">'
        f'<h4>📝 What the AI Extracted</h4>'
        f'{st.session_state.live_extracted_text}'
        f'</div>',
        unsafe_allow_html=True,
    )

# ── Full-width: Final Evaluation Report ────────────────────────────────
if st.session_state.evaluation_report:
    st.markdown("---")
    st.subheader("📊 Final Interview Evaluation")
    st.info(
        f"📋 Based on **{st.session_state.interview_round} round(s)** of Q&A. "
        "The AI has analysed your spoken responses, slide content, and "
        "how well you answered follow-up questions."
    )
    st.markdown(st.session_state.evaluation_report)

    # Reset button
    st.markdown("---")
    if st.button("🔄 Start New Interview"):
        for key in [
            "transcript", "evaluation_report", "live_extracted_text",
            "live_extraction_status", "captured_frames_preview",
            "uploaded_slide_text", "uploaded_slide_images_b64",
            "interview_round",
        ]:
            if key in st.session_state:
                del st.session_state[key]
        st.session_state.audio_proc = AudioProcessor()
        st.session_state.video_proc = VideoProcessor()
        st.session_state.interviewer = AIInterviewer()
        st.rerun()
