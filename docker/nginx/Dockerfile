# Nginx容器
FROM nginx:alpine

# 复制Nginx配置文件
COPY docker/nginx/nginx.conf /etc/nginx/conf.d/default.conf

# 复制SSL证书文件到容器
COPY docker/nginx/gvmv.eurekaomics.cn_cert_chain.pem /etc/nginx/ssl/cert.pem
COPY docker/nginx/gvmv.eurekaomics.cn_key.key /etc/nginx/ssl/key.pem

# 创建必要的目录
RUN mkdir -p /usr/share/nginx/html /etc/nginx/ssl

# 设置时区
RUN apk add --no-cache tzdata && \
    cp /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone

# 8080 HTTP
# 443 HTTPS
EXPOSE 8080 443

CMD ["nginx", "-g", "daemon off;"]