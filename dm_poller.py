"""Instagram comment -> private reply DM with Coupang Partners link.

Usage: IG_TOKEN=... python3 dm_poller.py [--dry-run]
Reads posts from the last 8 days, finds comments containing a keyword,
and sends one private reply per comment (Instagram allows only one, within 7 days).
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

IG = '17841424364517505'
G = 'https://graph.facebook.com/v21.0/'
TOKEN = os.environ['IG_TOKEN']
DRY = '--dry-run' in sys.argv

LINKS = {
    '산타': ('벽타는 산타 장식', 'https://link.coupang.com/a/jox9BOkAeq', ''),
    '밀대': ('스프레이 밀대', 'https://link.coupang.com/a/joGKxS9myi', ''),
    '매트': ('규조토 발매트', 'https://link.coupang.com/a/joGNGiH7ym', ''),
    '집게': ('앞머리 볼륨 집게', 'https://link.coupang.com/a/joHDNrjfEa', ''),
    '세제': ('캡슐 세탁세제', 'https://link.coupang.com/a/joHGwKrR1g', ''),
    '저울': ('주방저울', 'https://link.coupang.com/a/joHQKJOufk', ''),
    '욕실화': ('미끄럼방지 욕실화', 'https://link.coupang.com/a/joHRH9WfsG', '사이즈 옵션 꼭 확인하세요!'),
    '우산': ('자석 우산꽂이', 'https://link.coupang.com/a/joHRSSUiWW', '자석이 붙는 철제 문에서 사용해 주세요!'),
    '거름망': ('배수구 거름망', 'https://link.coupang.com/a/joHR3zxrFc', '주문 전에 배수구 크기 꼭 확인하세요!'),
}

def get(path, **q):
    q['access_token'] = TOKEN
    with urllib.request.urlopen(G + path + '?' + urllib.parse.urlencode(q), timeout=30) as r:
        return json.load(r)

def send(comment_id, text):
    body = json.dumps({'recipient': {'comment_id': comment_id}, 'message': {'text': text}}).encode()
    req = urllib.request.Request(G + IG + '/messages?access_token=' + urllib.parse.quote(TOKEN),
                                 data=body, headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return True, json.load(r)
    except urllib.error.HTTPError as e:
        return False, json.loads(e.read() or b'{}')

def main():
    since = datetime.now(timezone.utc) - timedelta(days=7)
    media = get(IG + '/media', fields='id,timestamp,caption', limit=50).get('data', [])
    sent = skipped = failed = 0
    for m in media:
        if datetime.strptime(m['timestamp'], '%Y-%m-%dT%H:%M:%S%z') < since - timedelta(days=1):
            continue
        comments = get(m['id'] + '/comments', fields='id,text,username,timestamp', limit=100).get('data', [])
        for c in comments:
            ts = datetime.strptime(c['timestamp'], '%Y-%m-%dT%H:%M:%S%z')
            if ts < since or c.get('username') == 'saletem_official':
                continue
            text = c.get('text', '').replace(' ', '')
            kw = next((k for k in sorted(LINKS, key=len, reverse=True) if k in text), None)
            if not kw:
                continue
            name, link, tip = LINKS[kw]
            msg = f'안녕하세요! 요청하신 {name} 구매 링크예요 😊\n👉 {link}\n'
            if tip:
                msg += f'\n{tip}\n'
            msg += '\n(쿠팡 파트너스 활동으로 일정액의 수수료를 받을 수 있어요)'
            if DRY:
                print('DRY', c['id'], c.get('username'), kw); continue
            ok, res = send(c['id'], msg)
            if ok:
                sent += 1; print('SENT', c['id'], c.get('username'), kw)
            else:
                err = res.get('error', {})
                # already replied / outside window -> not an error worth reporting
                if err.get('error_subcode') == 2534023 or err.get('code') in (10, 551) or 'already' in json.dumps(err).lower():
                    skipped += 1; print('SKIP', c['id'], err.get('message'))
                else:
                    failed += 1; print('FAIL', c['id'], json.dumps(err, ensure_ascii=False))
            time.sleep(1)
    print(f'RESULT sent={sent} skipped={skipped} failed={failed}')

if __name__ == '__main__':
    main()
