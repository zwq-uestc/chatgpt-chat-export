#!/usr/bin/env python3
"""Build a portable offline HTML archive from explicitly provided conversation JSON."""
import argparse, base64, hashlib, html, json, mimetypes, re, shutil, subprocess, os, sys
from pathlib import Path
from visual import static_visual
import mistune
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
def esc(x): return html.escape(str(x),quote=True)
def sha(x): return hashlib.sha256(x).hexdigest()
def b64(x): return base64.b64encode(x).decode('ascii')
def json_text(x): return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--report',type=Path);p.add_argument('--strict',action='store_true',help='fail if any math/attachment/widget has no local rendering');args=p.parse_args()
 raw=args.source.read_bytes(); doc=json.loads(raw); title=doc.get('title','离线对话'); messages=doc['messages']; base=args.source.resolve().parent
 if not isinstance(messages,list) or not messages: raise ValueError('messages must be a nonempty list')
 report={'source_sha256':sha(raw),'messages':len(messages),'attachments':[],'warnings':[],'math_total':0,'math_svg':0,'widgets_used':[],'visuals':[],'scope':doc.get('scope','提供的消息，不保证涵盖平台完整历史')};warnings=report['warnings']; attachments={};widgets={};maths=[]
 for a in doc.get('attachments',[]):
  id=a['id']; path=base/a['path']; name=a.get('name',path.name)
  if id in attachments:raise ValueError('duplicate attachment id '+id)
  if not path.is_file():warnings.append('附件缺失: '+id);continue
  data=path.read_bytes();mime=a.get('mime') or mimetypes.guess_type(name)[0] or 'application/octet-stream';attachments[id]={'id':id,'name':name,'mime':mime,'data':b64(data)};report['attachments'].append({'id':id,'name':name,'bytes':len(data),'sha256':sha(data)})
 for w in doc.get('widgets',[]):
  id=w['id']
  if w.get('kind') in ('svg','png','jpeg','webp','gif'):
   if id in widgets:raise ValueError('duplicate widget id '+id)
   try:
    body,meta=static_visual(w,base);widgets[id]=(body,'');report['visuals'].append(meta)
    if meta['fidelity'] not in ('original','snapshot') or not meta['reference'] or meta['review']!='pass':warnings.append('图形未完成来源/视觉验收: '+id)
   except Exception as e:warnings.append('图形无法原样嵌入: '+id+' / '+str(e))
   continue
  path=base/w['html'];js=base/w['js'] if w.get('js') else None
  if id in widgets:raise ValueError('duplicate widget id '+id)
  if not path.is_file() or (js and not js.is_file()):warnings.append('组件缺失: '+id);continue
  # These files must be newly authored/reviewed local code, never arbitrary source HTML/JS.
  widgets[id]=(path.read_text(encoding='utf-8'),js.read_text(encoding='utf-8') if js else '')
  meta={'id':id,'kind':'html','fidelity':w.get('fidelity','unverified'),'reference':w.get('reference',''),'review':w.get('review','pending'),'expected':w.get('expected',{})};report['visuals'].append(meta)
  if not meta['reference'] or meta['review']!='pass' or meta['fidelity'] not in ('reconstructed','original','snapshot'):warnings.append('组件未完成保真验收: '+id)
 def render_math(renderer,tex,display):
  i=len(maths);maths.append({'tex':tex,'display':display});tag='div' if display else 'span';return f'<{tag} data-math-id="{i}" class="math"></{tag}>'
 def math_plugin(md):
  def parse_slash_block(_parser, match, state):
   state.append_token({'type':'block_math','raw':match.group('math_text')})
   return match.end()+1
  def parse_slash_inline(_parser, match, state):
   state.append_token({'type':'inline_math','raw':match.group('math_text')})
   return match.end()
  md.block.register('block_math_slash',r'^ {0,3}\\\[(?P<math_text>[\s\S]+?)\\\][ \t]*$',parse_slash_block,before='list')
  md.block.register('block_math_dollar',r'^ {0,3}\$\$(?P<math_dollar>[\s\S]+?)\$\$[ \t]*$',lambda b,m,st: (st.append_token({"type":"block_math","raw":m.group("math_dollar")}),m.end()+1)[1],before='list')
  md.inline.register('inline_math_slash',r'\\\((?P<math_text>[\s\S]+?)\\\)',parse_slash_inline,before='escape')
  # Dollar syntax can be ambiguous with prices; use only well-formed paired delimiters.
  md.inline.register('inline_math_dollar',r'(?<!\$)\$(?![\s$])(?P<math_dollar>(?:[^$\n\\]|\\.)+?)(?<!\s)\$(?!\$|\d)',lambda b,m,st: (st.append_token({"type":"inline_math","raw":m.group("math_dollar")}),m.end())[1],before='link')
  md.renderer.register('block_math',lambda r,t:render_math(r,t,True));md.renderer.register('inline_math',lambda r,t:render_math(r,t,False))
 markdown=mistune.create_markdown(escape=True,plugins=['table','strikethrough',math_plugin]);articles=[];used_js=[]
 def marker(m):
  kind,id,page=m.group(1),m.group(2),m.group(3)
  if kind=='widget':
   if id not in widgets:warnings.append('组件无法重建: '+id);return '<span class="widget-missing">'+esc(m.group(0))+'（组件未恢复）</span>'
   report['widgets_used'].append(id);body,js=widgets[id]
   if js and id not in [x[0] for x in used_js]:used_js.append((id,js))
   return body
  a=attachments.get(id)
  if not a:warnings.append('引用/附件无法定位: '+id);return '<span class="widget-missing">'+esc(m.group(0))+'（原资源不可用）</span>'
  if kind=='cite':
   if a['mime']!='application/pdf':warnings.append('引用非 PDF: '+id);return esc(m.group(0))
   return f'<button class="cite" data-action="pdf" data-id="{esc(id)}" data-page="{page or 1}">〔{esc(a["name"])} · PDF 第{page or 1}页〕</button>'
  btn=f'<button class="attachment" data-action="download" data-id="{esc(id)}">📎 {esc(a["name"])} · 保存原件</button>'
  if a['mime']=='application/pdf':btn+=f'<button data-action="pdf" data-id="{esc(id)}" data-page="1">离线预览 PDF</button>'
  if a['mime'] in ('image/png','image/jpeg','image/gif','image/webp','image/bmp','image/avif'):btn=f'<img src="data:{a["mime"]};base64,{a["data"]}" alt="{esc(a["name"])}">'+btn
  return btn
 pattern=re.compile(r'\[\[(attachment|cite|widget):([A-Za-z0-9_-]+)(?:#page=([1-9]\d*))?\]\]')
 for i,m in enumerate(messages):
  role=m['role'];content=m['content'];
  if not isinstance(content,str):raise ValueError(f'message {i} content must be str')
  soup=BeautifulSoup(markdown(content),'html.parser')
  # Markdown images with remote URLs must not trigger requests; keep visible alt/URL.
  for img in soup.find_all('img'):
   src=img.get('src','');alt=img.get('alt','');tag=soup.new_tag('span',attrs={'class':'external-image'});tag.string=f'[未内嵌图片: {alt} · {src}]';img.replace_with(tag);warnings.append(f'消息{i+1}图片未内嵌: {src[:200]}')
  for a in soup.find_all('a'):
   href=a.get('href','');
   if not href.startswith(('#','https://','http://','mailto:')):a['title']=href;a.attrs.pop('href',None);warnings.append(f'消息{i+1}链接需重建: {href[:200]}')
   elif href.startswith(('https://','http://')):a['target']=' _blank'.strip();a['rel']='noopener noreferrer';a['title']='外部链接，需联网'
  for text in list(soup.find_all(string=True)):
   if text.find_parent(['pre','code']) or not pattern.search(str(text)):continue
   s=str(text);out=[];pos=0
   for match in pattern.finditer(s):out.append(esc(s[pos:match.start()]));out.append(marker(match));pos=match.end()
   out.append(esc(s[pos:]));fragment=BeautifulSoup(''.join(out),'html.parser')
   if text.parent.name=='p' and text.parent.get_text()==s and pattern.fullmatch(s) and match.group(1)=='widget':text.parent.replace_with(*list(fragment.contents))
   else:text.replace_with(*list(fragment.contents))
  # Original string is embedded in archive; rendering may normalize Markdown whitespace.
  cls='user' if role=='user' else 'assistant';name={'user':'你','assistant':'ChatGPT','tool':'工具','system':'系统'}.get(role,role)
  articles.append(f'<article class="message {cls}" id="message-{i+1}"><header class="role">{esc(name)} · {i+1}<button class="copy" data-action="copy" data-id="{i}">复制原文</button></header><div class="content">{soup}</div></article>')
 report['math_total']=len(maths);rendered=[]
 if maths:
  env=os.environ.copy()
  try:
   if not (ROOT/'node_modules/mathjax-full/package.json').is_file():
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    if npm:
     global_modules=subprocess.check_output([npm,'root','-g'],encoding='utf-8',timeout=15).strip()
     env['NODE_PATH']=os.pathsep.join(filter(None,[env.get('NODE_PATH'),global_modules]))
   result=subprocess.run(['node',str(ROOT/'scripts/render_math.cjs')],input=json_text(maths),encoding='utf-8',capture_output=True,check=True,env=env,timeout=120);rendered=json.loads(result.stdout)
  except Exception as e:warnings.append('MathJax不可用，保留公式源码: '+str(e)[:200]);rendered=[]
 soup=BeautifulSoup(''.join(articles),'html.parser')
 for el in soup.select('[data-math-id]'):
  idx=int(el['data-math-id']);m=maths[idx];el['data-tex']=m['tex'];el['title']=m['tex'];item=rendered[idx] if idx<len(rendered) else {}
  if item.get('svg'):el.append(BeautifulSoup(item['svg'],'html.parser'));report['math_svg']+=1
  else:el['class']=['math-source'];el.string=('\\['+m['tex']+'\\]') if m['display'] else ('\\('+m['tex']+'\\)');warnings.append(f'公式 {idx+1} 未预渲染')
 nav=[]
 for i,article in enumerate(soup.select('article')):
  nav.append(f'<a class="nav-h1" href="#message-{i+1}">{esc(article.header.get_text(" ",strip=True).replace("复制原文",""))}</a>')
  for j,h in enumerate(article.select('.content h1,.content h2,.content h3,.content h4')):
   if h.find_parent('figure'):continue
   h['id']=f'section-{i+1}-{j+1}';nav.append(f'<a class="nav-{h.name}" href="#{h["id"]}">{esc(h.get_text(" ",strip=True))}</a>')
 for table in soup.find_all('table'):wrapper=soup.new_tag('div',attrs={'class':'table-wrap'});table.wrap(wrapper)
 # Independently transcribed source labels/edge pairs are checked against reconstructed DOM.
 for v in report['visuals']:
  if v['kind']!='html':continue
  expected=v.get('expected',{});scope=soup.find(attrs={'data-visual-id':v['id']})
  if expected:
   if not scope:warnings.append('重建组件缺少 data-visual-id: '+v['id']);continue
   observed={(e.get('data-from'),e.get('data-to')) for e in scope.select('[data-from][data-to]')}
   for edge in expected.get('edges',[]):
    if tuple(edge) not in observed:warnings.append('缺少依赖边: '+v['id']+' '+str(edge))
   for label in expected.get('labels',[]):
    if label not in scope.get_text(' ',strip=True):warnings.append('缺少图形标签: '+v['id']+' '+label)
 report['tables']=len(soup.find_all('table'));report['figures']=len(soup.find_all('figure'));report['nav_anchors']=len(nav)
 # Avoid automatic loading of external resources by trusted widget fragments too.
 for tag in soup.find_all(True):
  for key in ('src','srcset','poster','data','href','xlink:href'):
   val=tag.get(key)
   if isinstance(val,str) and re.match(r'(?i)\s*(https?:)?//',val) and not (tag.name=='a' and key=='href'):warnings.append('组件外部资源被阻止: '+val[:120]);tag.attrs.pop(key,None)
 if re.search(r'(?i)\b(?:src|href)\s*=\s*["\'](?:https?:)?//', (ROOT/'assets/style.css').read_text(encoding='utf-8')):warnings.append('样式需检查外部资源')
 ids=[t['id'] for t in soup.select('[id]')];dups=sorted({x for x in ids if ids.count(x)>1});
 if dups:warnings.append('重复 DOM id: '+', '.join(dups[:10]))
 payload={'source':raw.decode('utf-8'),'messages':[{'role':m['role'],'content':m['content']} for m in messages],'attachments':list(attachments.values()),'report':report}
 css=(ROOT/'assets/style.css').read_text(encoding='utf-8');js=(ROOT/'assets/client.js').read_text(encoding='utf-8');widget_js='\n'.join(x[1] for x in used_js)
 if re.search(r'</script',widget_js,re.I):raise ValueError('widget js contains literal closing script tag')
 note=esc('离线归档 · '+report['scope']+'。原生平台功能不包含在本地重建中。外部链接需要联网。')+'<br>源消息 '+str(len(messages))+' 条 · 公式 '+str(report['math_svg'])+'/'+str(len(maths))+' · 附件 '+str(len(attachments))+' · '+str(len(warnings))+' 项保真提醒。'
 if warnings:note+='<details><summary>查看保真提醒</summary><ul>'+''.join('<li>'+esc(w)+'</li>' for w in warnings)+'</ul></details>'
 csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; frame-src blob: about:; media-src blob: data:; connect-src 'none'; base-uri 'none'; form-action 'none'"
 page=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="{esc(csp)}"><title>{esc(title)}</title><style>{css}</style></head><body><header class="top"><button id="nav-toggle">目录</button><strong>{esc(title)}</strong><input id="searchbox" type="search" placeholder="搜索对话，回车跳转" aria-label="搜索对话"><span id="searchcount"></span><button id="theme">切换主题</button><button id="source">保存原文 JSON</button><button id="print" class="print">打印</button></header><div class="shell"><nav id="sidebar" class="sidebar" aria-label="目录"><strong>对话目录</strong>{''.join(nav)}</nav><main class="main"><div class="notice">{note}</div>{soup}<footer class="end">离线对话档案 · 本地交互版</footer></main></div><div id="toast" class="toast" role="status"></div><div id="pdfmodal" role="dialog" aria-label="PDF预览"><header><strong id="pdfname"></strong><button id="pdfdownload" data-action="download" data-id="">保存原件</button><button id="pdfclose">关闭</button></header><iframe id="pdfviewer" title="PDF 预览" src="about:blank"></iframe></div><script id="archive-data" type="application/octet-stream">{b64(json_text(payload).encode())}</script><script>{js}</script><script>{widget_js}</script></body></html>'''
 page_bytes=page.encode('utf-8');report['output_bytes']=len(page_bytes);args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(page_bytes)
 reportpath=args.report or args.output.with_suffix('.report.json');reportpath.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2));
 if args.strict and warnings:sys.exit(2)
if __name__=='__main__':main()
