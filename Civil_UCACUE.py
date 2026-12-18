"""Laboratorio de Ingeniería Civil. Instala requirements.txt y pulsa Run en PyCharm."""
import sys
import subprocess
from pathlib import Path
from io import BytesIO, StringIO

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

# Permite iniciar la página directamente con el botón verde de PyCharm.
if __name__ == "__main__" and get_script_run_ctx(suppress_warning=True) is None:
    sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run",
                              str(Path(__file__).resolve()), "--browser.gatherUsageStats=false"]))

ROJO = "#AC1837"
AZUL = "#162D49"


def datos(*campos):
    """Cada campo contiene etiqueta, valor inicial y mínimo permitido."""
    columnas = st.columns(len(campos))
    return [col.number_input(nombre, value=float(valor), min_value=float(minimo),
                             format="%.3f", step=0.1)
            for col, (nombre, valor, minimo) in zip(columnas, campos)]


def resultados(*pares):
    for col, (nombre, valor) in zip(st.columns(len(pares)), pares):
        with col.container(border=True):
            st.metric(nombre, valor)


def tabla(filas):
    editada = st.data_editor(filas, hide_index=True, width="stretch")
    if any(v is None or (isinstance(v, str) and not v.strip())
           for fila in editada for v in fila.values()):
        st.warning("Completa todas las celdas para continuar.")
        st.stop()
    return editada


def modulo_math():
    import math
    st.info("**math** ofrece funciones matemáticas y trigonométricas. Aquí calcula la longitud y el ángulo de la rampa a partir del desnivel y la distancia horizontal.")
    base, altura = datos(("Proyección horizontal (m)", 8, .001), ("Desnivel (m)", .6, 0))
    resultados(("Longitud", f"{math.hypot(base, altura):.2f} m"),
               ("Pendiente", f"{100*altura/base:.2f} %"),
               ("Inclinación", f"{math.degrees(math.atan2(altura, base)):.2f}°"))
    st.latex(r"L=\sqrt{b^2+h^2}\qquad i=100\,h/b")


def modulo_numpy():
    import numpy as np
    st.info("**NumPy** permite hacer cálculos con conjuntos de números. Aquí multiplica el área media de cada tramo por su longitud y suma los volúmenes de excavación.")
    filas = tabla([{"Abscisa (m)": float(x), "Área de corte (m²)": float(a)}
                   for x, a in [(0, 4), (20, 9), (40, 12), (60, 7), (80, 3)]])
    x, a = np.array([list(f.values()) for f in filas]).T
    dx = np.diff(x)
    if np.any(dx <= 0) or np.any(a < 0):
        st.warning("Usa abscisas crecientes y áreas sin valores negativos.")
        return
    v = dx * (a[1:] + a[:-1]) / 2
    resultados(("Corte total", f"{v.sum():,.2f} m³"), ("Longitud", f"{dx.sum():.2f} m"))
    st.table({"Desde (m)": x[:-1], "Hasta (m)": x[1:], "Volumen (m³)": v.round(2)})


def modulo_pandas():
    import pandas as pd
    st.info("**pandas** organiza y resume datos en tablas. Aquí agrupa las jornadas por cuadrilla y divide los metros cuadrados de muro construidos entre las horas-persona acumuladas.")
    df = pd.DataFrame(tabla([{"Cuadrilla": g, "Horas-persona": h, "Muro (m²)": m}
                             for g,h,m in [("A",24.,16.),("B",30.,18.),("A",21.,15.),("B",24.,17.)]]))
    if (df["Horas-persona"] <= 0).any() or (df["Muro (m²)"] < 0).any():
        st.warning("Ingresa horas positivas y superficies no negativas.")
        return
    resumen = df.groupby("Cuadrilla").sum(numeric_only=True)
    resumen["m² por hora-persona"] = resumen["Muro (m²)"] / resumen["Horas-persona"]
    st.subheader("Rendimiento acumulado")
    st.table(resumen.sort_values("m² por hora-persona", ascending=False).round(3))


