import subprocess
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parent / "list_changed_workflow_inputs.sh"
WORKFLOW = """
name: Test
on:
    workflow_call:
env:
    CADDY_VERSION: 1.0.0
permissions:
    contents: read
jobs:
    lint-caddy:
        if: ${{ inputs.caddy }}
        steps:
            - run: caddy:$CADDY_VERSION fmt
    lint-python:
        if: ${{ inputs.python || inputs.hm-ray }}
        steps:
            - run: ruff check
"""
SQL_JOB = """
    lint-sql:
        if: ${{ inputs.sql }}
        steps:
            - run: sqruff lint
"""


def run_git(repository: Path, *arguments: str) -> None:
    subprocess.run(  # noqa: S603
        [  # noqa: S607
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            *arguments,
        ],
        cwd=repository,
        check=True,
    )


def list_changed_inputs(repository: Path, before: str | None, after: str) -> list[str]:
    workflow_path = repository / ".github/workflows/.lint.yaml"
    workflow_path.parent.mkdir(parents=True)
    run_git(repository, "init", "--quiet")
    for content in (before, after):
        if content is not None:
            workflow_path.write_text(content)
        run_git(repository, "add", ".")
        run_git(repository, "commit", "--quiet", "--allow-empty", "--message=test")
    result = subprocess.run(  # noqa: S603
        [SCRIPT_PATH],
        cwd=repository,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.split()


class TestListChangedWorkflowInputs:
    @pytest.mark.parametrize(
        ("before", "after", "expected"),
        [
            pytest.param(WORKFLOW, WORKFLOW + SQL_JOB, ["sql"], id="new job"),
            pytest.param(
                WORKFLOW,
                WORKFLOW.replace("ruff check", "ruff check --fix"),
                ["hm-ray", "python"],
                id="edited job",
            ),
            pytest.param(WORKFLOW + SQL_JOB, WORKFLOW, [], id="removed job"),
            pytest.param(
                WORKFLOW,
                WORKFLOW.replace("inputs.caddy", "inputs.caddyfile"),
                [],
                id="edited condition",
            ),
            pytest.param(WORKFLOW, f"# Comment\n{WORKFLOW}", [], id="comment"),
            pytest.param(
                WORKFLOW,
                WORKFLOW.replace("1.0.0", "2.0.0"),
                ["caddy"],
                id="environment variable",
            ),
            pytest.param(
                WORKFLOW,
                WORKFLOW.replace("contents: read", "contents: write"),
                ["caddy", "hm-ray", "python"],
                id="shared setting",
            ),
            pytest.param(None, WORKFLOW, ["caddy", "hm-ray", "python"], id="new file"),
        ],
    )
    def test_lists_inputs_of_changed_jobs(
        self,
        tmp_path: Path,
        before: str | None,
        after: str,
        expected: list[str],
    ) -> None:
        assert list_changed_inputs(tmp_path, before, after) == expected
