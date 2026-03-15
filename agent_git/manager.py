"""Core Git repository management operations."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class CommitResult(BaseModel):
    """Result of a git commit operation."""

    hash: str = Field(description="Short commit hash")
    message: str = Field(description="Commit message")
    success: bool = Field(default=True)


class RepoStatus(BaseModel):
    """Current status of the repository."""

    branch: str = Field(description="Current branch name")
    staged: list[str] = Field(default_factory=list)
    modified: list[str] = Field(default_factory=list)
    untracked: list[str] = Field(default_factory=list)
    clean: bool = Field(default=True)


class GitManager:
    """Manages core Git repository operations.

    Provides a high-level interface for init, clone, status, add, commit,
    push, and pull operations on a Git repository.
    """

    def __init__(self, repo_path: str | Path) -> None:
        self.repo_path = Path(repo_path).resolve()

    def _run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        """Run a git command in the repository directory."""
        return subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            check=check,
        )

    def init(self, bare: bool = False) -> Path:
        """Initialize a new Git repository.

        Args:
            bare: If True, create a bare repository.

        Returns:
            Path to the initialized repository.
        """
        self.repo_path.mkdir(parents=True, exist_ok=True)
        cmd = ["init"]
        if bare:
            cmd.append("--bare")
        self._run(*cmd)
        return self.repo_path

    def clone(self, url: str, dest: Optional[str | Path] = None) -> Path:
        """Clone a remote repository.

        Args:
            url: The URL of the repository to clone.
            dest: Optional destination path. Defaults to a subdirectory
                  derived from the URL inside ``repo_path``.

        Returns:
            Path to the cloned repository.
        """
        dest_path = Path(dest) if dest else self.repo_path
        subprocess.run(
            ["git", "clone", url, str(dest_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        self.repo_path = dest_path.resolve()
        return self.repo_path

    def status(self) -> RepoStatus:
        """Get the current repository status.

        Returns:
            A RepoStatus object describing staged, modified, and untracked files.
        """
        result = self._run("status", "--porcelain", "-b")
        lines = result.stdout.strip().splitlines()

        branch = "unknown"
        staged: list[str] = []
        modified: list[str] = []
        untracked: list[str] = []

        for line in lines:
            if line.startswith("## "):
                branch = line[3:].split("...")[0]
                continue
            if len(line) < 4:
                continue
            index_status = line[0]
            work_status = line[1]
            filename = line[3:]

            if index_status in ("A", "M", "D", "R"):
                staged.append(filename)
            if work_status in ("M", "D"):
                modified.append(filename)
            if index_status == "?" and work_status == "?":
                untracked.append(filename)

        clean = not staged and not modified and not untracked
        return RepoStatus(
            branch=branch,
            staged=staged,
            modified=modified,
            untracked=untracked,
            clean=clean,
        )

    def add(self, *paths: str, all: bool = False) -> None:
        """Stage files for the next commit.

        Args:
            paths: File paths to stage.
            all: If True, stage all changes (``git add -A``).
        """
        if all:
            self._run("add", "-A")
        elif paths:
            self._run("add", *paths)
        else:
            raise ValueError("Provide file paths or set all=True")

    def commit(self, message: str, allow_empty: bool = False) -> CommitResult:
        """Create a new commit with the staged changes.

        Args:
            message: The commit message.
            allow_empty: If True, allow commits with no staged changes.

        Returns:
            A CommitResult with the new commit hash and message.
        """
        cmd = ["commit", "-m", message]
        if allow_empty:
            cmd.append("--allow-empty")
        result = self._run(*cmd)
        # Extract short hash from output like "[main abc1234] message"
        first_line = result.stdout.strip().splitlines()[0]
        hash_str = ""
        if "]" in first_line:
            hash_str = first_line.split("]")[0].split()[-1]
        return CommitResult(hash=hash_str, message=message)

    def push(self, remote: str = "origin", branch: Optional[str] = None, set_upstream: bool = False) -> str:
        """Push commits to a remote repository.

        Args:
            remote: Remote name (default ``origin``).
            branch: Branch to push. If None, pushes the current branch.
            set_upstream: If True, sets the upstream tracking reference.

        Returns:
            Command output as a string.
        """
        cmd = ["push"]
        if set_upstream:
            cmd.append("-u")
        cmd.append(remote)
        if branch:
            cmd.append(branch)
        result = self._run(*cmd, check=False)
        return result.stdout + result.stderr

    def pull(self, remote: str = "origin", branch: Optional[str] = None) -> str:
        """Pull changes from a remote repository.

        Args:
            remote: Remote name (default ``origin``).
            branch: Branch to pull. If None, pulls the current branch.

        Returns:
            Command output as a string.
        """
        cmd = ["pull", remote]
        if branch:
            cmd.append(branch)
        result = self._run(*cmd, check=False)
        return result.stdout + result.stderr
