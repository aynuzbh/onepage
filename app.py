import os
import shutil
import uuid
from PIL import Image
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, abort
from werkzeug.utils import secure_filename
from models import db, User, Site
from config import Config
from datetime import datetime
import zipfile
import re

app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

# 初始化数据库
db.init_app(app)

# 创建数据库表
with app.app_context():
    db.create_all()

# 辅助函数
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def is_valid_path_name(path_name):
    # 检查路径名是否有效（只允许字母、数字、连字符和下划线）
    return bool(re.match(r'^[a-zA-Z0-9_-]+$', path_name))

def extract_zip(zip_path, extract_to):
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)

def create_user_site_folder(site):
    # 创建用户网站文件夹
    site_folder = os.path.join(app.config['USER_SITES_FOLDER'], site.folder_path)
    os.makedirs(site_folder, exist_ok=True)
    
    # 创建预览图子目录
    preview_dir = os.path.join(site_folder, 'previews')
    os.makedirs(preview_dir, exist_ok=True)
    
    return site_folder

def resize_and_crop_image(input_path, output_path, target_width, target_height):
    try:
        img = Image.open(input_path)
        img = img.resize((target_width, target_height), Image.LANCZOS)
        img.save(output_path)
        return True
    except Exception as e:
        app.logger.error(f"Error resizing image: {e}")
        return False

