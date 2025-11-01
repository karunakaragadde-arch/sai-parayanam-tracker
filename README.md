# Sai Parayanam Tracker

A web-based system to manage and track recurring Sai Parayanam reading tasks among devotees of Sri Shirdi Sai Baba.

## Features

- Google OAuth authentication
- Hierarchical organization (Communities → Groups → Users)
- Automated chapter assignment (51 chapters of Sai Parayanam)
- Reading task management with configurable cycles
- Email notifications and reminders
- Comprehensive reporting and analytics
- Role-based access control

## Setup

### Prerequisites

- Python 3.8+
- PostgreSQL (for production)
- Redis (for background tasks)

### Installation

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. Initialize the database:
   ```bash
   flask db init
   flask db migrate -m "Initial migration"
   flask db upgrade
   ```

6. Run the application:
   ```bash
   python sai_parayanam_tracker.py
   ```

## Development

The application follows a modular structure:

- `app/` - Main application package
  - `models/` - Database models
  - `auth/` - Authentication blueprint
  - `main/` - Main application routes
  - `api/` - REST API endpoints
  - `services/` - Business logic layer
  - `utils/` - Utility functions
  - `templates/` - HTML templates
- `config.py` - Configuration settings
- `sai_parayanam_tracker.py` - Application entry point

## License

This project is developed for the devotees of Sri Shirdi Sai Baba.