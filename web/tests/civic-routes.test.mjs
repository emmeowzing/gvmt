import {test} from "node:test";
import assert from "node:assert/strict";
import {civicState,viewPath,groupPath,recordedFrame} from "../src/civic-routes.mjs";
import {playbackDelay} from "../src/playback-speed.mjs";
const origin="https://government.lavenvale.com";
test("civic links round trip figure, metric, observation, hidden series and speed",()=>{
  const url="/studies/state-history/?frame=1776-07-04&option=U.S.+House&hidden=0,2&fit=off&speed=1.5";
  const parsed=civicState(new URL(url,origin));
  assert.equal(parsed.plots["state-history"].option,"U.S. House");
  assert.equal(viewPath(parsed),url.replace("0,2","0%2C2"));
  assert.deepEqual(civicState(new URL(viewPath(parsed),origin)),parsed);
});
test("group links retain independently selected plot frames",()=>{
  const id=groupPath("U.S. Congress");
  assert.equal(id,"group-u-s-congress");
  const link="/studies/"+id+"/?p.congresses.frame=42&p.roll-coverage.speed=2";
  const parsed=civicState(new URL(link,origin));
  assert.equal(parsed.plots.congresses.frame,"42");
  assert.equal(parsed.plots["roll-coverage"].speed,"2");
  assert.equal(viewPath(parsed),link);
});
test("legacy civic bookmarks still resolve and corporation-only state is not serialized",()=>{
  const path="/#tab=studies&figure=state-history&day=1900-01-01&entity=should-not-appear";
  const parsed=civicState(new URL(path,origin));
  assert.equal(viewPath(parsed),"/studies/state-history/?day=1900-01-01");
  assert.equal(recordedFrame(["1776-01-01","1800-01-01","2000-01-01"],{},parsed.day),1);
  assert.equal(viewPath(civicState(new URL("/#tab=sources",origin))),"/sources/");
});
test("Congress uses 1s at normal speed; the final hold remains five seconds",()=>{
  assert.equal(playbackDelay({kind:"congress",speed:1}),1000);
  assert.equal(playbackDelay({kind:"congress",speed:2}),500);
  assert.equal(playbackDelay({kind:"congress",speed:.5}),2000);
  assert.equal(playbackDelay({kind:"congress",speed:1.5}),667);
  assert.equal(playbackDelay({last:true,kind:"congress",speed:2}),5000);
});
