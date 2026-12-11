"""Execute the release shell with local stubs; never invoke a real remote write."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def test_monday_schedule_and_no_zenodo_api(self):
        workflow = (ROOT / '.github/workflows/update.yml').read_text()
        self.assertIn("cron: '29 3 * * 1'", workflow)
        self.assertIn('python3 -m unittest discover -s tests -v', workflow)
        self.assertIn('python3 scripts/update.py', workflow)
        self.assertNotIn('api.zenodo', workflow)
        self.assertIn('cancel-in-progress: false', workflow)

    def test_commit_tag_release_only_for_changes(self):
        workflow = (ROOT / '.github/workflows/update.yml').read_text()
        block = workflow.rsplit('        run: |\n', 1)[1]
        script = '\n'.join(line[10:] for line in block.splitlines())
        for changed in (False, True):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temp:
                root = Path(temp); log = root / 'commands.log'
                # Stub names shadow git and gh only within the child process.
                # They log arguments and cannot touch a repository or network.
                git = root / 'git'
                git.write_text('#!/bin/bash\n'
                               'printf "git %s\\n" "$*" >> "$COMMAND_LOG"\n'
                               'if [[ "$1" == diff ]]; then exit "$DIFF_EXIT"; fi\n'
                               'if [[ "$1" == rev-parse ]]; then exit 1; fi\n')
                gh = root / 'gh'; gh.write_text('#!/bin/bash\nprintf "gh %s\\n" "$*" >> "$COMMAND_LOG"\n')
                git.chmod(0o755); gh.chmod(0o755)
                env = {**os.environ, 'PATH': str(root) + os.pathsep + os.environ['PATH'],
                       'COMMAND_LOG': str(log), 'DIFF_EXIT': '1' if changed else '0',
                       'GITHUB_RUN_NUMBER': '123', 'GITHUB_REF_NAME': 'main'}
                run = subprocess.run(['bash', '-c', script], cwd=root, env=env,
                                     capture_output=True, text=True, timeout=20)
                self.assertEqual(run.returncode, 0, run.stderr)
                commands = log.read_text().splitlines()
                self.assertTrue(any(c == 'git add -- data/' for c in commands))
                for prefix in ('git commit ', 'git tag ', 'git push --atomic ', 'gh release create '):
                    self.assertEqual(sum(c.startswith(prefix) for c in commands), int(changed), commands)


if __name__ == '__main__':
    unittest.main()
