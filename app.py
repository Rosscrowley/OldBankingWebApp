from flask import Flask, render_template, request, redirect, session, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
import os
import datetime
import secrets
import logging
from logging.handlers import RotatingFileHandler

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Configuration from environment variables
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///cyberbank.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['WTF_CSRF_ENABLED'] = True

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

# Configure logging
if not os.path.exists('logs'):
    os.mkdir('logs')
file_handler = RotatingFileHandler('logs/cyberbank.log', maxBytes=10240, backupCount=10)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
))
file_handler.setLevel(logging.INFO)
app.logger.addHandler(file_handler)
app.logger.setLevel(logging.INFO)
app.logger.info('CyberBank startup')

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    account_number = db.Column(db.String(20), unique=True, nullable=False)
    balance = db.Column(db.Float, default=0.0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    transactions_sent = db.relationship('Transaction', foreign_keys='Transaction.from_user_id', backref='sender', lazy='dynamic')
    transactions_received = db.relationship('Transaction', foreign_keys='Transaction.to_user_id', backref='recipient', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    from_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    to_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow, nullable=False)
    description = db.Column(db.String(200))

class GuestbookEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow, nullable=False)

class VisitorCount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    count = db.Column(db.Integer, default=0)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Initialize database and seed data
def init_db():
    with app.app_context():
        db.create_all()
        
        # Check if users already exist
        if User.query.count() == 0:
            # Create default users
            users_data = [
                {"username": "john", "password": "password123", "balance": 5000.00, "account_number": "1001"},
                {"username": "jane", "password": "admin", "balance": 3500.50, "account_number": "1002"},
                {"username": "bob", "password": "bob123", "balance": 10000.00, "account_number": "1003"},
                {"username": "alice", "password": "alice2024", "balance": 750.25, "account_number": "1004"},
                {"username": "admin", "password": "admin123", "balance": 99999.99, "account_number": "9999"}
            ]
            
            for user_data in users_data:
                user = User(
                    username=user_data['username'],
                    account_number=user_data['account_number'],
                    balance=user_data['balance']
                )
                user.set_password(user_data['password'])
                db.session.add(user)
            
            db.session.commit()
            app.logger.info('Database initialized with default users')
        
        # Initialize visitor count
        if VisitorCount.query.count() == 0:
            visitor_count = VisitorCount(count=0)
            db.session.add(visitor_count)
            db.session.commit()

# Routes
@app.route('/')
def index():
    visitor_count = VisitorCount.query.first()
    if visitor_count:
        visitor_count.count += 1
        db.session.commit()
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    visitor_count = VisitorCount.query.first()
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please provide both username and password.', 'error')
            return render_template('login.html', visitor_count=visitor_count.count if visitor_count else 0)
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            session.regenerate()  # Prevent session fixation
            app.logger.info(f'User {username} logged in successfully')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            app.logger.warning(f'Failed login attempt for username: {username}')
            flash('Invalid username or password. Please try again.', 'error')
    
    return render_template('login.html', visitor_count=visitor_count.count if visitor_count else 0)

@app.route('/dashboard')
@login_required
def dashboard():
    # Get user's recent transactions (last 5)
    sent_transactions = Transaction.query.filter_by(from_user_id=current_user.id).order_by(Transaction.timestamp.desc()).limit(5).all()
    received_transactions = Transaction.query.filter_by(to_user_id=current_user.id).order_by(Transaction.timestamp.desc()).limit(5).all()
    
    # Combine and sort transactions
    all_transactions = sent_transactions + received_transactions
    all_transactions.sort(key=lambda x: x.timestamp, reverse=True)
    recent_transactions = all_transactions[:5]
    
    return render_template('dashboard.html', 
                         username=current_user.username, 
                         balance=current_user.balance,
                         account_number=current_user.account_number,
                         transactions=recent_transactions)

