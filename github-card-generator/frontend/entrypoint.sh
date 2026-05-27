#!/bin/sh
# Substitute environment variables in the HTML template
envsubst '${BACKEND_URL}' < /etc/nginx/templates/index.html > /usr/share/nginx/html/index.html

# Substitute the PORT environment variable in the Nginx config template
envsubst '${PORT}' < /etc/nginx/templates/nginx.conf.template > /etc/nginx/conf.d/default.conf

# Execute the CMD
exec "$@"
