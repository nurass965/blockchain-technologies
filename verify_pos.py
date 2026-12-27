import copy
import os
import tempfile

from merkle import merkle_root
from pos_blockchain import (
    GENESIS_STAKE,
    REWARD,
    ZERO_HASH,
    apply_transaction,
    block_hash,
    create_block,
    create_genesis_block,
    get_stakes,
    private_key_for,
    select_validator,
)
from signature import sign, verify
from transactions import canonical, create_transaction, sign_transaction, validate
from wallet import Wallet

FAUCET = 100


def check_header(block, number, prev_hash):
    if block["index"] != number:
        return "нарушен порядок номеров блоков"
    if block["prev_hash"] != prev_hash:
        return "prev_hash не совпадает с хэшем предыдущего блока"
    if block["merkle_root"] != merkle_root([canonical(tx) for tx in block["transactions"]]):
        return "merkle_root не совпадает с транзакциями"
    if block["hash"] != block_hash(block):
        return "неверный хэш блока"
    return None


def check_genesis(block):
    transactions = block["transactions"]
    if len(transactions) != 1 or transactions[0]["type"] != "genesis":
        return "в genesis должна быть ровно одна транзакция genesis"
    outputs = transactions[0]["outputs"]
    if (
        len(outputs) != 1
        or outputs[0]["amount"] != GENESIS_STAKE
        or outputs[0]["locked"] is not True
    ):
        return "genesis должен выдавать ровно 50 заблокированных монет"
    if block["validator"] is not None or block["signature"] is not None:
        return "у genesis не должно быть валидатора и подписи"
    return None


def check_validator(block, unspent, prev_hash):
    stakes = get_stakes(list(unspent.values()))
    expected = select_validator(stakes, prev_hash, block["index"])
    if tuple(block["validator"]) != expected:
        return "неверный валидатор"
    if not verify(block["hash"], block["signature"], expected):
        return "неверная подпись блока"
    rewards = [tx for tx in block["transactions"] if tx["type"] == "reward"]
    if len(rewards) != 1:
        return "в блоке должна быть ровно одна транзакция reward"
    outputs = rewards[0]["outputs"]
    if (
        len(outputs) != 1
        or outputs[0]["amount"] != REWARD
        or tuple(outputs[0]["owner"]) != expected
    ):
        return "reward должен выдавать ровно 10 монет валидатору блока"
    return None


def check_faucet(tx, victor, funded):
    outputs = tx["outputs"]
    if len(outputs) != 1 or outputs[0]["amount"] != FAUCET:
        return "faucet должен выдавать ровно 100 монет"
    owner = tuple(outputs[0]["owner"])
    if owner == victor:
        return "стартовому валидатору faucet не положен"
    if owner in funded:
        return "повторный faucet на один адрес"
    funded.add(owner)
    return None


def replay_block(block, unspent, victor, funded, seen_ids):
    for tx in block["transactions"]:
        if tx["id"] in seen_ids:
            return "повтор id транзакции"
        seen_ids.add(tx["id"])
        system = tx["type"] in ("faucet", "reward", "genesis")
        reason = validate(tx, list(unspent.values()), system=system, height=block["index"])
        if reason is None and tx["type"] == "faucet":
            reason = check_faucet(tx, victor, funded)
        if reason:
            return reason
        apply_transaction(unspent, tx)
    return None


def verify_chain(blocks):
    if not blocks:
        return False, "Цепочка пуста"
    unspent, funded, seen_ids = {}, set(), set()
    prev_hash, victor = ZERO_HASH, None

    for number, block in enumerate(blocks):
        try:
            reason = check_header(block, number, prev_hash)
            if reason is None:
                if number == 0:
                    reason = check_genesis(block)
                    if reason is None:
                        victor = tuple(block["transactions"][0]["outputs"][0]["owner"])
                else:
                    reason = check_validator(block, unspent, prev_hash)
            if reason is None:
                reason = replay_block(block, unspent, victor, funded, seen_ids)
        except (KeyError, TypeError, ValueError, IndexError):
            reason = "повреждённая структура блока"
        if reason:
            return False, f"Блок {number}: {reason}"
        prev_hash = block["hash"]

    total = sum(utxo["amount"] for utxo in unspent.values())
    expected = GENESIS_STAKE + FAUCET * len(funded) + REWARD * (len(blocks) - 1)
    if total != expected:
        return False, f"Блок {len(blocks) - 1}: эмиссия {total} вместо {expected}"
    return True, "Цепочка верна"


