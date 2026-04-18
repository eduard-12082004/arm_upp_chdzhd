from flask import Blueprint, render_template, request, flash, redirect, session, send_file
from flask_app import db
import os
from openpyxl import Workbook
from io import BytesIO

students_bp = Blueprint('students', __name__)


@students_bp.route('/students')
def students_list():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')

    course_filter = request.args.get('course', type=int)
    shift_filter = request.args.get('shift', type=int)
    per_page = request.args.get('per_page', default=25, type=int)
    page = request.args.get('page', default=1, type=int)
    sort_by = request.args.get('sort_by', default='student_ID')
    sort_order = request.args.get('sort_order', default='asc')

    allowed_per_page = [25, 50, 100, 500, 1000]
    if per_page not in allowed_per_page:
        per_page = 25
    offset = (page - 1) * per_page

    # Допустимые поля для сортировки
    allowed_sort_fields = {
        'full_name': 's.full_name',
        'course_name': 'c.name',
        'shift_name': 'sh.name',
        'student_ID': 's.student_ID'
    }
    if sort_by not in allowed_sort_fields:
        sort_by = 'student_ID'
    sort_order_sql = 'DESC' if sort_order == 'desc' else 'ASC'

    total = db.get_students_count(course_id=course_filter, shift_id=shift_filter)
    students = db.get_students_with_details_paginated(
        course_id=course_filter,
        shift_id=shift_filter,
        limit=per_page,
        offset=offset,
        sort_by=allowed_sort_fields[sort_by],
        sort_order=sort_order_sql
    )
    courses = db.query("SELECT course_ID, name FROM courses ORDER BY name")
    shifts = db.query("SELECT shift_ID, name FROM shifts ORDER BY name")
    total_pages = (total + per_page - 1) // per_page if total > 0 else 1

    return render_template('students/students.html',
                           students=students,
                           courses=courses,
                           shifts=shifts,
                           selected_course=course_filter,
                           selected_shift=shift_filter,
                           per_page=per_page,
                           page=page,
                           total=total,
                           total_pages=total_pages,
                           allowed_per_page=allowed_per_page,
                           sort_by=sort_by,
                           sort_order=sort_order)


@students_bp.route('/students/create', methods=['POST'])
def create_student():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/students')

    personal_number = request.form.get('personal_number')
    full_name = request.form.get('full_name')
    gender = request.form.get('gender')
    course_id = request.form.get('course_id')
    shift_id = request.form.get('shift_id')
    telegram_id = request.form.get('telegram_id') or None

    if not all([personal_number, full_name, gender, course_id, shift_id]):
        flash('Заполните все обязательные поля', 'danger')
        return redirect('/students')

    # Проверка уникальности табельного номера
    if db.personal_number_exists(personal_number):
        flash(f'Студент с табельным номером {personal_number} уже существует', 'danger')
        return redirect('/students')

    user = db.get_user_by_token(session['token'])
    db.create_student(personal_number, full_name, gender, course_id, shift_id, user['user_ID'])
    if telegram_id:
        student = db.query_one(
            "SELECT student_ID FROM students WHERE personal_number = ? AND full_name = ? ORDER BY student_ID DESC",
            (personal_number, full_name))
        if student:
            db.update_student(student['student_ID'], telegram_ID=telegram_id)

    flash('Студент успешно добавлен', 'success')
    return redirect('/students')


