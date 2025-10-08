# Teste unitário dentro do seu venv (salve como test_placa.py ou rode inline no REPL)
from main_client import normalize_by_position, is_valid_plate

tests = ["ABC1234", "ABC1D34", "DEF9G12", "OTM2X22", "OTM2022", "DOK2A20", "HQW5678", "QRT4E56",
         "BRASILOTM2X22BR", "URUGUAIABC1D34"]

for t in tests:
    norm = normalize_by_position(t)
    print(t, "=>", norm, "Válida?" , bool(norm and is_valid_plate(norm)))