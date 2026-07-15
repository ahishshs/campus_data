from flask import Blueprint, request, jsonify
from config import get_db

college_bp = Blueprint('college', __name__, url_prefix='/api/colleges')


# --------------------------------------------------------------
# 统一的响应构造函数（与 student / dorm 蓝图保持一致）
# --------------------------------------------------------------
def _ok(data=None, msg='success', code=200, http_status=200):
    return jsonify({'code': code, 'data': data, 'msg': msg}), http_status


def _err(msg, code=400, http_status=None):
    if http_status is None:
        http_status = code if 400 <= code < 600 else 500
    return jsonify({'code': code, 'msg': msg}), http_status


# --------------------------------------------------------------
# 注意：/avg-score 这类"具体路径"必须放在 /<int:college_id> 之前，
# 虽然 Flask 的 int 转换器不会把 "avg-score" 当成 int，但顺序清晰更稳妥。
# --------------------------------------------------------------


@college_bp.route('/avg-score', methods=['GET'])
def get_colleges_avg_score():
    """各学院平均成绩（JOIN + GROUP BY + AVG）

    执行顺序：
      FROM college                -- 驱动表：学院
      LEFT JOIN student           -- 按 college_id 拼学生
      LEFT JOIN student_course    -- 按 student_id 拼选课成绩
      GROUP BY college            -- 折叠为"每学院一行"
      AVG(sc.score)               -- 组内求均值
      ORDER BY avg_score DESC     -- 对聚合结果排序
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''
                SELECT
                    co.college_id,
                    co.college_name,
                    COUNT(DISTINCT s.student_id) AS student_count,
                    COUNT(sc.score)              AS score_count,
                    ROUND(AVG(sc.score), 2)      AS avg_score
                FROM college co
                LEFT JOIN student s
                       ON s.college_id = co.college_id
                LEFT JOIN student_course sc
                       ON sc.student_id = s.student_id
                GROUP BY co.college_id, co.college_name
                ORDER BY avg_score DESC, co.college_id
            '''
            cursor.execute(sql)
            rows = cursor.fetchall()
        return _ok(data=rows)
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@college_bp.route('/student-count', methods=['GET'])
def get_colleges_student_count():
    """各学院学生人数（用于前端饼图）

    返回格式：[{name: '计算机学院', count: 8}, ...]
    按人数倒序，便于饼图从大到小展示。
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''
                SELECT
                    c.college_name AS name,
                    COUNT(s.student_id) AS count
                FROM college c
                LEFT JOIN student s ON s.college_id = c.college_id
                GROUP BY c.college_id, c.college_name
                ORDER BY count DESC, c.college_name
            '''
            cursor.execute(sql)
            rows = cursor.fetchall()
        # Decimal → int，前端更易处理
        for r in rows:
            if r.get('count') is not None:
                r['count'] = int(r['count'])
        return _ok(data=rows)
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@college_bp.route('/', methods=['GET'])
def get_colleges():
    """学院列表（支持关键字搜索 + 分页）

    Query 参数：
      - keyword:        模糊匹配学院编码 / 名称 / 院长
      - page / page_size
    """
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except (ValueError, TypeError):
        page = 1
    try:
        page_size = min(max(int(request.args.get('page_size', 20)), 1), 200)
    except (ValueError, TypeError):
        page_size = 20

    keyword = (request.args.get('keyword') or '').strip()

    conn = get_db()
    try:
        where_clauses = []
        params = []

        if keyword:
            where_clauses.append(
                '(college_code LIKE %s OR college_name LIKE %s OR dean_name LIKE %s)'
            )
            like = f'%{keyword}%'
            params.extend([like, like, like])

        where_sql = ('WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''

        with conn.cursor() as cursor:
            cursor.execute(
                f'SELECT COUNT(*) AS total FROM college {where_sql}',
                tuple(params),
            )
            total = cursor.fetchone()['total']

            offset = (page - 1) * page_size
            cursor.execute(
                f'SELECT * FROM college {where_sql} ORDER BY college_id LIMIT %s OFFSET %s',
                tuple(params) + (page_size, offset),
            )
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


@college_bp.route('/<int:college_id>', methods=['GET'])
def get_college(college_id):
    """学院详情（附带该学院的学生数 / 宿舍数 / 课程数统计）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT * FROM college WHERE college_id = %s', (college_id,))
            college = cursor.fetchone()
            if not college:
                return _err('学院不存在', code=404, http_status=404)

            # 附加统计信息，方便前端直接展示
            cursor.execute(
                'SELECT COUNT(*) AS c FROM student WHERE college_id = %s',
                (college_id,),
            )
            college['student_count'] = cursor.fetchone()['c']

            cursor.execute(
                'SELECT COUNT(*) AS c FROM dormitory WHERE college_id = %s',
                (college_id,),
            )
            college['dorm_count'] = cursor.fetchone()['c']

            cursor.execute(
                'SELECT COUNT(*) AS c FROM course WHERE college_id = %s',
                (college_id,),
            )
            college['course_count'] = cursor.fetchone()['c']

        return _ok(data=college)
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@college_bp.route('/', methods=['POST'])
def create_college():
    """新增学院

    必填：college_code, college_name
    可选：dean_name, phone, address
    """
    data = request.get_json(silent=True)
    if not data:
        return _err('请求数据为空或不是合法 JSON')

    college_code = str(data.get('college_code') or '').strip()
    college_name = str(data.get('college_name') or '').strip()
    if not college_code:
        return _err('college_code 不能为空')
    if len(college_code) > 20:
        return _err('college_code 长度不超过 20')
    if not college_name:
        return _err('college_name 不能为空')
    if len(college_name) > 100:
        return _err('college_name 长度不超过 100')

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''INSERT INTO college
                     (college_code, college_name, dean_name, phone, address)
                     VALUES (%s, %s, %s, %s, %s)'''
            cursor.execute(sql, (
                college_code,
                college_name,
                (data.get('dean_name') or None),
                (data.get('phone') or None),
                (data.get('address') or None),
            ))
        conn.commit()
        return _ok(data={'id': cursor.lastrowid}, msg='创建成功', code=201, http_status=201)
    except Exception as e:
        conn.rollback()
        err_msg = str(e)
        if 'Duplicate' in err_msg and 'uk_college_code' in err_msg:
            return _err(f'学院编码 {college_code} 已存在', code=409, http_status=409)
        return _err(f'创建失败：{err_msg}', code=500)
    finally:
        conn.close()


