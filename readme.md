# BAI Integration Service: Salem

Nimmt Daten des BAI-Clients unter `http://localhost:5001/api/ingest` an und speichert sie
in der lokalen MongoDB (`BAI_PROD_DB_SALEM`). Konfiguration in `.env`.

Grundregel: `200` mit `Data stored` gibt es nur, wenn alles gespeichert ist. Sonst kommt
`500`, es bleibt nichts zurück, und der BAI-Client quittiert die Lieferung nicht.

## Als Dienst einrichten (nssm, Admin-PowerShell)

Voraussetzung: Python 3.13 und MongoDB als Dienst `MongoDB`.

    $app = 'C:\bai_integration_service_salem'
    & 'C:\Program Files\Python313\python.exe' -m venv "$app\.venv"
    & "$app\.venv\Scripts\python.exe" -m pip install -r "$app\requirements.txt"
    nssm install BAI_Hub_DRN_C149_SALEM "$app\.venv\Scripts\python.exe" main.py
    nssm set BAI_Hub_DRN_C149_SALEM AppDirectory $app
    nssm set BAI_Hub_DRN_C149_SALEM DependOnService MongoDB
    Start-Service BAI_Hub_DRN_C149_SALEM

## Test

Läuft gegen die lokale MongoDB in der Datenbank `BAI_TEST_CLAUDE`, die danach gelöscht wird:

    .venv\Scripts\python.exe tests\salem_test.py .

## Monitoring

`BAI_Monitor.ps1` zeigt über ein Menü Datensätze pro Tabelle, letzte Lieferungen, Dienste und
Fehler. Das Skript liest nur. Start, auch als Ziel einer Desktop-Verknüpfung:

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\bai_integration_service_salem\BAI_Monitor.ps1
