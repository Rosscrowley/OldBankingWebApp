# CyberBank 2000 - Instructor User Guide

## Table of Contents
1. [Overview](#overview)
2. [Setup Instructions](#setup-instructions)
3. [Application Features](#application-features)
4. [Test Credentials](#test-credentials)
5. [Bug List by Category](#bug-list-by-category)
6. [Suggested Improvements](#suggested-improvements)

---

## Overview

CyberBank 2000 is a deliberately flawed banking web application designed to mimic 1990s web development practices. It contains intentional security vulnerabilities, logic errors, and UX issues for students to identify and fix during a hackathon.

**Technology Stack:**
- Python 3.x
- Flask 2.0.1
- Jinja2 templating
- In-memory data storage (dictionaries)

**Educational Focus:**
- Web security vulnerabilities
- Input validation and sanitization
- Proper error handling
- Modern coding practices
- User experience improvements

---

## Setup Instructions

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Installation Steps

1. **Clone or navigate to the project directory:**
   ```bash
   cd OldBankingWebApp
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

5. **Access the application:**
   - Open a web browser
   - Navigate to: `http://localhost:5000`
   - The application will be running in debug mode

### Stopping the Application
- Press `Ctrl+C` in the terminal to stop the Flask server

---

## Application Features

### 1. Login System
- Session-based authentication
- Hardcoded user credentials
- No password hashing

### 2. Dashboard
- Displays account balance
- Shows account number
- Lists recent transactions (last 5)

### 3. Money Transfer
- Transfer funds between accounts
- Dropdown selection of recipients
- Transaction history tracking

### 4. Guestbook
- Users can leave messages
- Displays all previous entries
- Visitor counter

---

## Test Credentials

| Username | Password    | Balance    | Account Number | Notes                    |
|----------|-------------|------------|----------------|--------------------------|
| john     | password123 | $5,000.00  | 1001           | Regular user             |
| jane     | admin       | $3,500.50  | 1002           | Weak password            |
| bob      | bob123      | $10,000.00 | 1003           | High balance user        |
| alice    | alice2024   | $750.25    | 1004           | Low balance user         |
| admin    | admin123    | $99,999.99 | 9999           | Admin account (high bal) |

---

## Bug List by Category

### 🔴 SECURITY BUGS (Critical)

#### 1. **Hardcoded Secret Key**
- **Location:** `app.py`, Line 4
- **Issue:** Secret key is hardcoded as `"banking123"` - extremely weak and publicly visible
- **Impact:** Session data can be easily decrypted or forged
- **Fix:** Use environment variables or secrets management, generate random secret key
- **Learning Outcome:** Understanding session security and secret management

#### 2. **Plaintext Password Storage**
- **Location:** `app.py`, Lines 7-13 (users dictionary)
- **Issue:** Passwords stored as plaintext strings in memory
- **Impact:** Complete credential exposure if data is compromised
- **Fix:** Implement password hashing using bcrypt, werkzeug.security, or similar
- **Learning Outcome:** Password security best practices

#### 3. **XSS Vulnerability in Transfer Success Message**
- **Location:** `app.py`, Line 84
- **Issue:** User input (recipient name) concatenated directly into success message using `|safe` filter in template
- **Impact:** Attackers can inject malicious JavaScript
- **Fix:** Remove `|safe` filter, use proper escaping, or use formatted strings without HTML
- **Learning Outcome:** Understanding XSS attacks and output encoding

#### 4. **XSS Vulnerability in Guestbook**
- **Location:** `guestbook.html`, Line 113 and `app.py`, Lines 92-99
- **Issue:** Guestbook entries (name and message) are not sanitized and rendered directly to HTML
- **Impact:** Stored XSS - malicious scripts persist and execute for all users
- **Fix:** Sanitize input, ensure Jinja2 auto-escaping is enabled, remove `|safe` if used
- **Learning Outcome:** Understanding stored XSS vs reflected XSS

#### 5. **No CSRF Protection**
- **Location:** `app.py`, transfer route (Line 58)
- **Issue:** Forms don't include CSRF tokens
- **Impact:** Cross-Site Request Forgery attacks possible
- **Fix:** Implement Flask-WTF or add CSRF token validation
- **Learning Outcome:** Understanding CSRF attacks and token-based protection

#### 6. **Session Fixation**
- **Location:** `app.py`, Lines 30-31
- **Issue:** Session ID not regenerated after login
- **Impact:** Session hijacking vulnerability
- **Fix:** Use `session.regenerate()` or clear and recreate session after authentication
- **Learning Outcome:** Session management best practices

#### 7. **Debug Mode Enabled**
- **Location:** `app.py`, Line 107
- **Issue:** `debug=True` in production
- **Impact:** Exposes sensitive error information, allows code execution
- **Fix:** Set `debug=False` or use environment variables
- **Learning Outcome:** Production deployment security

---

### 🟡 LOGIC BUGS (Medium Priority)

#### 8. **Insufficient Balance Validation**
- **Location:** `app.py`, Lines 68-69
- **Issue:** Allows transfer of exact balance amount (`amount > balance` should be `amount >= balance` or need to check `balance - amount >= 0`)
- **Impact:** Can result in zero or negative balances, accounting errors
- **Fix:** Change condition to `amount >= users[username]['balance']` or check final balance
- **Learning Outcome:** Edge case handling and boundary conditions

#### 9. **No Recipient Existence Check**
- **Location:** `app.py`, Lines 71-78 (transfer logic)
- **Issue:** Code attempts to transfer to recipient without verifying they exist first
- **Impact:** KeyError exception if non-existent user is entered, application crash
- **Fix:** Check `if recipient not in users:` before processing transfer
- **Learning Outcome:** Input validation and error handling

#### 10. **Incomplete Session Logout**
- **Location:** `app.py`, Lines 102-104
- **Issue:** Only removes `username` from session, not `logged_in` flag
- **Impact:** User remains authenticated after logout attempt
- **Fix:** Remove both session variables or use `session.clear()`
- **Learning Outcome:** Complete state cleanup

#### 11. **No Validation for Zero or Negative Transfer Amounts**
- **Location:** `app.py`, Lines 64-66
- **Issue:** Only checks if amount < 0, allows zero amount transfers
- **Impact:** Useless transactions, cluttered transaction history
- **Fix:** Change condition to `amount <= 0`
- **Learning Outcome:** Comprehensive input validation

#### 12. **Race Condition in Balance Update**
- **Location:** `app.py`, Lines 75-76
- **Issue:** Balance check and update not atomic - concurrent transfers could cause issues
- **Impact:** In multi-threaded environment, balance could go negative
- **Fix:** Use database transactions or locking mechanisms
- **Learning Outcome:** Concurrency and thread safety

#### 13. **Non-Thread-Safe Visitor Counter**
- **Location:** `app.py`, Lines 18-20
- **Issue:** Global variable incremented without thread safety
- **Impact:** Inaccurate visitor count under concurrent access
- **Fix:** Use thread-safe counter or database-backed counter
- **Learning Outcome:** Thread safety in web applications

---

### 🔵 UX/USABILITY BUGS (Lower Priority)

#### 14. **Broken Guestbook Link**
- **Location:** `login.html`, Line 75
- **Issue:** Link points to `/guestbok` instead of `/guestbook` (typo)
- **Impact:** 404 error when users click the link
- **Fix:** Correct the URL to `/guestbook`
- **Learning Outcome:** Attention to detail, testing all links

#### 15. **Generic Error Messages**
- **Location:** `app.py`, Line 34 (login error)
- **Issue:** "Invalid credentials!" doesn't specify if username or password was wrong
- **Impact:** Poor user experience, but better for security
- **Fix:** Consider security vs UX tradeoff, add rate limiting instead
- **Learning Outcome:** Balancing security and usability

#### 16. **No Rate Limiting on Login**
- **Location:** `app.py`, login route
- **Issue:** No protection against brute force attacks
- **Impact:** Attackers can try unlimited password combinations
- **Fix:** Implement Flask-Limiter or similar
- **Learning Outcome:** Brute force protection

#### 17. **Missing Error Pages**
- **Location:** Entire application
- **Issue:** No custom 404 or 500 error handlers
- **Impact:** Ugly default error pages, potential information disclosure
- **Fix:** Add Flask error handlers with custom templates
- **Learning Outcome:** Professional error handling

#### 18. **No Input Validation on Transfer Amount**
- **Location:** `app.py`, Lines 61-63
- **Issue:** Basic try/except but no validation for reasonable amounts, decimals, etc.
- **Impact:** Could allow unrealistic transfers (e.g., $0.001)
- **Fix:** Add validation for decimal places, minimum/maximum amounts
- **Learning Outcome:** Comprehensive input validation

#### 19. **Weak Session Validation**
- **Location:** `app.py`, dashboard and transfer routes
- **Issue:** Only checks if 'logged_in' key exists, doesn't verify its value
- **Impact:** Could be bypassed by setting session['logged_in'] = False
- **Fix:** Check `session.get('logged_in') == True` or use proper authentication
- **Learning Outcome:** Proper boolean validation

---

## Suggested Improvements

### For Students to Implement

#### Phase 1: Critical Security Fixes
1. Implement password hashing (bcrypt)
2. Add CSRF protection
3. Fix XSS vulnerabilities (sanitize all user input)
4. Use environment variables for secret key
5. Disable debug mode

#### Phase 2: Logic and Validation
1. Implement proper balance validation
2. Add recipient existence checks
3. Fix session logout
4. Add zero/negative amount validation
5. Improve error handling

#### Phase 3: UX and Polish
1. Fix broken links (guestbook typo)
2. Add custom error pages
3. Implement rate limiting
4. Add input validation and feedback
5. Improve error messages

#### Phase 4: Modern Practices
1. Replace in-memory storage with SQLite database
2. Add SQLAlchemy ORM
3. Implement proper session management
4. Add logging
5. Create unit tests
6. Add form validation library (Flask-WTF)
7. Implement password reset functionality
8. Add email confirmation
9. Modernize UI with CSS frameworks (Bootstrap, Tailwind)
10. Add API endpoints with JWT authentication

---

## Hackathon Guidance Tips

### Time Allocation Suggestions
- **30 minutes:** Setup and exploration
- **1 hour:** Identify bugs (create bug list)
- **2-3 hours:** Fix security vulnerabilities
- **1-2 hours:** Fix logic bugs
- **1 hour:** UX improvements
- **30 minutes:** Testing and documentation

### Judging Criteria Ideas
1. **Security (40%):** Number and severity of security bugs fixed
2. **Functionality (30%):** Logic bugs resolved, new features added
3. **Code Quality (15%):** Clean code, best practices, documentation
4. **User Experience (15%):** UI improvements, error handling, usability

### Difficulty Levels
- **Beginner:** Fix obvious bugs (typos, broken links, basic validation)
- **Intermediate:** Security vulnerabilities (XSS, CSRF, session management)
- **Advanced:** Refactor to use database, implement authentication framework, add testing

---

## Additional Resources for Students

- OWASP Top 10: https://owasp.org/www-project-top-ten/
- Flask Security: https://flask.palletsprojects.com/en/latest/security/
- Python Security Best Practices
- Web Application Security Testing Guide

---

## License

This educational project is provided as-is for hackathon purposes.

---

**Last Updated:** February 2026
**Version:** 1.0
**Instructor Contact:** [Your contact information here]
