"""Practitioner、PractitionerRole 與系統角色之間的轉換"""

from typing import Any, Literal, get_args

Role = Literal["admin", "doctor", "nurse"]

ALL_ROLES: tuple[Role, ...] = get_args(Role)
# 本專案自訂的角色代碼
ROLE_SYSTEM = "https://example.org/hoso-care/role"


def to_fhir_practitioner(name: str) -> dict[str, Any]:
    return {"resourceType": "Practitioner", "active": True, "name": [{"text": name}]}


def to_fhir_practitioner_role(practitioner_id: str, role: Role) -> dict[str, Any]:
    return {
        "resourceType": "PractitionerRole",
        "active": True,
        "practitioner": {"reference": f"Practitioner/{practitioner_id}"},
        "code": [{"coding": [{"system": ROLE_SYSTEM, "code": role}]}],
    }


def find_role(bundle: dict[str, Any]) -> Role | None:
    """從 PractitionerRole 的搜尋結果取出本系統的角色"""
    for entry in bundle.get("entry", []):
        for concept in entry["resource"].get("code", []):
            for coding in concept.get("coding", []):
                if coding.get("system") == ROLE_SYSTEM and coding.get("code") in ALL_ROLES:
                    return coding["code"]
    return None
