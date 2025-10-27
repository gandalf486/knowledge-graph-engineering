
import time
import pika
import logging
from .storage import get_pending_outbox_events, mark_outbox_event_sent

def publish_event(event_type, payload):
    connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
    channel = connection.channel()
    channel.queue_declare(queue=event_type)
    channel.basic_publish(exchange='', routing_key=event_type, body=payload)
    connection.close()

def relay_outbox():
    while True:
        events = get_pending_outbox_events()
        for event in events:
            event_id, event_type, payload = event
            try:
                # Deduplication: Only mark as sent if publish succeeds
                publish_event(event_type, payload)
                mark_outbox_event_sent(event_id)
                logging.info(f"Relayed outbox event {event_id} to {event_type}")
            except Exception as e:
                logging.error(f"Failed to relay outbox event {event_id}: {e}")
        time.sleep(2)
