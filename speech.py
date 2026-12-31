"""Turn an article's HTML into clean paragraphs for reading aloud, and into an MP3."""
import re, subprocess, tempfile, os
from bs4 import BeautifulSoup

SKIP_TAGS = ['script','style','svg','figure','table','sup','iframe','video','audio','form','button','aside','code','pre','noscript','header']
SKIP_CLASS = re.compile(r'akj-|akrat-|akif-cards|sharedaddy|jp-relatedposts|wp-block-embed|wp-block-buttons')
STOP = re.compile(r'^(references|bibliography|notes|further reading|sources|works cited|level of this article|cite this article)\W*$', re.I)
NONLATIN = re.compile(r'[\u0590-\u08ff\u0900-\u0dff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\ufb50-\ufeff]+')
# How to say things the voice model gets wrong. Extend as needed.
SAY = [(r'\bRSOP\b','R S O P'), (r'\bIVC\b','I V C'), (r'\be\.g\.,?','for example,'), (r'\bi\.e\.,?','that is,'),
       (r'\bet al\.','and others'), (r'\bvs?\.(?=\s)','versus'), (r'\bpp?\.\s*(?=\d)','page '), (r'&','and')]

def clean(t):
    t = NONLATIN.sub(' ', t)
    t = re.sub(r'https?://\S+|\bwww\.\S+|\S+@\S+\.\w+', ' ', t)
    t = re.sub(r'\[\s*\d[\d\s,;–-]*\]', ' ', t)                                 # [1], [2, 3]
    t = re.sub(r'\((?:see |cf\. |e\.g\.,? )?[^()]{0,160}?\b(?:1[5-9]|20)\d\d[a-z]?(?:, pp?\. ?[\d–-]+)?\)',
               lambda m: ' ' if re.search(r'[A-Z][^()]*,\s*(?:1[5-9]|20)\d\d', m[0]) and not re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\b', m[0]) else m[0], t)
    for a, b in SAY: t = re.sub(a, b, t)
    t = re.sub(r'\(\s*[,;.]*\s*\)', ' ', t)
    t = re.sub(r'\s+', ' ', t)
    return re.sub(r'\s+([,.;:!?])', r'\1', t).strip()

def paragraphs(content_html, title, author):
    s = BeautifulSoup(content_html, 'html.parser')
    for x in s.find_all(SKIP_TAGS): x.decompose()
    for x in s.find_all(class_=SKIP_CLASS):
        if not x.decomposed: x.decompose()
    for x in s.find_all('br'): x.replace_with(' ')
    out = [('h', clean(title).rstrip('.') + '.'), ('h', 'By ' + clean(author) + '.')]
    for el in s.find_all(['p','h1','h2','h3','h4','h5','li','blockquote']):
        if el.name in ('li','blockquote') and el.find(['p','li']): continue
        raw = el.get_text(' ', strip=False)
        raw = re.sub(r'\s+', ' ', raw).strip()
        head = el.name[0] == 'h' and el.name != 'header'
        if STOP.match(raw): break
        if head: raw = re.sub(r'^\d+(\.\d+)*\.?\s+', '', raw)
        t = clean(raw)
        if len(re.findall(r'[A-Za-z]{2,}', t)) < (1 if head else 2): continue
        if t.rstrip('.').lower() in (clean(title).rstrip('.').lower(), author.lower(), 'by ' + author.lower()): continue
        if t.startswith('The post ') and 'appeared first on' in t: continue
        if t[-1] not in '.!?:;"”’': t += '.'
        out.append(('h' if head else 'p', t))
    return out

def speak(kokoro, paras, mp3, title, author, voice='af_heart', speed=0.95):
    import numpy as np, soundfile as sf
    sr = 24000; parts = []
    for kind, t in paras:
        a, sr = kokoro.create(t, voice=voice, speed=speed, lang='en-us')
        gap = 0.75 if kind == 'h' else 0.5
        if kind == 'h' and len(parts) > 3: parts.append(np.zeros(int(sr*0.4), dtype='float32'))
        parts += [a.astype('float32'), np.zeros(int(sr*gap), dtype='float32')]
    with tempfile.TemporaryDirectory() as d:
        w = os.path.join(d, 'a.wav'); sf.write(w, np.concatenate(parts), sr)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',w,'-af','loudnorm=I=-16:TP=-1.5','-ar','24000','-ac','1','-b:a','64k',
                        '-metadata',f'title={title}','-metadata',f'artist={author}', mp3], check=True)
