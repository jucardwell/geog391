import re,subprocess,sys,json
src=open('/home/user/geog391/activities.qmd').read()
body=re.match(r'---\n.*?\n---\n(.*)',src,re.S).group(1)
body=re.sub(r'\]\((?!http)([\w-]+)\.qmd(#[\w-]+)?\)',lambda m:'](https://jucardwell.github.io/geog391/'+m.group(1)+'.html'+(m.group(2) or '')+')',body)
parts=re.split(r'^## ',body,flags=re.M)
intro=parts[0].strip()
months={'January':'01','February':'02','March':'03','April':'04'}
out=[]
for p in parts[1:]:
    head,rest=p.split('\n',1)
    head=re.sub(r'\s*\{#[^}]*\}','',head).strip()
    m=re.match(r'\w+, (\w+) (\d+): (.*)',head)
    mm,dd,name=months[m.group(1)],int(m.group(2)),m.group(3)
    fname=f'2027-{mm}-{dd:02d} {name}'
    md=f'# {head}\n\n{intro}\n\n{rest}'
    path=f'act/{mm}{dd:02d}.md'; open(path,'w').write(md)
    subprocess.run(['pandoc',path,'-o',path[:-3]+'.docx','--reference-doc=/home/user/geog391/docx_export/tools/reference.docx','--resource-path','/home/user/geog391','-M','lang=en-US','-M',f'title-meta={head}'],check=True)
    out.append((path[:-3]+'.docx',fname,'Case Study' in md or 'case study' in md))
json.dump(out,open('act/list.json','w'),indent=0)
