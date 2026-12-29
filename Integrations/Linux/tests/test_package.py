import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[3]


class PackageTests(unittest.TestCase):
    def test_ordered_provider_install_and_upgrade(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            env = dict(os.environ, HOME=temporary, XDG_CONFIG_HOME=str(home / 'config'),
                       XDG_DATA_HOME=str(home / 'data'))
            command = ['python3', str(REPO / 'Integrations/Linux/install.py'),
                       '--binary', '/usr/bin/true', '--cli', '/usr/bin/true']
            preferences = home / 'config/openbar/linux.json'
            providers = ['antigravity', 'grok', 'codex', 'claude']
            subprocess.run([*command, '--providers', *providers], env=env, check=True, capture_output=True)
            subprocess.run(command, env=env, check=True, capture_output=True)
            settings = json.loads(preferences.read_text())
            self.assertEqual(settings['provider'], 'custom')
            self.assertEqual(settings['providerOrder'], providers)
            self.assertEqual(settings['barProviders'], 0)
            for invalid in [[], ['codex', 'codex'], ['all'], ['bad/id'], ['x' * 81],
                            [str(i) for i in range(81)], ['codex', '--provider', 'claude']]:
                with self.subTest(ids=invalid):
                    result = subprocess.run([*command, '--providers', *invalid], env=env, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(json.loads(preferences.read_text()), settings)

    def test_symlinked_binary_is_packaged_as_a_regular_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            binary = root / 'binary-link'
            binary.symlink_to('/usr/bin/true')
            subprocess.run(['python3', str(REPO / 'Integrations/Linux/package.py'), '--binary', str(binary),
                            '--version', '0.0.0-test', '--output', str(root)], check=True, capture_output=True)
            with tarfile.open(next(root.glob('*.tar.gz'))) as archive:
                member = next(item for item in archive.getmembers() if item.name.endswith('/bin/openbar-linux'))
                self.assertTrue(member.isfile(), 'The packaged executable must not depend on a host symlink')
                self.assertEqual(member.mode, 0o755)
                self.assertEqual(archive.extractfile(member).read(), Path('/usr/bin/true').read_bytes())

    def test_archive_installs_without_a_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(['python3', str(REPO / 'Integrations/Linux/package.py'), '--binary', '/usr/bin/true',
                            '--version', '0.0.0-test', '--output', str(root)], check=True, capture_output=True)
            archive_path = next(root.glob('*.tar.gz'))
            self.assertRegex(archive_path.name, r'^OpenBarDesktop-v0\.0\.0-test-linux-(x86_64|aarch64)\.tar\.gz$')
            subprocess.run([str(REPO / 'Scripts/generate_release_checksum.sh'), str(archive_path)],
                           check=True, capture_output=True)
            checksum = Path(str(archive_path) + '.sha256')
            self.assertEqual(checksum.read_text().split()[1], archive_path.name)
            # The release inventory publishes every .github/release.json asset with a .sha256 sidecar.
            assets = [name.format(version='0.0.0-test')
                      for name in json.loads((REPO / '.github/release.json').read_text())['assets']]
            self.assertIn(archive_path.name, assets)
            self.assertEqual(checksum.name, archive_path.name + '.sha256')
            with tarfile.open(archive_path) as archive:
                names = {name.split('/', 1)[1] for name in archive.getnames()}
                fixed = {'bin/openbar-linux', 'README.md', 'LICENSE', 'THIRD_PARTY_NOTICES', 'Integrations/Linux/install.py',
                         'Integrations/Linux/icon.svg', 'Integrations/Omarchy/Panel.qml',
                         'Integrations/Omarchy/manifest.json'}
                logos = sorted((REPO / 'Sources/OpenBar/Resources').glob('ProviderIcon-*.svg'))
                self.assertTrue(logos)
                self.assertEqual(names, fixed | {f'Integrations/Omarchy/icons/{logo.name}' for logo in logos})
                self.assertFalse(any('linux.json' in name for name in archive.getnames()))
                notice = next(item for item in archive.getmembers() if item.name.endswith('/THIRD_PARTY_NOTICES'))
                self.assertIn(b'UNICODE LICENSE V3', archive.extractfile(notice).read())
                archive.extractall(root / 'unpacked', filter='data')
            package = next((root / 'unpacked').iterdir())
            home = root / 'home'
            env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / 'config'),
                       XDG_DATA_HOME=str(home / 'data'))
            subprocess.run(['python3', str(package / 'Integrations/Linux/install.py'), '--cli', '/usr/bin/true'],
                           env=env, check=True, capture_output=True)
            self.assertTrue((home / '.local/bin/openbar-linux').is_file())
            shell = home / 'config/omarchy/shell.json'
            shell.parent.mkdir(parents=True)
            shell.write_text(json.dumps({'bar': {'layout': {'right': []}}}))
            for _ in range(2):
                subprocess.run(['python3', str(package / 'Integrations/Linux/install.py'),
                                '--cli', '/usr/bin/true', '--omarchy'], env=env, check=True, capture_output=True)
                installed = shell.parent / 'plugins/serbinenko.openbar/icons'
                for logo in logos:
                    self.assertEqual((installed / logo.name).read_bytes(), logo.read_bytes())

    def test_invalid_version_does_not_create_an_archive(self):
        with tempfile.TemporaryDirectory() as temporary:
            for version in ['../escape', 'v1.2.3', '1.0;command', '1.0\nother']:
                result = subprocess.run(['python3', str(REPO / 'Integrations/Linux/package.py'),
                                         '--binary', '/usr/bin/true', '--version', version, '--output', temporary],
                                        capture_output=True)
                self.assertNotEqual(result.returncode, 0)
            self.assertEqual(list(Path(temporary).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
