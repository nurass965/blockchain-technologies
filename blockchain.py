# Contains suggested lines from Gemini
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


def load_chain_suggested(filename="chain.json"): # suggested
    if not os.path.exists(filename): # suggested
        data = {"blocks": [create_genesis_block()], "pending": []} # suggested
        save_chain_suggested(data, filename) # suggested
        return data # suggested
    with open(filename, "r", encoding="utf-8") as f: # suggested
        return json.load(f) # suggested


def save_chain_suggested(data, filename="chain.json"): # suggested
    with open(filename, "w", encoding="utf-8") as f: # suggested
        json.dump(data, f, indent=2) # suggested