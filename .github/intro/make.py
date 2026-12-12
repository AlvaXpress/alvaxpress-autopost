import subprocess, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, sys
REPO=os.getcwd()+'/'; I=REPO+'.github/intro/'; W=I+'work/'; F=REPO+'.github/fashion/fonts/'; OUT=I+'out/'
os.makedirs(W,exist_ok=True); os.makedirs(OUT,exist_ok=True)
FB=F+'Poppins-SemiBold.ttf'; FM=F+'Poppins-Medium.ttf'; FS=F+'DMSerifDisplay-Italic.ttf'
GOLD=(255,214,120); WA='+91 89715 92040'
def sh(*a): subprocess.run(a, check=True)
RAW={'A':I+'src/A.mp4','B':I+'src/B.mp4'}
import cv2
def clean_faces(fr):
    # same free face clean-up as the daily fashion reel: light denoise + GFPGAN v1.4 (Apache 2.0) on the face only
    fs=sorted(os.listdir(fr))
    import setuptools, importlib.util  # noqa
    dp=os.path.join(os.path.dirname(importlib.util.find_spec('basicsr').origin),'data','degradations.py')
    t=open(dp).read().replace('torchvision.transforms.functional_tensor','torchvision.transforms.functional'); open(dp,'w').write(t)
    from gfpgan import GFPGANer
    g=GFPGANer(model_path='https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth',upscale=1,arch='clean',channel_multiplier=2,bg_upsampler=None)
    n=0
    for f in fs:
        p2=os.path.join(fr,f); im2=cv2.imread(p2)
        _,_,out=g.enhance(im2,has_aligned=False,only_center_face=True,paste_back=True,weight=0.6)
        if out is not None: cv2.imwrite(p2,out); n+=1
    print('face clean-up on',n,'of',len(fs),'frames',flush=True)
