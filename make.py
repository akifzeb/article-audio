"""Record articles that have no audio yet. Reads the site's public posts from the WordPress.com API (Jetpack)."""
import html, json, os, subprocess, sys, time, urllib.request
from speech import paragraphs, speak
API = 'https://public-api.wordpress.com/rest/v1.1/sites/drakifkhan.com/posts/?number=100&order_by=modified&fields=ID,title,content,metadata'
have = set(open('have.txt').read().split())
with urllib.request.urlopen(API, timeout=60) as r: posts = json.load(r)['posts']
todo = []
for p in posts:
    want = next((m['value'] for m in (p.get('metadata') or []) if m['key'] == 'akl_want'), '')
    if '|' not in want: continue
    f, author = want.split('|', 1)
    if os.path.basename(f) == f and f.endswith('.mp3') and f not in have: todo.append((f, html.unescape(p['title']), author, p['content']))
print(len(posts), 'posts read,', len(todo), 'to record')
if '--list' in sys.argv or not todo: print([t[0] for t in todo][:20]); sys.exit()
from kokoro_onnx import Kokoro
k = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin'); start = time.time()
for f, title, author, body in todo:
    if time.time() - start > 2400: print('time is up, the rest next run'); break
    ps = paragraphs(body, title, author)
    if len(ps) < 3: print('nothing to read in', f); continue
    speak(k, ps, f, title, author)
    subprocess.run(['gh', 'release', 'upload', 'audio', f, '--clobber'], check=True)
    print('made', f, flush=True)
