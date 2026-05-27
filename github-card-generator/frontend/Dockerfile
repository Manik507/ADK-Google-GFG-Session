FROM nginx:alpine

# Install envsubst (provided by gettext package in alpine)
RUN apk add --no-cache gettext

# Copy the HTML file and Nginx config to template locations
COPY index.html /etc/nginx/templates/index.html
COPY nginx.conf.template /etc/nginx/templates/nginx.conf.template

# Nginx alpine image automatically runs envsubst on files in /etc/nginx/templates/*.template
# but we need to make sure the output goes to the right place. 
# Actually, the official nginx image already supports /etc/nginx/templates 
# and outputs to /etc/nginx/conf.d or similar. 
# For a simple static file, we'll use a custom entrypoint script.

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 80

ENTRYPOINT ["/entrypoint.sh"]
CMD ["nginx", "-g", "daemon off;"]
