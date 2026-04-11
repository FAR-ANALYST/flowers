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
        
        # We pass name and phone here to show them on the receipt
        return render_template('index.html', 
                             receipt=True, 
                             order_id=order_id, 
                             paid=paid, 
                             balance=balance, 
                             bouquet=bouquet,
                             c_name=name,
                             c_phone=phone)
    except Exception as e:
        return f"Error: {e}"
