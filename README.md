# SlotWise – Appointment Booking and Scheduling System

# Project Overview

SlotWise is a cloud-based appointment booking and scheduling web application developed for the Cloud Application Development module at the National College of Ireland.

The application allows customers to browse services, book appointments and manage existing bookings. Service providers can manage their services, working hours and customer appointments.

# Live Application

# https://slotwise-frontend-production.up.railway.app

# Main Features

# Customer

- Register and log in.

- Browse available services.

- View available appointment times.

- Book, reschedule and cancel appointments.

- View appointment history.

- Update profile details.

# Service Provider

- Register and log in.

- Create, view, update and delete services.

- Manage working hours.

- View and cancel customer appointments.

- Update profile details.

# System Features

- Appointment scheduling and overlap prevention.

- REST API communication.

- Password hashing and CSRF protection.

- Role-based access control.

- Automated testing.

- Continuous integration and deployment.

# Technology Stack

Component                                 Technology

Frontend                                   HTML, CSS, JavaScript and Bootstrap

Backend                                     Python and Flask

Database                                    MySQL

Web server                                   Nginx

Application server                            Gunicorn

Containerisation                              Docker and Docker Compose

Testing                                       Pytest

CI/CD                                          GitHub Actions

Cloud hosting                                  Railway

# Running the Application Locally

# Prerequisites

- Docker Desktop

- Git or GitHub Desktop

- Python for generating credentials

# Download the project

Clone the GitHub repository using GitHub Desktop or download the source code.

# Configure environment variables

# Copy the .env.example file and rename the copy to .env.

Generate a Flask secret key using:

# python -c "import secrets; print(secrets.token_hex(32))"

Replace the placeholder secret key and database passwords inside .env with your own values.

# Start the application

Ensure Docker Desktop is running.

Open a terminal in the project directory and run:

# docker compose up --build -d

# Access the application

# Frontend:

- http://localhost:8080

- Backend health endpoint:

- http://localhost:5000/api/health

Register a customer or service provider account to use the application.

# Run automated tests

# docker compose exec app python -m pytest tests/ -v

The project contains 42 automated tests covering API functionality, input validation, authentication, service management, appointment scheduling and database integration.

# Stop the application

- docker compose down

# Cloud Deployment

SlotWise is deployed on Railway using three separate services:

- Nginx frontend.

- Flask backend running through Gunicorn.

- MySQL database.

The frontend is publicly accessible through HTTPS, while the backend and database communicate through Railway's private network.

GitHub Actions automatically builds and tests the application. Railway is configured to wait for successful CI checks before deploying production changes.

# Security

The application implements password hashing, CSRF protection, session management, parameterised SQL queries and role-based access control.

Sensitive configuration values are stored in environment variables and excluded from version control.

# Current Limitations

Providers configure daily working hours rather than individual weekly schedules.

Online payments are not implemented.

Email notifications and password recovery are not implemented.



# Author

# Prakash Pyakurel

# National College of Ireland

