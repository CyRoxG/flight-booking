# Sistema de reservas de vuelos (lab DevOps + monitoreo)

Proyecto de laboratorio: una app web de reservas de vuelos desplegada sobre un servidor Ubuntu en **Docker-in-Docker (DinD)** provisionado con **Terraform**, configurado y desplegado con **Ansible**. Incluye una API en Flask, base de datos MariaDB, frontend con Nginx y un stack de monitoreo con Prometheus + Grafana.

> Contexto: proyecto académico/portafolio de un estudiante de ciberseguridad. No es un sistema de producción.

## Arquitectura

```text
Navegador
  -> Nginx (web, :80)  [sirve frontend + proxy /api/]
      -> API Flask/Gunicorn (:5000, red interna Docker)
          -> MariaDB (db, red interna Docker)

Monitoreo (profile monitoring):
  Prometheus (:9090) <- scrapea api:/metrics, nginx-exporter, db-exporter
  Grafana    (:3000) <- datasource Prometheus (provisionado)
```

- **Terraform** crea la imagen/contenedor DinD (`airline-server`), publica puertos en `127.0.0.1` de la máquina host y genera el inventario de Ansible.
- **Ansible** instala Docker dentro del DinD, copia `app/`, renderiza `/opt/airline/.env` (dentro del contenedor) desde variables de entorno y levanta `docker compose`.
- **Datos**: MariaDB con volumen persistente (`dbdata`). `init.sql` se ejecuta solo en el primer arranque del volumen.

## Tecnologías

- Terraform (providers `kreuzwerker/docker`, `hashicorp/local`)
- Docker / Docker Compose (Docker-in-Docker)
- Ansible
- Python + Flask + Gunicorn + PyMySQL
- MariaDB 11.4
- Nginx
- Prometheus + Grafana + nginx-exporter + mysqld-exporter

## Funcionalidad

- Listar vuelos disponibles (`GET /api/flights`).
- Crear reserva, listar reservas por documento y cancelar reserva (`/api/bookings`).
- Administración de vuelos (CRUD): crear, editar y eliminar vuelos (`POST/PUT/DELETE /api/flights`).
- Validaciones del lado servidor: código de vuelo alfanumérico (1-8), origen/destino IATA de 3 letras, origen distinto de destino, fecha/hora válida, asientos entero >= 0.
- Reglas de integridad: no permite códigos de vuelo duplicados; no permite borrar un vuelo que tenga reservas.
- Métricas Prometheus en `/metrics` (`api_requests_total`, `bookings_total`) y dashboard Grafana provisionado (Reservas de vuelos).
- Frontend responsive (reservas + página de administración de vuelos).

## Origen y aportes

Proyecto base desarrollado durante un curso de DevOps; el CRUD de vuelos y el diseño son aportes propios.

**Base del proyecto (curso):** infraestructura con Terraform/Ansible/DinD, app base de reservas (listar vuelos, reservar, consultar/cancelar por documento), API Flask + MariaDB + Nginx, y monitoreo con Prometheus/Grafana/exporters.

**Aportes propios:**
- Página de administración de vuelos (`admindb.html` + `admin.js`) con CRUD completo consumiendo la API.
- Endpoints de administración en la API (`POST/PUT/DELETE /api/flights`) con consultas parametrizadas y validaciones.
- Controles de integridad: rechazo de código duplicado y bloqueo de borrado de vuelos con reservas (mensaje claro).
- Ajustes de frontend/UX (navegación entre reservas y administración, estilos/panel admin responsive, detalles visuales).

## Estructura

```text
.
├── ansible/
│   ├── ansible.cfg
│   ├── deploy-api.yml
│   ├── inventory.example.ini
│   └── templates/env.j2
├── app/
│   ├── .env.example
│   ├── docker-compose.yml
│   ├── init.sql
│   ├── api/ (Flask API + Dockerfile)
│   ├── web/ (Nginx + frontend)
│   └── monitoring/ (Prometheus + provisioning Grafana)
└── terraform/
    ├── Dockerfile
    ├── main.tf
    └── variables.tf
```

## Cómo desplegar (laboratorio local)

