"""Generate a portable Power BI project from the reviewed CSV exports.

PBIP/PBIR formats follow Microsoft's published project schemas and sample
(https://learn.microsoft.com/power-bi/developer/projects/projects-overview).
The model imports embedded aggregate CSV snapshots, not absolute local paths.
"""
from pathlib import Path
import base64
import hashlib
import json
import csv

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "powerbi" / "project"
NAME = "Hantavirus"
REPORT = OUT / (NAME + ".Report")
MODEL = OUT / (NAME + ".SemanticModel")
DEFINITION = REPORT / "definition"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
REPORT_SCHEMA = SCHEMA + "item/report/definition/"

def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")

def measure(name, expression, fmt="#,0"):
    return {"name":name,"expression":expression,"formatString":fmt}

def table(name, file, fields, measures):
    # Portable import: a versioned, embedded copy of the regenerated CSV.
    content=base64.b64encode(file.read_bytes()).decode("ascii")
    mtype={"string":"type text","int64":"Int64.Type","double":"type number"}
    cast=", ".join('{"'+src+'", '+mtype[typ]+'}' for src,_,typ in fields)
    expression=[
        "let",
        '    Source = Csv.Document(Binary.FromText("'+content+'", BinaryEncoding.Base64), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        '    Typed = Table.TransformColumnTypes(Headers, {'+cast+'}, "en-US")',
        "in","    Typed"
    ]
    columns=[{"name":label,"sourceColumn":src,"dataType":typ,"summarizeBy":"none"} for src,label,typ in fields]
    return {"name":name,"columns":columns,"measures":measures,
            "partitions":[{"name":name,"mode":"import","source":{"type":"m","expression":expression}}],
            "annotations":[{"name":"PBI_ResultType","value":"Table"}]}

US="US Surveillance"; WHO="WHO Reports"; QUALITY="Quality"
us_measures=[
    measure("US reported cases","SUM('US Surveillance'[Cases])"),
    measure("US recorded deaths",'CALCULATE([US reported cases], KEEPFILTERS(\'US Surveillance\'[Outcome] = "Dead"))'),
    measure("US unknown outcome",'CALCULATE([US reported cases], KEEPFILTERS(\'US Surveillance\'[Outcome] = "Unknown"))'),
    measure("US known outcome ratio","DIVIDE([US recorded deaths], [US reported cases] - COALESCE([US unknown outcome],0))","0.0%"),
]
who_measures=[
    measure("WHO report date","MAX('WHO Reports'[Published date])",""),
    *[measure(label,"VAR lastReport = [WHO report date] RETURN CALCULATE(MAX('WHO Reports'["+column+"]), KEEPFILTERS('WHO Reports'[Published date] = lastReport))")
      for label,column in [("WHO total reported","Reported total"),("WHO confirmed","Confirmed"),("WHO probable","Probable"),("WHO suspected","Suspected"),("WHO inconclusive","Inconclusive"),("WHO reported deaths","Reported deaths")]],
    measure("WHO death ratio","DIVIDE([WHO reported deaths],[WHO total reported])","0.0%"),
]
us_fields=[("state_fips","State FIPS","string"),("state_name","Reporting area","string"),("onset_period","Onset period","string"),("outcome","Outcome","string"),("cases","Cases","int64")]
who_fields=[("event_id","Event ID","string"),("report_id","Report ID","string"),("published_date","Published date","string"),("as_of_date","As of date","string"),
    ("confirmed","Confirmed","int64"),("probable","Probable","int64"),("suspected","Suspected","int64"),("inconclusive","Inconclusive","int64"),
    ("reported_deaths","Reported deaths","int64"),("confirmed_deaths","Confirmed deaths","int64"),("probable_deaths","Probable deaths","int64"),
    ("status","Status","string"),("revision_note","Revision note","string"),("source_url","Source URL","string"),("total_reported","Reported total","int64"),("reported_death_ratio_pct","Reported death ratio percent","double")]
qfields=[("check","Check","string"),("value","Value","string"),("note","Note","string")]

def model():
    q=json.loads((DATA/"quality.json").read_text(encoding="utf-8"))
    m=json.loads((ROOT/"data/source/metadata.json").read_text(encoding="utf-8"))
    qa=DATA/"powerbi_quality.csv"
    with qa.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(["check","value","note"])
        for label,key,note in [
            ("Validation","checks","Snapshot checks passed"),
            ("CDC raw aggregate rows","cdc_raw_rows","Published source records"),
            ("CDC unique groups","cdc_grouped_rows","Aggregate state/onset/outcome"),
            ("CDC cases","cdc_cases","Reconciles to official national total"),
            ("Unknown outcome","cdc_unknown_outcome_cases","Keep distinct from zero"),
            ("Unknown onset","cdc_unknown_onset_cases","Retained outside numeric years"),
            ("Before 1993","cdc_pre_1993_cases","Retrospective onset"),
            ("WHO reviewed reports","who_report_count","Cumulative snapshots; not additive")
        ]: w.writerow([label,q[key],note])
        w.writerow(["CDC source retrieved",m["cdc"]["retrieved"],m["cdc"]["coverage"]])
        w.writerow(["WHO review date",m["who"]["reviewed"],m["who"]["coverage"]])
    tables=[table(US,DATA/"us_surveillance.csv",us_fields,us_measures),
            table(WHO,DATA/"outbreak_timeline.csv",who_fields,who_measures),
            table(QUALITY,qa,qfields,[])]
    write(MODEL/"definition.pbism",{"$schema":SCHEMA+"item/semanticModel/definitionProperties/1.0.0/schema.json","version":"1.0","settings":{}})
    write(MODEL/"model.bim",{"name":NAME,"compatibilityLevel":1600,"model":{
        "culture":"en-US","defaultPowerBIDataSourceVersion":"powerBI_V3","sourceQueryCulture":"en-US",
        "tables":tables,"annotations":[{"name":"PBI_QueryOrder","value":json.dumps([US,WHO,QUALITY])},{"name":"__PBI_TimeIntelligenceEnabled","value":"0"}]}})

