#!/usr/bin/env python3
"""Резервна копія каталогу з Firestore у файл (лише каталог, без замовлень і даних клієнтів).
Запуск: python scripts/backup_catalog.py sync/serviceAccount.json backup/catalog.json"""
import sys, os, json
import firebase_admin
from firebase_admin import credentials, firestore
key, out = sys.argv[1], sys.argv[2]
firebase_admin.initialize_app(credentials.Certificate(key))
db = firestore.client()
meta = db.collection('catalog').document('meta').get().to_dict() or {}
items = []
for i in range(int(meta.get('parts', 0))):
    d = db.collection('catalog').document(f'c{i}').get()
    if d.exists: items += d.to_dict().get('items', [])
if not items: sys.exit('Каталог порожній — копію не збережено')
os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
json.dump(items, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'Збережено {len(items)} позицій у {out}')
