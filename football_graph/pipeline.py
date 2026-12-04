"""Single entry point. Offline default; --online enables Wikipedia collection/resolution."""
import argparse,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def run(script,*args):
    subprocess.run([sys.executable,str(ROOT/script),*args],check=True,cwd=ROOT)

def main():
    p=argparse.ArgumentParser();p.add_argument('--online',action='store_true')
    p.add_argument('--language',choices=['en','vi','both'],default='both')
    p.add_argument('--limit',type=int,default=0);args=p.parse_args()
    if args.online:run('collect_wikipedia.py','--language',args.language,'--limit',str(args.limit))
    run('extract_relations.py')
    if args.online:run('resolve_entities.py')
    run('build_dataset.py')
    run('write_run_report.py')
    if not (ROOT/'pipeline_data/output/manual_audit.json').exists():run('evaluate_extraction.py','prepare')

if __name__=='__main__':main()