def ident(value):
    return hashlib.sha1(value.encode()).hexdigest()[:20]

def literal(value):
    return {"expr":{"Literal":{"Value":value}}}

def projection(table,field,is_measure=False):
    typ="Measure" if is_measure else "Column"
    return {"field":{typ:{"Expression":{"SourceRef":{"Entity":table}},"Property":field}},
            "queryRef":table+"."+field,"nativeQueryRef":field}

def page(key,label):
    pid=ident(key)
    write(DEFINITION/"pages"/pid/"page.json",{"$schema":REPORT_SCHEMA+"page/2.0.0/schema.json",
        "name":pid,"displayName":label,"displayOption":"FitToPage","width":1280,"height":720})
    return pid

def visual(pid,key,typ,rect,roles=None,title=None,objects=None,sort=None):
    vid=ident(pid+key);x,y,w,h=rect
    v={"visualType":typ}
    if roles:
        v["query"]={"queryState":{role:{"projections":projs} for role,projs in roles.items()}}
        if sort: v["query"]["sortDefinition"]={"sort":[{"field":sort[0]["field"],"direction":sort[1]}]}
    if objects: v["objects"]=objects
    if title:
        v["visualContainerObjects"]={"title":[{"properties":{"show":literal("true"),"text":literal("'"+title.replace("'","''")+"'"),"fontSize":literal("16D")}}]}
    write(DEFINITION/"pages"/pid/"visuals"/vid/"visual.json",{"$schema":REPORT_SCHEMA+"visualContainer/2.4.0/schema.json","name":vid,
        "position":{"x":x,"y":y,"width":w,"height":h,"z":1000,"tabOrder":y+x},
        "visual":v})

def text(pid,key,rect,title):
    visual(pid,key,"textbox",rect,title=title,objects={"general":[{"properties":{"paragraphs":[{"textRuns":[{"value":""}]}]}}]})

def card(pid,key,rect,table,field,title):
    # One measure per card: no hidden fourth KPI or horizontal scrolling.
    visual(pid,key,"cardVisual",rect,{"Data":[projection(table,field,True)]},title=title,
           objects={
               "value":[{"properties":{"fontSize":literal("26D")},"selector":{"id":"default"}}],
               "label":[{"properties":{"show":literal("false")},"selector":{"id":"default"}}]
           })

def card_row(pid,key,rect,table,items):
    x,y,width,height=rect
    gap=10
    width_each=(width-gap*(len(items)-1))//len(items)
    for i,(field,label) in enumerate(items):
        card(pid,key if i==0 else key+"-"+str(i),(x+i*(width_each+gap),y,width_each,height),
             table,field,label)

def chart(pid,key,rect,table,category,measures,title,typ="clusteredBarChart",ascending=False):
    p=projection(table,category);p["active"]=True
    m=[projection(table,field,True) for field in measures]
    visual(pid,key,typ,rect,{"Category":[p],"Y":m},title=title,sort=(p if ascending else m[0],"Ascending" if ascending else "Descending"))

def slicer(pid,key,rect,table,field):
    p=projection(table,field);p["active"]=True
    visual(pid,key,"slicer",rect,{"Values":[p]},objects={"data":[{"properties":{"mode":literal("'Dropdown'")}}]})

def table_visual(pid,key,rect,table,fields,title):
    visual(pid,key,"tableEx",rect,{"Values":[projection(table,f) for f in fields]},title=title)

