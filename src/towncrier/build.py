# Copyright (c) Amber Brown, 2015
# See LICENSE for details.

"""
Build a combined news file from news fragments.
"""

from __future__ import annotations

import os
import sys

from datetime import date
from pathlib import Path

import click

from click import Context, Option, UsageError

from towncrier import _git

from ._builder import find_fragments, render_fragments, split_fragments
from ._project import get_project_name, get_version
from ._settings import ConfigError, config_option_help, load_config_from_options
from ._writer import append_to_newsfile


if sys.version_info < (3, 10):
    import importlib_resources as resources
else:
    from importlib import resources


def _get_date() -> str:
    return date.today().isoformat()


def _validate_answer(ctx: Context, param: Option, value: bool) -> bool:
    value_check = (
        ctx.params.get("answer_yes")
        if param.name == "answer_keep"
        else ctx.params.get("answer_keep")
    )
    if value_check and value:
        click.echo("You can not choose both --yes and --keep at the same time")
        ctx.abort()
    return value


@click.command(name="build")
@click.option(
    "--draft",
    "draft",
    default=False,
    flag_value=True,
    help=(
        "Render the news fragments to standard output. "
        "Don't write to files, don't check versions."
    ),
)
@click.option(
    "--config",
    "config_file",
    default=None,
    metavar="FILE_PATH",
    help=config_option_help,
)
@click.option(
    "--dir",
    "directory",
    default=None,
    metavar="PATH",
    help="Build fragment in directory. Default to current directory.",
)
@click.option(
    "--name",
    "project_name",
    default=None,
    help="Pass a custom project name.",
)
@click.option(
    "--version",
    "project_version",
    default=None,
    help="Render the news fragments using given version.",
)
@click.option(
    "--date",
    "project_date",
    default=None,
    help="Render the news fragments using the given date.",
)
@click.option(
    "--yes",
    "answer_yes",
    default=None,
    flag_value=True,
    help="Do not ask for confirmation to remove news fragments.",
    callback=_validate_answer,
)
@click.option(
    "--keep",
    "answer_keep",
    default=None,
    flag_value=True,
    help="Do not ask for confirmations. But keep news fragments.",
    callback=_validate_answer,
)
def _main(
    draft: bool,
    directory: str | None,
    config_file: str | None,
    project_name: str | None,
    project_version: str | None,
    project_date: str | None,
    answer_yes: bool,
    answer_keep: bool,
) -> None:
    """
    Build a combined news file from news fragment.
    """
    try:
        return __main(
            draft,
            directory,
            config_file,
            project_name,
            project_version,
            project_date,
            answer_yes,
            answer_keep,
        )
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


def __main(draft: bool, directory: (str | None), config_file: (str | None),
    project_name: (str | None), project_version: (str | None), project_date:
    (str | None), answer_yes: bool, answer_keep: bool) ->None:
    """
    The main entry point.
    """
    base_directory = directory if directory is not None else os.getcwd()
    base_directory = os.path.abspath(base_directory)

    config = load_config_from_options(directory, config_file)

    if project_name is None:
        project_name = get_project_name(config, directory)

    if project_version is None:
        project_version = get_version(config, directory)

    if project_date is None:
        project_date = _get_date()

    click.echo(f"Loading template from {config.template}")
    click.echo(f"Loading news fragments from {config.news_dir}")

    fragments = find_fragments(
        Path(base_directory) / config.news_dir,
        config.sections,
        config.types,
        config.underlines,
    )

    click.echo(f"Rendering news fragments...")

    rendered = render_fragments(
        Path(config.template),
        config.issue_format,
        fragments,
        config.filters,
        config.wrap,
        {"name": project_name, "version": project_version, "date": project_date},
        config.top_underline,
    )

    if draft:
        click.echo(rendered)
        return

    fragment_filenames = []
    for fragment_data in split_fragments(fragments):
        fragment_filenames.extend(fragment_data[1])

    if not should_remove_fragment_files(fragment_filenames, answer_yes, answer_keep):
        return

    append_to_newsfile(
        Path(base_directory) / config.filename,
        config.start_line,
        config.title_format,
        rendered,
    )

    for filename in fragment_filenames:
        os.unlink(filename)


def should_remove_fragment_files(
    fragment_filenames: list[str],
    answer_yes: bool,
    answer_keep: bool,
) -> bool:
    if not fragment_filenames:
        click.echo("No news fragments to remove. Skipping!")
        return False
    try:
        if answer_keep:
            click.echo("Keeping the following files:")
            # Not proceeding with the removal of the files.
            return False

        if answer_yes:
            click.echo("Removing the following files:")
        else:
            click.echo("I want to remove the following files:")
    finally:
        # Will always be printed, even for answer_keep to help with possible troubleshooting
        for filename in fragment_filenames:
            click.echo(filename)

    if answer_yes or click.confirm("Is it okay if I remove those files?", default=True):
        return True
    return False


if __name__ == "__main__":  # pragma: no cover
    _main()
