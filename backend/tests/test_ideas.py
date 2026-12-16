"""Idea Inbox API tests."""

import pytest
from httpx import AsyncClient

from app.models import User

pytestmark = pytest.mark.anyio


async def test_capture_idea_requires_only_a_title(
    user_client: AsyncClient,
) -> None:
    response = await user_client.post(
        "/api/ideas", json={"title": "  Learn sourdough  "}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Learn sourdough"
    assert body["note"] is None
    assert body["status"] == "parked"
    assert body["project_id"] is None

    with_note = await user_client.post(
        "/api/ideas",
        json={"title": "Build a birdhouse", "note": "  Cedar, small  "},
    )
    assert with_note.status_code == 201
    assert with_note.json()["note"] == "Cedar, small"


async def test_capture_rejects_blank_titles_and_keeps_note_empty(
    user_client: AsyncClient,
) -> None:
    blank = await user_client.post("/api/ideas", json={"title": "   "})
    assert blank.status_code == 422

    whitespace_note = await user_client.post(
        "/api/ideas", json={"title": "Read more poetry", "note": "   "}
    )
    assert whitespace_note.status_code == 201
    assert whitespace_note.json()["note"] is None


async def test_list_returns_newest_first_and_filters_by_status(
    user_client: AsyncClient,
) -> None:
    first = await user_client.post("/api/ideas", json={"title": "First idea"})
    second = await user_client.post("/api/ideas", json={"title": "Second idea"})
    await user_client.post(f"/api/ideas/{first.json()['id']}/discard")

    listed = await user_client.get("/api/ideas")
    assert [idea["id"] for idea in listed.json()] == [
        second.json()["id"],
        first.json()["id"],
    ]

    parked = await user_client.get("/api/ideas", params={"status": "parked"})
    assert [idea["id"] for idea in parked.json()] == [second.json()["id"]]

    discarded = await user_client.get(
        "/api/ideas", params={"status": "discarded"}
    )
    assert [idea["id"] for idea in discarded.json()] == [first.json()["id"]]


async def test_discard_keeps_the_idea_until_explicit_purge(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post("/api/ideas", json={"title": "Old idea"})
    idea_id = created.json()["id"]

    discarded = await user_client.post(f"/api/ideas/{idea_id}/discard")
    assert discarded.status_code == 200
    assert discarded.json()["status"] == "discarded"

    again = await user_client.post(f"/api/ideas/{idea_id}/discard")
    assert again.status_code == 200
    assert again.json()["status"] == "discarded"

    still_listed = await user_client.get("/api/ideas")
    assert len(still_listed.json()) == 1

    purged = await user_client.delete(f"/api/ideas/{idea_id}")
    assert purged.status_code == 204
    assert (await user_client.get("/api/ideas")).json() == []
    assert (await user_client.delete(f"/api/ideas/{idea_id}")).status_code == 404


async def test_promote_creates_and_links_a_planned_project(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post(
        "/api/ideas",
        json={"title": "Write a zine", "note": "Eight pages about tea"},
    )
    idea_id = created.json()["id"]

    promoted = await user_client.post(f"/api/ideas/{idea_id}/promote", json={})
    assert promoted.status_code == 200
    body = promoted.json()
    assert body["status"] == "promoted"
    assert body["project_id"] is not None

    project = await user_client.get(f"/api/projects/{body['project_id']}")
    assert project.status_code == 200
    assert project.json()["title"] == "Write a zine"
    assert project.json()["description"] == "Eight pages about tea"
    assert project.json()["status"] == "Planned"
    assert project.json()["priority"] == "Medium"

    cannot_repromote = await user_client.post(
        f"/api/ideas/{idea_id}/promote", json={}
    )
    assert cannot_repromote.status_code == 409
    assert cannot_repromote.json()["detail"] == "Only parked ideas can be promoted."

    cannot_discard = await user_client.post(f"/api/ideas/{idea_id}/discard")
    assert cannot_discard.status_code == 409
    assert cannot_discard.json()["detail"] == "Promoted ideas cannot be discarded."


async def test_promote_honors_active_limit_and_status_choice(
    user_client: AsyncClient,
) -> None:
    idea = await user_client.post("/api/ideas", json={"title": "Start a club"})
    idea_id = idea.json()["id"]

    for index in range(3):
        created = await user_client.post(
            "/api/projects",
            json={"title": f"Active project {index}", "status": "Active"},
        )
        assert created.status_code == 201

    blocked = await user_client.post(
        f"/api/ideas/{idea_id}/promote", json={"status": "Active"}
    )
    assert blocked.status_code == 409
    assert "active projects" in blocked.json()["detail"]

    parked = await user_client.get("/api/ideas", params={"status": "parked"})
    assert [item["id"] for item in parked.json()] == [idea_id]
    projects = await user_client.get("/api/projects")
    assert len(projects.json()) == 3


async def test_promote_can_start_active_when_under_limit(
    user_client: AsyncClient,
) -> None:
    idea = await user_client.post("/api/ideas", json={"title": "Small trip"})
    idea_id = idea.json()["id"]

    promoted = await user_client.post(
        f"/api/ideas/{idea_id}/promote",
        json={"status": "Active", "priority": "High"},
    )
    assert promoted.status_code == 200
    project = await user_client.get(
        f"/api/projects/{promoted.json()['project_id']}"
    )
    assert project.json()["status"] == "Active"
    assert project.json()["priority"] == "High"


async def test_discarded_idea_cannot_be_promoted(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post("/api/ideas", json={"title": "Not now"})
    idea_id = created.json()["id"]
    await user_client.post(f"/api/ideas/{idea_id}/discard")

    response = await user_client.post(f"/api/ideas/{idea_id}/promote", json={})
    assert response.status_code == 409


async def test_deleting_promoted_project_unlinks_the_idea(
    user_client: AsyncClient,
) -> None:
    created = await user_client.post("/api/ideas", json={"title": "Kept history"})
    idea_id = created.json()["id"]
    promoted = await user_client.post(f"/api/ideas/{idea_id}/promote", json={})
    project_id = promoted.json()["project_id"]

    deleted = await user_client.delete(f"/api/projects/{project_id}")
    assert deleted.status_code == 204

    ideas = await user_client.get("/api/ideas")
    assert len(ideas.json()) == 1
    assert ideas.json()[0]["id"] == idea_id
    assert ideas.json()[0]["project_id"] is None
    assert ideas.json()[0]["status"] == "promoted"


async def test_ideas_are_isolated_between_accounts(
    user_client: AsyncClient,
    other_user: User,
    set_user,
) -> None:
    created = await user_client.post("/api/ideas", json={"title": "Private idea"})
    idea_id = created.json()["id"]

    set_user(other_user)
    assert (await user_client.get("/api/ideas")).json() == []
    assert (
        await user_client.post(f"/api/ideas/{idea_id}/promote", json={})
    ).status_code == 404
    assert (
        await user_client.post(f"/api/ideas/{idea_id}/discard")
    ).status_code == 404
    assert (await user_client.delete(f"/api/ideas/{idea_id}")).status_code == 404
    assert (
        await user_client.get(
            "/api/ideas", params={"status": "parked"}
        )
    ).json() == []
