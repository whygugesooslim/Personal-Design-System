#!/usr/bin/env python3
"""Serve the built previews. Local previews and Pages share one public file list."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from http.client import HTTPConnection, HTTPException
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urlsplit
import argparse,json,os,socket,subprocess,sys,time,webbrowser
from contextlib import contextmanager
from io import BytesIO

ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'个人设计系统'))
from pds_local import inside, write
from pds_review import stamp
SERVICE='personal-design-preview'
STATE=ROOT/'tmp/preview/active-port'

# The catalog is the live third sample. Publish only each standalone page and its cover.
SOURCE=ROOT/'个人设计系统/source'
SAMPLES=json.loads(inside(ROOT, SOURCE/'site-navigation.json').read_text(encoding='utf-8'))['samples']
SAMPLE_FILES={f"整页样板/{p['folder']}/{filename}" for p in SAMPLES.values() if 'folder' in p
              for filename in ('index.html',p.get('cover','桌面.jpg'))}
LOCAL_IMAGES={str(ROOT/'整页样板'/p['folder']/'index.html') for p in SAMPLES.values() if p.get('localImages')}

HOME_PAGES = ('index.html', 'index.en.html')
# The offline toolkit and the preview publish only these library guides.
GUIDES = ('手册.md', '材料采用.md', '选材与项目维护.md', '页面接入与交互.md', '交付与复查.md', '经验与纠错.md')
THEMES = json.loads(inside(ROOT, SOURCE/'system.json').read_text(encoding='utf-8'))['themes']
HOME_IMAGES = {f'首页/{name}-{theme}.jpg'
               for name in ('reader','tickets','photos','poster','sales','motion')
               for theme in THEMES}


def public_paths():
    """Include generated files even when Git ignores them. Never walk the output tree."""
    from build import release_assets
    from project import load_json
    assets,_ = release_assets(load_json(inside(ROOT, ROOT/'个人设计系统/dist/portable.json')))
    names = SAMPLE_FILES | HOME_IMAGES | {
        *HOME_PAGES,
        '整页样板/展示/work-orders.webm', '整页样板/展示/motion-library.webm',
        '首页/common-tone.svg', '首页/cover.zh.png', '首页/cover.en.png',
        'LICENSE', '动效演示台-v1/index.html', '动效演示台-v1/comparison.html',
        '动效演示台-v1/source/app.js', '动效演示台-v1/source/catalog.css',
        '动效演示台-v1/source/comparison.js', '个人设计系统/index.html',
        '个人设计系统/source/handbook-cover.jpg', '个人设计系统/dist/effects.css',
    }
    names.update('个人设计系统/'+name for name in GUIDES)
    names.update(f'{folder}/design/{file}' for folder in ('个人设计系统','动效演示台-v1')
                 for file in ('index.css','index.js','reference.html','project.json'))
    names.update('个人设计系统/dist/'+name for name in assets
                 if Path(name).name==name and name.endswith(('.js','.css','.svg')))
    return names


def require_preview():
    python='py -3' if os.name=='nt' else 'python3'
    hint=(f'请在库根目录运行 {python} -m pip install -r 工具/requirements-dev.txt，'
          f'再运行 {python} -B 工具/check_docs.py --rebuild。')
    if not inside(ROOT,ROOT/'个人设计系统/dist/release.json').is_file():
        raise ValueError('尚未构建设计库。'+hint)
    from build import query_snapshot
    _,stale=query_snapshot()
    paths=set() if stale else public_paths()
    if not paths or any(not inside(ROOT,ROOT/name).is_file() for name in paths):
        raise ValueError('预览文件缺失或设计库有改动。'+hint)
    return paths


def manifest_id(paths):
    # Both file names and per-page image permissions are fixed at server startup.
    return stamp([sorted(paths),sorted(LOCAL_IMAGES)])


def inject_checker(body, checker):
    # Ignore closing-tag text inside scripts or comments, including after the document.
    class EndTag(HTMLParser):
        position = None
        def handle_endtag(self, tag):
            if tag=='body':
                self.position = self.getpos()
    html = body.decode('utf-8')
    parser = EndTag()
    parser.feed(html)
    parser.close()
    if parser.position is None:
        raise ValueError('整页样板缺少结束标签 </body>')
    line, column = parser.position
    offset = sum(len(row)+1 for row in html.split('\n',line-1)[:-1])+column
    return html[:offset].encode()+b'<script data-pds-inspect>'+checker+b'</script>'+html[offset:].encode()


def local_toolkit(url):
    """The current archive is a local download, never part of the Pages manifest."""
    from check_docs import (target, delivery_entries, inventory, delivery_guides,
                            package_current, ensure_current)
    path=inside(ROOT,target())
    if url!='/'+path.relative_to(ROOT).as_posix() or not path.is_file():
        return None
    ensure_current()
    data=path.read_bytes()
    if not package_current(BytesIO(data),delivery_entries(inventory(),delivery_guides())):
        return None
    return path.name,data


def public_file(url, paths=None):
    # No directory indexes, archived documents, scratch data, source code or packages.
    name=unquote(urlsplit(url).path).lstrip('/') or 'index.html'
    if '\\' in name or any(not part or part.startswith('.') or ':' in part for part in name.split('/')):
        return None
    if name not in (paths if paths is not None else public_paths()):
        return None
    path=inside(ROOT, ROOT/name)
    return path if path.is_file() else None

@contextmanager
def control_lock(path):
    with path.open('a+b') as handle:
        handle.seek(0,2)
        if not handle.tell():handle.write(b'0');handle.flush()
        handle.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(handle.fileno(),msvcrt.LK_LOCK,1)
            try:yield
            finally:
                handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(handle,fcntl.LOCK_EX)
            yield

def process_options(windows=None):
    windows=os.name=='nt' if windows is None else windows
    if windows:
        return {'creationflags':getattr(subprocess,'CREATE_NO_WINDOW',0x08000000)|getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0x00000200)}
    return {'start_new_session':True}

def preview_origin(port):
    return f'http://127.0.0.1:{port}/'

def identify(port, stop=False):
    conn=HTTPConnection('127.0.0.1',port,timeout=.6)
    try:
        conn.request('POST' if stop else 'GET','/__pds_preview__',
                     headers={'X-Preview-Root':quote(str(ROOT))})
        response=conn.getresponse()
        if response.status!=200:return None
        data=json.loads(response.read(4096))
        if isinstance(data,dict) and data.get('service')==SERVICE and data.get('root')==str(ROOT):
            return data
    except (OSError,ValueError,HTTPException):
        pass
    finally:
        conn.close()
    return None

def occupied(port):
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=.3):return True
    except OSError:return False

def serve(port, paths=None):
    if paths is None:paths=public_paths()
    manifest=manifest_id(paths)
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT),**kwargs)
        def guess_type(self, path):
            if path.lower().endswith('.js'):
                return 'text/javascript; charset=utf-8'
            if path.lower().endswith('.md'):
                return 'text/plain; charset=utf-8'
            return super().guess_type(path)
        def log_message(self, *args):
            pass
        def send_head(self):
            if self.headers.get('Host') not in {f'127.0.0.1:{port}',f'localhost:{port}'}:
                self.send_error(403);return None
            try:
                if self.path.startswith('/output/delivery/'):
                    toolkit=local_toolkit(urlsplit(self.path).path)
                    if toolkit is None:
                        self.send_error(404);return None
                    name,data=toolkit
                    self.send_response(200)
                    self.send_header('Content-Type','application/zip')
                    self.send_header('Content-Disposition',f'attachment; filename="{name}"')
                    self.send_header('Content-Length',str(len(data)))
                    self.end_headers()
                    return BytesIO(data)
                path=public_file(self.path,paths)
            except (ValueError,OSError,KeyError,TypeError):
                path=None
            if path is None:
                self.send_error(404);return None
            self.target=str(path)
            # Keep the standalone samples independent. Only this local response gets a checker.
            if path.suffix=='.html' and path.relative_to(ROOT).as_posix() in SAMPLE_FILES:
                checker=public_file('/个人设计系统/dist/check-geometry.js',paths)
                if checker is None:
                    self.send_error(404,'Missing local check-geometry.js');return None
                # Standalone pages only permit inline scripts. Leave their CSP intact.
                script=checker.read_bytes().replace(b'export function installGeometry(',b'function installGeometry(',1)
                body=inject_checker(path.read_bytes(),script+b'\ninstallGeometry(window.PersonalDesign);')
                self.send_response(200)
                self.send_header('Content-Type','text/html; charset=utf-8')
                self.send_header('Content-Length',str(len(body)))
                self.end_headers()
                return BytesIO(body)
            return super().send_head()
        def translate_path(self, path):
            return self.target
        def control(self):
            if (self.path!='/__pds_preview__' or self.headers.get('Origin') or
                    self.headers.get('X-Preview-Root')!=quote(str(ROOT))):
                self.send_error(403);return False
            body=json.dumps({'service':SERVICE,'root':str(ROOT),'pid':os.getpid(),'manifest':manifest}).encode()
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return True
        def do_GET(self):
            if self.path=='/__pds_preview__': self.control()
            else:super().do_GET()
        def do_POST(self):
            if self.control():self.server.shutdown()
        def end_headers(self):
            self.send_header('Cache-Control','no-store')
            # Only pages that open local files display object URLs. Never allow them for scripts or frames.
            pictures="'self' data: blob:" if getattr(self,'target',None) in LOCAL_IMAGES else "'self' data:"
            self.send_header('Content-Security-Policy', f"default-src 'none'; img-src {pictures}; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'")
            self.send_header('X-Content-Type-Options','nosniff')
            super().end_headers()
    with ThreadingHTTPServer(('127.0.0.1',port),Handler) as server:server.serve_forever()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['start','stop','status','serve'])
    parser.add_argument('--port',type=int)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    port=args.port if args.port is not None else 8879
    if not 1<=port<=65535:parser.error('端口须在1到65535之间。')
    if args.action in ('start','serve'):paths=require_preview()
    if args.action=='serve':serve(port,paths);return
    state=inside(ROOT,STATE)
    def saved_port():
        if args.port is None and state.is_file() and state.stat().st_size<=6:
            value=state.read_text(encoding='ascii').strip()
            if value.isdecimal() and 1<=int(value)<=65535:
                return int(value)
        return port
    if args.action=='status':
        port=saved_port()
        info=identify(port)
        print(json.dumps({**(info or {}),'running':bool(info),'port':port,'origin':preview_origin(port)},ensure_ascii=False))
        return
    state.parent.mkdir(parents=True,exist_ok=True)
    with control_lock(inside(ROOT,state.with_name('control.lock'))):
        if args.port is None:
            saved=saved_port()
            if identify(saved):
                port=saved
            elif args.action=='start':
                while port<65535 and occupied(port):
                    port+=1
        info=identify(port)
        # Never reuse a stale allowlist after a rebuild in the same source directory.
        if args.action=='stop' or (info and info.get('manifest')!=manifest_id(paths)):
            if not info:
                print('本项目的预览服务未运行。');return
            if not identify(port,stop=True):raise SystemExit('服务未确认关闭请求。')
            deadline=time.monotonic()+3
            while occupied(port) and time.monotonic()<deadline:time.sleep(.05)
            if identify(port):raise SystemExit('服务尚未退出，请稍后再次关闭。')
            if args.action=='stop':
                if state.is_file() and state.read_text(encoding='utf-8')==str(port):state.unlink()
                print('设计预览服务已关闭。浏览器标签页可自行关闭。');return
            info=None
        if not info:
            if occupied(port):raise SystemExit(f'端口{port}已由其他程序占用；未改动该程序。')
            process=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'serve','--port',str(port)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True,**process_options())
            deadline=time.monotonic()+4
            while time.monotonic()<deadline:
                if process.poll() is not None:break
                info=identify(port)
                if info:break
                time.sleep(.05)
            if not info:
                if process.poll() is None:process.terminate()
                raise SystemExit('未能启动。可用 serve 命令在前台查看原因。')
        if args.port is None:write(ROOT,state,str(port))
        url=preview_origin(port)+quote('动效演示台-v1/index.html')
        print('设计预览服务已运行。关闭此终端窗口不会停止服务。')
        print(url)
        if not args.no_browser:
            if not webbrowser.open(url):print('请复制上方地址到普通浏览器。')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as exc:raise SystemExit(str(exc))
