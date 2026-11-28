# NGO donation website

A static site and a Flask service demonstrate donation order creation, verification and PDF generation. For the local demo, activate a Python 3.12 virtual environment. From the repository root run

```sh
cd "ngo frontend"
python -m pip install -r requirements.txt
USE_RAZORPAY=0 python -m unittest -v
USE_RAZORPAY=0 python backend_prod_ready.py
```

Serve the public HTML and CSS separately. Do not expose the project directory as a static root: it also contains backend configuration and archived certificates. The local API listens on 127.0.0.1:5000. The tests generate a PDF in a temporary directory with fictitious data. Demo mode sends no email. Live transactions, duplicate payment handling and certificate access controls require a separate review before deployment.

## Implementation flow

```mermaid
flowchart TD
    F["Donation form"] --> A["Flask order service"]
    A --> L["Local simulation"]
    A --> R["Razorpay"]
    R --> V["Verify signature and capture"]
    V --> P["PDF receipt"]
    L --> P
```
