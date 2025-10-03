# test_cv2.py
import cv2

print("Tentando abrir a webcam...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Erro: Não foi possível abrir a webcam.")
else:
    print("Webcam aberta com sucesso! Pressione 'q' para fechar.")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        cv2.imshow("Teste de Webcam", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()