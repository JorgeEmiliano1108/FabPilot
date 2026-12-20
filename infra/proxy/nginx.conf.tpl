# C-02 Proxy inverso (Matriz §2.1, RNF-01). Solo publica /api e /ingesta; todo lo demás es 404.
# Sin root, con raíz de solo lectura: todas las rutas temporales van a /tmp (tmpfs).
pid /tmp/nginx.pid;
worker_processes auto;
error_log /dev/stderr warn;

events { worker_connections 1024; }

http {
  # S3/WP-01b: una línea JSON por petición con el ID que genera nginx. `escape=json` impide falsificar la línea
  # con un dato del cliente. Nunca se registra `$request_uri`: la query puede llevar un correo; `$uri` es la ruta normalizada.
  map $status $nivel_log { default INFO; ~^4 WARNING; ~^5 ERROR; }
  # La app puede traer su propio ID (32 hex) para unir su registro con el del proxy; si falta o no
  # tiene esa forma exacta, se usa el que genera nginx. Nunca se interpola un dato libre en el log.
  map $http_x_request_id $id_de_peticion {
    default $request_id;
    "~^[0-9A-Fa-f]{32}$" $http_x_request_id;
  }
  log_format json escape=json
    '{"ts":"$time_iso8601","nivel":"$nivel_log","logger":"proxy","evento":"acceso",'
    '"request_id":"$id_de_peticion","metodo":"$request_method","ruta":"$uri",'
    '"estado":$status,"bytes":$body_bytes_sent,"duracion_s":$request_time,'
    '"upstream_s":"$upstream_response_time"}';
  access_log /dev/stdout json;
  client_body_temp_path /tmp/cb; proxy_temp_path /tmp/pr; fastcgi_temp_path /tmp/fc;
  uwsgi_temp_path /tmp/uw; scgi_temp_path /tmp/sc;
  server_tokens off;
  # Resolución perezosa por el DNS de la red de Podman (se toma de /etc/resolv.conf al arrancar):
  resolver __DNS__ valid=10s;

  # Límite de peticiones (API4:2023). Valores [meta propuesta]; ajustar con datos reales.
  limit_req_zone $binary_remote_addr zone=api:10m rate=20r/s;
  limit_req_zone $binary_remote_addr zone=ingesta:10m rate=50r/s;
  limit_conn_zone $binary_remote_addr zone=conn:10m;
  limit_req_status 429;

  server {
    listen 8443 ssl;
    http2 on;
    ssl_certificate     /run/secrets/tls.crt;
    ssl_certificate_key /run/secrets/tls.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers on;
    ssl_session_tickets off;
    ssl_session_cache shared:SSL:10m;
    # Tiempos cortos y tope de conexiones por IP (DT-65). No se abre el puerto 80: RNF-01 manda solo 443.
    client_header_timeout 10s;
    client_body_timeout 10s;
    send_timeout 10s;
    keepalive_timeout 10s;
    limit_conn conn 20;

    # Cabeceras de seguridad (AU-4, DT-06; A02:2025). `always` las pone también en 404 y 5xx. El proxy es la única fuente: las que el destino
    # (Django) ya trae se descartan con proxy_hide_header para no duplicarlas ni contradecirlas. La CSP es la más estricta porque la API solo
    # sirve JSON y ninguna respuesta debe cargar nada ni incrustarse.
    add_header X-Content-Type-Options nosniff always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header Cache-Control "no-store" always;
    add_header Content-Security-Policy "default-src 'none'; frame-ancestors 'none'" always;
    add_header X-Frame-Options DENY always;
    add_header Referrer-Policy no-referrer always;
    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;
    # S3/WP-05: C-02 es la única fuente de X-Request-ID. `always` lo pone también en 404, 413, 429 y 502;
    # la cabecera que pueda traer el destino se descarta para que no haya dos identificadores distintos.
    add_header X-Request-ID $id_de_peticion always;
    proxy_hide_header X-Request-ID;
    proxy_hide_header X-Content-Type-Options;
    proxy_hide_header Strict-Transport-Security;
    proxy_hide_header Cache-Control;
    proxy_hide_header Content-Security-Policy;
    proxy_hide_header X-Frame-Options;
    proxy_hide_header Referrer-Policy;
    proxy_hide_header Permissions-Policy;
    client_max_body_size 1m;

    # La API interna (llamadas entre servicios, D-07) solo existe en la red `app`; desde fuera no se publica.
    location ^~ /api/interno/ { return 404; }
    # La importación del historial de paros (RF-18) recibe un CSV de hasta 1 MiB más el envoltorio multipart: solo esa ruta exacta admite 2 MB. El resto de
    # la API sigue con 1 MB y una ruta disfrazada cae en `location /api/`, no aquí. Django vuelve a limitar el archivo (importacion.LIMITE_BYTES).
    location = /api/v1/paros/importar/ {
      client_max_body_size 2m;
      limit_req zone=api burst=40 nodelay;
      set $django https://django:8000;
      proxy_pass $django;
      proxy_ssl_verify on;
      proxy_ssl_trusted_certificate /run/secrets/ca.crt;
      proxy_ssl_name django;
      proxy_set_header Host django;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Request-ID $id_de_peticion;
    }
    # DT-57: el admin de Django solo se alcanza desde el propio host (túnel o `podman exec`); cualquier otra IP recibe 403.
    # Para abrir una IP concreta se añade un `allow` aquí y se deja constancia en el ADR 0008.
    location ^~ /api/admin/ {
      allow 127.0.0.1;
      allow ::1;
      deny all;
      limit_req zone=api burst=10 nodelay;
      set $django https://django:8000;
      proxy_pass $django;
      proxy_ssl_verify on;
      proxy_ssl_trusted_certificate /run/secrets/ca.crt;
      proxy_ssl_name django;
      proxy_set_header Host django;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Request-ID $id_de_peticion;
    }
    location /api/ {
      limit_req zone=api burst=40 nodelay;
      set $django https://django:8000;
      proxy_pass $django;
      proxy_ssl_verify on;
      proxy_ssl_trusted_certificate /run/secrets/ca.crt;
      proxy_ssl_name django;
      proxy_set_header Host django;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Request-ID $id_de_peticion;
    }
    location /ingesta/ {
      limit_req zone=ingesta burst=100 nodelay;
      set $telemetria https://ms-telemetria:8000;
      rewrite ^/ingesta/(.*)$ /v1/ingesta/$1 break;
      proxy_pass $telemetria;
      proxy_ssl_verify on;
      proxy_ssl_trusted_certificate /run/secrets/ca.crt;
      proxy_ssl_name ms-telemetria;
      proxy_set_header Host django;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header X-Request-ID $id_de_peticion;
    }
    # Comprobación de salud del propio proxy (no expone ningún servicio interno).
    location = /salud { default_type text/plain; return 200 "ok\n"; }
    location / { return 404; }
  }
}
