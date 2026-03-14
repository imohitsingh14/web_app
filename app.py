from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Menu
from werkzeug.security import generate_password_hash
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-key-12345')
# Update the DB URI with your actual credentials: postgresql://username:password@localhost/dbname
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:password@localhost/flask_db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def seed_data():
    with app.app_context():
        # Only create tables if they don't exist, don't drop existing ones
        db.create_all()
        
        # Seed Menus with 3 levels of nesting only if the table is empty
        if Menu.query.count() == 0:
            # Level 1
            dashboard = Menu(name='Dashboard', route='/dashboard', icon='fas fa-tachometer-alt')
            user_mgmt = Menu(name='User Management', route='#', icon='fas fa-users-cog')
            settings = Menu(name='Settings', route='#', icon='fas fa-cog')
            db.session.add_all([dashboard, user_mgmt, settings])
            db.session.commit()

            # Level 2 (under User Management)
            roles = Menu(name='Roles & Permissions', route='/roles', icon='fas fa-user-shield', parent_id=user_mgmt.id)
            users_list = Menu(name='User List', route='/users', icon='fas fa-list', parent_id=user_mgmt.id)
            admin_panel = Menu(name='Admin Access Control', route='/manage-menus', icon='fas fa-key', parent_id=user_mgmt.id)
            
            # Level 2 (under Settings)
            profile = Menu(name='My Profile', route='/profile', icon='fas fa-user', parent_id=settings.id)
            app_settings = Menu(name='App Configuration', route='#', icon='fas fa-sliders-h', parent_id=settings.id)
            db.session.add_all([roles, users_list, admin_panel, profile, app_settings])
            db.session.commit()

            # Level 3 (under App Configuration)
            db_config = Menu(name='Database Config', route='/db-config', icon='fas fa-database', parent_id=app_settings.id)
            ui_config = Menu(name='UI Customization', route='/ui-config', icon='fas fa-paint-brush', parent_id=app_settings.id)
            db.session.add_all([db_config, ui_config])
            db.session.commit()
            
            print("Seeded 3-level nested menus.")

# --- Routes ---

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        
        flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
        else:
            new_user = User(username=username)
            new_user.set_password(password)
            # First user is admin by default for convenience
            if User.query.count() == 0:
                new_user.is_admin = True
            
            db.session.add(new_user)
            db.session.commit()
            
            # Grant some default access to new users (Dashboard)
            dashboard_menu = Menu.query.filter_by(name='Dashboard').first()
            if dashboard_menu:
                new_user.menus.append(dashboard_menu)
                db.session.commit()

            flash('Registration successful!', 'success')
            return redirect(url_for('login'))
            
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    # Only top-level menus assigned to user
    user_menus = [m for m in current_user.menus if m.parent_id is None]
    return render_template('dashboard.html', menus=user_menus)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- Admin Routes for Menu Management ---

@app.route('/manage-menus')
@login_required
def manage_menus():
    if not current_user.is_admin:
        flash('Access Denied', 'error')
        return redirect(url_for('dashboard'))
    
    all_users = User.query.all()
    # Get only top-level menus, children will be handled in template
    root_menus = Menu.query.filter_by(parent_id=None).all()
    return render_template('manage_menus.html', users=all_users, menus=root_menus)

@app.route('/get-user-menus/<int:user_id>')
@login_required
def get_user_menus(user_id):
    if not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Access Denied'}), 403
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'status': 'error', 'message': 'User not found'}), 404
    
    return jsonify({
        'status': 'success',
        'menu_ids': [m.id for m in user.menus]
    })

@app.route('/update-access', methods=['POST'])
@login_required
def update_access():
    if not current_user.is_admin:
        return jsonify({'status': 'error', 'message': 'Access Denied'}), 403
    
    data = request.json
    user_id = data.get('user_id')
    menu_ids = data.get('menu_ids') # list of menu IDs to grant access to
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'status': 'error', 'message': 'User not found'}), 404
    
    # Update access
    user.menus = []
    for mid in menu_ids:
        menu = Menu.query.get(mid)
        if menu:
            user.menus.append(menu)
    
    db.session.commit()
    return jsonify({'status': 'success', 'message': 'Access updated successfully'})

# Dummy routes for menus
@app.route('/profile')
@login_required
def profile(): return "Profile Page - Not implemented for this demo"

@app.route('/settings')
@login_required
def settings(): return "Settings Page - Not implemented for this demo"

@app.route('/reports')
@login_required
def reports(): return "Reports Page - Not implemented for this demo"

if __name__ == '__main__':
    seed_data()
    app.run(debug=True)
