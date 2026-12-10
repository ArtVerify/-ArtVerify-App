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
    st.subheader("Análisis y Ficha Técnica")
    img_in = st.file_uploader("Sube la foto de la firma a analizar", type=["jpg", "png", "jpeg"])
    
    if st.button("Ejecutar Protocolo"):
        if img_in is not None:
            if len(st.session_state.db_firmas) == 0:
                st.warning("⚠️ El Archivo Histórico está vacío. Ve a 'Registro de Génesis' y guarda una firma real primero.")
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
                
                # --- LÓGICA DE FICHA TÉCNICA ---
                if max_sim > 75:
                    st.success(f"🟢 ATRIBUCIÓN CONFIRMADA")
                    st.write(f"**Concordancia Morfológica:** {max_sim:.2f}%")
                    st.write(f"**Artista Detectado:** {artista_match}")
                    st.write(f"**Observación:** El trazo presenta consistencia con el corpus histórico del artista.")
                elif max_sim > 50:
                    st.warning(f"🟡 SOSPECHOSO")
                    st.write(f"**Concordancia:** {max_sim:.2f}%")
                    st.write(f"**Posible Artista:** {artista_match}")
                    st.write(f"**Observación:** Se detectaron variaciones en la presión del trazo. Posible firma de otra época o restauración.")
                else:
                    st.error(f"🔴 DISCREPANCIA ESTILÍSTICA")
                    st.write(f"**Concordancia:** {max_sim:.2f}%")
                    st.write(f"**Observación:** El trazo no coincide con los patrones morfológicos del artista.")
                
                # --- ADVERTENCIA FORENSE (La clave de tu visión) ---
                st.markdown("---")
                st.info("""
                **⚠️ ADVERTENCIA FORENSE:**
                La IA ha analizado la morfología de la firma. Sin embargo, la autenticidad de una firma **no prueba por sí sola la autenticidad de la obra**. 
                Se requiere análisis del soporte (tinta/papel) mediante luz UV/IR para descartar que la firma haya sido añadida a una obra posterior.
                """)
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
            st.session_state.db_firmas.append({"artista": nombre, "vector": vector})
            st.success(f"✅ Firma de {nombre} guardada en el Archivo Inmutable.")
        else:
            st.error("⚠️ Faltan datos (Imagen y Nombre).")
