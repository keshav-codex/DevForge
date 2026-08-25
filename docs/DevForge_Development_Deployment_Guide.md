# DevForge --- Development & Deployment Guide

## 1. Purpose

Practical setup and deployment guide for the DevForge Django project.

**Source of truth:** the supplied `settings.py` and `requirements.txt`.
Where those files do not specify an exact value or procedure, this guide
marks it as project-specific rather than inventing it.

------------------------------------------------------------------------

## 2. Technology Stack

  Area                     Technology
  ------------------------ ---------------------------------------
  Language                 Python
  Web framework            Django 6.1
  API framework            Django REST Framework 3.18.0
  Database                 PostgreSQL
  Database configuration   `dj-database-url`
  Authentication           Django + Django Allauth
  Social authentication    Google
  Gmail integration        Google Gmail API
  System email             Resend API
  AI                       Gemini API + OpenAI API configuration
  Production server        Gunicorn
  Static files             WhiteNoise
  Environment variables    `python-dotenv` locally
  Production platform      Render
  PDF/DOCX processing      `pypdf`, `python-docx`

------------------------------------------------------------------------

## 3. Prerequisites

The supplied files do not pin a Python version. Check the project
environment with:

``` bash
python --version
pip --version
```

Required services/tools:

-   Python
-   PostgreSQL
-   Git
-   GitHub
-   Google Cloud project for OAuth/Gmail APIs
-   Resend account/domain for system email
-   Gemini/OpenAI API credentials where those features are used
-   Render account for production deployment

------------------------------------------------------------------------

## 4. Clone and Create the Environment

``` bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd <PROJECT_DIRECTORY>
```

Windows:

``` bash
python -m venv venv
venv\Scriptsctivate
```

macOS/Linux:

``` bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

``` bash
pip install -r requirements.txt
```

------------------------------------------------------------------------

## 5. Important Installed Packages

The supplied `requirements.txt` includes:

``` text
Django==6.1
django-allauth==65.19.1
djangorestframework==3.18.0
dj-database-url==3.1.2
psycopg==3.3.4
psycopg-binary==3.3.4
google-api-python-client==2.198.0
google-auth==2.56.3
google-auth-oauthlib==1.4.0
google-genai==2.18.1
openai==3.2.0
resend==2.40.1
gunicorn==26.0.0
whitenoise==6.12.0
python-dotenv==1.2.3
pypdf==6.16.1
python-docx==1.2.0
```

------------------------------------------------------------------------

## 6. Environment Variables

`settings.py` loads `.env` locally:

``` python
load_dotenv()
```

### Local `.env`

Create `.env` in the project root:

``` env
SECRET_KEY=your_django_secret_key
DEBUG=True

ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=

DB_USER=your_postgresql_user
DB_PASSWORD=your_postgresql_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=your_database_name

OPENAI_API_KEY=your_openai_api_key
GEMINI_API_KEY=your_gemini_api_key

