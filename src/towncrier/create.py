# Copyright (c) Stephen Finucane, 2019
# See LICENSE for details.

"""
Create a new fragment.
"""

from __future__ import annotations

import os

from pathlib import Path
from typing import cast

import click

from ._builder import FragmentsPath
from ._settings import config_option_help, load_config_from_options


DEFAULT_CONTENT = "Add your info here"


@click.command(name="create")
@click.pass_context
@click.option(
    "--dir",
    "directory",
    default=None,
    metavar="PATH",
    help="Create fragment in directory. Default to current directory.",
)
@click.option(
    "--config",
    "config",
    default=None,
    metavar="FILE_PATH",
    help=config_option_help,
)
@click.option(
    "--edit/--no-edit",
    default=None,
    help="Open an editor for writing the newsfragment content.",
)
@click.option(
    "-c",
    "--content",
    type=str,
    default=DEFAULT_CONTENT,
    help="Sets the content of the new fragment.",
)
@click.option(
    "--section",
    type=str,
    help="The section to create the fragment for.",
)
@click.argument("filename", default="")
def _main(
    ctx: click.Context,
    directory: str | None,
    config: str | None,
    filename: str,
    edit: bool | None,
    content: str,
    section: str | None,
) -> None:
    """
    Create a new news fragment.

    If FILENAME is not provided, you'll be prompted to create it.

    Towncrier has a few standard types of news fragments, signified by the file
    extension.

    \b
    These are:
    * .feature - a new feature
    * .bugfix - a bug fix
    * .doc - a documentation improvement,
    * .removal - a deprecation or removal of public API,
    * .misc - an issue has been closed, but it is not of interest to users.

    If the FILENAME base is just '+' (to create a fragment not tied to an
    issue), it will be appended with a random hex string.
    """
    __main(ctx, directory, config, filename, edit, content, section)


def __main(ctx: click.Context, directory: (str | None), config_path: (str |
    None), filename: str, edit: (bool | None), content: str, section: (str |
    None)) ->None:
    """
    The main entry point.
    """
    config = load_config_from_options(directory, config_path)
    fragments_directory = FragmentsPath(
        cast(str, directory if directory is not None else config.directory),
        config,
    )

    if not filename:
        raise click.UsageError("Filename must be provided")

    if filename == "+":
        import secrets
        filename = f"+{secrets.token_hex(4)}"

    if section is not None:
        fragments_directory = fragments_directory / section

    path = fragments_directory / filename

    if path.exists():
        raise click.UsageError(f"File {path} already exists")

    fragments_directory.mkdir(parents=True, exist_ok=True)

    if edit is None:
        edit = content == DEFAULT_CONTENT

    if edit:
        content = _get_news_content_from_user(content)

    if not content:
        raise click.UsageError("Aborting creation of empty fragment")

    path.write_text(content)
    click.echo(f"Created news fragment at {path}")


def _get_news_content_from_user(message: str, extension: str = "") -> str:
    initial_content = """
# Please write your news content. Lines starting with '#' will be ignored, and
# an empty message aborts.
"""
    if message:
        initial_content = f"{message}\n{initial_content}"
    content = click.edit(initial_content, extension=extension or ".txt")
    if content is None:
        return message
    all_lines = content.split("\n")
    lines = [line.rstrip() for line in all_lines if not line.lstrip().startswith("#")]
    return "\n".join(lines).strip()


if __name__ == "__main__":  # pragma: no cover
    _main()
