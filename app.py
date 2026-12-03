"""
Email AI Assistant — backend
-----------------------------
This server NEVER edits the user's original scripts in /scripts.
For every run, it makes an in-memory copy of the needed script(s),
swaps the placeholder strings (YOUR_EMAIL / YOUR_APP_PASSWORD / YOUR_API_KEY)
for the credentials the user submitted, writes that copy to a throwaway
temp directory, executes it with the current Python interpreter, captures
stdout, and immediately deletes the temp directory. Nothing is persisted
to disk. Credentials live only in the server's encrypted in-memory session
store for the lifetime of the browser session.
"""

import os
import sys
import uuid
import shutil
import tempfile
import subprocess
from pathlib import Path

from flask import Flask, request, jsonify, session, render_template
from cryptography.fernet import Fernet

BASE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = BASE_DIR / "scripts"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(32))

# Key used only to encrypt credentials while they sit in the server-side
# session store. Generated fresh each process start (in-memory only).
FERNET_KEY = Fernet.generate_key()
_fernet = Fernet(FERNET_KEY)

# In-memory store: { session_id: encrypted_blob }
# Nothing here ever touches disk.
_CRED_STORE = {}

PLACEHOLDERS = {
    "email": "YOUR_EMAIL",
    "app_password": "YOUR_APP_PASSWORD",
    "groq_api_key": "YOUR_API_KEY",
}

SCRIPT_FILES = {
    "fetch": "email_fetcher.py",
    "summarize": "email_analyzer.py",
    "spam": "email_spam_detection.py",
}


def _get_session_id():
    if "sid" not in session:
        session["sid"] = uuid.uuid4().hex
    return session["sid"]


def _save_credentials(email, app_password, groq_api_key):
    import json
    payload = json.dumps(
        {"email": email, "app_password": app_password, "groq_api_key": groq_api_key}
    ).encode()
    token = _fernet.encrypt(payload)
    _CRED_STORE[_get_session_id()] = token


def _load_credentials():
    import json
    token = _CRED_STORE.get(_get_session_id())
    if not token:
        return None
    return json.loads(_fernet.decrypt(token).decode())


def _build_temp_script(original_filename, creds, dest_dir):
    """Copy a script into dest_dir, substituting credential placeholders only.
    No other line of the file is touched."""
    src = SCRIPTS_DIR / original_filename
    text = src.read_text()
    text = text.replace(PLACEHOLDERS["email"], creds["email"])
    text = text.replace(PLACEHOLDERS["app_password"], creds["app_password"])
    text = text.replace(PLACEHOLDERS["groq_api_key"], creds["groq_api_key"])
    out_path = Path(dest_dir) / original_filename
    out_path.write_text(text)
    return out_path


def _run_script(target_key, creds):
    """Run one of the three scripts in an isolated temp dir, substituting
    creds in every script file that gets placed there (some scripts import
    another script as a module, e.g. spam detection imports the fetcher)."""
    tmp_dir = tempfile.mkdtemp(prefix="email_ai_")
    try:
        # Always stage the fetcher too, since spam_detection imports it.
        _build_temp_script("email_fetcher.py", creds, tmp_dir)
        if target_key != "fetch":
            _build_temp_script(SCRIPT_FILES[target_key], creds, tmp_dir)

        target_path = Path(tmp_dir) / SCRIPT_FILES[target_key]
        result = subprocess.run(
            [sys.executable, str(target_path)],
            cwd=tmp_dir,
            capture_output=True,
            text=True,
            timeout=45,
        )
        return result
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/credentials", methods=["POST"])
def set_credentials():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    app_password = (data.get("app_password") or "").strip()
    groq_api_key = (data.get("groq_api_key") or "").strip()

    if not email or not app_password or not groq_api_key:
        return jsonify({"ok": False, "error": "All three fields are required."}), 400

    _save_credentials(email, app_password, groq_api_key)
    return jsonify({"ok": True})


@app.route("/api/credentials/status", methods=["GET"])
def credentials_status():
    return jsonify({"connected": _load_credentials() is not None})


@app.route("/api/credentials", methods=["DELETE"])
def clear_credentials():
    _CRED_STORE.pop(session.get("sid"), None)
    return jsonify({"ok": True})


def _run_and_respond(target_key, label):
    creds = _load_credentials()
    if not creds:
        return jsonify({"ok": False, "error": "Not connected. Add your credentials first."}), 401

    try:
        result = _run_script(target_key, creds)
    except subprocess.TimeoutExpired:
        return jsonify({"ok": False, "error": f"{label} timed out."}), 504

    if result.returncode != 0:
        # Surface the script's own error output, not a generic 500.
        return jsonify({
            "ok": False,
            "error": result.stderr.strip()[-1500:] or f"{label} failed.",
        }), 200

    return jsonify({"ok": True, "output": result.stdout.strip()})


@app.route("/api/run/fetch", methods=["POST"])
def run_fetch():
    return _run_and_respond("fetch", "Fetching the latest email")


@app.route("/api/run/summarize", methods=["POST"])
def run_summarize():
    return _run_and_respond("summarize", "Summarizing the email")


@app.route("/api/run/spam", methods=["POST"])
def run_spam():
    return _run_and_respond("spam", "Running spam detection")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
