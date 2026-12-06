# 居家照護（FHIR 練習專案）

這是基於學習 FHIR R4，以居家照護為情境，練習串接和架設 HAPI Server，同時參考臺灣核心實作指引（TW Core IG 1.0.0），主要模擬 FHIR 的相關資源操作：病患（Patient）、醫療人員（Practitioner）、收案（EpisodeOfCare）、訪視（Encounter）、診斷（Condition）等相關功能，同時試著架設和串接 HAPI FHIR Server 及背後儲存機制。

[詳細可以參考我的 FHIR 學習筆記](https://app.heptabase.com/p/whiteboard/d1f4aaf6-645d-4c18-9413-9abec417d06c)

> 僅供本機練習，沒有真正的登入驗證，請勿放入真實病患資料。

## 架構

```mermaid
flowchart LR
    Frontend["前端<br/>React :5173"] -->|"/api"| Backend["後端<br/>FastAPI :8000"]
    Backend -->|"FHIR REST (httpx)"| HAPI["HAPI FHIR R4<br/>:8090"]
    HAPI -->|JDBC| DB[("PostgreSQL<br/>:5433")]
```

HAPI FHIR JPA Server 是唯一的資料來源，應用程式沒有另外建資料庫或資料表，資料一律透過 FHIR API 存取。

|  | 使用技術 |
|---|---|
| 前端 | React、TanStack Query、Recharts |
| 後端 | Python、FastAPI、httpx、Pydantic、fhir.resources（R4B 模型） |
| FHIR server | HAPI FHIR JPA Server v8.12.0、TW Core IG 1.0.0 |
| 資料庫 | PostgreSQL 17 |

## 功能

- 病患建檔、編輯（病歷號建立後不能修改）
- 病患搜尋：病歷號、身分證字號、姓名、出生日期
- 收案與結案：記錄收案診斷，一位病患同時只能有一筆收案中的資料
- 居家訪視：排定、開始、結束、取消
- 生命徵象：心率、血壓、體溫、血氧，趨勢圖與紀錄列表，訪視進行中記錄的量測會掛到該次訪視
- 角色切換：管理員、醫師、護理師

| 功能 | 管理員 | 醫師 | 護理師 |
|---|:---:|:---:|:---:|
| 查詢、新增、編輯病患 | ✅ | ✅ | ✅ |
| 排訪視、查看、取消訪視 | ✅ | ✅ | ✅ |
| 開始、結束訪視 | | ✅ | ✅ |
| 查看收案資料 | | ✅ | ✅ |
| 收案、結案 | | ✅ | |
| 查看與填寫生命徵象 | | ✅ | ✅ |

## 啟動

需要 Docker、uv、Node.js 22.22、pnpm。

### 第一次設定

在專案根目錄執行，之後依需要修改 `.env` 裡的資料庫密碼：

```bash
cp .env.example .env && cp backend/.env.example backend/.env
```

```bash
pnpm --dir frontend install
```

### 1. FHIR server

```bash
docker compose up -d
```

第一次啟動需要下載並安裝 TW Core，要等一分鐘以上，http://localhost:8090/fhir/metadata 有回應代表可以使用。

### 2. 建立示範使用者

HAPI 啟動完成後執行。會建立三位 `Practitioner` 與對應的 `PractitionerRole`，可以重複執行。沒有執行的話，API 會回 401。

```bash
(cd backend && uv run python -m scripts.seed)
```

### 3. 後端

```bash
(cd backend && uv run fastapi dev app/main.py)
```

### 4. 前端

```bash
pnpm --dir frontend dev
```

| 網址 | 內容 |
|---|---|
| http://localhost:5173 | 前端 |
| http://localhost:8000/api | API |
| http://localhost:8090 | HAPI 測試介面 |

清空所有 FHIR 資料（會刪除資料庫，之後要重新建立示範使用者）：

```bash
docker compose down -v
```

## API

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/api/health` | 檢查後端與 FHIR server 的連線 |
| POST | `/api/patients` | 病患建檔 |
| GET | `/api/patients` | 搜尋病患，參數 `mrn`、`national_id`、`name`、`family`、`birthdate`、`limit` |
| GET | `/api/patients/{patient_id}` | 讀取病患，回應帶 `ETag` |
| PUT | `/api/patients/{patient_id}` | 編輯病患，需要 `If-Match` |
| POST | `/api/patients/{patient_id}/episodes` | 收案，並記錄診斷 |
| GET | `/api/patients/{patient_id}/episodes` | 收案紀錄，含診斷 |
| PATCH | `/api/patients/{patient_id}/episodes/{episode_id}` | 結案，需要 `If-Match` |
| POST | `/api/patients/{patient_id}/encounters` | 排定訪視 |
| GET | `/api/patients/{patient_id}/encounters` | 訪視紀錄，最新的在前 |
| PATCH | `/api/patients/{patient_id}/encounters/{encounter_id}` | 開始、結束或取消訪視，需要 `If-Match` |
| POST | `/api/patients/{patient_id}/observations` | 新增一次量測，可帶 `encounter_id` 掛到進行中的訪視 |
| GET | `/api/patients/{patient_id}/observations` | 量測紀錄，最新的在前，參數 `limit` |

- 除了 `/api/health`，每個請求都要帶 `X-Practitioner-Id`：`prac-admin-01`、`prac-doctor-01`、`prac-nurse-01` 模擬操作系統的使用者是誰
- 錯誤回應使用 FastAPI 的 `{"detail": ...}` 格式；欄位驗證失敗時 `detail` 是陣列

## FHIR 設計

| 資料 | Resource | 說明 |
|---|---|---|
| 病患 | `Patient` | 病歷號與身分證字號放在 `identifier` |
| 使用者與角色 | `Practitioner`、`PractitionerRole` | 角色放在 `PractitionerRole.code` |
| 生命徵象 | `Observation` | LOINC 代碼、UCUM 單位，每個項目一筆，`encounter` 指向所屬訪視 |
| 居家訪視 | `Encounter` | `class` 是 `HH`（居家照護），狀態 `planned`、`in-progress`、`finished`、`cancelled` |
| 收案 | `EpisodeOfCare` | `active` 是收案中，`finished` 是已結案，`diagnosis` 指向收案診斷，`careManager` 是收案的醫師 |
| 收案診斷 | `Condition` | ICD-10-CM 代碼放在 `code.coding`，名稱放在 `code.text` |

- **血壓**是一筆 `Observation`，收縮壓和舒張壓放在 `component`。
- **血氧**依 TW Core 要求同時帶 LOINC `2708-6` 和 `59408-5`。
- 一次量測的多筆資料用 **transaction Bundle** 寫入，全部成功或全部失敗。
- **收案**同樣用 transaction Bundle，一次寫入 `Condition` 和 `EpisodeOfCare`，`EpisodeOfCare.diagnosis` 用 `urn:uuid` 暫時參照診斷，HAPI 寫入時換成真正的 id。
- 收案期間排定的訪視會帶 `Encounter.episodeOfCare`，沒有收案中的資料也可以排訪視。
- 開始訪視時，`period.start` 會從預計時間改為實際開始時間，並記錄執行訪視的人（`participant`），FHIR 中排程比較正式的做法是 `Appointment`，這裡僅簡單模擬，所以沒有使用。

### 避免重複資料

**病患**：以病歷號做 conditional create（`If-None-Exist`），重複時回 409，身分證字號則是新增前先查詢。
**量測**：前端為每次送出產生 `request_id`（UUID），`Observation.identifier` 是 `{patient_id}:{request_id}:{kind}`。
**訪視、收案**：同樣由前端產生 `request_id`，放在 `identifier`，規則和量測相同。

| 情況 | 回應 |
|---|---|
| 第一次送出 | 201 |
| 相同 `request_id`、相同內容 | 200，回傳既有資料 |
| 相同 `request_id`、不同內容 | 409 |

### 併發控制

編輯病患、變更訪視狀態、結案都使用版本控制：讀取時回應帶 `ETag: W/"版本號"`（對應 `meta.versionId`，內容裡也有 `version` 欄位），寫入時要在 `If-Match` 帶回讀到的版本。

| 情況 | 回應 |
|---|---|
| 沒帶 `If-Match` | 428 |
| 版本不是最新（別人改過了） | 412 |
| 多人同時修改同一筆 | 只有一個成功，其他回 412 |


### TW Core 驗證

`Patient`、`Encounter`、`Condition` 和生命徵象在 `meta.profile` 指定 TW Core profile，寫入前由後端呼叫 `POST /fhir/{ResourceType}/$validate`，沒通過就回 422。Profile 的 canonical URL 前綴是 `https://twcore.mohw.gov.tw/ig/twcore/StructureDefinition/`。

- `$validate` 即使驗證失敗也可能回 HTTP 200，要看 `OperationOutcome.issue[].severity` 是否有 `error` 或 `fatal`。
- 直接 `POST` 建立資源時，這個 HAPI 設定**不會**自動依 profile 擋下不合格資料。
    - 可以把 `hapi.fhir.validation.requests_enabled` 設定為 true，會依照自己宣告的 `meta.profile` 驗證，但如果沒寫 `meta.profile` 就只會做 FHIR 基本驗證，從而繞過 TW Core，作用在 HTTP 請求層。
    - `hapi.fhir.enable_repository_validating_interceptor` 作用在資料庫寫入前的儲存層，確保寫入資料庫的每一筆資料都嚴格符合已載入的 IG。

**資料一致性**
- 身分證字號目前是先查再建，不是原子操作，兩個不同病歷號的請求同時送出時，仍可能建立出相同身分證字號（可以改查 MRN identifier 加 and 查身分證字號）。
    - 但實務上可能有身分證字號重複，可是確是不同人，因為早期沒電腦紙本抄錄可能抄錯導致的，這種情況該如何認定？
- 兩個請求同時使用同一個 `request_id`、但填完全不同的量測項目時，可能都會寫入。
- 目前一位病患只能有一個進行中的訪視是先查再寫，同時開始兩個不同的訪視會有 write skew 問題。

## 檔案結構

```
backend/
├── app/
│   ├── main.py          FastAPI 進入點與錯誤處理
│   ├── config.py        讀取環境變數
│   ├── lifespan.py      管理連到 HAPI 的 HTTP client
│   ├── auth.py          依 X-Practitioner-Id 判斷角色與權限
│   ├── etag.py          ETag 與 If-Match 版本控制
│   ├── fhir/client.py   呼叫 HAPI 的封裝
│   ├── fhir/search.py   組搜尋參數
│   ├── fhir/mappers/    API 格式與 FHIR resource 的轉換
│   ├── routers/         API 路由
│   └── schemas/         API 輸入輸出格式（Pydantic）
└── scripts/seed.py      建立示範使用者
frontend/src/
├── api/                 呼叫後端
├── role/                角色切換
├── time.ts              時間格式
├── components/
└── pages/
hapi/application.yaml    HAPI 設定（TW Core、Lucene）
docker-compose.yml       PostgreSQL 與 HAPI
```
