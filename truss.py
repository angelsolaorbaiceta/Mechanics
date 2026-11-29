import argparse
import sys
import time

from output import svg_diagram, text_report
from structure import parse_structure


def parse_arguments():
    parser = argparse.ArgumentParser(description="Solves a truss structure")
    parser.add_argument("--scale", help="scale applied to the geometry (for plotting)",
                        default=2, type=float)
    parser.add_argument("--disp-scale", help="scale applied to the displacements (for plotting)",
                        default=500, type=float)
    parser.add_argument("--load-scale", help="scale applied to the loads (for plotting)",
                        default=0.02, type=float)
    parser.add_argument("--no-draw-original", help="Should draw the original geometry?",
                        action="store_true")
    return parser.parse_args()


def write_file(name, content):
    with open(name, "w", encoding="utf-8") as file:
        file.write(content)


if __name__ == "__main__":
    args = parse_arguments()
    lines = sys.stdin.readlines()
    start_time = time.time()

    structure = parse_structure(lines)
    structure.solve()
    write_file("result.svg", svg_diagram(structure, args))
    write_file("result.txt", text_report(structure))

    print(f"Took {round(time.time() - start_time, 3)} seconds to solve")
