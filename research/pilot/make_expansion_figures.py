"""Reproduce vector paper figures from anonymised additional-batch results."""
import argparse
import csv
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.graphics.shapes import Drawing,String,STATE_DEFAULTS
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics import renderPDF

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font_directory", type=Path, help="Directory containing Liberation Serif")
    fonts = parser.parse_args().font_directory
    for name,file in [('PaperSerif','LiberationSerif-Regular.ttf'),('PaperBold','LiberationSerif-Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    STATE_DEFAULTS['fontName']='PaperSerif'
    dest=ROOT/'paper/figures';dest.mkdir(exist_ok=True)
    c=canvas.Canvas(str(dest/'study_workflow.pdf'),pagesize=(250,178),invariant=1,initialFontName='PaperSerif')
    c.setTitle('Repository analysis and pending contextual review')
    stages=[('Freeze the repository sample','20 pilot projects + 10 additional projects'),
            ('Discover candidate values','Gitleaks 8.30.1 with fixed configuration'),
            ('Reconstruct first-parent history','Exact-value presence, removal and return'),
            ('Prepare contextual evidence','AI proposals; human decisions still pending')]
    for i,(title,detail) in enumerate(stages):
        y=139-i*43
        c.setStrokeColor(HexColor('#274C68'));c.setFillColor(HexColor('#F3F6F8'))
        c.roundRect(5,y,240,33,3,fill=1,stroke=1)
        c.setFillColor(HexColor('#17232D'));c.setFont('PaperBold',10)
        c.drawCentredString(125,y+20,title);c.setFont('PaperSerif',8.3)
        c.drawCentredString(125,y+7,detail)
        if i<3:
            c.line(125,y,125,y-9);c.line(125,y-9,122,y-6);c.line(125,y-9,128,y-6)
    c.save()
    table = ROOT / "research/batches/2026-11-04/summary/repositories.csv"
    with table.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    values = [int(row["distinct_candidates"]) for row in rows]
    assert len(values)==10 and sum(values)==123
    d=Drawing(260,166)
    plot=VerticalBarChart();plot.x=30;plot.y=30;plot.width=220;plot.height=112
    plot.data=[values];plot.categoryAxis.categoryNames=[r['repository_id'] for r in rows]
    plot.categoryAxis.labels.fontName='PaperSerif';plot.categoryAxis.labels.fontSize=8
    plot.valueAxis.valueMin=0;plot.valueAxis.valueMax=110;plot.valueAxis.valueStep=25
    plot.valueAxis.labels.fontName='PaperSerif';plot.valueAxis.labels.fontSize=8
    plot.bars[0].fillColor=HexColor('#43677D');plot.bars[0].strokeWidth=0
    plot.barLabels.fontName='PaperBold';plot.barLabels.fontSize=8;plot.barLabels.nudge=4
    plot.barLabelFormat='%d';d.add(plot)
    d.add(String(30,154,'Distinct candidates per additional repository',fontName='PaperSerif',fontSize=9))
    d.add(String(140,6,'Repository ID',textAnchor='middle',fontName='PaperSerif',fontSize=8))
    renderPDF.drawToFile(d,str(dest/'expansion_candidates.pdf'),initialFontName='PaperSerif',invariant=1)
    print('Created workflow and candidate-distribution vector figures')


if __name__=='__main__':main()
