import json, os, secrets
from functools import wraps
import joblib, pandas as pd, pymysql
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY') or secrets.token_hex(32)
bundle = joblib.load(os.path.join(app.root_path, 'model.joblib'))
model, FEATURES = bundle['model'], bundle['features']
HOME = {'officer': 'predict', 'admin': 'history'}

def query(sql, args=()):
    con = pymysql.connect(host=os.getenv('DB_HOST', 'localhost'), user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', ''), database='rp_huye_admission',
        autocommit=True, cursorclass=pymysql.cursors.DictCursor)
    with con, con.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()

def seed_users():
    for name, pw, role in [('officer', 'Officer@123', 'officer'), ('admin', 'Admin@123', 'admin')]:
        query('INSERT IGNORE INTO users (username,password_hash,role) VALUES (%s,%s,%s)',
              (name, generate_password_hash(pw), role))

def only(role):
    def wrap(view):
        @wraps(view)
        def inner(*a, **k):
            if 'role' not in session:
                return redirect(url_for('login'))
            if session['role'] != role:
                abort(403)
            return view(*a, **k)
        return inner
    return wrap

@app.before_request
def csrf():
    session.setdefault('token', secrets.token_hex(16))
    if request.method == 'POST' and request.form.get('token') != session['token']:
        abort(400)

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        rows = query('SELECT * FROM users WHERE username=%s', (request.form['username'],))
        if rows and check_password_hash(rows[0]['password_hash'], request.form['password']):
            session.clear()
            session.update(user=rows[0]['username'], role=rows[0]['role'])
            return redirect(url_for(HOME[session['role']]))
        flash('Wrong username or password.')
    elif 'role' in session:
        return redirect(url_for(HOME[session['role']]))
    return render_template('login.html')

@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/predict', methods=['GET', 'POST'])
@only('officer')
def predict():
    result = None
    if request.method == 'POST':
        try:
            name, ref = request.form['name'].strip(), request.form['ref'].strip()
            marks = {f: float(request.form[f]) for f in FEATURES}
            if not name or not ref or not all(0 <= v <= 100 for v in marks.values()):
                raise ValueError
        except ValueError:
            flash('Enter a name, a reference number and marks from 0 to 100.')
        else:
            # The outcome comes only from the trained model.
            proba = model.predict_proba(pd.DataFrame([marks]))[0]
            best = proba.argmax()
            result = {'name': name, 'prediction': str(model.classes_[best]),
                      'confidence': round(float(proba[best]) * 100, 2)}
            query('INSERT INTO applications (applicant_name,applicant_ref,marks,prediction,confidence,created_by) '
                  'VALUES (%s,%s,%s,%s,%s,%s)', (name, ref, json.dumps(marks),
                  result['prediction'], result['confidence'], session['user']))
    return render_template('predict.html', features=FEATURES, result=result)

@app.route('/history')
@only('admin')
def history():
    q = request.args.get('q', '').strip()
    like = f'%{q}%'
    rows = query('SELECT * FROM applications WHERE applicant_name LIKE %s OR applicant_ref LIKE %s '
                 'OR prediction LIKE %s OR status LIKE %s ORDER BY id DESC LIMIT 200', (like,) * 4)
    for r in rows:
        r['marks'] = json.loads(r['marks'])
    return render_template('history.html', rows=rows, q=q)

@app.post('/review/<int:app_id>')
@only('admin')
def review(app_id):
    status = request.form.get('status')
    if status not in ('Pending', 'Reviewed'):
        abort(400)
    query("UPDATE applications SET status=%s, reviewed_at=IF(%s='Reviewed',NOW(),NULL) WHERE id=%s",
          (status, status, app_id))
    return redirect(url_for('history'))

if __name__ == '__main__':
    seed_users()
    app.run(debug=False)
