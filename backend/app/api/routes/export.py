"""Data export routes."""

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Response

from app.api.deps import CurrentSession, CurrentUser
from app.services import export as export_service
from app.services.export import ExportEntity

router = APIRouter(prefix="/export", tags=["export"])


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


@router.get("/json")
async def export_json(
    session: CurrentSession, current_user: CurrentUser
) -> Response:
    """Download every owned row as a single JSON bundle."""

    bundle = await export_service.build_json_bundle(session, current_user)
    return Response(
        content=json.dumps(bundle, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": (
                f'attachment; filename="atlas-export-{_today()}.json"'
            )
        },
    )


@router.get("/csv/{entity}")
async def export_csv(
    entity: ExportEntity,
    session: CurrentSession,
    current_user: CurrentUser,
) -> Response:
    """Download one entity as CSV for the current account."""

    body = await export_service.build_csv(session, current_user.id, entity)
    return Response(
        content=body,
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                f'attachment; filename="atlas-{entity}-{_today()}.csv"'
            )
        },
    )
