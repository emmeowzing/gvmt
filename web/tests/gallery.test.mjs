import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import {buildPlot,framesOf,optionsOf} from "../src/gallery-plots.mjs";
const read=(path)=>JSON.parse(readFileSync(new URL("../public/gallery/"+path,import.meta.url)));
const index=read("index.json");
const data=(name)=>read("data/"+name+".json");

test("gallery only exports native data and source-only limitations",()=>{
  assert.equal(index.version,2);
  const ids=new Set(index.figures.map(r=>r.id));
  assert.equal(ids.size,index.figures.length);
  assert.equal(index.figures.filter(r=>r.kind==="committee").length,50);
  assert.ok(index.figures.every(r=>r.source.startsWith("https://github.com/lavenvale/government/")));
  assert.ok(index.figures.every(r=>!r.media&&!r.poster&&(!r.data||r.data.endsWith(".json"))));
  assert.ok(index.figures.every(r=>r.data||r.kind==="unavailable"));
});

test("seat denominators form genuine fixed-scale heat maps and preserve missing status",()=>{
  const s=data("state-history");
  assert.equal(s.frames.length,147);
  assert.equal(s.states.length,50);
  const [mask,observed]=buildPlot(s,0,s.metrics[0]).traces;
  assert.ok(mask.z.every(row=>row.every(value=>value===0)));
  assert.ok(observed.z.every(row=>row.every(value=>value===null)));
  const out=buildPlot(s,s.frames.length-1,s.metrics[0]).traces[1];
  assert.equal(out.zmin,-7);
  assert.equal(out.zmax,7);
  const ne=s.states.indexOf("NE");
  assert.ok(out.z[ne].every(n=>n===null));
  assert.equal(out.z[0][0],0);
  assert.equal(data("state-klarner").frames.length,25);
});

test("original date ledgers, Congress coordinates, and measured chart counts are retained",()=>{
  assert.ok(index.figures.every(record=>record.group!=="Enterprises"));
  const congress=data("congresses");
  assert.equal(congress.frames.length,119);
  const terms=data("congress-119");
  const p=buildPlot(congress,118,"Senate",terms);
  assert.equal(p.traces.reduce((sum,t)=>sum+t.x.length,0),terms.chambers.Senate.meta.eligible);
  assert.equal(p.exact[1][1],terms.chambers.Senate.meta.rollcalls);
  const q=data("gdp-quarterly"), quarter=buildPlot(q,0,Object.keys(q.y)[0]);
  assert.equal(quarter.traces[1].x.length,49);
  assert.ok(quarter.traces[1].x.every(value=>value>30000));
  assert.ok(quarter.traces[1].y.every(value=>value>0));
});

test("native committee records retain original sorted observed edges, not zero padding",()=>{
  const w=data("committees-wy");
  assert.equal(w.kind,"committee");
  assert.ok(w.rows.length<=8);
  assert.ok(w.rows.every((r,i)=>r[1]>0&&(i===0||w.rows[i-1][1]>=r[1])));
  assert.ok(w.snapshot.includes("bcdda400007b22d92cc889ca946d44a4c9811a28"));
});


test("all shipped normalized plot models have a valid trace family",()=>{
  for(const entry of index.figures.filter(entry=>entry.data)){
    const spec=data(entry.id);
    if(spec.kind==="network")continue;
    const frames=framesOf(spec);
    for(const i of new Set([0,Math.max(0,frames.length-1)])){
      for(const option of optionsOf(spec,i).length?optionsOf(spec,i):[undefined]){
        const extra=spec.kind==="congress"?data("congress-"+frames[i]):null;
        const model=buildPlot(spec,i,option,extra);
        assert.ok(model?.traces.length,entry.id+" has an empty native model");
        assert.ok(model.traces.every(t=>["scatter","bar","heatmap"].includes(t.type)),entry.id);
        assert.ok(JSON.stringify(model).length>4,entry.id);
      }
    }
  }
});


test("Congress data preserve common PC axes across every term and chamber",()=>{
  const spec=data("congresses");
  spec.frames.forEach((key,i)=>{
    const term=data("congress-"+key);
    for(const chamber of optionsOf(spec,i)){
      const model=buildPlot(spec,i,chamber,term);
      for(const [axis,values] of [["x",model.traces.flatMap(t=>t.x)],["y",model.traces.flatMap(t=>t.y)]]){
        const [min,max]=spec.axes[axis];
        assert.deepEqual(model.layout[axis+"axis"].range,[min,max]);
        assert.equal(model.layout[axis+"axis"].autorange,false);
        assert.ok(values.every(v=>v>min&&v<max));
      }
    }
  });
});
