# usage: page2docx.py <src.qmd|md> <doc title> <out.docx> [prepend.md ...]
import re,sys,subprocess,json,os,yaml
repo='/home/user/geog391'; SITE='https://jucardwell.github.io/geog391/'
src,title,out=sys.argv[1:4]; extra=sys.argv[4:]
V=yaml.safe_load(open(f'{repo}/_variables.yml'))
def load(p):
    t=open(os.path.join(repo,p)).read()
    t=re.sub(r'^---\n.*?\n---\n','',t,flags=re.S)
    return re.sub(r'\{\{< include (\S+) >\}\}',lambda m:load(m.group(1)),t)
def html2md(h):
    h=re.sub(r'<div class="legend-title">.*?</div>','',h)
    h=h.replace('</span><span','</span>; <span').replace('<span class="row-links">',': <span>').replace('</a><a','</a>, <a')
    h=re.sub(r'href="(?!http|#|mailto)([^"#]+)',lambda m:'href="'+SITE+m.group(1),h)
    h=re.sub(r'<span class="visually-hidden">([^<]*)</span>',r'\1',h)
    return subprocess.run(['pandoc','-f','html','-t','markdown-raw_html-native_divs-native_spans-fenced_divs-bracketed_spans-link_attributes'],input=h,capture_output=True,text=True).stdout
body=''.join(load(e)+'\n\n' for e in extra)+load(src)
body=re.sub(r'```\{=html\}\n(.*?)\n```',lambda m:html2md(m.group(1)),body,flags=re.S)
body=re.sub(r'\{\{< var (\w+) >\}\}',lambda m:str(V[m.group(1)]),body)
body=re.sub(r'\]\((?!http|#)([\w-]+)\.(?:qmd|html)(#[\w-]+)?\)',lambda m:']('+SITE+m.group(1)+'.html'+(m.group(2) or '')+')',body)
body=re.sub(r'\]\(#([\w-]+)\)',r'](\1)',body) if False else body
body=body.replace('{fig-alt=','{alt=')
md=f'# {title}\n\n'+body
alts=re.findall(r'!\[[^\]]*\]\([^)]*\)(?:\{[^}]*?alt="([^"]*)"[^}]*\})?',md)
mdp=out[:-5]+'.md'; open(mdp,'w').write(md)
subprocess.run(['pandoc',mdp,'-f','markdown','-o',out,'--reference-doc=/home/user/geog391/docx_export/tools/reference.docx','--resource-path',repo,'-M','lang=en-US','-M',f'title-meta={title}'],check=True)
json.dump(alts,open(out[:-5]+'.alts.json','w'))
subprocess.run(['python3','/home/user/geog391/docx_export/tools/fixalt.py',out,out[:-5]+'.alts.json'],check=True)
