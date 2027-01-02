# AI-Driven Smart Learning Ecosystem for Personalized Education and Student Success

A Flask web application where a student searches **any topic**, takes an **adaptive quiz**, sees the **correct answers**
for mistakes, and gets a complete learning companion: concept-level weak-area detection, explainable performance
prediction, a context-aware AI tutor, learning roadmaps, a prerequisite concept map, pre/post learning gain tracking,
study plans, spaced repetition, badges, reports, and a live **AI mock interview**. Teachers get a class dashboard with
suggested interventions and outcome tracking.

---

## Features

| # | Feature | Where to find it | Module |
|---|---|---|---|
| 1 | Learning gap detection (per concept + missed concepts) | Dashboard, Learning Path | `modules/gap_detection.py` |
| 2 | Personalized learning paths | Learning Path | `modules/planner.py` |
| 3 | AI-based performance prediction (ML, explainable) | Dashboard, My Report, Model Insights | `modules/predictor.py`, `modules/explain.py` |
| 4 | Adaptive quiz generation (10, 20, 25, 30, 40 or 50 questions) | Search a topic | `modules/quiz.py`, `modules/generator.py` |
| 5 | Automated assessment and feedback | Quiz result page | `app.py` |
| 6 | Smart study plan generator | Study Plan | `modules/planner.py` |
| 7 | AI chatbot tutor (follows the conversation, language-locked) | AI Tutor | `modules/tutor.py` |
| 8 | Learning resource recommendation | Learning Path | `modules/planner.py` |
| 9 | Student progress tracking | Dashboard | `modules/analytics.py` |
| 10 | Weakness and strength analysis | Dashboard, My Report | `modules/gap_detection.py` |
| 11 | Early warning system | Dashboard, Class Dashboard | `modules/analytics.py` |
| 12 | Gamification (points, levels, badges, daily challenges) | Dashboard | `modules/gamification.py` |
| 13 | Multilingual learning support (incl. Hinglish) | AI Tutor language menu | `modules/tutor.py` |
| 14 | Teacher dashboard with intervention recommendations | Class Dashboard | `features.py`, `modules/interventions.py` |
| 15 | AI-generated practice questions | Quiz, Tutor, Learning Path | `modules/generator.py` |
| 16 | Voice-based learning assistant | AI Tutor | `templates/chat.html` |
| 17 | Revision and spaced repetition | Revision | `modules/spaced.py` |
| 18 | Parent progress reports | My Report | `modules/reports.py` |
| 19 | Attendance and engagement analysis | Class Dashboard, Dashboard | `modules/analytics.py` |
| 20 | Career and skill recommendations | Careers | `modules/planner.py` |

**Additional features**

| Feature | Description | Module |
|---|---|---|
| Resume Interview Prep | Upload a resume and answer easy-to-advanced questions with explanations and examples | `modules/interview.py` |
| AI Mock Interview | Live screening with camera preview, voice or typed answers, cross-questions and a full report | `modules/mock_interview.py`, `modules/interview_coach.py` |
| Resume-based Mock Interview | Questions from the student’s resume and an optional job description | `modules/resume_interview.py` |
| Video & PDF Notes | Notes, key terms and an MCQ quiz from a YouTube video or a notes file | `modules/study_tools.py` |
| Study Time and Daily Targets | Automatic study timer and a daily timetable with your own time slots | `modules/study_tools.py` |
| Interview PDF Report | Direct PDF download of a mock interview report | `modules/interview_pdf.py` |
| Learning Roadmaps | 6 built-in expert roadmaps plus AI-generated ones, with stage tracking | `modules/roadmap.py` |
| Concept Map | Prerequisite graph with mastered, learning, weak, ready and locked concepts | `modules/knowledge_graph.py` |
| Topic Map | AI-built, connected prerequisite chart for searched topics | `modules/topic_map.py` |
| Learning Gain | Pre/post tests and closed-loop concept cycles | `modules/learning_loop.py` |
| Intervention Tracking | Log teacher actions and compare before and after | `modules/intervention_tracking.py` |
| Notes Helper | Explains uploaded notes in English and Hinglish | `modules/notes.py` |
| ML Monitoring | Data drift check and prediction distribution | `modules/ml_monitor.py` |

Also: Model Insights page, audit log, dark mode, a plain professional theme, and security features.

