from flask import Blueprint, render_template, redirect, flash, session, request
from flask_app import db
import secrets
from datetime import datetime
from ._functions import hash_password

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if db.is_authenticated():
        return redirect('/profile')
    
    if request.method == 'POST':      
        login = request.form.get('login')
        password = hash_password(request.form.get('password'))

        user = db.get_user_by_login(login)
        
        if not user:
            flash("Пользователь с таким логином не существует", "danger")
            return render_template('auth/login.html'), 401

        if user['password'] != password:
            flash("Неверный пароль", "danger")
            return render_template('auth/login.html'), 401

        token = secrets.token_hex(16) 

        db.update_user(
            user['user_ID'],  
            last_login_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
            forgot_password = "Нет",
            token = token)

        session['user_ID'] = user['user_ID']
        session['full_name'] = user['full_name']
        session['token'] = token
        session['is_admin'] = user['is_admin']
            
        return redirect('/profile')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    if 'token' in session:
        db.update_user(
            session['user_ID'],  
            token = None
        )
        session.clear()

    return redirect('/login')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if db.is_authenticated():  
        return redirect('/profile')
    
    if request.method == 'POST':     
        login = request.form.get('login')   
        password = hash_password(request.form.get('password'))   
        confirm_password = hash_password(request.form.get('confirm_password'))   
        full_name = request.form.get('full_name')   
        position = request.form.get('position')
        phone = request.form.get('phone')
        email = request.form.get('email')

        if db.get_user_by_login(login):
            flash("Пользователь с таким логином существует", "danger")
            return render_template('auth/register.html'), 401
        
        if password != confirm_password:
            flash("Пароли не совпадают", "danger")
            return render_template('auth/register.html'), 401
    
        db.create_user( 
            login = login, 
            password = password, 
            full_name = full_name, 
            position = position, 
            phone = phone, 
            email = email, 
            verified_profile = "Нет", 
            is_admin="not_admin"
        )

        flash("Пользователь успешно зарегистрирован. Обратитесь к администратору для верификации профиля", "success")
        return redirect('/login')

    return render_template('auth/register.html')

@auth_bp.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if db.is_authenticated():  
        return redirect('/profile')
    
    if request.method == 'POST':
        login = request.form.get('login')

        if not db.get_user_by_login(login):
            flash("Пользователь с таким логином не существует", "danger")
            return render_template('auth/forgot_password.html'), 401

        db.update_user(
            db.get_user_by_login(login)["user_ID"],  
            forgot_password = 'Да'
        )
            
        flash("Заявка отправлена. Обратитесь к администратору для сброса пароля", "success")
        return redirect('/login')
    
    return render_template('auth/forgot_password.html')





