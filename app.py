from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import numpy as np
import joblib
import tensorflow as tf
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Initialize database
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Load models and scalers
def load_models():
    global cnn_model, lstm_model, cnn_scaler, lstm_scaler
    
    try:
        cnn_model = tf.keras.models.load_model("models/cnn_model.h5")
        lstm_model = tf.keras.models.load_model("models/lstm_model.h5")
        cnn_scaler = joblib.load("models/scaler.pkl")
        lstm_scaler = joblib.load("models/lstm_scaler.pkl")
        print("Models loaded successfully")
    except Exception as e:
        print(f"Error loading models: {e}")

# Initialize app
init_db()
load_models()

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        
        hashed_password = generate_password_hash(password)
        
        try:
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
                          (username, hashed_password, email))
            conn.commit()
            conn.close()
            
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists', 'error')
    
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('dashboard.html', username=session['username'])

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        # Get form data
        input_data = [
            int(request.form['attack_neptune']),
            int(request.form['attack_normal']),
            int(request.form['attack_satan']),
            float(request.form['count']),
            float(request.form['dst_host_diff_srv_rate']),
            float(request.form['dst_host_same_src_port_rate']),
            float(request.form['dst_host_same_srv_rate']),
            int(request.form['dst_host_srv_count']),
            int(request.form['flag_S0']),
            int(request.form['flag_SF']),
            int(request.form['last_flag']),
            int(request.form['logged_in']),
            float(request.form['same_srv_rate']),
            float(request.form['serror_rate']),
            int(request.form['service_http'])
        ]
        
        # Convert to numpy array
        custom_input = np.array(input_data).reshape(1, -1)
        
        # CNN Prediction
        X_cnn = cnn_scaler.transform(custom_input)
        X_cnn = X_cnn[..., np.newaxis]
        cnn_pred_probs = cnn_model.predict(X_cnn)
        cnn_pred_class = np.argmax(cnn_pred_probs, axis=1)[0]
        
        # LSTM Prediction
        X_lstm = lstm_scaler.transform(custom_input)
        X_lstm = np.expand_dims(X_lstm, axis=1)
        lstm_pred_probs = lstm_model.predict(X_lstm)
        lstm_pred_class = np.argmax(lstm_pred_probs, axis=1)[0]
        
        # Map class numbers to attack types
        class_names = {
            0: "Normal",
            1: "D Dos",
            2: "Probe",
            3: "U 2 R",
            4: "R 2 L",
            # Add more mappings based on your model's classes
        }
        clss=["Normal","D Dos","Probe","U 2 R","R 2 L"]
        
        cnn_pred_name = class_names.get(cnn_pred_class, "Unknown")
        lstm_pred_name = class_names.get(lstm_pred_class, "Unknown")
        
        return render_template('result.html', 
                              cnn_pred_class=cnn_pred_class,
                              cnn_pred_name=cnn_pred_name,
                              cnn_pred_probs=cnn_pred_probs[0].tolist(),
                              lstm_pred_class=lstm_pred_class,
                              lstm_pred_name=lstm_pred_name,
                              lstm_pred_probs=lstm_pred_probs[0].tolist(),
                              clss=clss)
    
    return render_template('predict.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)