@app.route('/transfer', methods=['GET', 'POST'])
@login_required
@limiter.limit("10 per minute")
def transfer():
    if request.method == 'POST':
        recipient_username = request.form.get('recipient', '').strip()
        amount_str = request.form.get('amount', '').strip()
        
        # Validate recipient
        if not recipient_username:
            flash('Please select a recipient.', 'error')
            return redirect(url_for('transfer'))
        
        # Check if recipient exists
        recipient = User.query.filter_by(username=recipient_username).first()
        if not recipient:
            flash('Recipient not found. Please select a valid user.', 'error')
            return redirect(url_for('transfer'))
        
        # Cannot transfer to yourself
        if recipient.id == current_user.id:
            flash('You cannot transfer money to yourself.', 'error')
            return redirect(url_for('transfer'))
        
        # Validate amount
        try:
            amount = float(amount_str)
        except (ValueError, TypeError):
            flash('Invalid amount. Please enter a valid number.', 'error')
            return redirect(url_for('transfer'))
        
        # Check amount is positive and has max 2 decimal places
        if amount <= 0:
            flash('Transfer amount must be greater than zero.', 'error')
            return redirect(url_for('transfer'))
        
        if round(amount, 2) != amount:
            flash('Amount can only have up to 2 decimal places.', 'error')
            return redirect(url_for('transfer'))
        
        # Check sufficient balance
        if current_user.balance < amount:
            flash(f'Insufficient funds. Your current balance is ${current_user.balance:.2f}.', 'error')
            return redirect(url_for('transfer'))
        
        try:
            # Perform transfer (using database transaction for atomicity)
            current_user.balance -= amount
            recipient.balance += amount
            
            # Record transaction
            transaction = Transaction(
                from_user_id=current_user.id,
                to_user_id=recipient.id,
                amount=amount,
                description=f'Transfer from {current_user.username} to {recipient_username}'
            )
            db.session.add(transaction)
            db.session.commit()
            
            app.logger.info(f'Transfer: {current_user.username} -> {recipient_username}, Amount: ${amount:.2f}')
            flash(f'Successfully transferred ${amount:.2f} to {recipient_username}.', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f'Transfer failed: {str(e)}')
            flash('Transfer failed. Please try again.', 'error')
            return redirect(url_for('transfer'))
    
    # GET request - show transfer form
    other_users = User.query.filter(User.id != current_user.id).all()
    return render_template('transfer.html', username=current_user.username, users=other_users)

@app.route('/guestbook', methods=['GET', 'POST'])
@limiter.limit("10 per minute")
def guestbook():
    visitor_count = VisitorCount.query.first()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        message = request.form.get('message', '').strip()
        
        # Validate input
        if not name or not message:
            flash('Please provide both name and message.', 'error')
        elif len(name) > 100:
            flash('Name must be less than 100 characters.', 'error')
        elif len(message) > 1000:
            flash('Message must be less than 1000 characters.', 'error')
        else:
            # Input is automatically escaped by Jinja2
            entry = GuestbookEntry(name=name, message=message)
            db.session.add(entry)
            db.session.commit()
            flash('Thank you for signing our guestbook!', 'success')
            return redirect(url_for('guestbook'))
    
    entries = GuestbookEntry.query.order_by(GuestbookEntry.timestamp.desc()).all()
    return render_template('guestbook.html', 
                         entries=entries, 
                         visitor_count=visitor_count.count if visitor_count else 0)

@app.route('/logout')
@login_required
def logout():
    app.logger.info(f'User {current_user.username} logged out')
    logout_user()
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('login'))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    app.logger.error(f'Server Error: {error}')
    return render_template('500.html'), 500

@app.errorhandler(429)
def ratelimit_error(error):
    return render_template('429.html'), 429

# API Endpoints (with JWT authentication for Phase 4)
@app.route('/api/balance', methods=['GET'])
@login_required
def api_balance():
    return jsonify({
        'username': current_user.username,
        'account_number': current_user.account_number,
        'balance': current_user.balance
    })

@app.route('/api/transactions', methods=['GET'])
@login_required
def api_transactions():
    transactions = Transaction.query.filter(
        (Transaction.from_user_id == current_user.id) | 
        (Transaction.to_user_id == current_user.id)
    ).order_by(Transaction.timestamp.desc()).limit(10).all()
    
    return jsonify({
        'transactions': [{
            'id': t.id,
            'from': t.sender.username,
            'to': t.recipient.username,
            'amount': t.amount,
            'timestamp': t.timestamp.isoformat(),
            'type': 'sent' if t.from_user_id == current_user.id else 'received'
        } for t in transactions]
    })

if __name__ == '__main__':
    init_db()
    # Debug mode controlled by environment variable
    debug_mode = os.getenv('DEBUG', 'False').lower() == 'true'
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)
