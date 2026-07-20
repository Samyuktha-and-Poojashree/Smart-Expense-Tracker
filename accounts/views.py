from flask import Blueprint, render_template, redirect, url_for, request
from flask_login import login_user, logout_user, login_required, current_user
from accounts.models import User
from config import db
accounts_bp = Blueprint('accounts', __name__, url_prefix='/auth')
@accounts_bp.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('core.dashboard'))
    error = None
    if request.method == 'POST':
        ident = request.form.get('identifier','').strip()
        pwd = request.form.get('password','')
        user = User.query.filter((User.email==ident)|(User.username==ident)).first()
        if user and user.check_password(pwd):
            login_user(user, remember=request.form.get('remember')=='on')
            return redirect(request.args.get('next') or url_for('core.dashboard'))
        error = 'Invalid credentials. Please try again.'
    return render_template('auth/login.html', error=error)
@accounts_bp.route('/signup', methods=['GET','POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('core.dashboard'))
    error = None
    if request.method == 'POST':
        fn=request.form.get('full_name','').strip()
        un=request.form.get('username','').strip()
        em=request.form.get('email','').strip()
        pw=request.form.get('password','')
        cp=request.form.get('confirm_password','')
        if pw!=cp: error='Passwords do not match.'
        elif User.query.filter_by(email=em).first(): error='Email already registered.'
        elif User.query.filter_by(username=un).first(): error='Username taken.'
        else:
            u=User(full_name=fn,username=un,email=em); u.set_password(pw)
            db.session.add(u); db.session.commit(); login_user(u)
            return redirect(url_for('core.dashboard'))
    return render_template('auth/signup.html', error=error)
@accounts_bp.route('/logout')
@login_required
def logout():
    logout_user(); return redirect(url_for('accounts.login'))
@accounts_bp.route('/reset-password', methods=['GET','POST'])
def reset_password():
    msg=None
    if request.method=='POST': msg='Reset link sent if email exists.'
    return render_template('auth/reset_password.html', message=msg)