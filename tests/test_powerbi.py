import base64
import csv
import io
import json
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"powerbi/project"
R=P/"Hantavirus.Report"/"definition"
class PowerBIProjectTest(unittest.TestCase):
    def test_model_and_report_references(self):
        project=json.loads((P/"Hantavirus.pbip").read_text(encoding="utf-8"))
        self.assertEqual(project["artifacts"][0]["report"]["path"],"Hantavirus.Report")
        model=json.loads((P/"Hantavirus.SemanticModel/model.bim").read_text(encoding="utf-8"))
        tables={t["name"]:t for t in model["model"]["tables"]}
        self.assertEqual(set(tables),{"US Surveillance","WHO Reports","Quality"})
        self.assertFalse(model["model"].get("relationships"))
        for table,filename in [("US Surveillance","us_surveillance.csv"),("WHO Reports","outbreak_timeline.csv"),("Quality","powerbi_quality.csv")]:
            expr=" ".join(tables[table]["partitions"][0]["source"]["expression"])
            embedded=base64.b64decode(re.search(r'Binary.FromText\("([^"]+)"',expr)[1])
            a=list(csv.reader(io.StringIO(embedded.decode("utf-8"))))
            with (ROOT/"data/processed"/filename).open(encoding="utf-8",newline="") as f:
                self.assertEqual(a,list(csv.reader(f)))
        pages=json.loads((R/"pages/pages.json").read_text(encoding="utf-8"))
        self.assertEqual(len(pages["pageOrder"]),4)
        count=0
        for pid in pages["pageOrder"]:
            self.assertTrue((R/"pages"/pid/"page.json").exists())
            for visualfile in (R/"pages"/pid/"visuals").glob("*/visual.json"):
                v=json.loads(visualfile.read_text(encoding="utf-8"))
                pos=v["position"]
                self.assertLessEqual(pos["x"]+pos["width"],1280)
                self.assertLessEqual(pos["y"]+pos["height"],720)
                for role in v["visual"].get("query",{}).get("queryState",{}).values():
                    for p in role["projections"]:
                        kind,obj=next(iter(p["field"].items()))
                        t=tables[obj["Expression"]["SourceRef"]["Entity"]]
                        fields=t["measures" if kind=="Measure" else "columns"]
                        self.assertIn(obj["Property"],[f["name"] for f in fields])
                count+=1
        self.assertGreaterEqual(count,20)

    def test_headline_kpis_do_not_require_card_scrolling(self):
        expected={"Overview":6,"U.S. surveillance":4,"WHO outbreak explorer":4,"Data quality":0}
        for pagefile in (R/"pages").glob("*/page.json"):
            page=json.loads(pagefile.read_text(encoding="utf-8"))
            cards=[]
            for visualfile in (pagefile.parent/"visuals").glob("*/visual.json"):
                v=json.loads(visualfile.read_text(encoding="utf-8"))
                if v["visual"]["visualType"]=="cardVisual":
                    cards.append(v)
                    self.assertEqual(len(v["visual"]["query"]["queryState"]["Data"]["projections"]),1)
            self.assertEqual(len(cards),expected[page["displayName"]])
            for i,v in enumerate(cards):
                a=v["position"]
                for other in cards[i+1:]:
                    b=other["position"]
                    overlaps=(a["x"]<b["x"]+b["width"] and b["x"]<a["x"]+a["width"] and
                              a["y"]<b["y"]+b["height"] and b["y"]<a["y"]+a["height"])
                    self.assertFalse(overlaps)


if __name__=="__main__":
    unittest.main()
