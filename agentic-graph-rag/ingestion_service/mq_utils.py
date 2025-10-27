import pika
import json
from infra.config import settings

def publish_to_ingestion_queue(message: dict):
    credentials = pika.PlainCredentials(settings.MQ_USER, settings.MQ_PASSWORD)
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host=settings.MQ_HOST, port=settings.MQ_PORT, credentials=credentials)
    )
    channel = connection.channel()
    channel.queue_declare(queue=settings.MQ_INGESTION_QUEUE, durable=True)
    channel.basic_publish(
        exchange='',
        routing_key=settings.MQ_INGESTION_QUEUE,
        body=json.dumps(message),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    connection.close()
