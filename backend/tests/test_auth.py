"""Auth signup/login/refresh/me tests."""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_signup_login_me_refresh(client):
    # signup
    r = await client.post(
        "/auth/signup",
        json={"email": "user@example.com", "password": "pass12345"},
    )
    assert r.status_code == 201, r.text
    tokens = r.json()
    assert tokens["access_token"] and tokens["refresh_token"]

    # duplicate signup fails
    r2 = await client.post(
        "/auth/signup",
        json={"email": "user@example.com", "password": "pass12345"},
    )
    assert r2.status_code == 409

    # login
    r3 = await client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "pass12345"},
    )
    assert r3.status_code == 200
    access = r3.json()["access_token"]
    refresh = r3.json()["refresh_token"]

    # me
    r4 = await client.get("/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert r4.status_code == 200
    me = r4.json()
    assert me["email"] == "user@example.com"
    assert me["role"] == "user"

    # refresh
    r5 = await client.post("/auth/refresh", json={"refresh_token": refresh})
    assert r5.status_code == 200
    assert r5.json()["access_token"]


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post(
        "/auth/signup",
        json={"email": "a@b.com", "password": "pass12345"},
    )
    r = await client.post(
        "/auth/login",
        json={"email": "a@b.com", "password": "WRONGWRONG"},
    )
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_auth(client):
    r = await client.get("/auth/me")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_signup_with_org_becomes_admin(client):
    r = await client.post(
        "/auth/signup",
        json={"email": "boss@acme.com", "password": "pass12345", "org_name": "Acme"},
    )
    assert r.status_code == 201
    access = r.json()["access_token"]
    me = (await client.get("/auth/me", headers={"Authorization": f"Bearer {access}"})).json()
    assert me["role"] == "admin"
    assert me["org_id"]
