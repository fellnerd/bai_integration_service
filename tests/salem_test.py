# Test gegen die echte MongoDB, eigene Testdatenbank, wird danach geloescht
import os, sys, logging
sys.path.insert(0, sys.argv[1])
DB = 'BAI_TEST_CLAUDE'
os.environ.update(MONGO_URI='mongodb://127.0.0.1:27017/?w=1&journal=true', DATABASE_NAME=DB, DEBUG='False')
import main, pymongo
logging.disable(logging.CRITICAL)
db = pymongo.MongoClient('mongodb://127.0.0.1:27017/')
bad = 0
def n(c): return db[DB][c].count_documents({})
def check(name, ok):
    global bad
    bad += not ok
    print(('OK     ' if ok else 'FEHLER ') + name)
db.drop_database(DB)
try:
    c = main.app.test_client()
    p = lambda j: c.post('/api/ingest', json=j)
    r = p({'Ls': [{'Nr': 1}, {'Nr': 2}]}); check('Liste gespeichert', r.status_code == 200 and b'Data stored' in r.data and n('Ls') == 2)
    r = p({'Ls': {'Nr': 3, 'Pos': {'A': 1}}}); check('Einzelsatz gespeichert', r.status_code == 200 and n('Ls') == 3)
    r = p({'Ls': [{'Nr': 4}], 'Kd': [{'K': 1}], 'Version': '7'}); check('alle Kategorien + Attribut', r.status_code == 200 and (n('Ls'), n('Kd'), n('ROOT_ATTRIBUTES')) == (4, 1, 1))
    r = p({'Ls': [{'Nr': 5}], 'x$y..': [{'K': 1}]}); check('Teilfehler: 500 und nichts bleibt', r.status_code == 500 and b'Data stored' not in r.data and n('Ls') == 4)
    for name, j in [('leere Liste', {'Ls': []}), ('null', {'Ls': None}), ('leer', {}), ('Text', 'abc')]:
        r = p(j); check(name + ' -> 500', r.status_code == 500 and n('Ls') == 4)
    r = c.post('/api/ingest', data='{kaputt', content_type='application/json'); check('kaputtes JSON -> 500', r.status_code == 500)
    a = main.create_app({'MONGO_URI': 'mongodb://127.0.0.1:1/?serverSelectionTimeoutMS=800'}).test_client()
    r = a.post('/api/ingest', json={'Ls': [{'Nr': 9}]}); check('MongoDB aus -> 500', r.status_code == 500 and b'Data stored' not in r.data)
finally:
    db.drop_database(DB)
print('TESTS OK' if not bad else 'TESTS FEHLER')
sys.exit(1 if bad else 0)
