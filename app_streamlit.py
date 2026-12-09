import streamlit as st
import cv2
import numpy as np
from PIL import Image

st.set_page_config(page_title="ArtVerify", page_icon="🏛️", layout="wide")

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

st.title("🏛️ ArtVerify")
st.markdown("<p style='text-align:center;'>Fundación Internacional de Preservación Cultural</p>", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["I. Análisis Forense", "II. Registro de Génesis"])

with tab1:
    st.subheader("Analizar Firma")
    img_in = st.file_uploader("Sube la foto de la firma a analizar", type=["jpg", "png", "jpeg"])
    
    if st.button("Ejecutar Protocolo"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo Histórico está vacío. Ve a 'Registro' y guarda una firma real primero.")
            else:
                img_pil = Image.open(img_in)
                st.image(img_pil, caption="Evidencia Visual", width=300)
                
                vector_usuario = extraer_adn(img_pil)
                similitudes = [np.corrcoef(vector_usuario, v)[0, 1] for v in st.session_state.db_firmas]
                max_sim = max(similitudes) * 100
                
                if max_sim > 75:
                    st.success(f"🟢 ATRIBUCIÓN CONFIRMADA\n\nSimilitud: {max_sim:.2f}%")
                elif max_sim > 50:
                    st.warning(f"🟡 SOSPECHOSO\n\nSimilitud: {max_sim:.2f}%")
                else:
                    st.error(f"🔴 DISCREPANCIA ESTILÍSTICA\n\nSimilitud: {max_sim:.2f}%")
        else:
            st.error("⚠️ Por favor, sube una imagen primero.")

with tab2:
    st.subheader("Registrar Firma Auténtica")
    img_reg = st.file_uploader("Sube una firma auténtica", type=["jpg", "png", "jpeg"])
    nombre = st.text_input("Nombre del Artista")
    
    if st.button("Sellar Legado"):
        if img_reg is not None and nombre != "":
            img_pil = Image.open(img_reg)
            vector = extraer_adn(img_pil)
            st.session_state.db_firmas.append(vector)
            st.success(f"✅ Firma de {nombre} guardada en el Archivo Inmutable.")
        else:
            st.error("⚠️ Faltan datos (Imagen y Nombre).")
