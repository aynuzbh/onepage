import os
from datetime import timedelta

# 获取当前文件所在的目录
basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    # 安全配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hard-to-guess-string'
    
    # 数据库配置
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'onepage.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 用户网站配置
    USER_SITES_FOLDER = os.path.join(basedir, 'static/user_sites')
    BASE_URL = os.environ.get('BASE_URL') or ''
    
    # 上传文件类型限制
    ALLOWED_EXTENSIONS = {'html', 'css', 'js', 'jpg', 'jpeg', 'png', 'gif', 'zip'}
    
    # 预览图尺寸配置
    PREVIEW_IMAGE_WIDTH = 800
    PREVIEW_IMAGE_HEIGHT = 600
    
    # 会话配置
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    @staticmethod
    def init_app(app):
        # 创建必要的文件夹
        os.makedirs(Config.USER_SITES_FOLDER, exist_ok=True)