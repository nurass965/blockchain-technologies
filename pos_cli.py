import time

from pos_blockchain import compute_utxos, create_block, load_chain, save_chain
from transactions import check, create_transaction, sign_transaction
from verify_pos import verify_chain
from wallet import Wallet

FOOTER = "View: own work"
VALIDATOR = "Victor"
FAUCET = 100

MENU = """
--- PoS Blockchain ---
1. Создать аккаунт
2. Аккаунты и балансы
3. Отправить монеты (transfer)
4. Stake
5. Unstake
6. Create block
7. Проверить цепочку
8. Просмотр блока
9. Найти транзакцию по ID
10. Просмотр аккаунта
0. Выход"""


def name_of(wallet, owner):
    for name in wallet.accounts:
        if wallet.public_key(name) == tuple(owner):
            return wallet.short_address(name)
    key = format(owner[1], "x")
    return f"{key[:4]}...{key[-4:]}"


def ask_account(wallet, prompt):
    name = input(prompt).strip()
    if name not in wallet.accounts:
        raise ValueError(f"Нет аккаунта {name}")
    return name


def ask_number(prompt):
    text = input(prompt).strip()
    try:
        return int(text)
    except ValueError:
        raise ValueError("Нужно целое число")


def all_transactions(data):
    for block in data["blocks"]:
        for tx in block["transactions"]:
            yield tx, block["index"]
    for tx in data["pending"]:
        yield tx, None


def find_output(data, tx_input):
    for tx, _ in all_transactions(data):
        if tx["id"] == tx_input["txid"]:
            return tx["outputs"][tx_input["index"]]
    return None


def create_account(wallet, data):
    name = input("Имя аккаунта: ").strip()
    if not name:
        raise ValueError("Пустое имя")
    public_key = wallet.create_account(name)
    print("Создан:", wallet.short_address(name))
    if name == VALIDATOR:
        return
    output = {"owner": public_key, "amount": FAUCET}
    tx = create_transaction("faucet", [], [output], f"faucet for {name}")
    if check(tx, compute_utxos(data["blocks"]), system=True):
        data["pending"].append(tx)
        save_chain(data)
        print(f"Faucet на {FAUCET} монет ждёт блока, ID: {tx['id']}")


def show_balance(wallet, data, name):
    balance = wallet.get_balance(name, compute_utxos(data["blocks"]))
    print(f"{wallet.short_address(name)}: available {balance['available']}, locked {balance['locked']}")


def show_accounts(wallet, data):
    for name in wallet.accounts:
        show_balance(wallet, data, name)


def spend(wallet, data, tx_type):
    sender = ask_account(wallet, "Аккаунт: ")
    owner = wallet.public_key(sender)
    receiver = owner
    if tx_type == "transfer":
        receiver = wallet.public_key(ask_account(wallet, "Получатель: "))
    amount = ask_number("Сумма: ")

    from_locked = tx_type == "unstake"
    utxos = compute_utxos(data["blocks"])
    waiting = {(i["txid"], i["index"]) for tx in data["pending"] for i in tx["inputs"]}
    coins = [
        u for u in utxos
        if tuple(u["owner"]) == owner
        and u["locked"] == from_locked
        and (u["txid"], u["index"]) not in waiting
    ]

    chosen, total = [], 0
    for coin in coins:
        chosen.append(coin)
        total += coin["amount"]
        if total >= amount:
            break
    if not chosen or total < amount:
        raise ValueError(f"Недостаточно монет: можно потратить {total}")

    outputs = [{"owner": receiver, "amount": amount, "locked": tx_type == "stake"}]
    if total > amount:
        outputs.append({"owner": owner, "amount": total - amount, "locked": from_locked})

    note = input("Заметка: ").strip() if tx_type == "transfer" else ""
    tx = create_transaction(tx_type, chosen, outputs, note)
    sign_transaction(tx, wallet.private_key(sender))
    if check(tx, utxos, pending=data["pending"], sender=owner):
        data["pending"].append(tx)
        save_chain(data)
        print("Транзакция ждёт блока, ID:", tx["id"])


