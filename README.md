# 高校综合信息管理系统

一个面向高校教务场景的**数据可视化 + 信息管理**系统。后端提供 RESTful API，前端用原生 HTML/CSS/JS + ECharts 实现数据总览、学生管理、宿舍管理等多个模块。

## 一、项目简介

本系统围绕"学院—学生—课程—宿舍"四类核心实体，提供：

- 📊 **数据总览大屏**：KPI 卡片 + 4 个 ECharts 图表（学院均分、宿舍入住分布、学院人数占比、成绩趋势）
- 👨‍🎓 **学生管理**：增删改查 + 学院/性别/关键字组合筛选 + 服务端分页 + 成绩单查看
- 🏛️ **学院管理**：CRUD + 关联统计（学生数/宿舍数/课程数）+ 各学院平均分
- 🏠 **宿舍管理**：CRUD + 每间在住人数 + 各楼栋入住率统计
- 📈 **成绩分析**：学生成绩单、各学院平均成绩、历年平均成绩趋势

## 二、技术栈

| 层级 | 技术 | 说明 |
|---|---|---|
| 数据库 | **MySQL 8** | 字符集 `utf8mb4`，含 7 张业务表 + 2 个视图 |
| 后端 | **Flask 3** + **PyMySQL** | RESTful API，参数化查询防 SQL 注入 |
| 跨域 | **Flask-CORS** | 允许前端跨域调用 |
| 前端 | **原生 HTML / CSS / JavaScript** | 不引入 Vue/React 等框架 |
| 图表 | **ECharts 5.5**（CDN） | 柱状 / 饼 / 环形 / 折线多种图表 |
| 静态服务 | `python3 -m http.server` | 简单静态文件服务，方便开发调试 |

## 三、目录结构

```
campus_data/
├── README.md                      # 本文件
│
├── sql/                           # 数据库脚本
│   ├── schema.sql                 #   建库建表 + 视图
│   └── mock-data.sql              #   测试数据
│
├── backend/                       # Flask 后端
│   ├── app.py                     #   应用入口 + 蓝图注册
│   ├── config.py                  #   数据库连接配置（读环境变量）
│   ├── requirements.txt           #   Python 依赖
│   ├── venv/                      #   虚拟环境（已创建，无需重建）
│   └── routes/                    #   蓝图（按资源拆分）
│       ├── __init__.py
│       ├── college.py             #     学院 CRUD + 平均成绩 + 人数统计
│       ├── student.py             #     学生 CRUD + 成绩单
│       ├── course.py              #     课程 CRUD
│       ├── dorm.py                #     宿舍 CRUD + 入住率统计
│       └── scores.py              #     成绩趋势
│
└── frontend/                      # 前端（纯静态）
    ├── index.html                 #   数据总览大屏（含 4 个图表）
    ├── admin.html                 #   学生信息管理（完整 CRUD + 模态弹窗）
    ├── css/
    │   └── style.css              #   共享样式（CSS 变量 + 响应式）
    └── js/
        └── main.js                #   index.html 的逻辑（fetchJSON + 图表 + 表格）
```

## 四、快速启动

### 步骤 1：准备 MySQL 数据库

确保本地 MySQL 服务正在运行，然后执行建库脚本：

```bash
# 登录 MySQL（会提示输入密码）
mysql -u root -p < sql/schema.sql
mysql -u root -p < sql/mock-data.sql
```

> 脚本会创建 `campus` 数据库，包含 7 张表 + 2 个视图，并插入示例数据。

### 步骤 2：启动后端（端口 5000）

```bash
cd backend

# 配置数据库密码（必须，否则报 Access denied）
export MYSQL_PASSWORD="你的MySQL密码"

# 激活虚拟环境（首次或新终端都要执行）
source venv/bin/activate

# 安装依赖（首次启动时执行一次即可）
pip install -r requirements.txt

# 启动 Flask（debug 模式，自动热重载）
python app.py
```

看到下面的输出说明启动成功：

```
 * Running on http://127.0.0.1:5000
 * Debugger is active!
```

> 💡 也可以通过环境变量配置更多数据库参数：
> `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_DATABASE`，详见 `backend/config.py`。

### 步骤 3：启动前端（端口 8080）

**另开一个终端窗口**：

```bash
cd frontend
python3 -m http.server 8080
```

看到 `Serving HTTP on 0.0.0.0 port 8080` 即启动成功。

### 一键启动（推荐写入 shell 脚本）

```bash
# 后端
cd backend && export MYSQL_PASSWORD="你的密码" \
  && nohup ./venv/bin/python app.py > /tmp/campus_app.log 2>&1 &

# 前端
cd frontend && nohup python3 -m http.server 8080 > /tmp/frontend_server.log 2>&1 &
```

## 五、访问地址

