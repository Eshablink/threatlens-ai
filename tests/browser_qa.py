from playwright.sync_api import sync_playwright
from pathlib import Path
import os
import csv, json, time
URL=os.environ.get('QA_URL','http://127.0.0.1:8765/threatlens-ai/')
valid=b'id,timestamp,source,host,failed_logins,unique_ports,requests,bytes_kb,off_hours\nx,2026-01-01T00:00:00Z,192.0.2.1,auth,30,3,4,5,0\n'
invalid=valid.replace(b',30,3,',b',-1,3,')
with sync_playwright() as pw:
 b=pw.chromium.launch()
 c=b.new_context(viewport={'width':1366,'height':900},accept_downloads=True)
 p=c.new_page(); errors=[]; p.on('pageerror',lambda e:errors.append(str(e))); p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
 t=time.monotonic();p.goto(URL);p.get_by_role('dialog',name='Guided tour').wait_for(); print('Fresh context first render seconds:',round(time.monotonic()-t,3))
 assert p.get_by_text('Explore the overview').is_visible()
 p.get_by_role('dialog',name='Guided tour').get_by_role('button',name='Next',exact=True).click(); assert p.get_by_text('Investigate events',exact=True).is_visible()
 p.get_by_role('dialog',name='Guided tour').get_by_role('button',name='Next',exact=True).click();assert p.get_by_text('Understand model performance').is_visible()
 p.get_by_role('button',name='Finish').click();p.reload();p.get_by_role('button',name='View event windows').wait_for();assert not p.get_by_role('dialog',name='Guided tour').count();print('PASS tour all 3 steps and persistence')
 p.get_by_role('button',name='Load sample').click()
 assert p.get_by_role('button',name='View event windows').inner_text().find('840')>=0
 assert p.get_by_role('button',name='View flagged events').inner_text().find('176')>=0
 assert p.get_by_role('button',name='View high priority').inner_text().find('154')>=0
 assert p.get_by_role('button',name='View assets observed').inner_text().find('4')>=0
 assert p.locator('tbody tr').count()==5
 assert 154+22+664==840 and 154+22==176
 for name,num in [('View event windows','840 matching records'),('View flagged events','176 matching records'),('View high priority','154 matching records'),('View assets observed','4 distinct assets')]:
  p.get_by_role('button',name=name).click();assert p.get_by_text(num,exact=False).is_visible();p.get_by_role('button',name='Overview',exact=True).click()
 print('PASS all counts and filters')
 p.locator('tbody tr').first.click();d=p.get_by_role('dialog',name='Event investigation');assert d.is_visible()
 for s in ['Repeated authentication failures','T1110','Suggested defensive next steps','Anomaly score']: assert d.get_by_text(s,exact=False).count()
 d.get_by_role('button',name='Close').click();print('PASS row opens detailed explanation')
 for name in ['Model lab','Methodology']:
  p.get_by_role('button',name=name,exact=True).click();assert p.get_by_role('heading',name=name,exact=True).is_visible()
 p.get_by_role('button',name='Overview',exact=True).click()
 file=p.locator('input[type=file]')
 file.set_input_files({'name':'valid.csv','mimeType':'text/csv','buffer':valid});p.get_by_text('Local CSV',exact=True).first.wait_for();assert '1' in p.get_by_role('button',name='View event windows').inner_text()
 file.set_input_files({'name':'invalid.csv','mimeType':'text/csv','buffer':invalid}); p.get_by_role('alert').wait_for(); assert 'Invalid row 2' in p.get_by_role('alert').inner_text(); print('Invalid CSV message:',p.get_by_role('alert').inner_text())
 print('PASS valid and invalid CSV uploads')
 p.get_by_role('button',name='Load sample').click()
 with p.expect_download() as dl:p.get_by_role('button',name='Export',exact=True).click()
 download=dl.value; saved=Path(download.path());records=list(csv.DictReader(saved.open()));assert len(records)==840;print('PASS export',download.suggested_filename,len(records),list(records[0]))
 p.get_by_role('button',name='View event windows').click();p.get_by_placeholder('Search ID, IP, host or rule').fill('NO_MATCH_HERE');assert p.get_by_text('No matching events.').is_visible();print('PASS empty state')
 p.get_by_role('button',name='Overview',exact=True).click()
 print('Desktop viewport',p.evaluate('({viewport:innerWidth,document:document.documentElement.scrollWidth})'))
 assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
 print('App console errors',errors);assert not errors
 m=b.new_context(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=1);mp=m.new_page();mp.goto(URL);mp.get_by_role('button',name='Skip tour').click();mp.reload();mp.get_by_role('button',name='View event windows').wait_for();assert not mp.get_by_role('dialog',name='Guided tour').count(); print('PASS skip persists')
 print('Mobile viewport',mp.evaluate('({viewport:innerWidth,document:document.documentElement.scrollWidth})'))
 assert mp.evaluate('document.documentElement.scrollWidth <= innerWidth')
 print('Mobile buttons',mp.get_by_role('button').all_text_contents()[:10])
 print('Mobile visible menu',mp.locator('button').evaluate_all('(els)=>els.filter(e=>e.getBoundingClientRect().width).map(e=>[e.getAttribute("aria-label"),e.innerText]).slice(0,12)'))
 print('PASS phone overview no page overflow')
 mp.get_by_role('button',name='Open navigation').click(); mp.get_by_role('button',name='Model lab',exact=True).click(); assert mp.get_by_role('heading',name='Model lab',exact=True).is_visible(); assert mp.evaluate('document.documentElement.scrollWidth <= innerWidth'); print('PASS mobile navigation and Model lab')
 assert p.get_by_role('link',name='GitHub repository').get_attribute('href')=='https://github.com/Eshablink/threatlens-ai'
 assert p.get_by_role('link',name='Demo video').get_attribute('href')=='https://eshablink.github.io/threatlens-ai/demo.mp4'; print('PASS sidebar repository and public demo video links')
 assert p.locator('.bars').count()==7; assert 'Dec' in p.locator('.bars').first.get_attribute('title'); p.locator('.bars').first.hover(); assert p.locator('.chart-tooltip').first.is_visible(); print('PASS chart tooltip and abbreviated dates')
 b.close()
