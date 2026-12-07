import test from "node:test";
import assert from "node:assert/strict";
import {enterpriseDestination,civicFigure,civicTab} from "../src/cutover.mjs";
const destination=(input)=>enterpriseDestination(new URL(input,"https://government.lavenvale.com"));
test("legacy corporate links preserve applicable selection on Enterprise",()=>{
  assert.equal(destination("/#tab=enterprises&day=1900-01-01&entity=standard-oil"),
    "https://enterprise.lavenvale.com/enterprises/network/?day=1900-01-01&entity=standard-oil");
  assert.equal(destination("/enterprises/registries/?state=MS&report=bulk"),
    "https://enterprise.lavenvale.com/enterprises/registries/?state=MS&report=bulk");
  for(const id of ["enterprises-annual","enterprises-monthly","enterprise-firms","enterprise-cluster","group-enterprises"]){
    const expected="https://enterprise.lavenvale.com/studies/"+id+"/?frame=2020";
    assert.equal(destination("/#tab=studies&figure="+id+"&frame=2020"),expected);
    assert.equal(destination("/studies/"+id+"/?frame=2020"),expected);
  }
});
test("Government home, civic route and legacy sources stay local",()=>{
  for(const value of ["/","/#tab=studies&day=2026-12-07&cadence=month","/studies/state-history/","/#tab=sources","/sources/"])assert.equal(destination(value),null);
  assert.equal(civicFigure(new URL("https://government.lavenvale.com/studies/state-history/")),"state-history");
  assert.equal(civicTab(new URL("https://government.lavenvale.com/#tab=sources")),"sources");
});
