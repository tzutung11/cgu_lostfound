"""Separate admin app: python admin_app.py -> http://127.0.0.1:5001"""
import os
import hmac
from datetime import datetime
from flask import render_template, request, redirect, url_for, flash, session, abort, send_from_directory
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from common import create_app, UPLOAD_DIR
from models import db, FoundItem, Claim, Notification, notify
from photo_storage import photo_response

app = create_app('admin_templates', 'cgu_admin_session')
limiter = Limiter(get_remote_address, app=app, default_limits=[])

def require_admin():
    if session.get('admin') is not True:
        abort(403)

@app.route('/')
def root():
    return redirect(url_for('admin') if session.get('admin') else url_for('admin_login'))

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit('5 per minute', methods=['POST'])
def admin_login():
    if request.method == 'POST':
        configured = os.getenv('ADMIN_PASSWORD', '')
        supplied = request.form.get('password', '')
        if configured and hmac.compare_digest(supplied, configured):
            session.clear()
            session['admin'] = True
            session.permanent = False
            return redirect(url_for('admin'))
        flash('密碼錯誤或尚未設定管理員密碼', 'danger')
    return render_template('login.html')

@app.route('/logout', methods=['POST'])
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/admin')
def admin():
    require_admin()
    return render_template('admin.html', items=FoundItem.query.order_by(FoundItem.id.desc()).all(), claims=Claim.query.order_by(Claim.id.desc()).all(), notifications=Notification.query.order_by(Notification.id.desc()).limit(100).all())

@app.route("/uploads/<filename>")
def uploaded(filename):
    require_admin()
    FoundItem.query.filter_by(
        image=filename
    ).first_or_404()
    return photo_response(filename)

@app.route('/admin/item/<int:item_id>/<action>', methods=['POST'])
def review_item(item_id, action):
    require_admin()
    item = db.get_or_404(FoundItem, item_id)
    if action == 'publish' and item.status == '待審核':
        item.status = '已公告'
        item.published_at = datetime.now()
    elif action == 'reject' and item.status == '待審核':
        item.status = '已退件'
        item.review_note = request.form.get('reason', '').strip() or '資料不完整'
        notify(item.finder, f'物品 FI{item.id:05d} 登記被退回：{item.review_note}')
    elif action == 'extend' and item.status == '逾期' and not item.extended:
        item.extended = True
        item.status = '已公告'
    else:
        abort(400)
    db.session.commit()
    return redirect(url_for('admin'))

@app.route('/admin/claim/<int:claim_id>/<action>', methods=['POST'])
def review_claim(claim_id, action):
    require_admin()
    c = db.get_or_404(Claim, claim_id)
    item = c.item
    if c.status == '審核中' and item.status == '認領審核中':
        if action == 'approve':
            if request.form.get('matched', type=int, default=0) < 2:
                flash('核准至少需要兩項特徵吻合', 'danger')
                return redirect(url_for('admin'))
            c.status, item.status = '已核准', '待取回'
            c.decision_note = '至少兩項特徵吻合'
        elif action == 'reject':
            reason = request.form.get('reason', '').strip()
            if not reason:
                abort(400)
            c.status, item.status = '已駁回', '已公告'
            c.decision_note = reason
        else:
            abort(400)
        c.reviewed_at = datetime.now()
        notify(c.email, f'認領申請 CR{c.id:05d}：{c.status}。{c.decision_note}')
    elif action == 'collect' and c.status == '已核准' and item.status == '待取回':
        c.status, item.status = '已領取', '已認領'
        c.collected_at = datetime.now()
    else:
        abort(400)
    db.session.commit()
    return redirect(url_for('admin'))

@app.route('/admin/check-overdue', methods=['POST'])
def check_overdue():
    require_admin()
    try:
        today = datetime.fromisoformat(request.form.get('test_date')) if request.form.get('test_date') else datetime.now()
    except ValueError:
        abort(400)
    count = 0
    for item in FoundItem.query.filter_by(status='已公告').all():
        if item.published_at and (today - item.published_at).days > (45 if item.extended else 30):
            item.status = '逾期'
            notify('管理員', f'物品 FI{item.id:05d} 已逾期，請處理')
            count += 1
    db.session.commit()
    flash(f'逾期檢查完成：{count} 筆已標記逾期。', 'success')
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('ADMIN_PORT', '5001')), debug=False)
