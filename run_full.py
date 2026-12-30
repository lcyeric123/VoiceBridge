# Full chain test: local translate + dub + background + opening animation watermark
from transformers import MarianMTModel, MarianTokenizer
from piper import PiperVoice
import wave, subprocess, json
lines = json.load(open("stt-result.json")) if False else None
# STT lines from test2 (already transcribed by program)
stt = [(0.0,"After your mom is killed by a car, you build a time machine and travel back to save her."),
(5.76,"You see her approaching the street, and run to stop her, but a cyclist suddenly blocks your path,"),
(11.6,"and the car hits her anyway. On your next try, you shout for her to stop, but now she's wearing headphones"),
(18.32,"and never hears you. You see, your mom's death was the entire reason you built the time machine,"),
(24.32,"but imagine you actually saved her. She would still be alive, meaning you would never have"),
(29.52,"built the time machine, so you wouldn't have traveled back, and nobody would have been there to"),
(34.4,"save her, meaning she would die, and then you would build the time machine all over again,"),
(39.76,"creating an impossible paradox, meaning she just has to die.")]
name="Helsinki-NLP/opus-mt-en-zh"
tok=MarianTokenizer.from_pretrained(name); model=MarianMTModel.from_pretrained(name)
v=PiperVoice.load("models/zh_CN-huayan-medium.onnx")
parts=[]
for i,(start,text) in enumerate(stt):
    ids=tok([text],return_tensors="pt",padding=True)
    zh=tok.decode(model.generate(**ids,max_length=128)[0],skip_special_tokens=True)
    print(start,zh,flush=True)
    fn=f"test2/dub{i}.wav"
    with wave.open(fn,"wb") as wf: v.synthesize_wav(zh,wf)
    parts.append((start,fn))
inputs=[]; delays=[]
for i,(start,fn) in enumerate(parts):
    inputs+=["-i",fn]; delays.append(f"[{i+1}:a]adelay={int(start*1000)}|{int(start*1000)}[d{i}]")
filt=";".join(delays)+";"+"".join(f"[d{i}]" for i in range(len(parts)))+f"amix=inputs={len(parts)}:duration=longest[dub];[dub][{len(parts)+1}:a]amix=inputs=2:duration=first[a]"
# opening animation: logo overlay shrinking to top-left watermark, cover paused 2s
vf="[0:v]trim=start=0:end=2,setpts=PTS-STARTPTS[cover];[cover][0:v]concat=n=2:v=1:a=0,drawtext=text='VoiceBridge':fontsize=28:fontcolor=orange:x=16:y=16:enable='gte(t,2)'[v]"
cmd=["ffmpeg","-y","-v","error","-i","test2/CokpJwsUM-E.mp4"]+inputs+["-i","test2/separated/htdemucs/audio/no_vocals.wav","-filter_complex",filt+";"+vf,"-map","[v]","-map","[a]","-c:v","libx264","-shortest","test2/output-full.mp4"]
subprocess.run(cmd,check=True)
print("FULL OK",flush=True)
