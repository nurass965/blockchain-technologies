import json
import os
import time
from mysha.sha256 import sha256
from merkle import merkle_root


def calculate_block_hash(index, timestamp, prev_hash, root, miner, nonce):
    header = f"{index}|{timestamp}|{prev_hash}|{root}|{miner}|{nonce}"
    return sha256(header)


def create_genesis_block():
    records = ["Genesis block"]
    root = merkle_root(records)
    timestamp = int(time.time())
    block_hash = calculate_block_hash(0, timestamp, "0" * 64, root, "system", 0)
    return {
        "index": 0,
        "timestamp": timestamp,
        "prev_hash": "0" * 64,
        "merkle_root": root,
        "miner": "system",
        "nonce": 0,
        "hash": block_hash,
        "records": records
    }