def modulo_matplotlib():
    import matplotlib.pyplot as plt
    st.info("**Matplotlib** permite crear gráficos científicos. Aquí traza la curva granulométrica del agregado con la abertura de los tamices en escala logarítmica y el porcentaje que pasa por cada uno.")
    tamices = [.075, .15, .30, .60, 1.18, 2.36, 4.75, 9.5]
    filas = st.data_editor([{"Abertura (mm)": x, "Pasa (%)": float(y)}
                            for x,y in zip(tamices, [2,5,13,31,55,78,95,100])],
                           disabled=["Abertura (mm)"], hide_index=True, width="stretch")
    y = [f["Pasa (%)"] for f in filas]
    if any(v is None or not 0 <= v <= 100 for v in y) or y != sorted(y):
        st.warning("Los porcentajes deben estar entre 0 y 100 y no disminuir al aumentar la abertura.")
        return
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.semilogx(tamices, y, "o-", color=ROJO, lw=2)
    ax.fill_between(tamices, y, color=ROJO, alpha=.08)
    ax.set_xticks(tamices, labels=[str(x) for x in tamices])
    ax.set(xlabel="Abertura del tamiz (mm) · escala logarítmica", ylabel="Pasa (%)", ylim=(0,105))
    ax.grid(alpha=.25)
    st.pyplot(fig)
    plt.close(fig)


def modulo_plotly():
    import plotly.graph_objects as go
    st.info("**Plotly** crea gráficos interactivos. Aquí compara el avance acumulado real con el planificado. Pasa el cursor sobre una semana para consultar ambos porcentajes.")
    filas = tabla([{"Semana": str(i), "Plan (%)": float(p), "Real (%)": float(r)}
                   for i,(p,r) in enumerate(zip([0,7,24,53,78,94,100],[0,5,21,41,69,85,93]), 1)])
    fig = go.Figure()
    for campo, color in [("Plan (%)", AZUL), ("Real (%)", ROJO)]:
        serie = [f[campo] for f in filas]
        if serie != sorted(serie) or not 0 <= serie[0] <= serie[-1] <= 100:
            st.warning("El avance acumulado debe crecer o mantenerse entre 0 y 100 %.")
            return
        fig.add_scatter(x=[f["Semana"] for f in filas], y=serie, name=campo,
                        mode="lines+markers", line=dict(color=color, width=3))
    fig.update_layout(xaxis_title="Semana", yaxis_title="Avance (%)", yaxis_range=[0,105],
                      hovermode="x unified", height=380, margin=dict(t=20,b=25))
    st.plotly_chart(fig, width="stretch")
    st.metric("Diferencia final (real − plan)", f'{serie[-1]-filas[-1]["Plan (%)"]:+.2f} puntos porcentuales')


def modulo_scipy():
    from scipy.optimize import brentq
    st.info("**SciPy** permite resolver ecuaciones numéricamente. Aquí busca la profundidad de agua que produce el caudal indicado según la ecuación de Manning para un canal rectangular con flujo uniforme.")
    q, b = datos(("Caudal (m³/s)", 2, .001), ("Ancho (m)", 2.5, .001))
    n, s = datos(("Rugosidad n", .015, .001), ("Pendiente (%)", .5, .001))
    def residuo(y):
        area = b*y
        radio = area/(b+2*y)
        return area*radio**(2/3)*(s/100)**.5/n - q
    limite = 1.
    while residuo(limite) < 0 and limite < 1e6:
        limite *= 2
    if residuo(limite) < 0:
        st.warning("Revisa las dimensiones y el caudal.")
        return
    y = brentq(residuo, 0, limite)
    resultados(("Tirante normal", f"{y:.3f} m"), ("Velocidad media", f"{q/(b*y):.3f} m/s"))
    st.latex(r"Q=\frac{A}{n}R_h^{2/3}\sqrt{S}")


