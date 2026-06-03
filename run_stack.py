#!/usr/bin/env python3
"""Run the AquaTrack edge controller and HTTP adapter together."""

from aquatrack_edge.infrastructure.composition.stack import run_edge_stack


if __name__ == "__main__":
    run_edge_stack()
