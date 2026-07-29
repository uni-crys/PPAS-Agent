import json
import logging
import unittest

from config.logging import JsonFormatter


class JsonFormatterTests(unittest.TestCase):
    def test_redacts_common_secret_fields(self):
        record = logging.LogRecord(
            "test",
            logging.INFO,
            __file__,
            1,
            "password=clear token:abc api_key='xyz'",
            (),
            None,
        )
        payload = json.loads(JsonFormatter().format(record))
        self.assertNotIn("clear", payload["message"])
        self.assertNotIn("abc", payload["message"])
        self.assertNotIn("xyz", payload["message"])
        self.assertEqual(payload["level"], "INFO")


if __name__ == "__main__":
    unittest.main()