| 入口 | URL | 说明 |
|---|---|---|
| 🎨 数据总览大屏 | **http://127.0.0.1:8080** | KPI + 4 个 ECharts 图表 |
| 👨‍🎓 学生信息管理 | **http://127.0.0.1:8080/admin.html** | 完整 CRUD + 模态弹窗 |
| 🔌 后端 API 根 | **http://127.0.0.1:5000/** | 返回接口列表 |

> 前端通过 `fetchJSON()` 工具函数调用后端 API，已配置 CORS 允许跨域。

## 六、接口清单（共 25 个）

### 学院 `/api/colleges`
| 方法 | 路径 | 功能 |
|---|---|---|
| GET | `/api/colleges/` | 学院列表（分页 + 关键字搜索） |
| GET | `/api/colleges/<id>` | 学院详情（含学生/宿舍/课程统计） |
| POST | `/api/colleges/` | 新增学院 |
| PUT | `/api/colleges/<id>` | 修改学院 |
| DELETE | `/api/colleges/<id>` | 删除学院（有关联数据则拒绝） |
| GET | `/api/colleges/avg-score` | 各学院平均成绩 |
| GET | `/api/colleges/student-count` | 各学院学生人数 |

### 学生 `/api/students`
| 方法 | 路径 | 功能 |
|---|---|---|
| GET | `/api/students/` | 学生列表（分页 + 关键字/学院/性别筛选） |
| GET | `/api/students/<id>` | 学生详情 |
| POST | `/api/students/` | 新增学生 |
| PUT | `/api/students/<id>` | 修改学生 |
| DELETE | `/api/students/<id>` | 删除学生 |
| GET | `/api/students/<id>/scorecard` | 学生成绩单 |

### 宿舍 `/api/dormitories`
| 方法 | 路径 | 功能 |
|---|---|---|
| GET | `/api/dormitories/` | 宿舍列表（分页 + 楼栋/学院/关键字筛选） |
| GET | `/api/dormitories/<id>` | 宿舍详情（含在住学生） |
| POST | `/api/dormitories/` | 新增宿舍 |
| PUT | `/api/dormitories/<id>` | 修改宿舍 |
| DELETE | `/api/dormitories/<id>` | 删除宿舍（有人住则拒绝） |
| GET | `/api/dormitories/occupancy` | 各楼栋入住率统计 |

### 课程 `/api/courses`
| 方法 | 路径 | 功能 |
|---|---|---|
| GET/POST | `/api/courses/` | 课程列表 / 新增 |
| GET/PUT/DELETE | `/api/courses/<id>` | 详情 / 修改 / 删除 |

### 成绩分析 `/api/scores`
| 方法 | 路径 | 功能 |
|---|---|---|
| GET | `/api/scores/trend` | 历年平均成绩趋势 |

## 七、功能亮点

- ✅ **统一响应格式**：所有接口返回 `{code, data, msg}`，HTTP 状态码与业务码对齐
- ✅ **完整的输入校验**：必填、类型、长度、枚举值，违反返回 400；唯一约束冲突返回 409
- ✅ **参数化查询**：全部 SQL 使用 `%s` 占位符，杜绝 SQL 注入
- ✅ **删除保护**：删除学院/宿舍前检查关联数据，防止外键抛 500
- ✅ **服务端分页**：支持 `page / page_size / keyword / college_id / gender` 等组合筛选
- ✅ **响应式布局**：CSS Grid + Flex，适配桌面和平板
- ✅ **ECharts 自适应**：窗口 resize 时自动调用 `chart.resize()`
- ✅ **前端组件化**：`fetchJSON` 工具函数统一处理错误、自动 toast 提示

## 八、常见问题

### Q1：启动后端报 `Access denied for user 'root'@'localhost'`
**原因**：没配置 MySQL 密码。
**解决**：`export MYSQL_PASSWORD="你的密码"` 后再启动。

### Q2：前端页面打开后图表空白，控制台报 CORS 错误
**原因**：后端没启动，或者没开 CORS。
**解决**：确认后端在 5000 端口运行；`app.py` 里已有 `CORS(app, resources={r"/api/*": {"origins": "*"}})`。

### Q3：前端请求报 `not enough arguments for format string`
**原因**：pymysql 数 `%s` 占位符时不识别 SQL 注释，注释里的 `%s` 也会被计入。
**解决**：SQL 字符串注释里避免出现 `%s` 字面量。

### Q4：修改了后端代码没生效
**原因**：debug 模式的自动重载只监听 `.py` 文件；如果是 `.sql` 改了视图定义，需要重启 Flask 或手动 `DROP VIEW + CREATE VIEW`。

## 九、后续可扩展方向

- 🔐 用户认证（JWT / Session）+ 角色权限
- 📤 数据导出（Excel / CSV）
- 📥 批量导入学生 / 成绩
- 🔍 全文搜索（MySQL FULLTEXT 或 Elasticsearch）
- 📦 前端工程化（Vite + Vue/React）
- 🐳 Docker 一键部署

## 十、License

本项目仅供课程学习和教学演示使用。
