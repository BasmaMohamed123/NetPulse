# NetPulse – Network Monitoring & Incident Management System

NetPulse is a full-stack network monitoring application designed to monitor network devices, track their availability and latency, manage incidents, and visualize network performance through an interactive dashboard.

The system combines a Vue.js frontend, FastAPI backend, and PostgreSQL database, with Docker Compose for containerized deployment.

## Project Screenshots

Explore the NetPulse interface and its main features.

### Dashboard

![NetPulse Dashboard](docs/Dashboard.png)

![NetPulse Overview](docs/Overview.png)


### Device Management

![Devices Overview](docs/Devices_overview.png)

![Devices Management](docs/Devices.png)

### Incident Management

![Incidents Overview](docs/Incidents_overview.png)

![Incidents](docs/Incedints.png)

![Incidents Details](docs/Incedints2.png)

### Analytics & Monitoring

![Analytics Dashboard](docs/Analytics.png)

![Analytics Details](docs/Analytics2.png)

![Analytics Charts](docs/Analytics3.png)

---

## Features

- **Dashboard:** View network status, device statistics, availability, and monitoring metrics.
- **Device Management:** View and manage registered network devices.
- **Network Monitoring:** Perform ICMP-based connectivity checks and collect monitoring results.
- **Incident Management:** Track and manage incidents related to network devices.
- **Analytics:** Visualize monitoring trends and network performance.
- **Automated Monitoring:** Use APScheduler to run periodic monitoring tasks.
- **REST API:** Access backend functionality through FastAPI endpoints.
- **Containerization:** Run the application services using Docker Compose.

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | Vue 3, TypeScript, Vite |
| UI & State Management | Pinia, Lucide Vue, ECharts |
| API Communication | Axios |
| Backend | Python, FastAPI |
| ORM & Database | SQLAlchemy, PostgreSQL |
| Monitoring | ICMP, icmplib, APScheduler |
| Testing | Pytest |
| Deployment | Docker, Docker Compose, Nginx |

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Vue 3 Frontend]
    B --> C[Nginx]
    C --> D[FastAPI Backend]
    D --> E[PostgreSQL Database]
    D --> F[Monitoring Service]
    F --> G[Network Devices]
    F --> H[Monitoring Results]
    H --> E
    D --> I[Incident Management]
    D --> J[Analytics & Dashboard]
```

## Project Structure

```text
NetPulse/
│
├── backend/
│   ├── app/
│   │   ├── api/routes/
│   │   │   ├── dashboard.py
│   │   │   ├── devices.py
│   │   │   ├── incidents.py
│   │   │   └── monitoring.py
│   │   ├── db/
│   │   │   ├── models/
│   │   │   └── database.py
│   │   ├── monitoring/
│   │   │   ├── monitoring_service.py
│   │   │   ├── ping_service.py
│   │   │   └── scheduler.py
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── router/
│   │   ├── services/
│   │   ├── stores/
│   │   ├── types/
│   │   └── views/
│   ├── Dockerfile
│   └── package.json
│
├── docs/
│   ├── Overview.png
│   ├── Dashboard.png
│   ├── Devices.png
│   ├── Devices_overview.png
│   ├── Incedints.png
│   ├── Incedints2.png
│   ├── Incidents_overview.png
│   ├── Analytics.png
│   ├── Analytics2.png
│   └── Analytics3.png
│
├── docker-compose.yml
└── README.md
```

## Getting Started

### Prerequisites

- Docker Desktop
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/BasmaMohamed123/NetPulse.git
cd NetPulse
```

### 2. Configure Environment Variables

Create a `.env` file in the project root:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=netpulse_db
```

Replace `your_secure_password` with your own database password.

### 3. Build and Run with Docker Compose

```bash
docker compose up --build -d
```

This starts three services:

- **Frontend:** Vue.js application served through Nginx.
- **Backend:** FastAPI application.
- **Database:** PostgreSQL database.

### 4. Access the Application

| Service | URL |
|---|---|
| Frontend Dashboard | http://localhost:8080 |
| API Documentation | http://localhost:8080/docs |
| API Redoc | http://localhost:8080/redoc |

### 5. Check Container Status

```bash
docker compose ps
```

### 6. View Application Logs

```bash
docker compose logs -f
```

### 7. Stop the Application

```bash
docker compose down
```

This stops the application containers without deleting the persistent database volume.

## Backend API

The backend exposes REST API endpoints under `/api/v1`.

| Module | Responsibility |
|---|---|
| Dashboard | Dashboard statistics and summaries |
| Devices | Network device management |
| Incidents | Incident tracking and management |
| Monitoring | Monitoring results and related operations |

Interactive API documentation:

`http://localhost:8080/docs`

## Testing

The backend tests are located in `backend/tests`.

To run them locally after installing the backend requirements:

```bash
cd backend
pip install -r requirements.txt
python -m pytest
```

## Important Notes

- Devices using private IP addresses can generally only be monitored when the monitoring service has network access to their local network.
- Cloud deployment requires an appropriate network connection or monitoring agent to reach private network devices.
- PostgreSQL data is stored in a persistent Docker volume.
- Keep `.env` and database backup files out of version control. Never commit credentials or sensitive configuration.

## Future Improvements

- Real-time monitoring updates.
- Advanced alerting and notification mechanisms.
- Role-based authentication and access control.
- Historical performance reports.
- Remote monitoring agents for distributed networks.

## Author

**Basma Mohamed Saber**

Communication & Computer Engineering Graduate

- GitHub: [BasmaMohamed123](https://github.com/BasmaMohamed123)
- Project Repository: [NetPulse](https://github.com/BasmaMohamed123/NetPulse)
