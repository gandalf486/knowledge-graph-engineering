import hashlib

def lsh_block(entity_text, num_buckets=100):
    # Simple LSH: hash the entity text and mod by num_buckets
    h = hashlib.sha256(entity_text.encode('utf-8')).hexdigest()
    return int(h, 16) % num_buckets