---

## Tech Stack

Python 3 · Flask · SQLite · scikit-learn · ReportLab · Bootstrap 5 · Chart.js · Google Gemini API or Claude API

---

## Architecture

```
FRONTEND (templates/)
        │  HTTP (CSRF-protected, CSP headers)
SECURITY  security.py · auth_utils.py · config.py
        │
BACKEND   app.py · features.py · interview_routes.py · mock_interview_routes.py · growth_routes.py
          modules/ (quiz, tutor, predictor, mock_interview, interview_coach, interview_pdf, ...)
        │  parameterised SQL
DATABASE  SQLite (database.db, 23 tables)

data/student_performance.csv ──► models/predictor.pkl
```

### Data flow

```
Student searches a topic
  → 10+ questions stored? use them, otherwise AI creates 15 → validated → saved
  → fewer than the chosen number? AI adds more
  → option lengths balanced and positions shuffled
  → adaptive quiz of 10–50 questions
  → answers saved → gap detection, progress, learning cycles, concept map
  → prediction, early warning, gamification
  → dashboard, learning path, study plan, report, tutor, teacher dashboard
```

---

## Folder Structure

```
smart_learning_complete/
├── app.py                     # login, dashboard, adaptive quiz, results
├── features.py                # tutor, plan, path, revision, careers, report, teacher routes
├── interview_routes.py        # resume interview practice
├── mock_interview_routes.py   # AI mock interview and PDF download
├── growth_routes.py           # roadmaps, notes, concept map, learning gain, interventions
├── security.py, auth_utils.py, config.py, manage.py, database.py
├── questions_data.py, concepts_data.py
├── requirements.txt, .env, .secret_key, database.db
├── modules/
│   ├── generator.py, ai_client.py, quiz.py, gap_detection.py, analytics.py
│   ├── tutor.py               # conversation-aware tutor
│   ├── option_balancer.py     # makes correct answers harder to guess
│   ├── interview.py           # resume interview sets
│   ├── mock_interview.py      # mock interview base: questions, speech metrics, report
│   ├── interview_coach.py     # deep scoring, cross-questions, scenarios, STAR, skill gaps
│   ├── interview_pdf.py       # PDF report builder
│   ├── resume_interview.py    # questions from a resume and job description
│   ├── study_tools.py         # video/PDF notes, study timer, daily targets
│   ├── notes.py, predictor.py, explain.py, planner.py, reports.py, spaced.py, gamification.py
│   ├── roadmap.py, knowledge_graph.py, topic_map.py, learning_loop.py
│   └── interventions.py, intervention_tracking.py, ml_monitor.py
├── templates/                 # HTML pages and _styles.html
├── data/                      # student_performance.csv, prepare_dataset.py, README.txt
└── models/                    # predictor.pkl
```

---

## Setup and Run

```bash
cd smart_learning_complete
pip install flask scikit-learn pypdf reportlab youtube-transcript-api
```

Also add `reportlab` and `youtube-transcript-api` to `requirements.txt`. `pypdf` reads PDF files; `reportlab` creates the interview PDF.

Create a file named `.env` beside `app.py` with a free Gemini key from **aistudio.google.com**:

```
GEMINI_API_KEY=your-key-here
```

To use Claude instead, set `AI_PROVIDER=claude` and `ANTHROPIC_API_KEY`.

```bash
python app.py
```

Open **http://127.0.0.1:5000**. The database is created or upgraded on startup, and the ML model trains once.

Built-in topics (Python Basics, Arrays, Recursion, SQL), the quiz, analytics, built-in roadmaps, revision and reports
work without a key. The mock interview falls back to built-in questions and a rough length-based score.

### Teacher accounts

```bash
python manage.py create-teacher
python manage.py list-teachers
python manage.py train-model
```

### Production notes

For Render, set `DATABASE_PATH` to the persistent disk (for example `/var/data/database.db`) and start Gunicorn with
`--timeout 300`, because AI requests on long files take time.

Use HTTPS, set `APP_ENV=production`, run with `waitress` or `gunicorn`, and keep `.env`, `.secret_key` and
`database.db` out of version control.

---

## How to Use

**Student**

