# Muro de mensajes

## De qué trata

Este proyecto consiste en un muro donde se pueden publicar mensajes y ver los que han escrito otras personas.

Está hecho con Python y FastAPI y utiliza SQLite para guardar los datos.

Se pueden hacer varias cosas, como dar me gusta, no me gusta, compartir mensajes, buscar publicaciones y dejar comentarios.

## Cómo ponerlo en marcha

Primero hay que abrir una terminal dentro de la carpeta del proyecto.

Activamos el entorno virtual:

```powershell
.\venv\Scripts\Activate.ps1
```

Después arrancamos el servidor:

```powershell
uvicorn main:app --reload
```

Para entrar al muro hay que abrir esta dirección:

http://127.0.0.1:8000

Y para ver la documentación de la API:

http://127.0.0.1:8000/docs

## Base de datos

El proyecto tiene dos tablas en SQLite.

**mensajes:** guarda los mensajes que se publican. Tiene el id, autor, texto, me gusta, no me gusta, retuits, el mensaje original si es un retuit y la fecha.

**comentarios:** guarda los comentarios. Tiene el id, el id del mensaje al que pertenece, el autor, el texto y la fecha.

Un mensaje puede tener varios comentarios. Si se elimina un mensaje, también se borran sus comentarios.

## Cambios que he añadido

He ido añadiendo algunas mejoras al muro:

- Un buscador para encontrar mensajes por autor o por texto.
- Opciones para ordenar los mensajes por fecha o popularidad.
- Mostrar las fechas de una forma más clara.
- Poder comentar las publicaciones y ver cuántos comentarios tienen.
- Un contador de comentarios en cada mensaje.
- Un cambio de diseño para que la página se vea mejor, con nuevos colores, botones y tarjetas para los mensajes.

## Borrar mensajes

Actualmente cualquier persona que entre al muro puede borrar mensajes. No hay usuarios registrados ni permisos para limitar esta opción.