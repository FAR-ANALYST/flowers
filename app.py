import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, Response
from supabase import create_client, Client

app = Flask(__name__)

# --- CLOUD DATABASE CONFIG ---
# These are pulled from your Render Environment Variables for security
SUPABASE_URL = "https://ohhleuwxyflqvywhugts.supabase.co"
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

# Initialize Supabase Client
supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception as e:
        print(f"Error connecting to Supabase: {e}")

# --- SECURITY & AUTHENTICATION ---
def check_auth(username, password):
    """Verifies admin credentials"""
    return username == 'FAROUK' and password == 'FAROUK2020'

def authenticate():
    """Sends a 401 response that enables basic auth"""
    return Response(
        'Could not verify your login level for that URL.\n'
        'You have to login with proper credentials', 401,
        {'WWW-Authenticate': 'Basic realm="Login Required"'}
    )

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/order', methods=['POST'])
def order():
    if not supabase:
        return "Database Connection Error. Please check Render Environment Variables."

    # Extract form data
    name = request.form.get('customer_name')
    phone = request.form.get('phone_number')
    bouquet = request.form.get('bouquet_type')
    desc = request.form.get('custom_description')
    note = request.form.get('custom_note')
    
    try:
        total = int(request.form.get('total_price', 0))
        paid = int(request.form.get('amount_paid', 0))
    except (ValueError, TypeError):
        total, paid = 0, 0
        
    balance = total - paid

    # Prepare data for Supabase
    order_data = {
        "customer_name": name,
        "phone_number": phone,
        "bouquet_type": bouquet,
        "custom_description": desc,
        "custom_note": note,
        "total_price": total,
        "amount_paid": paid,
        "balance": balance,
        "status": "Order Received 🌹"
    }

    try:
        response = supabase.table("orders").insert(order_data).execute()
        if response.data:
            order_id = response.data[0]['id']
            return render_template('index.html', 
                                 receipt=True, 
                                 order_id=order_id, 
                                 c_name=name, 
                                 bouquet=bouquet, 
                                 balance=balance)
        return "Error: Order could not be saved."
    except Exception as e:
        return f"Database Error: {str(e)}"

@app.route('/rate_order/<int:order_id>', methods=['POST'])
def rate_order(order_id):
    """Updates the order with customer feedback and delivery confirmation"""
    if not supabase:
        return "Database connection error."
    
    rating = request.form.get('rating')
    
    try:
        supabase.table("orders").update({
            "status": "Delivered & Confirmed ✅",
            "customer_rating": rating
        }).eq("id", order_id).execute()
        
        return render_template('index.html', feedback_success=True)
    except Exception as e:
        return f"Error submitting feedback: {str(e)}"

@app.route('/track')
def track():
    order_id = request.args.get('order_id')
    order_data = None
    if order_id and supabase:
        try:
            response = supabase.table("orders").select("*").eq("id", order_id).execute()
            if response.data:
                order_data = response.data[0]
        except:
            pass
    return render_template('index.html', track_order=order_data, searched_id=order_id)

@app.route('/admin')
@requires_auth
def admin():
    if not supabase:
        return "Admin Error: Database offline."
    try:
        response = supabase.table("orders").select("*").order("id", desc=True).execute()
        return render_template('admin.html', orders=response.data)
    except Exception as e:
        return f"Admin Access Error: {str(e)}"

@app.route('/update_status/<int:order_id>/<string:status>', methods=['POST'])
@requires_auth
def update_status(order_id, status):
    status_map = {
        'working': 'Working on it 🌿',
        'delivering': 'Out for Delivery 🚚',
        'done': 'Delivered ✅'
    }
    new_status = status_map.get(status, 'Order Received')
    try:
        supabase.table("orders").update({"status": new_status}).eq("id", order_id).execute()
    except:
        pass
    return redirect(url_for('admin'))

if __name__ == "__main__":
    # Render uses port 10000 by default
    app.run(host='0.0.0.0', port=10000)
