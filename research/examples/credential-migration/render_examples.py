"""Render the two fictional configuration files as annotated editor views."""

import argparse
import subprocess
import tempfile
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def render(source, title, subtitle, destination):
    lines = source.read_text().splitlines()
    width = 425
    height = 58 + 22 * len(lines)
    with tempfile.TemporaryDirectory(prefix="credentials-figure-") as temporary:
        pdf_path = Path(temporary) / "panel.pdf"
        panel = canvas.Canvas(
            str(pdf_path), pagesize=(width, height), initialFontName="ExampleMono"
        )
        panel.setFillColor(HexColor("#F7F9FC"))
        panel.rect(0, 0, width, height, fill=1, stroke=0)
        panel.setFillColor(HexColor("#E8EEF5"))
        panel.rect(0, height - 35, width, 35, fill=1, stroke=0)
        panel.setFillColor(HexColor("#18324A"))
        panel.setFont("ExampleBold", 12)
        panel.drawString(15, height - 22, title)
        panel.setFillColor(HexColor("#405B70"))
        panel.setFont("ExampleMono", 9)
        panel.drawRightString(width - 15, height - 22, subtitle)
        for index, line in enumerate(lines, start=1):
            y = height - 34 - 22 * index
            panel.setFillColor(HexColor("#526A81"))
            panel.drawRightString(23, y, str(index))
            panel.setFont("ExampleMono", 13)
            panel.setFillColor(HexColor("#20523C" if title.endswith(".json") else "#18324A"))
            panel.drawString(40, y, line)
            panel.setFont("ExampleMono", 9)
        panel.save()
        subprocess.run(
            ["pdftoppm", "-png", "-singlefile", "-r", "240", str(pdf_path),
             str(destination.with_suffix(""))],
            check=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font_directory", type=Path, help="Directory containing Liberation Mono")
    args = parser.parse_args()
    for name, filename in (("ExampleMono", "LiberationMono-Regular.ttf"),
                           ("ExampleBold", "LiberationMono-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(args.font_directory / filename)))
    figures = ROOT / "paper" / "figures"
    render(HERE / "credentials.example.json", "credentials.json", "Fictional values",
           figures / "credentials_example.png")
    render(HERE / ".gitignore", ".gitignore", "Repository root",
           figures / "gitignore_example.png")


if __name__ == "__main__":
    main()
