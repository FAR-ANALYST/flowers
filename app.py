import sqlite3
import csv
from io import StringIO
from flask import Flask, render_template, request, redirect, url_for, make_response

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('database.db')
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
            custom_note TEXT,
            payment_proof TEXT NOT NULL,
            total_price TEXT NOT NULL,
            status TEXT DEFAULT 'Order Received',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Initialize database on start
init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/order', methods=['POST'])
def order():
    name = request.form.get('customer_name')
    phone = request.form.get('phone_number')
    bouquet = request.form.get('bouquet_type')
    note = request.form.get('custom_note')
    proof = request.form.get('payment_proof')
    price = request.form.get('total_price')
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO orders 
            (customer_name, phone_number, bouquet_type, custom_note, payment_proof, total_price) 
            VALUES (?, ?, ?, ?, ?, ?)''', (name, phone, bouquet, note, proof, price))
        order_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return render_template('index.html', tracking_id=order_id)
    except Exception as e:
        return f"Database Error: {e}"

@app.route('/track')
def track():
    order_id = request.args.get('order_id')
    conn = get_db_connection()
    order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
    conn.close()
    return render_template('index.html', track_order=order, searched_id=order_id)

@app.route('/admin')
def admin():
    conn = get_db_connection()
    orders = conn.execute('SELECT * FROM orders ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin.html', orders=orders)

@app.route('/update_status/<int:order_id>/<string:status>', methods=['POST'])
def update_status(order_id, status):
    status_map = {
        'working': 'Order being worked on',
        'delivering': 'Delivery in progress',
        'done': 'Delivered ✅'
    }
    new_status = status_map.get(status, 'Order Received')
    conn = get_db_connection()
    conn.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, order_id))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/export_orders')
def export_orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, customer_name, phone_number, bouquet_type, payment_proof, total_price, status, created_at FROM orders")
    rows = cursor.fetchall()
    conn.close()
    si = StringIO()
    cw = csv.writer(si)
    cw.writerow(['ID', 'Customer', 'Phone', 'Bouquet', 'Payment ID', 'Price', 'Status', 'Date'])
    cw.writerows(rows)
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=florist_orders.csv"
    output.headers["Content-type"] = "text/csv"
    return output

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=10000)