SRC={}
PART=os.environ.get('PART')  # "A:0:2" = clean faces in part 0 of 2 of clip A only (parallel jobs), then stop
if PART:
    k,i,n=PART.split(':'); i,n=int(i),int(n); fr=W+'fr'+k; os.makedirs(fr,exist_ok=True)
    sh('ffmpeg','-y','-v','error','-i',RAW[k],fr+'/%05d.png')
    fs=sorted(os.listdir(fr)); keep=fs[i*len(fs)//n:(i+1)*len(fs)//n]
    for f in fs:
        if f not in keep: os.remove(os.path.join(fr,f))
    clean_faces(fr); os.makedirs(I+'faces/'+k,exist_ok=True)
    for f in keep: os.replace(os.path.join(fr,f),I+'faces/'+k+'/'+f)
    sys.exit(0)
for k,p in RAW.items():
    fr=I+'faces/'+k
    if not os.path.isdir(fr):
        fr=W+'fr'+k; os.makedirs(fr,exist_ok=True); sh('ffmpeg','-y','-v','error','-i',p,fr+'/%05d.png'); clean_faces(fr)
    SRC[k]=W+k+'_clean.mp4'
    sh('ffmpeg','-y','-v','error','-framerate','30','-i',fr+'/%05d.png','-c:v','libx264','-crf','10','-preset','slow','-pix_fmt','yuv420p',SRC[k])
# (source, start, length, kicker, title, zoom direction)
SC=[('A',0.3,4.5,'Namaste!','Welcome to AlvaX',1),
    ('B',0.5,3.5,'We bring you','Sarees · Kurtis\nAnarkalis · Lehengas',-1),
    ('A',5.0,3.0,'Made for','every occasion',1),
    ('B',4.5,4.6,'New styles every day','Delivery across India',-1),
    ('A',9.0,3.4,'Easy ordering','Just WhatsApp us',1),
    ('B',10.5,3.0,'Follow @alvax.in','for daily new looks',-1)]
END=3.4
def title_png(i,kick,title):
    im=Image.new('RGBA',(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(im)
    g=Image.new('L',(1,620)); [g.putpixel((0,y),int(200*(1-y/620)**1.2)) for y in range(620)]
    im.paste((12,6,10,255),(0,0,1080,620),g.resize((1080,620)))
    d.text((540,300),kick,font=ImageFont.truetype(FM,48),fill=GOLD,anchor='mm',stroke_width=2,stroke_fill=(30,12,18))
    ft=ImageFont.truetype(FS,94 if '\n' not in title else 84)
    d.multiline_text((540,400 if '\n' not in title else 440),title,font=ft,fill='white',anchor='mm',align='center',spacing=10,stroke_width=2,stroke_fill=(30,12,18))
    im.save(f'{W}t{i}.png')
def pill(path):
    img=Image.new('RGBA',(1080,130),(0,0,0,0)); d=ImageDraw.Draw(img); ft=ImageFont.truetype(FB,50)
    t2=d.textlength(WA,font=ft); x1=int((1080-t2-120)/2)
    d.rounded_rectangle((x1,15,x1+int(t2)+120,115),radius=50,fill=(255,255,255,238))
    d.ellipse((x1+16,27,x1+92,103),fill=(37,211,102,255))
    d.ellipse((x1+30,41,x1+78,89),outline='white',width=6); d.polygon([(x1+30,92),(x1+38,78),(x1+46,86)],fill='white')
    d.arc((x1+42,52,x1+66,78),200,340,fill='white',width=6)
    d.text((x1+106,65),WA,font=ft,fill=(20,20,20,255),anchor='lm'); img.save(path)
pill(W+'wa.png')
# subtitles from the voice timings
srt=open(I+'voice.srt').read()
subs=[(lambda a,b,t:(a,b,t))(*m) for m in re.findall(r'(\d\d:\d\d:\d\d,\d+) --> (\d\d:\d\d:\d\d,\d+)\n(.+)',srt)]
def ts(s): h,m,x=s.split(':'); return int(h)*3600+int(m)*60+float(x.replace(',','.'))
CH=[(0.10,1.90,'Namaste!'),(1.90,4.49,'Welcome to AlvaX.'),(4.49,7.40,'Sarees, kurtis, anarkalis'),(7.40,10.96,'aur lehengas,\nhar occasion ke liye.'),
    (10.96,13.30,'Har din naye styles,'),(13.30,15.62,'aur poore India mein delivery.'),(15.62,18.84,'Order ke liye\nbas WhatsApp kijiye.'),(18.84,21.20,'Toh follow kijiye,'),(21.20,22.0,'aur shop kijiye!')]
SUB=[]
for k,(a0,b0,txt) in enumerate(CH):
    im=Image.new('RGBA',(1080,260),(0,0,0,0)); d=ImageDraw.Draw(im); ft=ImageFont.truetype(FB,50)
    bb=d.multiline_textbbox((540,130),txt,font=ft,anchor='mm',align='center',spacing=8)
    d.rounded_rectangle((bb[0]-28,bb[1]-18,bb[2]+28,bb[3]+18),radius=22,fill=(15,8,12,175))
    d.multiline_text((540,130),txt,font=ft,fill='white',anchor='mm',align='center',spacing=8)
    pth=f'{W}s{k}.png'; im.save(pth); SUB.append((a0+0.15,b0+0.15,pth))
# scene clips with a slow real-camera push (in or out), upscaled first so the motion stays smooth
parts=[]
for i,(s,st,ln,kick,title,z) in enumerate(SC):
    title_png(i,kick,title); n=int(ln*30)
    zz=f"1.0+0.045*on/{n}" if z>0 else f"1.045-0.045*on/{n}"
    vf=f"scale=2160:3840:flags=lanczos,zoompan=z='{zz}':x='iw/2-(iw/zoom/2)':y='ih*0.45-(ih/zoom*0.45)':d=1:s=1080x1920:fps=30"
    fc=f"[0:v]{vf}[b]"
    if s=='D':  # this take has its WhatsApp badge at the top: soften that strip, add the badge at the bottom like the others
        fc=f"[0:v]scale=1274:2266:flags=lanczos,crop=1080:1920:97:330,{vf}[b2];[b2][2:v]overlay=0:1690[b]"
    fc+=f";[b][1:v]overlay=0:0,eq=contrast=1.03:saturation=1.06,unsharp=5:5:0.6:3:3:0.0,format=yuv420p[v]"
    out=f'{W}p{i}.mp4'; parts.append(out)
    sh('ffmpeg','-y','-v','error','-ss',str(st),'-t',str(ln+0.05),'-i',SRC[s],'-i',f'{W}t{i}.png','-i',W+'wa.png','-filter_complex',fc,'-map','[v]','-t',str(ln),'-r','30','-c:v','libx264','-crf','12','-preset','slow','-an',out)
# end card
sh('ffmpeg','-y','-v','error','-ss','3','-i',SRC['A'],'-frames:v','1',W+'still.png')
e=Image.open(W+'still.png').convert('RGB').resize((1080,1920),Image.LANCZOS).filter(ImageFilter.GaussianBlur(22))
e=Image.blend(e,Image.new('RGB',e.size,(25,18,22)),0.5); d=ImageDraw.Draw(e)
d.text((540,700),'Follow us',font=ImageFont.truetype(FS,104),fill='white',anchor='mm')
d.text((540,840),'@alvax.in',font=ImageFont.truetype(FB,128),fill=GOLD,anchor='mm')
d.line((380,950,700,950),fill=GOLD,width=4)
d.text((540,1030),'Shop on alvax.in',font=ImageFont.truetype(FM,56),fill='white',anchor='mm')
d.text((540,1110),'Delivery across India',font=ImageFont.truetype(FM,44),fill=(235,225,225),anchor='mm')
e.paste(Image.open(W+'wa.png'),(0,1690),Image.open(W+'wa.png')); e.save(W+'end.png')
n=int(END*30)
sh('ffmpeg','-y','-v','error','-loop','1','-t',str(END),'-i',W+'end.png','-vf',f"scale=2160:3840,zoompan=z='1+0.03*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,format=yuv420p",'-t',str(END),'-c:v','libx264','-crf','12','-preset','slow',W+'pE.mp4')
parts.append(W+'pE.mp4')
# join with clean cuts, burn the subtitles (they stop before the end card), add voice + royalty-free music ducked under it
total=sum(x[2] for x in SC)+END
inputs=[]; [inputs.extend(['-i',p]) for p in parts]
subin=[]; [subin.extend(['-i',p]) for _,_,p in SUB]
nP=len(parts); fc=''.join(f'[{k}:v]' for k in range(nP))+f'concat=n={nP}:v=1:a=0[c0]'
last='c0'
for k,(a,b,p) in enumerate(SUB):
    b=min(b,total-END-0.05)
    fc+=f';[{last}][{nP+k}:v]overlay=0:1440:enable=\'between(t,{a:.2f},{b:.2f})\'[c{k+1}]'; last=f'c{k+1}'
vi=nP+len(SUB); mi=vi+1
fc+=f';[{last}]format=yuv420p[v];[{vi}:a]adelay=150|150,volume=1.2,asplit[vo][sc];[{mi}:a]volume=0.32,afade=t=in:d=0.5,afade=t=out:st={total-1.6:.2f}:d=1.6[m0];[m0][sc]sidechaincompress=threshold=0.02:ratio=5:attack=30:release=500[m];[vo][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]'
sh('ffmpeg','-y','-v','error',*inputs,*subin,'-i',I+'voice.mp3','-stream_loop','-1','-i',REPO+'music/journey.mp3','-filter_complex',fc,'-map','[v]','-map','[a]','-t',f'{total:.2f}',
   '-c:v','libx264','-preset','slow','-crf','15','-maxrate','7M','-bufsize','14M','-profile:v','high','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
   '-c:a','aac','-b:a','192k','-movflags','+faststart',W+'intro.mp4')
print('total',total)
f=W+'intro.mp4'
if os.path.getsize(f)>19_500_000:
    sh('ffmpeg','-y','-v','error','-i',f,'-c:v','libx264','-preset','slow','-crf','17','-maxrate','5.8M','-bufsize','11M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','copy','-movflags','+faststart',W+'small.mp4'); f=W+'small.mp4'
import shutil; shutil.copy(f,OUT+'intro.mp4'); print('size',os.path.getsize(OUT+'intro.mp4'))
sh('ffmpeg','-y','-v','error','-i',OUT+'intro.mp4','-vf',"select='lt(mod(t+0.5\\,4.2)\\,0.034)',scale=270:480,tile=6x1",'-frames:v','1','-vsync','0',OUT+'sheet.jpg')
sh('ffmpeg','-y','-v','error','-ss','2','-i',OUT+'intro.mp4','-vf','crop=500:560:290:120','-frames:v','1',OUT+'faceA.jpg')
sh('ffmpeg','-y','-v','error','-ss','6','-i',OUT+'intro.mp4','-vf','crop=500:560:290:150','-frames:v','1',OUT+'faceB.jpg')
sh('ffmpeg','-y','-v','error','-ss','1.5','-i',OUT+'intro.mp4','-frames:v','1','-q:v','3',OUT+'cover.jpg')