1. Register and log in (password: 8+ characters with a letter and a number).
2. **Dashboard:** pick the number of questions below *Quick start*, then search a topic and take the quiz. View mastery, trend, prediction, badges and next best step.
3. **Result page:** review mistakes, ask the tutor, or practise the concept.
4. **Learning Path:** see concept status, missed concepts and practice plans.
5. **AI Tutor:** choose a language, type or speak. Short replies are read as part of the current conversation.
6. **Notes Helper:** upload PDF, DOCX or TXT (up to 20 MB) or paste text.
7. **Study Plan:** search any topic, or leave it blank to plan around weak concepts.
8. **My Roadmap**, **Concept Map** and **Topic Map:** follow ordered stages and prerequisites.
9. **Learning Gain:** compare pre-test and post-test results.
10. **Revision:** wrong answers return after 1, 3, 7, 14 and 30 days.
11. **Interview Prep:** upload a resume (up to 1 MB) and answer generated questions.
12. **AI Mock Interview:** see below.
13. **Careers** and **My Report:** suggestions, explanations of predictions, and a parent report.

**AI Mock Interview**

1. Enter a role (for example *SOC Analyst* or *SQL Developer*), round, level and number of questions. Optionally upload or paste a resume and a job description.
2. Rounds: Mixed, HR, Technical, Behavioral (STAR), or **Real-World Technical Scenarios**.
3. Answer by voice or typing. Camera and voice input work best in Chrome or Edge.
4. Type your name and project words in **Key skills** at setup. Choose your English accent before speaking. The transcript is corrected automatically when you stop; check it before submitting.
   To review yourself later, tick the recording consent box.
5. The AI cross-questions your answers.
6. Finish to see the report, or select **Download PDF**.

**Teacher**

- **Class Dashboard:** students sorted by risk, suggested actions, attendance entry and weak concepts.
- **Interventions:** track planned and completed actions and their outcomes.
- **Audit Log:** security and administrative actions.

### Pages

| URL | Page | Who |
|---|---|---|
| `/login`, `/register` | Login, registration | everyone |
| `/dashboard`, `/quiz`, `/quiz/result/<id>` | Dashboard and quiz | student |
| `/chat` | AI Tutor | student |
| `/interview/` | Resume interview practice | student |
| `/mock-interview/`, `/mock-interview/<id>` | Mock interview setup and room | student |
| `/mock-interview/<id>/report`, `/mock-interview/<id>/report.pdf` | Interview report and PDF | student |
| `/mock-interview/<id>/fix-transcript` (POST) | Transcript correction | student |
| `/notes`, `/path`, `/plan`, `/revision`, `/careers`, `/report` | Study tools | student |
| `/roadmap`, `/graph`, `/topic-map/`, `/gain` | Roadmaps, concept map, topic map, learning gain | student |
| `/videos` | Video & PDF Notes | student |
| `/study-time` | Study time and daily targets | student |
| `/model` | Model Insights | logged-in users |
| `/teacher`, `/teacher/student/<id>`, `/teacher/interventions`, `/teacher/audit` | Teacher tools | teacher |

---

## How the Main Modules Work

### Adaptive quiz
Keeps an ability estimate (0 to 1) from recent accuracy and updates it after each answer, Elo style. Each unseen
question is scored by fit to level and concept need, with bonuses for repeated mistakes.

The default length is 10; students can choose 20, 25, 30, 40 or 50. The choice is remembered in the browser
(the buttons appear only on the Dashboard; quizzes started from other pages use 10). Extra questions need an API key and are saved for later use. If the AI
is unavailable or cannot add enough, the quiz is shorter and a message says how many questions were available.

**Fair options:** when a quiz starts from `/quiz/start`, wrong options are rewritten by AI if the correct answer is clearly
the longest, and positions of unattempted questions are shuffled. Attempted questions keep their answer letters, so
scores stay correct, though old reviews may show new wrong-option wording. A warning appears if some could not be
fixed. An average under 5 seconds per question shows a "rushed answers" notice without changing the score.

### Gap detection
Accuracy per concept. With 2+ attempts: below 50% is weak, 80%+ is strong, otherwise average. Any concept with a wrong
answer also appears under missed concepts.

### AI Tutor
- Treats each message as an answer to its last question, a follow-up, or a new topic, and does not switch topic on its own.
- Sends the last 8 messages to the AI, keeping the end of long replies.
- Uses quiz mistakes only for the concept being discussed.
- Replies in the selected language as plain text. Limited by the hourly message setting.

