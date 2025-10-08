# /client/main_client.py - VERSÃO 3.1.1 (Compat 3.8+ e fallback allowlist)
import cv2
import requests
import serial
import time
import os
import re
import numpy as np
from typing import Optional  # <<< compat 3.8+
import easyocr


# --- URL DA API ---
API_URL = "http://127.0.0.1:8000/verificar_placa/"

# --- CONFIGURAÇÕES DO ARDUINO E CÂMERA ---
# Adapte a porta para o seu sistema operacional
PORTA_ARDUINO = 'COM3' # Para Windows
# PORTA_ARDUINO = '/dev/cu.usbmodem1101' # Para macOS
VELOCIDADE_SERIAL = 9600
FONTE_VIDEO = 0

# --- CARREGAR O CLASSIFICADOR HAAR CASCADE ---
cascade_path = os.path.join(os.path.dirname(__file__), 'haarcascade_russian_plate_number.xml')
plate_cascade = cv2.CascadeClassifier(cascade_path)

# --- PADRÕES DE PLACA (BRASIL) ---
PLATE_PATTERNS = [
    re.compile(r'^[A-Z]{3}[0-9][A-Z][0-9]{2}$'),  # Mercosul: LLLNLNN (ABC1D34)
    re.compile(r'^[A-Z]{3}[0-9]{4}$'),            # Antiga:   LLLNNNN  (ABC1234)
]

# Mapeamentos para corrigir confusões comuns do OCR por posição
TO_DIGIT  = {'O':'0','D':'0','I':'1','L':'1','Z':'2','S':'5','B':'8','G':'6','Q':'0','A':'4'}
TO_LETTER = {'0':'O','1':'I','2':'Z','5':'S','8':'B','6':'G','4':'A','7':'T','3':'E','9':'G'}

def is_valid_plate(plate: str) -> bool:
    return any(p.match(plate) for p in PLATE_PATTERNS)

def normalize_by_position(text: str) -> Optional[str]:
    """
    Normaliza um texto candidato para LLLNLNN (Mercosul) ou LLLNNNN (Antiga).
    Retorna placa válida (7 chars) ou None.
    """
    t = re.sub(r'[^A-Z0-9]', '', text.upper())
    if len(t) != 7:
        return None

    chars = list(t)

    # 1) Tentar Mercosul: LLLNLNN
    m = chars[:]
    for i in (3, 5, 6):  # dígitos
        if not m[i].isdigit():
            m[i] = TO_DIGIT.get(m[i], m[i])
    for i in (0, 1, 2, 4):  # letras
        if not m[i].isalpha():
            m[i] = TO_LETTER.get(m[i], m[i])
    m_str = ''.join(m)
    if is_valid_plate(m_str):
        return m_str

    # 2) Tentar Antiga: LLLNNNN
    a = chars[:]
    for i in (3, 4, 5, 6):  # dígitos
        if not a[i].isdigit():
            a[i] = TO_DIGIT.get(a[i], a[i])
    for i in (0, 1, 2):  # letras
        if not a[i].isalpha():
            a[i] = TO_LETTER.get(a[i], a[i])
    a_str = ''.join(a)
    if is_valid_plate(a_str):
        return a_str

    return None

def preprocess_roi(bgr_or_gray):
    """
    Preprocessa o ROI:
    - Remove ~30% do topo (faixa azul com 'BRASIL/URUGUAI')
    - Filtro bilateral + limiar adaptativo + fechamento morfológico
    Retorna imagem binária.
    """
    if len(bgr_or_gray.shape) == 3:
        gray = cv2.cvtColor(bgr_or_gray, cv2.COLOR_BGR2GRAY)
    else:
        gray = bgr_or_gray

    h, w = gray.shape[:2]
    top_cut = int(0.30 * h)
    bottom_cut = int(0.95 * h)
    if bottom_cut - top_cut >= 15:
        gray = gray[top_cut:bottom_cut, :]

    gray = cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)

    thr = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 31, 10
    )

    kernel = np.ones((2, 2), np.uint8)
    proc = cv2.morphologyEx(thr, cv2.MORPH_CLOSE, kernel, iterations=1)
    return proc
# --- INICIALIZAR O EasyOCR ---
print("Inicializando o EasyOCR... Isso pode levar um momento.")
reader = easyocr.Reader(['en'], gpu=False)
print("EasyOCR pronto.")

def _readtext_with_allowlist(reader, image):
    """Tenta usar allowlist; se a versão do EasyOCR não suportar, faz fallback sem allowlist."""
    try:
        return reader.readtext(
            image, detail=1,
            allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
            paragraph=False,
            rotation_info=[0]
        )
    except TypeError:
        # Versão antiga do EasyOCR sem allowlist/rotation_info
        return reader.readtext(image, detail=1, paragraph=False)

