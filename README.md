# Django Follow-Up Management App

A production-ready Django application for managing clinic follow-ups with multi-tenancy, secure public access via tokens, and comprehensive admin interface.

## Features

- 🏥 **Multi-Clinic Support**: Complete data isolation between clinics
- 🔐 **Secure Authentication**: Django's built-in auth with clinic-level access control
- 🔗 **Public Access Links**: Token-based public pages for patients (no login required)
- 📊 **Dashboard**: Filterable follow-up list with status and date range filters
- 📈 **Analytics**: Track public page views for each follow-up
- 🌐 **Multi-Language**: Support for English and Hindi
- 📁 **CSV Import**: Bulk import follow-ups via management command
- ✅ **Comprehensive Tests**: Unit tests for all critical functionality

## Tech Stack

- **Python**: 3.11+
- **Django**: 5.x
- **Database**: MySQL 8.0
- **Frontend**: Bootstrap 5
- **Deployment**: Docker & Docker Compose

## Quick Start with Docker (Recommended)

### Prerequisites

- Docker Desktop (Windows/Mac) or Docker Engine (Linux)
- Docker Compose

### Setup Steps

1. **Build and start services**
   ```powershell
   docker-compose up -d --build
   ```
   
   This will:
   - Build the Django application image
   - Start MySQL 8.0 container
   - Run database migrations automatically
   - Start Django development server on port 8000

2. **Create a superuser**
   ```powershell
   docker-compose exec web python manage.py createsuperuser
   ```

3. **Access the application**
   - Admin: http://localhost:8000/admin
   - Dashboard: http://localhost:8000/ (requires login)

### Initial Data Setup

1. **Login to admin** and create a Clinic

2. **Create a UserProfile** for your superuser:
   - Go to User Profiles in admin
   - Click "Add User Profile"
   - Select your user and the clinic you created

3. **Import sample data** (optional):
   ```powershell
   docker-compose exec web python manage.py import_followups --csv sample.csv --username <your-username>
   ```

### Useful Docker Commands

```powershell
# View logs
docker-compose logs -f web

# Stop services
docker-compose down

# Stop and remove volumes (deletes database)
docker-compose down -v

# Run tests
docker-compose exec web python manage.py test

# Access Django shell
docker-compose exec web python manage.py shell

# Run migrations
docker-compose exec web python manage.py migrate
```

## Local Development Setup (Alternative)

### Prerequisites

- Python 3.10+
- MySQL 8.0 installed locally
- pip and virtualenv

### Setup Steps

1. **Create virtual environment**
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

2. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure MySQL**
   
   Create database and user:
   ```sql
   CREATE DATABASE followup_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'followup_user'@'localhost' IDENTIFIED BY 'followup_pass';
   GRANT ALL PRIVILEGES ON followup_db.* TO 'followup_user'@'localhost';
   FLUSH PRIVILEGES;
   ```

4. **Create .env file**
   ```powershell
   cp .env.example .env
   ```
   
   Update `.env` with your local MySQL settings:
   ```
   DB_HOST=localhost
   DB_PORT=3306
   DB_NAME=followup_db
   DB_USER=followup_user
   DB_PASSWORD=followup_pass
   ```

5. **Run migrations**
   ```powershell
   python manage.py migrate
   ```

6. **Create superuser**
   ```powershell
   python manage.py createsuperuser
   ```

7. **Run development server**
   ```powershell
   python manage.py runserver
   ```
   
### CSV Import

Import follow-ups in bulk:

```powershell
# Docker
docker-compose exec web python manage.py import_followups --csv sample.csv --username admin

# Local
python manage.py import_followups --csv sample.csv --username admin
```

**CSV Format:**
```csv
patient_name,phone,language,due_date,notes,status
John Doe,555-123-4567,en,2026-02-01,Regular checkup,pending
```

**Required fields**: patient_name, phone, language, due_date  
**Optional fields**: notes, status (defaults to 'pending')  
**Language values**: `en` or `hi`  
**Date format**: YYYY-MM-DD

### Running Tests

All tests are located in `core/tests.py`:

```powershell
# Docker
docker-compose exec web python manage.py test

# Local
python manage.py test
```

**Test Coverage:**
1. ✅ Clinic code uniqueness
2. ✅ Public token uniqueness
3. ✅ Dashboard authentication requirement
4. ✅ Clinic data isolation
5. ✅ Public view logging

## Admin Interface

Access at http://localhost:8000/admin

**Registered Models:**
- **Clinics**: Manage clinics, view auto-generated codes
- **User Profiles**: Link users to clinics
- **Follow-Ups**: Full CRUD with filters and search
- **Public View Logs**: View analytics for public page visits

## Security Considerations

- Auto-generated tokens use `secrets.token_urlsafe()` for cryptographic strength
- All authenticated views use `LoginRequiredMixin`
- Clinic isolation enforced at queryset level
- CSRF protection enabled
- SQL injection prevention via Django ORM

## Production Deployment

For production:

1. **Update environment variables**:
   - Set `DEBUG=False`
   - Generate strong `DJANGO_SECRET_KEY`
   - Use strong database passwords

2. **Configure ALLOWED_HOSTS** in `settings.py`

3. **Collect static files**:
   ```powershell
   docker-compose exec web python manage.py collectstatic
   ```

4. **Use production WSGI server** (Gunicorn):
   ```dockerfile
   CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
   ```

5. **Set up reverse proxy** (Nginx) for static files and SSL

## Troubleshooting

### MySQL Connection Issues

If you see "Can't connect to MySQL server":
- Ensure MySQL container is healthy: `docker-compose ps`
- Check logs: `docker-compose logs db`
- Verify environment variables in `.env`

### Migration Errors

Reset migrations (development only):
```powershell
docker-compose down -v
docker-compose up -d --build
```

### Permission Denied (Docker)

On Linux, you may need to run with sudo or add your user to docker group.

## License

This project is for educational/demonstration purposes.

## Support

For issues or questions, please check:
- Django documentation: https://docs.djangoproject.com/
- Docker documentation: https://docs.docker.com/
