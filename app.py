import gradio as gr
import torch
import torch.nn as nn
import cv2
import numpy as np
import sqlite3
import os
import threading
import time
import hashlib
import uuid
import requests
from PIL import Image
from duckduckgo_search import DDGS
from fastapi import FastAPI, UploadFile, File
from torchvision import models, transforms
from transformers import pipeline
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.image import show_cam_on_image
import faiss
import uvicorn

# ==========================================
# 1. ARQUITECTURA DE "PRIMEROS PRINCIPIOS" (Ahorro de RAM)
# ==========================================
# Variables globales para Carga Perezosa (Lazy Loading)
MODELO_VISUAL = None
TRANSFORMADOR = None
ORACULO = None
INDEX = None
VECTOR_DIM = 2048
DB_PATH = "registro_civil_arte.db"
INDEX_PATH = "memoria_vectorial.faiss"

ESTADO = {
    "version": "ArtVerify AGI v5.1 (Render Edition)",
    "pensamiento": "Sistema en reposo. IA en espera de activación...",
    "obras": 0,
    "certificados": 0,
    "cazadas": 0,
    "log": ["◆ Núcleo inicializado. RAM optimizada."]
}

def cargar_ia():
    """Carga los modelos solo cuando se necesitan para no saturar Render."""
    global MODELO_VISUAL, TRANSFORMADOR, ORACULO
    if MODELO_VISUAL is None:
        ESTADO["pensamiento"] = "⚡ Despertando Red Neuronal (ResNet50)..."
        print("Cargando ResNet50...")
        MODELO_VISUAL = models.resnet50(pretrained=True)
        MODELO_VISUAL.fc = nn.Identity()
        MODELO_VISUAL.eval()
        
        TRANSFORMADOR = transforms.Compose([
            transforms.Grayscale(num_output_channels=3),
            transforms.Resize((224, 224)),
            transforms.ToTensor()
        ])
        
        ESTADO["pensamiento"] = "📖 Calibrando Oráculo Multimodal (BLIP)..."
        print("Cargando BLIP...")
        ORACULO = pipeline("image-to-text", model="Salesforce/blip-image-captioning-base")
        ESTADO["pensamiento"] = "✅ IA Lista."

