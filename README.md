# Security Analysis Platform

A Django-based security analysis platform for automated code scanning and vulnerability detection. Built using production-ready architecture patterns documented in comprehensive Architecture Decision Records (ADRs).

## Features

- 🔐 **Multi-tenant Architecture** - Secure organization isolation with PostgreSQL Row-Level Security
- 🔍 **Security Scanning** - Automated scans with SARIF format support
- 📊 **Real-time Progress** - Server-Sent Events for scan progress tracking
- 🔄 **Finding Deduplication** - Smart fingerprinting to track findings across scans
- 🚀 **Scalable Workers** - Isolated Docker containers for secure scan execution
- 💾 **Hybrid Storage** - Fast queries with S3 archival for compliance
- 🎫 **JWT Authentication** - Stateless auth with GitHub OAuth integration
- ⚡ **Rate Limiting** - Redis-based quotas and rate limits per tier

## Architecture

This project implements 8 comprehensive Architecture Decision Records (ADRs):

1. **[ADR-001](docs/architecture/ADR-001-multi-tenancy-model.md)** - Multi-tenancy with org_id + PostgreSQL RLS
2. **[ADR-002](docs/architecture/ADR-002-finding-deduplication.md)** - Finding deduplication strategy
3. **[ADR-003](docs/architecture/ADR-003-real-time-communication.md)** - Server-Sent Events for real-time updates
4. **[ADR-004](docs/architecture/ADR-004-worker-security-model.md)** - Isolated worker containers with ephemeral credentials
5. **[ADR-005](docs/architecture/ADR-005-sarif-storage-strategy.md)** - Hybrid SARIF storage (DB + S3)
6. **[ADR-006](docs/architecture/ADR-006-data-model-normalization.md)** - Normalized database schema
7. **[ADR-007](docs/architecture/ADR-007-authentication-authorization.md)** - JWT authentication & RBAC
8. **[ADR-008](docs/architecture/ADR-008-rate-limiting-quotas.md)** - Rate limiting & resource quotas

See [docs/architecture/](docs/architecture/) for detailed architectural decisions.

## Tech Stack

- **Backend:** Django 5.0 + Django REST Framework
- **Database:** PostgreSQL 15+ with JSONB and Row-Level Security
- **Cache/Queue:** Redis for rate limiting, pub/sub, and Celery
- **Object Storage:** AWS S3 / MinIO for SARIF files
- **Workers:** Celery + Docker for isolated scan execution
- **Authentication:** JWT tokens with GitHub OAuth

## Project Structure

```
.
├── docs/
│   └── architecture/          # Architecture Decision Records (ADRs)
├── backend/
│   ├── apps/                  # Django applications
│   │   ├── users/            # User authentication
│   │   ├── organizations/    # Multi-tenancy
│   │   ├── projects/         # Repository management
│   │   ├── scans/            # Scan tracking
│   │   └── findings/         # Security findings
│   ├── config/               # Django configuration
│   │   └── settings/         # Environment-specific settings
│   ├── middleware/           # Custom middleware
│   │   ├── jwt_auth.py      # JWT authentication
│   │   ├── tenant_context.py # Multi-tenancy RLS
│   │   └── rate_limit.py    # Rate limiting
│   ├── services/             # Business logic
│   │   ├── rate_limiter.py   # Redis rate limiter
│   │   ├── sarif_storage.py  # S3 SARIF storage
│   │   ├── sarif_parser.py   # SARIF parsing
│   │   └── quota_service.py  # Quota management
│   ├── workers/              # Celery workers
│   ├── requirements/         # Python dependencies
│   └── manage.py            # Django CLI
└── docker/                   # Docker configurations
```

## Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Docker (for scan workers)
- AWS account (or MinIO for local S3)

### Installation

1. **Clone the repository:**

```bash
git clone https://github.com/claythearc/-jl-dx.git
cd -jl-dx
```

2. **Set up Python environment:**

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements/development.txt
```

3. **Configure environment variables:**

```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Set up database:**

```bash
# Create PostgreSQL database
createdb security_analysis

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

5. **Start services:**

```bash
# Terminal 1: Django development server
python manage.py runserver

# Terminal 2: Celery worker
celery -A config worker -l info

# Terminal 3: Redis (if not running as service)
redis-server
```

6. **Access the application:**

- API: http://localhost:8000/api/
- Admin: http://localhost:8000/admin/

## Configuration

See `.env.example` for all configuration options.

## Development Status

**Current Phase:** Backend Core Implementation

✅ **Completed:**
- Architecture Decision Records (8 comprehensive ADRs)
- Django project configuration with environment-specific settings
- Database models (Users, Organizations, Projects, Branches, Scans, Findings)
- JWT authentication middleware
- Multi-tenancy middleware with Row-Level Security support
- Rate limiting service with Redis
- SARIF storage and parsing services
- Quota management service

🚧 **In Progress:**
- Docker configuration for scan workers
- API endpoints and serializers
- Database migrations
- Celery worker implementation

📋 **Planned:**
- Frontend dashboard
- GitHub OAuth integration
- Webhook integrations
- Comprehensive test suite
- Deployment documentation

## License

MIT License

## Contributing

This is an active development project. Contributions welcome!
