"""Check an existing RelayFix deployment. Use disposable sandbox cookies only."""

import sys
from urllib.parse import urlsplit

import httpx


def smoke(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" and parsed.hostname not in ("localhost", "127.0.0.1"):
        raise ValueError("Use an HTTPS service URL")
    with httpx.Client(
        base_url=url, timeout=120, headers={"X-Relay-Mode": "sandbox", "X-Relay": "1"}
    ) as c:
        health = c.get("/health").raise_for_status().json()
        assert health["database"] == "connected" and health["engine"] == "postgresql"
        assert "RelayFix" in c.get("/").raise_for_status().text

        def read():
            data = c.get("/api/state").raise_for_status().json()
            assert not data["live"] and len(data["tickets"]) == 48
            return data

        state = read()
        assert state["rev"] == 0
        for action, ticket in [
            ("run", 101),
            ("publish", 101),
            ("run", 102),
            ("run", 103),
            ("resolve", 103),
            ("publish", 103),
            ("run", 107),
        ]:
            c.post(
                f"/api/{action}/{ticket}", params={"rev": state["rev"]}
            ).raise_for_status()
            state = read()
        assert state["runs"]["102"]["status"] == "Reused"
        assert state["runs"]["107"]["rule"]["source"] == 103
        assert state["runs"]["107"]["status"] == "Reused"
        assert any(
            d["status"] == "Escalated" and d["ticket"] == 103
            for d in state["decisions"]
        )
        with httpx.Client(
            base_url=url, timeout=120, headers={"X-Relay-Mode": "sandbox"}
        ) as visitor:
            assert visitor.get("/api/state").raise_for_status().json()["rev"] == 0
        c.post("/api/reset/101", params={"rev": state["rev"]}).raise_for_status()
        assert not read()["runs"]
    print(
        "PASS • health, UI, 48 tickets, 2 handoffs, escalation, visitor isolation and reset"
    )


if __name__ == "__main__":
    smoke(sys.argv[1].rstrip("/"))
