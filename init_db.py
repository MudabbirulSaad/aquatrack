#!/usr/bin/env python3
"""Compatibility entry point for database initialization."""

from aquatrack_edge.adapters.db.mysql_repository import initialize_database as _initialize_database
from aquatrack_edge.config.settings import load_settings


def initialize_database():
    _initialize_database(load_settings().database)


if __name__ == "__main__":
    initialize_database()
