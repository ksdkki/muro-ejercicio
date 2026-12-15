
from datetime import datetime

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from db import conectar, crear_tablas


app = FastAPI(title="Muro de mensajes")
templates = Jinja2Templates(directory="templates")


def fecha(texto):
    """Convierte una fecha al formato DD/MM/AAAA HH:MM."""
    return datetime.fromisoformat(texto).strftime("%d/%m/%Y %H:%M")


templates.env.filters["fecha"] = fecha


ORDENES = {
    "nuevos": "m.id DESC",
    "antiguos": "m.id ASC",
    "gustan": "m.megusta - m.nomegusta DESC, m.id DESC"
}


class MensajeNuevo(BaseModel):
    autor: str = Field(min_length=2, max_length=30)
    texto: str = Field(min_length=1, max_length=280)


def leer_mensaje(con, mensaje_id):
    mensaje = con.execute(
        "SELECT * FROM mensajes WHERE id = ?",
        (mensaje_id,)
    ).fetchone()

    if mensaje is None:
        raise HTTPException(status_code=404, detail="Mensaje no encontrado")

    return mensaje


def construir_muro(q="", orden="nuevos"):
    q = q.strip()
    orden_sql = ORDENES.get(orden, ORDENES["nuevos"])

    with conectar() as con:
        sql = """
            SELECT m.*, COUNT(c.id) AS n_comentarios
            FROM mensajes m
            LEFT JOIN comentarios c ON c.mensaje_id = m.id
        """

        parametros = []

        if q:
            sql += " WHERE m.autor LIKE ? OR m.texto LIKE ?"
            parametros = [f"%{q}%", f"%{q}%"]

        sql += f"""
            GROUP BY m.id
            ORDER BY {orden_sql}
        """

        filas = con.execute(sql, parametros).fetchall()

        mensajes = []

        for fila in filas:
            original = fila

            if fila["retuit_de"] is not None:
                original = con.execute(
                    "SELECT * FROM mensajes WHERE id = ?",
                    (fila["retuit_de"],)
                ).fetchone()

                if original is None:
                    continue

                item = {
                    "id": fila["id"],
                    "es_retuit": True,
                    "retuiteado_por": fila["autor"],
                    "fecha_retuit": fila["creado"],
                    "original": original,
                    "n_comentarios": con.execute(
                        "SELECT COUNT(*) FROM comentarios WHERE mensaje_id = ?",
                        (original["id"],)
                    ).fetchone()[0]
                }
            else:
                item = {
                    "id": fila["id"],
                    "es_retuit": False,
                    "retuiteado_por": None,
                    "fecha_retuit": None,
                    "original": original,
                    "n_comentarios": fila["n_comentarios"]
                }

            mensajes.append(item)

    return mensajes


@app.on_event("startup")
def iniciar():
    crear_tablas()


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request, q: str = "", orden: str = "nuevos"):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "mensajes": construir_muro(q, orden),
            "error": None,
            "busqueda": q.strip(),
            "orden": orden
        }
    )


@app.post("/", response_class=HTMLResponse)
def publicar(
    request: Request,
    autor: str = Form(""),
    texto: str = Form("")
):
    autor = autor.strip()
    texto = texto.strip()

    if len(autor) < 2 or len(autor) > 30:
        error = "El autor debe tener entre 2 y 30 caracteres."
    elif len(texto) < 1 or len(texto) > 280:
        error = "El mensaje debe tener entre 1 y 280 caracteres."
    else:
        with conectar() as con:
            con.execute(
                "INSERT INTO mensajes (autor, texto) VALUES (?, ?)",
                (autor, texto)
            )

        return RedirectResponse("/", status_code=303)

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "mensajes": construir_muro(),
            "error": error,
            "autor": autor,
            "texto": texto,
            "busqueda": "",
            "orden": "nuevos"
        }
    )


