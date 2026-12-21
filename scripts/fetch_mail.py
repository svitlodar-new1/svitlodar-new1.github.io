#!/usr/bin/env python3
"""Забирає з Gmail свіжі вигрузки залишків із 1С (листи з вкладеннями xls/xlsx) і кладе їх у sync/ao.xls та sync/le.xls.
Змінні середовища (на GitHub вони зберігаються в Settings -> Secrets):
  GMAIL_USER          пошта, куди 1С шле звіти (svitlodarlutsk@gmail.com)
  GMAIL_APP_PASSWORD  «пароль застосунку» Google (НЕ звичайний пароль пошти)
  ALLOWED_SENDERS     з яких адрес приймати листи, через кому (адреса, з якої 1С шле звіти)
  REQUIRE_AUTH        1 (за замовчуванням): приймати лише листи, що пройшли перевірку DKIM/SPF; 0 — вимкнути
Файл вважається звітом по АО або ЛЕ за назвою вкладення чи темою листа: у ній має бути слово «АО» або «ЛЕ»."""
import os, re, sys, imaplib, email, datetime
from email.header import decode_header, make_header
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = r'a-zа-яіїєґ'
PAT = {'ao': re.compile(rf'(?<![{L}])(ао|ao)(?![{L}])'), 'le': re.compile(rf'(?<![{L}])(ле|le)(?![{L}])')}

def dec(s): return str(make_header(decode_header(s or '')))
def classify(text):
    t = text.lower()
    hit = [k for k, p in PAT.items() if p.search(t)]
    return hit[0] if len(hit) == 1 else None

def collect(M, allowed, require_auth, days=7):
    M.select('INBOX', readonly=True)
    since = (datetime.date.today() - datetime.timedelta(days=days)).strftime('%d-%b-%Y')
    typ, data = M.search(None, 'SINCE', since)
    ids = data[0].split()[::-1]          # від найновіших
    found = {}                            # 'ao'/'le' -> (ім'я, байти)
    for i in ids:
        if len(found) == 2: break
        typ, d = M.fetch(i, '(RFC822)')
        msg = email.message_from_bytes(d[0][1])
        sender = (email.utils.parseaddr(dec(msg.get('From')))[1] or '').lower()
        if allowed and sender not in allowed: continue
        if require_auth:
            ar = (msg.get('Authentication-Results') or '').lower()
            if 'dkim=pass' not in ar and 'spf=pass' not in ar: continue
        subj = dec(msg.get('Subject'))
        for part in msg.walk():
            fn = part.get_filename()
            if not fn: continue
            fn = dec(fn)
            if not fn.lower().endswith(('.xls', '.xlsx')): continue
            kind = classify(fn) or classify(subj)
            if kind and kind not in found:
                found[kind] = (fn, part.get_payload(decode=True))
    return found

def main():
    user, pwd = os.environ.get('GMAIL_USER'), os.environ.get('GMAIL_APP_PASSWORD')
    if not user or not pwd: sys.exit('Не задано GMAIL_USER / GMAIL_APP_PASSWORD')
    allowed = {x.strip().lower() for x in os.environ.get('ALLOWED_SENDERS', '').split(',') if x.strip()}
    if not allowed: sys.exit('Не задано ALLOWED_SENDERS: вкажіть адресу, з якої 1С надсилає звіти (захист від чужих листів)')
    M = imaplib.IMAP4_SSL('imap.gmail.com'); M.login(user, pwd)
    found = collect(M, allowed, os.environ.get('REQUIRE_AUTH', '1') != '0')
    M.logout()
    missing = [k for k in ('ao', 'le') if k not in found]
    if missing: sys.exit('У пошті за останні 7 днів не знайдено звіт(и): ' + ', '.join(m.upper() for m in missing) + '. Перевірте розсилку з 1С.')
    os.makedirs(os.path.join(BASE, 'sync'), exist_ok=True)
    for k, (fn, b) in found.items():
        for ext in ('.xls', '.xlsx'):
            old = os.path.join(BASE, 'sync', k + ext)
            if os.path.exists(old): os.remove(old)
        ext = '.xlsx' if fn.lower().endswith('.xlsx') else '.xls'
        open(os.path.join(BASE, 'sync', k + ext), 'wb').write(b)
        print(f'{k.upper()}: {fn} ({len(b)//1024} КБ)')
if __name__ == '__main__': main()
