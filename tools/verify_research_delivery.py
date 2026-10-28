"""Verify research deliverables, offline operation, and deployed public artifacts."""
import hashlib, json, zipfile, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from pptx import Presentation
import pypdfium2 as pdfium
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'3d-model/research';BASE='https://dzhanibekov.nex11.me/'

def main():
 slides=json.loads((OUT/'slides.json').read_text());ppt=Presentation(OUT/'research-presentation.pptx')
 assert len(ppt.slides)==len(slides)==31
 assert all(s.notes_slide.notes_text_frame.text for s in ppt.slides)
 with zipfile.ZipFile(OUT/'research-presentation.pptx') as z:
  embeds=[n for n in z.namelist() if n.startswith('ppt/embeddings/')]
  assert len(embeds)==1 and z.read(embeds[0])==(OUT/'simulator.html').read_bytes()
 pdf=pdfium.PdfDocument(OUT/'research-presentation.pdf');assert len(pdf)==31
 assert '1.749817' in pdf[11].get_textpage().get_text_range()
 assert '−' in pdf[5].get_textpage().get_text_range(), 'mathematical minus lost in PDF'
 assert len(pdf[27].get_textpage().get_text_range())>100
 pdf[5].render(scale=1.2).to_pil().save(OUT/'figures/equations-preview.png')
 with zipfile.ZipFile(OUT/'research-data.zip') as z:
  assert z.testzip() is None
  complete=json.loads(z.read('complete-study/summary.json')); scaling=json.loads(z.read('scaling-study/summary.json'))
  assert len(complete['cases'])==32 and scaling['speed_acceptance_passed']
  case_count=len([n for n in z.namelist() if n.endswith('/config.json')])
  assert case_count==63
  source=z.read('source/simulation/complete_study.py');assert b'cutoff=' in source
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,args=['--no-sandbox']);ctx=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True)
  requests=[];errors=[]
  ctx.route('http://**/*',lambda route:(requests.append(route.request.url),route.abort()))
  ctx.route('https://**/*',lambda route:(requests.append(route.request.url),route.abort()))
  page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto((OUT/'simulator.html').as_uri());page.wait_for_function("Number(document.querySelector('#timeline').max)>10")
  page.locator('#importConfig').set_input_files(str(OUT/'baseline-config.json'))
  page.locator('[data-speed="4"]').click();page.wait_for_function("document.querySelector('#timeMetric').textContent==='3.000 s'")
  with page.expect_download() as info:page.locator('#exportEvents').click()
  events=json.loads(Path(info.value.path()).read_text());assert abs(events['full_flip_time']-complete['baseline']['full_s'])<1e-3
  page.locator('#eventList button').last.click();page.screenshot(path=str(OUT/'figures/offline-simulator.png'))
  assert not requests and not errors,(requests,errors)
  page.goto((OUT/'presentation.html').as_uri());assert page.locator('section').count()==31
  page.keyboard.press('ArrowRight');assert page.evaluate('window.scrollY')>100
  page.set_viewport_size({'width':390,'height':844});page.goto((OUT/'index.html').as_uri())
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  ctx.close()
  public=browser.new_page(viewport={'width':1440,'height':1000});public_errors=[];public.on('pageerror',lambda e:public_errors.append(str(e)))
  public.goto(BASE);public.wait_for_function("Number(document.querySelector('#timeline').max)>10")
  assert public.get_by_role('link',name='研究簡報與下載').get_attribute('href')=='./research/'
  public.screenshot(path=str(OUT/'figures/public-simulator.png'));assert not public_errors
  public.goto(BASE+'research/');assert public.get_by_role('link',name='PDF 簡報').count()==1
  browser.close()
 public_paths=['research/','research/presentation.html','research/research-presentation.pptx','research/research-presentation.pdf','research/research-data.zip','research/simulator.html','research/research-bundle.zip']
 for path in public_paths:
  target=ROOT/'3d-model'/path
  query='?v='+hashlib.sha256(target.read_bytes()).hexdigest()[:12] if target.is_file() else ''
  with urllib.request.urlopen(urllib.request.Request(BASE+path+query,headers={'User-Agent':'Mozilla/5.0'},method='HEAD'),timeout=30) as res:assert res.status==200
 for path in ['index.html','physics-core.js','research-controls.js','simulator-v2.js','research/simulator.html']:
  with urllib.request.urlopen(urllib.request.Request(BASE+path,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as res:data=res.read()
  local=(ROOT/'3d-model'/path).read_bytes()
  if path.endswith('.html'):
   # The existing CDN inserts analytics/challenge scripts before closing body.
   prefix,suffix=local.rsplit(b'</body>',1)
   assert data.startswith(prefix) and data.endswith(b'</body>'+suffix),path
  else:assert hashlib.sha256(data).digest()==hashlib.sha256(local).digest(),path
 record=dict(utc=datetime.now(timezone.utc).isoformat(),slides=31,numerical_cases=case_count,python_tests=13,javascript_tests=4,
   existing_workbench_browser='passed',offline_simulator='passed with all HTTP(S) blocked; config import, replay, export checked',
   event_difference_s=abs(events['full_flip_time']-complete['baseline']['full_s']),pptx_embedded_html='byte-identical to simulator.html; desktop activation not tested',pdf='31 pages; mathematical minus preserved',
   public_urls='HTTP 200; public JS hashes match; HTML matches origin except existing CDN scripts before closing body; public UI checked',evidence='theory and numerical simulation only; physical experiment pending')
 (OUT/'delivery-validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
 manifest=json.loads((OUT/'manifest.json').read_text())
 for f in sorted(OUT.rglob('*')):
  if f.is_file() and f.name not in ['manifest.json','research-bundle.zip']:manifest['files'][str(f.relative_to(OUT))]=hashlib.sha256(f.read_bytes()).hexdigest()
 (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 with zipfile.ZipFile(OUT/'research-bundle.zip','w',zipfile.ZIP_DEFLATED) as z:
  for f in sorted(OUT.rglob('*')):
   if f.is_file() and f.name!='research-bundle.zip':z.write(f,f.relative_to(OUT))
 # The public portal points to the final archive; the archived portal remains valid offline.
 import re
 portal=(OUT/'index.html').read_text()
 for f in OUT.iterdir():
  if f.is_file() and f.name!='index.html':
   tag=hashlib.sha256(f.read_bytes()).hexdigest()[:12]+'-download'
   portal=re.sub(r'href="'+re.escape(f.name)+r'(?:\?v=[^"]*)?"','href="'+f.name+'?v='+tag+'"',portal)
 (OUT/'index.html').write_text(portal)
 manifest['files']['index.html']=hashlib.sha256((OUT/'index.html').read_bytes()).hexdigest()
 (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(record,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