def modulo_sympy():
    import sympy as sp
    st.info("**SymPy** permite integrar expresiones con variables. Aquí integra la presión del agua sobre una compuerta vertical que comienza en la superficie para obtener el empuje y su punto de aplicación.")
    h, b = datos(("Altura sumergida (m)", 3, .001), ("Ancho (m)", 2, .001))
    z, H, B = sp.symbols("z H B", positive=True)
    presion = sp.Rational(981,100)*z
    fuerza = sp.integrate(presion*B, (z,0,H))
    centro = sp.simplify(sp.integrate(z*presion*B, (z,0,H))/fuerza)
    st.latex(r"F=\int_0^H 9.81zB\,dz="+sp.latex(fuerza)+r"\qquad z_p="+sp.latex(centro))
    resultados(("Empuje", f"{float(fuerza.subs({B:b,H:h})):.2f} kN"),
               ("Profundidad del centro de presión", f"{float(centro.subs(H,h)):.2f} m"))
    st.caption("Agua en reposo con peso específico de 9,81 kN/m³. Profundidad medida desde la superficie.")


def modulo_openpyxl():
    from openpyxl import Workbook, load_workbook
    from openpyxl.utils.exceptions import InvalidFileException
    from zipfile import BadZipFile
    from math import isfinite
    st.info("**openpyxl** permite leer y escribir archivos de Excel. Aquí lee las mediciones de la primera hoja para calcular la lluvia acumulada e identificar el día más lluvioso.")
    st.caption("Fila 1 con encabezados. Columna A con día o fecha y B con lluvia en mm. Se usan hasta 366 días.")
    archivo = st.file_uploader("Cargar mediciones (.xlsx)", type=["xlsx"])
    if archivo is None:
        st.caption("Ejemplo editable de una semana")
        muestra = tabla([{"Día": d, "Lluvia (mm)": float(v)} for d,v in
                         zip(["Lun","Mar","Mié","Jue","Vie","Sáb","Dom"], [3,0,8,24,12,2,0])])
        libro = Workbook()
        hoja = libro.active
        hoja.append(["Día", "Lluvia (mm)"])
        for fila in muestra:
            hoja.append(list(fila.values()))
        archivo = BytesIO()
        libro.save(archivo)
        archivo.seek(0)
    registros = []
    try:
        libro = load_workbook(archivo, read_only=True, data_only=True)
        try:
            for dia, lluvia in libro.worksheets[0].iter_rows(min_row=2, max_row=367, max_col=2, values_only=True):
                if dia is None and lluvia is None:
                    continue
                if dia is None or not isinstance(lluvia,(float,int)) or not isfinite(lluvia) or lluvia < 0:
                    st.warning("Cada día debe tener un valor numérico de lluvia mayor o igual a cero.")
                    return
                registros.append((str(dia).split(" 00:00:00")[0], lluvia))
        finally:
            libro.close()
    except (BadZipFile, InvalidFileException, ValueError, KeyError, IndexError, OSError):
        st.error("No se pudo leer el libro. Revisa el formato de Excel.")
        return
    if registros:
        dia, pico = max(registros, key=lambda r:r[1])
        resultados(("Acumulado", f"{sum(v for _,v in registros):.2f} mm"),
                   ("Máximo diario", f"{pico:.2f} mm"), ("Día del máximo", dia))
    else:
        st.info("No se encontraron mediciones.")


