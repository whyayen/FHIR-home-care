import re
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


class FhirClient:
    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    async def read(self, resource_type: str, resource_id: str) -> dict[str, Any]:
        if not _ID_PATTERN.fullmatch(resource_id) or resource_id in {".", ".."}:
            raise FhirNotFoundError(f"不合法的 id：{resource_id!r}", status_code=404)
        return await self._request("GET", f"/{resource_type}/{resource_id}")

    async def search(
        self, resource_type: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """回傳 searchset Bundle"""
        return await self._request("GET", f"/{resource_type}", params=params)

    async def create(self, resource_type: str, resource: dict[str, Any]) -> dict[str, Any]:
        """新增資源，回傳 server 儲存後的版本（含 id 與 meta）。"""
        return await self._request(
            "POST",
            f"/{resource_type}",
            json=resource,
            headers={
                "Content-Type": "application/fhir+json",
                "Prefer": "return=representation",
            },
        )

    async def _request(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = await self._http.request(method, url, **kwargs)
        except httpx.RequestError as exc:
            raise FhirUnavailableError("無法連線到 FHIR server") from exc

        if response.is_error:
            raise _to_error(response)
        return response.json()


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