### Requisitos
- Linux con Docker y Terraform instalados.
- Ansible instalado.
- Una llave SSH (la ruta se configura en `terraform/variables.tf`; por defecto `~/.ssh/id_ed25519.pub`).

### 1) Levantar el servidor DinD con Terraform
```bash
cd terraform
terraform init
terraform apply
```
Esto construye/levanta el contenedor `airline-server` y genera `ansible/inventory.ini`.

### 2) Definir las variables de entorno (no las publiques)
El playbook de Ansible genera `/opt/airline/.env` dentro del contenedor a partir de estas variables de entorno (no hace falta copiar `.env.example`; ese archivo queda solo como referencia de las claves esperadas):

```bash
export DB_PASSWORD='valor_propio'
export DB_ROOT_PASSWORD='valor_propio'
export GRAFANA_PASSWORD='valor_propio'
```

### 3) Desplegar la app con Ansible
```bash
cd ansible
ansible-playbook deploy-api.yml -e monitoring=true
```

### 4) Acceder
- App: http://localhost:8080
- Grafana: http://localhost:3000 (usuario `admin`, contraseña la de `GRAFANA_PASSWORD`)
- Prometheus: http://localhost:9090

> Los puertos se publican en `127.0.0.1` por defecto (ver `terraform/variables.tf`).

## Notas operativas

- `init.sql` solo se ejecuta la primera vez que se inicializa el volumen de MariaDB. Si ya existe el volumen, los cambios de datos se hacen por SQL/migraciones, no recreando el volumen.
- Para reiniciar el despliegue de contenedores se usa Ansible/compose; evita borrar volúmenes si quieres conservar datos.
- Tras reiniciar la VM/host, el daemon Docker dentro del contenedor DinD puede requerir levantarse nuevamente (el playbook lo contempla).

## Riesgos de seguridad conocidos (importante)

Este proyecto es un laboratorio y **no endurecido para producción**. Riesgos/mejoras pendientes:

- **La administración de vuelos no tiene autenticación ni autorización**: cualquiera con acceso a la app puede crear/editar/eliminar vuelos. Mejora: auth (sesiones/JWT), roles (admin/usuario), CSRF.
- **Las reservas se consultan/cancelan solo con el número de documento**: con solo el pasaporte o la cédula se pueden ver y cancelar reservas ajenas. Mejora: vincular reservas a una identidad autenticada y no exponer acciones sensibles solo por un dato conocible.
- **Sin HTTPS**: el tráfico va en texto plano. Mejora: TLS (reverse proxy/certificados).
- **Sin rate limiting / protección anti-abuso** en endpoints. Mejora: límites por IP/usuario, WAF/reglas.
- **Secretos por variables de entorno**: correcto para el lab, pero en entornos reales usar un gestor de secretos y rotación.
- **CORS/origen**: no hay política CORS explícita (misma origen vía Nginx en este montaje); revisar si se separan orígenes.
- **Exposición de servicios**: Grafana/Prometheus deben quedar restringidos (red interna/VPN/auth). Aquí se publican en localhost para el lab.
- **Contenedor DinD privilegiado** (`privileged: true` en Terraform): necesario para el lab, pero aumenta superficie de riesgo; no usar así en producción.
- **SSH del lab**: el playbook deshabilita verificación de host key para comodidad local (`host_key_checking=False`); no recomendado fuera de laboratorio.
- **Cabeceras de seguridad**: faltan endurecimientos (CSP, HSTS, X-Content-Type-Options, etc.) en Nginx.
- **Validación/registro**: hay validación básica; faltan auditoría de acciones admin y políticas de contraseñas/cuentas para un entorno real.
- **Dependencias**: fijar/actualizar imágenes y dependencias periódicamente y escanear vulnerabilidades.

## Mejoras futuras

- Autenticación y control de acceso por rol para administración.
- Vincular reservas a usuarios autenticados (evitar exposición por documento).
- Pruebas automatizadas (API/validaciones) y CI.
- Migraciones de base de datos versionadas.
- HTTPS + cabeceras de seguridad.
- Observabilidad adicional (logs estructurados/alertas).

## Aviso

Repositorio de portafolio académico. No incluye credenciales reales, llaves, datos personales ni estado de Terraform. Usa `.env.example` como referencia de las variables requeridas.
