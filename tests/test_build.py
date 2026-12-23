from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from collections import Counter
from scripts import build
from scripts import check_sources

class DataTests(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((build.SOURCE/"cdc_annual_public.json").read_bytes())

    def test_cdc_totals_and_grain(self):
        rows=build.group_cdc(self.raw)
        self.assertEqual(len(self.raw["Data"]),799)
        self.assertEqual(len(rows),518)
        self.assertEqual(len({(r[0],r[2],r[3]) for r in rows}),518)
        self.assertEqual(sum(r[-1] for r in rows),890)
        self.assertEqual(sum(r[-1] for r in rows if r[3]=="Dead"),309)
        self.assertEqual(sum(r[-1] for r in rows if r[3]=="Unknown"),5)
        self.assertEqual(sum(r[-1] for r in rows if r[2]=="Before 1993"),31)
        self.assertEqual(sum(r[-1] for r in rows if r[2]=="Unknown"),2)

    def test_group_do_not_drop_repeated_keys(self):
        row={"StateFIPS":"04","IllnessOnsetYear":"2023","Outcome":"Alive","CaseCount":2}
        self.assertEqual(build.group_cdc({"Data":[row,row]})[0][-1],4)

    def test_invalid_source_rows_rejected(self):
        row={"StateFIPS":"04","IllnessOnsetYear":"2023","Outcome":"Alive","CaseCount":-1}
        with self.assertRaises(ValueError):
            build.group_cdc({"Data":[row]})
        row["CaseCount"]=0
        row["StateFIPS"]="XX"
        with self.assertRaises(ValueError):
            build.group_cdc({"Data":[row]})
        with self.assertRaises(ValueError):
            build.group_cdc({"Data":[]})

    def test_who_classifications_and_revisions(self):
        who=build.read_who(build.SOURCE/"who_outbreak_reports.csv")
        totals=[sum(r[k] for k in build.WHO_COUNTS[:4]) for r in who]
        self.assertEqual(totals,[7,8,11,13,13])
        self.assertEqual([r["confirmed"] for r in who],[2,6,8,11,12])
        self.assertEqual(who[2]["inconclusive"],1)
        self.assertEqual(who[3]["inconclusive"],0)
        self.assertIsNone(who[0]["confirmed_deaths"])
        self.assertEqual(who[-1]["status"],"contained")
        self.assertEqual(who[-1]["reported_deaths"],3)

    def test_build_sql_and_deterministic_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            dashboard=path/"index.html"
            payload=build.build(output=path,dashboard=dashboard)
            self.assertEqual(payload["latest"][0]["total_reported"],13)
            self.assertEqual(payload["latest"][0]["reported_death_ratio_pct"],23.1)
            with closing(sqlite3.connect(path/"hantavirus.sqlite")) as conn:
                self.assertEqual(conn.execute("SELECT SUM(cases) FROM us_by_year").fetchone()[0],890)
                self.assertEqual(conn.execute("SELECT SUM(cases) FROM us_by_state").fetchone()[0],890)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM outbreak_latest").fetchone()[0],1)
            first=dashboard.read_bytes()
            self.assertNotIn(b"/*__DATA__*/",first)
            build.build(output=path,dashboard=dashboard)
            self.assertEqual(dashboard.read_bytes(),first)

    def test_source_check_does_not_modify_reviewed_data(self):
        before=(build.SOURCE/"cdc_annual_public.json").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            def fetch(url):
                if "cdc.gov" in url:
                    return before
                return b"<html>Hantavirus outbreak report</html>"
            result=check_sources.check(path,fetch)
            self.assertEqual(result["sources"][0]["status"],"unchanged")
            self.assertTrue((path/"cdc_candidate.json").exists())
            self.assertEqual((build.SOURCE/"cdc_annual_public.json").read_bytes(),before)

    def test_source_check_failure_is_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            def fetch(_):
                raise OSError("offline")
            result=check_sources.check(Path(directory),fetch)
            self.assertTrue(all(r["status"]=="failed" for r in result["sources"]))

if __name__=="__main__":
    unittest.main()
