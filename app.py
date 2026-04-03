from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from fpdf import FPDF
from datetime import datetime
from config import Config
from db import get_db_connection
import pymysql

app = Flask(__name__)
app.config.from_object(Config)

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        conn = get_db_connection()
        try:
             with conn.cursor() as cursor:
                 cursor.execute('SELECT * FROM users WHERE email=%s', (email,))
                 user = cursor.fetchone()
                 if user and check_password_hash(user['password_hash'], password):
                     session['user_id'] = user['id']
                     session['user_name'] = user['name']
                     session['is_premium'] = user['is_premium']
                     flash('Login successful!', 'success')
                     return redirect(url_for('dashboard'))
                 else:
                     flash('Invalid email or password.', 'danger')
        except pymysql.MySQLError as e:
            flash(f'Database error: {e}', 'danger')
        finally:
            conn.close()
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = get_db_connection()
        try:
             with conn.cursor() as cursor:
                 cursor.execute('SELECT * FROM users WHERE email=%s', (email,))
                 if cursor.fetchone():
                     flash('Email already registered!', 'danger')
                     return redirect(url_for('register'))
                 
                 hashed_pw = generate_password_hash(password)
                 cursor.execute('INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)',
                                 (name, email, hashed_pw))
             conn.commit()
             flash('Registration successful! Please login.', 'success')
             return redirect(url_for('login'))
        except pymysql.MySQLError as e:
             conn.rollback()
             flash(f'Database error: {e}', 'danger')
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))



@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    user_trips = []
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT * FROM trips WHERE user_id=%s ORDER BY created_at DESC', (user_id,))
            user_trips = cursor.fetchall()
    except pymysql.MySQLError as e:
        flash(f'Database error: {e}', 'danger')
    finally:
        conn.close()
    
    return render_template('dashboard.html', trips=user_trips)


import requests
import urllib.parse

