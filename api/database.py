import sqlite3
import os

def setup_database():
    # Garante que o caminho para o BD é relativo à localização do script
    db_path = os.path.join(os.path.dirname(__file__), 'database.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS placas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        placa TEXT NOT NULL UNIQUE,
        status TEXT NOT NULL CHECK(status IN ('AUTORIZADO', 'NAO_AUTORIZADO'))
    )
    ''')

    placas_iniciais = [
        ('ABC1234', 'AUTORIZADO'),
        ('ABC1B34', 'NAO_AUTORIZADO'),
        ('ABC1C34', 'AUTORIZADO'),
        ('ABC1D34', 'AUTORIZADO'),
        ('XYZ5678', 'NAO_AUTORIZADO'),
        ('DEF9G12', 'AUTORIZADO'),
        ('OTM2X22', 'AUTORIZADO'),
        ('OTM2022', 'NAO_AUTORIZADO'),
        ('DOK2A20', 'AUTORIZADO'),
        ('HQW5678', 'NAO_AUTORIZADO'),
        ('QRT4E56', 'AUTORIZADO')
    ]

    try:
        cursor.executemany('INSERT INTO placas (placa, status) VALUES (?, ?)', placas_iniciais)
        print("Dados iniciais inseridos com sucesso!")
    except sqlite3.IntegrityError:
        print("Dados iniciais já existem no banco.")

    conn.commit()
    conn.close()
    print(f"Banco de dados '{db_path}' configurado com sucesso.")

if __name__ == '__main__':
    setup_database()

# No terminal: python api/database.py