RESEND_API_KEY=your_resend_api_key
DEFAULT_FROM_EMAIL=DevForge <devforge@devtechforge.shop>
```

Never commit `.env`.

### Production

Render Environment Variables should contain the production values for:

``` text
SECRET_KEY
DEBUG
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
DATABASE_URL
OPENAI_API_KEY
GEMINI_API_KEY
RESEND_API_KEY
DEFAULT_FROM_EMAIL
```

Google/Allauth credentials required by the deployed authentication
configuration must also be configured securely. Exact credential names
are not present in the supplied `settings.py`.

------------------------------------------------------------------------

## 7. PostgreSQL

### Local

If `DATABASE_URL` is absent, DevForge uses:

``` text
DB_USER
DB_PASSWORD
DB_HOST
DB_PORT
DB_NAME
```

The project builds the PostgreSQL connection with `dj-database-url`.

Create the database in PostgreSQL and put its values in `.env`.

### Render

If:

``` text
DATABASE_URL
```

exists, DevForge uses:

``` python
dj_database_url.parse(
    DATABASE_URL,
    conn_max_age=600,
    ssl_require=True,
)
```

Do not replace the Render `DATABASE_URL` with local database values.

------------------------------------------------------------------------

## 8. Django Setup Commands

Check configuration:

``` bash
python manage.py check
```

Create migrations:

``` bash
python manage.py makemigrations
```

Apply migrations:

``` bash
python manage.py migrate
```

View migration state:

``` bash
python manage.py showmigrations
```

Create admin user:

``` bash
python manage.py createsuperuser
```

Start development server:

``` bash
python manage.py runserver
```

------------------------------------------------------------------------

## 9. Authentication

DevForge uses Django authentication plus Django Allauth:

``` python
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
```

The Sites framework is enabled:

``` python
SITE_ID = 1
```

Allauth URLs are mounted at:

``` text
/accounts/
```

Google configuration requests:

``` text
profile
email
openid
https://www.googleapis.com/auth/gmail.send
```

and:

``` python
SOCIALACCOUNT_STORE_TOKENS = True
```

Offline access is requested:

``` python
"AUTH_PARAMS": {
    "access_type": "offline",
}
```

The supplied settings establish the Django-side configuration, but do
not contain the exact Google Cloud Console client values or redirect URI
values. Those must be taken from the actual Google Cloud project.

------------------------------------------------------------------------

## 10. Gmail API

DevForge requests:

``` text
https://www.googleapis.com/auth/gmail.send
```

The installed packages support Google OAuth and Gmail API access.

Conceptually:

``` text
Google OAuth
    ↓
Stored OAuth token
    ↓
Gmail API
    ↓
Send on behalf of authenticated user
```

This is separate from Resend.

------------------------------------------------------------------------

## 11. Resend System Email

DevForge system emails use the Resend API.

Settings:

``` python
RESEND_API_KEY = os.getenv("RESEND_API_KEY")

DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL",
    "DevForge <devforge@devtechforge.shop>",
)
```

Local:

``` env
RESEND_API_KEY=your_resend_api_key
DEFAULT_FROM_EMAIL=DevForge <devforge@devtechforge.shop>
```

Render:

``` text
RESEND_API_KEY=your_resend_api_key
DEFAULT_FROM_EMAIL=DevForge <devforge@devtechforge.shop>
```

The verified sending domain must match the sender domain.

The supplied project currently uses:

``` text
devtechforge.shop
```

------------------------------------------------------------------------

## 12. Resend vs Gmail API

These are two different email systems.

### DevForge system emails

``` text
Django
  ↓
Resend API
  ↓
Recipient
```

Used for application emails such as welcome/login notifications.

### User Gmail feature

``` text
Authenticated user
  ↓
Google OAuth token
  ↓
Gmail API
  ↓
