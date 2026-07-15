from flask import Blueprint, jsonify
from config import get_db

scores_bp = Blueprint('scores', __name__, url_prefix='/api/scores')


def _ok(data=None, msg='success', code=200, http_status=200):
    return jsonify({'code': code, 'data': data, 'msg': msg}), http_status


def _err(msg, code=500):
    return jsonify({'code': code, 'msg': msg}), (code if 400 <= code < 600 else 500)


@scores_bp.route('/trend', methods=['GET'])
def get_score_trend():
    """成绩趋势（用于前端折线图）

    按学期（student_course.semester，形如 "2024-1"）聚合 AVG(score)。
    注：若数据库跨多个自然年，"year" 字段会返回形如 "2024-1" 的学期标签，
    前端折线图按该标签顺序显示，依然体现时间趋势。

    返回格式：[{year: '2024-1', avg: 82.34}, ...]
    """
    conn = get_db()
    try:
        with conn.cursor() as cursor:
            sql = '''
                SELECT
                    sc.semester                  AS year,
                    ROUND(AVG(sc.score), 2)      AS avg,
                    COUNT(sc.score)              AS sample_count
                FROM student_course sc
                WHERE sc.score IS NOT NULL
                GROUP BY sc.semester
                ORDER BY sc.semester
            '''
            cursor.execute(sql)
            rows = cursor.fetchall()
        for r in rows:
            if r.get('avg') is not None:
                r['avg'] = float(r['avg'])
            if r.get('sample_count') is not None:
                r['sample_count'] = int(r['sample_count'])
        return _ok(data=rows)
    except Exception as e:
        return _err(f'查询失败：{e}')
    finally:
        conn.close()
