import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI(
    title="API de Validação de Placas",
    description="API para verificar se uma placa de veículo tem acesso autorizado.",
    version="1.0.0"
)

DATABASE = os.path.join(os.path.dirname(__file__), 'database.db')


class PlacaStatus(BaseModel):
    placa: str
    status: str


def consultar_placa_no_banco(placa: str):
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM placas WHERE placa = ?", (placa,))
        resultado = cursor.fetchone()
        conn.close()
        return resultado[0] if resultado else None
    except sqlite3.Error as e:
        print(f"Erro no banco de dados: {e}")
        return None


@app.get("/verificar_placa/{placa}", response_model=PlacaStatus)
def verificar_placa(placa: str):
    """
    Verifica o status de uma placa no banco de dados.
    """
    status = consultar_placa_no_banco(placa.upper())

    if status:
        return PlacaStatus(placa=placa, status=status)
    else:
        raise HTTPException(status_code=404, detail="Placa não encontrada")


@app.get("/")
def root():
    return {"message": "API de Validação de Placas está online."}

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="127.0.0.1", port=8000)

# No terminal (que será Servidor): uvicorn api.main:app --reload