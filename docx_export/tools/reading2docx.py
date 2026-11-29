import json,re,sys,subprocess,os
repo='/home/user/geog391'; slug=sys.argv[1]; out=sys.argv[2]
src=open(f'{repo}/reading-{slug}.qmd').read()
fm,body=re.match(r'---\n(.*?)\n---\n(.*)',src,re.S).groups()
title=re.search(r'title:\s*"?(.*?)"?\s*$',fm,re.M).group(1)
# fig-alt -> alt (pandoc uses alt attr for image description)
body=body.replace('{fig-alt=','{alt=')
body=re.sub(r'\]\((?!http)([\w-]+)\.qmd(#[\w-]+)?\)',lambda m:'](https://jucardwell.github.io/geog391/'+m.group(1)+'.html'+(m.group(2) or '')+')',body)
qpath=f'{repo}/quizzes/{slug}.json'
quiz='';key=''
if os.path.exists(qpath):
    q=json.load(open(qpath))['questions']
    L=[] if re.search(r'^## Reading Quiz',body,re.M) else ['## Reading Quiz','']
    K=[f'# Reading Quiz Answer Key: {title}','']
    for i,item in enumerate(q,1):
        L.append(f'{i}. {item["q"]}\n')
        for j,o in enumerate(item['options']):
            L.append(f'    {"ABCDEFG"[j]}.  {o}')
        L.append('')
        a=item['answer']
        K.append(f'{i}. {item["q"]}\n\n    **Answer:** {"ABCDEFG"[a]}. {item["options"][a]}\n\n    {item.get("why","")}\n')
    quiz='\n'.join(L); key='\n'.join(K)
body=re.sub(r'::: \{\.reading-quiz[^}]*\}\n:::\n?',quiz,body)
md=f'# {title}\n\n'+body
alts=re.findall(r'!\[[^\]]*\]\([^)]*\)(?:\{[^}]*?alt="([^"]*)"[^}]*\})?',md)
json.dump(alts,open(f'{out}/{title}.alts.json','w'))
os.makedirs(out,exist_ok=True)
def conv(text,name):
    p=f'/tmp/{name}.md'; open(p,'w').write(text)
    subprocess.run(['pandoc',p,'-f','markdown','-o',f'{out}/{name}.docx','--reference-doc=/home/user/geog391/docx_export/tools/reference.docx','--resource-path',repo,'-M','lang=en-US','-M',f'title-meta={title}'],check=True)
conv(md,f'Reading - {title}')
if key: conv(key,f'Reading Quiz Answer Key - {title}')
