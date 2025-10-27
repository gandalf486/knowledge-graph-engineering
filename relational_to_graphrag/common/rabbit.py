import pika
from common.config import settings

def publish(queue_name: str, body: str):
    params = pika.URLParameters(settings.RABBITMQ_URL)
    conn = pika.BlockingConnection(params)
    ch = conn.channel()
    ch.queue_declare(queue=queue_name, durable=True)
    ch.basic_publish(exchange='', routing_key=queue_name, body=body)
    conn.close()
