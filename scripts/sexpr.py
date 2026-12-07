"""Minimal KiCad S-expression reader/writer; preserves atom vs quoted string."""
import re,json
from pathlib import Path
class Q(str):pass
def parse(text):
 stack=[];root=[];cur=root
 for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',text):
  if t=='(':
   n=[];cur.append(n);stack.append(cur);cur=n
  elif t==')':cur=stack.pop()
  else:cur.append(Q(json.loads(t)) if t.startswith('"') else t)
 assert not stack and len(root)==1
 return root[0]
def emit(n):
 if isinstance(n,list):return '('+' '.join(emit(x) for x in n)+')'
 return json.dumps(str(n)) if isinstance(n,Q) else str(n)
def get(n,k):return [v for v in n if isinstance(v,list) and v and v[0]==k]
def walk(n):
 yield n
 for v in n:
  if isinstance(v,list):yield from walk(v)
def load(p):return parse(Path(p).read_text())
def save(p,n):Path(p).write_text(emit(n)+'\n')
