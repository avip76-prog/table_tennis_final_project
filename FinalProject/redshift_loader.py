import json
import psycopg2
from kafka import KafkaConsumer

# הגדרות התחברות ל-AWS Redshift
REDSHIFT_HOST = "your-redshift-cluster-endpoint.amazonaws.com"
REDSHIFT_PORT = "5439"
REDSHIFT_DB = "dev"
REDSHIFT_USER = "awsuser"
REDSHIFT_PASSWORD = "YourPassword123"

def create_table_if_not_exists(conn):
    """יצירת טבלת היעד ב-Redshift אם אינה קיימת"""
    query = """
    CREATE TABLE IF NOT EXISTS table_tennis_bounces (
        event_id INT IDENTITY(1,1),
        event_type VARCHAR(20),
        event_timestamp TIMESTAMP,
        position_x_cm FLOAT,
        position_y_cm FLOAT,
        created_at TIMESTAMP DEFAULT GETDATE()
    );
    """
    with conn.cursor() as cursor:
        cursor.execute(query)
        conn.commit()
        print("[REDSHIFT] Table 'table_tennis_bounces' is ready.")

def consume_and_load():
    # התחברות ל-Kafka Topic
    consumer = KafkaConsumer(
        'table_tennis_bounces',
        bootstrap_servers=['localhost:9092'],
        value_deserializer=lambda m: json.loads(m.decode('utf-8')),
        auto_offset_reset='earliest',
        group_id='redshift_loader_group'
    )
    
    print("[KAFKA CONSUMER] Listening for bounce events...")

    try:
        conn = psycopg2.connect(
            dbname=REDSHIFT_DB,
            user=REDSHIFT_USER,
            password=REDSHIFT_PASSWORD,
            host=REDSHIFT_HOST,
            port=REDSHIFT_PORT
        )
        create_table_if_not_exists(conn)

        for message in consumer:
            data = message.value
            print(f"[CONSUMED] {data}")

            # הזרקת הנתונים ל-Redshift
            insert_query = """
            INSERT INTO table_tennis_bounces (event_type, event_timestamp, position_x_cm, position_y_cm)
            VALUES (%s, TIMESTAMP 'epoch' + %s * INTERVAL '1 second', %s, %s);
            """
            with conn.cursor() as cursor:
                cursor.execute(insert_query, (
                    data['event_type'],
                    data['timestamp'],
                    data['position_x_cm'],
                    data['position_y_cm']
                ))
                conn.commit()
                print("[REDSHIFT LOADED] Row inserted successfully.")

    except Exception as e:
        print(f"[REDSHIFT ERROR] {e}")

if __name__ == '__main__':
    consume_and_load()