@students_bp.route('/students/edit/<int:student_ID>', methods=['POST'])
def edit_student(student_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/students')

    personal_number = request.form.get('personal_number')
    full_name = request.form.get('full_name')
    gender = request.form.get('gender')
    course_id = request.form.get('course_id')
    shift_id = request.form.get('shift_id')
    telegram_id = request.form.get('telegram_id') or None

    # Проверка уникальности (исключая текущего студента)
    if db.personal_number_exists(personal_number, exclude_student_id=student_ID):
        flash(f'Студент с табельным номером {personal_number} уже существует', 'danger')
        return redirect('/students')

    db.update_student(student_ID,
                      personal_number=personal_number,
                      full_name=full_name,
                      gender=gender,
                      course_ID=course_id,
                      shift_ID=shift_id,
                      telegram_ID=telegram_id)
    flash('Данные студента обновлены', 'success')
    return redirect('/students')


@students_bp.route('/students/delete/<int:student_ID>')
def delete_student(student_ID):
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/students')

    db.delete_student(student_ID)
    flash('Студент удалён', 'success')
    return redirect('/students')


@students_bp.route('/students/delete_multiple', methods=['POST'])
def delete_multiple_students():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/students')

    student_ids = request.form.getlist('student_ids')
    if not student_ids:
        flash('Не выбрано ни одного студента', 'warning')
        return redirect('/students')

    for sid in student_ids:
        db.delete_student(sid)
    flash(f'Удалено студентов: {len(student_ids)}', 'success')
    return redirect('/students')


@students_bp.route('/students/import', methods=['POST'])
def import_students():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')
    if not db.is_admin():
        flash('Доступ запрещён. Требуются права администратора.', 'danger')
        return redirect('/students')

    if 'file' not in request.files:
        flash('Файл не выбран', 'danger')
        return redirect('/students')
    file = request.files['file']
    if file.filename == '':
        flash('Файл не выбран', 'danger')
        return redirect('/students')
    if not file.filename.endswith(('.xlsx', '.xls')):
        flash('Поддерживаются только файлы Excel (.xlsx, .xls)', 'danger')
        return redirect('/students')

    try:
        from openpyxl import load_workbook
        wb = load_workbook(file)
        ws = wb.active
    except Exception as e:
        flash(f'Ошибка чтения файла: {str(e)}', 'danger')
        return redirect('/students')

    headers = ['Табельный номер', 'ФИО', 'Пол (М или Ж)', 'Курс', 'Смена']
    first_row = [cell.value for cell in ws[1]]
    if not all(h in first_row for h in headers):
        flash('Неверный формат файла. Используйте шаблон.', 'danger')
        return redirect('/students')

    created = 0
    skipped = 0
    errors = []
    user = db.get_user_by_token(session['token'])

    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0] or not row[1]:
            continue
        personal_number = str(row[0]).strip()
        full_name = str(row[1]).strip()
        gender_raw = str(row[2]).strip().upper()
        gender = 'М' if gender_raw in ('М', 'МУЖСКОЙ') else 'Ж' if gender_raw in ('Ж', 'ЖЕНСКИЙ') else None
        course_name = str(row[3]).strip()
        shift_name = str(row[4]).strip()

        if not gender:
            errors.append(f'{full_name}: неверное значение пола (М или Ж)')
            continue

        course_id = db.get_course_ID_by_name(course_name)
        shift_id = db.get_shift_ID_by_name(shift_name)
        if not course_id:
            errors.append(f'{full_name}: курс "{course_name}" не найден')
            continue
        if not shift_id:
            errors.append(f'{full_name}: смена "{shift_name}" не найдена')
            continue

        if db.personal_number_exists(personal_number):
            errors.append(f'{full_name}: табельный номер {personal_number} уже существует')
            skipped += 1
            continue

        db.create_student(personal_number, full_name, gender, course_id, shift_id, user['user_ID'])
        created += 1

    flash(f'Импортировано студентов: {created}. Пропущено (дубликаты): {skipped}. Ошибок: {len(errors)}',
          'success' if not errors else 'warning')
    if errors:
        for err in errors[:5]:
            flash(err, 'danger')
    return redirect('/students')


@students_bp.route('/students/download_template')
def download_template():
    # Папка xlsx_template в корне проекта
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_path = os.path.join(base_dir, 'xlsx_template', 'import_students.xlsx')
    
    if not os.path.exists(template_path):
        flash('Файл шаблона не найден. Обратитесь к администратору.', 'danger')
        return redirect('/students')
    
    return send_file(template_path, as_attachment=True, download_name='import_students.xlsx')


@students_bp.route('/students/export')
def export_students():
    if not db.is_authenticated():
        return redirect('/login')
    if not db.is_verified():
        return redirect('/profile/unverified_profile')
    if db.restored_password():
        return redirect('/profile/recover_password')

    course_filter = request.args.get('course', type=int)
    shift_filter = request.args.get('shift', type=int)

    students = db.get_all_students_for_export(course_id=course_filter, shift_id=shift_filter)

    wb = Workbook()
    ws = wb.active
    ws.title = "Студенты"
    ws.append(['Табельный номер', 'ФИО', 'Пол', 'Курс', 'Смена', 'Telegram ID', 'Дата добавления'])

    for s in students:
        ws.append([
            s['personal_number'],
            s['full_name'],
            'Мужской' if s['gender'] == 'М' else 'Женский',
            s['course_name'],
            s['shift_name'],
            s['telegram_ID'] or '',
            s['created_at']
        ])

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(output, as_attachment=True, download_name='students_export.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')