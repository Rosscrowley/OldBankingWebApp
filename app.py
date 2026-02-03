from flask import Flask, render_template, request, redirect, session, url_for
import datetime

app = Flask(__name__)
app.secret_key = "banking123"  # Bug: Hardcoded, weak secret key

# In-memory database
users = {
    "john": {"password": "password123", "balance": 5000.00, "account_number": "1001"},
    "jane": {"password": "admin", "balance": 3500.50, "account_number": "1002"},
    "bob": {"password": "bob123", "balance": 10000.00, "account_number": "1003"},
    "alice": {"password": "alice2024", "balance": 750.25, "account_number": "1004"},
    "admin": {"password": "admin123", "balance": 99999.99, "account_number": "9999"}
}

transactions = []
guestbook_entries = []
visitor_count = 0

@app.route('/')
def index():
    global visitor_count
    visitor_count = visitor_count + 1  # Bug: Not thread-safe
    return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Bug: No input validation, vulnerable to injection
        if username in users and users[username]['password'] == password:
            session['username'] = username
            session['logged_in'] = True
            # Bug: Session fixation - not regenerating session ID
            return redirect('/dashboard')
        else:
            # Bug: Generic error message, no rate limiting
            return render_template('login.html', error="Invalid credentials!")
    
    return render_template('login.html', visitor_count=visitor_count)

@app.route('/dashboard')
def dashboard():
    # Bug: Weak session check
    if 'logged_in' in session:
        username = session.get('username')
        user_data = users.get(username)
        
        # Get user's recent transactions
        user_transactions = [t for t in transactions if t['from'] == username or t['to'] == username]
        user_transactions = user_transactions[-5:]  # Last 5 transactions
        
        return render_template('dashboard.html', 
                             username=username, 
                             balance=user_data['balance'],
                             account_number=user_data['account_number'],
                             transactions=user_transactions)
    else:
        return redirect('/login')

@app.route('/transfer', methods=['GET', 'POST'])
def transfer():
    if 'logged_in' not in session:
        return redirect('/login')
    
    username = session.get('username')
    
    if request.method == 'POST':
        recipient = request.form.get('recipient')
        amount = request.form.get('amount')
        
        # Bug: No CSRF protection
        # Bug: Insufficient input validation
        try:
            amount = float(amount)
        except:
            return render_template('transfer.html', error="Invalid amount!", username=username)
        
        # Bug: Logic error - should check if amount > 0
        if amount < 0:
            return render_template('transfer.html', error="Amount must be positive!", username=username)
        
        # Bug: Off-by-one error - allows transfer of exact balance leaving negative balance
        if amount > users[username]['balance']:
            return render_template('transfer.html', error="Insufficient funds!", username=username)
        
        # Bug: No check if recipient exists before attempting transfer
        if recipient == username:
            return render_template('transfer.html', error="Cannot transfer to yourself!", username=username)
        
        # Bug: Race condition - balance check and deduction not atomic
        users[username]['balance'] = users[username]['balance'] - amount
        users[recipient]['balance'] = users[recipient]['balance'] + amount
        
        # Record transaction
        transaction = {
            'from': username,
            'to': recipient,
            'amount': amount,
            'date': datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        transactions.append(transaction)
        
        # Bug: Using string concatenation instead of proper formatting (XSS vulnerability)
        success_msg = "Successfully transferred $" + str(amount) + " to " + recipient
        return render_template('transfer.html', success=success_msg, username=username)
    
    # Get list of other users for transfer
    other_users = {k: v for k, v in users.items() if k != username}
    return render_template('transfer.html', username=username, users=other_users)

@app.route('/guestbook', methods=['GET', 'POST'])
def guestbook():
    if request.method == 'POST':
        name = request.form.get('name')
        message = request.form.get('message')
        
        # Bug: No input sanitization - XSS vulnerability
        entry = {
            'name': name,
            'message': message,
            'date': datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        guestbook_entries.append(entry)
    
    return render_template('guestbook.html', entries=guestbook_entries, visitor_count=visitor_count)

@app.route('/logout')
def logout():
    # Bug: Doesn't properly clear session
    session.pop('username', None)
    # Bug: Forgot to remove 'logged_in' from session
    return redirect('/login')

# Bug: Debug mode enabled in production
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
