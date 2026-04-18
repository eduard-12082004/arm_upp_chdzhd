from flask import Blueprint, render_template, flash, redirect, session, request
from flask_app import db

structure_bp = Blueprint('structure', __name__)


@structure_bp.route('/structure')
def structure():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')

    courses = db.query("SELECT * FROM courses ORDER BY course_ID")
    shifts = db.query("SELECT * FROM shifts ORDER BY shift_ID")
    positions = db.query("""
        SELECT p.*, c.name as course_name 
        FROM positions p
        JOIN courses c ON p.course_ID = c.course_ID
        ORDER BY p.position_ID
    """)
    all_courses = db.query("SELECT course_ID, name FROM courses ORDER BY name")
    return render_template('structure/structure.html',
                           courses=courses,
                           shifts=shifts,
                           positions=positions,
                           all_courses=all_courses)

# ---------- КУРСЫ ----------
@structure_bp.route('/structure/course/create', methods=['POST'])
def create_course():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    name = request.form.get('name')
    user_ID = db.get_user_by_token(session['token'])['user_ID']
    db.create_course(name, user_ID)

    flash('Курс успешно создан', 'success')
    return redirect('/structure')

@structure_bp.route('/structure/course/edit/<int:course_ID>', methods=['POST'])
def edit_course(course_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    name = request.form.get('name')
    db.update_course(course_ID, name=name)

    flash('Курс обновлён', 'success')
    return redirect('/structure')

@structure_bp.route('/structure/course/delete/<int:course_ID>')
def delete_course(course_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    try:
        db.delete_course(course_ID)
        flash('Курс удалён', 'success')
    except Exception as e:
        flash('Нельзя удалить курс, к которому привязаны должности или студенты', 'danger')
    return redirect('/structure')

# ---------- СМЕНЫ ----------
@structure_bp.route('/structure/shift/create', methods=['POST'])
def create_shift():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')
    
    name = request.form.get('name')
    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')
    user_ID = db.get_user_by_token(session['token'])['user_ID']
    db.create_shift(name, start_date, end_date, user_ID)

    flash('Смена успешно создана', 'success')
    return redirect('/structure')

@structure_bp.route('/structure/shift/edit/<int:shift_ID>', methods=['POST'])
def edit_shift(shift_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    name = request.form.get('name')
    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')
    if not name or not start_date or not end_date:
        flash('Все поля обязательны', 'danger')
        return redirect('/structure')

    db.update_shift(shift_ID, name=name, start_date=start_date, end_date=end_date)
    flash('Смена обновлена', 'success')
    return redirect('/structure')

@structure_bp.route('/structure/shift/delete/<int:shift_ID>')
def delete_shift(shift_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    try:
        db.delete_shift(shift_ID)
        flash('Смена удалена', 'success')
    except Exception:
        flash('Нельзя удалить смену, к которой привязаны студенты или записи журнала', 'danger')
    return redirect('/structure')

# ---------- ДОЛЖНОСТИ ----------
@structure_bp.route('/structure/position/create', methods=['POST'])
def create_position():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    name = request.form.get('name')
    description = request.form.get('description')
    course_id = request.form.get('course_id')
    min_students = request.form.get('min_number_of_students')
    max_students = request.form.get('max_number_of_students')
    priority = request.form.get('priority')

    try:
        min_students = int(min_students)
        max_students = int(max_students)
        if min_students < 0 or max_students < 0 or min_students > max_students:
            raise ValueError
    except ValueError:
        flash('Некорректные значения min/max студентов', 'danger')
        return redirect('/structure')   

    # priority = 'Да' if priority == 'Да' else 'Нет'
    user = db.get_user_by_token(session['token'])
    db.create_position(name, description or '', course_id, min_students, max_students, priority, user['user_ID'])
    
    flash('Должность успешно создана', 'success')
    return redirect('/structure')   

@structure_bp.route('/structure/position/edit/<int:position_ID>', methods=['POST'])
def edit_position(position_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    name = request.form.get('name')
    description = request.form.get('description')
    course_id = request.form.get('course_id')
    min_students = request.form.get('min_number_of_students')
    max_students = request.form.get('max_number_of_students')
    priority = request.form.get('priority')

    try:
        min_students = int(min_students)
        max_students = int(max_students)
        if min_students < 0 or max_students < 0 or min_students > max_students:
            raise ValueError
    except ValueError:
        flash('Некорректные значения min/max студентов', 'danger')
        return redirect('/structure')

    # priority = 'Да' if priority == 'Да' else 'Нет'
    db.update_position(position_ID,
                       name=name,
                       description=description,
                       course_ID=course_id,
                       min_number_of_students=min_students,
                       max_number_of_students=max_students,
                       priority=priority)
    flash('Должность обновлена', 'success')
    return redirect('/structure')

@structure_bp.route('/structure/position/delete/<int:position_ID>')
def delete_position(position_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/structure')

    try:
        db.delete_position(position_ID)
        flash('Должность удалена', 'success')
    except Exception:
        flash('Нельзя удалить должность, на которую есть ссылки в журнале', 'danger')

    return redirect('/structure')