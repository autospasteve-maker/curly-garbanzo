"""Offline narration with Kokoro via sherpa-onnx. Writes narration.wav, cues.json, hoop-mount.srt, narration.md.
Note: lexicon-us-en.txt lacks "washers", "recesses", "overtightening"; Kokoro silently skips them unless they are added."""
import sys,json,numpy as np,soundfile as sf,sherpa_onnx,re
from script import CUES,TITLES
model,work,out=sys.argv[1:4]; sid=int(sys.argv[4]) if len(sys.argv)>4 else 16
cfg=sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
  model=f"{model}/model.onnx",voices=f"{model}/voices.bin",tokens=f"{model}/tokens.txt",data_dir=f"{model}/espeak-ng-data",
  lexicon=f"{model}/lexicon-us-en.txt"),num_threads=4))
tts=sherpa_onnx.OfflineTts(cfg); SR=24000
t=1.0; parts=[np.zeros(SR)]; cues=[]
for step,cid,text,say,pause in CUES:
    a=tts.generate(say or text,sid=sid,speed=0.98); s=np.array(a.samples); assert a.sample_rate==SR
    nz=np.where(abs(s)>.008)[0]; s=s[max(0,nz[0]-600):nz[-1]+1800]
    d=len(s)/SR; cues.append(dict(step=step,id=cid,text=text,start=round(t,3),end=round(t+d,3)))
    parts+=[s,np.zeros(int(pause*SR))]; t+=d+int(pause*SR)/SR
wav=np.concatenate(parts); sf.write(f"{work}/narration.wav",wav,SR)
# captions: break sentences into chunks of <=80 chars, timed by share of characters
caps=[]
for c in cues:
    ch=[];cur=""
    for p in re.split(r"(?<=[.,]) ",c["text"]):
        if cur and len(cur)+len(p)+1>76: ch.append(cur);cur=p
        else: cur=(cur+" "+p).strip()
    ch.append(cur); n=sum(map(len,ch)); s=c["start"]
    for x in ch:
        e=s+(c["end"]-c["start"])*len(x)/n; caps.append((round(s,3),round(e,3),x)); s=e
json.dump(dict(total=len(wav)/SR,cues=cues,caps=caps),open(f"{work}/cues.json","w"),indent=1)
f=lambda x:"%02d:%02d:%02d,%03d"%(x//3600,x//60%60,int(x)%60,round(x%1*1000)%1000)
open(f"{out}/hoop-mount.srt","w").write("\n".join(f"{i}\n{f(a)} --> {f(b)}\n{x}\n" for i,(a,b,x) in enumerate(caps,1)))
md=["# Narration: mounting a basketball rim on a hollow block wall\n"]; last=0
for c in cues:
    if c["step"]!=last: last=c["step"]; md.append(f"\n## Step {last} of 9: {TITLES[last]}\n")
    md.append(c["text"]+"\n")
open(f"{out}/narration.md","w").write("\n".join(md)); print("total",len(wav)/SR,"words",sum(len(c["text"].split()) for c in cues))
