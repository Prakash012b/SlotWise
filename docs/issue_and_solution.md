# Development Issues and Solutions

# Issue
Docker Compose configuration error
# Cause or investigation
Incorrect YAML indentation
# Solution
Corrected service and volume configuration


# Issue
MySQL hostname error
# Cause or investigation
Incorrect database hostname
# Solution
Updated the hostname to match the Docker service


# Issue
Database access denied
# Cause or investigation
Inconsistent database credentials
# Solution
Aligned database user permissions and environment variables


# Issue
Flask SECRET_KEY error
# Cause or investigation
Missing environment variable# Solution
# Solution
Configured the secret key through environment variables


# Issue
CSRFError exception
# Cause or investigation
Missing Python import# Solution
# Solution
Added the required Flask-WTF import



# Issue
Gunicorn startup failure
# Cause or investigation
Incorrect shell command quotation
# Solution
Replaced the shell command with an executable Docker CMD


# Issue
Railway 502/504 errors
# Cause or investigation
Frontend-to-backend connection timeout, suspected stale DNS resolution
# Solution
Enabled dynamic Nginx DNS resolution and configured connection timeouts

# Final Verification

All 42 automated tests passed locally. The deployed application successfully processed login, session, profile and appointment API requests after the deployment changes.

A subsequent README update was pushed to GitHub, and the public application remained accessible after the CI/CD process.