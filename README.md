# 知课 · 在线课程管理系统

基于 Django REST Framework 与 Vue 3 的前后端分离课程管理系统，覆盖学生、教师、管理员三个角色。

## 功能

- 账号登录、学生注册、个人资料、签名 Bearer token 认证与角色权限控制
- 管理院系、学生、教师、课程、开课计划和管理员账号
- 学生检索课程、选课、退选和查询成绩
- 教师查看本人课程选课名单、录入与修改成绩
- 管理端仪表盘、学期平均成绩分析、操作审计日志
- 成绩 CSV 导出；课程图片和教学大纲文件字段及上传目录
- 默认 SQLite，支持通过环境变量切换 MySQL

## 本地运行

需要 Python 3.9+、Node.js 18+。

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

另开终端启动 Vue：

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

打开 <http://localhost:5173>。演示账号为 `admin`、`teacher1`、`student1`，初始密码均为 `Demo12345!`。部署前请修改密码和 `DJANGO_SECRET_KEY`。

## MySQL 配置

安装依赖后设置 `DB_ENGINE=mysql`、`DB_NAME`、`DB_USER`、`DB_PASSWORD`、`DB_HOST`、`DB_PORT`。部署环境同时设置强随机 `DJANGO_SECRET_KEY`、`DEBUG=false` 和明确的 `ALLOWED_HOSTS`。

## API 概览

- `POST /api/auth/login/`、`POST /api/auth/register/`、`GET/PATCH /api/auth/me/`
- `GET /api/dashboard/`、`GET /api/analysis/`、`GET /api/analysis/export/`
- `GET /api/student/open/search/`、`GET/POST /api/student/score/search/`、`POST /api/student/score/create/`
- `GET /api/teacher/score/search/`、`PATCH /api/teacher/score/edit/{id}/`、`GET /api/teacher/student/info/`
- `GET/POST /api/admin/{colleges,students,teachers,courses,offerings,users}/`，详情使用 `PATCH/DELETE /api/admin/{resource}/{id}/`
- `GET /api/admin/logs/`

除登录和注册外，接口均要求 `Authorization: Bearer <token>`。资源创建使用 JSON；图片和教学大纲上传可用 multipart 请求提交 `image` 或 `syllabus` 字段。
