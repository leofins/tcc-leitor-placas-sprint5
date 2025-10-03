#include <Servo.h>

Servo cancelaServo;

const int pinoServo = 9;
const int anguloFechado = 0;
const int anguloAberto = 90;

void setup() {
  Serial.begin(9600);
  cancelaServo.attach(pinoServo);
  cancelaServo.write(anguloFechado);
  Serial.println("Sistema de Cancela Pronto.");
}

void loop() {
  if (Serial.available() > 0) {
    char comando = Serial.read();

    if (comando == 'A') {
      Serial.println("Comando 'Abrir' recebido. Abrindo cancela.");
      cancelaServo.write(anguloAberto);
      delay(4000); // Mantém aberta por 4 segundos
      cancelaServo.write(anguloFechado);
      Serial.println("Cancela fechada.");
    }
    else if (comando == 'F') {
      Serial.println("Comando 'Falha/Não autorizado' recebido. Cancela permanece fechada.");
    }
  }
}