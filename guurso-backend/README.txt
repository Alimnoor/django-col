=========================================================
🛠️  DOCKER SETUP GUIDE FOR DJANGO PROJECT - "GUURSO"
=========================================================

Project Path (WSL Ubuntu):
    /home/kick-ecosystem/python/django/guurso-backend

Project Structure:
    guurso-backend/
    ├── manage.py
    ├── guurso/
    ├── account/
    ├── Pipfile
    ├── Pipfile.lock
    ├── Dockerfile
    ├── .dockerignore
    ├── docker-compose.yml
    ├── docker-compose.prod.yml
    ├── entrypoint.sh
    ├── .env
    ├── .env.production
    ├── README.txt  ← (this file)

---------------------------------------------------------
1️⃣  DOCKER BASICS
---------------------------------------------------------
- Image:  Template that defines how your app runs.
- Container: Running instance of an image.
- Dockerfile: Instructions to build an image.
- docker-compose.yml: Defines and runs multi-container stacks.
- .dockerignore: Prevents unwanted files from entering the image.
- Volume: Persistent or shared data (e.g., database).
- Network: Lets containers talk to each other.

---------------------------------------------------------
2️⃣  FILE STRUCTURE (ALL AT PROJECT ROOT)
---------------------------------------------------------
/home/kick-ecosystem/python/django/guurso-backend/
├── Dockerfile
├── .dockerignore
├── docker-compose.yml
├── docker-compose.prod.yml
├── entrypoint.sh
├── .env
├── .env.production
├── manage.py
├── guurso/
├── account/
├── Pipfile
├── Pipfile.lock

---------------------------------------------------------
3️⃣  DOCKERFILE
---------------------------------------------------------
# File: Dockerfile
# Purpose: Build Django environment using Pipenv

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pipenv

COPY Pipfile Pipfile.lock /app/
RUN pipenv install --system --deploy --ignore-pipfile

COPY . /app
RUN chmod +x /app/entrypoint.sh

RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "guurso.wsgi:application", "--bind", "0.0.0.0:8000"]

---------------------------------------------------------
4️⃣  .DOCKERIGNORE
---------------------------------------------------------
__pycache__
*.pyc
*.pyo
*.pyd
.env
.venv
venv/
.env/
*.sqlite3
.git
.gitignore
node_modules/
media/

---------------------------------------------------------
5️⃣  ENTRYPOINT.SH
---------------------------------------------------------
#!/usr/bin/env bash
set -e

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting application..."
exec "$@"

# Make executable:
#   chmod +x entrypoint.sh

---------------------------------------------------------
6️⃣  ENVIRONMENT FILES
---------------------------------------------------------

# .env  (for development)
DEBUG=1
SECRET_KEY=your_local_secret_key
DJANGO_ALLOWED_HOSTS=*
DATABASE_URL=postgres://guurso:guurso@db:5432/guurso

# .env.production (for production)
DEBUG=0
SECRET_KEY=your_production_secret_key
DJANGO_ALLOWED_HOSTS=guurso.com,www.guurso.com
DATABASE_URL=postgres://guurso:supersecurepassword@db:5432/guurso

---------------------------------------------------------
7️⃣  DOCKER COMPOSE (DEVELOPMENT)
---------------------------------------------------------
# File: docker-compose.yml
version: "3.9"

services:
  web:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: guurso
      POSTGRES_USER: guurso
      POSTGRES_PASSWORD: guurso
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:

---------------------------------------------------------
8️⃣  DOCKER COMPOSE (PRODUCTION)
---------------------------------------------------------
# File: docker-compose.prod.yml
version: "3.9"

services:
  web:
    build: .
    command: gunicorn guurso.wsgi:application --bind 0.0.0.0:8000
    ports:
      - "8000:8000"
    env_file:
      - .env.production
    restart: always
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: guurso
      POSTGRES_USER: guurso
      POSTGRES_PASSWORD: supersecurepassword
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: always

volumes:
  postgres_data:

---------------------------------------------------------
9️⃣  BUILD & RUN (DEVELOPMENT)
---------------------------------------------------------
# Step 1: Go to project directory
cd ~/python/django/guurso-backend

# Step 2: Build and start containers
docker compose up --build

# Step 3: Access your app
http://localhost:8000

# Step 4: Run commands inside container
docker compose exec web bash

# Step 5: Create superuser
python manage.py createsuperuser

---------------------------------------------------------
🔟  RUN PRODUCTION MODE
---------------------------------------------------------
# Step 1: Build and start with production overrides
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d

# Step 2: Apply migrations
docker compose exec web python manage.py migrate

# Step 3: Check logs
docker compose logs -f web

---------------------------------------------------------
1️⃣1️⃣  COMMON COMMANDS
---------------------------------------------------------
# Stop all containers
docker compose down

#start all container
docker compose up --build

# View running containers
docker ps

# View logs
docker logs -f <container_id>

# Remove unused containers/images
docker system prune -a

# Enter running web container
docker compose exec web bash

#Enter running redis container
docker exec -it redis redis-cli

---------------------------------------------------------
1️⃣2️⃣  IMPORTANT NOTES
---------------------------------------------------------
✅ Always include `.dockerignore`
✅ Never commit `.env` or `.env.production`
✅ Use non-root user for security
✅ Run migrations after build
✅ For production, set DEBUG=0 and correct ALLOWED_HOSTS
✅ Static files must be collected using `collectstatic`
✅ Use `docker compose up --build` every time you modify the Dockerfile

---------------------------------------------------------
1️⃣3️⃣  NEXT STEPS (OPTIONAL)
---------------------------------------------------------
- Add Nginx container to serve static files in production
- Push built image to Docker Hub or GitHub Container Registry
- Add CI/CD pipeline to build and deploy automatically

---------------------------------------------------------
🧩 CONNECT THE DOTS
---------------------------------------------------------
Dockerfile → Builds environment (Python, dependencies)
entrypoint.sh → Runs migrations, static files, then starts app
docker-compose.yml → Runs web + database containers together
.env → Local dev configuration
.env.production → Production configuration
.dockerignore → Keeps builds clean and secure

---------------------------------------------------------
END OF FILE
=========================================================
