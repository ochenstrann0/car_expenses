"""Render every page. Contact sheets and high-resolution previews stay in the local build folder."""
from build_fss import *
from PIL import Image,ImageDraw
from pypdf import PdfReader
from concurrent.futures import ThreadPoolExecutor

def render(info):
    n,file=info
    target=TMP/'inspect'/str(n)
    target.mkdir(exist_ok=True,parents=True)
    total=len(PdfReader(file).pages)
    subprocess.run(['pdftoppm','-scale-to','1400','-png','-','p'],input=file.read_bytes(),cwd=target,check=True,stderr=subprocess.PIPE)
    paths=sorted(target.glob('p-*.png'),key=lambda p:int(p.stem.split('-')[-1]))[:total]
    assert len(paths)==total,(file,total,len(paths))
    return paths

def sheets(files,key):
    with ThreadPoolExecutor(max_workers=3) as pool:
        imgs=sum(pool.map(render,files),[])
    for j in range(0,len(imgs),24):
        sheet=Image.new('RGB',(6*212,((len(imgs[j:j+24])+5)//6)*226),'#B7C7CA')
        for k,path in enumerate(imgs[j:j+24]):
            im=Image.open(path).convert("RGB")
            im.thumbnail((208,206))
            x=k%6*212;y=k//6*226
            sheet.paste(im,(x+(212-im.width)//2,y+2))
            ImageDraw.Draw(sheet).text((x+10,y+208),path.parent.name+' / '+path.stem,fill='#14324B')
        sheet.save(TMP/(key+str(j//24)+'.png'))
    print(key,len(imgs),flush=True)

if __name__=='__main__':
    if 'modules' in sys.argv or len(sys.argv)==1:sheets([(n,Path('submission',t+'.pdf')) for n,t in titles.items()],'modules')
    if 'final' in sys.argv or len(sys.argv)==1:
        sheets([('book',Path('release',full+'.pdf'))],'book')
        sheets([(k,Path('review_package',t+'.pdf')) for k,t in zip(['overview','speech','questions'],guides)],'owner')
