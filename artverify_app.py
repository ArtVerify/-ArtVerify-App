def bot_agente(artista):
    # LISTA BLANCA GLOBAL: Museos, Subastas y Archivos de Arte
    fuentes_oficiales = [
        # Museos de EE.UU.
        "site:metmuseum.org", "site:moma.org", "site:getty.edu", "site:nga.gov", "site:artic.edu",
        # Museos de Europa
        "site:louvre.fr", "site:rijksmuseum.nl", "site:tate.org.uk", "site:nationalgallery.org.uk",
        "site:museodelprado.es", "site:uffizi.it", "site:musee-orsay.fr", "site:smb.museum",
        # Museos de México y Latam
        "site:museoamparo.org", "site:munal.org.mx", "site:muac.unam.mx", "site:malba.org.ar",
        # Casas de Subastas de Élite
        "site:christies.com", "site:sothebys.com", "site:phillips.com", "site:bonhams.com",
        # Archivos y Bibliotecas de Arte
        "site:archive.org", "site:metmuseum.org/art/collection", "site:artic.edu/artworks"
    ]
    
    try:
        with DDGS() as ddgs:
            # Construimos la consulta para que busque solo en esas fuentes
            query = f"{artista} signature ({' OR '.join(fuentes_oficiales)})"
            time.sleep(1.5) 
            res = list(ddgs.images(keywords=query, max_results=5))
            
            for r in res:
                url = r.get('image')
                if not url: continue
                
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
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
                    return {"artista": artista, "vector": vector, "fuente": url}
    except:
        pass
    return None
