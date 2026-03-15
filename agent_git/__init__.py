"""Agent Git Manager — An AI agent for managing Git repositories."""

from agent_git.manager import GitManager
from agent_git.branch import BranchManager
from agent_git.diff import DiffAnalyzer
from agent_git.changelog import ChangelogGenerator
from agent_git.pr import PRManager
from agent_git.conflicts import ConflictResolver

__all__ = [
    "GitManager",
    "BranchManager",
    "DiffAnalyzer",
    "ChangelogGenerator",
    "PRManager",
    "ConflictResolver",
]

__version__ = "0.1.0"
