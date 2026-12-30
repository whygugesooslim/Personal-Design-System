"""One independent visual review, scoped to a task, never to a project alone.

A plain CLI can prepare a handoff or record a reported opinion. Only a host
integration that owns the actual isolated call can bind a final result to it.
No background process, external service or automatically installed hooks.
"""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import secrets
import sys
import tempfile
import time

from pds_local import boundary, inside, local_file, marked, write_bytes

EDGES = ('首次打开、翻页、切换或程序定位停稳后，看下沿最后一组内容与必要操作是否完整，'
         '也看上沿有无截字。长文可跨屏，核对行字。自由滚动途中不判。')
WATCH = ('按正常尺寸看完整视口。预期主体本身和全页最抢眼的其他内容，哪个先抓住视线？'
         '等权时有没有谁意外突出？位置靠前、容器醒目或局部改色都不能代替比较。'
         '顺着画面用一步。' + EDGES + '有偏差就调整，必要时重新构图，改后复看。')
HANDOFF = ('自改复看后私留一句观察。细化前请空白上下文的独立助手看同稿一次，先回答用户问题，再预测下一步。'
           '只交原图、中性任务和必要限制，勿传命题、备选、原始数据、答案、自评或首稿验证点。')
REVIEW = ('把自己当作用户，用两三句话作答。记住第一眼看到的内容，先用图中原文或读数回答用户问题，'
          '区分图上未给和看不清。为查清缺口或继续使用，你会从哪一处做什么，预期看到什么？'
          '找不到就直说，阅读可说从哪句接着读，未操作不能说成功。'
          '再说第一眼看到了什么。与全页最抢眼的其他内容相比，突出的是主体本身还是它所在的区域？'
          '允许等权和从清楚的入口分步查看。给出通过、提醒、调整或重构。'
          '真有妨碍才要求改，点明最重要的一处、影响和改法，保留有效表达。重构须说明局部调整为何不足。'
          '另有明确截断的行字或必要操作，简述位置。证据不足就说缺什么。')
COMPARE = ('若有误读或走错，查清原因，修正实际障碍。对照两人第一眼看到的内容，核实明确的截断。改后自行复看，不再派审。')
FOLLOW_UP = ('即使通过，也要对照原材料核实回答，从指出的入口实际走一步，比较预期与结果。'
             '缺回答或预测就自行补查。' + COMPARE)
SELF_CHECK = '自行按原任务读图，对照原材料，从可见入口实际走一步，说明缺项，不再派审。'
MEASURE = ('如需量出裁切，把 review measure --items "tbody tr" 的标准输出直接传给现有浏览器的 '
           'page.evaluate，查看 cuts。换用实际选择器，操作用 --actions，横排正文用 --text。')
ROUTES = {
    'codex': '复用可转交的图，只有路径时用 view_image 看图。用 spawn_agent，显式 fork_turns="none"。等待被唤醒时核对原任务的最终回复。',
    'antigravity': '浏览器代理返回完整视口的会话图片及可读引用。主创自行读图。用临时独立子代理复核，勿复用浏览器代理。',
    'dsh': '复用可读附件或 read_image 读图。代码模式须把图片带回主模型。用独立 spawn，勿继承历史。按原任务取最终意见。',
    'native': '用原生看图和独立空白子任务。不能转交同一图或隔离历史时，自行复看并说明缺项。',
}


def _environment():
    hints = {}
    for host, name in (('codex', 'CODEX_THREAD_ID'), ('dsh', 'DSH_SESSION_ID')):
        if os.environ.get(name):
            hints[host] = os.environ[name]
    if os.environ.get('DSH_SHELL'):
        hints.setdefault('dsh', '')
    if os.environ.get('TERM_PROGRAM', '').lower() == 'antigravity':
        hints['antigravity'] = ''
    return next(iter(hints.items())) if len(hints) == 1 else ('native', '')


def selection_guidance():
    root = Path(__file__).resolve().parents[1]
    guide = inside(root, root/'AGENTS.md').read_text(encoding='utf-8')
    return marked(guide, 'selection')[1].strip()


def page_guidance():
    return '画面成形后，看主体本身和最抢眼的其他内容哪个先入眼。几项并重时，看有没有一项意外突出。' + selection_guidance()


