import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from unittest.mock import patch
import backend_prod_ready as backend


class SiteLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in {"href", "src"} or not value or value.startswith("#"):
                continue
            url = urlsplit(value)
            if not url.scheme and not url.netloc and url.path:
                self.links.add(value)


class DonationDemo(unittest.TestCase):
    def test_public_site(self):
        client = backend.app.test_client()
        for path in backend.PUBLIC_FILES:
            with client.get("/site/" + path) as response:
                self.assertEqual(response.status_code, 200, path)
        self.assertEqual(client.get("/site/backend_prod_ready.py").status_code, 404)

    def test_public_pages_have_no_broken_local_links(self):
        with backend.app.test_client() as client:
            for filename in sorted(backend.PUBLIC_FILES):
                if not filename.endswith(".html"):
                    continue
                page = "/site/" + filename
                parser = SiteLinks()
                with client.get(page) as response:
                    self.assertEqual(response.status_code, 200, page)
                    parser.feed(response.get_data(as_text=True))
                for link in sorted(parser.links):
                    with self.subTest(page=page, link=link):
                        with client.get(urljoin(page, link)) as response:
                            self.assertEqual(response.status_code, 200)

    def test_invalid_order(self):
        with backend.app.test_client() as client:
            self.assertEqual(client.post("/create_order", json=["x"]).status_code, 400)
            self.assertEqual(client.post("/create_order", json={"amount": -1}).status_code, 400)

    def test_demo_certificate_remains_local(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(backend, "CERT_DIR", Path(tmp)), \
                patch.object(backend, "USE_RAZORPAY", False), backend.app.test_client() as client:
            order = client.post("/create_order", json={"amount": 50}).get_json()
            self.assertEqual(order["amount"], 5000)
            receipt = client.post("/verify_payment", json={
                "razorpay_order_id": order["id"], "razorpay_payment_id": "demo",
                "razorpay_signature": "sim_signature", "amount": 50,
            }).get_json()
            self.assertFalse(receipt["email_sent"])
            response = client.get(receipt["certificate_url"])
            self.assertTrue(response.data.startswith(b"%PDF"))
            response.close()

    def test_provider_amount_controls_receipt(self):
        from unittest.mock import MagicMock
        provider = MagicMock()
        provider.payment.fetch.return_value = {
            "order_id": "demo-order", "currency": "INR", "status": "captured", "amount": 5025,
        }
        with tempfile.TemporaryDirectory() as tmp, patch.object(backend, "CERT_DIR", Path(tmp)), \
                patch.object(backend, "USE_RAZORPAY", True), \
                patch.object(backend, "razorpay_client", provider, create=True):
            response = backend.app.test_client().post("/verify_payment", json={
                "razorpay_order_id": "demo-order", "razorpay_payment_id": "demo-payment",
                "razorpay_signature": "test", "amount": 9999,
            })
            self.assertEqual(response.get_json()["payment"]["amount"], 50.25)
