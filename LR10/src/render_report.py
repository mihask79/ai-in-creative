from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
d=pdfium.PdfDocument(str(root/'reports/ЛР10_Отчет_вариант_1.pdf'))
previews=root/'artifacts/pdf_review';previews.mkdir(exist_ok=True)
thumbs=[]
for i,p in enumerate(d):
 im=p.render(scale=1.1).to_pil().convert('RGB');im.save(previews/f'page_{i+1}.png');im.thumbnail((298,422));thumbs.append(im)
sheet=Image.new('RGB',(4*310,((len(thumbs)+3)//4)*450),'#ddd');draw=ImageDraw.Draw(sheet)
for i,im in enumerate(thumbs):
 x=(i%4)*310;y=(i//4)*450;sheet.paste(im,(x,y+20));draw.text((x+10,y+3),f'Page {i+1}',fill='black')
sheet.save(previews/'contact.png');print('Pages:',len(d))

