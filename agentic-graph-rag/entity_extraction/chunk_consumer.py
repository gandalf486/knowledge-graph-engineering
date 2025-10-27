import pika
import json
import logging
from asyncio import get_event_loop, ensure_future
from .main import process_chunk
from functools import partial

def on_message(ch, method, properties, body, loop):
    """Callback that schedules the async processing of a message."""
    try:
        chunk_data = json.loads(body)
        # Schedule the async task on the event loop
        ensure_future(process_and_ack(ch, method, chunk_data), loop=loop)
    except Exception as e:
        logging.error(f"Error decoding message body: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

async def process_and_ack(ch, method, chunk_data):
    """Asynchronously process the chunk and then acknowledge the message."""
    try:
        await process_chunk(chunk_data)
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        logging.error(f"Failed to process chunk: {e}, rejecting message.")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False) # Avoid requeue loops

def start_consumer():
    """Starts the Pika consumer and integrates with the asyncio event loop."""
    connection = pika.BlockingConnection(pika.ConnectionParameters('localhost'))
    channel = connection.channel()
    channel.queue_declare(queue='chunks')
    channel.basic_qos(prefetch_count=5)
    loop = get_event_loop()

    on_message_callback = partial(on_message, loop=loop)
    channel.basic_consume(queue='chunks', on_message_callback=on_message_callback)
    logging.info("Started async chunk consumer.")
    # Use the event loop to drive the Pika connection's I/O
    loop.run_forever()
