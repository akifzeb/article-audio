"""Record the articles in backlog.json, split over parallel workers: python backlog.py <worker> <workers>"""
import json, os, subprocess, sys, time
from kokoro_onnx import Kokoro
from speech import speak
me, n = int(sys.argv[1]), int(sys.argv[2])
have = set(open('have.txt').read().split())
k = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin'); start = time.time()
for i, x in enumerate(json.load(open('backlog.json'))):
    if i % n != me or x['file'] in have: continue
    if time.time() - start > 9000: break
    speak(k, x['say'], x['file'], x['title'], x['author'])
    subprocess.run(['gh', 'release', 'upload', 'audio', x['file'], '--clobber'], check=True)
    print('made', x['file'], flush=True)
