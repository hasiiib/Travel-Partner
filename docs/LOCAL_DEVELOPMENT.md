# Run Travel Companion — GitHub Browser or Downloaded Copy

Two run modes are supported. You do not need to install Python or MySQL on your own computer when using GitHub Codespaces. A downloaded copy requires Docker.

## Option A — GitHub Codespaces (no local project download)

1. Sign in to GitHub and open this repository.
2. Switch to branch feature/local-dbms-web-app.
3. Click Code → Codespaces → Create codespace.
4. Wait for the dev container to build. It includes Python and starts MySQL 8.4 through Docker Compose.
5. Flask starts on port 5000. Open the forwarded Travel Companion Web App port in the Ports tab/browser.
6. MySQL is available to the app at host db, port 3306.

This runs on GitHub-hosted Codespaces compute, not on the normal GitHub repository page and not on your physical computer. Codespaces availability, included hours/storage and billing depend on your GitHub account/plan. Stop/delete the Codespace when finished to avoid unnecessary usage.

## Option B — Download/clone for instructor demonstration

Requirements: Docker Desktop on Windows/macOS, or Docker Engine + Docker Compose on Linux.

1. Download the repository ZIP from branch feature/local-dbms-web-app, or clone it.
2. Extract the ZIP if downloaded.
3. Open a terminal in the project folder.
4. Run:

~~~bash
docker compose up --build
~~~

5. Open http://localhost:5000.
6. Stop with Ctrl+C. Remove containers with docker compose down.

MySQL runs in its own container. Its data is stored in the named Docker volume travel_companion_mysql_data. Restarting containers does not normally erase it. To deliberately delete the database volume too, run docker compose down -v; this permanently deletes the local demo database data.

The demo credentials in compose.yaml are development-only placeholders. Never reuse them for public deployment or real user data.

## Configuration

- Flask binds to 0.0.0.0:5000 inside the container so Codespaces and Docker port forwarding can reach it.
- MySQL host inside the Compose network: db.
- Database name: travel_companion.
- Application DB account: travel_app.
- Compose passwords are disposable development placeholders.
- Database schema and seed scripts will be added under database/ and wired into automatic initialization.

## Troubleshooting

- If port 5000 is busy locally, stop the process using it or change the published port in compose.yaml.
- If MySQL is still starting, wait for its health check.
- If a Codespace does not open the app automatically, open the Ports tab and visit port 5000.
- If Docker is unavailable locally, use Codespaces instead.
