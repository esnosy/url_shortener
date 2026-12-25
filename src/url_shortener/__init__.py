import os
from hashlib import sha256

import validators
from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import select

from .models import URL, Base

load_dotenv()

BASE62_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
HOSTNAME = os.environ["HOSTNAME"]


def encode_base62(num: int) -> str:
    if num < 0:
        raise ValueError("num must be non-negative")
    if num == 0:
        return BASE62_ALPHABET[0]

    chars: list[str] = []
    while num > 0:
        num, rem = divmod(num, 62)
        chars.append(BASE62_ALPHABET[rem])

    return "".join(reversed(chars))


db = SQLAlchemy(model_class=Base)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DB_URI"]
db.init_app(app)

with app.app_context():
    db.create_all()

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/shorten")
@limiter.limit("1/second", override_defaults=False)
def shorten():
    url = request.form.get("url")
    if url is None:
        return redirect(url_for("error"))
    url_lower = url.lower()
    if not url_lower.startswith("https://") or not url_lower.startswith("http://"):
        url = "https://" + url
    if not validators.url(
        url, validate_scheme=lambda scheme: scheme in ("http", "https")
    ):
        return redirect(url_for("error"))

    full_form_hash = sha256(url.encode("utf-8")).hexdigest()
    stmt = select(URL).where(URL.full_form_hash == full_form_hash)
    url_row = db.session.scalar(stmt)
    if url_row is None:
        url_row = URL(full_form_hash=full_form_hash, full_form=url)
        db.session.add(url_row)
        db.session.flush()
        url_row.short_form = encode_base62(url_row.id)
        db.session.commit()
    return render_template("result.html", short_url=f"{HOSTNAME}/{url_row.short_form}")


@app.get("/error")
def error():
    return render_template("error.html")


@app.get("/<short_form>")
def get_url(short_form: str):
    stmt = select(URL).where(URL.short_form == short_form)
    url = db.session.scalar(stmt)
    if url is None:
        abort(404)
    return redirect(url.full_form)


def main():
    app.run(debug=True)
