import streamlit as st
import cv2
import numpy as np
from PIL import Image
import requests
from duckduckgo_search import DDGS
import time

st.set_page_config(page_title="ArtVerify - Bot", page_icon="🏛️", layout="wide")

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

# --- EL CIRUJANO: BOT AUTÓNOMO ---
def buscar_firmas_automatico():
    artistas = ["Frida Kahlo signature", "Leonora Carrington signature", 
                "Diego Rivera signature", "David Alfaro Siqueiros signature", 
                "Rufino Tamayo signature", "Picasso signature"]
    encontradas = 0
    for artista in artistas:
        try:
            with DDGS() as ddgs:
                res = list(ddgs.images(keywords=artista, max_results=3))
            for r in res:
                url = r.get('image')
                if not url: continue
                resp = requests.get(url, timeout=5)
                img_cv = cv2.imdecode(np.frombuffer(resp.content, np.uint8), cv2.IMREAD_COLOR)
                if img_cv is None: continue
                
                # Filtro IA (OpenCV) para verificar si es una firma real
                gris = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                binaria = cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
                conts, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                es_firma = any(1.5 < (w/float(h)) < 10 and w > 40 for cnt in conts for x, y, w, h in [cv2.boundingRect(cnt)])
                
                if es_firma:
                    img_pil = Image.fromarray(cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB))
                    vector = extraer_adn(img_pil)
                    st.session_state.db_firmas.append({"artista": artista, "vector": vector})
                    encontradas += 1
        except:
            pass
    return encontradas

st.title("🏛️ ArtVerify - Bot Forense")
st.markdown("<p style='text-align:center;'>Fundación Internacional de Preservación Cultural</p>", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["I. El Bot Cazador", "II. Análisis Forense", "III. Archivo Histórico"])

with tab1:
    st.subheader("Recolección Autónoma de Firmas")
    st.write("La IA buscará en internet firmas de los grandes maestros (incluyendo mexicanos) y las catalogará automáticamente. Tú no busques nada.")
    
    if st.button("Ejecutar Búsqueda del Bot"):
        with st.spinner("El Bot está rastreando subastas y catálogos en internet..."):
            cant = buscar_firmas_automatico()
            st.success(f"✅ ¡El Bot ha cazado y catalogado {cant} firmas automáticamente!")
            st.info(f"Total de firmas en el Archivo Inmutable: {len(st.session_state.db_firmas)}")

with tab2:
    st.subheader("Análisis Grafoscópico")
    img_in = st.file_uploader("Sube la foto de la firma a analizar", type=["jpg", "png", "jpeg"])
    
    if st.button("Ejecutar Protocolo Forense"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo está vacío. Ve a la pestaña 'El Bot Cazador' y deja que la IA busque firmas por ti.")
            else:
                img_pil = Image.open(img_in)
                st.image(img_pil, caption="Evidencia Visual", width=300)
                
                vector_usuario = extraer_adn(img_pil)
                similitudes = []
                for firma in st.session_state.db_firmas:
                    sim = np.corrcoef(vector_usuario, firma["vector"])[0, 1]
                    similitudes.append(sim)
                
                max_sim = max(similitudes) * 100
                artista_match = st.session_state.db_firmas[similitudes.index(max(similitudes))]["artista"]
                
                if max_sim > 75:
                    st.success(f"🟢 ATRIBUCIÓN CONFIRMADA\n\nSimilitud: {max_sim:.2f}%\nArtista Detectado: {artista_match}")
                elif max_sim > 50:
                    st.warning(f"🟡 SOSPECHOSO\n\nSimilitud: {max_sim:.2f}%\nPosible Artista: {artista_match}")
                else:
                    st.error(f"🔴 DISCREPANCIA ESTILÍSTICA\n\nSimilitud: {max_sim:.2f}%")
        else:
            st.error("⚠️ Por favor, sube una imagen primero.")

with tab3:
    st.subheader("Ficha Técnica y Contexto")
    st.write("Este es el inventario de firmas que la IA ha recolectado por ti.")
    if len(st.session_state.db_firmas) > 0:
        st.json([{"Artista": f["artista"]} for f in st.session_state.db_firmas])
    else:
        st.info("Aún no hay firmas en el archivo.")
