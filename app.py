import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, Response
from supabase import create_client, Client

app = Flask(__name__)

# --- CLOUD DATABASE CONFIG ---
# Replace these with your keys from Supabase Settings > API
SUPABASE_URL = "YOUR_SUPABASE_URL_HERE"
SUPABASE_KEY = "YOUR_SUPABASE_ANON_KEY_HERE"
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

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

    data = {
        "customer_name": name,
        "phone_number": phone,
        "bouquet_type": bouquet,
        "custom_description": desc,
        "custom_note": note,
        "total_price": total,
        "amount_paid": paid,
        "balance": balance,
        "payment_method": method
    }

    try:
        # Save to Supabase Cloud
        response = supabase.table("orders").insert(data).execute()
        # Get the new ID assigned by the database
        order_id = response.data[0]['id']
        
        return render_template('index.html', 
                             receipt=True, 
                             order_id=order_id, 
                             paid=paid, 
                             balance=balance, 
                             bouquet=bouquet, 
                             c_name=name, 
                             c_phone=phone)
    except Exception as e:
        return f"Cloud Database Error: {e}"

@app.route('/track')
def track():
    order_id = request.args.get('order_id')
    order = None
    if order_id:
        try:
            response = supabase.table("orders").select("*").eq("id", order_id).execute()
            if response.data:
                order = response.data[0]
        except:
            pass
    return render_template('index.html', track_order=order, searched_id=order_id)

@app.route('/admin')
@requires_auth
def admin():
    # Fetch all orders sorted by newest first
    response = supabase.table("orders").select("*").order("id", desc=True).execute()
    orders = response.data
    return render_template('admin.html', orders=orders)

@app.route('/update_status/<int:order_id>/<string:status>', methods=['POST'])
@requires_auth
def update_status(order_id, status):
    status_map = {'working': 'Working on it', 'delivering': 'On the way', 'done': 'Delivered ✅'}
    new_status = status_map.get(status, 'Order Received')
    
    supabase.table("orders").update({"status": new_status}).eq("id", order_id).execute()
    return redirect(url_for('admin'))

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=10000)
