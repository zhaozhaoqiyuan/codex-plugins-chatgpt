"""Exercise the real CLI, updater, cross-market deduplication and skill loader in an isolated home."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import tomllib
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('repo', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--figma-source', type=Path)
args = parser.parse_args()
repo = args.repo.resolve()
work = args.output.resolve() / ('native-test-' + uuid.uuid4().hex[:8])
work.mkdir(parents=True)
fixture, home, client = (work / name for name in ('market', 'codex-home', 'client'))
home.mkdir()
env = dict(os.environ, CODEX_HOME=str(home), CODEX_WORK_NOTES_DIR=str(work / 'notes'))
config = 'model = "gpt-5.1"\nmodel_provider = "customer-api"\n\n[model_providers.customer-api]\nname = "customer-api"\nbase_url = "https://customer-api.example.invalid/v1"\nwire_api = "responses"\nenv_key = "CODEX_MARKET_TEST_KEY"\n'
auth = b'{"OPENAI_API_KEY":"test-not-a-real-key"}'
(home / 'config.toml').write_text(config, encoding='utf-8')
(home / 'auth.json').write_bytes(auth)
env['CODEX_MARKET_TEST_KEY'] = 'test-not-a-real-key'
cli = shutil.which('codex.cmd') or shutil.which('codex')
assert cli
events = []

def record(name, detail):
    events.append({'check': name, 'detail': detail})
    (work / 'results.json').write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
    print(name + ': ' + str(detail), flush=True)

def command(argv, expected=0, timeout=240, cwd=None):
    proc = subprocess.run(list(map(str, argv)), env=env, cwd=cwd, capture_output=True,
                          text=True, encoding='utf-8', errors='replace', timeout=timeout)
    log = work / ('command-' + str(len(list(work.glob('command-*.log')))) + '.log')
    log.write_text(proc.stdout + '\nSTDERR\n' + proc.stderr, encoding='utf-8')
    assert proc.returncode == expected, (argv, proc.returncode, proc.stdout[-5000:], proc.stderr[-2000:])
    return proc.stdout

def codex(*argv):
    return json.loads(command([cli, *argv, '--json']))

def sync(mode='Update', expected=0):
    return command(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                    '-File', client / 'sync.ps1', '-Mode', mode, '-ClientRoot', client], expected, 1800)

shutil.copytree(repo / 'plugins', fixture / 'plugins', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
shutil.copytree(repo / '.agents', fixture / '.agents')
shutil.copyfile(repo / 'native-plugins.json', fixture / 'native-plugins.json')
catalog_file = fixture / '.agents/plugins/marketplace.json'
catalog = json.loads(catalog_file.read_text(encoding='utf-8-sig'))
metadata_file = fixture / 'native-plugins.json'
metadata = json.loads(metadata_file.read_text(encoding='utf-8-sig'))
if args.figma_source:
    mirror = work / 'figma-mirror'
    shutil.copytree(args.figma_source, mirror / 'plugins/figma')
    command(['git', 'init', '-b', 'main', mirror])
    command(['git', '-C', mirror, 'add', '.'])
    command(['git', '-C', mirror, '-c', 'user.name=Local Verification', '-c', 'user.email=verification@example.invalid',
             'commit', '-qm', 'Local mirror fixture of the public Figma skill package'])
    sha = command(['git', '-C', mirror, 'rev-parse', 'HEAD']).strip()
    figma = next(p for p in catalog['plugins'] if p['name'] == 'figma')
    figma['source']['url'] = mirror.as_uri()
    figma['source']['sha'] = sha
    metadata['packages']['figma']['commit'] = sha
    catalog_file.write_text(json.dumps(catalog, ensure_ascii=False), encoding='utf-8')
    metadata_file.write_text(json.dumps(metadata, ensure_ascii=False), encoding='utf-8')
    record('FIGMA TRANSPORT', 'Local Git mirror fixture; this does not verify a GitHub download')

command(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File',
         repo / 'tools/install.ps1', '-NoSchedule', '-Source', fixture, '-ClientRoot', client, '-CodexHome', home], timeout=1800)
state = json.loads((client / 'state.json').read_text(encoding='utf-8-sig'))
assert len(state['plugins']) == len(catalog['plugins']) == 85
listing = codex('plugin', 'list', '--marketplace', 'codex-plugins-chatgpt')
assert len(listing['installed']) == 85
record('REAL BATCH INSTALL', '85 plugins installed by the actual Codex CLI')
managed = json.loads((client / 'native-status.json').read_text(encoding='utf-8-sig'))['managed']
assert len(managed) == 4
record('MANAGED DETECTION', managed)

expected_skills = set()
for plugin in catalog['plugins']:
    installed = Path(state['plugins'][plugin['name']]['installedPath'])
    manifest = json.loads((installed / '.codex-plugin/plugin.json').read_text(encoding='utf-8-sig'))
    assert manifest['name'] == plugin['name']
    for file in (installed / 'skills').glob('*/SKILL.md'):
        text = file.read_text(encoding='utf-8-sig')
        assert text.startswith('---'), file
        name = next(line.split(':', 1)[1].strip().strip('"\'') for line in text.splitlines() if line.startswith('name:'))
        expected_skills.add(plugin['name'] + ':' + name)

stderr = (work / 'app-server.stderr').open('w', encoding='utf-8')
proc = subprocess.Popen([cli, 'app-server'], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=stderr, text=True, encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW)
mailbox = queue.Queue()

def reader():
    for line in proc.stdout:
        try:
            mailbox.put(json.loads(line))
        except json.JSONDecodeError:
            pass

threading.Thread(target=reader, daemon=True).start()

def rpc(request):
    proc.stdin.write(json.dumps(request) + '\n')
    proc.stdin.flush()
    while True:
        response = mailbox.get(timeout=60)
        if response.get('id') == request['id']:
            assert 'error' not in response, response
            return response['result']

try:
    rpc({'id': 1, 'method': 'initialize', 'params': {'clientInfo': {'name': 'native-market-check', 'version': '1.0.0'}, 'capabilities': {'experimentalApi': True}}})
    proc.stdin.write('{"method":"initialized","params":{}}\n')
    proc.stdin.flush()
    skills = rpc({'id': 2, 'method': 'skills/list', 'params': {'cwds': [str(work)], 'forceReload': True}})
    (work / 'skills-list.json').write_text(json.dumps(skills, ensure_ascii=False, indent=2), encoding='utf-8')
    actual = {s['name'] for entry in skills['data'] for s in entry['skills'] if s['enabled'] and s.get('pluginId')}
    errors = [e for entry in skills['data'] for e in entry.get('errors', [])]
    assert not errors, errors
    assert expected_skills <= actual, expected_skills - actual
    record('REAL SKILL DISCOVERY', {'expected': len(expected_skills), 'discovered': len(actual), 'loaderErrors': len(errors)})
finally:
    proc.stdin.close()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    stderr.close()

old_path = Path(state['plugins']['office-suite']['installedPath'])
(old_path / '.env').write_text('CUSTOMER_SETTING=keep-me\n', encoding='utf-8')
(old_path / 'config').mkdir()
(old_path / 'config/user.json').write_text('{"customer":"keep"}', encoding='utf-8')
source = fixture / next(p['source']['path'] for p in catalog['plugins'] if p['name'] == 'office-suite')
manifest_file = source / '.codex-plugin/plugin.json'
(source / 'config').mkdir()
(source / 'config/default.json').write_text('{"default":true}', encoding='utf-8')
manifest = json.loads(manifest_file.read_text(encoding='utf-8-sig'))
new_version = str(int(manifest['version'].split('.')[0]) + 1) + '.0.0'
manifest['version'] = new_version
manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
sync()
state = json.loads((client / 'state.json').read_text(encoding='utf-8-sig'))
assert state['plugins']['office-suite']['version'] == new_version
new_path = Path(state['plugins']['office-suite']['installedPath'])
assert (new_path / '.env').read_text(encoding='utf-8-sig') == 'CUSTOMER_SETTING=keep-me\n'
assert json.loads((new_path / 'config/user.json').read_text(encoding='utf-8'))['customer'] == 'keep'
assert (new_path / 'config/default.json').exists()
assert not (new_path / 'config/config').exists()
record('UPDATE AND CONFIG', 'Higher version installed; customer .env and config directory retained')

manifest['version'] = str(int(new_version.split('.')[0]) + 1) + '.0.0'
manifest_file.write_text(json.dumps(manifest), encoding='utf-8')
health = source / 'scripts/office_tools.py'
health.write_text(health.read_text(encoding='utf-8-sig').replace('if args.check:', "if args.check:\n        raise RuntimeError('intentional broken fixture')"), encoding='utf-8')
sync(expected=1)
state = json.loads((client / 'state.json').read_text(encoding='utf-8-sig'))
assert state['plugins']['office-suite']['version'] == new_version
assert (new_path / '.env').exists()
record('BROKEN UPDATE', 'Broken candidate rejected; previous working version retained')

config_file = home / 'config.toml'
content = config_file.read_text(encoding='utf-8-sig')
enabled = '[plugins."office-suite@codex-plugins-chatgpt"]\nenabled = true'
assert enabled in content
config_file.write_text(content.replace(enabled, enabled.replace('true', 'false')), encoding='utf-8')
assert 'office-suite disabled by user; unchanged.' in sync()
record('USER DISABLED', 'Disabled plugin kept disabled and skipped broken candidate')

external = work / 'api-market'
(external / '.agents/plugins').mkdir(parents=True)
shared = next(p for p in catalog['plugins'] if p['name'] == 'work-notes')
shutil.copytree(fixture / shared['source']['path'], external / 'plugins/work-notes')
(external / '.agents/plugins/marketplace.json').write_text(json.dumps({'name': 'codex-plugins-api', 'plugins': [dict(shared, source={'source': 'local', 'path': './plugins/work-notes'})]}), encoding='utf-8')
codex('plugin', 'remove', 'work-notes@codex-plugins-chatgpt')
codex('plugin', 'marketplace', 'add', str(external))
codex('plugin', 'add', 'work-notes@codex-plugins-api')
assert 'work-notes already installed from codex-plugins-api; skipped' in sync()
listing = codex('plugin', 'list')
assert len([p for p in listing['installed'] if p['name'] == 'work-notes']) == 1
assert 'work-notes' not in json.loads((client / 'state.json').read_text(encoding='utf-8-sig'))['plugins']
record('CROSS MARKET DEDUPLICATION', 'API-owned work-notes reused, no duplicate install')

data = tomllib.loads(config_file.read_text(encoding='utf-8-sig'))
for key, value in tomllib.loads(config).items():
    assert data[key] == value
assert (home / 'auth.json').read_bytes() == auth
record('CUSTOMER AUTH AND MODEL', 'Original provider, endpoint, model and auth bytes unchanged')
record('COMPLETE', str(work))
