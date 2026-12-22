import asyncio

import httpx
from sqlalchemy import text

from tests.conftest import ALICE, BOB, COMPANY_A, COMPANY_B, auth


async def test_crud(client: httpx.AsyncClient) -> None:
  h = auth(ALICE, COMPANY_A)
  created = await client.post("/tasks", headers=h, json={"title": "New"})
  assert created.status_code == 201
  task_id = created.json()["id"]
  patched = await client.patch(f"/tasks/{task_id}", headers=h, json={"status": "DONE"})
  assert patched.json()["status"] == "DONE" and patched.json()["title"] == "New"
  assert (await client.delete(f"/tasks/{task_id}", headers=h)).status_code == 204
  assert (await client.get(f"/tasks/{task_id}", headers=h)).status_code == 404


async def test_cannot_touch_other_tenant(client: httpx.AsyncClient) -> None:
  b_task = (await client.get("/tasks", headers=auth(3, COMPANY_B))).json()["items"][0]["id"]
  h = auth(ALICE, COMPANY_A)
  assert (await client.get(f"/tasks/{b_task}", headers=h)).status_code == 404
  assert (await client.patch(f"/tasks/{b_task}", headers=h, json={"title": "x"})).status_code == 404
  assert (await client.delete(f"/tasks/{b_task}", headers=h)).status_code == 404
  assert (await client.get("/tasks", headers=auth(BOB, COMPANY_B))).status_code == 403


async def test_member_cannot_delete(client: httpx.AsyncClient) -> None:
  resp = await client.delete("/tasks/1", headers=auth(BOB, COMPANY_A))
  assert resp.status_code == 403 and resp.json()["error_code"] == "INSUFFICIENT_ROLE"


async def test_quota_under_concurrency(client: httpx.AsyncClient, engine) -> None:
  async with engine.begin() as conn:  # Company A có 4 task -> còn 3 chỗ
    await conn.execute(text("UPDATE tenants SET task_limit = 7 WHERE id = 100"))
  responses = await asyncio.gather(*(
    client.post("/tasks", headers=auth(ALICE, COMPANY_A), json={"title": f"burst {i}"})
    for i in range(12)
  ))
  codes = [r.status_code for r in responses]
  assert codes.count(201) == 3 and codes.count(409) == 9
