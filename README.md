DyslexiaAssist
A real-time reading assistance and monitoring system designed to support
learners with dyslexia. DyslexiaAssist combines speech recognition and
webcam-based head-orientation monitoring to analyze reading sessions,
provide pronunciation support, and generate progress reports for
guardians.
> **Disclaimer:** DyslexiaAssist is an assistive prototype. It does not
> diagnose dyslexia or replace assessment by a qualified professional.
Features
Speech-to-text: Uses OpenAI Whisper to convert spoken reading
into text.
Reading comparison: Uses Python `SequenceMatcher`-based word
alignment to compare recognized speech with the expected passage.
Reading-difficulty indicators: Applies rule-based analysis to
identify substitutions, omissions, and insertions.
Head-orientation monitoring: Uses OpenCV and MediaPipe Face
Landmarker to estimate head pose from webcam frames.
Pronunciation support: Provides word processing and
syllable-segmentation assistance.
Session logging: Records reading-session events for report
generation.
PDF reports: Generates reading-session reports using ReportLab.
Report protection: Uses Fernet symmetric encryption to protect
report data.
Guardian email: Supports sending reports through Gmail SMTP.
Technology Stack
---
Component                           Technologies
---
Frontend                            React, Vite, JavaScript
Backend                             Python, FastAPI
Speech recognition                  OpenAI Whisper, PyAudio, NumPy
Computer vision                     OpenCV, MediaPipe Face Landmarker
Reading analysis                    Python `difflib.SequenceMatcher`,
rule-based analysis
PDF generation                      ReportLab
Encryption                          Python `cryptography` (Fernet)
Email delivery                      `smtplib`, `EmailMessage`, Gmail
SMTP
Project Structure
``` text
DyslexiaAssist/
├── frontend/                 # React + Vite user interface
├── frontend_old/             # Earlier frontend implementation
├── tests/                    # Automated tests
├── passages/                 # Reading passage loader and sample
├── backend_api.py             # Backend API
├── main.py                    # Main application entry point
├── speech.py                  # Microphone capture and speech recognition
├── aligner.py                 # Spoken-text and passage alignment
├── struggle.py                # Rule-based reading-difference analysis
├── attention.py               # Webcam-based head-orientation monitoring
├── pronunciation.py           # Pronunciation and syllable support
├── reading_session.py         # Reading-session coordination
├── logger.py                  # Session event logging
├── report.py                  # Report data preparation
├── pdf_report.py              # PDF report generation
├── encryption.py              # Report-data encryption
├── email_report.py            # Email report delivery
├── requirements.txt           # Python dependencies
└── README.md
```
Requirements
Python 3.12
Node.js and npm
A working microphone
A webcam for head-orientation monitoring
Setup
1. Clone the repository
``` bash
git clone https://github.com/ayman-ayesha17/DyslexiaAssist.git
cd DyslexiaAssist
```
2. Set up the Python environment
On Windows PowerShell:
``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
3. Install frontend dependencies
``` powershell
cd frontend
npm install
cd ..
```
4. Configure environment variables
Create a `.env` file in the project root:
``` env
REPORT_SENDER_EMAIL=your_gmail_address
REPORT_SENDER_PASSWORD=your_gmail_app_password
```
Use a Gmail App Password where required by your Google account. Never
publish your real `.env` file, email password, API credentials, or
encryption key. The `.env` file and `report.key` are excluded from Git.
Keep the encryption key safe. Losing it may prevent encrypted report
data from being decrypted.
Running the Application
Start the backend from the project root:
``` powershell
python -m uvicorn backend_api:app --reload
```
In a separate terminal, start the frontend:
``` powershell
cd frontend
npm run dev
```
Open the local URL printed by Vite in the frontend terminal.
If your working local setup uses a different backend startup command or
API configuration, use the command and configuration from that setup.
How It Works
The learner selects or opens a reading passage in the frontend.
The microphone captures the learner's reading.
Whisper converts the audio into text.
The alignment module compares recognized words with the expected
passage.
Rule-based analysis identifies reading differences for session
feedback.
The webcam and MediaPipe Face Landmarker support head-pose
estimation.
Session events are logged and used to prepare a report.
A PDF report can be generated, report data can be encrypted, and the
report can be emailed to a guardian.
Testing
Run the test suite from the project root:
``` powershell
python -m pytest
```
Privacy and Security
Do not commit `.env`, `report.key`, passwords, app passwords, or
other secrets.
Do not upload private learner recordings, session data, or generated
reports without appropriate permission.
Store encryption keys securely and separately from encrypted report
data.
Obtain informed consent before using microphone, webcam, or sharing
reports.
Limitations
Head-orientation monitoring estimates head pose; it does not
directly measure eye gaze or prove attention.
Reading-difficulty indicators use alignment and rule-based logic;
they are not a clinical dyslexia assessment.
Speech-recognition accuracy can vary with microphone quality,
background noise, accent, and pronunciation.
The project is a support tool, not a substitute for professional
diagnosis.
Future Enhancements
Improve the user interface and accessibility.
Add support for regional languages.
Introduce a chatbot to provide interactive guidance, answer learner
questions, and support reading practice.
Repository
https://github.com/ayman-ayesha17/DyslexiaAssist