Recipient
```

Used when DevForge sends an email on behalf of the user.

Do not mix these implementations.

------------------------------------------------------------------------

## 13. AI APIs

`settings.py` loads:

``` python
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
```

Packages:

``` text
google-genai==2.18.1
openai==3.2.0
```

Local:

``` env
OPENAI_API_KEY=your_key
GEMINI_API_KEY=your_key
```

Render:

``` text
OPENAI_API_KEY
GEMINI_API_KEY
```

The supplied files do not define the AI service functions, prompts, or
model names, so those details should be documented from `apps.ai` source
code.

------------------------------------------------------------------------

## 14. Django REST Framework

DevForge includes:

``` text
djangorestframework==3.18.0
```

and:

``` python
"rest_framework",
```

The project separates report pages and APIs in its URL structure:

``` text
/reports/
/reports/api/
```

This allows normal Django views and DRF APIs to coexist.

------------------------------------------------------------------------

## 15. Static Files

Configuration:

``` python
STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = BASE_DIR / "staticfiles"
```

Collect production static files:

``` bash
python manage.py collectstatic
```

------------------------------------------------------------------------

## 16. WhiteNoise

DevForge uses:

``` text
whitenoise==6.12.0
```

with:

``` python
"whitenoise.middleware.WhiteNoiseMiddleware",
```

and:

``` python
STATICFILES_STORAGE = (
    "whitenoise.storage.CompressedManifestStaticFilesStorage"
)
```

WhiteNoise serves collected static files in production.

------------------------------------------------------------------------

## 17. Media Files

Configuration:

``` python
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
```

The supplied settings do not specify persistent Render media storage or
an external object-storage provider. Production media persistence
therefore needs a separate storage decision if uploaded files must
survive service/container replacement.

------------------------------------------------------------------------

## 18. Production Security

When `DEBUG=False`, DevForge enables:

``` python
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
```

Render proxy configuration:

``` python
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)
```

Additional browser security settings:

``` python
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
```

------------------------------------------------------------------------

## 19. Render Deployment

The supplied configuration uses:

``` python
WSGI_APPLICATION = "config.wsgi.application"
```

and includes:

``` text
gunicorn==26.0.0
```

A corresponding Gunicorn command is:

``` bash
gunicorn config.wsgi:application
```

The exact Render service configuration/start command is not included in
the supplied files, so use the command configured for the actual Render
service.

Typical deployment flow:

``` text
GitHub
  ↓
Render
  ↓
Install requirements.txt
  ↓
Load Environment Variables
  ↓
Run migrations
  ↓
Collect static files
  ↓
Start Gunicorn
```

------------------------------------------------------------------------

## 20. Render Environment Checklist

Configure:

``` text
SECRET_KEY
DEBUG=False
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
DATABASE_URL
OPENAI_API_KEY
GEMINI_API_KEY
RESEND_API_KEY
DEFAULT_FROM_EMAIL
```

Also configure the required Google/Allauth production credentials
securely.

Do not commit production secrets.

------------------------------------------------------------------------

## 21. Git Workflow

Check:

``` bash
git status
```

Add:

``` bash
git add .
```

Commit:

``` bash
git commit -m "Describe the change"
```

Push:

``` bash
git push origin main
```

Before pushing, verify that `.env` and secret files are ignored.

------------------------------------------------------------------------

## 22. `.gitignore`

Local secrets and generated files should not be committed.

Common entries:

``` text
.env
venv/
__pycache__/
*.pyc
media/
staticfiles/
```

Review the existing project `.gitignore` before changing it.

------------------------------------------------------------------------

## 23. Dependency Updates

Install a package:

``` bash
pip install <package>
```

Update the pinned dependency file:

``` bash
pip freeze > requirements.txt
```

Commit:

``` bash
git add requirements.txt
git commit -m "Update dependencies"
git push origin main
```

------------------------------------------------------------------------

## 24. Useful Development Commands

``` bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py showmigrations
python manage.py createsuperuser
python manage.py runserver
python manage.py collectstatic
```

------------------------------------------------------------------------

## 25. Troubleshooting

### Django configuration

``` bash
python manage.py check
```

Check:

-   `.env`
-   installed packages
-   database variables
-   `settings.py`

### Database

Local:

``` text
DB_USER
DB_PASSWORD
DB_HOST
DB_PORT
DB_NAME
```

Production:

``` text
DATABASE_URL
```

### Google login

Check:

-   Google OAuth configuration
-   Allauth provider configuration
-   redirect URI
-   Google API configuration
-   production environment variables
-   `/accounts/` URL inclusion

### Resend

Check:

``` text
RESEND_API_KEY
DEFAULT_FROM_EMAIL
```

The sender must belong to the verified Resend domain.

### Static files

Run:

``` bash
python manage.py collectstatic
```

Check:

``` text
STATIC_URL
STATICFILES_DIRS
STATIC_ROOT
```

### Render HTTPS/CSRF

Check:

``` text
DEBUG=False
ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS
```

and:

``` python
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)
```

------------------------------------------------------------------------

## 26. Local Development Workflow

``` text
Activate venv
    ↓
