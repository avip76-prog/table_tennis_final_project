import cv2
import numpy as np
from flask import Flask, render_template_string, request, jsonify, send_file
import io

app = Flask(__name__)

TABLE_WIDTH_CM = 152.5
TABLE_LENGTH_CM = 274.0

image_points = []
H_matrix = None

def get_homography_matrix(pts_src):
    pts_dst = np.array([
        [0, 0],
        [TABLE_WIDTH_CM, 0],
        [TABLE_WIDTH_CM, TABLE_LENGTH_CM],
        [0, TABLE_LENGTH_CM]
    ], dtype=np.float32)
    pts_src_np = np.array(pts_src, dtype=np.float32)
    H, _ = cv2.findHomography(pts_src_np, pts_dst)
    return H

def create_synthetic_frame():
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    img[:] = (30, 30, 30)
    table_pts = np.array([[120, 100], [520, 100], [600, 400], [40, 400]], np.int32)
    cv2.fillPoly(img, [table_pts], (34, 139, 34))
    cv2.polylines(img, [table_pts], True, (255, 255, 255), 2)
    cv2.line(img, (320, 100), (320, 400), (255, 255, 255), 1)
    return img

def get_current_frame():
    global image_points, H_matrix
    
    cap = cv2.VideoCapture('/home/developer/projects/FinalProject/match.mp4')
    success = False
    if cap.isOpened():
        success, frame = cap.read()
    
    if not success:
        frame = create_synthetic_frame()
    
    cap.release()
    display_frame = frame.copy()

    for pt in image_points:
        cv2.circle(display_frame, (int(pt[0]), int(pt[1])), 6, (0, 0, 255), -1)

    if len(image_points) == 4:
        pts = np.array(image_points, np.int32).reshape((-1, 1, 2))
        cv2.polylines(display_frame, [pts], isClosed=True, color=(0, 255, 0), thickness=2)
        if H_matrix is None:
            H_matrix = get_homography_matrix(image_points)
            print("\n[SUCCESS] Homography Matrix Calculated!")
            print(H_matrix)

    _, buffer = cv2.imencode('.jpg', display_frame)
    return io.BytesIO(buffer.tobytes())

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Table Tennis Calibration</title>
    <style>
        body { font-family: Arial; text-align: center; background: #1e1e1e; color: white; margin-top: 20px; }
        #video-container { position: relative; display: inline-block; cursor: crosshair; }
        img { border: 2px solid #4CAF50; border-radius: 8px; }
        .btn { padding: 10px 20px; font-size: 16px; margin: 10px; cursor: pointer; background: #f44336; color: white; border: none; border-radius: 4px; }
    </style>
</head>
<body>
    <h2>כיול שולחן טניס שולחן</h2>
    <p>לחץ לפי הסדר: 1. שמאלית-עליונה | 2. ימנית-עליונה | 3. ימנית-תחתונה | 4. שמאלית-תחתונה</p>
    <div id="video-container">
        <img id="stream" src="/frame" onclick="sendPoint(event)">
    </div>
    <br>
    <button class="btn" onclick="resetPoints()">איפוס נקודות</button>

    <script>
        function refreshFrame() {
            document.getElementById('stream').src = '/frame?' + new Date().getTime();
        }

        function sendPoint(event) {
            const img = document.getElementById('stream');
            const rect = img.getBoundingClientRect();
            const scaleX = img.naturalWidth / img.clientWidth;
            const scaleY = img.naturalHeight / img.clientHeight;
            
            const x = Math.round((event.clientX - rect.left) * scaleX);
            const y = Math.round((event.clientY - rect.top) * scaleY);

            fetch('/add_point', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({x: x, y: y})
            }).then(() => refreshFrame());
        }

        function resetPoints() {
            fetch('/reset_points', {method: 'POST'})
            .then(() => refreshFrame());
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/frame')
def frame():
    img_io = get_current_frame()
    return send_file(img_io, mimetype='image/jpeg')

@app.route('/add_point', methods=['POST'])
def add_point():
    global image_points
    if len(image_points) < 4:
        data = request.json
        image_points.append((data['x'], data['y']))
        print(f"נקודה {len(image_points)} נוספה: ({data['x']}, {data['y']})")
    return jsonify({'status': 'ok'})

@app.route('/reset_points', methods=['POST'])
def reset_points():
    global image_points, H_matrix
    image_points = []
    H_matrix = None
    print("הנקודות אופסו.")
    return jsonify({'status': 'reset'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)