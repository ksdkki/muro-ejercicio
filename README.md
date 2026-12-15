
# Muro de mensajes

## Qué hace el proyecto

Es un muro de mensajes desarrollado con Python y FastAPI. Permite publicar mensajes, consultar publicaciones, dar me gusta, indicar que no te gusta, hacer retuits y borrar mensajes.

Los datos se guardan en una base de datos SQLite.

## Cómo arrancar el proyecto

1. Abrir una terminal en la carpeta del proyecto.
2. Activar el entorno virtual:

   .\venv\Scripts\Activate.ps1

3. Iniciar el servidor:

   uvicorn main:app --reload

4. Abrir en el navegador:

   http://127.0.0.1:8000

La documentación de la API está disponible en:

http://127.0.0.1:8000/docs

## Ampliación realizada

Se ha añadido un buscador de mensajes que permite buscar publicaciones por autor o por contenido.

Para ello:
- Se ha creado la ruta GET `/buscar` en `main.py`.
- Se utiliza SQLite mediante una consulta SQL con `LIKE`.
- Se ha añadido un formulario de búsqueda en `templates/index.html`.
- Se muestran los mensajes que coinciden con la búsqueda.
- Se puede volver a la página principal para consultar todos los mensajes.

## Quién puede borrar mensajes

Cualquier persona que tenga acceso al muro puede borrar publicaciones mediante el botón «Borrar». Actualmente no existe un sistema de usuarios ni permisos.
