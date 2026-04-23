# Nginx container
FROM nginx:alpine

# Copy Nginx configuration file
COPY docker/nginx/nginx.conf /etc/nginx/conf.d/default.conf

# Create necessary directories
RUN mkdir -p /usr/share/nginx/html

# Set timezone
RUN apk add --no-cache tzdata && \
    cp /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone

# 8080 HTTP
# 443 HTTPS
EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]