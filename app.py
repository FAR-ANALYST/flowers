import sqlite3
import csv
from io import StringIO
from flask import Flask, render_template, request, redirect, url_for, make_response

app = Flask(__name__)

# Helper function to connect to the database
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/order', methods=['POST'])
def order():
    name = request.form.get('name')
    items = request.form.get('items')
    total = request.form.get('total')
    
    conn = get_db_connection()
    conn.execute('INSERT INTO orders (customer_name, items, total_price) VALUES (?, ?, ?)',
                 (name, items, total))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/admin')
def admin():
    conn = get_db_connection()
    # If the error persists, try removing 'ORDER BY id DESC' 
    # just to see if the page loads.
    orders = conn.execute('SELECT * FROM orders').fetchall()
    conn.close()
    return render_template('admin.html', orders=orders)

# --- NEW EXPORT LOGIC ---
@app.route('/export_orders')
def export_orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all orders from the table
    cursor.execute("SELECT id, customer_name, items, total_price, created_at FROM orders")
    rows = cursor.fetchall()
    conn.close()
    
    # Create the CSV data
    si = StringIO()
    cw = csv.writer(si)
    
    # Add Column Headers
    cw.writerow(['Order ID', 'Customer Name', 'Items Ordered', 'Total Price', 'Order Date'])
    cw.writerows(rows)
    
    # Create the response to trigger the browser download
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=florist_orders_backup.csv"
    output.headers["Content-type"] = "text/csv"
    
    return output

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=10000)
