# Blockchain Technologies — Assignment 1

A simple Python blockchain implementation built from scratch without external cryptographic libraries.

## Project Structure
- `mysha/sha256.py` — custom SHA-256 implementation from scratch.
- `tests/test_sha256.py` — unit tests and avalanche effect verification for SHA-256.
- `merkle.py` — Merkle root calculation, Merkle proof generation, and verification.
- `blockchain.py` — block header hashing, genesis block, shared `chain.json` persistence, Proof of Work mining, and chain validation.
- `cli.py` — interactive command-line client.

## How to Run

### 1. Run SHA-256 Unit Tests
```bash
python -m unittest tests/test_sha256.py
## Assignment 2 — Proof of Stake Blockchain

### Структура модулей
- `rsa_crypto.py` — собственная реализация RSA (тест Миллера–Рабина, расширенный алгоритм Евклида, быстрое возведение в степень по модулю).
- `signature.py` — цифровая подпись на базе собственного SHA-256 и RSA.
- `wallet.py` — управление аккаунтами, короткие адреса и подсчёт балансов UTXO (`available` / `locked`). Локальный `wallet.json` добавлен в `.gitignore`.
- `transactions.py` — структура транзакций (`genesis`, `faucet`, `reward`, `transfer`, `stake`, `unstake`), вычисление `id`, подпись и строгая валидация по 8 правилам.
- `pos_blockchain.py` — консенсус Proof of Stake, genesis-блок (50 заблокированных монет у `Victor`), накопление UTXO, выбор валидатора по стейкам и seed, награды (10 монет) и эксперимент на 1000 блоков. Локальный `chain_pos.json` добавлен в `.gitignore`.
- `verify_pos.py` — полная проверка цепочки с пустого состояния UTXO и симуляция 4 атак (изменённая сумма, двойная трата, поддельная подпись, чужой валидатор).
- `pos_cli.py` — консольный клиент и explorer (аккаунты, переводы, стейкинг, создание блоков, просмотр блоков/транзакций/аккаунтов, проверка цепочки).

### Запуск и проверки
```bash
# Проверка отдельных модулей и эксперимент на 1000 блоков
python rsa_crypto.py
python signature.py
python wallet.py
python transactions.py
python pos_blockchain.py

# Полная верификация цепочки и симуляция 4 атак
python verify_pos.py

# Запуск интерактивного консольного клиента
python pos_cli.py