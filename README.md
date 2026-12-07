# Inbox Copilot

A lightweight, chat-style web app that connects to your Gmail inbox, fetches your latest unread email, summarizes it with an LLM, and tells you whether it looks like spam.

Built with **Flask**, **IMAP**, and the **Groq API** (`openai/gpt-oss-120b`).

---

## Features

- **Fetch latest email** – pulls the newest unread message from your Gmail inbox over IMAP (SSL) and extracts a clean text body (plain text, or HTML converted to text via BeautifulSoup).
- **Summarize** – asks the LLM for a one-sentence summary of the email.
- **Spam detection** – asks the LLM to classify the email as spam / not spam.
- **Chat-style UI** – use the sidebar buttons or type a request such as "check for spam" or "summarize it".
- **In-memory credential handling** – credentials are encrypted in memory (Fernet) per browser session and are never written to disk.

## How It Works

```
Browser (chat UI)
   │  POST /api/credentials      → credentials encrypted & kept in server memory
   │  POST /api/run/{action}     → fetch | summarize | spam
   ▼
Flask backend (app.py)
   1. Copies the needed script(s) from scripts/ into a fresh temp directory
   2. Substitutes the placeholders YOUR_EMAIL, YOUR_APP_PASSWORD, YOUR_API_KEY
   3. Runs the temp copy in a subprocess (45 s timeout) and captures its output
   4. Deletes the temp directory and returns the output to the UI
```

The original files in `scripts/` are never modified. They keep their placeholder values, so no secrets are ever stored in the repository.

## Project Structure

```
Email/
├── app.py                         # Flask server and API routes
├── requirements.txt               # Python dependencies
├── scripts/
│   ├── email_fetcher.py           # Fetches latest unread email via IMAP
│   ├── email_analyzer.py          # Summarizes the email with Groq
│   └── email_spam_detection.py    # Classifies the email as spam / not spam
├── templates/
│   └── index.html                 # Single-page UI
└── static/
    ├── style.css
    └── script.js
```

## Prerequisites

- Python 3.9 or newer
- A Gmail account with **2-Step Verification** enabled and an **App Password**
- A **Groq API key**

### Getting your credentials

| Credential | Where to get it |
|---|---|
| Gmail App Password | Google Account → Security → 2-Step Verification → App passwords |
| Groq API key | [console.groq.com](https://console.groq.com) → API Keys |

> Use an App Password, **not** your normal Google password. IMAP access must be enabled for the account.

## Installation

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## Usage

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser, then:

1. Enter your Gmail address, App Password, and Groq API key, and click **Connect**.
2. Click **Fetch latest email**, **Summarize**, or **Check for spam** (or type the request in the chat box).
3. Click **Disconnect** when finished to wipe your credentials from server memory.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/credentials` | Store credentials for the current session (`email`, `app_password`, `groq_api_key`) |
| `GET` | `/api/credentials/status` | Check whether the session is connected |
| `DELETE` | `/api/credentials` | Clear stored credentials |
| `POST` | `/api/run/fetch` | Fetch the latest unread email |
| `POST` | `/api/run/summarize` | Summarize the email |
| `POST` | `/api/run/spam` | Run spam detection |

All `/api/run/*` endpoints return `{ "ok": true, "output": "..." }` on success, or `{ "ok": false, "error": "..." }` on failure.

## Security Notes

- Credentials are held only in server memory, encrypted with a Fernet key generated at process start, and tied to the browser session cookie.
- Credentials are never written to disk or logged.
- Temporary script copies exist only for the duration of a single run.
- **Never commit real credentials.** The scripts in `scripts/` must keep their placeholder values.

### Before deploying publicly

This project is intended for local use. Before exposing it to the internet:

- Set a fixed, secret `FLASK_SECRET_KEY` environment variable.
- Disable Flask debug mode (`debug=True` in `app.py`).
- Serve over HTTPS (for example behind nginx, or on a platform such as Render or Railway).
- Add rate limiting to `/api/credentials` and `/api/run/*`.
- Replace the in-process credential store with a real session store (such as Redis) if running multiple workers.

## Known Limitations

- `email_spam_detection.py` and `email_analyzer.py` import `body` from `email_fetcher.py`, so each action re-runs the fetch step.
- `email_analyzer.py` summarizes the body returned by the fetcher; if there are no unread emails, the fetch step fails with an error that is shown in the chat.
- Only Gmail (`imap.gmail.com`) is supported out of the box.
- Only the single most recent unread email is processed.

## Roadmap

- [ ] Support other IMAP providers
- [ ] Browse and select from multiple emails
- [ ] Draft replies with the LLM
- [ ] Spam classification with a confidence score and reasoning

## Tech Stack

Python · Flask · cryptography (Fernet) · imaplib · BeautifulSoup4 · Groq API · HTML / CSS / JavaScript

## Contributing

Contributions are welcome. Please open an issue to discuss major changes, then submit a pull request.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for the full license text.
