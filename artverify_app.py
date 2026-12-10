import streamlit as st
import cv2
import numpy as np
from PIL import Image
import requests
from duckduckgo_search import DDGS
import time
import json
import concurrent.futures

st.set_page_config(page_title="ArtVerify - Enjambre", page_icon="🏛️", layout="wide")

st.markdown("""
    <style>
    .stApp { background-color: #0a0806; color: #e8e3d9; }
    h1, h2, h3 { color: #C9A961 !important; font-family: 'Cormorant Garamond', serif; }
    .stButton>button { background-color: #C9A961; color: black; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)

if 'db_firmas' not in st.session_state:
    st.session_state.db_firmas = []

def extraer_adn(img_pil):
    img = np.array(img_pil.convert('L').resize((100, 100)))
    return img.flatten() / 255.0

# --- EL ENJAMBRE DE AGENTES (BOT) ---
def bot_agente(artista, fuente):
    """Un agente individual busca en una fuente específica"""
    terminos = {
        "museo": f"{artista} signature site:metmuseum.org OR site:rijksmuseum.nl",
        "subasta": f"{artista} signature site:christies.com OR site:sothebys.com",
        "libro": f"{artista} signature book catalog",
        "galeria": f"{artista} signature gallery"
    }
    
    try:
        with DDGS() as ddgs:
            res = list(ddgs.images(keywords=terminos[fuente], max_results=2))
            for r in res:
                url = r.get('image')
                if not url: continue
                resp = requests.get(url, timeout=5)
                img_cv = cv2.imdecode(np.frombuffer(resp.content, np.uint8), cv2.IMREAD_COLOR)
                if img_cv is None: continue
                
                # Filtro de OpenCV: Verificar que sea una firma
                gris = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                binaria = cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
                conts, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                es_firma = any(1.5 < (w/float(h)) < 10 and w > 40 for cnt in conts for x, y, w, h in [cv2.boundingRect(cnt)])
                
                if es_firma:
                    img_pil = Image.fromarray(cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB))
                    vector = extraer_adn(img_pil)
                    return {"artista": artista, "fuente": fuente, "vector": vector}
    except:
        pass
    return None

def ejecutar_enjambre(artista_objetivo):
    """Lanza múltiples agentes en paralelo"""
    fuentes = ["museo", "subasta", "libro", "galeria"]
    resultados = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futuros = [executor.submit(bot_agente, artista_objetivo, f) for f in fuentes]
        for futuro in concurrent.futures.as_completed(futuros):
            res = futuro.result()
            if res:
                st.session_state.db_firmas.append(res)
                resultados.append(res)
    return resultados

# --- INTERFAZ DE USUARIO ---
st.title("🏛️ ArtVerify - Enjambre Autónomo")
st.markdown("<p style='text-align:center;'>Fundación Internacional de Preservación Cultural</p>", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["I. El Enjambre Cazador", "II. Análisis Forense", "III. Archivo Histórico"])

with tab1:
    st.subheader("Rastreo de Firmas en Instituciones de Confianza")
    st.write("El Enjambre buscará firmas de artistas en Museos, Casas de Subastas, Libros y Galerías. Cada agente trabaja en paralelo.")
    
    artista_input = st.text_input("Nombre del Artista a rastrear", placeholder="Ej. Frida Kahlo")
    
    if st.button("Desplegar Enjambre"):
        if artista_input:
            with st.spinner(f"El Enjambre está rastreando museos y subastas para {artista_input}..."):
                encontradas = ejecutar_enjambre(artista_input)
                st.success(f"✅ ¡El Enjambre ha catalogado {len(encontradas)} firmas nuevas de {artista_input}!")
                st.info(f"Total de firmas en el Archivo: {len(st.session_state.db_firmas)}")
        else:
            st.warning("Por favor, escribe el nombre de un artista.")

with tab2:
    st.subheader("Análisis y Ficha Técnica")
    img_in = st.file_uploader("Sube la foto de la firma a analizar", type=["jpg", "png", "jpeg"])
    
    if st.button("Ejecutar Protocolo"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo Histórico está vacío. Ve a 'El Enjambre' y deja que la IA busque firmas primero.")
            else:
                img_pil = Image.open(img_in)
                st.image(img_pil, caption="Evidencia Visual", width=300)
                
                vector_usuario = extraer_adn(img_pil)
                similitudes = []
                for firma in st.session_state.db_firmas:
                    sim = np.corrcoef(vector_usuario, firma["vector"])[0, 1]
                    similitudes.append(sim)
                
                max_sim = max(similitudes) * 100
                mejor_match = st.session_state.db_firmas[similitudes.index(max(similitudes))]
                
                st.write(f"**Artista Detectado:** {mejor_match['artista']}")
                st.write(f"**Fuente de Referencia:** {mejor_match['fuente'].capitalize()}")
                st.write(f"**Concordancia Morfológica:** {max_sim:.2f}%")
                
                if max_sim > 75:
                    st.success("🟢 ATRIBUCIÓN CONFIRMADA")
                elif max_sim > 50:
                    st.warning("🟡 SOSPECHOSO")
                else:
                    st.error("🔴 DISCREPANCIA ESTILÍSTICA")
                
                st.markdown("---")
                st.info("""
                **⚠️ ADVERTENCIA FORENSE:**
                La IA ha comparado la firma con el corpus histórico. Sin embargo, la autenticidad de una firma **no prueba por sí sola la autenticidad de la obra**. 
                Se requiere análisis del soporte físico (tinta/papel) mediante luz UV/IR para descartar que la firma haya sido añadida a una obra posterior.
                """)
        else:
            st.error("⚠️ Por favor, sube una imagen primero.")

with tab3:
    st.subheader("Archivo Histórico")
    st.write("Estas son las firmas que el Enjambre ha recolectado.")
    if len(st.session_state.db_firmas) > 0:
        st.json([{"Artista": f["artista"], "Fuente": f["fuente"]} for f in st.session_state.db_firmas])
    else:
        st.info("Aún no hay firmas en el archivo.")
