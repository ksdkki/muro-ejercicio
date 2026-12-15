
# Muro de mensajes

## Ampliación prevista

Ampliaré el muro añadiendo un buscador de mensajes que permita buscar publicaciones por autor o por contenido.

## Cómo lo voy a implementar

- Crear una ruta GET `/buscar` en `main.py`.
- Utilizar SQLite y una consulta SQL con LIKE.
- Añadir un formulario de búsqueda en `templates/index.html`.
- Mostrar los mensajes que coincidan con la búsqueda.
