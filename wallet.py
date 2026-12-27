import json
import os

from rsa_crypto import generate_keys


class Wallet:
    def __init__(self, path="wallet.json"):
        self.path = path
        self.accounts = {}
        if os.path.exists(path):
            self.load()

    def load(self):
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        self.accounts = {
            name: {
                "public_key": tuple(keys["public_key"]),
                "private_key": tuple(keys["private_key"]),
            }
            for name, keys in data.items()
        }

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.accounts, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    def create_account(self, name):
        if name in self.accounts:
            raise ValueError(f"Аккаунт {name} уже существует")
        public_key, private_key = generate_keys()
        self.accounts[name] = {"public_key": public_key, "private_key": private_key}
        self.save()
        return public_key

    def public_key(self, name):
        return self.accounts[name]["public_key"]

    def private_key(self, name):
        return self.accounts[name]["private_key"]

    def short_address(self, name):
        key = format(self.public_key(name)[1], "x")
        return f"{name} ({key[:4]}...{key[-4:]})"

    def get_balance(self, name, utxos):
        address = self.public_key(name)
        result = {"available": 0, "locked": 0}
        for utxo in utxos:
            if tuple(utxo["owner"]) == address:
                state = "locked" if utxo.get("locked", False) else "available"
                result[state] += utxo["amount"]
        return result


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "wallet.json")
        wallet = Wallet(path)
        alice = wallet.create_account("Alice")
        bob = wallet.create_account("Bob")

        loaded = Wallet(path)
        assert loaded.accounts == wallet.accounts

        utxos = [
            {"owner": alice, "amount": 50},
            {"owner": alice, "amount": 20, "locked": True},
            {"owner": bob, "amount": 30},
        ]
        assert loaded.get_balance("Alice", utxos) == {"available": 50, "locked": 20}
        assert loaded.get_balance("Bob", utxos) == {"available": 30, "locked": 0}

        for name in loaded.accounts:
            print(loaded.short_address(name), loaded.get_balance(name, utxos))