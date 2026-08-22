from ball_tracker import TableTennisTracker
from kafka_producer import BounceKafkaProducer
from calibrate_web import H_matrix # מטריצת הכיול שנשמרה
import cv2

tracker = TableTennisTracker(homography_matrix=H_matrix)
producer = BounceKafkaProducer()

cap = cv2.VideoCapture('/home/developer/projects/FinalProject/match.mp4')

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    processed_frame = tracker.process_frame(frame)

    # אם זוהה bounce חדש, שידור ל-Kafka
    if len(tracker.bounces) > 0:
        last_bounce = tracker.bounces[-1]
        x_cm, y_cm = last_bounce['real_cm']
        producer.send_bounce_event(x_cm, y_cm)

cap.release()