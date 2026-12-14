# Use a lightweight Nginx web server.
FROM nginx:alpine

# Default backend address for local Docker Compose.
ENV BACKEND_HOST=app:5000

# Automatically detect the container's DNS resolvers.
# Supports local Docker and Railway networking.
ENV NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1

# Copy the configurable Nginx template.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template

# Copy standalone frontend pages.
COPY *.html /usr/share/nginx/html/

# Copy CSS files.
COPY css/ /usr/share/nginx/html/css/

# Copy JavaScript files.
COPY js/ /usr/share/nginx/html/js/

# Expose the frontend HTTP port.
EXPOSE 80