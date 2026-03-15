"""Branch management operations for Git repositories."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class BranchInfo(BaseModel):
    """Information about a Git branch."""

    name: str = Field(description="Branch name")
    is_current: bool = Field(default=False, description="Whether this is the active branch")
    tracking: Optional[str] = Field(default=None, description="Remote tracking branch")


class MergeResult(BaseModel):
    """Result of a merge operation."""

    success: bool = Field(default=True)
    source: str = Field(description="Branch that was merged")
    target: str = Field(description="Branch that received the merge")
    conflicts: list[str] = Field(default_factory=list)
    message: str = Field(default="")


class BranchManager:
    """Manages Git branch operations.

    Provides create, switch, merge, delete, list, and current-branch
    functionality.
    """

    def __init__(self, repo_path: str | Path) -> None:
        self.repo_path = Path(repo_path).resolve()

    def _run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            check=check,
        )

    def create(self, name: str, start_point: Optional[str] = None) -> BranchInfo:
        """Create a new branch.

        Args:
            name: Name of the new branch.
            start_point: Optional commit or branch to start from.

        Returns:
            BranchInfo for the newly created branch.
        """
        cmd = ["branch", name]
        if start_point:
            cmd.append(start_point)
        self._run(*cmd)
        return BranchInfo(name=name, is_current=False)

    def switch(self, name: str, create: bool = False) -> BranchInfo:
        """Switch to a branch.

        Args:
            name: Branch name to switch to.
            create: If True, create the branch if it doesn't exist.

        Returns:
            BranchInfo for the branch that is now active.
        """
        cmd = ["checkout"]
        if create:
            cmd.append("-b")
        cmd.append(name)
        self._run(*cmd)
        return BranchInfo(name=name, is_current=True)

    def merge(self, source: str, no_ff: bool = False) -> MergeResult:
        """Merge a branch into the current branch.

        Args:
            source: Branch name to merge from.
            no_ff: If True, always create a merge commit.

        Returns:
            A MergeResult describing the outcome.
        """
        target = self.get_current()
        cmd = ["merge"]
        if no_ff:
            cmd.append("--no-ff")
        cmd.append(source)
        result = self._run(*cmd, check=False)

        conflicts: list[str] = []
        success = result.returncode == 0
        if not success:
            # Collect conflicted files
            status = self._run("diff", "--name-only", "--diff-filter=U", check=False)
            conflicts = [f for f in status.stdout.strip().splitlines() if f]

        return MergeResult(
            success=success,
            source=source,
            target=target,
            conflicts=conflicts,
            message=result.stdout + result.stderr,
        )

    def delete(self, name: str, force: bool = False) -> bool:
        """Delete a branch.

        Args:
            name: Branch to delete.
            force: If True, force-delete even if not fully merged.

        Returns:
            True if the branch was deleted successfully.
        """
        flag = "-D" if force else "-d"
        result = self._run("branch", flag, name, check=False)
        return result.returncode == 0

    def list_branches(self, remote: bool = False) -> list[BranchInfo]:
        """List all branches.

        Args:
            remote: If True, include remote-tracking branches.

        Returns:
            A list of BranchInfo objects.
        """
        cmd = ["branch"]
        if remote:
            cmd.append("-a")
        result = self._run(*cmd)

        branches: list[BranchInfo] = []
        for line in result.stdout.strip().splitlines():
            is_current = line.startswith("* ")
            name = line.lstrip("* ").strip()
            if name:
                branches.append(BranchInfo(name=name, is_current=is_current))
        return branches

    def get_current(self) -> str:
        """Get the name of the current branch.

        Returns:
            The current branch name as a string.
        """
        result = self._run("rev-parse", "--abbrev-ref", "HEAD")
        return result.stdout.strip()
