"""Ventana Configuración → Persistencia y conexión a MySQL.

Se elige dónde viven los datos (archivos CSV o base de datos MySQL), se prueba la
conexión y se aplica el cambio sin cerrar la aplicación. Lo elegido queda en
config/database.json.
"""

import tkinter as tk
from dataclasses import replace
from tkinter import ttk

from botilleria.controladores.controlador import Controlador
from botilleria.modelo.errores import PersistenciaError
from botilleria.persistencia.conexion_mysql import (
    MENSAJE_SIN_LIBRERIA,
    ConexionMySQL,
    ConfiguracionMySQL,
)
from botilleria.rutas import DATABASE_JSON
from botilleria.vista.comun import PAPEL, ROJO, VERDE_TEXTO

CSV = "csv"
MYSQL = "mysql"


class DialogoMySQL(tk.Toplevel):
    def __init__(self, master: tk.Misc, controlador: Controlador, al_cambiar_origen):
        super().__init__(master)
        self.controlador = controlador
        self._al_cambiar_origen = al_cambiar_origen
        self.title("Persistencia")
        self.configure(background=PAPEL)
        self.resizable(False, False)
        self.transient(master)

        self._aviso_carga = ""
        self._base = ConfiguracionMySQL()
        self.destino = tk.StringVar()
        self.host = tk.StringVar()
        self.puerto = tk.StringVar()
        self.usuario = tk.StringVar()
        self.clave = tk.StringVar()
        self.base_datos = tk.StringVar()

        marco = ttk.Frame(self, padding=20)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text="Persistencia", style="Titulo.TLabel").pack(anchor="w")
        self.origen = ttk.Label(marco, wraplength=480, style="Rotulo.TLabel")
        self.origen.pack(anchor="w", pady=(0, 12))

        persistencia = ttk.LabelFrame(marco, text="PERSISTENCIA", padding=12)
        persistencia.pack(fill="x")
        self.radio_csv = ttk.Radiobutton(
            persistencia,
            text="Archivos CSV (carpeta data/)",
            variable=self.destino,
            value=CSV,
            command=self._al_elegir,
        )
        self.radio_csv.pack(anchor="w", pady=2)
        self.radio_mysql = ttk.Radiobutton(
            persistencia,
            text="Base de datos MySQL",
            variable=self.destino,
            value=MYSQL,
            command=self._al_elegir,
        )
        self.radio_mysql.pack(anchor="w", pady=2)

        conexion = ttk.LabelFrame(marco, text="CONEXIÓN MYSQL", padding=12)
        conexion.pack(fill="x", pady=(12, 0))
        self._entradas: list[ttk.Entry] = []
        for fila, (rotulo, variable, mascara) in enumerate(
            (
                ("Servidor", self.host, ""),
                ("Puerto", self.puerto, ""),
                ("Usuario", self.usuario, ""),
                ("Contraseña", self.clave, "•"),
                ("Base de datos", self.base_datos, ""),
            )
        ):
            ttk.Label(conexion, text=rotulo.upper(), style="Rotulo.TLabel").grid(
                row=fila, column=0, sticky="w", pady=4, padx=(0, 14)
            )
            entrada = ttk.Entry(conexion, textvariable=variable, width=36, show=mascara)
            entrada.grid(row=fila, column=1, sticky="ew", pady=4)
            self._entradas.append(entrada)
        conexion.columnconfigure(1, weight=1)

        self.estado = tk.Label(
            marco, text="", background=PAPEL, foreground=VERDE_TEXTO, wraplength=480, justify="left", anchor="w"
        )
        self.estado.pack(fill="x", pady=(12, 0))

        botones = ttk.Frame(marco)
        botones.pack(fill="x", pady=(12, 0))
        self.boton_probar = ttk.Button(botones, text="Probar conexión", command=self.probar)
        self.boton_probar.pack(side="left")
        self.boton_aplicar = ttk.Button(
            botones, text="Guardar y aplicar", style="Primario.TButton", command=self.aplicar
        )
        self.boton_aplicar.pack(side="left", padx=8)
        self.boton_deshacer = ttk.Button(botones, text="Deshacer cambios", command=self.deshacer)
        self.boton_deshacer.pack(side="left")
        ttk.Button(botones, text="Cerrar", command=self.destroy).pack(side="right")

        ttk.Label(
            marco,
            text=(
                "Las tablas se crean con database/botilleria-database.sql. La contraseña queda en "
                f"texto plano en config/{DATABASE_JSON.name}."
            ),
            wraplength=480,
        ).pack(anchor="w", pady=(14, 0))

        self._cargar_formulario()
        self.bind("<Escape>", lambda _evento: self.destroy())
        self._centrar(master)
        try:
            self.grab_set()  # ventana modal; en algunos sistemas no se puede hasta que sea visible
        except tk.TclError:
            pass
        self.focus_set()

    # --- formulario ---

    def _centrar(self, master: tk.Misc) -> None:
        self.update_idletasks()
        x = master.winfo_rootx() + max(0, (master.winfo_width() - self.winfo_reqwidth()) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - self.winfo_reqheight()) // 4)
        self.geometry(f"+{x}+{y}")

    def _cargar_formulario(self) -> None:
        """Deja el formulario como está guardado en database.json y como funciona la aplicación ahora."""
        self._aviso_carga = ""
        try:
            self._base = ConfiguracionMySQL.cargar()
        except PersistenciaError as error:
            self._base = ConfiguracionMySQL()
            self._aviso_carga = str(error)
        self.host.set(self._base.host)
        self.puerto.set(str(self._base.port))
        self.usuario.set(self._base.user)
        self.clave.set(self._base.password)
        self.base_datos.set(self._base.database)
        self.destino.set(MYSQL if self.controlador.usa_mysql else CSV)
        self._actualizar_origen()
        self._al_elegir()
        if self._aviso_carga:
            self._mostrar(self._aviso_carga, error=True)
        elif not ConexionMySQL.libreria_disponible():
            self._mostrar(MENSAJE_SIN_LIBRERIA, error=True)
        else:
            self._mostrar("")

    def _al_elegir(self) -> None:
        """Los datos de conexión solo se pueden editar si se eligió MySQL."""
        usa_mysql = self.destino.get() == MYSQL
        for entrada in self._entradas:
            entrada.configure(state="normal" if usa_mysql else "disabled")
        puede_probar = usa_mysql and ConexionMySQL.libreria_disponible()
        self.boton_probar.configure(state="normal" if puede_probar else "disabled")

    def _actualizar_origen(self) -> None:
        self.origen.configure(text=f"ORIGEN ACTUAL: {self.controlador.origen.upper()}")

    def _mostrar(self, texto: str, error: bool = False) -> None:
        self.estado.configure(text=texto, foreground=ROJO if error else VERDE_TEXTO)

    def _leer(self) -> ConfiguracionMySQL:
        """Arma la configuración con lo escrito en la ventana; falla con un mensaje claro."""
        texto_puerto = self.puerto.get().strip()
        if not texto_puerto.isdigit():
            raise PersistenciaError("El puerto debe ser un número (MySQL usa 3306)")
        return ConfiguracionMySQL(
            host=self.host.get(),
            port=int(texto_puerto),
            user=self.usuario.get(),
            password=self.clave.get(),
            database=self.base_datos.get(),
            charset=self._base.charset,
            collation=self._base.collation,
            conectar_al_iniciar=self.destino.get() == MYSQL,
        ).validar()

    def _intentar(self, accion):
        try:
            return True, accion()
        except PersistenciaError as error:
            self._mostrar(str(error), error=True)
            return False, None

    # --- botones ---

    def probar(self) -> None:
        self._mostrar("Probando la conexión…")
        self.update_idletasks()
        ok, mensaje = self._intentar(lambda: self.controlador.probar_mysql(self._leer()))
        if ok:
            self._mostrar(mensaje)

    def aplicar(self) -> None:
        """Pasa a la persistencia elegida y deja la elección guardada en database.json."""

        def accion() -> str:
            if self.destino.get() == MYSQL:
                configuracion = self._leer()
                self.controlador.conectar_mysql(configuracion)
                configuracion.guardar()
                self._base = configuracion
                return f"Aplicado: la aplicación usa MySQL ({configuracion.descripcion})."
            self.controlador.usar_csv()
            self._leer_para_csv().guardar()
            return "Aplicado: la aplicación usa los archivos CSV."

        self._mostrar("Aplicando…")
        self.update_idletasks()
        ok, mensaje = self._intentar(accion)
        if not ok:
            return
        self._al_cambiar_origen()
        self._actualizar_origen()
        self._mostrar(mensaje)

    def _leer_para_csv(self) -> ConfiguracionMySQL:
        """Con CSV no se valida el formulario: se conservan los datos de conexión ya guardados."""
        configuracion = replace(self._base, conectar_al_iniciar=False)
        self._base = configuracion
        return configuracion

    def deshacer(self) -> None:
        self._cargar_formulario()
        if not self._aviso_carga and ConexionMySQL.libreria_disponible():
            self._mostrar("Se restauraron los valores guardados.")
