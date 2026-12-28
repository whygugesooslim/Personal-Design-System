#!/usr/bin/env python3
"""Generate independent offline examples for the local gallery and browser checks."""
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT=Path(__file__).resolve().parents[1]
SYSTEM=ROOT/'个人设计系统'
sys.path.insert(0,str(SYSTEM))
from pds_local import inside, write
from examples import PAGES, render
from project import ensure_current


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
    parser.add_argument('--long',action='store_true',help='仅为滚动测试扩充播出单或审批列表')
    args=parser.parse_args()
    try:
        ensure_current()
    except ValueError as error:
        parser.error(str(error))
    # Only the disposable browser fixture gets extra data. Render through the normal application.
    if args.long:
        if args.stdout=='reorder':
            from examples import reorder
            titles='天气 城市路况 早间访谈 旧物故事 晨读 一周影讯 听众来电 街巷声音 公园晨练 新展推荐 周末市集 小店探访 生活问答 音乐手记 校园报道 天气更新'
            reorder.SHOWS[-1:-1]=[(f'show{i}',title,90+i,60) for i,title in enumerate(titles.split())]
        elif args.stdout=='approval':
            from examples import batch
            batch.EXAMPLES['approval'][-1].extend((f'HT-{100+i}',f'{i} 号厅设备检修','工程',10+i) for i in range(1,17))
        else:
            parser.error('--long 需要 --stdout reorder 或 --stdout approval')
    if args.stdout:
        print(render(args.stdout))
    else:
        for target in write_trials(ROOT/'output/试样'):
            print(target)
