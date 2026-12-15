
from datetime import datetime

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from db import conectar, crear_tablas


app = FastAPI(title="Muro de mensajes")
templates = Jinja2Templates(directory="templates")


# Filtro personalizado para mostrar las fechas
def fecha(texto):
    """Convierte una fecha al formato DD/MM/AAAA HH:MM."""
    return datetime.fromisoformat(texto).strftime("%d/%m/%Y %H:%M")


templates.env.filters["fecha"] = fecha


# Órdenes permitidos para ordenar los mensajes
ORDENES = {
    "nuevos": "id DESC",
    "antiguos": "id ASC",
    "gustan": "megusta - nomegusta DESC, id DESC"
}


class MensajeNuevo(BaseModel):
    autor: str = Field(min_length=2, max_length=30)
    texto: str = Field(min_length=1, max_length=280)


def leer_mensaje(con, mensaje_id):
    fila = con.execute(
        "SELECT * FROM mensajes WHERE id = ?",
        (mensaje_id,)
    ).fetchone()

    if fila is None:
        raise HTTPException(
            status_code=404,
            detail="No existe ese mensaje"
        )

    return fila


def construir_muro(q="", orden="nuevos"):
    busqueda = q.strip()

    if orden not in ORDENES:
        orden = "nuevos"

    consulta = "SELECT * FROM mensajes"
    parametros = []

    if busqueda:
        consulta += " WHERE autor LIKE ? OR texto LIKE ?"
        parametros.extend([
            f"%{busqueda}%",
            f"%{busqueda}%"
        ])

    consulta += f" ORDER BY {ORDENES[orden]}"

    with conectar() as con:
        mensajes = con.execute(
            consulta,
            parametros
        ).fetchall()

        por_id = {
            m["id"]: dict(m)
            for m in mensajes
        }

        muro = []

        for m in mensajes:
            mensaje = dict(m)
            retuit_de = mensaje["retuit_de"]

            if retuit_de is not None:
                original = por_id.get(retuit_de)

                if original is None:
                    fila_original = con.execute(
                        "SELECT * FROM mensajes WHERE id = ?",
                        (retuit_de,)
                    ).fetchone()

                    if fila_original is None:
                        continue

                    original = dict(fila_original)

                muro.append({
                    "id": mensaje["id"],
                    "es_retuit": True,
                    "retuiteado_por": mensaje["autor"],
                    "fecha_retuit": mensaje["creado"],
                    "original": original
                })
            else:
                muro.append({
                    "id": mensaje["id"],
                    "es_retuit": False,
                    "retuiteado_por": None,
                    "fecha_retuit": None,
                    "original": mensaje
                })

        return muro


@app.on_event("startup")
def iniciar():
    crear_tablas()


@app.get("/", response_class=HTMLResponse)
def inicio(
    request: Request,
    q: str = "",
    orden: str = "nuevos"
):
    if orden not in ORDENES:
        orden = "nuevos"

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "mensajes": construir_muro(q, orden),
            "error": None,
            "busqueda": q.strip(),
            "orden": orden
        }
    )


@app.post("/")
def publicar_mensaje(
    request: Request,
    autor: str = Form(""),
    texto: str = Form("")
):
    autor = autor.strip()
    texto = texto.strip()

    if not 2 <= len(autor) <= 30 or not 1 <= len(texto) <= 280:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "mensajes": construir_muro(),
                "error": "Comprueba el nombre (2-30 caracteres) y el mensaje (1-280 caracteres).",
                "autor": autor,
                "texto": texto,
                "busqueda": "",
                "orden": "nuevos"
            },
            status_code=400
        )

    with conectar() as con:
        con.execute(
            "INSERT INTO mensajes (autor, texto) VALUES (?, ?)",
            (autor, texto)
        )

    return RedirectResponse("/", status_code=303)


@app.get("/mensajes/{mensaje_id}", response_class=HTMLResponse)
def ver_mensaje(request: Request, mensaje_id: int):
    with conectar() as con:
        mensaje = dict(leer_mensaje(con, mensaje_id))

    if mensaje["retuit_de"] is not None:
        return RedirectResponse(
            url=f"/mensajes/{mensaje['retuit_de']}",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="mensaje.html",
        context={"mensaje": mensaje}
    )


@app.post("/mensajes/{mensaje_id}/me-gusta")
def me_gusta(mensaje_id: int):
    with conectar() as con:
        cur = con.execute(
            "UPDATE mensajes SET megusta = megusta + 1 WHERE id = ?",
            (mensaje_id,)
        )

    if cur.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="No existe ese mensaje"
        )

    return RedirectResponse("/", status_code=303)


@app.post("/mensajes/{mensaje_id}/no-me-gusta")
def no_me_gusta(mensaje_id: int):
    with conectar() as con:
        cur = con.execute(
            "UPDATE mensajes SET nomegusta = nomegusta + 1 WHERE id = ?",
            (mensaje_id,)
        )

    if cur.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="No existe ese mensaje"
        )

    return RedirectResponse("/", status_code=303)


@app.post("/mensajes/{mensaje_id}/retuit")
def dar_retuit(mensaje_id: int, nombre: str = Form("")):
    quien = nombre.strip()

    if not quien:
        quien = "Alguien"

    if len(quien) > 30:
        raise HTTPException(
            status_code=400,
            detail="El nombre no puede superar los 30 caracteres"
        )

    with conectar() as con:
        mensaje = leer_mensaje(con, mensaje_id)

        original_id = mensaje["retuit_de"] or mensaje["id"]
        original = leer_mensaje(con, original_id)

        con.execute(
            "UPDATE mensajes SET retuits = retuits + 1 WHERE id = ?",
            (original_id,)
        )

        con.execute(
            "INSERT INTO mensajes (autor, texto, retuit_de) VALUES (?, ?, ?)",
            (quien, original["texto"], original_id)
        )

    return RedirectResponse("/", status_code=303)


@app.post("/mensajes/{mensaje_id}/borrar")
def borrar(mensaje_id: int):
    with conectar() as con:
        cur = con.execute(
            "DELETE FROM mensajes WHERE id = ?",
            (mensaje_id,)
        )

    if cur.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="No existe ese mensaje"
        )

    return RedirectResponse("/", status_code=303)


@app.get("/api/mensajes")
def listar_mensajes():
    with conectar() as con:
        filas = con.execute(
            "SELECT * FROM mensajes ORDER BY id"
        ).fetchall()

    return [dict(f) for f in filas]


@app.get("/api/mensajes/{mensaje_id}")
def obtener_mensaje(mensaje_id: int):
    with conectar() as con:
        return dict(leer_mensaje(con, mensaje_id))


@app.post("/api/mensajes", status_code=201)
def crear_mensaje(nuevo: MensajeNuevo):
    autor = nuevo.autor.strip()
    texto = nuevo.texto.strip()

    if not 2 <= len(autor) <= 30 or not 1 <= len(texto) <= 280:
        raise HTTPException(
            status_code=422,
            detail="El nombre o el contenido no son válidos"
        )

    with conectar() as con:
        cur = con.execute(
            "INSERT INTO mensajes (autor, texto) VALUES (?, ?)",
            (autor, texto)
        )

        return dict(leer_mensaje(con, cur.lastrowid))
