
import sqlite3

ARCHIVO = "muro.db"


def conectar():
    con = sqlite3.connect(ARCHIVO)
    con.row_factory = sqlite3.Row
    return con


def crear_tablas():
    with conectar() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS mensajes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                autor TEXT NOT NULL,
                texto TEXT NOT NULL,
                megusta INTEGER NOT NULL DEFAULT 0,
                nomegusta INTEGER NOT NULL DEFAULT 0,
                retuits INTEGER NOT NULL DEFAULT 0,
                retuit_de INTEGER DEFAULT NULL,
                creado TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (retuit_de) REFERENCES mensajes(id)
            )
        """)

        hay = con.execute(
            "SELECT COUNT(*) FROM mensajes"
        ).fetchone()[0]

        if hay == 0:
            con.executemany(
                "INSERT INTO mensajes (autor, texto) VALUES (?, ?)",
                [
                    ("Ane", "Bienvenidos al muro de 2.º DAM"),
                    ("Iker", "¿Alguien ha conseguido arrancar uvicorn?")
                ]
            )
