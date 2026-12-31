"""Urdu voice samples only. Nothing here is published on the site."""
import os, subprocess, sys, numpy as np, soundfile as sf
T = ["پاکستان ایک متنوع ملک ہے جہاں ستر سے زیادہ زبانیں بولی جاتی ہیں۔", "ہمیں اپنی تاریخ، ثقافت اور تہذیب پر فخر کرنا چاہیے۔", "سائنس ہمیں سکھاتی ہے کہ ہر دعوے کو دلیل اور شواہد کی کسوٹی پر پرکھا جائے۔", "سوال اٹھانا بے ادبی نہیں، بلکہ علم کی پہلی سیڑھی ہے۔"]
def save(parts, sr, name):
    sf.write('u.wav', np.concatenate([x for p in parts for x in (p, np.zeros(int(sr*.45), 'float32'))]), sr)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i','u.wav','-af','loudnorm=I=-16:TP=-1.5','-ar','24000','-ac','1','-b:a','64k',name], check=True)
os.makedirs('out', exist_ok=True)
if sys.argv[1] == 'parler':
    import torch, time
    from parler_tts import ParlerTTSForConditionalGeneration as P
    from transformers import AutoTokenizer as A
    r = 'ai4bharat/indic-parler-tts'; m = P.from_pretrained(r); t = A.from_pretrained(r); d = A.from_pretrained(m.config.text_encoder._name_or_path)
    for n, desc in (('woman', "A female speaker with a warm, clear voice reads at a moderate pace with natural expression. The recording is very high quality, with the voice sounding clear and very close up."),):
        torch.manual_seed(7); out = []; s = time.time(); D = d(desc, return_tensors='pt')
        for x in T:
            q = t(x, return_tensors='pt')
            out.append(m.generate(input_ids=D.input_ids, attention_mask=D.attention_mask, prompt_input_ids=q.input_ids, prompt_attention_mask=q.attention_mask).cpu().numpy().squeeze().astype('float32'))
        sr = m.config.sampling_rate; print('seconds of audio', sum(map(len, out))/sr, 'seconds taken', time.time()-s); save(out, sr, f'out/urdu-parler-{n}.mp3')
else:
    from huggingface_hub import list_repo_files, hf_hub_download
    from piper import PiperVoice
    import json
    r = 'IhorShevchuk/piper-voice-ur-fasih'; fs = list_repo_files(r); print(fs)
    on = sorted(f for f in fs if f.endswith('.onnx'))[-1]; print('using', on)
    cfg = next((f for f in fs if f == on + '.json'), None) or next(f for f in fs if f.endswith('.json') and 'config' in f)
    v = PiperVoice.load(hf_hub_download(r, on), config_path=hf_hub_download(r, cfg)); out = []
    for x in T: out.append(np.concatenate([c.audio_float_array for c in v.synthesize(x)]).astype('float32'))
    save(out, v.config.sample_rate, 'out/urdu-piper-man.mp3')
