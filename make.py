"""Make audio for articles that have none yet, and leave the MP3s in ./out. Standard use: python make.py <list-url> [limit]"""
import json, os, re, sys, time, urllib.request
from speech import paragraphs, speak
url, limit = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40
have = set(open('have.txt').read().split()) if os.path.exists('have.txt') else set()
r = urllib.request.Request(url, headers={'User-Agent': 'article-audio-job'})
for wait in (30, 90, 0):
    with urllib.request.urlopen(r, timeout=60) as a: body = a.read().decode('utf-8', 'replace')
    try: items = json.loads(body); break
    except ValueError:
        print('The site did not send the list. Status', a.status, a.headers.get('Content-Type'), a.headers.get('Server'), repr(re.sub(r'\s+', ' ', body)[:400]))
        if not wait: sys.exit(1)
        time.sleep(wait)
todo = [x for x in items if x['file'] not in have][:limit]
print(len(todo), 'to make')
os.makedirs('out', exist_ok=True)
if todo:
    from kokoro_onnx import Kokoro
    k = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin')
    start = time.time()
    for x in todo:
        if time.time() - start > 2400: print('time is up, the rest next run'); break
        ps = paragraphs(x['html'], x['title'], x['author'])
        if len(ps) < 3: print('skipped', x['file']); continue
        speak(k, ps, os.path.join('out', os.path.basename(x['file'])), x['title'], x['author'])
        print('made', x['file'], sum(len(t) for _, t in ps), 'characters')
