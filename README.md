# Harbor Docker Architecture Skill

一套可重複使用的 Docker Compose 交付架構 Skill，目標是把「開發環境 → Release Build → Harbor → Staging / Production」整理成一致、可部署、可回滾的流程。

特別適合 PHP / Laravel 專案，也涵蓋 PHP 原始碼加密、Queue / Scheduler、資料庫備份、多主機部署與正式環境映像治理。

## 這個 Skill 可以做什麼

當你把既有專案交給 ChatGPT 或 Codex 時，可以用這個 Skill 協助：

- 設計 Development、Staging、Production Docker Compose 架構
- 將正式環境改成由 Harbor 拉取 immutable image
- 規劃一致的 Release Tag 與 Image Promotion 流程
- 建立 App / Nginx / DB / Backup / Monitor / Logrotate Image
- 讓 Web、Queue、Scheduler 使用相同版本的 Application Image
- 規劃 Laravel Queue 與單一 Scheduler Leader
- 將 PHP Encryption 放進 Release Build
- 規劃 MariaDB Persistence、Binlog、Backup、Restore Drill
- 規劃單機 Compose 與 Multi-host Scale-out
- 產生或調整 Publish / Deploy Script
- 檢查正式環境常見部署問題

例如：

```text
production 使用 latest
production bind mount source code
多台 scheduler 同時執行
資料庫資料存在 container lifecycle
不同 worker 使用不同 application version
沒有明確 rollback tag
backup 從未實際 restore
```

## 核心架構

```text
Source Code
   |
   v
Development Compose
   |
   +--> Test / Static Check
   |
   +--> PHP Encryption (optional)
   |
   v
Immutable Docker Images
   |
   v
Harbor Registry
   |
   +--> Staging
   |
   +--> Production
          |
          +-- app
          +-- nginx
          +-- queue
          +-- scheduler
          +-- database
          +-- backup
          +-- monitor
          +-- logrotate
```

正式環境使用明確的 `RELEASE_TAG` 或 image digest 部署，不使用 `latest`。

## Repository 結構

```text
.
├── SKILL.md
├── compose.dev.yml
├── compose.harbor.yml
├── .env.example
├── publish.sh
├── deploy.sh
└── references/
    ├── architecture.md
    ├── operations.md
    └── php-encryption.md
```

| File | 用途 |
|---|---|
| `SKILL.md` | Skill 的核心規則與工作流程 |
| `compose.dev.yml` | 本機開發環境，允許 Source Bind Mount |
| `compose.harbor.yml` | Staging / Production，由 Harbor 拉 Image |
| `.env.example` | 部署環境變數範本 |
| `publish.sh` | Build 並 Push 一組 Release Images |
| `deploy.sh` | Pull、DB Readiness、Migration、Startup |
| `references/architecture.md` | 環境切分與 Image Contract |
| `references/operations.md` | Queue、Scheduler、Backup、Multi-host、Rollback |
| `references/php-encryption.md` | PHP 加密與 Loader Release Procedure |

## 設計原則

### Build once, deploy many

每個 Release 建置一次，再從 Harbor 部署至不同環境。

### Immutable production image

Production Container 不掛載 Application Source Code。

### Immutable release tag

建議使用：

```text
2026.09.30-a1b2c3d
```

也可以使用：

```text
v1.4.2
v1.4.2-a1b2c3d
```

Release 完成後不要覆蓋同一個 Tag。

### Web / Queue / Scheduler 使用同一 Release

例如：

```text
harbor.example.com/platform/app:2026.09.30-a1b2c3d
```

同一個 Application Image 可以分別啟動：

```text
app
queue
scheduler
```

避免不同服務執行不同版本程式。

### Docker Container 日誌容量

開發與正式環境的所有服務皆設定 Docker stdout/stderr 輪替：預設 `local` driver、每份 `20m`、保留 `5` 份（每個容器約 100 MB 未壓縮日誌，不含其他檔案及額外開銷）。若現有收集器需要 JSON 格式，可設定 `DOCKER_LOG_DRIVER=json-file`，保留相同輪替上限。

這與 `runtime/logs` 的應用程式 logrotate 不同。長期稽核日誌須獨立保存；不得直接操作 Docker 管理的日誌檔案。

### Scheduler 保持單一 Leader

Queue Worker 可以水平擴充：

```text
queue-1
queue-2
queue-3
```

Scheduler 原則上只執行一份。

### Persistent Data 離開 Container Lifecycle

以下資料都應有明確的 Persistent Storage：