def reseal(block, private_key):
    block["merkle_root"] = merkle_root([canonical(tx) for tx in block["transactions"]])
    block["hash"] = block_hash(block)
    block["signature"] = sign(block["hash"], private_key)


def build_demo_chain(wallet):
    victor = wallet.create_account("Victor")
    alice = wallet.create_account("Alice")
    bob = wallet.create_account("Bob")
    data = {"blocks": [create_genesis_block(victor)], "pending": []}

    faucets = [
        create_transaction("faucet", [], [{"owner": key, "amount": FAUCET}], name)
        for name, key in (("Alice", alice), ("Bob", bob))
    ]
    data["pending"] = list(faucets)
    create_block(data, wallet)

    stake = create_transaction(
        "stake",
        [{"txid": faucets[0]["id"], "index": 0}],
        [{"owner": alice, "amount": 30, "locked": True}, {"owner": alice, "amount": 70}],
    )
    data["pending"] = [sign_transaction(stake, wallet.private_key("Alice"))]
    create_block(data, wallet)

    transfer = create_transaction(
        "transfer",
        [{"txid": stake["id"], "index": 1}],
        [{"owner": bob, "amount": 25}, {"owner": alice, "amount": 45}],
    )
    data["pending"] = [sign_transaction(transfer, wallet.private_key("Alice"))]
    create_block(data, wallet)

    create_block(data, wallet)
    return data["blocks"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        wallet = Wallet(os.path.join(folder, "wallet.json"))
        blocks = build_demo_chain(wallet)
        ok, message = verify_chain(blocks)
        assert ok, message
        print("Честная цепочка:", message)

        def attack(name, change, expected):
            chain = copy.deepcopy(blocks)
            block = chain[3]
            validator_key = private_key_for(wallet, tuple(block["validator"]))
            change(block, validator_key)
            result = verify_chain(chain)
            assert result == (False, f"Блок 3: {expected}"), result
            print(f"{name}: {result[1]}")

        def changed_amount(block, validator_key):
            tx = block["transactions"][0]
            tx["outputs"][0]["amount"] = 1000
            tx["id"] = create_transaction(
                tx["type"], tx["inputs"], tx["outputs"], tx["note"], tx["timestamp"]
            )["id"]
            reseal(block, validator_key)

        def double_spend(block, validator_key):
            first = block["transactions"][0]
            second = create_transaction(
                "transfer",
                first["inputs"],
                [{"owner": wallet.public_key("Victor"), "amount": 70}],
            )
            sign_transaction(second, wallet.private_key("Alice"))
            block["transactions"].insert(1, second)
            reseal(block, validator_key)

        def forged_signature(block, validator_key):
            tx = block["transactions"][0]
            sign_transaction(tx, wallet.private_key("Bob"))
            reseal(block, validator_key)

        def wrong_validator(block, validator_key):
            name = next(
                n for n in ("Bob", "Alice", "Victor")
                if wallet.public_key(n) != tuple(block["validator"])
            )
            block["validator"] = list(wallet.public_key(name))
            reseal(block, wallet.private_key(name))

        attack("Изменённая сумма", changed_amount, "неверная подпись")
        attack("Двойная трата", double_spend, "вход не существует или уже потрачен")
        attack("Поддельная подпись", forged_signature, "неверная подпись")
        attack("Чужой валидатор", wrong_validator, "неверный валидатор")