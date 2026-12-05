"""建立示範用的醫事人員與角色，可以重複執行

用法（在 backend 目錄）：uv run python -m scripts.seed
"""

import asyncio

import httpx

from app.config import get_settings
from app.fhir.client import FhirClient
from app.fhir.mappers.practitioner import Role, to_fhir_practitioner, to_fhir_practitioner_role

# id 要和 frontend/src/role/roles.ts 一致
PRACTITIONERS: list[tuple[str, str, Role]] = [
    ("prac-admin-01", "示範管理員", "admin"),
    ("prac-doctor-01", "示範醫師", "doctor"),
    ("prac-nurse-01", "示範護理師", "nurse"),
]


async def seed(fhir: FhirClient) -> None:
    for practitioner_id, name, role in PRACTITIONERS:
        await fhir.update("Practitioner", practitioner_id, to_fhir_practitioner(name))
        await fhir.update(
            "PractitionerRole",
            f"role-{practitioner_id}",
            to_fhir_practitioner_role(practitioner_id, role),
        )
        print(f"{practitioner_id}: {name} ({role})")


async def main() -> None:
    settings = get_settings()
    async with httpx.AsyncClient(
        base_url=settings.fhir_base_url,
        timeout=settings.fhir_timeout_seconds,
        headers={"Accept": "application/fhir+json"},
    ) as http:
        await seed(FhirClient(http))


if __name__ == "__main__":
    asyncio.run(main())
