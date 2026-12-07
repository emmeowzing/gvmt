import assert from "node:assert/strict";
import {test} from "node:test";
import {figurePath,recordedFrame,routeState,viewPath} from "../src/routes.mjs";

const parse=(url,bounds)=>routeState(new URL(url,"https://government.lavenvale.com"),bounds);
test("legacy links retain the selected plot, calendar and options in the canonical route",()=>{
  const state=parse("/#tab=studies&day=2026-12-07&cadence=month&figure=state-history&option=Senate");
  assert.equal(viewPath(state),"/studies/state-history/?day=2026-12-07&option=Senate");
  assert.deepEqual(parse(viewPath(state)),state);
  assert.equal(viewPath(parse("/#tab=studies&figure=all%3AState+rosters+and+committees")),"/studies/group-state-rosters-and-committees/");
  assert.equal(viewPath(parse("/#tab=studies&figure=..%2F%2Fexample.org")),"/studies/congresses/");
});
test("comparison cards store each plot's independent selections",()=>{
  const state=parse("/studies/group-representation/?p.state-history.frame=2020-01-01&p.state-history.option=House&p.representation-benchmark.option=Senate");
  assert.equal(state.plots["state-history"].frame,"2020-01-01");
  assert.equal(state.plots["representation-benchmark"].option,"Senate");
  assert.deepEqual(parse(viewPath(state)),state);
  assert.equal(viewPath({...state,figure:"state-history"}),"/studies/state-history/?frame=2020-01-01&option=House");
});
test("enterprise graph and issuer directory keep their own shareable controls",()=>{
  const state=parse("/enterprises/issuers/?day=2024-09-09&issuer=exxonmobil&issuerQuery=Exxon&rings=log&detail=connections");
  assert.equal(state.workspace,"issuers");
  assert.deepEqual(parse(viewPath(state)),state);
  assert.equal(viewPath(parse("/sources/")),"/sources/");
});
test("frame identity survives a different index and dates use the last known observation",()=>{
  assert.equal(recordedFrame(["2021-01-01","2022-01-01","2023-01-01"],{frame:"2022-01-01"}),1);
  assert.equal(recordedFrame(["2020-01-01","2022-01-01"],{},"2021-01-01"),0);
  assert.equal(recordedFrame([118,119,120],{frame:"119"}),1);
});
