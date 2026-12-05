"""用版本號做併發控制（If-Match）"""

from typing import Any

from fastapi import HTTPException, status

from app.fhir.client import FhirClient, FhirError


def etag(version: str) -> str:
    # FHIR 用 weak ETag 表示版本
    return f'W/"{version}"'


def require_match(if_match: str | None, version: str) -> None:
    """呼叫端手上的版本必須是目前版本"""
    if not if_match:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "缺少 If-Match")
    if if_match != etag(version):
        raise stale_version()


def stale_version() -> HTTPException:
    return HTTPException(
        status.HTTP_412_PRECONDITION_FAILED, "資料已被其他人修改，請載入最新資料後再試"
    )


async def update_if_unchanged(
    fhir: FhirClient,
    resource_type: str,
    resource_id: str,
    resource: dict[str, Any],
    version: str,
) -> dict[str, Any]:
    """只有 HAPI 上仍是這個版本時才更新，被別人搶先就回 412"""
    try:
        return await fhir.update(resource_type, resource_id, resource, if_match=version)
    except FhirError as exc:
        if exc.status_code in (status.HTTP_409_CONFLICT, status.HTTP_412_PRECONDITION_FAILED):
            raise stale_version() from exc
        # 並發寫入時 HAPI 有時回 500（HAPI-2223），版本已經改變就代表是被搶先
        if exc.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR:
            current = await fhir.read(resource_type, resource_id)
            if current["meta"]["versionId"] != version:
                raise stale_version() from exc
        raise
