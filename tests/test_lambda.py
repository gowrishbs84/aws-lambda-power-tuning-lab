import json
import unittest
from src.lambda_function import lambda_handler


class TestLambda(unittest.TestCase):
    def test_deterministic_result(self):
        a = lambda_handler({"rounds": 100}, None)
        b = lambda_handler({"rounds": 100}, None)
        self.assertEqual(a, b)
        self.assertEqual(a["statusCode"], 200)
        self.assertEqual(json.loads(a["body"])["rounds"], 100)
        self.assertEqual(len(json.loads(a["body"])["checksum"]), 64)

    def test_api_gateway_body(self):
        a = lambda_handler({"body": '{"rounds": 100}'}, None)
        self.assertEqual(a, lambda_handler({"rounds": 100}, None))

    def test_invalid_input(self):
        for rounds in (False, 0, -1, 1000001, "100", 2.5):
            self.assertEqual(lambda_handler({"rounds": rounds}, None)["statusCode"], 400)
        self.assertEqual(lambda_handler({"body": "invalid"}, None)["statusCode"], 400)


if __name__ == "__main__":
    unittest.main()