@college_bp.route('/<int:college_id>', methods=['PUT'])
def update_college(college_id):
    """更新学院（仅更新传入的字段）"""
    data = request.get_json(silent=True)
    if not data:
        return _err('请求数据为空')

    allowed = {'college_code', 'college_name', 'dean_name', 'phone', 'address'}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return _err('未提供可更新字段')

    # 长度校验
    if 'college_code' in updates:
        updates['college_code'] = str(updates['college_code']).strip()
        if not updates['college_code'] or len(updates['college_code']) > 20:
            return _err('college_code 长度不合法')
    if 'college_name' in updates:
        updates['college_name'] = str(updates['college_name']).strip()
        if not updates['college_name'] or len(updates['college_name']) > 100:
            return _err('college_name 长度不合法')

    set_parts = [f'{k} = %s' for k in updates.keys()]
    params = list(updates.values()) + [college_id]

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = f'UPDATE college SET {", ".join(set_parts)} WHERE college_id = %s'
            cursor.execute(sql, tuple(params))
        conn.commit()
        if cursor.rowcount == 0:
            return _err('学院不存在', code=404, http_status=404)
        return _ok(msg='更新成功')
    except Exception as e:
        conn.rollback()
        err_msg = str(e)
        if 'Duplicate' in err_msg and 'uk_college_code' in err_msg:
            return _err('该学院编码已被使用', code=409, http_status=409)
        return _err(f'更新失败：{err_msg}', code=500)
    finally:
        conn.close()


@college_bp.route('/<int:college_id>', methods=['DELETE'])
def delete_college(college_id):
    """删除学院（若仍有学生/宿舍/课程关联则拒绝）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # 先检查是否有关联数据（给出更明确的错误）
            for table, label in [
                ('student', '学生'),
                ('dormitory', '宿舍'),
                ('course', '课程'),
                ('teacher', '教师'),
            ]:
                cursor.execute(
                    f'SELECT COUNT(*) AS c FROM {table} WHERE college_id = %s',
                    (college_id,),
                )
                if cursor.fetchone()['c'] > 0:
                    return _err(
                        f'该学院下仍有{label}，无法直接删除',
                        code=409, http_status=409,
                    )

            cursor.execute('DELETE FROM college WHERE college_id = %s', (college_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return _err('学院不存在', code=404, http_status=404)
        return _ok(msg='删除成功')
    except Exception as e:
        conn.rollback()
        return _err(f'删除失败：{e}', code=500)
    finally:
        conn.close()