class ChecklistEngine:
    def __init__(self, user_id, destination, duration, trip_type, season):
        self.user_id = user_id
        self.destination = destination.lower()
        self.duration = int(duration) if duration else 3
        self.trip_type = trip_type
        self.season = season
        self.items = []
        
    def add_item(self, name, category, priority):
        # Prevent duplicates by name
        if not any(i['name'] == name for i in self.items):
            self.items.append({"name": name, "category": category, "priority": priority})
            
    def get_base_items(self):
        # Quantity based logic
        self.add_item("Passport & ID", "Essentials", "High")
        self.add_item("Wallet & Cash/Cards", "Essentials", "High")
        self.add_item("Travel Tickets & Itinerary", "Essentials", "High")
        self.add_item("Phone & Charger", "Electronics", "High")
        self.add_item("Universal Adapter", "Electronics", "Medium")
        self.add_item("House Keys", "Essentials", "High")
        self.add_item("Medications & Prescriptions", "Essentials", "High")
        
        self.add_item("Toothbrush & Paste", "Toiletries", "Medium")
        self.add_item("Deodorant/Perfume", "Toiletries", "Medium")
        
        # Quantity
        self.add_item(f"{self.duration}x Underwear", "Clothing", "High")
        self.add_item(f"{self.duration}x Socks", "Clothing", "Medium")
        self.add_item("Sleepwear / Pajamas", "Clothing", "Medium")
        self.add_item("Comfortable Walking Shoes", "Clothing", "High")
        
        outfits = self.duration
        if self.duration > 7:
            outfits = (self.duration // 2) + 1 # Expecting laundry
            self.add_item("Laundry Bag", "Essentials", "Low")
            
        self.add_item(f"{outfits}x Outfits/Tops", "Clothing", "High")
        self.add_item(f"{outfits // 2 if outfits // 2 > 0 else 1}x Pants/Bottoms", "Clothing", "High")
        
    def get_trip_based_items(self):
        if self.trip_type == 'Business':
            self.add_item('Laptop & Charger', 'Electronics', 'High')
            self.add_item('Formal Attire', 'Clothing', 'High')
            self.add_item('Notebook & Pen', 'Essentials', 'Medium')
        elif self.trip_type == 'Adventure':
            self.add_item('Hiking Boots', 'Clothing', 'High')
            self.add_item('First Aid Kit', 'Essentials', 'High')
            self.add_item('Power Bank', 'Electronics', 'High')
        elif self.trip_type == 'Leisure':
            self.add_item('Camera', 'Electronics', 'Medium')
            self.add_item('Sunglasses', 'Essentials', 'Medium')
            self.add_item('Comfortable Walking Shoes', 'Clothing', 'High')
        elif self.trip_type == 'Family':
            self.add_item('Snacks', 'Food', 'High')
            self.add_item('Wet Wipes', 'Toiletries', 'High')
            self.add_item('Games/Toys', 'Entertainment', 'Medium')
            
    def get_weather_based_items(self):
        try:
            url = f"https://wttr.in/{urllib.parse.quote(self.destination)}?format=j1"
            resp = requests.get(url, timeout=3)
            if resp.status_code == 200:
                data = resp.json()
                temp = float(data['current_condition'][0]['temp_C'])
                desc = data['current_condition'][0]['weatherDesc'][0]['value'].lower()
                
                if temp >= 25:
                    self.add_item('Light Breathable Clothes', 'Clothing', 'High')
                    self.add_item('Deodorant', 'Toiletries', 'Medium')
                elif temp <= 15:
                    self.add_item('Warm Jacket / Coat', 'Clothing', 'High')
                    
                if 'rain' in desc or 'shower' in desc or 'drizzle' in desc:
                    self.add_item('Umbrella / Raincoat', 'Essentials', 'High')
        except Exception:
            pass
            
    def get_season_based_items(self):
        if self.season == 'Summer':
            self.add_item('Sunscreen', 'Toiletries', 'High')
            self.add_item('Swimwear', 'Clothing', 'Medium')
            self.add_item('Hat/Cap', 'Clothing', 'Medium')
        elif self.season == 'Winter':
            self.add_item('Gloves & Scarf', 'Clothing', 'High')
            self.add_item('Thermal Wear', 'Clothing', 'High')
        elif self.season == 'Monsoon':
            self.add_item('Waterproof Cover/Bag', 'Essentials', 'High')
            self.add_item('Mosquito Repellent', 'Toiletries', 'High')
            
    def get_context_based_items(self):
        if 'beach' in self.destination or 'goa' in self.destination or 'maldives' in self.destination:
            self.add_item('Flip Flops', 'Clothing', 'Medium')
            self.add_item('Beach Towel', 'Essentials', 'Medium')
        elif 'mountain' in self.destination or 'himalaya' in self.destination or 'alps' in self.destination:
            self.add_item('Trekking Shoes', 'Clothing', 'High')
            self.add_item('Fleece Jacket', 'Clothing', 'High')
            
    def get_personalized_items(self, conn):
        try:
            with conn.cursor() as cursor:
                # Find the most recently added custom items by this user across trips
                cursor.execute('''
                    SELECT item_name FROM checklists c
                    JOIN trips t ON c.trip_id = t.id
                    WHERE t.user_id = %s
                    GROUP BY item_name
                    ORDER BY COUNT(*) DESC LIMIT 2
                ''', (self.user_id,))
                frequent_items = cursor.fetchall()
                for row in frequent_items:
                    # Only append if not added
                    self.add_item(row['item_name'], 'Personalized', 'Medium')
        except Exception:
            pass

    def generate(self, conn):
        self.get_base_items()
        self.get_trip_based_items()
        self.get_weather_based_items()
        self.get_season_based_items()
        self.get_context_based_items()
        self.get_personalized_items(conn)
        return self.items

def generate_items(user_id, destination, duration, trip_type, season, conn):
    engine = ChecklistEngine(user_id, destination, duration, trip_type, season)
    return engine.generate(conn)

@app.route('/generate_checklist', methods=['POST'])
def generate_checklist():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    user_id = session['user_id']
    destination = request.form.get('destination')
    duration = request.form.get('duration')
    trip_type = request.form.get('trip_type')
    season = request.form.get('season')

    
    conn = get_db_connection()
    
    # Pass user_id and conn to new logic
    items = generate_items(user_id, destination, duration, trip_type, season, conn)
    
    try:
        with conn.cursor() as cursor:
            # Insert trip
            cursor.execute('''INSERT INTO trips (user_id, destination, duration, trip_type, season) 
                              VALUES (%s, %s, %s, %s, %s)''', 
                           (user_id, destination, duration, trip_type, season))
            trip_id = cursor.lastrowid
            
            # Insert checklist items with category and priority
            for item in items:
                cursor.execute('''INSERT INTO checklists (trip_id, item_name, category, priority) 
                                  VALUES (%s, %s, %s, %s)''', 
                                  (trip_id, item['name'], item['category'], item['priority']))
        conn.commit()
        flash('Checklist generated successfully!', 'success')
        return redirect(url_for('view_checklist', trip_id=trip_id))
    except pymysql.MySQLError as e:
        conn.rollback()
        flash(f'Database error: {e}', 'danger')
        return redirect(url_for('dashboard'))
    finally:
        conn.close()

@app.route('/view_checklist/<int:trip_id>')
def view_checklist(trip_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT * FROM trips WHERE id=%s AND user_id=%s', (trip_id, session['user_id']))
            trip = cursor.fetchone()
            if not trip:
                flash('Trip not found or unauthorized.', 'danger')
                return redirect(url_for('dashboard'))
                
            cursor.execute('SELECT * FROM checklists WHERE trip_id=%s', (trip_id,))
            items = cursor.fetchall()
            
            return render_template('checklist.html', trip=trip, items=items)
    finally:
        conn.close()

@app.route('/update_item/<int:item_id>', methods=['POST'])
def update_item(item_id):
    if 'user_id' not in session:
         return jsonify({'success': False}), 401
         
    data = request.get_json()
    is_checked = data.get('is_checked', False)
    
    conn = get_db_connection()
    try:
         with conn.cursor() as cursor:
             cursor.execute('UPDATE checklists SET is_checked=%s WHERE id=%s', (is_checked, item_id))
         conn.commit()
         return jsonify({'success': True})
    except Exception as e:
         return jsonify({'success': False, 'error': str(e)}), 500
    finally:
         conn.close()

@app.route('/delete_item/<int:item_id>', methods=['POST'])
def delete_item(item_id):
    if 'user_id' not in session:
         return jsonify({'success': False}), 401
         
    conn = get_db_connection()
    try:
         with conn.cursor() as cursor:
             cursor.execute('DELETE FROM checklists WHERE id=%s', (item_id,))
         conn.commit()
         return jsonify({'success': True})
    except Exception as e:
         return jsonify({'success': False, 'error': str(e)}), 500
    finally:
         conn.close()

@app.route('/add_checklist_item/<int:trip_id>', methods=['POST'])
def add_checklist_item(trip_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    item_name = request.form.get('item_name')
    if item_name:
         conn = get_db_connection()
         try:
             with conn.cursor() as cursor:
                 cursor.execute('INSERT INTO checklists (trip_id, item_name) VALUES (%s, %s)', (trip_id, item_name))
             conn.commit()
             flash('Item added successfully.', 'success')
         finally:
             conn.close()
             
    return redirect(url_for('view_checklist', trip_id=trip_id))

@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT * FROM trips WHERE user_id=%s ORDER BY created_at DESC', (session['user_id'],))
            trips = cursor.fetchall()
            return render_template('history.html', trips=trips)
    finally:
        conn.close()

@app.route('/download_pdf/<int:trip_id>')
def download_pdf(trip_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT * FROM trips WHERE id=%s AND user_id=%s', (trip_id, session['user_id']))
            trip = cursor.fetchone()
            if not trip:
                return redirect(url_for('dashboard'))
                
            cursor.execute('SELECT * FROM checklists WHERE trip_id=%s', (trip_id,))
            items = cursor.fetchall()
            
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=16, style='B')
            title_text = f"TravelBuddy Checklist: {trip['destination']}".encode('latin-1', 'replace').decode('latin-1')
            pdf.cell(200, 10, txt=title_text, ln=True, align='C')
            
            pdf.set_font("Arial", size=12)
            subtitle_text = f"Duration: {trip['duration']} Days | Type: {trip['trip_type']} | Season: {trip['season']}".encode('latin-1', 'replace').decode('latin-1')
            pdf.cell(200, 10, txt=subtitle_text, ln=True, align='C')
            pdf.ln(5)
            
            pdf.set_font("Arial", size=10, style='I')
            pdf.cell(200, 10, txt="Formatted Export", ln=True, align='C')
            pdf.ln(5)
            # Group items by category
            categorized_items = {}
            for item in items:
                cat = item.get('category', 'Other')
                if cat not in categorized_items:
                    categorized_items[cat] = []
                categorized_items[cat].append(item)
            
            for cat, cat_items in categorized_items.items():
                pdf.set_font("Arial", size=14, style='B')
                category_title = f"{cat}".encode('latin-1', 'replace').decode('latin-1')
                pdf.cell(200, 10, txt=category_title, ln=True)
                pdf.set_font("Arial", size=12)
                for item in cat_items:
                    status = "[X]" if item['is_checked'] else "[ ]"
                    item_text = f"    {status} {item['item_name']} (Priority: {item['priority']})".encode('latin-1', 'replace').decode('latin-1')
                    pdf.cell(200, 8, txt=item_text, ln=True)
                pdf.ln(3)
                
            pdf_out = pdf.output()
            # fpdf2 returns bytearray, older fpdf returns string. Normalize it:
            if isinstance(pdf_out, str):
                pdf_out = pdf_out.encode('latin1', 'replace')
            else:
                pdf_out = bytes(pdf_out)
                
            response = make_response(pdf_out)
            response.headers.set('Content-Type', 'application/pdf')
            response.headers.set('Content-Disposition', f'attachment; filename="checklist_{trip.get("destination", "trip")}.pdf"')
            return response
    finally:
        conn.close()

@app.route('/route_optimizer', methods=['GET', 'POST'])
def route_optimizer():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    routes = None
    source = ''
    destination = ''
    
    if request.method == 'POST':
        source = request.form.get('source', '')
        destination = request.form.get('destination', '')
        
        # Simple mocked/heuristic data for Route & Transport Optimizer
        routes = [
            {
                'type': 'Flight',
                'icon': 'fa-plane',
                'duration': '2h 15m',
                'price': '₹4,500 - ₹7,000',
                'details': 'Direct flight availability typically optimal. Fastest travel option.',
                'color': 'primary'
            },
            {
                'type': 'Train',
                'icon': 'fa-train',
                'duration': '12h 30m',
                'price': '₹1,200 - ₹2,500',
                'details': 'Overnight journey via express trains. Scenic and cost-effective.',
                'color': 'success'
            },
            {
                'type': 'Bus/Cab',
                'icon': 'fa-bus',
                'duration': '14h 00m',
                'price': '₹800 - ₹1,500',
                'details': 'Luxury sleeper buses or private cabs. Good for budget/flexible travel.',
                'color': 'warning'
            }
        ]
        
    return render_template('route_optimizer.html', routes=routes, source=source, destination=destination)



@app.route('/chat', methods=['POST'])
def chat():
    if 'user_id' not in session:
         return jsonify({'reply': 'Please login to use the AI Travel Assistant!'})
         
    data = request.get_json()
    msg = data.get('message', '').lower()
    
    import time
    time.sleep(0.8) # Simulate AI inference delay
    
    # Heuristic Engine
    if 'weather' in msg or 'rain' in msg or 'temperature' in msg:
         reply = "You can check the live weather right on your Dashboard! I automatically detect the temperature and adapt your packing list dynamically. ⛅"
    elif 'hotel' in msg or 'hospital' in msg or 'restaurant' in msg or 'map' in msg or 'nearby' in msg:
         reply = "When you open your generated checklist, you'll see my 'Explore' section with an interactive map showing nearby locations! 🗺️"
    elif 'pack' in msg or 'checklist' in msg or 'trip' in msg or 'plan' in msg:
         reply = "I can definitely help you build a checklist! Just head to your Dashboard, enter your destination, and I'll generate a tailored list using live intelligence."
    elif 'hi ' in msg or 'hello' in msg or msg.startswith('hi') or msg.startswith('hey'):
         reply = f"Hello {session.get('user_name', 'there')}! I am your AI TravelBuddy. How can I help you plan your next trip? ✈️"
    elif 'pdf' in msg or 'download' in msg or 'print' in msg:
         reply = "You can download your checklist anytime! Just open your checklist and click the red 'Export PDF' button. 📄"
    elif 'dark' in msg or 'mode' in msg or 'light' in msg or 'theme' in msg:
         reply = "Try clicking the Moon icon in the top right corner! Our glassmorphism UI dynamically shifts between premium dark and light modes. 🌙"
    elif 'delete' in msg or 'remove' in msg:
         reply = "You can safely remove items directly from your checklist interface easily by clicking the red trash can icon next to them."
    else:
         reply = "That's an interesting thought! While I am still learning open-ended topics, my main specialty is context-aware packing checklists and local intelligence. How can I assist you with your trips?"
         
    return jsonify({'reply': reply})



if __name__ == '__main__':
    app.run(debug=True)
