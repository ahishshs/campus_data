from flask import Blueprint, request, jsonify
from config import get_db

course_bp = Blueprint('course', __name__, url_prefix='/api/courses')


@course_bp.route('/', methods=['GET'])
def get_courses():
    """查询所有课程（关联开课学院）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''SELECT co.*, c.college_name
                     FROM course co
                     LEFT JOIN college c ON co.college_id = c.college_id
                     ORDER BY co.course_id'''
            cursor.execute(sql)
            results = cursor.fetchall()
        return jsonify({'code': 200, 'data': results, 'msg': 'success'})
    finally:
        conn.close()


@course_bp.route('/<int:course_id>', methods=['GET'])
def get_course(course_id):
    """查询单个课程"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''SELECT co.*, c.college_name
                     FROM course co
                     LEFT JOIN college c ON co.college_id = c.college_id
                     WHERE co.course_id = %s'''
            cursor.execute(sql, (course_id,))
            result = cursor.fetchone()
        if result:
            return jsonify({'code': 200, 'data': result, 'msg': 'success'})
        return jsonify({'code': 404, 'msg': '课程不存在'}), 404
    finally:
        conn.close()


@course_bp.route('/', methods=['POST'])
def create_course():
    """新增课程"""
    data = request.get_json()
    if not data or not data.get('course_no') or not data.get('course_name'):
        return jsonify({'code': 400, 'msg': '课程编号和名称不能为空'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''INSERT INTO course
                     (course_no, course_name, credits, course_hours,
                      course_type, teacher_name, college_id)
                     VALUES (%s, %s, %s, %s, %s, %s, %s)'''
            cursor.execute(sql, (
                data['course_no'],
                data['course_name'],
                data.get('credits'),
                data.get('course_hours'),
                data.get('course_type', 1),
                data.get('teacher_name'),
                data.get('college_id'),
            ))
        conn.commit()
        return jsonify({'code': 201, 'msg': '创建成功', 'id': cursor.lastrowid}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': str(e)}), 500
    finally:
        conn.close()


@course_bp.route('/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    """更新课程"""
    data = request.get_json()
    if not data:
        return jsonify({'code': 400, 'msg': '请求数据为空'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''UPDATE course SET course_no=%s, course_name=%s, credits=%s,
                     course_hours=%s, course_type=%s, teacher_name=%s,
                     college_id=%s WHERE course_id=%s'''
            cursor.execute(sql, (
                data.get('course_no'),
                data.get('course_name'),
                data.get('credits'),
                data.get('course_hours'),
                data.get('course_type', 1),
                data.get('teacher_name'),
                data.get('college_id'),
                course_id,
            ))
        conn.commit()
        if cursor.rowcount == 0:
            return jsonify({'code': 404, 'msg': '课程不存在'}), 404
        return jsonify({'code': 200, 'msg': '更新成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': str(e)}), 500
    finally:
        conn.close()


@course_bp.route('/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    """删除课程"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('DELETE FROM course WHERE course_id = %s', (course_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return jsonify({'code': 404, 'msg': '课程不存在'}), 404
        return jsonify({'code': 200, 'msg': '删除成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'code': 500, 'msg': str(e)}), 500
    finally:
        conn.close()