def add_check_options(parser):
    parser.add_argument('--page', action='store_true', help='整页任务，分开提示视觉比较与独立意见')
    parser.add_argument('--review', metavar='ID', help='关联本任务的固定稿件，仅核对已有记录')


def add_parser(commands):
    parser = commands.add_parser('review', allow_abbrev=False,
        help='整页看稿和可选的同稿转交',
        description='默认只显示原生复核指引。已有原生委派时直接收回意见，不必登记。'
        '需要固定稿件时，prepare 用 --via 指定本次确实能独立读图的通道，标准输入传 JSON。'
        '填写 goal（中性用户任务）、observation（私评）、自改后看过的 image（PNG）路径或固定 attachment 引用。可附 constraints、'
        'view（页面状态）、entry（项目入口）和 webRoot（框架站点根）。只转交返回的 request。'
        'result 从标准输入读取 draft、reading（读图回答）、step（下一步预测）、observation 和 verdict。'
        '重构另给 conflict。旧回执标出缺项。转述不能核实独立来源。'
        'status 查原任务，changed 标记已改稿，cancel 或 close 清理本次临时材料。')
    parser.add_argument('action', nargs='?', default='guide',
                        choices=('guide', 'measure', 'prepare', 'result', 'status', 'changed', 'cancel', 'close'))
    group = parser.add_argument_group('measure', MEASURE + '仅测当前几何边界，不写入成品，不判断视觉主次。')
    for key, label in (('items', '条目'), ('actions', '操作'), ('text', '横排正文段落')):
        group.add_argument('--'+key, metavar='CSS', help=label+'选择器')
    parser.add_argument('--task', help='本次整页任务的唯一标识，恢复时沿用原值')
    parser.add_argument('--via', choices=tuple(ROUTES), help='只选本次可用的隔离委派通道，不授予权限')
    parser.add_argument('--project', type=Path, help='关联交付检查时指定同一项目目录')


def _measure(selectors):
    """Return one local expression, for an existing browser to evaluate in place."""
    from project import DIST, ensure_current
    if not selectors or any(not s.strip() for s in selectors.values()):
        raise ValueError('measure 请用 --items、--actions 或 --text 指定实际页面的 CSS 选择器。')
    ensure_current()
    script = inside(DIST, DIST/'check-geometry.js').read_text(encoding='utf-8')
    _, start, body = script.partition('/* measure-view:start */')
    body, end, _ = body.partition('/* measure-view:end */')
    if not start or not end:
        raise ValueError('当前构建缺少独立的视口测量工具。')
    return '(() => {' + body + 'return measureView(' + json.dumps(selectors) + ');})()'


def run(args):
    selectors = {k: vars(args)[k] for k in ('items', 'actions', 'text') if vars(args).get(k) is not None}
    if args.action == 'measure':
        return _measure(selectors)
    if selectors:
        raise ValueError('选择器只用于 review measure。')
    hint, owner = _environment()
    if args.action == 'guide':
        return dict(route=ROUTES[args.via or hint], watch=WATCH, handoff=HANDOFF,
                    instruction=REVIEW, compare=FOLLOW_UP, measure=MEASURE)
    task = ReviewTask(args.task, owner, hint, args.project)
    if args.action == 'prepare':
        if not args.via:
            return dict(status='unavailable', reason='没有确认能隔离委派并转交同一图的通道。', next=SELF_CHECK)
        return task.prepare(_stdin(), via=args.via)
    if args.action == 'result':
        return task.report(_stdin(raw=True))
    if args.action in ('close', 'cancel'):
        return task.close(args.action)
    if args.action == 'changed':
        task.changed()
    return task.status()


def _stdin(*, raw=False):
    if sys.stdin.isatty():
        raise ValueError('请通过标准输入提供 JSON，勿在命令参数中写入作者观察。')
    if raw:
        return sys.stdin.read()
    data = json.load(sys.stdin)
    if not isinstance(data, dict):
        raise ValueError('需要一个 JSON 对象。')
    return data


def attach_check(result, args, root):
    if not (args.review or args.page):
        if root and result.get('remaining'):
            result['remaining'] += '整页任务加 --page。'
        return result
    from pds_review import VISUAL_NOTE
    visual = dict(image='unknown', author='unknown', independent='unverified')
    if args.review:
        hint, owner = _environment()
        try:
            visual = ReviewTask(args.review, owner, hint, root).status(pages=result.get('pages', []))
        except (ValueError, OSError, ImportError) as error:
            visual['reason'] = str(error)
    result['visual'] = visual
    result['remaining'] = (VISUAL_NOTE + EDGES + '只补查遗漏和改动处。'
                           '独立复核按同稿实际回传说明，缺少意见时注明原因。'
                           + ('' if visual.get('next') else '核实读图回答和下一步预测，未取得时自行对照材料并实际用一步。')
                           + result.get('remaining', '') + '需量出裁切时见 review measure --help。')
    return result


