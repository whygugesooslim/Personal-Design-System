"""Optional business examples. Only the library can generate them."""
from html import escape
from pathlib import Path

from export import install
from pds_local import boundary, creating, inside, write
from project import library_release, load_json, project_entries
from . import batch, proofread, reorder

SYSTEM = Path(__file__).resolve().parents[1]
PAGES = {name: (data[0],batch) for name,data in batch.EXAMPLES.items()}
PAGES.update(proofread=('长文校对', proofread), reorder=('播出编排', reorder))


def sources(module):
    path = inside(SYSTEM,Path(module.__file__))
    return path,inside(SYSTEM,path.with_suffix('.js'))


def config(name):
    defaults = load_json(inside(SYSTEM, SYSTEM/'templates/project.json'))
    return dict(defaults, id=name, baseline=library_release(), materials=PAGES[name][1].MATERIALS)


def render(name, *, candidate=None):
    title,module = PAGES[name]
    # The project entry includes the full MIT notice, retained in the standalone script.
    entry = project_entries(SYSTEM/'design/project.json',candidate=candidate or config(name))
    script = sources(module)[1].read_text(encoding='utf-8')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · 组合范例</title><link rel="icon" href="data:,">
<style>{entry['css']}{module.CSS}</style></head>
<body class="pds" data-pds-project="{name}">{module.content(name)}
<script type="module">{entry['js']}
{script}</script></body></html>
'''


def example(name=None, destination=None):
    if not name:
        return {'examples':{key:title for key,(title,_) in PAGES.items()},
                'next':'用 example 名称 查看材料和源码路径，追加新目录生成可双击的范例。'}
    if name not in PAGES:
        raise ValueError('未知范例。可选 '+', '.join(PAGES))
    title,module = PAGES[name]
    result = dict(title=title,materials=module.MATERIALS,
                  sources=[p.relative_to(SYSTEM.parent).as_posix() for p in sources(module)])
    if destination:
        candidate = config(name)
        target = boundary(destination)
        with creating(target) as stage:
            install(stage,candidate)
            write(stage,stage/'index.html',render(name,candidate=candidate))
        result['entry'] = str(target/'index.html')
    return result
