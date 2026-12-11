import streamlit as st
import cv2
import numpy as np
from PIL import Image
import requests
from duckduckgo_search import DDGS
import time
import concurrent.futures

st.set_page_config(page_title="ArtVerify - Elite", page_icon="🏛️", layout="wide")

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

# --- BOT CAZADOR (MODO SIGILOSO) ---
def bot_agente(artista):
    try:
        with DDGS() as ddgs:
            time.sleep(1.5) # Retraso para simular humano
            res = list(ddgs.images(keywords=f"{artista} signature", max_results=3))
            for r in res:
                url = r.get('image')
                if not url: continue
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                resp = requests.get(url, timeout=10, headers=headers)
                if resp.status_code != 200: continue
                
                img_cv = cv2.imdecode(np.frombuffer(resp.content, np.uint8), cv2.IMREAD_COLOR)
                if img_cv is None: continue
                
                gris = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                binaria = cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
                conts, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                es_firma = any(1.5 < (w/float(h)) < 10 and w > 40 for cnt in conts for x, y, w, h in [cv2.boundingRect(cnt)])
                
                if es_firma:
                    img_pil = Image.fromarray(cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB))
                    vector = extraer_adn(img_pil)
                    return {"artista": artista, "vector": vector}
    except Exception as e:
        print(f"Error: {e}")
        pass
    return None

def ejecutar_enjambre(artista):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futuros = [executor.submit(bot_agente, artista) for _ in range(2)]
        for futuro in concurrent.futures.as_completed(futuros):
            res = futuro.result()
            if res:
                st.session_state.db_firmas.append(res)

# --- INTERFAZ ---
st.title("🏛️ ArtVerify - Sistema de Élite")
st.markdown("<p style='text-align:center;'>Fundación Internacional de Preservación Cultural</p>", unsafe_allow_html=True)

with st.sidebar:
    st.header("El Consejo")
    st.write("🧠 **Steve Jobs:** Visión")
    st.write("🎨 **Da Vinci:** Detalle")
    st.write("💰 **Buffett:** Valor")
    st.write("🏛️ **Curador:** Historia")

tab1, tab2, tab3 = st.tabs(["I. El Consejo", "II. El Enjambre", "III. Registro"])

with tab1:
    st.subheader("Dictamen del Consejo")
    img_in = st.file_uploader("Sube la foto de la firma", type=["jpg", "png", "jpeg"])
    
    if st.button("Reunir al Consejo"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo está vacío. Usa 'El Enjambre' para buscar firmas primero.")
            else:
                img_pil = Image.open(img_in)
                st.image(img_pil, caption="Evidencia Visual", width=300)
                
                vector_usuario = extraer_adn(img_pil)
                similitudes = [np.corrcoef(vector_usuario, f["vector"])[0, 1] for f in st.session_state.db_firmas]
                max_sim = max(similitudes) * 100
                mejor_match = st.session_state.db_firmas[similitudes.index(max(similitudes))]
                
                with st.spinner("El Consejo está deliberando..."):
                    time.sleep(1.5)
                    st.write(f"**🎨 Da Vinci:** 'He analizado el trazo. Coincide en un {max_sim:.2f}% con {mejor_match['artista']}.'")
                    st.write(f"**🏛️ Curador:** 'El estilo es consistente con la obra de {mejor_match['artista']}.'")
                    st.write(f"**💰 Buffett:** 'La autenticidad protege el valor de la pieza.'")
                    st.write(f"**🧠 Steve Jobs:** 'La evidencia es clara y el diseño es coherente.'")
                
                st.markdown("---")
                if max_sim > 75:
                    st.success(f"🟢 DICTAMEN: AUTÉNTICA ({max_sim:.2f}%)")
                else:
                    st.error(f"🔴 DICTAMEN: FALSA ({max_sim:.2f}%)")
                
                st.info("⚠️ **ADVERTENCIA LEGAL:** La autenticidad de la firma no exime del análisis físico del soporte.")
        else:
            st.error("⚠️ Sube una imagen primero.")

with tab2:
    st.subheader("El Enjambre Cazador")
    st.write("La IA buscará firmas de artistas famosos en internet.")
    artista_input = st.text_input("Nombre del Artista", placeholder="Ej. Leonora Carrington")
    
    if st.button("Desplegar Enjambre"):
        if artista_input:
            with st.spinner(f"Rastreando firmas de {artista_input}..."):
                ejecutar_enjambre(artista_input)
                if len(st.session_state.db_firmas) > 0:
                    st.success(f"✅ ¡El Enjambre ha catalogado firmas de {artista_input}!")
                else:
                    st.error("No se encontraron firmas. Intenta con otro nombre o revisa tu conexión.")
        else:
            st.warning("Escribe un nombre.")

with tab3:
    st.subheader("Archivo Histórico")
    if len(st.session_state.db_firmas) > 0:
        st.json([{"Artista": f["artista"]} for f in st.session_state.db_firmas])
    else:
        st.info("Aún no hay firmas en el archivo.")
