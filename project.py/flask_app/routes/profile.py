from flask import Blueprint, render_template, redirect, flash, session, request
from flask_app import db
from ._functions import hash_password

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/profile')
def profile():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    
    user = db.get_user_by_token(session['token'])

    return render_template('profile/profile.html', user = user)

@profile_bp.route('/profile/unverified_profile')
def unverified_profile():
    if not db.is_authenticated():
        return redirect('/login')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if db.is_verified():
        return redirect('/profile')
        
    flash("Профиль не подтвержден. Обратитесь к администратору", "danger")
    return render_template('profile/unverified_profile.html')

@profile_bp.route('/profile/recover_password', methods=['GET', 'POST'])
def recover_password():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if not db.restored_password():
        return redirect('/profile')
    
    if request.method == 'POST':
        password = hash_password(request.form.get('password'))
        confirm_password = hash_password(request.form.get('confirm_password'))

        if password != confirm_password:
            flash("Пароли не совпадают", "danger")
            return render_template('profile/recover_password.html'), 401

        db.update_user(
            session['user_ID'],  
            password = password,
            restored_password = "Нет",
            verified_profile = "Нет"
        )
        
        return redirect('/profile/unverified_profile')
    
    return render_template('profile/recover_password.html')

@profile_bp.route('/profile/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    
    user = db.get_user_by_token(session['token'])
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        position = request.form.get('position')
                
        db.update_user(
            user['user_ID'],
            full_name=full_name,
            phone=phone,
            email=email,
            position=position,
        )
        
        flash("Профиль успешно обновлен", "success")
        return redirect('/profile')
    
    return redirect('/profile')

@profile_bp.route('/profile/change_password', methods=['POST'])
def change_password():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    
    user = db.get_user_by_token(session['token'])
    
    current_password = hash_password(request.form.get('current_password'))
    new_password = hash_password(request.form.get('new_password'))
    confirm_password = hash_password(request.form.get('confirm_password'))
    
    if current_password != user['password']:
        flash("Текущий пароль указан неверно", "danger")
        return redirect('/profile')
    
    if new_password != confirm_password:
        flash("Пароли не совпадают", "danger")
        return redirect('/profile')
    
    if new_password == current_password:
        flash("Новый пароль должен отличаться от текущего", "danger")
        return redirect('/profile')
    
    db.update_user(
        user['user_ID'],
        password=new_password,
    )
    
    flash("Пароль успешно изменен", "success")
    return redirect('/profile')