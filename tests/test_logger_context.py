import io
import unittest
from contextlib import redirect_stdout

from api.logger import log_info, reset_request_id, set_request_id


class LoggerContextTests(unittest.TestCase):
    def test_log_includes_request_id_when_set(self):
        token = set_request_id("req-123")
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                log_info("hello")
            output = buf.getvalue()
            self.assertIn("[req:req-123]", output)
            self.assertIn("hello", output)
        finally:
            reset_request_id(token)

    def test_log_without_request_id_has_no_req_segment(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            log_info("world")
        output = buf.getvalue()
        self.assertIn("world", output)
        self.assertNotIn("[req:", output)


if __name__ == "__main__":
    unittest.main()
