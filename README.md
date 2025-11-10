# GS500 Maintenance Tracker

Esta aplicación web te ayuda a llevar el control de las revisiones y mantenimientos de tu motocicleta **Suzuki GS500** (o cualquier moto que quieras añadir). El sistema registra lecturas del cuentakilómetros, servicios realizados y calcula automáticamente las próximas tareas de mantenimiento según los intervalos de kilómetros y meses definidos en el manual de servicio.

## Características principales

- **Gestión de moto**: almacena los datos de tu motocicleta (nombre, alias, año, odómetro, foto opcional).
- **Ítems de mantenimiento**: define para cada componente (aceite y filtro, cadena, bujías, etc.) sus intervalos de mantenimiento (km y/o meses) y el tipo de acción (Apretar, Inspeccionar o Reemplazar).
- **Lecturas de odómetro**: registra rápidamente kilometrajes y fechas; el sistema actualiza el odómetro de la moto y recalcula avisos.
- **Servicios**: vincula una o más tareas de mantenimiento a un servicio realizado, registrando km, fecha, coste, taller y notas.
- **Alertas**: aplica la regla "lo que ocurra primero" para determinar si un ítem está **OK**, **Próximo** o **Vencido** según el kilometraje actual y el tiempo transcurrido desde el último servicio.
- **Dashboard**: visualiza KPI (tareas próximas, vencidas, servicios realizados, lecturas), lista de alertas y gráfico de kilómetros desde el último servicio.
- **PWA**: aplicación instalable, con modo oscuro y soporte básico offline gracias al *service worker*.

## Estructura del proyecto

```
gs500-app/
├── backend/
│   ├── app/
│   │   ├── db.py              # Conexión y utilidades SQLite
│   │   ├── main.py            # Crea la instancia FastAPI y configura CORS
│   │   ├── models.py          # Esquemas Pydantic y funciones auxiliares
│   │   ├── routes.py          # Endpoints REST y lógica de negocio
│   │   └── seed.py            # Script para cargar plantilla GS500
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── manifest.json
│   ├── service-worker.js
│   └── icons/
│       ├── icon-192.png
│       └── icon-512.png
└── README.md
```

## Cómo ejecutar la aplicación

### Requisitos

- Python 3.11
- Node.js (opcional, si deseas reemplazar el frontend por React; esta versión usa JavaScript puro para ser auto‑contenido)
- Docker y Docker Compose (opcional para despliegue)

### Backend

1. Accede al directorio `gs500-app/backend`:

   ```bash
   cd gs500-app/backend
   ```

2. Crea un entorno virtual (opcional) e instala dependencias:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Ejecuta el servidor:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   El API estará disponible en `http://localhost:8000/api`.

4. Opcional: carga la plantilla GS500 (ítems predefinidos y moto con odómetro inicial de 54 000 km):

   ```bash
   python -m app.seed
   ```

### Frontend

Los archivos estáticos se sirven desde el directorio `gs500-app/frontend`. Puedes abrir `index.html` directamente en tu navegador o configurarlo como recurso estático en cualquier servidor HTTP. Por ejemplo, con Python:

```bash
cd gs500-app/frontend
python -m http.server 9000
```

Abre `http://localhost:9000/index.html` y la aplicación consumirá el API del backend (`http://localhost:8000/api`).

### Con Docker

El backend incluye un `Dockerfile` para construir una imagen del API. Puedes crear tu propio `docker-compose.yml` para levantar backend y un servidor estático para el frontend. Un ejemplo simple:

```yaml
version: '3.8'
services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend/app/data.db:/app/app/data.db
  frontend:
    image: nginx:alpine
    volumes:
      - ./frontend:/usr/share/nginx/html:ro
    ports:
      - "8080:80"
```

Arranca con:

```bash
docker-compose up --build
```

Después visita `http://localhost:8080` para acceder a la aplicación.

## Personalización y extensiones

El diseño de la base de datos y la lógica de alertas están pensados para ser extensibles. Puedes añadir nuevos tipos de ítems, ajustar sus intervalos de mantenimiento desde la interfaz o mediante llamadas al API, y ampliar el frontend con gráficos adicionales usando bibliotecas como Chart.js o Recharts.

Asimismo, puedes sustituir el frontend por un proyecto React + Vite si prefieres un stack moderno. Sólo asegúrate de llamar al API en las mismas rutas (`/api/...`) o configurar adecuadamente CORS.

## Nota sobre dependencias

Este proyecto ha sido construido deliberadamente sin depender de paquetes externos para el acceso a base de datos (se usa `sqlite3` de la biblioteca estándar) ni para el frontend (JavaScript y canvas nativos). Esto facilita la ejecución en entornos sin acceso a Internet. Sin embargo, se recomienda instalar las dependencias listadas en `backend/requirements.txt` para asegurar compatibilidad con FastAPI y su tipado.