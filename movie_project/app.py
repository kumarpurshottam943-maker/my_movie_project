from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'aks_university_project_key'

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="movie_db"
    )

# --- 1. HOME PAGE ---
@app.route('/')
def index():
    search_text = request.args.get('search')
    industry_filter = request.args.get('industry')
    top_rated = request.args.get('top_rated')
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if search_text:
            query = "SELECT * FROM movies WHERE title LIKE %s"
            cursor.execute(query, ('%' + search_text + '%',))
        elif industry_filter:
            query = "SELECT * FROM movies WHERE industry = %s"
            cursor.execute(query, (industry_filter,))
        elif top_rated:
            query = "SELECT * FROM movies WHERE rating >= 8.5 ORDER BY rating DESC"
            cursor.execute(query)
        else:
            cursor.execute("SELECT * FROM movies")
        movies = cursor.fetchall()
        cursor.execute("SELECT COUNT(*) as total FROM movies")
        stats = cursor.fetchone()
        conn.close()
        msg = "Success"
    except Exception as e:
        movies, stats, msg = [], {'total': 0}, str(e)
    
    return render_template('index.html', movies=movies, db_status=msg, user=session.get('user'), stats=stats)

# --- 2. LOGIN & SIGNUP ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user'] = user['username']
            # सुरक्षा के लिए पासवर्ड को भी सेशन में डाल रहे हैं ताकि एडमिन चेक हो सके
            session['raw_password'] = password 
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Galat Username ya Password!")
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        hashed_pw = generate_password_hash(password)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, hashed_pw))
            conn.commit()
            conn.close()
            return redirect(url_for('login'))
        except Exception as e:
            return f"Error: {str(e)}"
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear() # Pura session saaf kar dega
    return redirect(url_for('index'))

# --- 3. STRICT ADMIN ROUTE (Double Verification) ---
@app.route('/admin_add_movie', methods=['GET', 'POST'])
def admin_add():
    current_user = session.get('user')
    current_pw = session.get('raw_password')

    # DOUBLE CHECK: Username AND Password
    if current_user != 'Rohit Chaurasiya' or current_pw != 'rohit@12345':
        return """
            <div style="text-align:center; margin-top:50px; font-family:sans-serif;">
                <h2 style="color:red;">⛔ Access Denied!</h2>
                <p>Aapke paas Admin rights nahi hain.</p>
                <a href="/">Home jayein</a>
            </div>
        """

    if request.method == 'POST':
        title = request.form.get('title')
        genre = request.form.get('genre')
        rating = request.form.get('rating')
        industry = request.form.get('industry')
        poster = request.form.get('poster')
        desc = request.form.get('desc')
        trailer = request.form.get('trailer')

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = """INSERT INTO movies (title, genre, rating, industry, poster_url, description, trailer_url) 
                       VALUES (%s, %s, %s, %s, %s, %s, %s)"""
            cursor.execute(query, (title, genre, rating, industry, poster, desc, trailer))
            conn.commit()
            conn.close()
            return "🎉 Movie successfully added! <a href='/'>Go to Home</a>"
        except Exception as e:
            return f"❌ Error: {str(e)}"

    return render_template('admin.html')

if __name__ == "__main__":
    app.run(debug=True)