@app.get("/mensajes/{mensaje_id}", response_class=HTMLResponse)
def detalle(request: Request, mensaje_id: int):
    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

        if mensaje["retuit_de"] is not None:
            return RedirectResponse(
                f"/mensajes/{mensaje['retuit_de']}",
                status_code=303
            )

        comentarios = con.execute(
            """
            SELECT * FROM comentarios
            WHERE mensaje_id = ?
            ORDER BY id
            """,
            (mensaje_id,)
        ).fetchall()

    return templates.TemplateResponse(
        request,
        "mensaje.html",
        {
            "mensaje": mensaje,
            "comentarios": comentarios
        }
    )


@app.post("/mensajes/{mensaje_id}/comentarios")
def comentar(
    mensaje_id: int,
    autor: str = Form(""),
    texto: str = Form("")
):
    autor = autor.strip()
    texto = texto.strip()

    with conectar() as con:
        leer_mensaje(con, mensaje_id)

        if autor and texto and len(autor) <= 30 and len(texto) <= 280:
            con.execute(
                """
                INSERT INTO comentarios (mensaje_id, autor, texto)
                VALUES (?, ?, ?)
                """,
                (mensaje_id, autor, texto)
            )

    return RedirectResponse(
        f"/mensajes/{mensaje_id}",
        status_code=303
    )


@app.post("/mensajes/{mensaje_id}/me-gusta")
def me_gusta(mensaje_id: int):
    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

        if mensaje["retuit_de"] is not None:
            mensaje_id = mensaje["retuit_de"]

        con.execute(
            "UPDATE mensajes SET megusta = megusta + 1 WHERE id = ?",
            (mensaje_id,)
        )

    return RedirectResponse("/", status_code=303)


@app.post("/mensajes/{mensaje_id}/no-me-gusta")
def no_me_gusta(mensaje_id: int):
    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

        if mensaje["retuit_de"] is not None:
            mensaje_id = mensaje["retuit_de"]

        con.execute(
            "UPDATE mensajes SET nomegusta = nomegusta + 1 WHERE id = ?",
            (mensaje_id,)
        )

    return RedirectResponse("/", status_code=303)


@app.post("/mensajes/{mensaje_id}/retuit")
def retuit(mensaje_id: int, autor: str = Form("")):
    autor = autor.strip()

    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

        if mensaje["retuit_de"] is not None:
            mensaje_id = mensaje["retuit_de"]
            leer_mensaje(con, mensaje_id)

        if autor and len(autor) <= 30:
            con.execute(
                "UPDATE mensajes SET retuits = retuits + 1 WHERE id = ?",
                (mensaje_id,)
            )

            con.execute(
                """
                INSERT INTO mensajes (autor, texto, retuit_de)
                VALUES (?, '', ?)
                """,
                (autor, mensaje_id)
            )

    return RedirectResponse("/", status_code=303)


@app.post("/mensajes/{mensaje_id}/borrar")
def borrar(mensaje_id: int):
    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

        if mensaje["retuit_de"] is not None:
            con.execute(
                "DELETE FROM mensajes WHERE id = ?",
                (mensaje_id,)
            )

            con.execute(
                """
                UPDATE mensajes
                SET retuits = CASE
                    WHEN retuits > 0 THEN retuits - 1
                    ELSE 0
                END
                WHERE id = ?
                """,
                (mensaje["retuit_de"],)
            )
        else:
            con.execute(
                "DELETE FROM mensajes WHERE id = ?",
                (mensaje_id,)
            )

    return RedirectResponse("/", status_code=303)


@app.get("/api/mensajes")
def api_mensajes():
    with conectar() as con:
        mensajes = con.execute(
            "SELECT * FROM mensajes ORDER BY id DESC"
        ).fetchall()

    return [dict(m) for m in mensajes]


@app.get("/api/mensajes/{mensaje_id}")
def api_mensaje(mensaje_id: int):
    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

    return dict(mensaje)


@app.post("/api/mensajes")
def api_publicar(mensaje: MensajeNuevo):
    with conectar() as con:
        cursor = con.execute(
            "INSERT INTO mensajes (autor, texto) VALUES (?, ?)",
            (mensaje.autor, mensaje.texto)
        )

        mensaje_id = cursor.lastrowid

    return {"id": mensaje_id, "mensaje": "Mensaje creado"}
