from pathlib import Path
import base64,json
p=Path('analysis/compare.html')
s=p.read_text(encoding='utf8')
raw=[base64.b64encode(Path(f'analysis/graphics/mn/P32_bmp/P32_MN_{i:04}.bmp').read_bytes()).decode() for i in range(521,531)]
s=s.replace('</script></html>',"""
const bmpFiles="""+json.dumps(raw)+"""
document.querySelectorAll('.old img').forEach((el,i)=>{
 const bytes=Uint8Array.from(atob(bmpFiles[i]),c=>c.charCodeAt(0)),v=new DataView(bytes.buffer)
 const cv=document.createElement('canvas'),ctx=cv.getContext('2d')
 const w=cv.width=v.getUint32(18,true),h=cv.height=v.getUint32(22,true),pix=ctx.createImageData(w,h)
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
 const a=v.getUint32(10,true)+4*((h-1-y)*w+x)
 pix.data.set([bytes[a+2],bytes[a+1],bytes[a],bytes[a+3]],4*(y*w+x))}
 ctx.putImageData(pix,0,0);cv.style.cssText='max-width:100%;height:auto;width:13.46cqw;max-height:9.61cqw;object-fit:contain';if(i===9)el.parentNode.lastChild.remove();el.replaceWith(cv)
})
</script></html>""").replace('Часто бываю','Частые места').replace('Демо в магазине','Демо в магазине')
p.write_text(s,encoding='utf8')
Path('analysis/ice.html').write_bytes(p.read_bytes())

