// Test authored dashboard logic without opening a browser or network.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const html=fs.readFileSync(path.join(__dirname,"../dashboard/index.html"),"utf8");
const data=html.match(/<script type="application\/json" id="payload">([\s\S]*?)<\/script>/)[1];
const code=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1];
class Element {
 constructor(tag="div"){this.tag=tag;this.children=[];this.textContent="";this._value=undefined;this.events={};this.style={setProperty(){}};this.classList={add(){}};}
 append(el){this.children.push(el);} get value(){return this._value!==undefined?this._value:(this.children.find(c=>c.selected)||this.children.find(c=>c.tag==="option"))?.value||"";} set value(v){this._value=v;}
 replaceChildren(){this.children=[];this.textContent="";}
 setAttribute(){}
 addEventListener(event,fn){this.events[event]=fn;}
 get rows(){return this.children;}
 get text(){return this.textContent+" "+this.children.map(c=>c.text).join(" ");}
}
const ids=new Map();const document={getElementById(id){if(!ids.has(id))ids.set(id,new Element());return ids.get(id);},createElement(tag){return new Element(tag);},createElementNS(ns,tag){return new Element(tag);}};
document.getElementById("payload").textContent=data;
const ctx=vm.createContext({document,console});vm.runInContext(code,ctx);
const el=id=>document.getElementById(id),text=id=>el(id).text;
assert.match(text("overviewCards"),/890/);assert.match(text("overviewCards"),/Contained/);
assert.match(text("usCards"),/309/);assert.match(text("usCards"),/34\.9%/);
assert.match(text("outbreakCards"),/23\.1%/);
assert.equal(el("outbreakTable").rows.length,5);
el("report").value="DON599";el("report").events.change();
assert.match(text("outbreakCards"),/7/);assert.match(text("classificationLegend"),/Suspected 5/);
el("report").value="DON601";el("report").events.change();assert.match(text("classificationLegend"),/Inconclusive 1/);
el("report").value="DON611";el("report").events.change();assert.match(text("classificationLegend"),/Confirmed 12/);
el("state").value="Wisconsin";el("state").events.change();assert.match(text("stateBars"),/Wisconsin/);
const payload=JSON.parse(data);const absent=payload.states.find(s=>!payload.us.some(r=>r.state_name===s.state_name&&r.onset_period==="Unknown"));
el("state").value=absent.state_name;el("period").value="Unknown";el("period").events.change();
assert.match(text("usCards"),/No published records/);assert.match(text("usCards"),/Not available/);
assert.match(text("yearChart"),/No numeric-year data/);
assert.match(text("qualityChecks"),/518/);assert.match(text("qualityChecks"),/799/);
console.log("Dashboard logic checks passed: initial totals, report switching, state filter, empty selection, quality counters.");