def modulo_sqlite3():
    import sqlite3
    st.info("**sqlite3** permite consultar y actualizar bases de datos con SQL. Aquí registra préstamos y devoluciones de equipos y calcula cuántas unidades quedan disponibles.")
    st.caption("Inventario temporal de práctica. Se conserva mientras dure la sesión.")
    if "equipos" not in st.session_state:
        st.session_state.equipos = [("Nivel óptico",3,1),("Estación total",2,0),("Trípode",5,1)]
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE equipos(nombre TEXT PRIMARY KEY, total INTEGER, prestados INTEGER)")
    db.executemany("INSERT INTO equipos VALUES (?,?,?)", st.session_state.equipos)
    equipo = st.selectbox("Equipo", [r[0] for r in st.session_state.equipos])
    a,b = st.columns(2)
    cambio = 1 if a.button("Prestar una unidad") else 0
    if b.button("Devolver una unidad"):
        cambio = -1
    if cambio:
        cursor = db.execute("""UPDATE equipos SET prestados=prestados+?
                             WHERE nombre=? AND prestados+? BETWEEN 0 AND total""", (cambio,equipo,cambio))
        if not cursor.rowcount:
            st.warning("No hay unidades disponibles para esta operación.")
        st.session_state.equipos = db.execute("SELECT * FROM equipos").fetchall()
    st.table([{"Equipo":n,"Total":t,"Prestados":p,"Disponibles":d} for n,t,p,d in
              db.execute("SELECT *, total-prestados FROM equipos ORDER BY nombre")])
    db.close()


def modulo_fpdf2():
    from fpdf import FPDF
    st.info("**fpdf2** crea documentos PDF desde Python. Aquí convierte los datos de moldeo y ensayo en una etiqueta imprimible para identificar una probeta de hormigón.")
    obra = st.text_input("Proyecto", "Laboratorio de materiales", max_chars=40)
    codigo = st.text_input("Código de muestra", "UC-001", max_chars=25)
    fecha = st.date_input("Fecha de moldeo")
    edad = st.select_slider("Edad de ensayo (días)", [3,7,14,28,56,90], value=28)
    if not obra.strip() or not codigo.strip() or not fecha:
        st.info("Completa los datos de la muestra.")
        return
    pdf = FPDF(unit="mm", format=(140,95), orientation="L")
    pdf.add_page()
    pdf.set_auto_page_break(False)
    pdf.set_fill_color(155,20,47)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Helvetica","B",13)
    pdf.cell(120,13,"  UCACUE   /   MUESTRA DE HORMIGÓN",fill=True)
    pdf.set_text_color(23,44,68)
    pdf.set_font("Helvetica",size=11)
    for i,linea in enumerate([f"Proyecto: {obra}",f"Probeta: {codigo}",
                              f"Moldeo: {fecha:%d/%m/%Y}",f"Ensayo a los {edad} días"]):
        pdf.set_xy(10,27+i*13)
        pdf.cell(120,12,"  "+linea.encode("latin1","replace").decode("latin1"),border=1)
    st.download_button("Descargar etiqueta PDF", bytes(pdf.output()), "Etiqueta.pdf", "application/pdf")


def modulo_ezdxf():
    import ezdxf
    st.info("**ezdxf** permite crear dibujos técnicos en formato DXF. Aquí dibuja en planta las huellas de una escalera recta y la flecha de ascenso para abrir el plano en AutoCAD.")
    ancho, huella = datos(("Ancho (m)", 1.2, .01), ("Huella (m)", .28, .01))
    cantidad = st.slider("Número de huellas", 2, 30, 12)
    largo = cantidad*huella
    doc = ezdxf.new("R2010", units=6)
    plano = doc.modelspace()
    doc.layers.add("HUELLAS", color=4)
    doc.layers.add("ASCENSO", color=1)
    for i in range(cantidad+1):
        plano.add_line((0,i*huella),(ancho,i*huella),dxfattribs={"layer":"HUELLAS"})
    for x in (0,ancho):
        plano.add_line((x,0),(x,largo))
    x, y = ancho/2, largo*.9
    d = min(ancho,largo)*.1
    plano.add_lwpolyline([(x,huella/2),(x,y),(x-d,y-d),(x,y),(x+d,y-d)],
                         dxfattribs={"layer":"ASCENSO"})
    from ezdxf import zoom
    zoom.extents(plano)
    salida = StringIO()
    doc.write(salida)
    resultados(("Desarrollo horizontal", f"{largo:.2f} m"), ("Área en planta", f"{largo*ancho:.2f} m²"))
    st.download_button("Descargar planta DXF", salida.getvalue().encode(), "Escalera.dxf", "application/dxf")


