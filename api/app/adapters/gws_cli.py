import json
import subprocess
from dataclasses import dataclass


class GwsCliError(RuntimeError):
    def __init__(self, message: str, command: list[str], exit_code: int | None = None) -> None:
        super().__init__(message)
        self.command = command
        self.exit_code = exit_code


@dataclass(frozen=True)
class GwsCli:
    binary: str = "gws"
    account: str | None = None
    timeout_seconds: int = 30

    def run(
        self,
        command: list[str],
        *,
        params: dict | None = None,
        body: dict | None = None,
        format_override: str | None = "json",
    ) -> dict:
        args = [self.binary]
        if self.account:
            args.extend(["--account", self.account])
        args.extend(command)

        if params:
            args.extend(["--params", json.dumps(params, separators=(",", ":"))])
        if body is not None:
            args.extend(["--json", json.dumps(body, separators=(",", ":"))])
        if format_override:
            args.extend(["--format", format_override])

        try:
            completed = subprocess.run(
                args,
                check=False,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
        except FileNotFoundError as exc:
            raise GwsCliError(
                (
                    f"gws binary not found at '{self.binary}'. "
                    "Install @googleworkspace/cli and ensure it is on PATH."
                ),
                command=args,
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise GwsCliError(
                f"gws command timed out after {self.timeout_seconds}s",
                command=args,
            ) from exc

        if completed.returncode != 0:
            stderr = completed.stderr.strip()
            stdout = completed.stdout.strip()
            details = stderr or stdout or "Unknown gws error"
            raise GwsCliError(
                f"gws command failed: {details}",
                command=args,
                exit_code=completed.returncode,
            )

        output = completed.stdout.strip()
        if not output:
            return {}

        try:
            return json.loads(output)
        except json.JSONDecodeError as exc:
            raise GwsCliError(
                (
                    "gws returned non-JSON output. "
                    "Run with --format json or inspect command output manually."
                ),
                command=args,
            ) from exc