Load .env
    ↓
PostgreSQL
    ↓
Django check
    ↓
Migrations
    ↓
Runserver
    ↓
Test authentication
    ↓
Test Gmail integration
    ↓
Test Resend
    ↓
Test AI
    ↓
Test APIs
    ↓
Test files
```

------------------------------------------------------------------------

## 27. Production Workflow

``` text
Commit code
    ↓
Push GitHub
    ↓
Render detects deployment
    ↓
Install requirements.txt
    ↓
Load Render Environment Variables
    ↓
Connect PostgreSQL
    ↓
Run migrations
    ↓
Collect static files
    ↓
Gunicorn
    ↓
Production testing
```

------------------------------------------------------------------------

## 28. Final Local Checklist

``` text
[ ] Python installed
[ ] Virtual environment created
[ ] requirements.txt installed
[ ] .env created
[ ] SECRET_KEY configured
[ ] DEBUG configured
[ ] PostgreSQL configured
[ ] Database created
[ ] Migrations applied
[ ] Google OAuth configured
[ ] Resend API key configured
[ ] Resend sending domain verified
[ ] Gemini API key configured if used
[ ] OpenAI API key configured if used
[ ] python manage.py check passes
[ ] Local application tested
```

------------------------------------------------------------------------

## 29. Final Render Checklist

``` text
[ ] GitHub repository updated
[ ] requirements.txt committed
[ ] SECRET_KEY configured
[ ] DEBUG=False
[ ] ALLOWED_HOSTS configured
[ ] CSRF_TRUSTED_ORIGINS configured
[ ] DATABASE_URL configured
[ ] Google authentication configured
[ ] Resend API key configured
[ ] Verified sender configured
[ ] Gemini API key configured if used
[ ] OpenAI API key configured if used
[ ] Static files configured
[ ] Gunicorn configured
[ ] Deployment successful
[ ] Database migrations applied
[ ] Google login tested
[ ] Welcome email tested
[ ] Login email tested
[ ] AI tested
[ ] DRF APIs tested
[ ] File functionality tested
```

------------------------------------------------------------------------

## 30. Version Reference

From the supplied `requirements.txt`:

``` text
Django==6.1
django-allauth==65.19.1
djangorestframework==3.18.0
dj-database-url==3.1.2
psycopg==3.3.4
psycopg-binary==3.3.4
google-api-python-client==2.198.0
google-auth==2.56.3
google-auth-oauthlib==1.4.0
google-genai==2.18.1
openai==3.2.0
resend==2.40.1
gunicorn==26.0.0
whitenoise==6.12.0
python-dotenv==1.2.3
pypdf==6.16.1
python-docx==1.2.0
```

Use the committed `requirements.txt` as the dependency source for
deployment.

------------------------------------------------------------------------

## 31. Quick Start

``` bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd <PROJECT_DIRECTORY>

python -m venv venv
venv\Scriptsctivate

pip install -r requirements.txt

python manage.py check
python manage.py migrate
python manage.py runserver
```

Production server:

``` bash
gunicorn config.wsgi:application
```

------------------------------------------------------------------------

## 32. Source Limitations

The supplied `settings.py` and `requirements.txt` do not specify:

-   Exact GitHub repository URL
-   Exact Google Cloud client ID/secret
-   Exact Google OAuth redirect URIs
-   Exact Render build/start command configuration
-   AI service functions/prompts/model names
-   Leaflet HTML/JavaScript configuration
-   Production persistent media storage provider
-   Complete DRF endpoint documentation

Those details should be added from the corresponding DevForge source
files/configuration rather than guessed.

------------------------------------------------------------------------

# End of DevForge Development & Deployment Guide
