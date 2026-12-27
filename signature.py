from mysha.sha256 import sha256
from rsa_crypto import generate_keys, mod_pow


def sign(message, private_key):
    d, n = private_key
    h = int(sha256(message), 16)
    return mod_pow(h % n, d, n)


def verify(message, signature, public_key):
    e, n = public_key
    if not 0 <= signature < n:
        return False
    h = int(sha256(message), 16)
    return mod_pow(signature, e, n) == h % n


if __name__ == "__main__":
    public, private = generate_keys()
    other_public, _ = generate_keys()

    message = "Перевести 100 тенге"
    signature = sign(message, private)

    assert verify(message, signature, public)
    print("Валидная подпись принята")

    assert not verify("Перевести 900 тенге", signature, public)
    print("Изменённое сообщение отклонено")

    assert not verify(message, signature, other_public)
    print("Чужой открытый ключ отклонён")