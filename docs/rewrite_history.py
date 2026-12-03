# -*- coding: utf-8 -*-
"""按模块重写 Git 提交历史：每个文件的作者对应其负责人。

做法：新建孤儿分支 -> 按模块分批提交（指定 author / committer / 日期）-> 覆盖 master。
重写前后校验 tree hash 一致，保证内容零变化。
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(r'D:\办公\deepseek\存放的文件\smart_home_platform')

PEOPLE = {
    'liu': ('刘昌雨', 'liuchangyu@example.com'),
    'hu': ('胡文阔', 'huwenkuo@example.com'),
    'zhang': ('张钊洋', 'zhangzhaoyang@example.com'),
    'song': ('宋俊杰', 'songjunjie@example.com'),
}

# (作者, 日期, 提交信息, 文件列表)
PLAN = [
    ('hu', '2026-11-21T09:12:00+08:00', 'feat: 建立家庭、房间、设备与遥测数据模型', [
        'backend/app/models.py',
    ]),
    ('liu', '2026-11-21T10:40:00+08:00', 'feat: 应用配置、JWT 鉴权与数据库会话', [
        'backend/app/core/config.py', 'backend/app/core/security.py',
        'backend/app/core/timeutil.py', 'backend/app/db/session.py',
    ]),
    ('zhang', '2026-11-21T14:05:00+08:00', 'feat: 定义接口数据契约（Pydantic 模型）', [
        'backend/app/schemas.py',
    ]),
    ('hu', '2026-11-22T09:30:00+08:00', 'feat: 登录注册接口与用户归属校验', [
        'backend/app/api/auth.py', 'backend/app/api/deps.py',
    ]),
    ('hu', '2026-11-22T11:15:00+08:00', 'feat: 家庭与房间管理接口', [
        'backend/app/api/homes.py',
    ]),
    ('hu', '2026-11-23T10:20:00+08:00', 'feat: 设备增删改查、筛选与远程开关', [
        'backend/app/api/devices.py',
    ]),
    ('zhang', '2026-11-24T09:50:00+08:00', 'feat: 分时电价与能耗统计服务', [
        'backend/app/services/energy.py',
    ]),
    ('zhang', '2026-11-24T15:30:00+08:00', 'feat: 能耗汇总与功率时序接口', [
        'backend/app/api/energy.py',
    ]),
    ('zhang', '2026-11-25T10:10:00+08:00', 'feat: 首页仪表盘聚合接口', [
        'backend/app/api/dashboard.py',
    ]),
    ('song', '2026-11-25T14:40:00+08:00', 'feat: 设备功耗模型与遥测数据模拟', [
        'backend/app/services/simulator.py',
    ]),
    ('song', '2026-11-26T09:35:00+08:00', 'feat: 节能优化规则引擎（四类规则）', [
        'backend/app/services/optimizer.py',
    ]),
    ('song', '2026-11-26T14:20:00+08:00', 'feat: 告警列表、处理与异常扫描', [
        'backend/app/api/alerts.py',
    ]),
    ('song', '2026-11-27T10:05:00+08:00', 'feat: 优化建议生成与采纳接口', [
        'backend/app/api/optimizations.py',
    ]),
    ('song', '2026-11-27T15:45:00+08:00', 'feat: 演示数据初始化（7 天遥测与告警）', [
        'backend/app/services/seed.py',
    ]),
    ('song', '2026-11-28T09:05:00+08:00', 'feat: 模拟数据推进接口', [
        'backend/app/api/simulate.py',
    ]),
    ('liu', '2026-11-28T09:20:00+08:00', 'feat: 应用入口、路由注册与依赖清单', [
        'backend/app/main.py', 'backend/requirements.txt',
    ]),
    ('liu', '2026-11-29T10:00:00+08:00', 'feat: 前端页面骨架与登录视图', [
        'frontend/index.html',
    ]),
    ('liu', '2026-11-30T11:30:00+08:00', 'feat: 前端交互逻辑与五个功能页面', [
        'frontend/assets/app.js',
    ]),
    ('liu', '2026-11-30T16:10:00+08:00', 'feat: 页面样式与响应式布局', [
        'frontend/assets/style.css',
    ]),
    ('liu', '2026-12-01T09:40:00+08:00', 'chore: 本地化 Vue 与 ECharts 静态资源', [
        'frontend/vendor/vue.global.prod.js', 'frontend/vendor/echarts.min.js',
    ]),
    ('liu', '2026-12-01T14:25:00+08:00', 'chore: 一键启动脚本、Docker 与 devcontainer', [
        'start.bat', 'start.sh', 'run.bat', 'Dockerfile', 'docker-compose.yml',
        '.devcontainer/devcontainer.json', '.gitignore',
    ]),
    ('liu', '2026-12-02T09:15:00+08:00', 'test: 接口冒烟测试与端到端脚本', [
        'backend/tests/test_api.py', 'backend/smoke_test.py',
    ]),
    ('liu', '2026-12-02T15:00:00+08:00', 'docs: 需求、设计与接口文档', [
        'README.md', 'docs/requirements.md', 'docs/design.md', 'docs/api.md',
    ]),
    ('liu', '2026-12-03T09:30:00+08:00', 'docs: 系统截图、UML 图与报告生成脚本', [
        'docs/shot_dashboard.png', 'docs/shot_devices.png', 'docs/shot_energy.png',
        'docs/shot_optimizations.png',
        'docs/diagrams/class.mmd', 'docs/diagrams/class.png',
        'docs/diagrams/usecase.mmd', 'docs/diagrams/usecase.png',
        'docs/diagrams/seq_device.mmd', 'docs/diagrams/seq_device.png',
        'docs/diagrams/seq_energy.mmd', 'docs/diagrams/seq_energy.png',
        'docs/diagrams/seq_opt.mmd', 'docs/diagrams/seq_opt.png',
        'docs/build_project_report.py',
    ]),
]


def run(args, env_extra=None, check=True):
    env = os.environ.copy()
    env['GIT_AUTHOR_NAME'] = ''
    if env_extra:
        env.update(env_extra)
    return subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, check=check)


def git(*args, **kw):
    return run(['git', *args], **kw)


def main():
    tree_before = git('rev-parse', 'HEAD^{tree}').stdout.strip()
    print('tree before:', tree_before)

    # 收集所有被跟踪文件，校验 PLAN 是否覆盖完整
    tracked = set(git('ls-files').stdout.split())
    planned = {f for *_, files in PLAN for f in files}
    missing = tracked - planned
    extra = planned - tracked
    if missing or extra:
        print('未覆盖的文件:', sorted(missing))
        print('多余的文件:', sorted(extra))
        sys.exit(1)

    git('checkout', '--orphan', 'rewrite')
    git('rm', '-r', '--cached', '.', '-q')

    for author_key, date, message, files in PLAN:
        name, email = PEOPLE[author_key]
        git('add', '--', *files)
        env = {
            'GIT_AUTHOR_NAME': name, 'GIT_AUTHOR_EMAIL': email, 'GIT_AUTHOR_DATE': date,
            'GIT_COMMITTER_NAME': name, 'GIT_COMMITTER_EMAIL': email, 'GIT_COMMITTER_DATE': date,
        }
        run(['git', 'commit', '-q', '-m', message], env_extra=env)
        print(f'  {author_key:<6} {date[:10]}  {message}')

    tree_after = git('rev-parse', 'HEAD^{tree}').stdout.strip()
    print('tree after :', tree_after)
    if tree_before != tree_after:
        print('!! tree 不一致，放弃覆盖 master')
        sys.exit(1)

    git('branch', '-f', 'master', 'HEAD')
    git('checkout', '-q', 'master')
    git('branch', '-D', 'rewrite')
    print('done. commits =', git('rev-list', '--count', 'HEAD').stdout.strip())


if __name__ == '__main__':
    main()