def make_block(wallet, data):
    block = create_block(data, wallet)
    save_chain(data)
    print(f"Создан блок {block['index']}, валидатор {name_of(wallet, block['validator'])}")


def format_time(timestamp):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))


def show_block(wallet, data):
    number = ask_number("Номер блока: ")
    if not 0 <= number < len(data["blocks"]):
        raise ValueError("Такого блока нет")
    block = data["blocks"][number]
    validator = "нет (genesis)" if block["validator"] is None else name_of(wallet, block["validator"])
    print("Номер:", block["index"])
    print("Время:", format_time(block["timestamp"]))
    print("Hash:", block["hash"])
    print("prev_hash:", block["prev_hash"])
    print("merkle_root:", block["merkle_root"])
    print("Валидатор:", validator)
    print("Транзакции:")
    for tx in block["transactions"]:
        print(f"  {tx['type']}: {tx['id']}")


def show_transaction(wallet, data):
    tx_id = input("ID транзакции: ").strip()
    for tx, number in all_transactions(data):
        if tx["id"] != tx_id:
            continue
        print("Тип:", tx["type"])
        print("Статус:", "waiting" if number is None else "confirmed")
        print("Блок:", "ещё нет" if number is None else number)
        print("Время:", format_time(tx["timestamp"]))
        print("Заметка:", tx["note"])
        print("Входы:" if tx["inputs"] else "Входы: нет")
        for tx_input in tx["inputs"]:
            output = find_output(data, tx_input)
            details = ""
            if output:
                details = f" ({name_of(wallet, output['owner'])}, {output['amount']})"
            print(f"  {tx_input['txid']}:{tx_input['index']}{details}")
        print("Выходы:")
        for index, output in enumerate(tx["outputs"]):
            state = "locked" if output["locked"] else "available"
            print(f"  {index}: {name_of(wallet, output['owner'])}, {output['amount']}, {state}")
        return
    raise ValueError("Транзакция не найдена")


def show_account(wallet, data):
    name = ask_account(wallet, "Аккаунт: ")
    owner = wallet.public_key(name)
    show_balance(wallet, data, name)
    print("Транзакции:")
    for tx, number in all_transactions(data):
        spent = [find_output(data, i) for i in tx["inputs"]]
        if any(o and tuple(o["owner"]) == owner for o in spent + tx["outputs"]):
            status = "waiting" if number is None else f"confirmed, блок {number}"
            print(f"  {tx['type']} [{status}]: {tx['id']}")


def verify(data):
    ok, message = verify_chain(data["blocks"])
    print("OK:" if ok else "Ошибка:", message)


def main():
    wallet = Wallet()
    if VALIDATOR not in wallet.accounts:
        wallet.create_account(VALIDATOR)
    data = load_chain(wallet.public_key(VALIDATOR))

    actions = {
        "1": lambda: create_account(wallet, data),
        "2": lambda: show_accounts(wallet, data),
        "3": lambda: spend(wallet, data, "transfer"),
        "4": lambda: spend(wallet, data, "stake"),
        "5": lambda: spend(wallet, data, "unstake"),
        "6": lambda: make_block(wallet, data),
        "7": lambda: verify(data),
        "8": lambda: show_block(wallet, data),
        "9": lambda: show_transaction(wallet, data),
        "10": lambda: show_account(wallet, data),
    }

    while True:
        print(MENU)
        print(FOOTER)
        choice = input("Действие: ").strip()
        if choice == "0":
            print("Выход")
            print(FOOTER)
            break
        action = actions.get(choice)
        try:
            if action is None:
                print("Неизвестная команда")
            else:
                action()
        except ValueError as error:
            print("Ошибка:", error)
        print(FOOTER)


if __name__ == "__main__":
    main()