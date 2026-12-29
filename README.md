# AI Interviewer

AI Interviewer is a Streamlit app for practicing job interviews. It creates resume-based questions, offers video and text interview modes, and produces a scorecard with feedback.

## What you can do

- Create an account or log in to start an interview.
- Choose **Try Demo** on the landing or login page to explore without registering.
- Enter a candidate name and target role, then upload a text-based PDF resume.
- Practice in video mode with the AI interviewer or use text mode.
- Review interview scores, answer feedback, missing skills, and a suggested project.
- Log out or exit demo mode from the dashboard's top bar.

## Requirements

- Python 3.12 (the current project environment)
- A Groq API key for question generation and interview scoring
- A Beyond Presence API key for video interviews and avatar-minute checks

The keys are used only by the app's AI and avatar integrations. Keep them private.

## Setup on Windows

Open PowerShell in the project folder and run:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell does not allow environment activation, use the virtual environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Configure API keys

Create or update a file named `.env` in the project folder. Replace the example text below with your **newly created** keys:

```dotenv
GROQ_API_KEY="replace-with-your-Groq-key"
BEY_API_KEY="replace-with-your-Beyond-Presence-key"
```

Never paste real keys into this README or commit `.env` to source control. `.env` is listed in `.gitignore`.

## Start the app

With the virtual environment activated:

```powershell
python -m streamlit run app.py
```

Or, without activating it:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local address Streamlit prints, usually `http://localhost:8501`. Use **Try Demo** to explore without an account. Video mode may ask for camera and microphone permission; text mode does not need them.

## Accounts and privacy

- Accounts are stored in the local `accounts.db` SQLite file, created automatically beside the Python files.
- Passwords are stored as salted PBKDF2 hashes, not plain text.
- `.gitignore` excludes `accounts.db` and its SQLite sidecar files. Do not upload or share this database.
- Interview details and scorecards are kept in the current Streamlit session; the app does not save interview history.
- Secure password recovery is not available because verified email delivery is not configured.
- The database persists across restarts as long as `accounts.db` remains on the same persistent filesystem. A deployment with temporary storage can lose account records.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Landing, login, sign-up, demo access, and interview screens. |
| `utils.py` | Account validation and storage, password hashing, API-key lookup, and PDF text extraction. |
| `ai_helpers.py` | Groq question generation and interview scoring. |
| `avatar.py` | Beyond Presence video interviewer, transcript, and available-minutes integration. |
| `requirements.txt` | Python package requirements. |
| `.streamlit/config.toml` | Streamlit theme and upload-size configuration. |

For detailed requirements and implementation notes, see [PRD.md](PRD.md).
