import json
import time

from mysha.sha256 import sha256
from signature import sign, verify

TYPES = ("faucet", "reward", "transfer", "stake", "unstake", "genesis")
SYSTEM_TYPES = ("faucet", "reward", "genesis")


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def input_refs(tx):
    return [{"txid": i["txid"], "index": i["index"]} for i in tx["inputs"]]


def signing_message(tx):
    return canonical({
        "type": tx["type"],
        "inputs": input_refs(tx),
        "outputs": tx["outputs"],
        "note": tx["note"],
    })


def compute_id(tx):
    return sha256(canonical({
        "type": tx["type"],
        "inputs": input_refs(tx),
        "outputs": tx["outputs"],
        "note": tx["note"],
        "timestamp": tx["timestamp"],
    }))


def create_transaction(tx_type, inputs, outputs, note="", timestamp=None):
    tx = {
        "type": tx_type,
        "inputs": [{"txid": i["txid"], "index": i["index"]} for i in inputs],
        "outputs": [
            {"owner": list(o["owner"]), "amount": o["amount"], "locked": o.get("locked", False)}
            for o in outputs
        ],
        "note": note,
        "timestamp": int(time.time()) if timestamp is None else timestamp,
    }
    tx["id"] = compute_id(tx)
    return tx


def sign_transaction(tx, private_key):
    signature = sign(signing_message(tx), private_key)
    for tx_input in tx["inputs"]:
        tx_input["signature"] = signature
    return tx


def ref(item):
    return item["txid"], item["index"]


def locked_loss(tx, unspent):
    spent = 0
    for i in tx["inputs"]:
        utxo = unspent.get(ref(i))
        if utxo and utxo.get("locked", False):
            spent += utxo["amount"]
    return spent - sum(o["amount"] for o in tx["outputs"] if o["locked"])


def validate(tx, utxos, pending=(), sender=None, system=False, height=None):
    tx_type = tx["type"]
    if tx_type not in TYPES:
        return "неизвестный тип транзакции"
    if tx["id"] != compute_id(tx):
        return "id не соответствует содержимому транзакции"

    is_system = tx_type in SYSTEM_TYPES
    unspent = {ref(u): u for u in utxos}

    if is_system:
        if not system:
            return "эту транзакцию может создать только программа"
        if tx["inputs"]:
            return "у системной транзакции не должно быть входов"
        if tx_type == "genesis" and height != 0:
            return "genesis разрешён только в первом блоке"
    else:
        if not tx["inputs"]:
            return "вход не существует: список входов пуст"
        refs = [ref(i) for i in tx["inputs"]]
        if any(r not in unspent for r in refs):
            return "вход не существует или уже потрачен"
        waiting = {ref(i) for other in pending for i in other["inputs"]}
        if len(set(refs)) != len(refs) or waiting & set(refs):
            return "один и тот же выход использован дважды"
        owner = list(sender if sender is not None else unspent[refs[0]]["owner"])
        if any(list(unspent[r]["owner"]) != owner for r in refs):
            return "вход не принадлежит отправителю"
        message = signing_message(tx)
        for i in tx["inputs"]:
            if "signature" not in i or not verify(message, i["signature"], tuple(owner)):
                return "неверная подпись"

    if any(type(o["amount"]) is not int or o["amount"] <= 0 for o in tx["outputs"]):
        return "сумма должна быть целым положительным числом"
    if tx_type in ("transfer", "faucet", "reward") and any(o["locked"] for o in tx["outputs"]):
        return "этот тип транзакции не может создавать заблокированные выходы"

    if not is_system:
        total_in = sum(unspent[ref(i)]["amount"] for i in tx["inputs"])
        if total_in != sum(o["amount"] for o in tx["outputs"]):
            return "сумма входов не равна сумме выходов"
        if tx_type in ("transfer", "stake"):
            if any(unspent[ref(i)].get("locked", False) for i in tx["inputs"]):
                return "нельзя потратить заблокированный выход"

    if tx_type == "unstake":
        locked = sum(u["amount"] for u in unspent.values() if u.get("locked", False))
        for other in pending:
            if other["type"] == "unstake":
                locked -= locked_loss(other, unspent)
        if locked - locked_loss(tx, unspent) <= 0:
            return "в системе не останется заблокированных монет"

    return None


def check(tx, utxos, **options):
    reason = validate(tx, utxos, **options)
    if reason:
        print("Транзакция отклонена:", reason)
    return reason is None


if __name__ == "__main__":
    from rsa_crypto import generate_keys

    alice, alice_key = generate_keys()
    bob, bob_key = generate_keys()
    utxos = [
        {"txid": "a", "index": 0, "owner": alice, "amount": 10, "locked": False},
        {"txid": "b", "index": 0, "owner": alice, "amount": 5, "locked": True},
        {"txid": "c", "index": 0, "owner": bob, "amount": 7, "locked": False},
    ]
    a, b, c = utxos

    def make(tx_type, inputs, amounts, key=alice_key, locked=False):
        outputs = [{"owner": bob, "amount": x, "locked": locked} for x in amounts]
        return sign_transaction(create_transaction(tx_type, inputs, outputs), key)

    def expect(reason, tx, **options):
        assert validate(tx, utxos, **options) == reason, (reason, validate(tx, utxos, **options))

    good = make("transfer", [a], [10])
    expect(None, good)
    expect(None, make("stake", [a], [10], locked=True))
    expect("вход не существует или уже потрачен", make("transfer", [{"txid": "x", "index": 0}], [10]))
    expect("один и тот же выход использован дважды", make("transfer", [a, a], [20]))
    expect("один и тот же выход использован дважды", make("transfer", [a], [10]), pending=[good])
    expect("вход не принадлежит отправителю", make("transfer", [a, c], [17]))
    expect("неверная подпись", make("transfer", [a], [10], key=bob_key))
    for bad in (0, -1, 1.5, True):
        expect("сумма должна быть целым положительным числом", make("transfer", [a], [bad]))
    expect("сумма входов не равна сумме выходов", make("transfer", [a], [9]))
    expect("нельзя потратить заблокированный выход", make("transfer", [b], [5]))
    expect("нельзя потратить заблокированный выход", make("stake", [b], [5], locked=True))
    expect("в системе не останется заблокированных монет", make("unstake", [b], [5]))
    utxos.append({"txid": "d", "index": 0, "owner": bob, "amount": 1, "locked": True})
    expect(None, make("unstake", [b], [5]))

    faucet = create_transaction("faucet", [], [{"owner": alice, "amount": 100}])
    expect(None, faucet, system=True)
    expect("эту транзакцию может создать только программа", faucet)
    assert not check(make("transfer", [a], [9]), utxos)
    print("Все проверки пройдены")