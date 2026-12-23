# BAI-Monitor Salem: liest nur, ändert nichts.
param([string]$Auswahl, [string]$Python = 'C:\bai_integration_service_salem\.venv\Scripts\python.exe')

$Host.UI.RawUI.WindowTitle = 'BAI-Monitor Salem'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
$env:PYTHONIOENCODING = 'utf-8'

$code = @'
import sys
import pymongo
SYSTEM = ('SCHEMAS', 'bai_metric', 'ping')
d = pymongo.MongoClient('mongodb://127.0.0.1:27017/', serverSelectionTimeoutMS=4000)['BAI_PROD_DB_SALEM']

def zeit(x):
    return str(x)[:19] if x else '-'

def tabellen():
    return [c for c in sorted(d.list_collection_names()) if c not in SYSTEM]

def main(cmd, *a):
    if cmd == 'tabellen':
        print('\n'.join(tabellen()))
    elif cmd == 'uebersicht':
        print('Tabelle'.ljust(30) + 'Datensaetze'.rjust(12) + '   Letzter Eingang')
        summe = 0
        for c in tabellen():
            n = d[c].estimated_document_count()
            summe += n
            letzter = d[c].find_one(sort=[('_id', -1)]) or {}
            print(c.ljust(30) + str(n).rjust(12) + '   ' + zeit(letzter.get('__ingest_timestamp')))
        print('Summe'.ljust(30) + str(summe).rjust(12))
    elif cmd == 'lieferungen':
        print('Zeitpunkt'.ljust(22) + 'Tabelle'.ljust(30) + 'Saetze'.rjust(8))
        for x in d['bai_metric'].find({'collection': {'$ne': 'ping'}}).sort('timestamp', -1).limit(int(a[0])):
            print(zeit(x['timestamp']).ljust(22) + x['collection'].ljust(30) + str(x['total_items']).rjust(8))
    elif cmd == 'saetze':
        for x in d[a[0]].find().sort('_id', -1).limit(int(a[1])):
            print('-' * 60)
            for k, v in x.items():
                if k != '_id' and v not in ('', None):
                    print('  ' + k.ljust(26) + (zeit(v) if k == '__ingest_timestamp' else str(v)))

try:
    main(*sys.argv[1:])
except pymongo.errors.PyMongoError as e:
    print('MongoDB nicht erreichbar oder Abfrage fehlgeschlagen: ' + str(e)[:200])
'@

function Db { $code | & $Python - @args }
function Titel($t) { Write-Host "`n=== $t ===" -ForegroundColor Cyan }

function Dienste {
  Titel 'Dienste'
  foreach ($n in 'BAI_Host_DRN_C149_SALEM','BAI_Hub_DRN_C149_SALEM','MongoDB') {
    $s = Get-Service $n -ErrorAction SilentlyContinue
    if ($s -and $s.Status -eq 'Running') { Write-Host ('  {0,-28} läuft' -f $n) -ForegroundColor Green }
    else { Write-Host ('  {0,-28} {1}' -f $n, $(if ($s) { "LÄUFT NICHT ($($s.Status))" } else { 'NICHT GEFUNDEN' })) -ForegroundColor Red }
  }
  $e = Get-WinEvent -FilterHashtable @{LogName='Dorner BAI-Client'} -MaxEvents 200 -ErrorAction SilentlyContinue |
       Where-Object Message -match 'Hole Daten vom Server' | Select-Object -First 1
  Write-Host ('  Letzte Abfrage beim BAI-Server: ' + $(if ($e) { $e.TimeCreated.ToString('dd.MM.yyyy HH:mm:ss') } else { 'nicht gefunden' }))
}

function Fehler {
  Titel 'Letzte 10 Fehler und Warnungen des Clients'
  $e = @(Get-WinEvent -FilterHashtable @{LogName='Dorner BAI-Client'; Level=1,2,3} -MaxEvents 10 -ErrorAction SilentlyContinue)
  if (-not $e.Count) { Write-Host '  Keine gefunden.' -ForegroundColor Green }
  foreach ($x in $e) {
    $m = $x.Message -replace '\s+', ' '
    Write-Host ('  {0:dd.MM.yyyy HH:mm:ss}  {1}' -f $x.TimeCreated, $m.Substring(0, [Math]::Min(220, $m.Length)))
  }
}

function Saetze {
  $t = @(Db tabellen)
  Titel 'Tabelle wählen'
  for ($i = 0; $i -lt $t.Count; $i++) { Write-Host ('  {0,2}  {1}' -f ($i + 1), $t[$i]) }
  $n = 0
  if (-not [int]::TryParse((Read-Host 'Nummer'), [ref]$n) -or $n -lt 1 -or $n -gt $t.Count) { Write-Host 'Ungültige Nummer.' -ForegroundColor Yellow; return }
  Titel "Die letzten 3 Datensätze: $($t[$n - 1])"
  Db saetze $t[$n - 1] 3
}

function Live {
  while ($true) {
    Clear-Host
    Write-Host ('Live-Ansicht, Stand {0:HH:mm:ss}. Aktualisiert alle 30 Sekunden, beliebige Taste beendet.' -f (Get-Date))
    Dienste
    Titel 'Letzte 5 Lieferungen'; Db lieferungen 5
    Titel 'Übersicht'; Db uebersicht
    for ($i = 0; $i -lt 150; $i++) { if ([Console]::KeyAvailable) { [void][Console]::ReadKey($true); return }; Start-Sleep -Milliseconds 200 }
  }
}

function Zeige($w) {
  switch ($w) {
    '1' { Titel 'Übersicht pro Tabelle'; Db uebersicht }
    '2' { Titel 'Letzte 20 Lieferungen'; Db lieferungen 20 }
    '3' { Saetze }
    '4' { Dienste }
    '5' { Fehler }
    '6' { Live }
    default { Write-Host 'Bitte 1 bis 6 oder 0 eingeben.' -ForegroundColor Yellow }
  }
}

if ($Auswahl) { Zeige $Auswahl; return }
while ($true) {
  Clear-Host
  Write-Host 'BAI-Monitor Salem' -ForegroundColor Cyan
  Write-Host @'

  1  Übersicht pro Tabelle
  2  Letzte Lieferungen
  3  Letzte Datensätze einer Tabelle ansehen
  4  Dienste und letzte Abfrage
  5  Fehler und Warnungen
  6  Live-Ansicht
  0  Beenden

'@
  $w = (Read-Host 'Auswahl').Trim()
  if ($w -eq '0') { return }
  Zeige $w
  if ($w -ne '6') { [void](Read-Host "`nEnter für Menü") }
}
