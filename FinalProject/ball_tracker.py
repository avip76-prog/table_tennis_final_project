import cv2
import numpy as np

# גודל שולחן תקני בס"מ
TABLE_WIDTH_CM = 152.5
TABLE_LENGTH_CM = 274.0

class TableTennisTracker:
    def __init__(self, homography_matrix=None):
        self.H = homography_matrix
        # טווח צבע HSV לזיהוי כדור טניס שולחן (לבן / בהיר)
        self.lower_ball = np.array([0, 0, 200])
        self.upper_ball = np.array([180, 55, 255])
        
        self.trajectory = [] # שמירת קואורדינטות הכדור לאורך זמן
        self.bounces = []    # שמירת נקודות הפגיעה בשולחן

    def set_homography(self, H):
        self.H = H

    def pixel_to_real_world(self, px, py):
        """המרת נקודת פיקסל בפריים לקואורדינטה בס"מ על השולחן"""
        if self.H is None:
            return None
        pt = np.array([px, py, 1.0], dtype=np.float32).reshape(3, 1)
        real_pt = np.dot(self.H, pt)
        real_pt /= real_pt[2]
        return float(real_pt[0]), float(real_pt[1])

    def detect_ball(self, frame):
        """זיהוי מיקום הכדור בפריים לפי צבע וצורה"""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_ball, self.upper_ball)
        
        # ניקוי רעשים בתמונה
        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)

        contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        center = None

        if len(contours) > 0:
            # מציאת הקונטור הגדול ביותר שמתאים לממדי כדור
            c = max(contours, key=cv2.contourArea)
            ((x, y), radius) = cv2.minEnclosingCircle(c)
            
            if 3 < radius < 25: # סינון רדיוס מתאים לכדור בפריים
                M = cv2.moments(c)
                if M["m00"] > 0:
                    center = (int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"]))
        
        return center

    def check_bounce(self):
        """זיהוי נקודת Bounce לפי שינוי כיוון התנועה הציר ה-Y"""
        if len(self.trajectory) < 5:
            return False

        # בדיקת נקודת קיצון (Local Minimum / Maximum ב-Y)
        y_coords = [p[1] for p in self.trajectory[-5:]]
        
        # אם הנקודה האמצעית גבוהה מסיביבתה (בפיקסלים Y גדל כלפי מטה)
        if y_coords[2] > y_coords[0] and y_coords[2] > y_coords[1] and \
           y_coords[2] > y_coords[3] and y_coords[2] > y_coords[4]:
            
            bounce_pixel = self.trajectory[-3]
            real_coords = self.pixel_to_real_world(bounce_pixel[0], bounce_pixel[1])
            
            if real_coords:
                self.bounces.append({
                    'pixel': bounce_pixel,
                    'real_cm': real_coords
                })
                print(f"[BOUNCE DETECTED] Pixel: {bounce_pixel} -> Real World (cm): {real_coords}")
                return True
        return False

    def process_frame(self, frame):
        ball_center = self.detect_ball(frame)
        
        if ball_center:
            self.trajectory.append(ball_center)
            self.check_bounce()
        
        # ציור מסלול הכדור
        for i in range(1, len(self.trajectory)):
            if self.trajectory[i - 1] is None or self.trajectory[i] is None:
                continue
            cv2.line(frame, self.trajectory[i - 1], self.trajectory[i], (0, 255, 255), 2)

        # ציור נקודות ה-Bounce בסימון X אדום
        for b in self.bounces:
            px, py = b['pixel']
            cv2.drawMarker(frame, (px, py), (0, 0, 255), cv2.MARKER_CROSS, 15, 2)

        return frame

if __name__ == '__main__':
    print("Table Tennis Tracker Initialized Successfully!")