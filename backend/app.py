from flask import Flask
from flask_cors import CORS

from routes.college import college_bp
from routes.student import student_bp
from routes.course import course_bp
from routes.dorm import dorm_bp
from routes.scores import scores_bp


def create_app():
    app = Flask(__name__)

    # 开启 CORS，允许所有来源
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 注册蓝图
    app.register_blueprint(college_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(course_bp)
    app.register_blueprint(dorm_bp)
    app.register_blueprint(scores_bp)

    # 根路由
    @app.route('/')
    def index():
        return {
            'message': '高校综合信息管理系统 API',
            'endpoints': {
                '学院': '/api/colleges/',
                '学生': '/api/students/',
                '课程': '/api/courses/',
                '宿舍': '/api/dormitories/',
            }
        }

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
