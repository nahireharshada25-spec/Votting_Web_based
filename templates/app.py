from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2
import hashlib

app = Flask(__name__)
app.secret_key = "secret123"

# DB connection
conn = psycopg2.connect(
    host="localhost",
    database="voting_system",
    user="postgres",
    password="root"
)
cur = conn.cursor()

# ---------------- HOME (LOGIN PAGE) ----------------
@app.route('/')
def login_page():
    return render_template('index.html')


# ---------------- REGISTER PAGE ----------------
@app.route('/register')
def register_page():
    return render_template('register.html')


# ---------------- REGISTER ----------------
@app.route('/register', methods=['POST'])
def register():
    data = request.form

    if data['password'] != data['confirm_password']:
        return "Passwords do not match"

    password = hashlib.sha256(data['password'].encode()).hexdigest()

    try:
        cur.execute("""
            INSERT INTO voters 
            (fullname, age, gender, voterid, email, mobile, address, password)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            data['fullname'],
            data['age'],
            data['gender'],
            data['voterid'],
            data['email'],
            data['mobile'],
            data['address'],
            password
        ))

        conn.commit()
        return redirect(url_for('login_page'))

    except Exception as e:
        conn.rollback()
        return f"Error: {e}"


# ---------------- LOGIN ----------------
@app.route('/login', methods=['POST'])
def login():
    loginid = request.form['loginid']
    password = hashlib.sha256(request.form['password'].encode()).hexdigest()

    cur.execute("""
        SELECT * FROM voters 
        WHERE (email=%s OR voterid=%s) AND password=%s
    """, (loginid, loginid, password))

    user = cur.fetchone()

    if user:
        session['user_id'] = user[0]
        return redirect('/vote')
    else:
        return "Invalid Credentials ❌"


# ---------------- VOTE PAGE ----------------
@app.route('/vote')
def vote_page():
    if 'user_id' not in session:
        return redirect('/')
    return render_template('vote.html')


# ---------------- SUBMIT VOTE ----------------
@app.route('/vote', methods=['POST'])
def submit_vote():
    if 'user_id' not in session:
        return redirect('/')

    candidate = request.form['candidate']
    user_id = session['user_id']

    try:
        cur.execute("""
            INSERT INTO votes (voter_id, candidate)
            VALUES (%s, %s)
        """, (user_id, candidate))

        conn.commit()
        return redirect('/result')

    except Exception:
        return "You already voted!"


# ---------------- RESULT PAGE ----------------
@app.route('/result')
def result():
    cur.execute("""
        SELECT candidate, COUNT(*) 
        FROM votes 
        GROUP BY candidate
    """)
    data = cur.fetchall()

    results = {row[0]: row[1] for row in data}

    return render_template('result.html', results=results)


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)