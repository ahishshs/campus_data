from flask import Blueprint, request, jsonify
from config import get_db

student_bp = Blueprint('student', __name__, url_prefix='/api/students')


def _ok(data=None, msg='success', code=200, http_status=200):
    """统一的成功响应构造"""
    return jsonify({'code': code, 'data': data, 'msg': msg}), http_status


def _err(msg, code=400, http_status=None):
    """统一的错误响应构造"""
    if http_status is None:
        http_status = code if 400 <= code < 600 else 500
    return jsonify({'code': code, 'msg': msg}), http_status


@student_bp.route('/', methods=['GET'])
def get_students():
    """查询学生列表（支持关键字搜索、学院筛选与分页）

    Query 参数：
      - keyword:        模糊匹配学号 / 姓名
      - college_id:     按学院筛选
      - gender:         按性别筛选（1-男，2-女）
      - page (int):     页码，默认 1
      - page_size(int): 每页条数，默认 20，最大 200
    """
    # --- 参数解析 ---
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except (ValueError, TypeError):
        page = 1
    try:
        page_size = min(max(int(request.args.get('page_size', 20)), 1), 200)
    except (ValueError, TypeError):
        page_size = 20

    keyword = (request.args.get('keyword') or '').strip()
    college_id = request.args.get('college_id')
    gender = request.args.get('gender')

    conn = get_db()
    try:
        where_clauses = []
        params = []

        if keyword:
            where_clauses.append(
                '(s.student_no LIKE %s OR s.student_name LIKE %s)'
            )
            like = f'%{keyword}%'
            params.extend([like, like])

        if college_id is not None and college_id != '':
            try:
                college_id_int = int(college_id)
            except (ValueError, TypeError):
                return _err('college_id 必须为整数')
            where_clauses.append('s.college_id = %s')
            params.append(college_id_int)

        if gender is not None and gender != '':
            try:
                gender_int = int(gender)
            except (ValueError, TypeError):
                return _err('gender 必须为整数（1-男，2-女）')
            if gender_int not in (1, 2):
                return _err('gender 只能为 1 或 2')
            where_clauses.append('s.gender = %s')
            params.append(gender_int)

        where_sql = ('WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''

        with conn.cursor() as cursor:
            # 总数
            count_sql = f'SELECT COUNT(*) AS total FROM student s {where_sql}'
            cursor.execute(count_sql, tuple(params))
            total = cursor.fetchone()['total']

            # 分页数据
            offset = (page - 1) * page_size
            data_sql = f'''
                SELECT * FROM v_student_detail s
                {where_sql.replace("s.", "s.")}
                ORDER BY s.student_id
                LIMIT %s OFFSET %s
            '''
            # v_student_detail 字段别名与 student 表一致，但为保持一致 WHERE 条件
            # 仍用原始表别名（视图列与表列同名），这里通过子查询保证分页正确
            data_sql = f'''
                SELECT v.* FROM v_student_detail v
                {'WHERE ' + ' AND '.join([c.replace('s.', 'v.') for c in where_clauses]) if where_clauses else ''}
                ORDER BY v.student_id
                LIMIT %s OFFSET %s
            '''
            data_params = []
            if keyword:
                like = f'%{keyword}%'
                data_params.extend([like, like])
            if college_id is not None and college_id != '':
                data_params.append(college_id_int)
            if gender is not None and gender != '':
                data_params.append(gender_int)
            data_params.extend([page_size, offset])

            cursor.execute(data_sql, tuple(data_params))
            rows = cursor.fetchall()

        return _ok(data={
            'list': rows,
            'total': total,
            'page': page,
            'page_size': page_size,
        })
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@student_bp.route('/<int:student_id>', methods=['GET'])
def get_student(student_id):
    """查询单个学生详情"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = 'SELECT * FROM v_student_detail WHERE student_id = %s'
            cursor.execute(sql, (student_id,))
            result = cursor.fetchone()
        if result:
            return _ok(data=result)
        return _err('学生不存在', code=404, http_status=404)
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@student_bp.route('/', methods=['POST'])
def create_student():
    """新增学生

    必填字段：student_no, student_name, enrollment_year, college_id
    可选字段：gender(1/2), birth_date, class_name, phone, email, dorm_id
    """
    data = request.get_json(silent=True)
    if not data:
        return _err('请求数据为空或不是合法 JSON')

    # 必填校验
    missing = [
        k for k in ('student_no', 'student_name', 'enrollment_year', 'college_id')
        if not data.get(k) and data.get(k) != 0
    ]
    if missing:
        return _err(f'缺少必填字段：{", ".join(missing)}')

    # 学号长度
    student_no = str(data['student_no']).strip()
    if not student_no or len(student_no) > 20:
        return _err('学号不能为空且长度不超过 20')

    student_name = str(data['student_name']).strip()
    if not student_name or len(student_name) > 50:
        return _err('姓名不能为空且长度不超过 50')

    # 入学年份
    try:
        enrollment_year = int(data['enrollment_year'])
    except (ValueError, TypeError):
        return _err('enrollment_year 必须为整数')

    # 性别
    gender = data.get('gender', 1)
    try:
        gender = int(gender)
    except (ValueError, TypeError):
        return _err('gender 必须为整数（1-男，2-女）')
    if gender not in (1, 2):
        return _err('gender 只能为 1 或 2')

    # college_id
    try:
        college_id = int(data['college_id'])
    except (ValueError, TypeError):
        return _err('college_id 必须为整数')

    # dorm_id（可选）
    dorm_id = data.get('dorm_id')
    if dorm_id is not None and dorm_id != '':
        try:
            dorm_id = int(dorm_id)
        except (ValueError, TypeError):
            return _err('dorm_id 必须为整数')
    else:
        dorm_id = None

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''INSERT INTO student
                     (student_no, student_name, gender, birth_date, enrollment_year,
                      class_name, phone, email, college_id, dorm_id)
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)'''
            cursor.execute(sql, (
                student_no,
                student_name,
                gender,
                data.get('birth_date') or None,
                enrollment_year,
                data.get('class_name') or None,
                data.get('phone') or None,
                data.get('email') or None,
                college_id,
                dorm_id,
            ))
        conn.commit()
        return _ok(data={'id': cursor.lastrowid}, msg='创建成功', code=201, http_status=201)
    except Exception as e:
        conn.rollback()
        # 学号重复等唯一约束冲突
        err_msg = str(e)
        if 'Duplicate' in err_msg and 'uk_student_no' in err_msg:
            return _err(f'学号 {student_no} 已存在', code=409, http_status=409)
        return _err(f'创建失败：{err_msg}', code=500)
    finally:
        conn.close()


@student_bp.route('/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    """更新学生信息（仅更新传入的非空字段）"""
    data = request.get_json(silent=True)
    if not data:
        return _err('请求数据为空')

    # 允许更新的字段白名单
    allowed = {
        'student_no', 'student_name', 'gender', 'birth_date',
        'enrollment_year', 'class_name', 'phone', 'email',
        'college_id', 'dorm_id',
    }
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return _err('未提供可更新字段')

    # 类型校验
    if 'gender' in updates:
        try:
            updates['gender'] = int(updates['gender'])
        except (ValueError, TypeError):
            return _err('gender 必须为整数')
        if updates['gender'] not in (1, 2):
            return _err('gender 只能为 1 或 2')

    for int_field in ('enrollment_year', 'college_id', 'dorm_id'):
        if int_field in updates and updates[int_field] is not None:
            try:
                updates[int_field] = int(updates[int_field])
            except (ValueError, TypeError):
                return _err(f'{int_field} 必须为整数')

    if 'student_no' in updates:
        updates['student_no'] = str(updates['student_no']).strip()
        if not updates['student_no'] or len(updates['student_no']) > 20:
            return _err('学号长度不合法')

    if 'student_name' in updates:
        updates['student_name'] = str(updates['student_name']).strip()
        if not updates['student_name'] or len(updates['student_name']) > 50:
            return _err('姓名长度不合法')

    # 动态构建 UPDATE 语句（仍使用参数化）
    set_parts = [f'{k} = %s' for k in updates.keys()]
    params = list(updates.values()) + [student_id]

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = f'UPDATE student SET {", ".join(set_parts)} WHERE student_id = %s'
            cursor.execute(sql, tuple(params))
        conn.commit()
        if cursor.rowcount == 0:
            return _err('学生不存在', code=404, http_status=404)
        return _ok(msg='更新成功')
    except Exception as e:
        conn.rollback()
        err_msg = str(e)
        if 'Duplicate' in err_msg and 'uk_student_no' in err_msg:
            return _err('该学号已被使用', code=409, http_status=409)
        return _err(f'更新失败：{err_msg}', code=500)
    finally:
        conn.close()


@student_bp.route('/<int:student_id>/scorecard', methods=['GET'])
def get_scorecard(student_id):
    """学生成绩单：课程名 + 学分 + 成绩（JOIN 三张表）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # --------------------------------------------------------------
            # JOIN 运行原理（以内连接 INNER JOIN 为例）：
            #
            # 1. 取第一张表（驱动表）的每一行；
            # 2. 去第二张表里，按 ON 后面的条件找出所有能匹配的行；
            # 3. 把"左行 × 右行"拼成一条新行（笛卡尔积 + 条件过滤）；
            # 4. 多张表 JOIN 时，上一步得到的"结果集"作为下一轮的左表继续拼。
            #
            # INNER JOIN：只保留"两边都能匹配上"的行；
            # LEFT  JOIN：左表全部保留，右边匹配不上就填 NULL。
            # --------------------------------------------------------------
            sql = '''
                -- ① 从"选课表"出发，因为它同时持有 student_id 和 course_id
                --    是连接学生与课程的桥梁。
                SELECT
                    c.course_no,          -- 课程编号（来自 course 表）
                    c.course_name,        -- 课程名称
                    c.credits,            -- 学分
                    sc.score,             -- 成绩（来自 student_course 表）
                    sc.semester           -- 学期
                FROM student_course sc

                -- ② 第一个 JOIN：拿 course 表补全课程信息
                --    对 sc 的每一行，用 sc.course_id 去 course 表里找
                --    course_id 相等的那一行，把课程名/学分拼到结果里。
                INNER JOIN course  c
                        ON sc.course_id = c.course_id

                -- ③ 第二个 JOIN：把 student 表也拼进来
                --    这一行主要用于确认"选课记录确实属于该学生"；
                --    同时若后续要加 s.student_name 等字段，直接 SELECT 即可。
                INNER JOIN student s
                        ON sc.student_id = s.student_id

                -- ④ WHERE：对拼好的"大宽表"做行级过滤，只留本学号的记录
                --    占位符由 pymysql 安全地替换成 student_id，杜绝 SQL 注入。
                WHERE sc.student_id = %s

                -- ⑤ ORDER BY：先按学期倒序，再按课程编号排序
                ORDER BY sc.semester DESC, c.course_no
            '''
            cursor.execute(sql, (student_id,))
            rows = cursor.fetchall()

        if not rows:
            # 可能是学生不存在，或该生没有任何选课记录
            with conn.cursor() as cursor:
                cursor.execute(
                    'SELECT student_id FROM student WHERE student_id = %s',
                    (student_id,),
                )
                if not cursor.fetchone():
                    return _err('学生不存在', code=404, http_status=404)

        return _ok(data={
            'student_id': student_id,
            'total': len(rows),
            'items': rows,
        })
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@student_bp.route('/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """删除学生"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('DELETE FROM student WHERE student_id = %s', (student_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return _err('学生不存在', code=404, http_status=404)
        return _ok(msg='删除成功')
    except Exception as e:
        conn.rollback()
        err_msg = str(e)
        # 外键约束（学生存在关联的选课记录时）
        if 'Cannot delete' in err_msg or 'foreign key' in err_msg.lower():
            return _err('该学生存在关联数据，无法直接删除', code=409, http_status=409)
        return _err(f'删除失败：{err_msg}', code=500)
    finally:
        conn.close()
