import json
import time
from kafka import KafkaProducer

class BounceKafkaProducer:
    def __init__(self, bootstrap_servers=['localhost:9092'], topic='table_tennis_bounces'):
        self.topic = topic
        self.producer = None
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            print(f"[KAFKA] Connected to broker at {bootstrap_servers}")
        except Exception as e:
            print(f"[KAFKA ERROR] Could not connect to Kafka broker: {e}")

    def send_bounce_event(self, x_cm, y_cm, timestamp=None):
        if timestamp is None:
            timestamp = time.time()
            
        payload = {
            'event_type': 'bounce',
            'timestamp': timestamp,
            'position_x_cm': round(x_cm, 2),
            'position_y_cm': round(y_cm, 2)
        }
        
        if self.producer:
            self.producer.send(self.topic, value=payload)
            self.producer.flush()
            print(f"[KAFKA SENT] Topic: {self.topic} | Payload: {payload}")
        else:
            print(f"[KAFKA MOCK] {payload}")

if __name__ == '__main__':
    # בדיקת תקינות עצמאית
    kp = BounceKafkaProducer()
    kp.send_bounce_event(76.25, 137.0)