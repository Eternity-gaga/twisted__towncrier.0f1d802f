# Copyright (c) Amber Brown, 2018
# See LICENSE for details.


from __future__ import annotations

import os
import sys

from subprocess import CalledProcessError
from typing import Container
from warnings import warn

import click

from ._builder import find_fragments
from ._git import get_remote_branches, list_changed_files_compared_to_branch
from ._settings import config_option_help, load_config_from_options


def _get_default_compare_branch(branches: Container[str]) -> str | None:
    if "origin/main" in branches:
        return "origin/main"
    if "origin/master" in branches:
        warn(
            'Using "origin/master" as default compare branch is deprecated '
            "and will be removed in a future version.",
            DeprecationWarning,
            stacklevel=2,
        )
        return "origin/master"
    return None


@click.command(name="check")
@click.option(
    "--compare-with",
    default=None,
    metavar="BRANCH",
    help=(
        "Checks files changed running git diff --name-only BRANCH... "
        "BRANCH is the branch to be compared with. "
        "Default to origin/main"
    ),
)
@click.option(
    "--dir",
    "directory",
    default=None,
    metavar="PATH",
    help="Check fragment in directory. Default to current directory.",
)
@click.option(
    "--config",
    "config",
    default=None,
    metavar="FILE_PATH",
    help=config_option_help,
)
def _main(compare_with: str | None, directory: str | None, config: str | None) -> None:
    """
    Check for new fragments on a branch.
    """
    __main(compare_with, directory, config)


def __main(comparewith: (str | None), directory: (str | None), config_path:
    (str | None)) ->None:
    """TODO: Implement this function"""
    base_directory = directory if directory is not None else os.getcwd()
    
    try:
        branches = get_remote_branches()
    except CalledProcessError:
        print("fatal: not a git repository")
        sys.exit(1)

    if comparewith is None:
        comparewith = _get_default_compare_branch(branches)
        if comparewith is None:
            print("fatal: no default branch found to compare against (origin/main or origin/master)")
            sys.exit(1)

    try:
        changed_files = list_changed_files_compared_to_branch(comparewith)
    except CalledProcessError:
        print(f"fatal: branch {comparewith} not found")
        sys.exit(1)

    config = load_config_from_options(base_directory, config_path)
    fragment_directory = os.path.join(base_directory, config.sections.get("dir", "changes"))

    fragments = find_fragments(fragment_directory, config.sections)

    if not fragments:
        print("No fragments found.")
        sys.exit(1)

    fragment_filenames = {fragment.name for fragment in fragments}
    changed_fragment_filenames = set()

    for filename in changed_files:
        basename = os.path.basename(filename)
        if basename in fragment_filenames:
            changed_fragment_filenames.add(basename)

    if not changed_fragment_filenames:
        print(f"No fragments found on branch (compared to {comparewith}).")
        sys.exit(1)

    print(f"Found {len(changed_fragment_filenames)} fragments (compared to {comparewith}):")
    for fragment in sorted(changed_fragment_filenames):
        print(f"- {fragment}")


if __name__ == "__main__":  # pragma: no cover
    _main()
