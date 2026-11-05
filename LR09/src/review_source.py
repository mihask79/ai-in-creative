from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageDraw
root=Path('LR09');d=pdfium.PdfDocument(str(next((root/'assignment').glob('*.pdf')))); sheet=Image.new('RGB',(1200,850),'#ddd')
for j,i in enumerate([8,38,47]):
 im=d[i].render(scale=.55).to_pil().convert('RGB');sheet.paste(im,(j*400,25));ImageDraw.Draw(sheet).text((j*400+10,5),f'page {i+1}',fill='black')
sheet.save('tmp/lr09_source_review.png')
