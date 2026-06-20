"""Small, focused helper functions shared across route modules."""

import os
import re
import math
import unicodedata
from datetime import datetime

from flask import current_app
from werkzeug.utils import secure_filename


def slugify(text, max_length=240):
    """Turn arbitrary text into a clean, URL-safe slug."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[-\s]+", "-", text)
    return text[:max_length].strip("-") or "post"


def unique_slug(base_text, model, slug_field="slug", exclude_id=None):
    """Generate a slug guaranteed to be unique for the given model/column."""
    base = slugify(base_text)
    slug = base
    counter = 1
    while True:
        query = model.query.filter(getattr(model, slug_field) == slug)
        if exclude_id is not None:
            query = query.filter(model.id != exclude_id)
        if query.first() is None:
            return slug
        counter += 1
        slug = f"{base}-{counter}"


def estimate_reading_time(html_content, words_per_minute=200):
    """Strip HTML tags and estimate reading time in whole minutes (min 1)."""
    text = re.sub(r"<[^>]+>", " ", html_content or "")
    word_count = len(text.split())
    minutes = max(1, math.ceil(word_count / words_per_minute))
    return minutes


def allowed_file(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_uploaded_image(file_storage, subfolder="posts"):
    """Save an uploaded image to static/uploads/<subfolder> and return its relative URL."""
    if not file_storage or not file_storage.filename:
        return None
    if not allowed_file(file_storage.filename):
        raise ValueError("Unsupported file type. Please upload a PNG, JPG, GIF, or WEBP image.")

    safe_name = secure_filename(file_storage.filename)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    final_name = f"{timestamp}_{safe_name}"

    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(folder, exist_ok=True)
    file_storage.save(os.path.join(folder, final_name))

    return f"/static/uploads/{subfolder}/{final_name}"


def time_ago(dt):
    """Human-friendly relative time, e.g. '3 hours ago'."""
    if dt is None:
        return ""
    now = datetime.utcnow()
    diff = now - dt
    seconds = diff.total_seconds()

    if seconds < 60:
        return "just now"
    minutes = seconds / 60
    if minutes < 60:
        return f"{int(minutes)}m ago"
    hours = minutes / 60
    if hours < 24:
        return f"{int(hours)}h ago"
    days = hours / 24
    if days < 7:
        return f"{int(days)}d ago"
    weeks = days / 7
    if weeks < 4:
        return f"{int(weeks)}w ago"
    months = days / 30
    if months < 12:
        return f"{int(months)}mo ago"
    years = days / 365
    return f"{int(years)}y ago"


def excerpt_from_html(html_content, length=180):
    text = re.sub(r"<[^>]+>", " ", html_content or "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= length:
        return text
    return text[:length].rsplit(" ", 1)[0] + "…"
