from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# Junction table for User-Menu Access
user_menu_access = db.Table('user_menu_access',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('menu_id', db.Integer, db.ForeignKey('menus.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    
    menus = db.relationship('Menu', secondary=user_menu_access, backref=db.backref('users', lazy='dynamic'))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Menu(db.Model):
    __tablename__ = 'menus'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    route = db.Column(db.String(100), nullable=False)
    icon = db.Column(db.String(50), nullable=True) # Font-awesome icon class name
    parent_id = db.Column(db.Integer, db.ForeignKey('menus.id'), nullable=True)
    
    # Recursive relationship for nested menus
    children = db.relationship('Menu', 
                               backref=db.backref('parent', remote_side=[id]),
                               lazy='joined',
                               order_by="Menu.id")
