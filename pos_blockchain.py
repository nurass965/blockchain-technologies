import json
import os
import time

from merkle import merkle_root
from mysha.sha256 import sha256
from signature import sign, verify
from transactions import canonical, check, create_transaction, sign_transaction

CHAIN_FILE = "chain_pos.json"
GENESIS_STAKE = 50
REWARD = 10
ZERO_HASH = "0" * 64


def apply_transaction(unspent, tx):
    for tx_input in tx["inputs"]:
        del unspent[(tx_input["txid"], tx_input["index"])]
    for index, output in enumerate(tx["outputs"]):
        unspent[(tx["id"], index)] = {"txid": tx["id"], "index": index, **output}


def compute_utxos(blocks):
    unspent = {}
    for block in blocks:
        for tx in block["transactions"]:
            apply_transaction(unspent, tx)
    return list(unspent.values())


def get_stakes(utxos):
    stakes = {}
    for utxo in utxos:
        if utxo["locked"]:
            owner = tuple(utxo["owner"])
            stakes[owner] = stakes.get(owner, 0) + utxo["amount"]
    return stakes


def select_validator(stakes, prev_hash, block_number):
    total_stake = sum(stakes.values())
    if total_stake <= 0:
        raise ValueError("Нет заблокированных монет: некому создать блок")
    seed = int(sha256(prev_hash + str(block_number)), 16)
    ticket = seed % total_stake
    accumulated = 0
    for address in sorted(stakes):
        accumulated += stakes[address]
        if accumulated > ticket:
            return address


def block_hash(block):
    header = [
        block["index"],
        block["timestamp"],
        block["prev_hash"],
        block["merkle_root"],
        block["validator"],
    ]
    return sha256(canonical(header))


def build_block(index, prev_hash, validator, transactions):
    block = {
        "index": index,
        "timestamp": int(time.time()),
        "prev_hash": prev_hash,
        "merkle_root": merkle_root([canonical(tx) for tx in transactions]),
        "validator": None if validator is None else list(validator),
        "transactions": transactions,
        "signature": None,
    }
    block["hash"] = block_hash(block)
    return block


def create_genesis_block(victor_public_key):
    output = {"owner": victor_public_key, "amount": GENESIS_STAKE, "locked": True}
    tx = create_transaction("genesis", [], [output], "genesis")
    return build_block(0, ZERO_HASH, None, [tx])


def private_key_for(wallet, public_key):
    for account in wallet.accounts.values():
        if account["public_key"] == public_key:
            return account["private_key"]
    raise ValueError("В кошельке нет приватного ключа валидатора")


def select_transactions(utxos, pending):
    unspent = {(u["txid"], u["index"]): u for u in utxos}
    accepted = []
    for tx in pending:
        is_faucet = tx["type"] == "faucet"
        if check(tx, list(unspent.values()), system=is_faucet):
            apply_transaction(unspent, tx)
            accepted.append(tx)
    return accepted


def create_reward(validator, block_number):
    output = {"owner": validator, "amount": REWARD}
    return create_transaction("reward", [], [output], f"reward for block {block_number}")


def create_block(data, wallet):
    number = len(data["blocks"])
    prev_hash = data["blocks"][-1]["hash"]
    utxos = compute_utxos(data["blocks"])
    validator = select_validator(get_stakes(utxos), prev_hash, number)
    private_key = private_key_for(wallet, validator)

    transactions = select_transactions(utxos, data["pending"])
    transactions.append(create_reward(validator, number))

    block = build_block(number, prev_hash, validator, transactions)
    block["signature"] = sign(block["hash"], private_key)
    data["blocks"].append(block)
    data["pending"] = []
    return block


def save_chain(data, path=CHAIN_FILE):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_chain(victor_public_key, path=CHAIN_FILE):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    data = {"blocks": [create_genesis_block(victor_public_key)], "pending": []}
    save_chain(data, path)
    return data


def run_experiment(wallet, block_count=1000):
    stakes = {"Victor": 50, "Alice": 30, "Bob": 20}
    keys = {name: wallet.create_account(name) for name in stakes}
    data = {"blocks": [create_genesis_block(keys["Victor"])], "pending": []}

    for name in ("Alice", "Bob"):
        output = {"owner": keys[name], "amount": 100}
        data["pending"].append(create_transaction("faucet", [], [output], f"faucet for {name}"))
    faucet_block = create_block(data, wallet)

    for tx in faucet_block["transactions"]:
        if tx["type"] != "faucet":
            continue
        owner = tuple(tx["outputs"][0]["owner"])
        name = next(n for n, key in keys.items() if key == owner)
        outputs = [
            {"owner": owner, "amount": stakes[name], "locked": True},
            {"owner": owner, "amount": 100 - stakes[name]},
        ]
        stake = create_transaction("stake", [{"txid": tx["id"], "index": 0}], outputs)
        data["pending"].append(sign_transaction(stake, wallet.private_key(name)))
    create_block(data, wallet)

    actual = get_stakes(compute_utxos(data["blocks"]))
    assert actual == {keys[name]: amount for name, amount in stakes.items()}

    created = dict.fromkeys(keys.values(), 0)
    for _ in range(block_count):
        created[tuple(create_block(data, wallet)["validator"])] += 1

    total_stake = sum(stakes.values())
    print(f"Эксперимент: {block_count} блоков")
    print(f"{'Валидатор':<10}{'Стейк':>7}{'% стейка':>10}{'Блоков':>8}{'% блоков':>10}")
    for name, amount in stakes.items():
        count = created[keys[name]]
        print(
            f"{name:<10}{amount:>7}{100 * amount / total_stake:>10.1f}"
            f"{count:>8}{100 * count / block_count:>10.1f}"
        )
    assert sum(created.values()) == block_count


if __name__ == "__main__":
    import tempfile

    from wallet import Wallet

    with tempfile.TemporaryDirectory() as folder:
        wallet = Wallet(os.path.join(folder, "wallet.json"))
        victor = wallet.create_account("Victor")
        alice = wallet.create_account("Alice")
        path = os.path.join(folder, CHAIN_FILE)

        data = load_chain(victor, path)
        assert wallet.get_balance("Victor", compute_utxos(data["blocks"])) == {"available": 0, "locked": 50}

        faucet = create_transaction("faucet", [], [{"owner": alice, "amount": 100}], "faucet for Alice")
        data["pending"].append(faucet)
        block = create_block(data, wallet)
        save_chain(data, path)

        loaded = load_chain(victor, path)
        utxos = compute_utxos(loaded["blocks"])
        assert tuple(block["validator"]) == victor
        assert block["hash"] == block_hash(loaded["blocks"][1])
        assert verify(block["hash"], block["signature"], victor)
        assert wallet.get_balance("Alice", utxos) == {"available": 100, "locked": 0}
        assert wallet.get_balance("Victor", utxos) == {"available": 10, "locked": 50}
        assert loaded["pending"] == []

        stakes = {(3, 100): 30, (3, 200): 70}
        winners = [select_validator(stakes, ZERO_HASH, n) for n in range(100)]
        assert set(winners) == set(stakes)
        assert winners == [select_validator(stakes, ZERO_HASH, n) for n in range(100)]
        run_experiment(Wallet(os.path.join(folder, "experiment.json")))
        print("Все проверки пройдены")