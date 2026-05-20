#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = SKILL_ROOT / 'assets' / 'template'
DEPENDENCY_FIELDS = ('dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies')
PRE_RELEASE_MARKERS = ('-', 'alpha', 'beta', 'rc', 'canary', 'next', 'dev', 'experimental')


def run(cmd: list[str], cwd: Path | None = None) -> str:
    completed = subprocess.run(cmd, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed ({completed.returncode}): {' '.join(cmd)}\n{completed.stdout}")
    return completed.stdout


def stream(cmd: list[str], cwd: Path) -> None:
    print(f"\n$ {' '.join(cmd)}")
    completed = subprocess.run(cmd, cwd=cwd, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed ({completed.returncode}): {' '.join(cmd)}")


def slugify(value: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', value.strip().lower()).strip('-')
    slug = re.sub(r'-{2,}', '-', slug)
    if not slug:
        raise ValueError('项目名必须至少包含一个字母或数字。')
    return slug


def is_prerelease(version: str) -> bool:
    lowered = version.lower()
    return '-' in lowered or any(marker in lowered for marker in PRE_RELEASE_MARKERS if marker != '-')


def semver_key(version: str) -> tuple[int, int, int, str]:
    match = re.match(r'^(\d+)\.(\d+)\.(\d+)', version)
    if not match:
        return (0, 0, 0, version)
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)), version)


def npm_json(args: list[str]) -> Any:
    output = run(['npm', '--silent', 'view', *args, '--json'])
    output = output.strip()
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        json_start_candidates = [index for index in (output.find('{'), output.find('[')) if index >= 0]
        if not json_start_candidates:
            raise
        return json.loads(output[min(json_start_candidates):])


def latest_stable(package_name: str) -> str:
    data = npm_json([package_name, 'version', 'dist-tags', 'versions'])
    if isinstance(data, str):
        candidate = data
        versions = [data]
    else:
        candidate = data.get('dist-tags', {}).get('latest') or data.get('version')
        versions = data.get('versions') or []

    if candidate and not is_prerelease(candidate):
        return candidate

    stable_versions = [version for version in versions if isinstance(version, str) and not is_prerelease(version)]
    if not stable_versions:
        raise RuntimeError(f'没有找到稳定版本：{package_name}')
    return sorted(stable_versions, key=semver_key)[-1]


def collect_package_jsons(root: Path) -> list[Path]:
    ignored = {'node_modules', 'dist', '.git'}
    paths: list[Path] = []
    for path in root.rglob('package.json'):
        if any(part in ignored for part in path.relative_to(root).parts):
            continue
        paths.append(path)
    return sorted(paths)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def render_placeholders(root: Path, project_name: str, project_scope: str) -> None:
    replacements = {
        '{{PROJECT_NAME}}': project_name,
        '{{PROJECT_SCOPE}}': project_scope,
    }
    for path in root.rglob('*'):
        if path.is_dir() or any(part in {'node_modules', 'dist', '.git'} for part in path.relative_to(root).parts):
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            continue
        for old, new in replacements.items():
            text = text.replace(old, new)
        path.write_text(text, encoding='utf-8')


def refresh_dependencies(root: Path) -> dict[str, str]:
    package_jsons = collect_package_jsons(root)
    local_package_names = {read_json(path).get('name') for path in package_jsons}
    local_package_names = {name for name in local_package_names if isinstance(name, str)}

    external_names: set[str] = set()
    for path in package_jsons:
        data = read_json(path)
        for field in DEPENDENCY_FIELDS:
            deps = data.get(field) or {}
            for name, spec in deps.items():
                if name in local_package_names:
                    continue
                if isinstance(spec, str) and (spec.startswith('workspace:') or spec.startswith('file:') or spec.startswith('link:')):
                    continue
                external_names.add(name)

    versions = {name: latest_stable(name) for name in sorted(external_names)}
    pnpm_version = latest_stable('pnpm')

    for path in package_jsons:
        data = read_json(path)
        if path == root / 'package.json':
            data['packageManager'] = f'pnpm@{pnpm_version}'
            try:
                pnpm_engines = npm_json([f'pnpm@{pnpm_version}', 'engines'])
                if isinstance(pnpm_engines, dict) and pnpm_engines.get('node'):
                    data.setdefault('engines', {})['node'] = pnpm_engines['node']
            except Exception:
                data.setdefault('engines', {})['node'] = data.get('engines', {}).get('node', '>=22.13')

        for field in DEPENDENCY_FIELDS:
            deps = data.get(field)
            if not isinstance(deps, dict):
                continue
            for name in list(deps):
                if name in versions:
                    deps[name] = f'^{versions[name]}'
        write_json(path, data)

    return {'pnpm': pnpm_version, **versions}


def copy_template(target: Path, force: bool) -> None:
    if not TEMPLATE_ROOT.exists():
        raise FileNotFoundError(f'模板目录不存在：{TEMPLATE_ROOT}')
    if target.exists():
        if any(target.iterdir()) and not force:
            raise FileExistsError(f'目标目录不是空目录：{target}。如需覆盖生成文件，请传入 --force。')
        if force:
            shutil.rmtree(target)
    shutil.copytree(TEMPLATE_ROOT, target)


def init_git(target: Path) -> None:
    if not (target / '.git').exists():
        stream(['git', 'init'], cwd=target)


def main() -> int:
    parser = argparse.ArgumentParser(description='从内置模板初始化 Vite + Vue 前端 monorepo。')
    parser.add_argument('--name', help='项目名。未传入时会交互询问。')
    parser.add_argument('--target', help='目标目录。默认是 ./<project-name-slug>。')
    parser.add_argument('--force', action='store_true', help='目标目录已存在时覆盖生成文件。')
    parser.add_argument('--skip-verify', action='store_true', help='跳过 install/lint/typecheck/test/build 验证。')
    parser.add_argument('--skip-git', action='store_true', help='不执行 git init。')
    args = parser.parse_args()

    raw_name = args.name or input('项目名：').strip()
    project_name = slugify(raw_name)
    project_scope = project_name
    target = Path(args.target or project_name).expanduser().resolve()

    print(f'正在初始化项目：{project_name}')
    print(f'NPM scope：@{project_scope}')
    print(f'目标目录：{target}')

    copy_template(target, force=args.force)
    render_placeholders(target, project_name, project_scope)
    versions = refresh_dependencies(target)

    print('\n已解析的稳定依赖版本：')
    for name, version in sorted(versions.items()):
        print(f'- {name}: {version}')

    if not args.skip_git:
        init_git(target)

    if not args.skip_verify:
        stream(['pnpm', 'install'], cwd=target)
        stream(['pnpm', 'lint'], cwd=target)
        stream(['pnpm', 'typecheck'], cwd=target)
        stream(['pnpm', 'test'], cwd=target)
        stream(['pnpm', 'build'], cwd=target)

    print('\n初始化完成。')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f'错误：{exc}', file=sys.stderr)
        raise SystemExit(1)
