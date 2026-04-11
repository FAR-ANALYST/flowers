import sqlite3
import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, Response

app = Flask(__name__)

# --- SECURITY ---
def check_auth(username, password):
    return username == 'FAROUK' and password == 'FAROUK2020'

def authenticate():
    return Response('Login Required', 401, {'WWW-Authenticate': 'Basic realm="Login Required"'})

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

# --- PERSISTENT DATABASE PATH ---
# If /data exists (Render Disk), use it. Otherwise, use local directory.
DB_FOLDER = '/data' if os.path.exists('/data') else '.'
DB_PATH = os.path.join(DB_FOLDER, 'database.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            bouquet_type TEXT NOT NULL,
            custom_description TEXT,
            custom_note TEXT,
            total_price INTEGER,
            amount_paid INTEGER,
            balance INTEGER,
            payment_method TEXT,
            status TEXT DEFAULT 'Order Received',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/order', methods=['POST'])
def order():
    name = request.form.get('customer_name')
    phone = request.form.get('phone_number')
    bouquet = request.form.get('bouquet_type')
    desc = request.form.get('custom_description')
    note = request.form.get('custom_note')
    method = request.form.get('payment_method')
    
    total = int(request.form.get('total_price', 0))
    paid = int(request.form.get('amount_paid', 0))
    balance = total - paid

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO orders 
            (customer_name, phone_number, bouquet_type, custom_description, custom_note, total_price, amount_paid, balance, payment_method) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', (name, phone, bouquet, desc, note, total, paid, balance, method))
        order_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return render_template('index.html', receipt=True, order_id=order_id, paid=paid, balance=balance, bouquet=bouquet, c_name=name, c_phone=phone)
    except Exception as e:
        return f"Database Error: {e}"

@app.route('/track')
def track():
    order_id = request.args.get('order_id')
    order = None
    if order_id:
        conn = get_db_connection()
        order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
        conn.close()
    return render_template('index.html', track_order=order, searched_id=order_id)

@app.route('/admin')
@requires_auth
def admin():
    conn = get_db_connection()
    orders = conn.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin.html', orders=orders)

@app.route('/update_status/<int:order_id>/<string:status>', methods=['POST'])
@requires_auth
def update_status(order_id, status):
    status_map = {'working': 'Working on it', 'delivering': 'On the way', 'done': 'Delivered ✅'}
    new_status = status_map.get(status, 'Order Received')
    conn = get_db_connection()
    conn.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, order_id))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=10000)
