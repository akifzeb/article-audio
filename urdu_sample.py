"""Urdu voice sample with the model's built-in voice (no real person's voice is copied). Not published on the site.
The sentences are Urdu, spelled in Devanagari because the model knows Hindi, not Urdu script."""
import time, numpy as np, soundfile as sf, subprocess, torch
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
T = ["पाकिस्तान एक मुतनव्वे मुल्क है जहाँ सत्तर से ज़्यादा ज़बानें बोली जाती हैं।", "हमें अपनी तारीख़, सक़ाफ़त और तहज़ीब पर फ़ख़्र करना चाहिए।",
     "साइंस हमें सिखाती है कि हर दावे को दलील और शवाहिद की कसौटी पर परखा जाए।", "सवाल उठाना बे-अदबी नहीं, बल्कि इल्म की पहली सीढ़ी है।"]
torch.manual_seed(7); m = ChatterboxMultilingualTTS.from_pretrained(device='cpu'); s = time.time(); out = []
for x in T:
    out += [m.generate(x, language_id='hi').squeeze().cpu().numpy().astype('float32'), np.zeros(int(m.sr*.4), 'float32')]
a = np.concatenate(out); print('RATE seconds of audio', len(a)/m.sr, 'seconds taken', time.time()-s)
sf.write('u.wav', a, m.sr)
subprocess.run(['ffmpeg','-loglevel','error','-y','-i','u.wav','-af','loudnorm=I=-16:TP=-1.5','-ar','24000','-ac','1','-b:a','64k','urdu-chatterbox.mp3'], check=True)