# 路由
@app.route('/')
def index():
    # 获取最新部署的网站（限制10个）
    recent_sites = Site.query.filter_by(is_public=True).order_by(Site.created_at.desc()).limit(10).all()
    return render_template('index.html', sites=recent_sites, base_url=app.config['BASE_URL'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.verify_password(password):
            session['user_id'] = user.id
            flash('登录成功！', 'success')
            return redirect(url_for('dashboard'))
        flash('用户名或密码错误', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        nickname = request.form.get('nickname')
        
        # 检查用户名和邮箱是否已存在
        if User.query.filter_by(username=username).first():
            flash('用户名已存在', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('邮箱已存在', 'danger')
            return render_template('register.html')
        
        # 创建新用户
        user = User(username=username, email=email, password=password, nickname=nickname)
        db.session.add(user)
        db.session.commit()
        
        flash('注册成功，请登录', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('您已成功退出登录', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('请先登录', 'warning')
        return redirect(url_for('login'))
    
    user = db.session.get(User, session['user_id'])
    sites = Site.query.filter_by(user_id=user.id).order_by(Site.created_at.desc()).all()
    
    return render_template('dashboard.html', user=user, sites=sites, base_url=app.config['BASE_URL'])

@app.route('/deploy', methods=['GET', 'POST'])
def deploy():
    if 'user_id' not in session:
        flash('请先登录', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        path_name = request.form.get('path_name')
        custom_domain = request.form.get('custom_domain') or None
        is_public = 'is_public' in request.form
        
        # 验证路径名
        if not is_valid_path_name(path_name):
            flash('路径名只能包含字母、数字、连字符和下划线', 'danger')
            return render_template('deploy.html')
        
        # 检查路径名是否已存在
        if Site.query.filter_by(path_name=path_name).first():
            flash('该路径名已被使用，请选择其他路径名', 'danger')
            return render_template('deploy.html')
        
        # 检查自定义域名是否已存在
        if custom_domain and Site.query.filter_by(custom_domain=custom_domain).first():
            flash('该自定义域名已被使用', 'danger')
            return render_template('deploy.html')
        
        # 处理预览图
        preview_image = None
        if 'preview_image' in request.files:
            file = request.files['preview_image']
            if file and allowed_file(file.filename):
                # 创建网站预览图目录
                preview_dir = os.path.join(app.config['USER_SITES_FOLDER'], path_name, 'previews')
                os.makedirs(preview_dir, exist_ok=True)
                
                filename = secure_filename(file.filename)
                preview_path = os.path.join(preview_dir, filename)
                file.save(preview_path)
                
                # 裁剪预览图为800x600
                target_width = app.config['PREVIEW_IMAGE_WIDTH']
                target_height = app.config['PREVIEW_IMAGE_HEIGHT']
                if not resize_and_crop_image(preview_path, preview_path, target_width, target_height):
                    current_app.logger.error(f"Failed to resize preview image: {preview_path}")
                
                preview_image = f"{path_name}/previews/{filename}"
        
        # 创建网站记录
        site = Site(
            title=title,
            description=description,
            path_name=path_name,
            user_id=session['user_id'],
            preview_image=preview_image,
            custom_domain=custom_domain
        )
        db.session.add(site)
        db.session.commit()
        
        # 创建网站文件夹
        site_folder = create_user_site_folder(site)
        
        # 处理网站文件
        if 'site_files' in request.files:
            file = request.files['site_files']
            if file:
                filename = secure_filename(file.filename)
                
                # 如果是zip文件，直接解压到网站文件夹
                if filename.endswith('.zip'):
                    extract_zip(file.stream, site_folder)
                else:
                    # 如果是单个文件，直接保存到网站文件夹
                    file.save(os.path.join(site_folder, filename))
        
        flash('网站部署成功！', 'success')
        return redirect(url_for('site_success', path_name=site.path_name))
    
    return render_template('deploy.html')

@app.route('/site/<path_name>/success')
def site_success(path_name):
    if 'user_id' not in session:
        flash('请先登录', 'warning')
        return redirect(url_for('login'))
    
    site = Site.query.filter_by(path_name=path_name).first_or_404()
    if site.user_id != session['user_id']:
        abort(403)
    
    return render_template('success.html', site=site, base_url=app.config['BASE_URL'])

@app.route('/site/<path_name>/edit', methods=['GET', 'POST'])
def edit_site(path_name):
    if 'user_id' not in session:
        flash('请先登录', 'warning')
        return redirect(url_for('login'))
    
    site = Site.query.filter_by(path_name=path_name).first_or_404()
    if site.user_id != session['user_id']:
        abort(403)
    
    if request.method == 'POST':
        site.title = request.form.get('title')
        site.description = request.form.get('description')
        site.is_public = 'is_public' in request.form
        
        # 处理自定义域名更改
        new_custom_domain = request.form.get('custom_domain') or None
        if new_custom_domain != site.custom_domain:
            if new_custom_domain and Site.query.filter_by(custom_domain=new_custom_domain).first():
                flash('该自定义域名已被使用', 'danger')
                return render_template('edit_site.html', site=site)
            site.custom_domain = new_custom_domain
        
        # 处理新的预览图
        if 'preview_image' in request.files:
            file = request.files['preview_image']
            if file and file.filename and allowed_file(file.filename):
                # 删除旧的预览图（如果存在）
                if site.preview_image and os.path.exists(site.preview_image):
                    os.remove(site.preview_image)
                
                # 创建网站预览图目录
                preview_dir = os.path.join(app.config['USER_SITES_FOLDER'], site.path_name, 'previews')
                os.makedirs(preview_dir, exist_ok=True)
                
                filename = secure_filename(file.filename)
                preview_path = os.path.join(preview_dir, filename)
                file.save(preview_path)
                
                # 裁剪预览图为800x600
                target_width = app.config['PREVIEW_IMAGE_WIDTH']
                target_height = app.config['PREVIEW_IMAGE_HEIGHT']
                if not resize_and_crop_image(preview_path, preview_path, target_width, target_height):
                    current_app.logger.error(f"Failed to resize preview image: {preview_path}")
                
                site.preview_image = f"{site.path_name}/previews/{filename}"
        
        # 处理新的网站文件
        if 'site_files' in request.files:
            file = request.files['site_files']
            if file and file.filename:
                filename = secure_filename(file.filename)
                site_folder = os.path.join(app.config['USER_SITES_FOLDER'], site.folder_path)
                
                # 如果是zip文件，解压到网站文件夹（先清空文件夹）
                if filename.endswith('.zip'):
                    # 清空文件夹
                    for item in os.listdir(site_folder):
                        item_path = os.path.join(site_folder, item)
                        if os.path.isfile(item_path):
                            os.remove(item_path)
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                    
                    extract_zip(file.stream, site_folder)
                else:
                    # 如果是单个文件，直接保存到网站文件夹
                    file.save(os.path.join(site_folder, filename))
        
        site.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('网站更新成功！', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('edit_site.html', site=site)

@app.route('/site/<path_name>/delete', methods=['POST'])
def delete_site(path_name):
    if 'user_id' not in session:
        flash('请先登录', 'warning')
        return redirect(url_for('login'))
    
    site = Site.query.filter_by(path_name=path_name).first_or_404()
    if site.user_id != session['user_id']:
        abort(403)
    
    # 删除网站文件夹
    site_folder = os.path.join(app.config['USER_SITES_FOLDER'], site.folder_path)
    if os.path.exists(site_folder):
        shutil.rmtree(site_folder)
    
    # 删除预览图
    if site.preview_image and os.path.exists(site.preview_image):
        os.remove(site.preview_image)
    
    # 删除数据库记录
    db.session.delete(site)
    db.session.commit()
    
    flash('网站已成功删除', 'success')
    return redirect(url_for('dashboard'))

@app.route('/<path_name>')
def view_site(path_name):
    site = Site.query.filter_by(path_name=path_name).first_or_404()
    
    # 增加访问计数
    site.increment_view()
    
    # 查找index.html文件
    site_folder = os.path.join(app.config['USER_SITES_FOLDER'], site.folder_path)
    index_path = os.path.join(site_folder, 'index.html')
    
    if os.path.exists(index_path):
        return send_from_directory(site_folder, 'index.html')
    
    # 如果没有index.html，尝试查找其他HTML文件
    for file in os.listdir(site_folder):
        if file.endswith('.html'):
            return send_from_directory(site_folder, file)
    
    # 如果没有HTML文件，返回404
    abort(404)

@app.route('/<path_name>/<path:filename>')
def site_files(path_name, filename):
    site = Site.query.filter_by(path_name=path_name).first_or_404()
    site_folder = os.path.join(app.config['USER_SITES_FOLDER'], site.folder_path)
    
    # 检查文件是否存在
    file_path = os.path.join(site_folder, filename)
    if not os.path.exists(file_path) or not os.path.isfile(file_path):
        abort(404)
    
    # 返回文件
    directory = os.path.dirname(file_path)
    filename = os.path.basename(file_path)
    return send_from_directory(directory, filename)

@app.route('/<path_name>/previews/<filename>')
def site_previews(path_name, filename):
    # 通过Site模型查询path_name
    site = Site.query.filter_by(path_name=path_name).first_or_404()
    
    # 检查用户是否有预览图权限
    if 'user_id' in session and session['user_id'] != site.user_id:
        abort(403)
    
    # 构建预览图路径
    preview_dir = os.path.join(app.config['USER_SITES_FOLDER'], path_name, 'previews')
    preview_path = os.path.join(preview_dir, filename)
    
    # 检查文件是否存在
    if not os.path.exists(preview_path) or not os.path.isfile(preview_path):
        abort(404)
    
    # 返回预览图
    return send_from_directory(preview_dir, filename)

@app.route('/domain-instructions')
def domain_instructions():
    return render_template('domain_instructions.html', base_url=app.config['BASE_URL'])

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)