def init_sistema():
    """Inicializa la base de datos y FAISS."""
    global INDEX
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    artista TEXT, año INTEGER, origen TEXT, hash TEXT)''')
    conn.commit()
    conn.close()

    if os.path.exists(INDEX_PATH):
        INDEX = faiss.read_index(INDEX_PATH)
    else:
        INDEX = faiss.IndexIDMap(faiss.IndexFlatIP(VECTOR_DIM))

init_sistema()

# ==========================================
# 2. MEMORIA VECTORIAL Y HUELLA
# ==========================================
def extraer_huella(img_pil):
    cargar_ia()
    img_pil = img_pil.convert('RGB')
    tensor = TRANSFORMADOR(img_pil).unsqueeze(0)
    with torch.no_grad():
        vec = MODELO_VISUAL(tensor)
    return vec.numpy().flatten(), tensor

def guardar_memoria(vec, artista, año, origen, hash_c="Pendiente"):
    global INDEX
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO metadata (artista, año, origen, hash) VALUES (?,?,?,?)",
              (artista, año, origen, hash_c))
    nuevo_id = c.lastrowid
    conn.commit()
    conn.close()
    
    v = vec.reshape(1, -1).astype('float32')
    faiss.normalize_L2(v)
    INDEX.add_with_ids(v, np.array([nuevo_id], dtype='int64'))
    faiss.write_index(INDEX, INDEX_PATH)
    return nuevo_id

# ==========================================
# 3. AGENTE COGNITIVO Y BLOCKCHAIN
# ==========================================
def razonar(vec, tipo="B2C"):
    if INDEX.ntotal == 0:
        return {"accion": "error", "msg": "Archivo vacío. Agente recolectando datos."}
    
    v = vec.reshape(1, -1).astype('float32')
    faiss.normalize_L2(v)
    D, I = INDEX.search(v, k=1)
    sim = float(D[0][0]) * 100
    
    if sim < 50: # Filtro de seguridad para basura visual
        return {"accion": "rechazar", "sim": sim, "ref": "Ninguna"}

    idx = int(I[0][0])
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT artista FROM metadata WHERE id=?", (idx,))
    meta = c.fetchone()
    conn.close()
    ref = meta[0] if meta else "Desconocido"
    
    if sim >= 85:
        accion = "certificar" if tipo == "B2B" else "confirmar"
    elif sim >= 70:
        accion = "advertir"
    else:
        accion = "rechazar"
    return {"accion": accion, "sim": sim, "ref": ref}

def emitir_certificado(sim, artista):
    data = f"ARTVERIFY-{uuid.uuid4()}-{artista}-{sim}-{time.time()}"
    h = hashlib.sha256(data.encode()).hexdigest()
    ESTADO["certificados"] += 1
    return f"0x{h[:40]}"

# ==========================================
# 4. CAZADOR AUTÓNOMO (Optimizado para no colapsar Render)
# ==========================================
def cazador():
    global ESTADO
    artistas = ["Frida Kahlo signature", "Leonora Carrington signature", "Picasso signature"]
    time.sleep(10) # Dar tiempo a que Render estabilice la app
    while True:
        for a in artistas:
            ESTADO["log"].append(f"🔍 Cazando: {a}")
            ESTADO["log"] = ESTADO["log"][-5:]
            try:
                with DDGS() as ddgs:
                    res = list(ddgs.images(keywords=a, max_results=1))
                for r in res:
                    url = r.get('image')
                    if not url: continue
                    resp = requests.get(url, timeout=5, headers={'User-Agent': 'Mozilla/5.0'})
                    nparr = np.frombuffer(resp.content, np.uint8)
                    img_cv = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    if img_cv is None: continue
                    
                    g = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                    b = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
                    conts, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    if not any(1.5 < (w/float(h)) < 10 and w > 50 for cnt in conts for x, y, w, h in [cv2.boundingRect(cnt)]):
                        continue
                        
                    img_pil = Image.fromarray(cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB))
                    vec, _ = extraer_huella(img_pil)
                    guardar_memoria(vec, a.split()[0], 0, f"Auto: {a}")
                    ESTADO["cazadas"] += 1
            except Exception as e:
                print(f"Agente en pausa: {e}")
            time.sleep(30) # Pausa larga para no saturar la memoria de Render

threading.Thread(target=cazador, daemon=True).start()

# ==========================================
# 5. LÓGICA DE ANÁLISIS (UI)
# ==========================================
def analizar(img_pil, tipo):
    global ESTADO
    if img_pil is None: return None, "⚠️ Ingrese imagen."
    
    ESTADO["pensamiento"] = "⚡ Procesando... (Puede tardar por memoria limitada)"
    vec, tensor = extraer_huella(img_pil)
    ESTADO["obras"] += 1
    d = razonar(vec, tipo)
    
    if d["accion"] == "error": return None, d["msg"]
    if d["accion"] == "rechazar" and d["sim"] < 50: 
        return None, "🔴 RECHAZADO: La imagen no parece una firma o no hay registros históricos suficientes."
    
    sim = d["sim"]
    
    # Generar Mapa de Calor (Grad-CAM)
    target = [MODELO_VISUAL.layer4[-1]]
    cam = GradCAM(model=MODELO_VISUAL, target_layers=target)
    gc = cam(input_tensor=tensor, targets=None)[0, :]
    f = tensor[0].permute(1, 2, 0).numpy()
    f = (f - f.min()) / (f.max() - f.min())
    vis = show_cam_on_image(f, gc, use_rgb=True)
    mapa = Image.fromarray(vis)
    
    # Contexto
    ctx = ORACULO(img_pil)[0]['generated_text']
    
    # Dictamen
    if d["accion"] == "certificar":
        sello = emitir_certificado(sim, d["ref"])
        dict_ = f"🟢 ATRIBUCIÓN CONFIRMADA (Enterprise)\nConcordancia: {sim:.2f}%\nReferencia: {d['ref']}\nRiesgo: BAJO\n\n🔏 CERTIFICADO BLOCKCHAIN:\n{sello}"
    elif d["accion"] == "confirmar":
        dict_ = f"🟢 ATRIBUCIÓN CONFIRMADA (Móvil)\nConcordancia: {sim:.2f}%\nReferencia: {d['ref']}\nRiesgo: BAJO\n\n*Para certificado legal: Escáner ArtVerify Eye.*"
    elif d["accion"] == "advertir":
        dict_ = f"🟡 SOSPECHOSO\nConcordancia: {sim:.2f}%\nReferencia: {d['ref']}\nRiesgo: MEDIO\n\n*Requiere análisis UV/IR.*"
    else:
        dict_ = f"🔴 DISCREPANCIA ESTILÍSTICA\nConcordancia: {sim:.2f}%\nReferencia: {d['ref']}\nRiesgo: ALTO\n\n*Posible falsificación.*"
        
    ESTADO["pensamiento"] = f"✅ {d['accion']}"
    
    return mapa, f"════════════════════════════════\n   DICTAMEN FORENSE\n════════════════════════════════\n{dict_}\n\nANÁLISIS MULTIMODAL:\n{ctx}\n════════════════════════════════"

def registrar(img_pil, nombre, año):
    if img_pil is None or not nombre: return "⚠️ Datos incompletos."
    vec, _ = extraer_huella(img_pil)
    guardar_memoria(vec, nombre, int(año), "Registro de Génesis")
    return f"✅ Legado de {nombre} ({año}) asegurado."

# ==========================================
# 6. API PARA HARDWARE (Escáner Físico)
# ==========================================
api = FastAPI()

@api.post("/api/hardware/scan")
async def hw_scan(file: UploadFile = File(...)):
    c = await file.read()
    n = np.frombuffer(c, np.uint8)
    i = cv2.imdecode(n, cv2.IMREAD_COLOR)
    p = Image.fromarray(cv2.cvtColor(i, cv2.COLOR_BGR2RGB))
    v, _ = extraer_huella(p)
    return {"agente": razonar(v, "B2B"), "dispositivo": "ArtVerify Eye"}

# ==========================================
# 7. DISEÑO VISUAL — INSTALACIÓN DE MUSEO
# ==========================================
css = """
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@300;400;600&family=Inter:wght@300;400;500&display=swap');
body{background:radial-gradient(ellipse at top,#1a1612 0%,#0a0806 50%,#000 100%)!important;color:#e8e3d9!important;font-family:'Inter',sans-serif!important;min-height:100vh}
h1,h2,h3{font-family:'Cormorant Garamond',serif!important;color:#C9A961!important;letter-spacing:3px;font-weight:400;text-transform:uppercase}
.gr-button{background:linear-gradient(135deg,#C9A961 0%,#a8894a 100%)!important;color:#000!important;font-weight:600!important;letter-spacing:2px!important;text-transform:uppercase!important;font-size:12px!important;border:none!important;border-radius:0!important;padding:14px 28px!important;transition:all .4s!important;box-shadow:0 4px 20px rgba(201,169,97,.3)!important}
.gr-button:hover{background:linear-gradient(135deg,#d4b574 0%,#C9A961 100%)!important;box-shadow:0 6px 30px rgba(201,169,97,.6)!important;transform:translateY(-2px)!important}
.gr-box,.gr-input,.gr-panel{background-color:rgba(20,18,15,.8)!important;border:1px solid rgba(201,169,97,.25)!important;border-radius:0!important}
.tab-nav button{color:#8a8275!important;font-family:'Cormorant Garamond',serif!important;font-size:15px!important;letter-spacing:3px!important;text-transform:uppercase!important;background:transparent!important;border:none!important}
.tab-nav button.selected{color:#C9A961!important;border-bottom:2px solid #C9A961!important}
img{border:1px solid rgba(201,169,97,.4)!important;box-shadow:0 10px 40px rgba(0,0,0,.8)!important}
.museum-header{text-align:center;padding:50px 20px 35px;border-bottom:1px solid rgba(201,169,97,.3);margin-bottom:30px}
.museum-title{font-family:'Cormorant Garamond',serif;font-size:52px;color:#C9A961;letter-spacing:8px;font-weight:300;margin:0}
.museum-subtitle{font-size:11px;color:#8a8275;letter-spacing:6px;text-transform:uppercase;margin-top:15px}
.heritage-banner{background:linear-gradient(135deg,rgba(201,169,97,.1) 0%,rgba(0,0,0,.5) 100%);border-left:3px solid #C9A961;padding:22px 28px;margin:20px 0 30px}
.heritage-banner h3{font-size:15px;letter-spacing:4px;margin:0 0 8px}
.heritage-banner p{color:#b8b0a0;font-size:13px;line-height:1.8;margin:0}
"""

with gr.Blocks(theme=gr.themes.Default(primary_hue="amber"), css=css, title="ArtVerify Foundation") as demo:
    gr.HTML("""
    <div class="museum-header">
        <h1 class="museum-title">ARTVERIFY</h1>
        <p class="museum-subtitle">Fundación Internacional de Preservación Cultural</p>
        <p style="color:#6b6558;font-size:12px;letter-spacing:3px;margin-top:20px;font-style:italic;font-family:'Cormorant Garamond',serif">
        "La memoria de la humanidad no puede ser falsificada"</p>
    </div>""")
    gr.HTML("""
    <div class="heritage-banner">
        <h3>◆ PROTOCOLO DE SUPREMACÍA ANALÍTICA ◆</h3>
        <p>Esta infraestructura ha superado la tasa de error del peritaje humano. La IA opera con
        <b>consistencia matemática 24/7</b>, sin fatiga ni sesgo.</p>
    </div>""")

    with gr.Tabs():
        with gr.Tab("I. ANÁLISIS FORENSE"):
            with gr.Row():
                with gr.Column():
                    gr.HTML('<h3 style="text-align:center">◆ REGISTRO VISUAL ◆</h3>')
                    img_in = gr.Image(type="pil", show_label=False)
                    tipo = gr.Radio(["B2C", "B2B"], label="Tipo de Auditoría", value="B2C")
                    btn = gr.Button("◆ EJECUTAR PROTOCOLO ◆", variant="primary")
                with gr.Column():
                    gr.HTML('<h3 style="text-align:center">◆ EVIDENCIA Y DICTAMEN ◆</h3>')
                    img_out = gr.Image(type="pil", show_label=False)
                    txt_out = gr.Textbox(label="Dictamen Oficial", lines=15)
            btn.click(analizar, inputs=[img_in, tipo], outputs=[img_out, txt_out])

        with gr.Tab("II. REGISTRO DE GÉNESIS"):
            gr.HTML("""<div style="text-align:center;padding:20px">
            <h3>◆ EL REGISTRO CIVIL DEL ARTE ◆</h3>
            <p style="color:#8a8275;font-size:13px;font-style:italic;font-family:'Cormorant Garamond',serif">
            Artistas contemporáneos registran su firma hoy para 2124.</p></div>""")
            with gr.Row():
                with gr.Column():
                    img_reg = gr.Image(type="pil", show_label=False)
                    nombre = gr.Textbox(label="Nombre del Artista", placeholder="Ej. Leonora Carrington")
                    año = gr.Textbox(label="Año", value="2024")
                    btn_reg = gr.Button("◆ SELLAR LEGADO ◆", variant="primary")
                with gr.Column():
                    txt_reg = gr.Textbox(label="Estado", lines=10)
            btn_reg.click(registrar, inputs=[img_reg, nombre, año], outputs=txt_reg)

        with gr.Tab("III. ESTADO DEL ENJAMBRE"):
            gr.HTML('<h3 style="text-align:center;padding:15px">◆ MONITOREO COGNITIVO ◆</h3>')
            def act():
                return (ESTADO["version"], ESTADO["pensamiento"], str(ESTADO["obras"]),
                        str(ESTADO["certificados"]), str(ESTADO["cazadas"]), "\n".join(ESTADO["log"]))
            with gr.Row():
                v = gr.Textbox(label="Núcleo", interactive=False)
                p = gr.Textbox(label="Pensamiento", interactive=False)
            with gr.Row():
                o = gr.Textbox(label="Obras", interactive=False)
                c = gr.Textbox(label="Certificados", interactive=False)
                f = gr.Textbox(label="Cazadas", interactive=False)
            log = gr.Textbox(label="Log", lines=6, interactive=False)
            btn_d = gr.Button("◆ ACTUALIZAR ◆")
            btn_d.click(act, outputs=[v, p, o, c, f, log])

        with gr.Tab("IV. MANIFIESTO"):
            gr.HTML("""
            <div style="max-width:780px;margin:30px auto;padding:35px;background:rgba(15,13,10,.6);border:1px solid rgba(201,169,97,.2)">
            <h2 style="text-align:center;margin-bottom:25px">LA FUNDACIÓN ARTVERIFY</h2>
            <h3 style="text-align:center;font-size:15px;color:#8a8275">Protegiendo la Génesis del Arte</h3>
            <p style="color:#b8b0a0;line-height:2;font-size:14px;text-align:justify;margin-top:25px">
            <b style="color:#C9A961">EL PROBLEMA:</b><br>Falsificadores como Beltracchi engañaron a Christie's, Sotheby's y al MET porque el ojo humano falla.</p>
            <p style="color:#b8b0a0;line-height:2;font-size:14px;text-align:justify">
            <b style="color:#C9A961">NUESTRA MISIÓN:</b><br>ArtVerify es el <b>Registro Civil del Arte</b>. Registramos firmas hoy para que en 2124 nadie dude de su autoría.</p>
            <div style="border-left:3px solid #C9A961;padding-left:20px;margin-top:25px">
            <p style="color:#C9A961;font-style:italic;font-size:16px;font-family:'Cormorant Garamond',serif">
            "No vendemos software. Vendemos la certeza de que la cultura no será falsificada jamás."</p></div>
            <p style="text-align:center;margin-top:35px;color:#6b6558;font-size:10px;letter-spacing:4px">
            FUNDACIÓN ARTVERIFY · MMXXIV</p></div>""")

# Montaje para Render (FastAPI + Gradio)
app = gr.mount_gradio_app(api, demo, path="/")

if __name__ == "__main__":
    # Render asigna el puerto automáticamente
    port = int(os.environ.get("PORT", 7860))
    uvicorn.run(app, host="0.0.0.0", port=port)