```text
Database
Binlog
Backup
Application writable storage
Logs
```

### Secrets 不進 Git

不要 Commit：

```text
.env
Harbor credentials
APP_KEY
DB password
Encoder license
Signing key
Private certificate
```

Secrets 應由 Host Environment、CI Secret 或 Secret Manager 提供。

---

# Quick Start

## Development

```bash
docker compose \
  -f compose.dev.yml \
  up -d
```

預設包含：

```text
PHP Application
Nginx
Queue Worker
Laravel Scheduler
MariaDB
```

Development 環境會 Bind Mount Source Code，方便開發。

## Production Environment

建立 `.env`：

```bash
cp .env.example .env
```

至少設定：

```dotenv
COMPOSE_PROJECT_NAME=app

HARBOR_REGISTRY=harbor.example.com
HARBOR_PROJECT=platform
RELEASE_TAG=2026.09.30-a1b2c3d

APP_ENV=production
APP_DEBUG=false
APP_KEY=...

DB_HOST=db
DB_PORT=3306
DB_DATABASE=app
DB_USERNAME=app
DB_PASSWORD=...
DB_ROOT_PASSWORD=...

MONITOR_TOKEN=...
```

不要將真正的 `.env` Commit 到 Git。

---

# Publish Images

先登入 Harbor：

```bash
docker login harbor.example.com
```

執行：

```bash
HARBOR_REGISTRY=harbor.example.com \
HARBOR_PROJECT=platform \
RELEASE_TAG=2026.09.30-a1b2c3d \
BUILD_CONTEXT=/path/to/project \
./publish.sh
```

目前範本會發布：

```text
app
nginx
db
backup
monitor
logrotate
```

最後會得到類似：

```text
harbor.example.com/platform/app:2026.09.30-a1b2c3d
harbor.example.com/platform/nginx:2026.09.30-a1b2c3d
harbor.example.com/platform/db:2026.09.30-a1b2c3d
harbor.example.com/platform/backup:2026.09.30-a1b2c3d
harbor.example.com/platform/monitor:2026.09.30-a1b2c3d
harbor.example.com/platform/logrotate:2026.09.30-a1b2c3d
```

---

# Deploy

Production Host（先以 Docker Compose v2、Python 3 執行唯讀日誌檢查）：

```bash
python3 scripts/check-logging.py -f compose.harbor.yml --env-file .env
./deploy.sh
```

流程：

```text
Validate Compose
        ↓
Pull Images
        ↓
Start Database
        ↓
Wait for DB
        ↓
Run Migration
        ↓
Start Remaining Services
        ↓
Show Service Status
```

Laravel 預設執行：

```bash
php artisan migrate --force
```

其他 Framework 可修改 `deploy.sh`。

