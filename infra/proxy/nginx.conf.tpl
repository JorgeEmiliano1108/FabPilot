# C-02 Proxy inverso (Matriz §2.1, RNF-01). Solo publica /api e /ingesta; todo lo demás es 404.
# Sin root, con raíz de solo lectura: todas las rutas temporales van a /tmp (tmpfs).
pid /tmp/nginx.pid;
worker_processes auto;
error_log /dev/stderr warn;

events { worker_connections 1024; }

http {
  access_log /dev/stdout;
  client_body_temp_path /tmp/cb; proxy_temp_path /tmp/pr; fastcgi_temp_path /tmp/fc;
  uwsgi_temp_path /tmp/uw; scgi_temp_path /tmp/sc;
  server_tokens off;
  # Resolución perezosa por el DNS de la red de Podman (se toma de /etc/resolv.conf al arrancar):
  resolver __DNS__ valid=10s;

  # Límite de peticiones (API4:2023). Valores [meta propuesta]; ajustar con datos reales.
  limit_req_zone $binary_remote_addr zone=api:10m rate=20r/s;
  limit_req_zone $binary_remote_addr zone=ingesta:10m rate=50r/s;
  limit_req_status 429;

  server {
    listen 8443 ssl;
    http2 on;
    ssl_certificate     /run/secrets/tls.crt;
    ssl_certificate_key /run/secrets/tls.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header X-Content-Type-Options nosniff always;
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header Cache-Control "no-store" always;
    client_max_body_size 1m;

    # La API interna (llamadas entre servicios, D-07) solo existe en la red `app`; desde fuera no se publica.
    location ^~ /api/interno/ { return 404; }
    location /api/ {
      limit_req zone=api burst=40 nodelay;
      set $django http://django:8000;
      proxy_pass $django;
      proxy_set_header Host $host;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-For $remote_addr;
    }
    location /ingesta/ {
      limit_req zone=ingesta burst=100 nodelay;
      set $telemetria http://ms-telemetria:8000;
      rewrite ^/ingesta/(.*)$ /v1/ingesta/$1 break;
      proxy_pass $telemetria;
      proxy_set_header Host $host;
      proxy_set_header X-Forwarded-For $remote_addr;
    }
    # Comprobación de salud del propio proxy (no expone ningún servicio interno).
    location = /salud { default_type text/plain; return 200 "ok\n"; }
    location / { return 404; }
  }
}