# Keep the task database in a private temporary directory, never in a project.
# SQLite serializes claims across processes and releases its lock on a crash.
# Only the optional review path needs sqlite3. There is no open transaction
# while a host tool is running.
def _store(root):
    temp = Path(tempfile.gettempdir()).resolve()
    if any(temp.is_relative_to(path) for path in (root, Path(__file__).resolve().parents[1]) if path):
        raise ValueError('请使用项目和库之外的临时目录。')
    store = boundary(temp / ('pds-review-v3-' + str(getattr(os, 'getuid', lambda: 'local')())))
    store.mkdir(mode=0o700, exist_ok=True)
    if os.name == 'posix' and (store.stat().st_uid != os.getuid() or store.stat().st_mode & 0o077):
        raise ValueError('临时目录不属于当前用户或权限过宽。')
    return store


def _required(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('缺少' + label)
    return value.strip()


def _picture(store, draft):
    if not re.fullmatch('[a-f0-9]{32}', draft):
        raise ValueError('稿件标识无效。')
    return inside(store, store / (draft + '.png'))


def _image_bytes(path):
    import struct
    import zlib
    path = boundary(_required(path, '当前截图路径'))
    if not path.is_file():
        raise ValueError('当前稿件不可读，请先补图。')
    data = path.read_bytes()
    # Validate the PNG container before making a private copy. This is not
    # evidence that either observer received or inspected the pixels.
    offset, chunks = 8, set()
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        while offset + 12 <= len(data):
            size, kind = struct.unpack_from('>I4s', data, offset)
            end = offset + 8 + size
            if end+4 > len(data) or zlib.crc32(data[offset+4:end]) != int.from_bytes(data[end:end+4], 'big'):
                break
            if offset == 8 and (kind != b'IHDR' or size != 13 or not all(struct.unpack_from('>II', data, 16))):
                break
            if kind == b'IEND':
                if size == 0 and end+4 == len(data) and b'IDAT' in chunks:
                    return data
                break
            chunks.add(kind)
            offset = end + 4
    raise ValueError('需要完整的 PNG 截图，其他格式请转交原生固定附件。')


def _packet(via, draft, data, reference):
    goal = _required(data.get('goal'), '中性任务说明')
    constraints = data.get('constraints', '')
    if not isinstance(constraints, str):
        raise ValueError('constraints 只填写用户明确要求。')
    # Allowlist, never interpolate the private observation or any tool history.
    facts = dict(draft=draft, goal=goal, constraints=constraints, **reference)
    prompt = ('独立看稿。只读指定画面，不读历史、其他文件或设计说明，不修改、不再委派。'
              + REVIEW + ' 返回 JSON，含 draft 原值、reading（读图回答）、step（入口、动作和预期，'
              '找不到入口填“未找到”）、observation（首眼和依据）、verdict（裁定）。'
              '重构另给 conflict。看不到图或证据不足时 verdict 填“暂不裁定”，写明缺项。\n'
              + json.dumps(facts, ensure_ascii=False))
    name = 'review_' + draft[:12]
    if via == 'codex':
        return dict(tool='spawn_agent', args=dict(task_name=name, fork_turns='none', message=prompt))
    if via == 'dsh':
        return dict(tool='subagent', args=dict(description='独立看稿', prompt=prompt))
    if via == 'antigravity':
        # The host supplies the installed tool schema. No permanent role file.
        return dict(tool='invoke_subagent', role=name, define='define_subagent', prompt=prompt,
                    permissions='仅限读图与回传，不写文件、不启用 MCP 或二次委派')
    return dict(prompt=prompt, context='isolated')


def _check_opinion(draft, opinion):
    if isinstance(opinion, str):
        try:
            opinion = json.loads(opinion)
        except ValueError:
            opinion = None
    if not isinstance(opinion, dict) or opinion.get('draft') != draft:
        raise ValueError('没有收到同一稿件的意见。')
    verdict = opinion.get('verdict')
    if verdict == '暂不裁定':
        raise ValueError('暂不裁定。' + str(opinion.get('observation') or '证据不足。'))
    if verdict not in ('通过', '提醒', '调整', '重构'):
        raise ValueError('缺少有效裁定。')
    result = {}
    for key in ('reading', 'step'):
        text = opinion.get(key)
        # Only bare acknowledgements are ignored. Never grade the wording or guess the right answer.
        if isinstance(text, str) and text.strip().rstrip('。.!！').lower() not in (
                '', verdict, '通过', '已通过', '无', '正常', '没问题', 'ok'):
            result[key] = text.strip()
    result.update(observation=_required(opinion.get('observation'), '可定位的观察'), verdict=verdict)
    if verdict == '重构':
        result['conflict'] = _required(opinion.get('conflict'), '局部修补仍然无效的原因')
    return result


def _use_evidence(opinion):
    """Check only what was reported. The author checks truth against the work."""
    answer = opinion.get('reading')
    prediction = opinion.get('step', '').rstrip('。.!！')
    if answer and prediction and prediction != '未找到':
        return dict(useEvidence='reported', next=FOLLOW_UP)
    read = '对照原材料核实回答。' if answer else '缺少读图回答。自行回答用户问题，对照原材料。'
    if not prediction:
        step = '缺少下一步预测。自行从画面找入口，实际走一步，核对结果。'
    elif prediction == '未找到':
        step = '复核者没找到入口。回到同稿实际走一步，看画面给了什么线索。'
    else:
        step = '按预测实际走一步，核对结果。'
    evidence = 'partial' if answer or prediction else 'missing'
    return dict(useEvidence=evidence, next=read + step + COMPARE)


def _snapshot(project, entry, web_root):
    """Capture the selected page and its local style/script graph, not sibling pages."""
    from pds_links import Site

    class Page(Site):
        def link(self, owner, url, kind='link', *, base=None):
            if kind in ('style', 'script', 'module', 'classic'):
                return super().link(owner, url, kind, base=base)

    page = local_file(project, project, entry)
    if page.suffix.lower() not in ('.htm', '.html') or not page.is_file():
        return {}
    site = Page(project, profile='host', web_root=inside(project, project / web_root))
    try:
        site.inspect(page)
    except (OSError, ValueError):
        # Unresolved paths are handled by check. Keep any evidence already found.
        pass
    files = {}
    for path in site.docs:
        try:
            files[path.relative_to(project).as_posix()] = sha256(inside(project, path).read_bytes()).hexdigest()
        except (OSError, ValueError):
            continue
    return files if page.relative_to(project).as_posix() in files else {}


def _outdated(project, files):
    for name, digest in files.items():
        try:
            if sha256(inside(project, project / name).read_bytes()).hexdigest() == digest:
                continue
        except (OSError, ValueError):
            pass
        return name


class ReviewTask:
    """A unique whole-page task, not an entire thread or a directory.

    Native integrations pass the real parent session and a task-specific ID.
    The CLI can pass an environment hint for scoping, never as a receipt.
    """

    def __init__(self, task, owner, host='native', project=None):
        self.task = _required(task, '本次整页任务的唯一标识 --task')
        self.owner = owner
        self.host = host
        self.project = boundary(project) if project else None
        self.store = _store(self.project)
        self.key = sha256(json.dumps([host, owner, self.task]).encode()).hexdigest()

    @contextmanager
    def _record(self, create=False, optional=False):
        import sqlite3
        from contextlib import closing
        path = inside(self.store, self.store / 'tasks.sqlite')
        now = int(time.time())
        try:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('PRAGMA secure_delete=ON')
                db.execute('BEGIN IMMEDIATE')
                db.execute('CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, updated INTEGER, data TEXT)')
                expiry = now - 48*3600
                for (text,) in db.execute('SELECT data FROM tasks WHERE updated < ?', (expiry,)):
                    self._remove_image(json.loads(text))
                db.execute('DELETE FROM tasks WHERE updated < ?', (expiry,))
                row = db.execute('SELECT data FROM tasks WHERE id=?', (self.key,)).fetchone()
                if not row and not create:
                    if optional:
                        yield None
                        return
                    raise ValueError('没有本次任务的可核对记录。')
                state = json.loads(row[0]) if row else dict(status='open', project=str(self.project or ''))
                if state['project'] != str(self.project or ''):
                    raise ValueError('复核记录属于另一项目或未关联当前目录。')
                changed = _outdated(self.project, state.get('files', {}))
                if changed:
                    self._invalidate(state, changed + ' 已变化或不可读。')
                yield state
                if not state:
                    db.execute('DELETE FROM tasks WHERE id=?', (self.key,))
                elif not row or json.loads(row[0]) != state:
                    db.execute('INSERT OR REPLACE INTO tasks VALUES (?, ?, ?)',
                               (self.key, now, json.dumps(state, ensure_ascii=False)))
        except sqlite3.Error as error:
            raise ValueError('无法核对临时任务状态。请按原生任务确认，勿重复委派。') from error

    def _remove_image(self, state):
        if state.get('digest'):
            _picture(self.store, state['draft']).unlink(missing_ok=True)

    def _intact(self, state):
        if not state.get('digest'):
            return True
        try:
            data = _picture(self.store, state['draft']).read_bytes()
            return sha256(data).hexdigest() == state['digest']
        except (ValueError, OSError):
            return False

    def _summary(self, state):
        if state is None:
            return dict(status='closed', independent='unverified')
        result = {k: state[k] for k in ('status', 'draft', 'reason', 'child', 'view', 'opinion', 'paused') if k in state}
        result['image'] = state.get('image', 'unknown')
        result['author'] = 'recorded' if state.get('observation') else 'unknown'
        result['independent'] = state.get('source', 'unverified')
        if 'opinion' in state:
            result.update(_use_evidence(state['opinion']))
        elif state['status'] in ('incomplete', 'timeout'):
            result['next'] = SELF_CHECK
        if 'draft' in state:
            result['scope'] = '仅对应所列固定稿件。业务页面改动后须复看，不能沿用为新稿结论。'
        return result

    def status(self, pages=None):
        with self._record() as state:
            if pages is not None and state.get('entry') not in pages:
                raise ValueError('缺少当前交付入口与该稿件的对应证据。')
            if not self._intact(state):
                return dict(status='invalid', image='missing', author='unknown',
                            independent='unverified', reason='固定稿件失效，请自行复看。')
            if pages is not None and not state.get('files') and state['status'] != 'changed':
                return dict(status='unlinked', image='unknown', author='unknown', independent='unverified',
                            reason='无法核对当前入口内容。已有意见仅对应原固定稿件。')
            return self._summary(state)

    def prepare(self, data, *, via, native=False):
        """Reserve the one request before dispatch. A bad input never claims it."""
        if via not in ROUTES:
            raise ValueError('需要可用的独立委派通道。')
        with self._record(create=True) as state:
            if state['status'] != 'open' or state.get('paused'):
                return dict(self._summary(state), next='核对本次已有任务，不重复委派。')
            observation = _required(data.get('observation'), '主创自改后对当前稿的实际观察')
            if bool(data.get('image')) == bool(data.get('attachment')):
                raise ValueError('只交接一份已复看的固定截图或原生附件。')
            draft = secrets.token_hex(16)
            if data.get('image'):
                image = _image_bytes(data['image'])
                path = _picture(self.store, draft)
                reference = dict(image=str(path))
                state['digest'] = sha256(image).hexdigest()
                if data.get('digest', state['digest']) != state['digest']:
                    raise ValueError('截图已变化，请先复看当前稿。')
            else:
                reference = dict(attachment=_required(data.get('attachment'), '固定附件标识'))
                state['attachment'] = reference['attachment']
            request = _packet(via, draft, data, reference)
            if data.get('entry'):
                state['entry'] = _required(data['entry'], '交付入口')
                if self.project:
                    state['files'] = _snapshot(self.project, state['entry'], data.get('webRoot') or '.')
            if 'view' in data:
                view = data['view']
                if not isinstance(view, dict):
                    raise ValueError('view 需要页面状态对象。')
                state['view'] = {k: view[k] for k in ('page','data','viewport','theme','scroll','interaction') if k in view}
            selected = state.get('digest') or state.get('attachment')
            seen = state.pop('presented', [])
            if seen and selected not in seen:
                raise ValueError('选定稿件与已展示记录不符。请先复看这张图，再用同一份图转交。')
            state.update(status='dispatching' if native else 'prepared', draft=draft,
                         observation=observation, image='presented' if selected in seen else 'submitted')
            if 'image' in reference:
                write_bytes(self.store, path, image)
            return dict(self._summary(state), request=request,
                        next='只把 request 交给独立任务。生成请求不代表宿主已受理。')

    def _finish(self, state, opinion, source):
        try:
            if not self._intact(state):
                raise ValueError('固定稿件丢失或已变化。')
            state['opinion'] = _check_opinion(state['draft'], opinion)
        except ValueError as error:
            state.update(status='incomplete', reason=str(error))
        else:
            state.pop('reason', None)
            state.update(status='received', source=source)
        return dict(self._summary(state), authorObservation=state['observation'])

    def report(self, opinion):
        """The author may relay text. It never counts as a host receipt."""
        with self._record(optional=True) as state:
            if not state or state['status'] != 'prepared':
                return self._summary(state)
            return self._finish(state, opinion, 'reported')

    def _invalidate(self, state, why):
        self._remove_image(state)
        keep = {k: state[k] for k in ('project', 'entry') if k in state}
        state.clear()
        state.update(keep, status='changed', reason=why+'原意见只适用于旧稿。自行复看新稿，不重复委派。')

    def changed(self):
        with self._record() as state:
            if state['status'] not in ('open', 'changed'):
                self._invalidate(state, '')

    def close(self, action='close', cancel=None):
        with self._record(optional=True) as state:
            if not state:
                return dict(status='closed')
            child = state.get('child') if state['status'] in ('accepted', 'timeout') else None
            self._remove_image(state)
            state.clear()
        if action == 'cancel' and child and cancel:
            cancel(child)
        return dict(status=action)


def _receipt(host, record):
    """Require a stable child identity. A name or launch message is insufficient."""
    if not isinstance(record, dict):
        return None
    field = {'codex': 'agent_id', 'antigravity': 'conversationId', 'dsh': 'childId'}[host]
    child = record.get(field)
    return child if isinstance(child, str) and child.strip() else None


class NativeReview(ReviewTask):
    """Called by an already authorized host bridge. Never exposed as CLI events.

    Bind only a known whole-page task, not a generic Stop handler. The bridge
    owns the live session, actual tool permissions, timeout and message delivery.
    No tool launch or acceptance is inferred from an environment variable.
    """

    def __init__(self, task, owner, host, project=None):
        if host not in ('codex', 'antigravity', 'dsh'):
            raise ValueError('无法关联宿主任务，请沿用原生委派。')
        super().__init__(task, _required(owner, '主会话标识'), host, project)

    def register(self):
        with self._record(create=True) as state:
            return self._summary(state)

    def pause(self, paused=True):
        with self._record() as state:
            state['paused'] = paused

    def dispatch(self, data, send):
        """send(request) is supplied only for an isolated, image-capable route."""
        if not callable(send):
            return dict(status='unavailable', independent='unverified', reason='无法独立委派并交接同一稿。', next=SELF_CHECK)
        outcome = self.prepare(data, via=self.host, native=True)
        if 'request' not in outcome:
            return outcome
        # Never hold the state lock across a native tool call.
        try:
            receipt = send(outcome['request'])
        except Exception:
            # A disconnected caller does not know whether the host accepted.
            receipt = None
        child = _receipt(self.host, receipt)
        with self._record(optional=True) as state:
            if state and state['status'] == 'dispatching' and state['draft'] == outcome['draft']:
                if child and child != self.owner:
                    state.update(status='accepted', child=child)
                else:
                    state.update(status='uncertain', reason='缺少受理凭据，先查原任务，不重复委派。')
            return self._summary(state)

    def recover(self, lookup, *, expired=False):
        """Read the original host job, once per wake-up, without re-dispatch.

        lookup(child_or_none, draft) uses the host's scoped task registry. It
        returns the original receipt plus draft, final, delivered and opinion.
        Neither a Stop event nor a wait notification is a final delivery.
        """
        active = ('dispatching', 'uncertain', 'accepted', 'timeout')
        with self._record(optional=True) as state:
            if not state or state['status'] not in active or state.get('paused'):
                return self._summary(state)
            child, draft = state.get('child'), state['draft']
        try:
            event = lookup(child, draft) if lookup else None
        except (TimeoutError, OSError):
            event = None
        except (RuntimeError, LookupError, ValueError):
            # A host may no longer be able to resolve the original operation.
            event, expired = None, True
        with self._record(optional=True) as state:
            if not state or state['status'] not in active or state.get('paused') or state.get('draft') != draft:
                return self._summary(state)
            actual = _receipt(self.host, event)
            if (actual and actual == state.get('child') and event.get('final') is True
                    and event.get('draft') != draft):
                state.update(status='incomplete', reason='原任务回传的稿件标识不匹配。')
                return self._summary(state)
            if actual and actual != self.owner and actual == state.get('child', actual) and event.get('draft') == draft:
                state['child'] = actual
                if event.get('failed'):
                    state.update(status='incomplete', reason='原任务失败，请自行复看。')
                    return self._summary(state)
                if event.get('final') is True and event.get('delivered') is True:
                    return self._finish(state, event.get('opinion'), 'native')
                if state['status'] != 'timeout':
                    state.update(status='accepted')
                    state.pop('reason', None)
            if expired or not lookup:
                state.update(status='timeout', reason='未能核实原任务的最终意见。停止等待，自行复看。')
            return self._summary(state)

    def _event(self, raw):
        """Normalize only fields supplied by each host. Unknown identities fail closed."""
        if self.host == 'codex':
            if raw.get('session_id') != self.owner or raw.get('agent_id') or raw.get('agent_type'):
                return None
            name = raw.get('hook_event_name')
            if name == 'Stop' and raw.get('stop_hook_active') is not False:
                return None
        elif self.host == 'antigravity':
            if raw.get('conversationId') != self.owner or raw.get('rootConversationId') != self.owner:
                return None
            name = raw.get('hookEventName')
            if name == 'Stop' and not (raw.get('terminationReason') == 'NO_TOOL_CALL'
                    and raw.get('fullyIdle') is True and raw.get('continuationActive') is False
                    and raw.get('executionNum') == 0 and not raw.get('error')):
                return None
        else:
            # Projected by the extension from exec.agent.session.header.id or
            # payload.agent.session.header.id. The script never reads session logs.
            if raw.get('sessionId') != self.owner or raw.get('aborted') or raw.get('isError'):
                return None
            name = {'agent/turn-stopping': 'Stop', 'tools/post-execute': 'PostToolUse'}.get(raw.get('event'))
        return name

    def on_event(self, raw, *, task, role, intent, presented=None, can_resume=False):
        """Respond to a positively correlated host event. No ambient monitoring.

        The host supplies current task, main/child role and purpose separately.
        'delivery' means a normal end with this page ready for delivery. For
        'page' pass a fixed attachment ID or PNG digest only after an actual
        full-viewport presentation to the main model, never from a path alone.
        """
        if task != self.task or role != 'main' or not isinstance(raw, dict):
            return {}
        name = self._event(raw)
        if name not in ('Stop', 'Interrupt', 'PostToolUse', 'PreInvocation'):
            return {}
        with self._record(optional=True) as state:
            if not state:
                return {}
            if name == 'Interrupt':
                state['paused'] = True
                return {}
            if state.get('paused') or state['status'] not in ('open', 'prepared', 'accepted', 'dispatching', 'uncertain'):
                return {}
            if name == 'Stop':
                if intent != 'delivery' or can_resume is not True or state.get('continued'):
                    return {}
                state['continued'] = True
                reason = (WATCH + HANDOFF if state['status'] == 'open'
                          else '本页交付前核对已有请求与原任务回传，已受理或无法确认时不要重派。')
                if self.host == 'dsh':
                    return dict(steer=reason)
                return dict(decision='block' if self.host == 'codex' else 'continue', reason=reason)
            if intent != 'page' or state['status'] != 'open':
                return {}
            if name == 'PreInvocation':
                if self.host == 'antigravity' and state.pop('pending', False):
                    return dict(injectSteps=[dict(systemMessage=dict(systemMessage=WATCH))])
                return {}
            if not isinstance(presented, str) or not presented or raw.get('error'):
                return {}
            state['presented'] = [key for key in state.get('presented', []) if key != presented][-1:] + [presented]
            if state.get('prompted'):
                return {}
            state['prompted'] = True
            if self.host == 'antigravity':
                # Its PostToolUse can only replace text. Leave that result alone.
                state['pending'] = True
                return {}
            if self.host == 'codex':
                return dict(hookSpecificOutput=dict(hookEventName=name, additionalContext=WATCH))
            return dict(additionalContexts=[WATCH])
