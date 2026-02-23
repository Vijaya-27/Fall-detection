from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
import cv2
import numpy as np
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'fall_detection_secret_key_2024'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

# Create upload folder if not exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# In-memory user storage (for demo purposes)
users = {}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def detect_fall(video_path):
    """
    Detect falls in video using OpenCV - Simple and effective approach
    Returns: (has_fall, message, output_path)
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        return False, "Error: Could not open video file", None
    
    # Get video properties
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0:
        fps = 30
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Parameters - tuned for actual fall detection
    min_contour_area = 5000
    frame_count = 0
    fall_count = 0
    normal_count = 0
    
    # Track person's shape over time
    shape_history = []
    
    # Output video writer
    output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'output_' + secure_filename(os.path.basename(video_path)))
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Initialize background subtractor
    fgbg = cv2.createBackgroundSubtractorMOG2(detectShadows=False)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        
        # Apply background subtraction
        fgmask = fgbg.apply(frame)
        
        # Remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Track largest contour
        max_area = 0
        best_rect = None
        
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > max_area and area > min_contour_area:
                max_area = area
                best_rect = cv2.boundingRect(cnt)
        
        if best_rect:
            x, y, w, h = best_rect
            
            # Calculate aspect ratio (height/width)
            # Standing person: tall and thin (high ratio)
            # Fallen person: short and wide (low ratio)
            aspect_ratio = float(h) / w if w > 0 else 0
            
            # Store shape history
            shape_history.append(aspect_ratio)
            if len(shape_history) > 30:
                shape_history.pop(0)
            
            # Detect fall based on aspect ratio change
            # Fall = person goes from tall (AR > 1) to horizontal (AR < 0.8)
            is_fall = False
            
            if len(shape_history) >= 5:
                # Check if there was a transition from tall to horizontal
                recent = shape_history[-5:]
                tall_frames = sum(1 for ar in recent if ar > 1.0)
                horizontal_frames = sum(1 for ar in recent if ar < 0.8)
                
                # If person was tall then became horizontal, it's a fall
                if tall_frames >= 2 and horizontal_frames >= 2:
                    is_fall = True
            
            # Alternative: Very low aspect ratio sustained
            if aspect_ratio < 0.6 and len(shape_history) >= 3:
                # Check if consistently low
                if sum(1 for ar in shape_history[-3:] if ar < 0.7) >= 2:
                    is_fall = True
            
            if is_fall:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 3)
                cv2.putText(frame, "FALL DETECTED!", (x, y - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                fall_count += 1
            else:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, f"Person - AR:{aspect_ratio:.1f}", (x, y - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                normal_count += 1
        else:
            # No person detected in frame
            if len(shape_history) > 0 and shape_history[-1] < 0.8:
                # Was in fall position last time
                fall_count += 1
        
        # Write frame
        out.write(frame)
        
        # Display info
        cv2.putText(frame, f"Frame: {frame_count} | Fall: {fall_count} | Normal: {normal_count}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Stop after enough frames
        if frame_count > 100:
            break
    
    cap.release()
    out.release()
    
    # Decision: If fall detected in more than 30% of analyzed frames, it's a fall
    total_detections = fall_count + normal_count
    if total_detections > 0 and fall_count > total_detections * 0.3:
        return True, "Fall Detected! Alert generated!", output_path
    elif fall_count > 5:
        # Even if some normal frames, if we have sustained fall detection
        return True, "Fall Detected! Alert generated!", output_path
    else:
        return False, "No fall detected - Person is safe", output_path

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        
        if username in users:
            flash('Username already exists!', 'error')
            return redirect(url_for('register'))
        
        users[username] = {'password': password, 'email': email}
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if username in users and users[username]['password'] == password:
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    result = None
    video_path = None
    
    if request.method == 'POST':
        if 'video' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['video']
        
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Process video for fall detection
            try:
                has_fall, message, output_path = detect_fall(filepath)
                result = {
                    'message': message,
                    'is_fall': has_fall,
                    'output_video': os.path.basename(output_path) if output_path else None,
                    'original_video': filename
                }
                flash(message, 'error' if has_fall else 'success')
            except Exception as e:
                flash(f'Error processing video: {str(e)}', 'error')
        else:
            flash('Invalid file type. Please upload MP4, AVI, MOV, or MKV files.', 'error')
    
    return render_template('dashboard.html', username=session['username'], result=result)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
