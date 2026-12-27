- Asked Claude to explain what the assignment requires
- Asked how to set up Git, Python and VS Code
- Asked how SHA-256 works step by step (explanation only, no code)
- rotr was provided by ChatGPT (marked as borrowed)
- Asked Claude to check my rotr line and explain ch and maj with 4-bit examples
- Asked Claude how to disable Copilot and fix git push
- Asked Claude to review my ch and maj (they were correct)
- Asked Claude for the rotation and shift amounts of the four sigma functions
- Asked Claude for test values for the sigma functions
- Asked Gemini to generate unit tests and avalanche_bits_artificial for SHA-256 in tests/test_sha256.py (marked with [AI])
- Asked Gemini to generate merkle_proof_synthetic and verify_proof_synthetic helper functions in merkle.py (marked with synthetic)
- Asked Gemini for load_chain_suggested and save_chain_suggested JSON helper functions in blockchain.py (marked with suggested)
## Assignment 2

ИИ использовался только для объяснений теории, пошаговых рекомендаций и проверки написанного кода. Все модули (`rsa_crypto.py`, `signature.py`, `wallet.py`, `transactions.py`, `pos_blockchain.py`, `verify_pos.py`, `pos_cli.py`) реализованы самостоятельно.

Примеры запросов:
- Разбор алгоритмов RSA (Miller–Rabin, расширенный алгоритм Евклида, `mod_pow`) и цифровой подписи.
- Проверка логики 8 правил валидации транзакций и структуры UTXO.
- Рекомендации по выбору валидатора в Proof of Stake и проведению эксперимента на 1000 блоков.
- Проверка полной верификации цепочки и 4 сценариев атак.
- Проверка сценария работы консольного клиента и explorer (`pos_cli.py`).