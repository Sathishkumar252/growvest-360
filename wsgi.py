"""WSGI entry point for production hosts (PythonAnywhere, gunicorn). Local-ku run.py thaan use pannunga."""
from app import create_app

application = create_app()