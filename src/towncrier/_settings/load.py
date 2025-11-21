# Copyright (c) Amber Brown, 2015
# See LICENSE for details.

from __future__ import annotations

import atexit
import dataclasses
import os
import re
import sys

from contextlib import ExitStack
from pathlib import Path
from typing import Any, Literal, Mapping, Sequence

from click import ClickException

from .._settings import fragment_types as ft


if sys.version_info < (3, 10):
    import importlib_resources as resources
else:
    from importlib import resources


if sys.version_info < (3, 11):
    import tomli as tomllib
else:
    import tomllib


re_resource_template = re.compile(r"[-\w.]+:[-\w.]+$")


@dataclasses.dataclass
class Config:
    sections: Mapping[str, str]
    types: Mapping[str, Mapping[str, Any]]
    template: str | tuple[str, str]
    start_string: str
    package: str = ""
    package_dir: str = "."
    single_file: bool = True
    filename: str = "NEWS.rst"
    directory: str | None = None
    version: str | None = None
    name: str = ""
    title_format: str | Literal[False] = ""
    issue_format: str | None = None
    underlines: Sequence[str] = ("=", "-", "~")
    wrap: bool = False
    all_bullets: bool = True
    orphan_prefix: str = "+"
    create_eof_newline: bool = True
    create_add_extension: bool = True
    ignore: list[str] | None = None


class ConfigError(ClickException):
    def __init__(self, *args: str, **kwargs: str):
        self.failing_option = kwargs.get("failing_option")
        super().__init__(*args)


def load_config_from_options(
    directory: str | None, config_path: str | None
) -> tuple[str, Config]:
    """
    Load the configuration from a given directory or specific configuration file.

    Unless an explicit configuration file is given, traverse back from the given
    directory looking for a configuration file.

    Returns a tuple of the base directory and the parsed Config instance.
    """
    if config_path is None:
        return traverse_for_config(directory)

    config_path = os.path.abspath(config_path)

    # When a directory is provided (in addition to the config file), use it as the base
    # directory. Otherwise use the directory containing the config file.
    if directory is not None:
        base_directory = os.path.abspath(directory)
    else:
        base_directory = os.path.dirname(config_path)

    if not os.path.isfile(config_path):
        raise ConfigError(f"Configuration file '{config_path}' not found.")
    config = load_config_from_file(base_directory, config_path)

    return base_directory, config


def traverse_for_config(path: str | None) -> tuple[str, Config]:
    """
    Search for a configuration file in the current directory and all parent directories.

    Returns the directory containing the configuration file and the parsed configuration.
    """
    start_directory = directory = os.path.abspath(path or os.getcwd())
    while True:
        config = load_config(directory)
        if config is not None:
            return directory, config

        parent = os.path.dirname(directory)
        if parent == directory:
            raise ConfigError(
                f"No configuration file found.\nLooked back from: {start_directory}"
            )
        directory = parent


def load_config(directory: str) -> Config | None:
    towncrier_toml = os.path.join(directory, "towncrier.toml")
    pyproject_toml = os.path.join(directory, "pyproject.toml")

    if os.path.exists(towncrier_toml):
        config_file = towncrier_toml
    elif os.path.exists(pyproject_toml):
        config_file = pyproject_toml
    else:
        return None

    return load_config_from_file(directory, config_file)


def load_config_from_file(directory: str, config_file: str) -> Config:
    with open(config_file, "rb") as conffile:
        config = tomllib.load(conffile)

    return parse_toml(directory, config)


# Clean up possible temporary files on exit.
_file_manager = ExitStack()
atexit.register(_file_manager.close)


def parse_toml(base_path: str, config: Mapping[str, Any]) -> Config:
    """Parse a TOML configuration file and return a Config object."""
    if "tool" in config and "towncrier" in config["tool"]:
        config = config["tool"]["towncrier"]

    # Process sections
    sections = config.get("section", {})
    if isinstance(sections, str):
        sections = {"": sections}

    # Process types
    types = config.get("type", ft.DEFAULT_TYPES)

    # Process template
    template = config.get("template", "towncrier:default_template.rst")
    if isinstance(template, str):
        if re_resource_template.match(template):
            pkg, file = template.split(":")
            if not _pkg_file_exists(pkg, file):
                raise ConfigError(
                    f"Could not find template {template!r}.",
                    failing_option="template",
                )
            template = (pkg, file)
        else:
            template_path = os.path.join(base_path, template)
            if not os.path.exists(template_path):
                raise ConfigError(
                    f"Could not find template {template!r}.",
                    failing_option="template",
                )
            template = template_path

    # Process other configuration options
    return Config(
        sections=sections,
        types=types,
        template=template,
        start_string=config.get("start_string", ""),
        package=config.get("package", ""),
        package_dir=config.get("package_dir", "."),
        single_file=config.get("single_file", True),
        filename=config.get("filename", "NEWS.rst"),
        directory=config.get("directory"),
        version=config.get("version"),
        name=config.get("name", ""),
        title_format=config.get("title_format", ""),
        issue_format=config.get("issue_format"),
        underlines=config.get("underlines", ("=", "-", "~")),
        wrap=config.get("wrap", False),
        all_bullets=config.get("all_bullets", True),
        orphan_prefix=config.get("orphan_prefix", "+"),
        create_eof_newline=config.get("create_eof_newline", True),
        create_add_extension=config.get("create_add_extension", True),
        ignore=config.get("ignore"),
    )


def _pkg_file_exists(pkg: str, file: str) -> bool:
    """
    Check whether *file* exists within *pkg*.
    """
    return resources.files(pkg).joinpath(file).is_file()
