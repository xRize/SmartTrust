import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_local_email_signup_and_login(client):
    # 1. Signup with .local email
    signup_data = {
        "email": "test@smarttrust.local",
        "password": "password123",
        "org_name": "LocalOrg"
    }
    resp = await client.post("/auth/signup", json=signup_data)
    assert resp.status_code == 201
    
    # 2. Login with .local email (case insensitive check too)
    login_data = {
        "email": "TEST@smarttrust.local",
        "password": "password123"
    }
    resp = await client.post("/auth/login", json=login_data)
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    
    # 3. List users as this admin
    resp = await client.get("/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    users = resp.json()
    assert any(u["email"] == "test@smarttrust.local" for u in users)

@pytest.mark.asyncio
async def test_invalid_email_still_fails(client):
    signup_data = {
        "email": "not-an-email",
        "password": "password123"
    }
    resp = await client.post("/auth/signup", json=signup_data)
    assert resp.status_code == 422
