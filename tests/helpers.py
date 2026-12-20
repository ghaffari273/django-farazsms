import json


class FakeTransport:
    """Records requests and returns canned responses."""

    def __init__(self, status=200, body=None):
        self.status = status
        self.body = body if body is not None else {"status": "success", "data": {"id": 42}, "message": ""}
        self.calls = []

    def __call__(self, method, url, headers, data, timeout):
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": dict(headers),
                "body": json.loads(data.decode("utf-8")) if data else None,
                "timeout": timeout,
            }
        )
        if isinstance(self.body, (bytes, str)):
            raw = self.body.encode("utf-8") if isinstance(self.body, str) else self.body
        else:
            raw = json.dumps(self.body).encode("utf-8")
        return self.status, raw

    @property
    def last(self):
        return self.calls[-1]
