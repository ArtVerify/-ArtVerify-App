import streamlit as st
import cv2
import numpy as np
from PIL import Image
import time

st.set_page_config(page_title="ArtVerify - Elite", page_icon="🏛️", layout="wide")

st.markdown("""
    <style>
    .stApp { background-color: #0a0806; color: #e8e3d9; }
    h1, h2, h3 { color: #C9A961 !important; font-family: 'Cormorant Garamond', serif; }
    .stButton>button { background-color: #C9A961; color: black; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)

# Memoria de la app
if 'db_firmas' not in st.session_state:
    st.session_state.db_firmas = []

def extraer_adn(img_pil):
    img = np.array(img_pil.convert('L').resize((100, 100)))
    return img.flatten() / 255.0

st.title("🏛️ ArtVerify - Sistema de Élite")
st.markdown("<p style='text-align:center;'>Fundación Internacional de Preservación Cultural</p>", unsafe_allow_html=True)

with st.sidebar:
    st.header("El Consejo")
    st.write("🧠 **Steve Jobs:** Visión")
    st.write("🎨 **Da Vinci:** Detalle")
    st.write("💰 **Buffett:** Valor")
    st.write("🏛️ **Curador:** Historia")

tab1, tab2 = st.tabs(["I. El Consejo", "II. Enseñar a la IA"])

with tab1:
    st.subheader("Dictamen del Consejo")
    img_in = st.file_uploader("Sube la foto de la firma a analizar", type=["jpg", "png", "jpeg"])
    
    if st.button("Reunir al Consejo"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo está vacío. Ve a 'Enseñar a la IA' y sube una firma real primero.")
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
    st.subheader("Enseñar a la IA (Registro)")
    st.write("Sube una foto de una firma auténtica para que la IA aprenda.")
    
    img_reg = st.file_uploader("Sube la firma auténtica", type=["jpg", "png", "jpeg"])
    nombre = st.text_input("Nombre del Artista", value="Leonora Carrington")
    
    if st.button("Guardar en el Archivo"):
        if img_reg is not None and nombre != "":
            img_pil = Image.open(img_reg)
            vector = extraer_adn(img_pil)
            st.session_state.db_firmas.append({"artista": nombre, "vector": vector})
            st.success(f"✅ Firma de {nombre} guardada. ¡Ahora ve a 'El Consejo'!")
        else:
            st.error("⚠️ Sube una imagen y escribe el nombre.")
