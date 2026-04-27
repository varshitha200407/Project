from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from urllib.parse import urlparse
import re
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "replace-with-a-secret-key"

# --- Database config ---
DB_CONFIG = {
    'user': 'root',
    'password': 'password',
    'host': '127.0.0.1',
    'database': 'placement_system',
    'raise_on_warnings': True,
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def extract_domain(website):
    if not website:
        return ''
    if not website.startswith('http'):
        website = 'http://' + website
    try:
        host = urlparse(website).hostname or ''
        parts = host.split('.')
        return '.'.join(parts[-2:]) if len(parts) >= 2 else host
    except Exception:
        return ''

def calculate_trust(company_email, website, hr_phone):
    score = 0
    if company_email and website:
        email_domain = company_email.split('@')[-1]
        web_domain = extract_domain(website)
        if email_domain.endswith(web_domain):
            score += 40
    if website:
        score += 30
    if hr_phone and re.sub(r'\D','',hr_phone) and len(re.sub(r'\D','',hr_phone)) >= 7:
        score += 10
    return score

# --- Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        password_hash = generate_password_hash(password)
        conn = get_db()
        cur = conn.cursor()
        cur.execute('INSERT INTO Student (name,email,password) VALUES (%s,%s,%s)', (name,email,password_hash))
        conn.commit()
        cur.close(); conn.close()
        flash('Student registered. Please login.')
        return redirect(url_for('student_login'))
    return render_template('student_register.html')

@app.route('/student/login', methods=['GET','POST'])
def student_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db(); cur = conn.cursor(dictionary=True)
        cur.execute('SELECT * FROM Student WHERE email=%s', (email,))
        user = cur.fetchone()
        cur.close(); conn.close()
        if user and check_password_hash(user['password'], password):
            session['student_id'] = user['id']
            session['student_name'] = user['name']
            return redirect(url_for('student_dashboard'))
        flash('Invalid credentials')
    return render_template('student_login.html')

@app.route('/student/dashboard')
def student_dashboard():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    return render_template('student_dashboard.html')

@app.route('/company/register', methods=['GET','POST'])
def company_register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form.get('password')
        website = request.form['website']
        location = request.form['location']
        hr_name = request.form['hr_name']
        hr_email = request.form['hr_email']
        hr_phone = request.form['hr_phone']
        # basic validation
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash('Invalid company email')
            return redirect(url_for('company_register'))

        conn = get_db(); cur = conn.cursor()
        cur.execute('SELECT id FROM Company WHERE name=%s OR email=%s', (name,email))
        if cur.fetchone():
            flash('Company already registered')
            cur.close(); conn.close()
            return redirect(url_for('company_register'))

        trust = calculate_trust(email, website, hr_phone)
        status = 'Pending'
        # store password hashed if provided
        if password:
            password_hash = generate_password_hash(password)
        else:
            password_hash = None

        cur.execute('INSERT INTO Company (name,email,website,location,hr_name,hr_email,hr_phone,password,status,trust_score) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    (name,email,website,location,hr_name,hr_email,hr_phone,password_hash,status,trust))
        conn.commit()
        cur.close(); conn.close()
        flash('Company registered and pending approval. Trust score: %s' % trust)
        return redirect(url_for('index'))
    return render_template('company_register.html')


@app.route('/company/login', methods=['GET','POST'])
def company_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db(); cur = conn.cursor(dictionary=True)
        cur.execute('SELECT * FROM Company WHERE email=%s', (email,))
        comp = cur.fetchone()
        cur.close(); conn.close()
        if comp and comp['password'] and check_password_hash(comp['password'], password):
            session['company_id'] = comp['id']
            session['company_name'] = comp['name']
            return redirect(url_for('company_dashboard'))
        flash('Invalid company credentials or company has no password set')
    return render_template('company_login.html')


@app.route('/company/dashboard')
def company_dashboard():
    if 'company_id' not in session:
        return redirect(url_for('company_login'))
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute('SELECT * FROM Company WHERE id=%s', (session['company_id'],))
    comp = cur.fetchone()
    cur.close(); conn.close()
    return render_template('company_dashboard.html', company=comp)

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db(); cur = conn.cursor(dictionary=True)
        cur.execute('SELECT * FROM Admin WHERE username=%s', (username,))
        admin = cur.fetchone()
        cur.close(); conn.close()
        if admin:
            stored = admin.get('password')
            # support both hashed and plaintext sample passwords
            if (stored and check_password_hash(stored, password)) or (stored == password):
                session['admin_id'] = admin['id']
                return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials')
    return render_template('admin_login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out')
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute('SELECT * FROM Company')
    companies = cur.fetchall()
    cur.close(); conn.close()
    return render_template('admin_dashboard.html', companies=companies)

@app.route('/admin/company/<int:company_id>/set_status/<status>')
def admin_set_company_status(company_id,status):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    if status not in ('Approved','Rejected'):
        flash('Invalid status')
        return redirect(url_for('admin_dashboard'))
    conn = get_db(); cur = conn.cursor()
    cur.execute('UPDATE Company SET status=%s WHERE id=%s', (status, company_id))
    conn.commit(); cur.close(); conn.close()
    flash('Company status updated')
    return redirect(url_for('admin_dashboard'))

@app.route('/jobs')
def jobs_list():
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute("SELECT j.*, c.name AS company_name FROM Job j JOIN Company c ON j.company_id=c.id WHERE c.status='Approved'")
    jobs = cur.fetchall()
    cur.close(); conn.close()
    return render_template('jobs.html', jobs=jobs)

@app.route('/company/<int:company_id>/add_job', methods=['GET','POST'])
def add_job(company_id):
    # require company to be logged in and match the company_id
    if 'company_id' not in session or session['company_id'] != company_id:
        flash('Please login as the company to add jobs')
        return redirect(url_for('company_login'))
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute('SELECT * FROM Company WHERE id=%s', (company_id,))
    comp = cur.fetchone()
    if not comp or comp['status'] != 'Approved':
        flash('Company not approved to add jobs')
        return redirect(url_for('company_dashboard'))
    if request.method == 'POST':
        role = request.form['role']
        salary = request.form['salary']
        eligibility_cgpa = request.form['eligibility_cgpa']
        cur.execute('INSERT INTO Job (company_id,role,salary,eligibility_cgpa) VALUES (%s,%s,%s,%s)',
                    (company_id, role, salary, eligibility_cgpa))
        conn.commit(); cur.close(); conn.close()
        flash('Job added')
        return redirect(url_for('jobs_list'))
    cur.close(); conn.close()
    return render_template('add_job.html', company=comp)

@app.route('/apply/<int:job_id>', methods=['POST'])
def apply_job(job_id):
    if 'student_id' not in session:
        flash('Please login as student')
        return redirect(url_for('student_login'))
    student_id = session['student_id']
    conn = get_db(); cur = conn.cursor()
    cur.execute('INSERT INTO Application (student_id,job_id,status,applied_at) VALUES (%s,%s,%s,%s)',
                (student_id, job_id, 'Applied', datetime.utcnow()))
    conn.commit(); cur.close(); conn.close()
    flash('Application submitted')
    return redirect(url_for('jobs_list'))

@app.route('/admin/applications')
def admin_applications():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    conn = get_db(); cur = conn.cursor(dictionary=True)
    cur.execute('''SELECT a.*, s.name AS student_name, j.role AS job_role, c.name AS company_name
                   FROM Application a
                   JOIN Student s ON a.student_id=s.id
                   JOIN Job j ON a.job_id=j.id
                   JOIN Company c ON j.company_id=c.id
                ''')
    apps = cur.fetchall()
    cur.close(); conn.close()
    return render_template('admin_applications.html', applications=apps)

if __name__ == '__main__':
    app.run(debug=True)
