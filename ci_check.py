import json
import os
import secrets
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "http://127.0.0.1:" + os.getenv("BACKEND_PORT", "8000") + "/api/v1"
EXPECTED = 125


def request(path, payload=None, token="", form=False):
    headers = {}
    body = None
    if token:
        headers["Authorization"] = "Bearer " + token
    if payload:
        if form:
            body = urlencode(payload).encode()
        else:
            body = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        headers["Idempotency-Key"] = secrets.token_hex(16)
    with urlopen(Request(API + path, body, headers), timeout=10) as response:
        return json.load(response)


def login(email, password):
    data = {"username": email, "password": password}
    return request("/auth/login", data, form=True)["access_token"]


def check(expected=EXPECTED):
    name = "ci" + secrets.token_hex(8)
    email = name + "@example.com"
    password = secrets.token_hex(20)
    request("/auth/register", dict(username=name, email=email, password=password))
    token = login(email, password)
    payload = dict(amount=125, category="food", type="expense")
    created = request("/transactions/", payload, token)
    item = request(f"/transactions/{created['id']}", token=token)
    if item["amount"] != expected:
        raise ValueError("Unexpected transaction amount")
    if (
        item["id"] != created["id"]
        or item["category"] != "food"
        or item["type"] != "expense"
    ):
        raise ValueError("Unexpected transaction")
    print(f"OK: transaction {item['id']} amount {item['amount']} date {item['date']}")
    return email, password, item


if __name__ == "__main__":
    check()
