"""Student/public app: python app.py -> http://127.0.0.1:5000"""
import os
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
from flask import render_template, request, redirect, url_for, flash, send_from_directory, abort
from sqlalchemy.exc import IntegrityError
from common import create_app, UPLOAD_DIR
from models import db, FoundItem, Claim, CATEGORIES, notify
from io import BytesIO
from photo_storage import (
    upload_photo_bytes,
    delete_photo,
    photo_response,
)
app = create_app('public_templates', 'cgu_public_session')

def upload_photo(file):
    if not file or not file.filename:
        raise ValueError("請上傳一張照片")

    if Path(file.filename).suffix.lower() not in {
        ".jpg", ".jpeg", ".png", ".webp"
    }:
        raise ValueError("照片僅接受 JPG、PNG 或 WEBP")

    try:
        image = Image.open(file.stream)
        image.verify()
        file.stream.seek(0)

        with Image.open(file.stream) as image:
            image.thumbnail((1600, 1600))

            buffer = BytesIO()
            image.convert("RGB").save(
                buffer, "JPEG", quality=85
            )

        data = buffer.getvalue()

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ):
        raise ValueError("照片檔案無效") from None

    filename = f"{uuid4().hex}.jpg"

    try:
        upload_photo_bytes(filename, data)
    except Exception:
        raise ValueError(
            "照片上傳失敗，請稍後重試或檢查雲端設定"
        ) from None

    return filename

@app.route('/')
def home():
    query = FoundItem.query.filter(FoundItem.status.in_(['已公告', '逾期']))
    category = request.args.get('category', '')
    location = request.args.get('location', '').strip()
    start, end = request.args.get('start', ''), request.args.get('end', '')
    if category in CATEGORIES:
        query = query.filter_by(category=category)
    if location:
        query = query.filter(FoundItem.location.contains(location))
    try:
        if start:
            query = query.filter(FoundItem.found_at >= datetime.strptime(start, '%Y-%m-%d'))
        if end:
            query = query.filter(FoundItem.found_at < datetime.strptime(end, '%Y-%m-%d') + timedelta(days=1))
    except ValueError:
        flash('日期格式錯誤', 'warning')
    return render_template('index.html', items=query.order_by(FoundItem.id.desc()).all(), categories=CATEGORIES)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            category = request.form.get('category', '')
            if category not in CATEGORIES:
                raise ValueError('請選擇有效類別')
            found_at = datetime.fromisoformat(request.form.get('found_at', ''))
            values = {k: request.form.get(k, '').strip() for k in ('name', 'location', 'description', 'finder')}
            if not all(values.values()):
                raise ValueError('請填寫所有必填欄位')
            filename = upload_photo(request.files.get('photo'))
            try:
                item = FoundItem(category=category, found_at=found_at, image=filename, **values)
                db.session.add(item)
                db.session.commit()
            except Exception:
                db.session.rollback()
                try:
                    delete_photo(filename)
                except Exception:
                    app.logger.warning("清理未完成登記的雲端照片失敗")
                raise
            flash(f'登記成功！紀錄編號 FI{item.id:05d}，目前待管理員審核。', 'success')
            return redirect(url_for('home'))
        except (ValueError, OverflowError) as exc:
            flash(str(exc), 'danger')
    return render_template('register.html', categories=CATEGORIES)

@app.route('/uploads/<filename>')
def uploaded(filename):
    item = FoundItem.query.filter_by(
        image=filename
    ).first_or_404()
    if item.status not in ("已公告", "逾期"):
        abort(404)
    return photo_response(filename, blurred=True)
@app.route('/item/<int:item_id>')
def detail(item_id):
    item = db.get_or_404(FoundItem, item_id)
    if item.status not in ('已公告', '逾期'):
        abort(404)
    pending = Claim.query.filter_by(item_id=item.id, status='審核中').first()
    return render_template('detail.html', item=item, pending=pending)

@app.route('/item/<int:item_id>/claim', methods=['POST'])
def claim(item_id):
    item = db.get_or_404(FoundItem, item_id)
    if item.status not in ('已公告', '逾期'):
        abort(400)
    data = {k: request.form.get(k, '').strip() for k in ('claimant', 'email', 'feature1', 'feature2', 'note')}
    if not all(data[k] for k in ('claimant', 'email', 'feature1', 'feature2')) or data['feature1'] == data['feature2']:
        flash('請提供姓名、Email 及兩項不同的物品特徵', 'danger')
        return redirect(url_for('detail', item_id=item_id))
    try:
        db.session.add(Claim(item_id=item.id, **data))
        db.session.flush()
        item.status = '認領審核中'
        notify('管理員', f'物品 FI{item.id:05d} 有新的認領申請')
        db.session.commit()
        flash('認領申請已送出，狀態：審核中。', 'success')
    except IntegrityError:
        db.session.rollback()
        flash('此物品已有認領申請審核中，暫時無法再次申請。', 'warning')
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('PUBLIC_PORT', '5000')), debug=False)