def modulo_shapely():
    from shapely.geometry import LineString, Point
    st.info("**Shapely** permite medir distancias y localizar puntos en geometrías planas. Aquí proyecta la alcantarilla sobre el eje vial para calcular su distancia al eje y la abscisa del punto más cercano.")
    filas = tabla([{"Este (m)":float(x),"Norte (m)":float(y)}
                   for x,y in [(0,0),(30,10),(60,10),(95,35)]])
    x,y = datos(("Este de la alcantarilla (m)",45,-1e8),("Norte de la alcantarilla (m)",18,-1e8))
    eje = LineString([tuple(f.values()) for f in filas])
    if not eje.length:
        st.warning("Se necesitan al menos dos puntos distintos.")
        return
    punto = Point(x,y)
    s = eje.project(punto)
    pie = eje.interpolate(s)
    resultados(("Abscisa desde el inicio", f"{s:.2f} m"), ("Distancia al eje", f"{pie.distance(punto):.2f} m"))
    st.write(f"Punto sobre el eje · E = {pie.x:.2f} m, N = {pie.y:.2f} m")


def modulo_anastruct():
    from anastruct import SystemElements
    st.info("**anaStruct** analiza estructuras planas mediante elementos finitos. Aquí calcula qué barras de una cercha triangular simétrica trabajan a tracción o compresión bajo una carga vertical en la cumbrera.")
    luz,h,p = datos(("Luz (m)",6,.1), ("Altura (m)",4,.1), ("Carga hacia abajo (kN)",8,.01))
    a,b,c = [0,0], [luz/2,h], [luz,0]
    sistema = SystemElements()
    for inicio, fin in [(a,b),(b,c),(a,c)]:
        sistema.add_truss_element(location=[inicio,fin])
    sistema.add_support_hinged(node_id=1)
    sistema.add_support_roll(node_id=3, direction="x")
    sistema.point_load(node_id=2, Fy=-p)
    sistema.solve()
    filas = []
    for barra, r in zip(["AB · izquierda","BC · derecha","AC · base"], sistema.get_element_results()):
        n = float(r["Nmax"])
        filas.append({"Barra":barra,"Axial (kN)": f"{n:+.3f}", "Estado":"Tracción" if n>0 else "Compresión"})
    st.table(filas)
    st.caption(f"A articulado y C móvil. Por simetría, cada reacción vertical es de {p/2:.3f} kN.")


def modulo_sklearn():
    from sklearn.linear_model import LinearRegression
    st.info("**scikit-learn** entrena modelos a partir de datos. Aquí ajusta una regresión lineal con distancias y tiempos de viajes anteriores para estimar cuánto tardará una volqueta cargada.")
    st.caption("Datos simulados para una misma ruta. Sustitúyelos por tus mediciones.")
    filas = tabla([{"Distancia (km)":float(x),"Tiempo (min)":float(y)}
                   for x,y in [(2,8),(4,13),(6,19),(8,22),(10,29),(12,35)]])
    x = [[f["Distancia (km)"]] for f in filas]
    y = [f["Tiempo (min)"] for f in filas]
    if min(x)[0] <= 0 or min(y) <= 0 or min(x)==max(x):
        st.warning("Usa valores positivos y al menos dos distancias diferentes.")
        return
    km = st.number_input("Recorrido de ida (km)", min_value=.01, value=7.)
    modelo = LinearRegression().fit(x,y)
    tiempo = modelo.predict([[km]])[0]
    if not min(x)[0] <= km <= max(x)[0]:
        st.warning("La distancia queda fuera del intervalo observado. Es una extrapolación.")
    if tiempo <= 0:
        st.warning("La estimación carece de sentido físico. Revisa los datos.")
        return
    resultados(("Tiempo estimado", f"{tiempo:.2f} min"), ("R² del ajuste", f"{modelo.score(x,y):.3f}"))


