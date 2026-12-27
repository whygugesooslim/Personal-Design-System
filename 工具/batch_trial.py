#!/usr/bin/env python3
"""Generate independent offline examples for the local gallery and browser checks."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
SYSTEM=ROOT/'个人设计系统'
sys.path.insert(0,str(SYSTEM))
from pds_local import inside, write
from examples import PAGES, render


def write_trials(folder):
    folder=inside(ROOT,folder)
    pages={folder/(title+'.html'):render(key) for key,(title,_) in PAGES.items()}
    folder.mkdir(parents=True,exist_ok=True)
    for target,html in pages.items():
        write(ROOT,target,html)
    return list(pages)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stdout',choices=PAGES)
    args=parser.parse_args()
    if args.stdout:
        print(render(args.stdout))
    else:
        for target in write_trials(ROOT/'output/试样'):
            print(target)
