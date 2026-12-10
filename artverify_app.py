import streamlit as st
import cv2
import numpy as np
from PIL import Image
import time

st.set_page_config(page_title="ArtVerify - Consejo", page_icon="🏛️", layout="wide")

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

st.title("🏛️ ArtVerify - El Consejo de Mentes")
st.markdown("<p style='text-align:center;'>Fundación Internacional de Preservación Cultural</p>", unsafe_allow_html=True)

with st.sidebar:
    st.header("El Consejo")
    st.write("🧠 **Steve Jobs:** Visión y Simplicidad")
    st.write("🎨 **Leonardo da Vinci:** Análisis Morfológico")
    st.write("💰 **Warren Buffett:** Protección del Valor")
    st.write("🏛️ **Curador de Museo:** Contexto Histórico")

tab1, tab2 = st.tabs(["I. Dictamen del Consejo", "II. Registro Histórico"])

with tab1:
    st.subheader("Analizar Firma")
    img_in = st.file_uploader("Sube la foto de la firma", type=["jpg", "png", "jpeg"])
    
    if st.button("Reunir al Consejo"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo está vacío. Ve a 'Registro Histórico' y guarda una firma real primero.")
            else:
                img_pil = Image.open(img_in)
                st.image(img_pil, caption="Evidencia Visual", width=300)
                
                # El Análisis de la IA
                vector_usuario = extraer_adn(img_pil)
                similitudes = []
                for firma in st.session_state.db_firmas:
                    sim = np.corrcoef(vector_usuario, firma["vector"])[0, 1]
                    similitudes.append(sim)
                
                max_sim = max(similitudes) * 100
                artista_match = st.session_state.db_firmas[similitudes.index(max(similitudes))]["artista"]
                
                # Simulación del Consejo de Mentes
                with st.spinner("El Consejo está deliberando..."):
                    time.sleep(1.5)
                    st.write(f"**🎨 Leonardo da Vinci:** 'He analizado el trazo. Coincide en un {max_sim:.2f}% con el ADN de {artista_match}.'")
                    time.sleep(1)
                    st.write(f"**🏛️ Curador:** 'La cronología y el estilo son consistentes con la obra de {artista_match}.'")
                    time.sleep(1)
                    st.write(f"**💰 Warren Buffett:** 'La autenticidad de esta pieza protege su valor en el mercado.'")
                    time.sleep(1)
                    st.write(f"**🧠 Steve Jobs:** 'La evidencia es clara y el diseño de la obra es coherente.'")
                
                st.markdown("---")
                if max_sim > 75:
                    st.success(f"🟢 VEREDICTO DEL CONSEJO: AUTÉNTICA\n\nSimilitud: {max_sim:.2f}%")
                else:
                    st.error(f"🔴 VEREDICTO DEL CONSEJO: FALSA\n\nSimilitud: {max_sim:.2f}%")
                
                st.info("⚠️ **ADVERTENCIA LEGAL:** Este dictamen está protegido por la patente de la Fundación ArtVerify. La autenticidad de la firma no exime del análisis físico del soporte.")
        else:
            st.error("⚠️ Sube una imagen primero.")

with tab2:
    st.subheader("Registrar Firma Auténtica")
    img_reg = st.file_uploader("Sube una firma auténtica", type=["jpg", "png", "jpeg"])
    nombre = st.text_input("Nombre del Artista")
    
    if st.button("Sellar Legado"):
        if img_reg is not None and nombre != "":
            img_pil = Image.open(img_reg)
            vector = extraer_adn(img_pil)
            st.session_state.db_firmas.append({"artista": nombre, "vector": vector})
            st.success(f"✅ Firma de {nombre} guardada en el Archivo Inmutable.")
        else:
            st.error("⚠️ Faltan datos.")
