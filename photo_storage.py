import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client


BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env", interpolate=False)


@lru_cache(maxsize=1)
def get_client():
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_SECRET_KEY", "").strip()

    if not url or not key:
        raise RuntimeError(
            "請在 .env 設定 SUPABASE_URL 和 SUPABASE_SECRET_KEY"
        )

    return create_client(url, key)


def get_bucket():
    name = os.environ.get("SUPABASE_BUCKET", "lostfound").strip()
    return get_client().storage.from_(name)


def upload_photo_bytes(filename, data):
    return get_bucket().upload(
        path=filename,
        file=data,
        file_options={
            "content-type": "image/jpeg",
            "upsert": "false",
        },
    )


def download_photo_bytes(filename):
    return get_bucket().download(filename)


def delete_photo(filename):
    return get_bucket().remove([filename])

def photo_response(filename, blurred=False):
    from io import BytesIO

    from flask import abort, send_file
    from PIL import Image, ImageFilter

    try:
        data = download_photo_bytes(filename)
    except Exception:
        abort(
            502,
            description="目前無法讀取雲端照片，請稍後再試",
        )

    if blurred:
        try:
            with Image.open(BytesIO(data)) as image:
                preview = image.convert("RGB")
                preview.thumbnail((400, 400))
                preview = preview.filter(
                    ImageFilter.GaussianBlur(radius=12)
                )

                buffer = BytesIO()
                preview.save(buffer, "JPEG", quality=80)
                data = buffer.getvalue()

        except (
            OSError,
            ValueError,
            Image.DecompressionBombError,
        ):
            abort(502, description="雲端照片格式無法讀取")

    response = send_file(
        BytesIO(data),
        mimetype="image/jpeg",
        max_age=0,
        etag=False,
    )

    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"

    return response