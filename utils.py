import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from pypdf import PdfReader


load_dotenv()

AUTH_DB_PATH = Path(__file__).resolve().with_name("accounts.db")
PASSWORD_HASH_ITERATIONS = 600_000
EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}"
)


def initialize_auth_db():
    # Keep account records on disk so they survive normal app restarts.
    with closing(sqlite3.connect(str(AUTH_DB_PATH), timeout=10)) as connection:
        with connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )


def validate_email(email):
    normalized_email = str(email or "").strip().lower()
    if len(normalized_email) > 254:
        return False
    local_part = normalized_email.split("@", 1)[0]
    return (
        len(local_part) <= 64
        and not local_part.startswith(".")
        and not local_part.endswith(".")
        and ".." not in local_part
        and EMAIL_PATTERN.fullmatch(normalized_email) is not None
    )


def validate_password(password):
    if not isinstance(password, str):
        return "Enter a password."
    if len(password) < 12:
        return "Use a password with at least 12 characters."
    if len(password) > 128:
        return "Use a password with no more than 128 characters."
    return None


def _hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )
    return "pbkdf2_sha256${}${}${}".format(
        PASSWORD_HASH_ITERATIONS,
        salt.hex(),
        password_hash.hex(),
    )


def _password_matches(password, encoded_hash):
    try:
        algorithm, iterations_text, salt_text, expected_text = encoded_hash.split("$")
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_text)
        expected_hash = bytes.fromhex(expected_text)
    except (AttributeError, TypeError, ValueError):
        return False
    if (
        algorithm != "pbkdf2_sha256"
        or iterations < 100_000
        or iterations > 1_000_000
        or len(salt) != 16
        or len(expected_hash) != 32
    ):
        return False
    actual_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_hash, expected_hash)


def create_account(name, email, password):
    cleaned_name = str(name or "").strip()
    normalized_email = str(email or "").strip().lower()
    if not cleaned_name or len(cleaned_name) > 80:
        return False, "Enter a name between 1 and 80 characters."
    if not validate_email(normalized_email):
        return False, "Enter a valid email address."
    password_error = validate_password(password)
    if password_error:
        return False, password_error

    password_hash = _hash_password(password)
    try:
        initialize_auth_db()
        with closing(sqlite3.connect(str(AUTH_DB_PATH), timeout=10)) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (cleaned_name, normalized_email, password_hash),
                )
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists. Please log in."
    except sqlite3.Error:
        return False, "We couldn't save your account right now. Please try again."
    return True, "Account created."


def authenticate_account(email, password):
    normalized_email = str(email or "").strip().lower()
    if not validate_email(normalized_email) or not isinstance(password, str) or not password:
        return None, "Email or password is incorrect."
    try:
        initialize_auth_db()
        with closing(sqlite3.connect(str(AUTH_DB_PATH), timeout=10)) as connection:
            row = connection.execute(
                "SELECT id, name, email, password_hash FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()
    except sqlite3.Error:
        return None, "Sign-in is temporarily unavailable. Please try again."
    if row is None or not _password_matches(password, row[3]):
        return None, "Email or password is incorrect."
    return {"id": row[0], "name": row[1], "email": row[2]}, None


def get_key(name):
    # Find a key in the local environment or in Streamlit deployment secrets.
    value = os.getenv(name)
    if value:
        return value
    try:
        secret_value = st.secrets[name]
        if secret_value:
            return secret_value
    except Exception:
        pass
    raise Exception("A required API key is missing. Open your .env file, add " + name + ", and restart the app.")


def clean_one_line(text, max_length):
    # Remove extra whitespace and line breaks before text is used in prompts or API fields.
    if text is None:
        return ""
    clean = " ".join(str(text).split())
    return clean[:max_length]


def read_resume(uploaded_file):
    # Read the uploaded PDF from memory and return a bounded piece of resume text.
    try:
        if not uploaded_file.name.lower().endswith(".pdf"):
            raise Exception("That file is not a PDF. Please upload your resume as a .pdf file.")
        reader = PdfReader(uploaded_file)
        if reader.is_encrypted:
            raise Exception("I couldn't open this PDF. It may be damaged or password-protected. Please try another file.")
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        text = clean_one_line("\n".join(pages), 6000)
    except Exception as error:
        message = str(error)
        if message == "That file is not a PDF. Please upload your resume as a .pdf file.":
            raise Exception(message)
        if message.startswith("I couldn't open"):
            raise Exception(message)
        raise Exception("I couldn't open this PDF. It may be damaged or password-protected. Please try another file.")
    if len(text) < 100:
        raise Exception("I couldn't find any text in this PDF. It may be a scanned picture. Please upload a PDF where you can select and copy the text.")
    return text
