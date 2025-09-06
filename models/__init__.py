from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
from werkzeug.security import generate_password_hash, check_password_hash
import uuid

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True)
    email = db.Column(db.String(120), unique=True, index=True)
    password_hash = db.Column(db.String(128))
    nickname = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sites = db.relationship('Site', backref='owner', lazy='dynamic')
    
    def __init__(self, username, email, password, nickname=None):
        self.username = username
        self.email = email
        self.password_hash = generate_password_hash(password)
        self.nickname = nickname or username
    
    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Site(db.Model):
    __tablename__ = 'sites'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100))
    description = db.Column(db.Text)
    path_name = db.Column(db.String(100), unique=True, index=True)
    preview_image = db.Column(db.String(255))
    folder_path = db.Column(db.String(255))
    custom_domain = db.Column(db.String(255), unique=True, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    is_public = db.Column(db.Boolean, default=True)
    views = db.Column(db.Integer, default=0)
    
    def __init__(self, title, description, path_name, user_id, preview_image=None, custom_domain=None):
        self.title = title
        self.description = description
        self.path_name = path_name
        self.user_id = user_id
        self.preview_image = preview_image
        self.custom_domain = custom_domain
        self.folder_path = str(uuid.uuid4())  # 使用UUID作为文件夹名，避免冲突
    
    def get_url(self, base_url):
        if self.custom_domain:
            return f"https://{self.custom_domain}"
        return f"{base_url}/{self.path_name}"
    
    def increment_view(self):
        self.views += 1
        db.session.commit()
    
    def __repr__(self):
        return f'<Site {self.title}>'