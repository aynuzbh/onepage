# OnePage Website Builder

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

OnePage是一个基于Flask的简易网站构建和托管平台，允许用户快速创建、编辑和部署单页网站。

## ✨ 功能特性

- 用户注册与登录系统
- 可视化网站编辑器
- 自定义域名支持
- 响应式设计，适配各种设备
- 实时预览功能
- 一键部署到生产环境
- 网站模板系统

## 🛠️ 技术栈

- **后端**: Python + Flask
- **前端**: HTML5, CSS3, JavaScript
- **数据库**: SQLite (开发环境)
- **ORM**: Flask-SQLAlchemy
- **部署**: Gunicorn + Nginx (生产环境)

## 🚀 快速开始

### 前提条件

- Python 3.8+
- pip

### 安装步骤

1. 克隆仓库：
```bash
git clone https://github.com/aynuzbh/onepage.git
cd onepage
```

2. 创建虚拟环境并激活：
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

3. 安装依赖：
```bash
pip install -r requirements.txt
```

4. 初始化数据库：
```bash
flask db init
flask db migrate
flask db upgrade
```

5. 启动开发服务器：
```bash
python app.py
```

## ⚙️ 配置

复制`.env.example`文件为`.env`并修改配置：

```ini
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///onepage.db
```

## 🖥️ 使用说明

1. 访问 `http://localhost:5000` 打开应用
2. 注册新账户或使用测试账户登录
3. 创建新网站或编辑现有网站
4. 使用可视化编辑器修改内容
5. 保存并发布网站

## 🚢 生产部署

推荐使用Gunicorn + Nginx部署：

1. 安装Gunicorn：
```bash
pip install gunicorn
```

2. 启动Gunicorn：
```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

3. 配置Nginx反向代理（参考配置见项目wiki）

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交Pull Request

## 📜 许可证

本项目采用MIT许可证 - 详情请见[LICENSE](LICENSE)文件

## 📞 联系方式

- GitHub: [@aynuzbh](https://github.com/aynuzbh)
- 邮箱: [2178523692@qq.com](mailto:<EMAIL>

---

⭐️ 如果喜欢这个项目，请给它一个Star！