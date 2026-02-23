# Fall Detection System

A web-based fall detection system using Flask and OpenCV motion detection.

## Features

- **User Authentication**: Register and login system
- **Video Upload**: Upload videos (MP4, AVI, MOV, MKV) for analysis
- **Fall Detection**: Real-time fall detection using OpenCV motion detection
- **Alert System**: Visual alerts when fall is detected

## Installation

1. Install the required dependencies:
```
bash
pip install -r requirements.txt
```

2. Run the Flask application:
```
bash
python app.py
```

3. Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

1. **Register**: Create a new account
2. **Login**: Use your credentials to access the dashboard
3. **Upload Video**: Select a video file to analyze
4. **View Results**: See if a fall was detected or not

## How It Works

The fall detection system uses OpenCV's background subtraction algorithm to detect motion in video frames. It analyzes:
- **Motion contours**: Identifies moving objects in the video
- **Aspect ratio**: Detects when a person transitions from standing to lying position
- **Consecutive frames**: Confirms fall detection after multiple frames showing potential fall

### Detection Criteria
- Minimum contour area: 5000 pixels
- Fall ratio threshold: 0.6 (height/width ratio)
- Consecutive frames required: 15 frames

## Project Structure

```
.
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── templates/
│   ├── login.html        # Login page
│   ├── register.html     # Registration page
│   └── dashboard.html    # Main dashboard with video upload
└── static/
    └── uploads/          # Video storage directory
```

## Technologies Used

- **Backend**: Flask (Python web framework)
- **Computer Vision**: OpenCV
- **Frontend**: HTML, CSS, JavaScript
- **Motion Detection**: Background Subtraction MOG2

## License

MIT License
