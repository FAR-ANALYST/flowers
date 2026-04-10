import sqlite3
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# This creates the "Status" column so you can track progress
def init_db():
    conn = sqlite3.connect('florist.db')
    cursor = conn.cursor()
    # Adding 'status' to the SQL table
    cursor.execute('''CREATE TABLE IF NOT EXISTS orders 
        (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, paid REAL, balance REAL, status TEXT DEFAULT 'Confirmed')''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return render_template('index.html')

# This is the route for the florist to see the orders
@app.route('/admin')
def admin():
    conn = sqlite3.connect('florist.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders")
    orders = cursor.fetchall()
    conn.close()
    return render_template('admin.html', orders=orders)

# This updates the SQL status when you click a button
@app.route('/update-status/<int:order_id>/<string:new_status>')
def update_status(order_id, new_status):
    conn = sqlite3.connect('florist.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/submit-order', methods=['POST'])
def submit():
    name = request.form.get('name')
    paid = float(request.form.get('amount_paid', 0))
    balance = 150000 - paid
    conn = sqlite3.connect('florist.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO orders (name, paid, balance) VALUES (?, ?, ?)", (name, paid, balance))
    conn.commit()
    conn.close()
    return f"Order Received! Balance: UGX {balance:,}. <a href='/admin'>View Admin Panel</a>"

if __name__ == '__main__':
    app.run(debug=True)