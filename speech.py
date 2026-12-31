"""Turn an article's HTML into clean paragraphs for reading aloud, and into an MP3."""
import re, subprocess, tempfile, os
from bs4 import BeautifulSoup, NavigableString

SKIP_TAGS = ['script','style','svg','figure','table','sup','iframe','video','audio','form','button','aside','code','pre','noscript','header']
SKIP_CLASS = re.compile(r'akj-|akrat-|akif-cards|sharedaddy|jp-relatedposts|wp-block-embed|wp-block-buttons')
STOP = re.compile(r'^(references|bibliography|notes|further reading|sources|works cited|level of this article|cite this article)\W*$', re.I)
JUNK = re.compile(r'\b(Unlike|Like|Reply)\b\W*\d*\W*$|^\d+ \w+ at \d\d?:\d\d')   # pasted Facebook buttons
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
    whole = len(s.get_text())
    for x in s.find_all('table'):                      # old mail-style posts sit inside a layout table
        if len(x.get_text()) > 0.6 * whole: x.name = 'div'
    for x in s.find_all(SKIP_TAGS):
        if not x.decomposed: x.decompose()
    for x in s.find_all(class_=SKIP_CLASS):
        if not x.decomposed: x.decompose()
    for x in s.find_all(string=True):
        if type(x) is NavigableString and '\n' in x: x.replace_with(re.sub(r'\s*\n\s*', ' ', x))
    # Mark block boundaries, so posts written without paragraph tags are read too.
    for x in s.find_all('br'): x.replace_with('\x02')
    for x in s.find_all(['h1','h2','h3','h4','h5','h6']): x.insert(0, '\x01'); x.insert_before('\n'); x.insert_after('\n')
    for x in s.find_all(['p','div','li','ul','ol','blockquote','section','article','td','tr','dd','dt','hr']): x.insert_before('\n'); x.insert_after('\n')
    text = re.sub(r'[ \t\r\xa0]+', ' ', s.get_text('').replace('\n', '\x03'))
    text = re.sub(r'\x02(?:\s|\x03)*\x02[\x02\x03\s]*', '\n', text)          # blank line made of <br><br>
    text = re.sub(r'(?<=[.!?:"”’])\s*\x02', '\n', text).replace('\x02', ' ').replace('\x03', '\n')
    ttl = clean(title).rstrip('.')
    out = [('h', ttl if ttl[-1:] in '?!' else ttl + '.'), ('h', 'By ' + clean(author) + '.')]
    for raw in text.split('\n'):
        head = '\x01' in raw
        raw = re.sub(r'\s+', ' ', raw.replace('\x01', ' ')).strip()
        if STOP.match(raw): break
        if JUNK.search(raw): continue
        if head: raw = re.sub(r'^\d+(\.\d+)*\.?\s+', '', raw)
        t = re.sub(r'^[*•·_\-–—\s]+|[*_\s]+$', '', clean(raw))
        if len(re.findall(r'[A-Za-z]{2,}', t)) < (1 if head else 2): continue
        if t.rstrip('.').lower() in (clean(title).rstrip('.').lower(), author.lower(), 'by ' + author.lower()): continue
        if t[-1] not in '.!?:;"”’': t += '.'
        for c in chunks(t): out.append(('h' if head else 'p', c))
    return out

def chunks(t, size=900):
    """Split a very long paragraph at sentence ends."""
    out = ['']
    for x in re.split(r'(?<=[.!?])\s+', t):
        if out[-1] and len(out[-1]) + len(x) > size: out.append('')
        out[-1] = (out[-1] + ' ' + x).strip()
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
