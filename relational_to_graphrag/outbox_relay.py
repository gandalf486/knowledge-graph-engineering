import time
import json
from common.outbox import get_pending_events, mark_event_sent
from common.rabbit import publish

def run_loop():
    while True:
        events = get_pending_events()
        for event_id, event_type, payload in events:
            publish(event_type, payload)
            mark_event_sent(event_id)
        time.sleep(2)

if __name__ == '__main__':
    run_loop()
