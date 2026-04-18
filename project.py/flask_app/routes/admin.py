from flask import Blueprint, render_template, redirect, flash
from flask_app import db
from flask_app._config import TEMP_PASSWORD
from ._functions import hash_password

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin/admin-panel', methods=['GET', 'POST'])
def admin_panel():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        return redirect('/profile')
    
    users = db.query(
        "SELECT * FROM users ORDER BY registration_date DESC"
    )

    return render_template('admin/admin-panel.html', users=users)


@admin_bp.route('/admin/verify_user/<int:user_ID>')
def verify_user(user_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        return redirect('/profile')
    
    full_name = db.get_user_by_ID(user_ID)["full_name"]
    db.update_user(
            user_ID,  
            verified_profile = 'Да'
    )

    flash(f'Пользователь {full_name} успешно верифицирован', 'success')
    return redirect('/admin/admin-panel')


@admin_bp.route('/admin/reset_password/<int:user_ID>')
def reset_password(user_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        return redirect('/profile')
    
    password = TEMP_PASSWORD
    hashed_password = hash_password(password)

    db.update_user(
            user_ID,  
            password = hashed_password,
            restored_password = 'Да', 
            forgot_password = 'Нет',
            token = None
    )

    flash(f'Пароль сброшен. Временный пароль: {password}', 'warning')
    return redirect('/admin/admin-panel')


@admin_bp.route('/admin/toggle_admin/<int:user_ID>')
def toggle_admin(user_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        return redirect('/profile')
    
    user_status = db.get_user_by_ID(user_ID)["is_admin"]
    new_status = 'not_admin' if user_status == 'admin' else 'admin'

    db.update_user(
            user_ID,  
            is_admin = new_status
    )
    
    flash('Права пользователя изменены', 'info')
    return redirect('/admin/admin-panel')


@admin_bp.route('/admin/delete_user/<int:user_ID>')
def delete_user(user_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        return redirect('/profile')
    
    full_name = db.get_user_by_ID(user_ID)["full_name"]
    db.delete_user(user_ID)

    flash(f"Пользователь {full_name} удалён", "danger")
    return redirect('/admin/admin-panel')