### AI Mock Interview
- **Scoring:** accuracy, relevance, depth, logic, real-world use, communication and completeness.
- **Non-answers:** random text, off-topic replies and "I don't know" are scored 0 by the AI, with no cross-question. Without AI, answers under 3 words score 0 and longer ones get a rough length-based score.
- **Resume questions:** PDF, DOCX or TXT up to 1 MB, or pasted text. The file and text are not saved; common email and phone formats are removed before sending to the AI. The generated questions are saved. Requires an API key.
- **Cross-questions:** up to 2 in a row and 5 per interview.
- **STAR:** behavioral answers show missing Situation, Task, Action or Result; the improved answer is asked to use only the student's facts.
- **Skill gaps:** technical knowledge, communication, problem-solving and answer structure as percentages.
- **Report:** confidence self-rating, filler and speed chart, original and improved answers side by side, jump links, PDF.
- **Speech help:** India, US or UK accent, a warning above 160 words per minute, and automatic AI transcript correction (also **Fix misheard words**) using your name and Key skills, with Undo (up to 60 per login session). The AI corrects from text only and may guess wrongly.
- **Speed:** the report counts words per minute for voice answers only.
- **Verdict:** 78%+ Strong, 62%+ Good Potential, otherwise Needs More Practice.
- **Limits:** 25 saved interviews and 8 new ones per hour.
- **Recording and replay:** only with consent. Each submitted answer is saved in the browser (IndexedDB) and can be played, downloaded or deleted on the report page. Recordings are not uploaded or included in the PDF. Clearing site data removes them, and deleting an interview does not.
- **Privacy:** video is never uploaded to the app's server. Transcripts and scores are saved, and transcripts are sent to the AI provider for scoring and correction. Browser speech recognition may process audio on the browser maker's servers. The confidence rating stays in the browser.

### Learning Roadmaps
6 built-in roadmaps (Cybersecurity, Web Development, Data Science, Machine Learning and AI, Python Programming,
Cloud and DevOps) plus AI roadmaps of 7–10 stages. Up to 10 saved and 5 AI roadmaps per hour.

### Concept Map
Covers the 4 built-in topics. Arrows run from foundation to advanced concepts, for example Syntax → Variables →
Data types. A concept is **locked** until its prerequisites are mastered, then **ready to start**; practised concepts
show as **learning**, **weak** or **mastered** (2+ attempts and 70%+ accuracy). Hover or click a concept to trace
what it needs and what it unlocks.

### Topic Map
- Enter any topic. Quiz questions are created if none exist, and the AI orders up to 16 of the topic's concepts with up to 2 prerequisites each.
- Concepts are joined by animated curved arrows. Hovering highlights the full path before and after a concept.
- Status (Mastered, Learning, Weak, Ready, Locked) comes from quiz results, and each concept has a **Practise** button.
- Maps are saved in the `topic_maps` table, created automatically, and shared by all students.
- Creating a new map needs an API key (5 per hour). Links are AI suggestions, not expert-verified.

### Learning Gain
A concept cycle is *improved* at 70%+ after 3 new answers and *stalled* below 50% after 5. Topic pre/post tests report
gain and normalised gain.

### Performance Prediction
Trained on the UCI Student Performance dataset (1,044 students). Logistic Regression, Random Forest and Gradient
Boosting are compared by cross-validation. Results are estimates, not guarantees.

### Early Warning and ML Monitoring
Flags low average, falling scores, low attendance, inactivity or model risk. The monitor flags features with `|z| > 1`.

### Teacher Interventions
Saves a baseline when an action is marked done and compares it with later quizzes.

### Question Generator
Creates 15 questions per topic (5 easy, 5 medium, 5 hard) with 4–6 subtopics, validates and caches them, and falls back
across Gemini models when one is busy.

### Resume Interview Prep and Notes Helper
Files are processed in memory and raw text is not stored. Resume: PDF, DOCX or TXT up to 1 MB, 5 sets per hour.
Notes: up to 20 MB and 120 PDF pages, with bilingual explanations, exam topics, examples and questions.

---

## Database Tables

