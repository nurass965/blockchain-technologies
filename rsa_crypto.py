import random


def mod_pow(base: int, exp: int, mod: int) -> int:
    result = 1 % mod
    base %= mod
    while exp > 0:
        if exp & 1:
            result = result * base % mod
        base = base * base % mod
        exp >>= 1
    return result


def is_probable_prime(n: int, k: int = 40) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0:
        return False

    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for _ in range(k):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = mod_pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def generate_prime(bits: int = 256) -> int:
    while True:
        candidate = random.getrandbits(bits)
        candidate |= (0b11 << (bits - 2)) | 1
        if is_probable_prime(candidate):
            return candidate


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    old_r, r = a, b
    old_x, x = 1, 0
    old_y, y = 0, 1
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_x, x = x, old_x - q * x
        old_y, y = y, old_y - q * y
    return old_r, old_x, old_y


def mod_inverse(e: int, phi: int) -> int:
    g, x, _ = extended_gcd(e, phi)
    if g != 1:
        raise ValueError("e и phi(n) не взаимно просты")
    return x % phi


def generate_keys(bits: int = 256, e: int = 65537):
    if bits < 256:
        raise ValueError("bits должно быть не меньше 256")
    while True:
        p = generate_prime(bits)
        q = generate_prime(bits)
        if p == q:
            continue
        phi = (p - 1) * (q - 1)
        if extended_gcd(e, phi)[0] != 1:
            continue
        n = p * q
        return (e, n), (mod_inverse(e, phi), n)


def _block_size(n: int) -> int:
    size = (n.bit_length() + 7) // 8 - 1
    if size < 1:
        raise ValueError("Модуль слишком мал для шифрования строк")
    return size


def encrypt(message: str | int, public_key: tuple[int, int]):
    e, n = public_key
    if isinstance(message, int):
        if not 0 <= message < n:
            raise ValueError("Нужно 0 <= m < n")
        return mod_pow(message, e, n)

    data = message.encode("utf-8")
    size = _block_size(n)
    blocks = [
        mod_pow(int.from_bytes(data[i:i + size], "big"), e, n)
        for i in range(0, len(data), size)
    ]
    return len(data), blocks


def decrypt(ciphertext, private_key: tuple[int, int]):
    d, n = private_key
    blocks_to_check = [ciphertext] if isinstance(ciphertext, int) else ciphertext[1]
    if any(not 0 <= c < n for c in blocks_to_check):
        raise ValueError("Нужно 0 <= c < n")
    if isinstance(ciphertext, int):
        return mod_pow(ciphertext, d, n)

    length, blocks = ciphertext
    size = _block_size(n)
    data = bytearray()
    for c in blocks:
        block_len = min(size, length - len(data))
        data += mod_pow(c, d, n).to_bytes(block_len, "big")
    return data.decode("utf-8")


if __name__ == "__main__":
    p, q, e, m = 61, 53, 17, 65
    n, phi = p * q, (p - 1) * (q - 1)
    d = mod_inverse(e, phi)
    c = encrypt(m, (e, n))
    assert (n, phi, d, c) == (3233, 3120, 2753, 2790)
    assert decrypt(c, (d, n)) == m
    print(f"Тестовый пример: n={n}, d={d}, c={c}, m={decrypt(c, (d, n))}")

    public, private = generate_keys()
    print("Длина n:", public[1].bit_length(), "бит")

    text = "Привет, RSA! Это длинное сообщение из нескольких блоков. " * 5
    encrypted = encrypt(text, public)
    assert decrypt(encrypted, private) == text
    print("Блоков:", len(encrypted[1]))

    for sample in ("", "\0\0abc", "a" * 63 + "\0b"):
        assert decrypt(encrypt(sample, public), private) == sample
    _, wrong_private = generate_keys()
    while wrong_private == private:
        _, wrong_private = generate_keys()
    try:
        recovered = decrypt(encrypted, wrong_private)
    except (ValueError, OverflowError):
        recovered = None
    assert recovered != text
    print("Неправильный ключ не расшифровывает сообщение")

    print("Все проверки пройдены")