#!/usr/bin/env python3
"""Contract checks, not live host or visual tests. Run after building the library."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '个人设计系统'))
from pds_session import NativeReview, ReviewTask, attach_check
from pds_review import Review, VISUAL_NOTE

CLI = ROOT / '.agents/skills/personal-frontend/scripts/pds.py'
PNG = b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
PRIVATE = '仅限作者的对照记录'
PARENT = 'session-a'
TASK = 'page-a'
CHILD = 'job-1'
DATA = dict(goal='读懂当月账目', observation=PRIVATE, attachment='img-a', entry='index.html')
RECEIPT = dict(agent_id=CHILD)
STOP = dict(session_id=PARENT, hook_event_name='Stop', stop_hook_active=False)


def opinion(draft, verdict='通过'):
    return dict(draft=draft, verdict=verdict, observation='金额和名称在一起，可以直接核对。')


def final(child, draft):
    return dict(agent_id=child, draft=draft, final=True, delivered=True, opinion=opinion(draft))


class SessionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.app = self.root / '项目'
        self.app.mkdir()
        self.page = self.app / DATA['entry']
        self.page.write_text('<main>月报</main>', encoding='utf-8')
        self.temp = self.root / 'private'
        self.temp.mkdir()
        temp = patch('tempfile.gettempdir', return_value=str(self.temp))
        temp.start()
        self.addCleanup(temp.stop)

    def cli(self, *args, data=None, raw=False):
        env = dict(os.environ, TMPDIR=str(self.temp), TEMP=str(self.temp), TMP=str(self.temp),
                   CODEX_THREAD_ID=PARENT, TERM_PROGRAM='test', DSH_SHELL='', DSH_SESSION_ID='')
        proc = subprocess.run([sys.executable, '-S', '-B', CLI, *args], env=env,
                              input=json.dumps(data), encoding='utf-8', capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout if raw else json.loads(proc.stdout)

    def check(self, *args):
        return self.cli('check', '--project', self.app, '--profile', 'offline',
                        '--entry', self.page.name, *args)

    def native(self, name=TASK, owner=PARENT, host='codex'):
        return NativeReview(name, owner, host, self.app)

    def test_static_scope_and_empty_manual(self):
        raw = Review({}).result()
        self.assertEqual(raw['manual'], [])
        result = attach_check(raw, SimpleNamespace(page=True, review=None), self.app)
        self.assertEqual(result['ran'], [])
        self.assertEqual(result['level'], 'static-only')
        self.assertEqual(result['visual']['independent'], 'unverified')
        self.assertIn('视觉主次未验证', result['remaining'])
        local = self.check()
        self.assertNotIn('visual', local)
        self.assertNotIn(VISUAL_NOTE, local['remaining'])
        self.assertNotIn('读图回答', local['remaining'])
        self.assertIn('局部修改', local['remaining'])
        page = self.check('--page')
        self.assertEqual(page['remaining'].count(VISUAL_NOTE), 1)
        self.assertEqual(page['visual']['author'], 'unknown')
        missing = self.check('--review', 'not-found')
        self.assertEqual(missing['visual']['image'], 'unknown')
        for result in (page, missing):
            self.assertIn('下一步预测', result['remaining'])
            self.assertNotIn('U24', result['ran'])
            self.assertIn('U24', {entry['id'] for entry in result['manual']})
            for cue in ('主体本身', '等权', '翻页', '切换', '程序定位', '自由滚动', 'review measure'):
                self.assertIn(cue, result['remaining'])

    def test_measure_is_only_an_optional_browser_expression(self):
        guide = self.cli('review')
        self.assertIn('page.evaluate', guide['measure'])
        self.assertNotIn('querySelectorAll', str(guide))
        self.assertIn('复看', guide['watch'])
        self.assertIn('截断', guide['compare'])
        selectors = dict(items='tbody tr[data-id="中文"]', actions="button[name='save']", text='article p')
        script = self.cli('review', 'measure', '--items', selectors['items'], '--actions', selectors['actions'],
                          '--text', selectors['text'], raw=True)
        self.assertIn(json.dumps(selectors), script)
        self.assertNotRegex(script, r'installGeometry|checkGeometry|\bPersonalDesign\b|\bfetch\(')
        self.assertFalse(list(self.temp.iterdir()), '只查测量方式不建立复核任务或临时稿件')

    def test_palette_roles_and_business_colors_are_distinct(self):
        from pds_links import Site
        from pds_review import audit
        base = ROOT / '个人设计系统/dist'
        system = json.loads((base/'system.json').read_text(encoding='utf-8'))
        palette = {'search-fill': {'dark': '#302722'}, 'series': {'clay': '#2f6', 'dark': '#2f6'}}
        def check(color):
            self.page.write_text('<style>.pds-search{background:'+color+'}</style><main>项目</main>',
                                 encoding='utf-8')
            site = Site(self.app)
            site.inspect(self.page)
            return audit(site, [self.page], base, system, dict(id='app', materials=[], palette=palette))
        good = check('#302722')
        self.assertFalse(good['warnings'])
        self.assertIn('U34', good['ran'])
        palette['accent'] = {'dark': '#2f6'}
        bad = check('#eee')
        self.assertEqual({w['id'] for w in bad['warnings']}, {'U16', 'U34'})
        self.assertEqual([w['at'] for w in bad['warnings'] if w['id'] == 'U16'], ['accent.dark'])
        palette['search-fill']['dark'] = 'var(--pds-series)'
        self.assertNotIn('U34', check('#eee')['ran'])

    def test_cli_handoff_and_relay(self):
        args = ('--task', TASK, '--project', self.app)
        self.assertEqual(self.cli('review', 'prepare', *args, data=DATA)['status'], 'unavailable')
        private = dict(decision='主创构思', verify='首稿疑点', answers='预期数字', alternatives='另一构思',
                       idea='主创给出的委托', task='只供创作者访问的资料路径')
        request = self.cli('review', 'prepare', *args, '--via', 'codex', data=dict(DATA, **private))
        self.assertNotIn(PRIVATE, json.dumps(request, ensure_ascii=False))
        prompt = request['request']['args']['message']
        for secret in private.values():
            self.assertNotIn(secret, prompt)
        self.assertEqual(json.loads(prompt.splitlines()[-1]), dict(draft=request['draft'], goal=DATA['goal'],
                                                                 constraints='', attachment=DATA['attachment']))
        self.assertNotIn('只说最影响', prompt)
        for cue in ('第一眼', '主体本身', '所在的区域', '截断', '必要操作', 'reading', 'step', '等权', '分步', '未操作'):
            self.assertIn(cue, prompt)
        self.assertEqual(request['request']['args']['fork_turns'], 'none')
        self.assertEqual(request['status'], 'prepared')
        self.assertNotIn('request', self.cli('review', 'prepare', *args, '--via', 'codex', data=DATA))
        result = self.cli('review', 'result', *args,
                          data=dict(opinion(request['draft']), agent_id=CHILD, source='native', delivered=True))
        self.assertEqual(result['independent'], 'reported')
        self.assertEqual(result['authorObservation'], PRIVATE)
        self.assertEqual(result['useEvidence'], 'missing')
        checked = self.check('--review', TASK)
        self.assertEqual(checked['level'], 'static-only')
        self.assertEqual(checked['visual']['independent'], 'reported')
        self.assertEqual(checked['visual']['next'], result['next'])
        self.assertNotIn(PRIVATE, str(checked))
        self.page.write_text('<main>换稿</main>', encoding='utf-8')
        stale = self.check('--review', TASK)['visual']
        self.assertEqual(stale['status'], 'changed')
        self.assertNotIn('opinion', stale)
        self.assertNotIn('useEvidence', stale)
        self.cli('review', 'close', *args)
        self.assertEqual(self.check('--review', TASK)['visual']['independent'], 'unverified')

    def test_reading_and_prediction_are_reports_not_verification(self):
        # A plausible misreading must reach the author even with a positive verdict.
        task = self.native()
        draft = task.dispatch(DATA, lambda _: RECEIPT)['draft']
        reply = dict(opinion(draft), reading='11 日合计 1249 元，其余笔数图上未给。',
                     step='点 11 日，预计看到各笔支出。', verified=True)
        result = task.recover(lambda *args: dict(final(*args), opinion=json.dumps(reply)))
        self.assertEqual(result['independent'], 'native')
        self.assertEqual(result['useEvidence'], 'reported')
        for key in ('reading', 'step'):
            self.assertEqual(result['opinion'][key], reply[key])
        self.assertNotIn('verified', result['opinion'])
        self.assertIn('原材料', result['next'])
        self.assertIn('实际走一步', result['next'])
        self.assertEqual(task.status()['next'], result['next'])
        self.assertNotIn('request', task.prepare(DATA, via='codex'))
        for index, (fields, evidence, cue) in enumerate((
                ({'reading': '通过。', 'step': '通过'}, 'missing', '缺少读图回答'),
                ({'reading': '没问题', 'step': 'OK!'}, 'missing', '缺少下一步预测'),
                ({'reading': '最后一行金额读不清。', 'step': {}}, 'partial', '缺少下一步预测'),
                ({'step': '点日期查看当天支出'}, 'partial', '缺少读图回答'),
                ({'reading': '图中没有明细。', 'step': '未找到。'}, 'partial', '没找到入口'),
                ({'reading': '正文从“渡口”开始。', 'step': '从“石阶”这句往下读。'}, 'reported', '实际走一步'))):
            with self.subTest(fields=fields):
                work = ReviewTask(str(index), PARENT, project=self.app)
                draft = work.prepare(DATA, via='native')['draft']
                got = work.report(dict(opinion(draft), **fields))
                self.assertEqual(got['useEvidence'], evidence)
                self.assertIn(cue, got['next'])
                self.assertNotIn('request', work.prepare(DATA, via='native'))

    def test_no_automatic_host_permissions(self):
        with patch.dict(os.environ, dict(CODEX_THREAD_ID='x', DSH_SESSION_ID='y'), clear=True):
            from pds_session import _environment
            self.assertEqual(_environment(), ('native', ''))
        task = self.native()
        self.assertEqual(task.dispatch(DATA, None)['status'], 'unavailable')
        task.register()
        task.pause()
        self.assertNotIn('request', task.prepare(DATA, via='codex'))
        task.pause(False)
        receipt = task.dispatch(DATA, lambda request: {'task_name': 'review_job'})
        self.assertEqual(receipt['status'], 'uncertain')
        self.assertEqual(task.recover(lambda *_: None, expired=True)['status'], 'timeout')
        self.assertEqual(task.dispatch(DATA, lambda _: self.fail())['status'], 'timeout')
        result = task.recover(lambda _, draft: final(CHILD, draft))
        self.assertEqual(result['independent'], 'native')

    def test_selected_image_is_frozen_and_only_own_copy_removed(self):
        original = self.root / 'author-only.png'
        task = self.native()
        data = dict(image=str(original), goal=DATA['goal'], observation=PRIVATE, hint=PRIVATE)
        for image in (b'', b'bad', PNG[:-6]):
            original.write_bytes(image)
            with self.assertRaises(ValueError):
                task.prepare(data, via='codex')
        original.write_bytes(PNG)
        for invalid in (dict(data, digest='old'), dict(data, observation=' '), dict(data, attachment='x')):
            with self.assertRaises(ValueError):
                task.prepare(invalid, via='codex')
        request = task.prepare(data, via='codex')
        message = request['request']['args']['message']
        self.assertNotIn(PRIVATE, message)
        self.assertNotIn(original.name, message)
        copy = Path(json.loads(message.splitlines()[-1])['image'])
        original.write_bytes(b'new')
        self.assertEqual(copy.read_bytes(), PNG)
        copy.write_bytes(b'replaced')
        self.assertEqual(task.report(opinion(request['draft']))['status'], 'incomplete')
        task.close()
        self.assertFalse(copy.exists())
        self.assertEqual(original.read_bytes(), b'new')

    def test_four_verdicts_and_no_result(self):
        for verdict in ('通过', '提醒', '调整', '重构'):
            task = self.native(verdict)
            sent = task.dispatch(DATA, lambda _: RECEIPT)
            response = dict(opinion(sent['draft'], verdict), conflict='同一空间需要同时容纳两份互相遮挡的内容。')
            got = task.recover(lambda *args: dict(final(*args), opinion=response))
            self.assertEqual(got['opinion']['verdict'], verdict)
            self.assertEqual(got['status'], 'received')
            self.assertEqual(got['independent'], 'native')
            self.assertEqual(task.recover(lambda *_: self.fail())['status'], 'received')
        for index, case in enumerate((None, ' ', {}, {'observation': ''}, {'draft': 'stale'},
                                      {'verdict': '暂不裁定'}, {'verdict': '重构'}, {'verdict': '好看'})):
            task = self.native('bad-'+str(index))
            draft = task.dispatch(DATA, lambda _: RECEIPT)['draft']
            bad = dict(opinion(draft), **case) if isinstance(case, dict) and case else case
            got = task.recover(lambda *args: dict(final(*args), opinion=bad))
            self.assertEqual(got['status'], 'incomplete')
            self.assertNotIn('opinion', got)
            self.assertEqual(got['independent'], 'unverified')
            self.assertIn('不再派审', got['next'])

    def test_registered_events_do_not_touch_questions_other_tasks_or_children(self):
        for host, stop, expected in (
            ('codex', STOP, {'decision': 'block'}),
            ('antigravity', dict(conversationId=PARENT, rootConversationId=PARENT, hookEventName='Stop',
                                 executionNum=0, terminationReason='NO_TOOL_CALL', fullyIdle=True,
                                 continuationActive=False), {'decision': 'continue'}),
            ('dsh', dict(sessionId=PARENT, event='agent/turn-stopping'), {'steer': None})
        ):
            task = self.native(host=host)
            call = dict(task=TASK, role='main', intent='delivery', can_resume=True)
            self.assertFalse(task.on_event(stop, **call))
            task.register()
            for other in (dict(role='child'), dict(task='other'), dict(intent='question'), dict(intent='pause'),
                          dict(intent='unknown'), dict(can_resume=False)):
                self.assertFalse(task.on_event(stop, **dict(call, **other)))
            for skip in (dict(agent_id='child', rootConversationId='child', aborted=True),
                         dict(stop_hook_active=True, continuationActive=True, isError=True),
                         dict(session_id='other', fullyIdle=False, sessionId='other')):
                self.assertFalse(task.on_event(dict(stop, **skip), **call))
            task.pause()
            self.assertFalse(task.on_event(stop, **call))
            task.pause(False)
            reply = task.on_event(stop, **call)
            for key, value in expected.items():
                self.assertTrue(reply.get(key))
                if value:
                    self.assertEqual(reply[key], value)
            self.assertFalse(task.on_event(stop, **call))
            task.close()
            self.assertFalse(task.on_event(stop, **call))

    def test_presentation_is_distinct_from_success_and_dispatch(self):
        commission = dict(idea='让各笔记录沿时间展开', task='查当月收支。材料只读，写到交稿目录。')
        private = dict(commission, **self.cli('brief', '--commission', data=commission), answers='正确读数仅供主创核对')
        for host, post, receipt in (
            ('dsh', dict(sessionId=PARENT, event='tools/post-execute'), dict(childId=CHILD)),
            ('codex', dict(session_id=PARENT, hook_event_name='PostToolUse'), RECEIPT),
            ('antigravity', dict(conversationId=PARENT, rootConversationId=PARENT,
                                 hookEventName='PostToolUse'), dict(conversationId=CHILD))
        ):
            task = self.native(host=host)
            task.register()
            ctx = dict(task=TASK, role='main', intent='page')
            self.assertFalse(task.on_event(post, **ctx))
            self.assertFalse(task.on_event(post, presented='album', **dict(ctx, intent='reference')))
            self.assertEqual(task.status()['status'], 'open')
            reply = task.on_event(post, presented=DATA['attachment'], **ctx)
            if host == 'antigravity':
                self.assertFalse(reply)
                pre = dict(post, hookEventName='PreInvocation')
                reply = task.on_event(pre, **ctx)
                self.assertFalse(task.on_event(pre, **ctx))
            self.assertIn('完整视口', str(reply))
            self.assertFalse(task.on_event(post, presented='later-image', **ctx))
            with self.assertRaisesRegex(ValueError, '复看'):
                task.dispatch(dict(DATA, attachment='wrong'), lambda _: self.fail())
            requests = []
            got = task.dispatch(dict(DATA, **private), lambda request: requests.append(request) or receipt)
            self.assertEqual(got['image'], 'presented')
            self.assertEqual(got['status'], 'accepted')
            self.assertIn(DATA['goal'], str(requests))
            for secret in private.values():
                self.assertNotIn(secret, str(requests))
            self.assertNotIn('later-image', str(requests))
            self.assertIn(DATA['attachment'], str(requests))
            self.assertNotIn(PRIVATE, str(requests))
            got = task.recover(lambda child, draft: dict(receipt, draft=draft, final=True, delivered=True,
                                                        opinion=opinion(draft)))
            self.assertEqual(got['independent'], 'native')

    def test_concurrent_claims_timeout_resume_and_cancel(self):
        def dispatch(_):
            return self.native().dispatch(DATA, lambda request: requests.append(request) or RECEIPT)
        requests = []
        with ThreadPoolExecutor(max_workers=5) as pool:
            replies = list(pool.map(dispatch, range(5)))
        self.assertEqual(len(requests), 1)
        self.assertEqual(len({r['draft'] for r in replies}), 1)
        task = self.native()
        other = self.native(owner='second-owner')
        self.assertNotEqual(other.dispatch(DATA, lambda _: RECEIPT)['draft'], task.status()['draft'])
        with self.assertRaises(ValueError):
            ReviewTask(TASK, PARENT, 'codex', self.root).status()
        self.assertEqual(task.recover(lambda *args: dict(final(*args), delivered=False))['status'], 'accepted')
        self.assertEqual(task.recover(lambda *args: dict(final(*args), final=False))['status'], 'accepted')
        self.assertEqual(task.recover(lambda _, draft: final('other', draft))['status'], 'accepted')
        self.assertEqual(task.recover(lambda *_: None, expired=True)['status'], 'timeout')
        self.assertEqual(self.native().recover(final)['independent'], 'native')
        self.assertEqual(other.status()['independent'], 'unverified')
        canceled = []
        other.close('cancel', cancel=canceled.append)
        self.assertEqual(canceled, [CHILD])
        self.assertEqual(other.recover(final)['status'], 'closed')
        task.close()
        self.assertEqual(task.recover(final)['status'], 'closed')

    def test_pause_failure_and_late_returns(self):
        task = self.native()
        task.dispatch(DATA, lambda _: RECEIPT)
        task.on_event(dict(STOP, hook_event_name='Interrupt'), task=TASK, role='main', intent='pause')
        self.assertTrue(task.recover(lambda *_: self.fail())['paused'])
        task.pause(False)
        self.assertEqual(task.recover(lambda *args: dict(final(*args), failed=True))['status'], 'incomplete')
        self.assertEqual(task.recover(final)['independent'], 'unverified')
        stale = self.native('stale')
        stale.dispatch(DATA, lambda _: RECEIPT)
        self.assertEqual(stale.recover(lambda child, _: final(child, 'other'))['status'], 'incomplete')
        canceled = self.native('cancel')
        canceled.dispatch(DATA, lambda _: RECEIPT)
        def delayed(child, draft):
            canceled.close('cancel')
            return final(child, draft)
        self.assertEqual(canceled.recover(delayed)['status'], 'closed')

    def test_missing_entry_and_scoped_host_assets(self):
        task = self.native()
        draft = task.prepare(dict(DATA, entry='missing.html'), via='dsh')['draft']
        task.report(opinion(draft))
        self.assertEqual(task.status(['missing.html'])['status'], 'unlinked')
        with self.assertRaises(ValueError):
            task.status(['different.html'])
        dist = self.app/'dist'
        dist.mkdir()
        (dist/'index.html').write_text('<script src="/main.js"></script>', encoding='utf-8')
        script = dist/'main.js'
        script.write_bytes(b'void 0;')
        host = self.native('host')
        host.dispatch(dict(DATA, entry='dist/index.html', webRoot='dist'), lambda _: RECEIPT)
        self.assertEqual(host.recover(final)['independent'], 'native')
        script.write_bytes(b'void 1;')
        self.assertEqual(host.status(['dist/index.html'])['status'], 'changed')

    def test_js_css_and_entry_changes_invalidate_inflight_review(self):
        self.page.write_text('<link rel="stylesheet" href="app.css"><script src="boot.js"></script>'
                             '<main>月报</main><a href="sibling.html">下一页</a>', encoding='utf-8')
        (self.app/'boot.js').write_text('import "./business.js"', encoding='utf-8')
        (self.app/'app.css').write_text('@import "colors.css";', encoding='utf-8')
        for name in ('business.js', 'colors.css', 'sibling.html'):
            (self.app/name).write_text('/* start */', encoding='utf-8')
        for name in ('business.js', 'colors.css', 'boot.js', 'app.css', 'index.html'):
            task = self.native(name)
            task.dispatch(DATA, lambda _: RECEIPT)
            (self.app/'sibling.html').write_text(name, encoding='utf-8')
            self.assertEqual(task.status()['status'], 'accepted')
            def late(child, draft):
                with (self.app/name).open('a', encoding='utf-8') as stream:
                    stream.write('\n/* changed */')
                return final(child, draft)
            stale = task.recover(late)
            self.assertEqual(stale['status'], 'changed', name)
            self.assertNotIn('opinion', stale)
            self.assertNotIn('request', task.prepare(DATA, via='codex'))
        self.assertIn('业务脚本', self.check('--page')['remaining'])


if __name__ == '__main__':
    unittest.main()