僅調整現有服務的 logging 時，不要直接執行包含 migration、DB 啟動的完整 deploy.sh；請依 [Operations runbook](references/operations.md#container-logging-and-rotation) 規劃逐服務換版，既有容器不會自動取得新設定。

---

# PHP Encryption

若正式環境 PHP Source Code 需要保護，可以將 Encryption 放在 Release Pipeline 中。

建議流程：

```text
composer install
        ↓
test plaintext build
        ↓
remove development-only files
        ↓
encrypt PHP application source
        ↓
assemble release tree
        ↓
build runtime image
        ↓
install matching loader
        ↓
test encrypted image
        ↓
push to Harbor
```

正式 Runtime Image 不應包含：

```text
Encoder binary
Encoder license
Plaintext release source
Build workspace
```

詳細規則：

```text
references/php-encryption.md
```

可用於：

```text
ionCube
SourceGuardian
其他 PHP Encoder
```

實際 Encoder Command 與 License Path 由專案自行提供。

---

# Queue 與 Scheduler

Web、Queue、Scheduler 使用相同 Application Image：

```text
app:release-tag
```

Queue：

```bash
php artisan queue:work --tries=3 --sleep=3
```

Scheduler：

```bash
php artisan schedule:work
```

設計原則：

```text
Queue       → 可以水平擴充
Scheduler   → 每個 Logical Deployment 一個 Leader
```

大型 Scheduled Job 建議由 Scheduler 觸發後送入 Queue，而不是直接同步執行。

---

# Backup / Restore

Production 範本預留：

```text
runtime/
├── db/
├── binlog/
├── backups/
├── alerts/
├── logrotate/
└── logs/
```

建議至少做到：

- 固定週期 Database Backup
- 保留需要的 Binlog
- Backup Integrity Verification
- Backup 複製至第二個 Failure Domain 或 Object Storage
- 定期 Restore Drill
- 記錄 RPO
- 記錄 RTO

部署架構中：

```text
Backup completed
```

與：

```text
Backup can actually be restored
```

是兩個不同檢查項目。

Production 維運應包含實際 Restore Drill。

---

# Multi-host

需要 Scale-out 時：

```text
                 Load Balancer
                /             \
          Web Host A        Web Host B
          Queue             Queue
                \             /
                 Shared Services
                 DB / Redis / Storage
```

建議：

```text
Web               Horizontal Scale
Queue             Horizontal Scale
Scheduler         Single Leader
Database          One Writer / Proper HA Topology
Uploads           Shared FS / Object Storage
Session           Shared Backend
Cache             Shared Backend
Logs              Centralized
```

不要將兩個獨立 MariaDB Container 放在 Load Balancer 後就視為 Database HA。

Database HA 應另外設計：

```text
Primary / Replica
Failover
Replication
Managed Database
Cluster
```

---

# Rollback

每次 Production Release 應保留前一個 Known-good Tag。

例如：

```text
current:
2026.09.30-a1b2c3d

previous:
2026.09.27-f6e7d8c
```

Application 發生問題時，可以重新指定：

```dotenv
RELEASE_TAG=2026.09.27-f6e7d8c
```

然後重新 Deploy。

Database Migration 不應自動 Rollback，除非該 Migration 已確認可逆。

---

# Compose Validation

Production：

```bash
docker compose \
  -f compose.harbor.yml \
  --env-file .env.example \
  config
```

Development：

```bash
docker compose \
  -f compose.dev.yml \
  config
```

這可以驗證：

```text
Compose syntax
Environment interpolation
Service wiring
Volume declaration
Image declaration
```

另外驗證所有服務的生效日誌設定（需 Compose v2 和 Python 3）：

```bash
python3 scripts/check-logging.py -f compose.harbor.yml --env-file .env.example
python3 scripts/check-logging.py -f compose.dev.yml
# 僅限隔離測試主機，不會啟動專案服務
python3 scripts/smoke-logging.py
```

仍需另外測試：

```text
Image availability
Application health
PHP Loader
Encrypted PHP
Migration
Queue
Scheduler
Backup
Restore
Monitoring
```

---

# 如何讓 ChatGPT / Codex 使用

例如：

> 使用 Harbor Docker Architecture Skill，檢查我目前 Laravel 專案的 Docker 架構。Development 使用 Source Mount，Production 從 Harbor 拉 Immutable Image，保留 Queue、Scheduler 與 MariaDB Backup。

或者：

> 根據 Harbor Docker Architecture Skill，幫我產出 Production Compose、Publish Script 與 Deploy Script。Harbor 是 harbor.example.com，正式版 PHP 需要加密，Production 不允許 Bind Mount Source Code。

也可以拿既有架構做 Review：

> 使用 Harbor Docker Architecture Skill Review 目前的 docker-compose.yml，找出不符合 Production Deployment Contract 的部分，並直接修改。

或針對多機：

> 我現在有兩台 Web Server、一台 DB Server，請依 Harbor Docker Architecture Skill 重新規劃 Compose、Scheduler、Queue、Shared Storage 與 Deployment Flow。

---

# 適合的專案

特別適合：

- Laravel
- PHP Application
- 自架 Harbor Registry
- 企業私有化部署
- On-premise Delivery
- 多客戶部署
- Source Code 需要保護的商業軟體
- 需要版本追蹤與 Rollback 的 Docker Compose 系統

核心架構並不限 PHP。

Node.js、Python、Go、Java 等專案也可以沿用：

```text
Immutable Image
Harbor Promotion
Release Tag
Queue / Worker
Scheduler
Persistent Data
Backup
Multi-host
Rollback
```

只需要替換 Runtime-specific 部分。

---

# Scope

這個 Repository 提供：

```text
Reusable Architecture
Docker Compose Templates
Release / Deployment Contract
Harbor Delivery Pattern
Operations Guidelines
```

實際專案仍需自行加入：

```text
Application Dockerfile
Nginx Configuration
MariaDB Configuration
Backup Implementation
Monitoring Implementation
PHP Encoder Integration
CI/CD Pipeline
Harbor Project / Robot Account
Domain / TLS
Reverse Proxy
Health Check
Application-specific Secrets
```

這些內容應依實際系統加入，不寫死在 Reusable Skill 中。