def report():
    write(OUT/(NAME+".pbip"),{"$schema":SCHEMA+"pbip/pbipProperties/1.0.0/schema.json","version":"1.0","artifacts":[{"report":{"path":NAME+".Report"}}],"settings":{"enableAutoRecovery":True}})
    write(REPORT/"definition.pbir",{"$schema":SCHEMA+"item/report/definitionProperties/2.0.0/schema.json","version":"4.0","datasetReference":{"byPath":{"path":"../"+NAME+".SemanticModel"}}})
    write(DEFINITION/"version.json",{"$schema":REPORT_SCHEMA+"versionMetadata/1.0.0/schema.json","version":"2.0.0"})
    theme=json.loads((ROOT/"powerbi/theme.json").read_text(encoding="utf-8"))
    write(REPORT/"StaticResources"/"RegisteredResources"/"HantavirusTheme.json",theme)
    write(DEFINITION/"report.json",{"$schema":REPORT_SCHEMA+"report/3.0.0/schema.json",
        "themeCollection":{"baseTheme":{"name":"CY24SU02","reportVersionAtImport":{"visual":"1.8.89","report":"2.0.89","page":"1.3.89"},"type":"SharedResources"},
                           "customTheme":{"name":"HantavirusTheme.json","reportVersionAtImport":{"visual":"1.8.89","report":"2.0.89","page":"1.3.89"},"type":"RegisteredResources"}},
        "resourcePackages":[{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":"HantavirusTheme.json","path":"HantavirusTheme.json","type":"CustomTheme"}]}]})
    overview=page("overview","Overview"); us=page("us","U.S. surveillance"); who=page("who","WHO outbreak explorer"); qa=page("qa","Data quality")
    write(DEFINITION/"pages"/"pages.json",{"$schema":REPORT_SCHEMA+"pagesMetadata/1.0.0/schema.json","pageOrder":[overview,us,who,qa],"activePageName":overview})
    text(overview,"title",(18,8,1240,45),"Hantavirus surveillance & outbreak intelligence | Historical portfolio demo")
    text(overview,"us-heading",(20,60,610,40),"CDC | confirmed through 2023")
    card_row(overview,"us",(20,105,610,150),US,[("US reported cases","Reported cases"),("US recorded deaths","Recorded deaths"),("US known outcome ratio","Known outcome ratio")])
    text(overview,"who-heading",(650,60,610,40),"WHO | MV Hondius, July 2, 2026 final report")
    card_row(overview,"who",(650,105,610,150),WHO,[("WHO total reported","Reported total"),("WHO confirmed","Confirmed"),("WHO reported deaths","Reported deaths")])
    chart(overview,"spatial",(20,270,610,380),US,"Reporting area",["US reported cases"],"Published cases by reporting area")
    chart(overview,"timeline",(650,270,610,380),WHO,"Published date",["WHO total reported","WHO confirmed"],"WHO report snapshots (not additive)","lineChart",True)
    text(overview,"note",(20,660,1240,45),"CDC and WHO datasets are independent. Counts are historical, not population-adjusted risk or live alerts.")
    text(us,"title",(18,8,1240,45),"U.S. surveillance | CDC public aggregate cases confirmed through 2023")
    slicer(us,"state",(20,60,400,85),US,"Reporting area");slicer(us,"period",(440,60,400,85),US,"Onset period")
    text(us,"kpi-heading",(20,145,1240,38),"Selected reports | unknown outcome excluded from ratio")
    card_row(us,"cards",(20,185,1240,95),US,[("US reported cases","Reported cases"),("US recorded deaths","Recorded deaths"),("US unknown outcome","Unknown outcome"),("US known outcome ratio","Deaths / known outcomes")])
    chart(us,"statebars",(20,290,610,360),US,"Reporting area",["US reported cases"],"Cases by reporting area")
    chart(us,"periodbars",(650,290,610,360),US,"Onset period",["US reported cases"],"Cases by onset period (includes retrospective and unknown)","clusteredColumnChart",True)
    text(us,"note",(20,660,1240,45),"Reporting broadened in 2015. Absence of a published row is not evidence of zero cases.")
    text(who,"title",(18,8,1240,45),"MV Hondius | WHO cumulative report snapshots, May–July 2026")
    slicer(who,"date",(20,60,380,80),WHO,"Published date")
    text(who,"kpi-heading",(420,60,840,60),"Latest report in selected context | deaths / all reported")
    card_row(who,"cards",(20,145,1240,105),WHO,[("WHO total reported","Reported total"),("WHO confirmed","Confirmed"),("WHO reported deaths","Reported deaths"),("WHO death ratio","Deaths / all reported")])
    chart(who,"class",(20,260,610,210),WHO,"Published date",["WHO confirmed","WHO probable","WHO suspected","WHO inconclusive"],"Case classification by report","columnChart",True)
    chart(who,"timeline",(650,260,610,210),WHO,"Published date",["WHO total reported","WHO confirmed"],"Reported and confirmed totals","lineChart",True)
    table_visual(who,"reports",(20,480,1240,175),WHO,["Published date","As of date","Status","Revision note","Source URL"],"Verified WHO report history")
    text(who,"note",(20,660,1240,45),"Each row revises the same outbreak. The final July 2 report records containment; never add cumulative reports.")
    text(qa,"title",(18,8,1240,45),"Data quality | provenance and reconciliation")
    table_visual(qa,"checks",(20,65,1240,575),QUALITY,["Check","Value","Note"],"Reviewed source and validation details")
    text(qa,"note",(20,650,1240,55),"Independent educational portfolio. Source changes require review; no automated publication or personal information.")

if __name__=="__main__":
    model()
    report()
    print("Power BI project generated at", OUT/(NAME+".pbip"))
