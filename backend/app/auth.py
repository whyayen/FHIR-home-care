"""模擬身分與角色權限
用 X-Practitioner-Id header 模擬。
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.fhir.client import FhirNotFoundError
from app.fhir.mappers.practitioner import Role, find_role
from app.lifespan import FhirClientDep


@dataclass
class Actor:
    practitioner_id: str
    role: Role


async def get_actor(
    fhir: FhirClientDep,
    x_practitioner_id: Annotated[str | None, Header()] = None,
) -> Actor:
    unknown = HTTPException(status.HTTP_401_UNAUTHORIZED, "無法辨識使用者身分")
    if not x_practitioner_id:
        raise unknown

    try:
        practitioner = await fhir.read("Practitioner", x_practitioner_id)
    except FhirNotFoundError as exc:
        raise unknown from exc
    if practitioner.get("active") is False:
        raise unknown

    bundle = await fhir.search(
        "PractitionerRole", {"practitioner": x_practitioner_id, "active": "true"}
    )
    role = find_role(bundle)
    if role is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "此使用者沒有指派角色")

    return Actor(practitioner_id=x_practitioner_id, role=role)


ActorDep = Annotated[Actor, Depends(get_actor)]


def require_role(*allowed: Role) -> Callable[[Actor], Awaitable[Actor]]:
    """產生只放行指定角色的 dependency"""

    async def check(actor: ActorDep) -> Actor:
        if actor.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "目前的角色沒有權限執行此操作")
        return actor

    return check
