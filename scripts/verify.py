#!/usr/bin/env python3
"""Verify archived source/attachment bytes and basic document structure; optionally test offline Chromium."""
import argparse,base64,json,hashlib,sys
from pathlib import Path
from bs4 import BeautifulSoup
from visual import audit_svg, sha
p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('--source',type=Path);p.add_argument('--browser',action='store_true');p.add_argument('--demo',action='store_true',help='run example-specific slider tests');args=p.parse_args()
s=BeautifulSoup(args.html.read_text(encoding='utf-8'),'html.parser');payload=json.loads(base64.b64decode(s.select_one('#archive-data').get_text()));report=payload['report'];errors=[];checks=[]
def check(ok,name): (checks if ok else errors).append(name)
check(hashlib.sha256(payload['source'].encode()).hexdigest()==report['source_sha256'],'源 JSON SHA-256');
if args.source:check(payload['source'].encode()==args.source.read_bytes(),'与输入源 JSON 字节相同')
check(len(s.select('article.message'))==len(payload['messages'])==report['messages'],'消息数量一致')
check(len(s.select('[data-math-id]'))==report['math_total'],'公式数量一致')
check(len(s.select('[data-math-id] mjx-container'))==report['math_svg'],'公式 SVG 数量一致')
check(len(s.select('table'))==report['tables'],'表格数量一致')
for a in payload['attachments']:
 data=base64.b64decode(a['data']);meta=next(x for x in report['attachments'] if x['id']==a['id']);check(hashlib.sha256(data).hexdigest()==meta['sha256'],'附件哈希: '+a['name'])
 if args.source:
  src=json.loads(args.source.read_bytes());entry=next(x for x in src['attachments'] if x['id']==a['id']);check(data==(args.source.resolve().parent/entry['path']).read_bytes(),'附件源文件字节: '+a['name'])
for v in report.get('visuals',[]):
 if v['kind']!='html':
  matches=s.find_all('img',attrs={'data-visual-asset':v['id']});check(bool(matches),'图形存在: '+v['id'])
  for node in matches:
   try:
    data=base64.b64decode(node['src'].split(',',1)[1],validate=True);check(sha(data)==v['sha256'],'图形字节哈希: '+v['id'])
    if v['kind']=='svg':check(audit_svg(data)==v['structure'],'SVG 几何与内部引用结构: '+v['id'])
    if args.source:check(data==(args.source.resolve().parent/v['source']).read_bytes(),'图形原文件字节: '+v['id'])
   except Exception as e:check(False,'图形验证异常: '+v['id']+' '+str(e))
 else:
  expected=v.get('expected',{});node=s.find(attrs={'data-visual-id':v['id']})
  if expected:
   check(node is not None,'图形验收作用域: '+v['id'])
   if node:
    observed={(e.get('data-from'),e.get('data-to')) for e in node.select('[data-from][data-to]')}
    check(all(tuple(e) in observed for e in expected.get('edges',[])),'重建图边清单: '+v['id'])
    check(all(label in node.get_text(' ',strip=True) for label in expected.get('labels',[])),'重建图标签清单: '+v['id'])
ids=[x['id'] for x in s.select('[id]')];check(len(ids)==len(set(ids)),'DOM ID 唯一');check(all(s.find(id=a['href'][1:]) for a in s.select('#sidebar a[href^="#"]')),'所有目录锚点存在');check(not s.select('script[src],link[rel="stylesheet"]'),'没有外部脚本或样式表')
if args.browser:
 from playwright.sync_api import sync_playwright
 import shutil
 with sync_playwright() as pw:
  executable=shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox']);ctx=browser.new_context(offline=True,accept_downloads=True);page=ctx.new_page();net=[];js_errors=[];page.on('request',lambda r:net.append(r.url) if r.url.startswith(('http://','https://')) else None);page.on('pageerror',lambda e:js_errors.append(str(e)));page.goto(args.html.resolve().as_uri());page.wait_for_load_state('load');theme=page.locator('html').get_attribute('data-theme');page.locator('#theme').click();check(theme!=page.locator('html').get_attribute('data-theme'),'离线主题切换');page.locator('#searchbox').fill('停车距离' if args.demo else '');page.locator('#searchbox').press('Enter');
  if args.demo:check(page.locator('mark.hit').count()>0,'离线全文搜索');page.locator('#searchbox').press('Enter');check(page.locator('#searchcount').inner_text().startswith('2/'),'搜索下一项');page.locator('#demo-speed').fill('10');check(page.locator('#demo-distance').inner_text()=='20.0','滑块计算正确');page.locator('#demo-reset').click();check(page.locator('#demo-distance').inner_text()=='55.0','计算器重置正确');check(page.locator('code').first.inner_text()==r'\(not math\)','代码内公式标记保持字面');
  with page.expect_download() as d:page.locator('#source').click()
  check(Path(d.value.path()).read_bytes()==payload['source'].encode(),'浏览器下载源 JSON 一致')
  if payload['attachments'] and page.locator('button.attachment[data-action="download"]').count():
   b=page.locator('button.attachment[data-action="download"]').first;id=b.get_attribute('data-id');a=next(x for x in payload['attachments'] if x['id']==id)
   with page.expect_download() as dl:b.click()
   check(Path(dl.value.path()).read_bytes()==base64.b64decode(a['data']),'浏览器下载附件一致')
  check(not net,'断网测试没有 HTTP(S) 请求');check(not js_errors,'无 JavaScript 页面异常');browser.close()
result={'checks_passed':checks,'errors':errors,'fidelity_warnings':report['warnings'],'visual_review_status':[{k:v.get(k) for k in ('id','fidelity','reference','review')} for v in report.get('visuals',[])],'browser_tested':args.browser,'demo_widget_tested':args.demo and args.browser};print(json.dumps(result,ensure_ascii=False,indent=2));sys.exit(1 if errors else 0)