def extrair_texto_placa(plate_image) -> str:
    """
    Aplica OCR no ROI e retorna uma placa válida normalizada (7 chars) ou ''.
    """
    proc = preprocess_roi(plate_image)
    cv2.imshow('Placa Recortada (Processada)', proc)  # depuração

    results = _readtext_with_allowlist(reader, proc)

    candidates = []

    for det in results:
        # Compatibilidade com diferentes formatos de retorno do EasyOCR
        if len(det) == 3:
            bbox, text, prob = det
        else:
            bbox, text = det[0], det[1]
            prob = 0.5

        cleaned = re.sub(r'[^A-Z0-9]', '', text.upper())
        if not cleaned:
            continue

        tried = set()
        if len(cleaned) == 7:
            tried.add(cleaned)
        if len(cleaned) > 7:
            for i in range(len(cleaned) - 6):
                tried.add(cleaned[i:i+7])

        for s in tried:
            norm = normalize_by_position(s)
            if norm and is_valid_plate(norm):
                candidates.append((norm, prob))

    if not candidates:
        return ''

    candidates.sort(key=lambda x: x[1], reverse=True)
    return candidates[0][0]

def enviar_comando_arduino(comando):
    try:
        with serial.Serial(PORTA_ARDUINO, VELOCIDADE_SERIAL, timeout=2) as ser:
            time.sleep(2)
            print(f"CLIENTE: Enviando comando '{comando}' para o Arduino...")
            ser.write(comando.encode('utf-8'))
            resposta = ser.readline().decode('utf-8').strip()
            print(f"ARDUINO: {resposta}")
    except serial.SerialException as e:
        print(f"CLIENTE: Erro ao comunicar com o Arduino: {e}")

def main():
    if not os.path.exists(cascade_path):
        print(f"ERRO CRÍTICO: Não foi possível encontrar o arquivo do classificador em '{cascade_path}'")
        print("Por favor, baixe o 'haarcascade_russian_plate_number.xml' e coloque na pasta 'client'.")
        return

    cap = cv2.VideoCapture(FONTE_VIDEO)
    if not cap.isOpened():
        print("CLIENTE: Erro ao abrir a webcam.")
        return

    print("\n--- Cliente do Sistema de Controle de Cancela v3.1.1 (EasyOCR + Regex) ---")
    print("Aponte a câmera para a placa. Um retângulo verde deve aparecer.")
    print("Pressione 'c' para capturar a placa dentro do retângulo.")
    print("Pressione 'q' para sair.")

    last_plate_roi = None

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        plates = plate_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=4, minSize=(60, 20)
        )

        for (x, y, w, h) in plates:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

            # ROI apertado para evitar moldura externa
            inset = int(0.06 * min(w, h))
            x0 = max(x + inset, 0)
            y0 = max(y + inset, 0)
            x1 = min(x + w - inset, frame.shape[1])
            y1 = min(y + h - inset, frame.shape[0])
            roi_tight = frame[y0:y1, x0:x1]

            last_plate_roi = roi_tight

        cv2.imshow('Detecção de Placa - Pressione "c"', frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

        if key == ord('c'):
            print("\n-------------------------------------------")
            print("CLIENTE: Captura acionada!")

            if last_plate_roi is not None:
                placa = extrair_texto_placa(last_plate_roi)

                if placa:
                    print(f"CLIENTE: Placa validada localmente: {placa}. Consultando API...")
                    try:
                        response = requests.get(f"{API_URL}{placa}", timeout=5)
                        if response.status_code == 200:
                            status = response.json().get('status')
                            print(f"API: Resposta recebida -> Status: {status}")
                            if status == 'AUTORIZADO':
                                enviar_comando_arduino('A')
                            else:
                                enviar_comando_arduino('F')
                        elif response.status_code == 404:
                            print(f"API: Placa '{placa}' não cadastrada.")
                            enviar_comando_arduino('F')
                        else:
                            print(f"API: Status HTTP inesperado: {response.status_code}")
                    except requests.exceptions.RequestException as e:
                        print(f"CLIENTE: ERRO AO CONECTAR-SE À API: {e}")
                else:
                    print("CLIENTE: Leitura da placa falhou ou não corresponde ao padrão. Tente novamente.")

                last_plate_roi = None
            else:
                print("CLIENTE: Nenhuma placa estava sendo detectada no momento da captura.")

    cap.release()
    cv2.destroyAllWindows()
    print("CLIENTE: Sistema encerrado.")

if __name__ == "__main__":
    main()