<div align="center">

<img src="app/static/logo.svg" alt="Travel Partner logo" width="88" height="88">

# Travel Partner

**Find people heading your way in Dhaka, matched by the real road route instead of straight-line distance.**

[![CI](https://github.com/hasiiib/Travel-Partner/actions/workflows/ci.yml/badge.svg)](https://github.com/hasiiib/Travel-Partner/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-72dfc1)](LICENSE)

<img src="docs/screenshots/home.webp" alt="Travel Partner home page" width="860">

</div>

## 🚀 Quick start

You need **[Git](https://git-scm.com/downloads)** and **[Docker Desktop](https://www.docker.com/products/docker-desktop/)**. On Ubuntu/Debian the script installs Docker for you. Open a terminal and paste the line for your system:

**Linux / macOS**

```bash
git clone https://github.com/hasiiib/Travel-Partner.git && cd Travel-Partner && ./start.sh
```

**Windows** (PowerShell)

```powershell
git clone https://github.com/hasiiib/Travel-Partner.git; cd Travel-Partner; .\start.bat
```

The script starts Docker if it is not running, creates a private `.env` with random passwords and builds the app. It then sets up the MySQL database and opens **<http://localhost:5000>** in your browser. The first run takes a few minutes.

> [!TIP]
> It asks once for a free **[Geoapify API key](https://myprojects.geoapify.com/)**, which place search and road routes need. Press Enter to skip and add `GEOAPIFY_API_KEY=` to `.env` later. The key stays on your computer.

## 🧭 Everyday commands

| What | Linux / macOS | Windows |
|---|---|---|
| Start and open the app | `./start.sh` | `.\start.bat` (or double-click it) |
| Update to the latest version | `git pull && ./start.sh` | `git pull; .\start.bat` |
| Stop (your data is kept) | `docker compose down` | `docker compose down` |
| Watch the app logs | `docker compose logs -f web` | `docker compose logs -f web` |

> [!WARNING]
> `docker compose down -v` permanently deletes the database. Use it only to start completely fresh.

## 📸 Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/trip_detail.webp" alt="Trip detail with route map"><br><sub><b>Trip detail:</b> stops and the road route on the map</sub></td>
    <td width="50%"><img src="docs/screenshots/matches.webp" alt="Route matches"><br><sub><b>Route matching:</b> trips whose destination lies on your route</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/new_trip.webp" alt="Create a trip"><br><sub><b>Create a trip:</b> search Dhaka places or pick them on the map</sub></td>
    <td width="50%"><img src="docs/screenshots/home.webp" alt="Landing page"><br><sub><b>Home:</b> one route, different destinations</sub></td>
  </tr>
</table>

## ✨ Features

- **Route-aware matching:** a trip matches when your destination lies along another traveller's actual road route.
- **Shared starting point:** travellers leaving from within 1 km of each other can ride together.
- **Trips and requests:** seats, fares, join requests with accept or decline, and in-app notices.
- **Dhaka places:** place search, map pins and private saved places (home, office, university).
- **Trust and safety:** ratings, blocked users, recovery codes and rate-limited sign-in.
- **Solid database:** 16 tables in 3NF with triggers, views, roles and indexes, all tested in CI.

## 🗄️ See the database

**In the browser:** start the viewer, then open **<http://localhost:8081>**.

```bash
docker compose --profile dbviewer up -d adminer
```

Log in with System `MySQL`, Server `db`, Username `root` and Database `travel_partner`. The password is the `MYSQL_ROOT_PASSWORD` value in your `.env` file. Click a table, then **Select data**. Click `created_at` twice to see the newest rows first.

**In the terminal:** show the newest 10 rows of every main table and the row count of each table:

```bash
docker compose exec db sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysql -t -uroot travel_partner < /queries/02_show_latest_records.sql'
```

Both work on Windows, macOS and Linux, and are reachable from this computer only.

## 🛠️ Tech stack

Python 3.12 · Flask 3 · MySQL 8.4 · Redis · Docker Compose · Leaflet + OpenStreetMap · Geoapify (geocoding and routing)

<details>
<summary><b>📁 Project layout</b></summary>

| Path | Contents |
|---|---|
| `start.sh`, `start.bat` | One-command launchers (they run `scripts/quickstart.sh` / `scripts/quickstart.ps1`) |
| `app/` | Flask application: routes, templates, static files, logo |
| `database/init/` | Tables, sample data, triggers, views, roles and indexes, loaded on first start |
| `database/migrations/` | Safe, repeatable upgrades for existing databases (`apply_all.sh`) |
| `database/queries/` | Queries Q01 to Q17 and the latest-records viewer |
| `database/tests/`, `database/performance/` | SQL checks and EXPLAIN evidence used by CI |
| `tests/` | Python unit and MySQL integration tests |
| `scripts/` | Setup and optional offline-map helpers |

</details>

## 📄 License

[MIT](LICENSE). Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Geoapify and other providers have their own terms.

<sub>An academic project, not a public service. The Dhaka service area is an approximate boundary, not an official DNCC/DSCC one.</sub>
