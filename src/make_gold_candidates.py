"""Create page-level candidates for human gold-label verification; does NOT auto-label."""
import argparse,csv,re
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1]
def terms(s): return set(re.findall(r'[a-z0-9]{3,}',s.lower()))
def main():
 ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--questions',default='eval/questions.csv'); ap.add_argument('--top_pages',type=int,default=5); a=ap.parse_args()
 qs=list(csv.DictReader((ROOT/a.questions).open(encoding='utf-8-sig',newline='')))
 manifest=list(csv.DictReader((ROOT/'data/manifest.csv').open(encoding='utf-8-sig',newline='')))
 pages=[]
 for row in manifest:
  p=ROOT/'data/pdfs'/row['filename']
  if not p.exists(): continue
  try:
   doc=fitz.open(p)
   for i,page in enumerate(doc,1):
    txt=page.get_text('text')
    if txt.strip(): pages.append((p.stem,row['filename'],row.get('title',''),i,txt))
  except Exception as e: print('PDF ERROR',p,e)
 out=ROOT/'eval/gold_candidates.csv'; fields=['question_id','question','candidate_rank','candidate_doc_id','candidate_filename','candidate_title','candidate_page','overlap_terms','verified_gold?','review_notes']
 with out.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
  for q in qs:
   qterms=terms(q['question']); ranked=[]
   for docid,fn,title,page,txt in pages:
    overlap=qterms & terms(txt); score=len(overlap)/max(1,len(qterms))
    if score: ranked.append((score,docid,fn,title,page,','.join(sorted(overlap))))
   ranked.sort(reverse=True)
   for rank,item in enumerate(ranked[:a.top_pages],1):
    score,docid,fn,title,page,matched=item
    w.writerow({'question_id':q.get('question_id',''),'question':q['question'],'candidate_rank':rank,'candidate_doc_id':docid,'candidate_filename':fn,'candidate_title':title,'candidate_page':page,'overlap_terms':matched,'verified_gold?':'NO','review_notes':'Open source PDF and confirm answer-bearing passage; do not accept candidate automatically.'})
 print(f'Created {out}. Manually verify each question against the original PDF before copying a gold page into questions.csv.')
if __name__=='__main__': main()