`users`, `questions`, `quiz_sessions`, `attempts`, `reviews`, `interview_sets`, `interview_questions`,
`interview_attempts`, `mock_interviews`, `mock_turns`, `chat_messages`, `tutor_memory`, `note_guides`, `roadmaps`,
`roadmap_stages`, `learning_cycles`, `teacher_interventions`, `login_attempts`, `audit_log`, `topic_maps`, `study_time`, `video_notes`, `daily_slots`

The newer interview features need no database changes. To reset everything, stop the app and delete `database.db`.

### Video & PDF Notes
- **Sources:** a YouTube link (uses captions; you can paste the transcript), or a PDF, DOCX or TXT file up to 10 MB.
- **Output:** summary, topic headings with points, key terms and up to 10 MCQs, in English or Hinglish. Notes are saved.
- **Quiz:** counts as practice, and wrong answers go to Revision.
- **Long content:** long videos give an overview from parts of the video. Files are processed in up to 4 parts.
- **Limits:** 5 videos or files per hour. Needs an API key. Diagrams, and picture or sound in videos, are not read. YouTube may block captions on cloud servers.

### Study Time and Daily Targets
- Time is counted while the app is visible and was used in the last 3 minutes. Shows today, last 7 days and all time.
- Students add slots (for example 06:00–08:00) with a topic. Slots repeat daily, cannot overlap (up to 20), and are ticked off per day.
- The running slot is marked **Now**. There are no notifications.

---

## Look and Feel

A plain dark navy and blue theme with light and dark modes. It is the `<style>` block marked **professional theme**
in `templates/base.html`; delete that block to return to the colourful design in `_styles.html`.

---

## Security

- Hashed passwords, password policy and login rate limiting (5 failures lock for 10 minutes).
- CSRF tokens on POST forms, role checks on every request, audit logging.
- `HttpOnly`, `SameSite=Lax` session cookies; `Secure` in production.
- Input validation, parameterised SQL, auto-escaped templates.
- Content-Security-Policy with nonces, `X-Frame-Options: DENY`, `nosniff`.
- API keys loaded from `.env` only.

---

## Limitations

- Predictions and AI scores are estimates, and AI-generated content may contain factual errors.
- Concept Map covers only the 4 built-in topics; Topic Map covers others with AI-suggested links, one topic at a time.
- AI-rewritten options can occasionally be wrong; review questions before an assessment.
- Speech recognition accuracy depends on the browser, microphone, accent and speaking speed.
- Learning gain and intervention outcomes are observational.
- Recordings are available only in the browser and computer where they were made.
- The PDF supports Latin text; Hindi script appears as `?`.
- Voice support varies by browser, and CDN assets need internet.
- The Flask dev server and SQLite suit a prototype, not a large deployment.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named flask` or `sklearn` | `pip install flask scikit-learn pypdf reportlab` |
| "PDF download needs ReportLab" | `pip install reportlab` and restart |
| Skill gap shows "Not enough data" | Take a new interview with AI evaluation working |
| "AI evaluation unavailable" | Check the API key, or retry later |
| Quiz shorter than the number chosen | Check the API key or AI limit, then start the quiz again later |
| Blank white page after editing a template | Restore `templates/base.html`, restart and press Ctrl+F5 |
| scikit-learn `InconsistentVersionWarning` | `python manage.py train-model` |
| "Could not create the map" | Check the API key or AI limit and try again |
| Long option still looks correct | Check the terminal for "Option balancing failed" and the API key |
| Spoken words are wrong | Speak slower, use a headset, change accent, or use **Fix misheard words** |
| "No API key set" | Add `GEMINI_API_KEY` to `.env` and restart |
| Gemini busy or model not found | Retry, or set `GEMINI_MODEL` in `.env` |
| "Security check failed" | Reload the page and submit again |
| Recording does not play | Use Chrome or Edge, or use **Download recording** |
| No recording on the report | Tick the consent box and submit each answer |
| "Could not read the resume" | Use a text-based PDF, DOCX or TXT up to 1 MB, or paste the text |
| "Could not create questions from your resume" | Check the API key or AI limit and try again |
| Could not get video captions | Use **Show transcript** on YouTube and paste the full text |
| No readable text in a file | Scanned image PDFs are not supported; use a text-based file |
| Mic button disabled | Use Chrome or Edge and allow microphone access |

---

## Credits

Training data: Cortez, P. (2008). *Student Performance*. UCI Machine Learning Repository.
https://doi.org/10.24432/C5TG7T (CC BY 4.0).