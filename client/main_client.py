# /client/main_client.py - VERSÃO 3.0 com EasyOCR
import cv2
import requests
import serial
import time
import os
import easyocr # <-- NOVA BIBLIOTECA

# --- CONFIGURAÇÕES ---
# Adapte o caminho do Tesseract se quiser voltar a usar, mas não é mais necessário para o EasyOCR
# Windows: pytesseract.pytesseract.tesseract_cmd = r'C:\Users\x13238379\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
# macOS: # pytesseract.pytesseract.tesseract_cmd = "/opt/homebrew/bin/tesseract"

# --- URL DA API --- (ESSA LINHA É CRÍTICA, VERIFIQUE!)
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

# --- INICIALIZAR O EasyOCR ---
# 'en' para o alfabeto inglês/padrão. gpu=False para rodar na CPU (mais fácil)
print("Inicializando o EasyOCR... Isso pode levar um momento.")
reader = easyocr.Reader(['en'], gpu=False)
print("EasyOCR pronto.")

# --- FUNÇÕES ---

def extrair_texto_placa(plate_image):
    """Aplica o EasyOCR em uma imagem já recortada da placa."""
    
    # O EasyOCR lida bem com a imagem em tons de cinza diretamente
    cv2.imshow('Placa Recortada para OCR', plate_image) # Janela de depuração

    # readtext retorna uma lista de detecções: [ ([pontos_da_caixa], 'texto', confiança) ]
    results = reader.readtext(plate_image)
    
    texto_placa = ""
    for (bbox, text, prob) in results:
        texto_placa += text
    
    # Limpa o texto para garantir que apenas letras e números sejam enviados para a API
    placa_limpa = "".join(filter(str.isalnum, texto_placa)).upper()
    return placa_limpa

def enviar_comando_arduino(comando):
    """Envia um comando para o Arduino via porta serial."""
    try:
        with serial.Serial(PORTA_ARDUINO, VELOCIDADE_SERIAL, timeout=2) as ser:
            time.sleep(2)
            print(f"CLIENTE: Enviando comando '{comando}' para o Arduino...")
            ser.write(comando.encode('utf-8'))
            resposta = ser.readline().decode('utf-8').strip()
            print(f"ARDUINO: {resposta}")
    except serial.SerialException as e:
        print(f"CLIENTE: Erro ao comunicar com o Arduino: {e}")

# --- EXECUÇÃO PRINCIPAL ---
def main():
    if not os.path.exists(cascade_path):
        print(f"ERRO CRÍTICO: Não foi possível encontrar o arquivo do classificador em '{cascade_path}'")
        print("Por favor, baixe o 'haarcascade_russian_plate_number.xml' e coloque na pasta 'client'.")
        return

    cap = cv2.VideoCapture(FONTE_VIDEO)
    if not cap.isOpened():
        print("CLIENTE: Erro ao abrir a webcam.")
        return

    print("\n--- Cliente do Sistema de Controle de Cancela v3.0 (com EasyOCR) ---")
    print("Aponte a câmera para a placa. Um retângulo verde deve aparecer.")
    print("Pressione 'c' para capturar a placa dentro do retângulo.")
    print("Pressione 'q' para sair.")

    last_plate_roi = None 

    while True:
        ret, frame = cap.read()
        if not ret: break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        plates = plate_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30))

        for (x, y, w, h) in plates:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            last_plate_roi = gray[y:y+h, x:x+w]

        cv2.imshow('Detecção de Placa - Pressione "c"', frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        
        if key == ord('c'):
            print("\n-------------------------------------------")
            print("CLIENTE: Captura acionada!")
            
            if last_plate_roi is not None:
                placa = extrair_texto_placa(last_plate_roi)
                
                if len(placa) >= 6: # Ser um pouco mais flexível com o EasyOCR
                    print(f"CLIENTE: Placa detectada: {placa}. Consultando API...")
                    try:
                        response = requests.get(f"{API_URL}{placa}")
                        if response.status_code == 200:
                            status = response.json().get('status')
                            print(f"API: Resposta recebida -> Status: {status}")
                            if status == 'AUTORIZADO': enviar_comando_arduino('A')
                            else: enviar_comando_arduino('F')
                        elif response.status_code == 404:
                            print(f"API: Placa '{placa}' não cadastrada.")
                            enviar_comando_arduino('F')
                    except requests.exceptions.RequestException as e:
                        print(f"CLIENTE: ERRO AO CONECTAR-SE À API: {e}")
                else:
                    print(f"CLIENTE: Leitura da placa falhou ou inválida ('{placa}'). Tente novamente.")
                
                last_plate_roi = None 
            else:
                print("CLIENTE: Nenhuma placa estava sendo detectada no momento da captura.")

    cap.release()
    cv2.destroyAllWindows()
    print("CLIENTE: Sistema encerrado.")

if __name__ == "__main__":
    main()