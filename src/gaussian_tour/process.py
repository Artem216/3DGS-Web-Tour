from __future__ import annotations

import subprocess
from pathlib import Path

from .models import CommandResult


class CommandError(RuntimeError):
    def __init__(self, result: CommandResult):
        self.result = result
        command = " ".join(result.command)
        super().__init__(
            f"Command failed with exit code {result.returncode}: {command}\n{result.stderr}"
        )


class CommandRunner:
    def run(
        self,
        command: list[str],
        *,
        cwd: Path | None = None,
        dry_run: bool = False,
    ) -> CommandResult:
        if dry_run:
            return CommandResult(command=command, returncode=0, stdout="", stderr="")

        try:
            completed = subprocess.run(
                command,
                cwd=cwd,
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError as exc:
            result = CommandResult(
                command=command,
                returncode=127,
                stderr=f"Executable not found: {command[0]}",
            )
            raise CommandError(result) from exc
        result = CommandResult(
            command=command,
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
        if result.returncode != 0:
            raise CommandError(result)
        return result
