import os
import unittest
from merkle import merkle_root, merkle_proof_synthetic, verify_proof_synthetic
from blockchain import add_record, mine_block, validate_chain, load_chain_suggested, save_chain_suggested


class TestMerkle(unittest.TestCase):
    def test_known_roots(self):
        self.assertEqual(
            merkle_root(["a", "b"]),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        self.assertEqual(
            merkle_root(["a", "b", "c"]),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )

    def test_single_record(self):
        from mysha.sha256 import sha256

        self.assertEqual(merkle_root(["only_one"]), sha256("only_one"))

    def test_merkle_proof(self):
        records = ["Alice -> Bob: 10", "Bob -> Carol: 5", "Carol -> Alice: 2"]
        root = merkle_root(records)
        proof = merkle_proof_synthetic(records, 1)
        self.assertTrue(verify_proof_synthetic(records[1], proof, root))
        self.assertFalse(verify_proof_synthetic("Alice -> Bob: 999", proof, root))


class TestBlockchain(unittest.TestCase):
    def setUp(self):
        self.test_file = "test_chain.json"
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def tearDown(self):
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_mine_and_verify(self):
        add_record("Alice -> Bob: 30", filename=self.test_file)
        block = mine_block("Miner1", difficulty=2, filename=self.test_file)
        self.assertIsNotNone(block)
        self.assertTrue(block["hash"].startswith("00"))
        valid, msg = validate_chain(difficulty=2, filename=self.test_file)
        self.assertTrue(valid, msg)

    def test_tampered_chain_fails(self):
        add_record("Alice -> Bob: 30", filename=self.test_file)
        mine_block("Miner1", difficulty=2, filename=self.test_file)
        data = load_chain_suggested(self.test_file)
        data["blocks"][1]["records"][0] = "Alice -> Bob: 999"
        save_chain_suggested(data, self.test_file)
        valid, msg = validate_chain(difficulty=2, filename=self.test_file)
        self.assertFalse(valid)


if __name__ == "__main__":
    unittest.main()