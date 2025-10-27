import pika
import json
import logging
from infra.config import settings

def start_entity_consumer():
    credentials = pika.PlainCredentials(settings.MQ_USER, settings.MQ_PASSWORD)
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host=settings.MQ_HOST, port=settings.MQ_PORT, credentials=credentials)
    )
    channel = connection.channel()
    channel.queue_declare(queue="entities", durable=True)

    def callback(ch, method, properties, body):
        try:
            msg = json.loads(body)
            # TODO: Call embedding logic here
            logging.info(f"Received entity for embedding: {msg}")
        except Exception as e:
            logging.error(f"Failed to process entity: {e}")
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue="entities", on_message_callback=callback)
    logging.info("Started entity consumer for embedding service.")
    channel.start_consuming()