def modulo_streamlit():
    st.info("**Streamlit** convierte programas de Python en aplicaciones web interactivas. Aquí cada casilla marcada actualiza la barra de progreso y la lista de documentos pendientes de topografía.")
    tareas = ["Libreta de campo digitalizada", "Coordenadas revisadas", "Croquis con norte y escala",
              "Plano con cotas", "Informe con conclusiones"]
    hechas = [st.checkbox(t) for t in tareas]
    st.progress(sum(hechas)/len(tareas), text=f"{sum(hechas)} de {len(tareas)} documentos preparados")
    if all(hechas):
        st.success("Expediente completo según tu lista.")
    else:
        with st.expander("Pendientes", expanded=True):
            for t, lista in zip(tareas, hechas):
                if not lista:
                    st.write("•", t)


MODULOS = [
    ("math", "Geometría de rampas", modulo_math),
    ("numpy", "Volumen de excavación", modulo_numpy),
    ("pandas", "Rendimiento de cuadrillas", modulo_pandas),
    ("matplotlib", "Curva granulométrica", modulo_matplotlib),
    ("plotly", "Avance de obra", modulo_plotly),
    ("scipy", "Tirante normal en canales", modulo_scipy),
    ("sympy", "Empuje hidrostático", modulo_sympy),
    ("openpyxl", "Precipitación diaria", modulo_openpyxl),
    ("sqlite3", "Préstamo de equipos", modulo_sqlite3),
    ("fpdf2", "Etiquetas de probetas", modulo_fpdf2),
    ("ezdxf", "Escalera en planta", modulo_ezdxf),
    ("shapely", "Distancia al eje vial", modulo_shapely),
    ("anastruct", "Cercha triangular", modulo_anastruct),
    ("scikit-learn", "Transporte de material", modulo_sklearn),
    ("streamlit", "Entrega topográfica", modulo_streamlit),
]


def main():
    st.set_page_config(page_title="Civil · UCACUE", page_icon="📐", layout="wide",
                       initial_sidebar_state="expanded")
    st.markdown("""
    <style>
    .block-container{max-width:1100px;padding-top:3.8rem}
    [data-testid="stSidebar"]{border-top:6px solid #ac1837}
    .marca{font-weight:900;letter-spacing:.08em;color:#b91c3e;font-size:1.7rem}
    .franja{background:#162d49;color:white;border-left:7px solid #bd2142;
            border-radius:10px;padding:22px 26px;margin-bottom:22px}
    .franja small{letter-spacing:.12em;font-weight:600;color:#d8e3ef}
    .franja div{font-size:clamp(1.55rem,3vw,2.25rem);font-weight:700;margin-top:6px}
    [data-testid="stMetricValue"]{font-size:1.55rem;font-weight:650}
    [data-testid="stDownloadButton"] button{background:#a51936;color:white}
    </style>""", unsafe_allow_html=True)
    with st.sidebar:
        st.markdown('<div class="marca">UCACUE</div>', unsafe_allow_html=True)
        st.write("Universidad Católica de Cuenca")
        st.divider()
        st.subheader("Ingeniería Civil")
        opciones = [f"{i:02d} · {lib} — {nombre}" for i,(lib,nombre,_) in enumerate(MODULOS,1)]
        seleccion = st.selectbox("Librería y aplicación", opciones)
        i = opciones.index(seleccion)
        st.caption(f"Práctica {i+1} de 15")
        st.divider()
        st.caption("Laboratorio de cálculo científico · Uso académico")
    lib, titulo, funcion = MODULOS[i]
    st.markdown(f"""<div class="franja"><small>INGENIERÍA CIVIL &nbsp; / &nbsp; {i+1:02d} &nbsp; · &nbsp; {lib}</small>
                <div>{titulo}</div></div>""", unsafe_allow_html=True)
    funcion()


if __name__ == "__main__":
    main()
