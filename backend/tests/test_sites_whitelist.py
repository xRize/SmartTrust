"""Sites + whitelist CRUD tests."""
from __future__ import annotations

import pytest


async def _register(client) -> str:
    r = await client.post(
        "/auth/signup",
        json={"email": "u@example.com", "password": "pass12345"},
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_sites_crud(client):
    token = await _register(client)
    H = {"Authorization": f"Bearer {token}"}

    # empty
    r = await client.get("/sites", headers=H)
    assert r.status_code == 200 and r.json() == []

    # create
    r = await client.put("/sites", headers=H, json={"domain": "Example.COM", "enabled": False})
    assert r.status_code == 200
    site = r.json()
    assert site["domain"] == "example.com" and site["enabled"] is False

    # update (upsert)
    r = await client.put("/sites", headers=H, json={"domain": "example.com", "enabled": True})
    assert r.status_code == 200 and r.json()["enabled"] is True

    # list
    r = await client.get("/sites", headers=H)
    assert len(r.json()) == 1

    # delete
    r = await client.delete(f"/sites/{site['id']}", headers=H)
    assert r.status_code == 204


@pytest.mark.asyncio
async def test_whitelist_crud(client):
    token = await _register(client)
    H = {"Authorization": f"Bearer {token}"}

    r = await client.post(
        "/whitelist", headers=H, json={"domain": "trusted.io", "note": "ok"}
    )
    assert r.status_code == 201
    entry = r.json()
    assert entry["domain"] == "trusted.io"

    r = await client.get("/whitelist", headers=H)
    assert len(r.json()) == 1

    r = await client.delete(f"/whitelist/{entry['id']}", headers=H)
    assert r.status_code == 204

    r = await client.get("/whitelist", headers=H)
    assert r.json() == []


@pytest.mark.asyncio
async def test_sites_require_auth(client):
    r = await client.get("/sites")
    assert r.status_code == 401
    r = await client.get("/whitelist")
    assert r.status_code == 401
