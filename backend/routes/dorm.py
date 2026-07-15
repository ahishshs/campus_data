from flask import Blueprint, request, jsonify
from config import get_db

dorm_bp = Blueprint('dorm', __name__, url_prefix='/api/dormitories')


# --------------------------------------------------------------
# 统一响应构造（与 student / college 蓝图保持一致）
# --------------------------------------------------------------
def _ok(data=None, msg='success', code=200, http_status=200):
    return jsonify({'code': code, 'data': data, 'msg': msg}), http_status


def _err(msg, code=400, http_status=None):
    if http_status is None:
        http_status = code if 400 <= code < 600 else 500
    return jsonify({'code': code, 'msg': msg}), http_status


# --------------------------------------------------------------
# 统计接口放在 /<int:dorm_id> 之前，语义更清晰
# --------------------------------------------------------------


@dorm_bp.route('/occupancy', methods=['GET'])
def get_occupancy():
    """各宿舍楼入住统计（COUNT + GROUP BY）

    运行原理：
      ① FROM dormitory d
         以宿舍表为驱动，每行是一间房间（含 capacity / building_no）。
      ② LEFT JOIN student s ON s.dorm_id = d.dorm_id
         给每间房去匹配住在里面的学生；
         用 LEFT JOIN 是为了让"没人住"的宿舍也保留下来，否则 COUNT 会漏掉空楼。
      ③ GROUP BY d.building_no
         把结果按楼栋折叠成"一楼一行"，聚合函数作用在每楼的全部房间上。
      ④ SELECT 里的聚合：
         - COUNT(DISTINCT d.dorm_id)    该楼的宿舍间数
         - SUM(d.capacity)              该楼总床位数
         - COUNT(s.student_id)          该楼已入住人数
         - SUM(d.capacity) - COUNT(s.student_id)  剩余床位
      ⑤ ORDER BY 在聚合后对结果排序。
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''
                SELECT
                    d.building_no,
                    COUNT(DISTINCT d.dorm_id)               AS dorm_count,
                    SUM(d.capacity)                         AS total_beds,
                    COUNT(s.student_id)                     AS occupied_beds,
                    SUM(d.capacity) - COUNT(s.student_id)   AS available_beds,
                    ROUND(COUNT(s.student_id) * 100.0
                          / NULLIF(SUM(d.capacity), 0), 2)  AS occupancy_rate
                FROM dormitory d
                LEFT JOIN student s
                       ON s.dorm_id = d.dorm_id
                GROUP BY d.building_no
                ORDER BY d.building_no
            '''
            cursor.execute(sql)
            rows = cursor.fetchall()

        # 把 Decimal / 整数统一转为 Python 常规类型，前端更易处理
        for r in rows:
            for k in ('dorm_count', 'total_beds', 'occupied_beds', 'available_beds'):
                if r.get(k) is not None:
                    r[k] = int(r[k])
            if r.get('occupancy_rate') is not None:
                r['occupancy_rate'] = float(r['occupancy_rate'])

        return _ok(data=rows)
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@dorm_bp.route('/', methods=['GET'])
def get_dormitories():
    """宿舍列表（支持按楼栋/学院筛选 + 关键字搜索 + 分页）

    Query 参数：
      - building_no:    精确匹配楼栋
      - college_id:     精确匹配分配学院
      - keyword:        模糊匹配宿舍号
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

    building_no = (request.args.get('building_no') or '').strip()
    college_id = request.args.get('college_id')
    keyword = (request.args.get('keyword') or '').strip()

    conn = get_db()
    try:
        where_clauses = []
        params = []

        if building_no:
            where_clauses.append('d.building_no = %s')
            params.append(building_no)
        if college_id not in (None, ''):
            try:
                params.append(int(college_id))
            except (ValueError, TypeError):
                return _err('college_id 必须为整数')
            where_clauses.append('d.college_id = %s')
        if keyword:
            where_clauses.append('d.dorm_no LIKE %s')
            params.append(f'%{keyword}%')

        where_sql = ('WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''

        with conn.cursor() as cursor:
            cursor.execute(
                f'SELECT COUNT(*) AS total FROM dormitory d {where_sql}',
                tuple(params),
            )
            total = cursor.fetchone()['total']

            offset = (page - 1) * page_size
            sql = f'''
                SELECT d.*, c.college_name
                FROM dormitory d
                LEFT JOIN college c ON d.college_id = c.college_id
                {where_sql}
                ORDER BY d.building_no, d.dorm_no
                LIMIT %s OFFSET %s
            '''
            cursor.execute(sql, tuple(params) + (page_size, offset))
            rows = cursor.fetchall()

        # 顺手把每间宿舍的已住人数带出来，方便前端展示"3/4"
        if rows:
            dorm_ids = [r['dorm_id'] for r in rows]
            placeholders = ','.join(['%s'] * len(dorm_ids))
            with conn.cursor() as cursor:
                cursor.execute(
                    f'SELECT dorm_id, COUNT(*) AS c FROM student '
                    f'WHERE dorm_id IN ({placeholders}) GROUP BY dorm_id',
                    tuple(dorm_ids),
                )
                occupied_map = {r['dorm_id']: r['c'] for r in cursor.fetchall()}
            for r in rows:
                r['occupied'] = occupied_map.get(r['dorm_id'], 0)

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


@dorm_bp.route('/<int:dorm_id>', methods=['GET'])
def get_dormitory(dorm_id):
    """宿舍详情（含该宿舍在住学生列表）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''SELECT d.*, c.college_name
                     FROM dormitory d
                     LEFT JOIN college c ON d.college_id = c.college_id
                     WHERE d.dorm_id = %s'''
            cursor.execute(sql, (dorm_id,))
            dorm = cursor.fetchone()
            if not dorm:
                return _err('宿舍不存在', code=404, http_status=404)

            cursor.execute(
                '''SELECT student_id, student_no, student_name, gender, phone
                   FROM student WHERE dorm_id = %s
                   ORDER BY student_no''',
                (dorm_id,),
            )
            dorm['students'] = cursor.fetchall()
            dorm['occupied'] = len(dorm['students'])

        return _ok(data=dorm)
    except Exception as e:
        return _err(f'查询失败：{e}', code=500)
    finally:
        conn.close()


@dorm_bp.route('/', methods=['POST'])
def create_dormitory():
    """新增宿舍

    必填：dorm_no, building_no, floor, capacity
    可选：gender_limit (1-男/2-女/NULL-混合), college_id
    """
    data = request.get_json(silent=True)
    if not data:
        return _err('请求数据为空或不是合法 JSON')

    dorm_no = str(data.get('dorm_no') or '').strip()
    building_no = str(data.get('building_no') or '').strip()
    if not dorm_no:
        return _err('dorm_no 不能为空')
    if len(dorm_no) > 20:
        return _err('dorm_no 长度不超过 20')
    if not building_no:
        return _err('building_no 不能为空')
    if len(building_no) > 20:
        return _err('building_no 长度不超过 20')

    try:
        floor = int(data.get('floor'))
    except (ValueError, TypeError):
        return _err('floor 必须为整数')

    try:
        capacity = int(data.get('capacity', 4))
        if capacity <= 0 or capacity > 50:
            return _err('capacity 必须在 1~50 之间')
    except (ValueError, TypeError):
        return _err('capacity 必须为整数')

    gender_limit = data.get('gender_limit')
    if gender_limit not in (None, '', 1, 2):
        try:
            gender_limit = int(gender_limit)
        except (ValueError, TypeError):
            return _err('gender_limit 必须为 1/2/NULL')
        if gender_limit not in (1, 2):
            return _err('gender_limit 只能为 1 或 2')
    elif gender_limit in ('',):
        gender_limit = None

    college_id = data.get('college_id')
    if college_id not in (None, ''):
        try:
            college_id = int(college_id)
        except (ValueError, TypeError):
            return _err('college_id 必须为整数')
    else:
        college_id = None

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''INSERT INTO dormitory
                     (dorm_no, building_no, floor, capacity, gender_limit, college_id)
                     VALUES (%s, %s, %s, %s, %s, %s)'''
            cursor.execute(sql, (
                dorm_no, building_no, floor, capacity,
                gender_limit, college_id,
            ))
        conn.commit()
        return _ok(data={'id': cursor.lastrowid}, msg='创建成功', code=201, http_status=201)
    except Exception as e:
        conn.rollback()
        err_msg = str(e)
        if 'Duplicate' in err_msg and 'uk_dorm_no' in err_msg:
            return _err(f'宿舍号 {dorm_no} 已存在', code=409, http_status=409)
        return _err(f'创建失败：{err_msg}', code=500)
    finally:
        conn.close()


@dorm_bp.route('/<int:dorm_id>', methods=['PUT'])
def update_dormitory(dorm_id):
    """更新宿舍（仅更新传入的字段）"""
    data = request.get_json(silent=True)
    if not data:
        return _err('请求数据为空')

    allowed = {'dorm_no', 'building_no', 'floor', 'capacity', 'gender_limit', 'college_id'}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return _err('未提供可更新字段')

    if 'dorm_no' in updates:
        updates['dorm_no'] = str(updates['dorm_no']).strip()
        if not updates['dorm_no'] or len(updates['dorm_no']) > 20:
            return _err('dorm_no 长度不合法')
    if 'building_no' in updates:
        updates['building_no'] = str(updates['building_no']).strip()
        if not updates['building_no'] or len(updates['building_no']) > 20:
            return _err('building_no 长度不合法')
    for int_field in ('floor', 'capacity', 'college_id'):
        if int_field in updates and updates[int_field] is not None:
            try:
                updates[int_field] = int(updates[int_field])
            except (ValueError, TypeError):
                return _err(f'{int_field} 必须为整数')
    if 'capacity' in updates and (updates['capacity'] <= 0 or updates['capacity'] > 50):
        return _err('capacity 必须在 1~50 之间')
    if 'gender_limit' in updates and updates['gender_limit'] not in (None, 1, 2):
        return _err('gender_limit 只能为 1/2/NULL')

    set_parts = [f'{k} = %s' for k in updates.keys()]
    params = list(updates.values()) + [dorm_id]

    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = f'UPDATE dormitory SET {", ".join(set_parts)} WHERE dorm_id = %s'
            cursor.execute(sql, tuple(params))
        conn.commit()
        if cursor.rowcount == 0:
            return _err('宿舍不存在', code=404, http_status=404)
        return _ok(msg='更新成功')
    except Exception as e:
        conn.rollback()
        err_msg = str(e)
        if 'Duplicate' in err_msg and 'uk_dorm_no' in err_msg:
            return _err('该宿舍号已被使用', code=409, http_status=409)
        return _err(f'更新失败：{err_msg}', code=500)
    finally:
        conn.close()


@dorm_bp.route('/<int:dorm_id>', methods=['DELETE'])
def delete_dormitory(dorm_id):
    """删除宿舍（若仍有学生入住则拒绝）"""
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            # 检查是否还有学生住在这间宿舍
            cursor.execute(
                'SELECT COUNT(*) AS c FROM student WHERE dorm_id = %s',
                (dorm_id,),
            )
            if cursor.fetchone()['c'] > 0:
                return _err('该宿舍仍有学生入住，无法删除', code=409, http_status=409)

            cursor.execute('DELETE FROM dormitory WHERE dorm_id = %s', (dorm_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return _err('宿舍不存在', code=404, http_status=404)
        return _ok(msg='删除成功')
    except Exception as e:
        conn.rollback()
        return _err(f'删除失败：{e}', code=500)
    finally:
        conn.close()
