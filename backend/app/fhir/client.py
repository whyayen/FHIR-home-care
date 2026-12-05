import re
from dataclasses import dataclass
from typing import Any

import httpx

# FHIR 規格的 id 格式
_ID_PATTERN = re.compile(r"[A-Za-z0-9\-.]{1,64}")


class FhirError(Exception):
    """FHIR server 回傳錯誤"""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        issues: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.issues = issues or []


class FhirNotFoundError(FhirError):
    """資源不存在"""


class FhirUnavailableError(FhirError):
    """FHIR server 無法連線或請求逾時"""


@dataclass
class CreateResult:
    resource: dict[str, Any]
    # False 表示符合 If-None-Exist 條件的資料已存在，沒有新增
    created: bool


class FhirClient:
    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def read(self, resource_type: str, resource_id: str) -> dict[str, Any]:
        _check_id(resource_id)
        return await self._request("GET", f"/{resource_type}/{resource_id}")

    async def update(
        self,
        resource_type: str,
        resource_id: str,
        resource: dict[str, Any],
        if_match: str | None = None,
    ) -> dict[str, Any]:
        """以 PUT 取代整份資料，指定的 id 不存在時 HAPI 會直接建立

        if_match 帶版本號，HAPI 上的目前版本不同就拒絕更新
        """

        _check_id(resource_id)

        headers = {
            "Content-Type": "application/fhir+json",
            "Prefer": "return=representation",
        }

        if if_match:
            headers["If-Match"] = f'W/"{if_match}"'

        return await self._request(
            "PUT",
            f"/{resource_type}/{resource_id}",
            json={**resource, "id": resource_id},
            headers=headers,
        )

    async def search(
        self, resource_type: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await self._request("GET", f"/{resource_type}", params=params)

    async def create(
        self,
        resource_type: str,
        resource: dict[str, Any],
        if_none_exist: str | None = None,
    ) -> CreateResult:
        """新增資料，if_none_exist 是搜尋條件字串，已存在就不新增"""

        headers = {
            "Content-Type": "application/fhir+json",
            "Prefer": "return=representation",
        }

        if if_none_exist:
            headers["If-None-Exist"] = if_none_exist

        response = await self._send("POST", f"/{resource_type}", json=resource, headers=headers)
        return CreateResult(resource=response.json(), created=response.status_code == 201)

    async def transaction(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """以 transaction Bundle 寫入，全部成功或全部失敗。回傳順序和送出的 entry 相同"""
        bundle = await self._request(
            "POST",
            "",
            json={"resourceType": "Bundle", "type": "transaction", "entry": entries},
            headers={
                "Content-Type": "application/fhir+json",
                "Prefer": "return=representation",
            },
        )
        return bundle.get("entry", [])

    async def validate(self, resource_type: str, resource: dict[str, Any]) -> list[str]:
        """依 meta.profile 驗證資源，回傳錯誤訊息，空 list 表示通過"""
        # 即使驗證不通過，$validate 仍回 200，要看 OperationOutcome 的 severity
        outcome = await self._request(
            "POST",
            f"/{resource_type}/$validate",
            json=resource,
            headers={"Content-Type": "application/fhir+json"},
        )

        return [
            issue.get("diagnostics", "未提供錯誤內容")
            for issue in outcome.get("issue", [])
            if issue.get("severity") in ("error", "fatal")
        ]

    async def _request(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        response = await self._send(method, url, **kwargs)
        return response.json()

    async def _send(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        try:
            response = await self._http.request(method, url, **kwargs)
        except httpx.RequestError as exc:
            raise FhirUnavailableError("無法連線到 FHIR server") from exc

        if response.is_error:
            raise _to_error(response)
        return response


def _check_id(resource_id: str) -> None:
    """id 會組進網址，不合格式的一律視為找不到"""
    if not _ID_PATTERN.fullmatch(resource_id) or resource_id in {".", ".."}:
        raise FhirNotFoundError(f"不合法的 id：{resource_id!r}", status_code=404)


def _to_error(response: httpx.Response) -> FhirError:
    """包裝錯誤回應成例外"""
    try:
        body = response.json()
    except ValueError:
        body = None

    issues: list[dict[str, Any]] = []
    if isinstance(body, dict) and body.get("resourceType") == "OperationOutcome":
        issues = body.get("issue", [])

    messages = [i["diagnostics"] for i in issues if i.get("diagnostics")]
    message = "; ".join(messages) or f"FHIR server 回應 {response.status_code}"

    error_class = FhirNotFoundError if response.status_code in (404, 410) else FhirError
    return error_class(message, status_code=response.status_code, issues=issues)
