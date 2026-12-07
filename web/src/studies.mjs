const repo="https://github.com/emmeowzing/gvmt";
const tree=(ref,path)=>repo+"/tree/"+ref+"/"+path;
const blob=(ref,path)=>repo+"/blob/"+ref+"/"+path;
const items=[
 ["Representation","Legislatures, statehood and changes in representation across the states.",4],
 ["U.S. Congress","Congress-by-Congress roll-call patterns, party and national context.",2],
 ["Representation and GDP","State trajectories measured against national economic series, with gaps visible.",3],
 ["120th Congress preview","Election-only composition; distinct from recorded votes in a seated Congress.",5],
 ["Supreme Court judgments","Historical case evidence, chronological gaps and source notes.",6],
 ["Historical coverage","Cross-study source inventory with limits, missing periods and links to original archives.",8],
];
export const studies=items.map(([title,description,pr])=>({title,description,review:repo+"/pull/"+pr}));
const commit={
  2:"9cd7800638d4b51597f8093aaa44746825ace117",
  3:"d5f83a232f464dfbc5b7b25cd868703247ed4998",
  4:"a66160b5338f5e23050f87b023ada2834a0cc84d",
  5:"6ced5f9027e95b975d5fa58dc1d0817d595b0db8",
  6:"b2113eaed9cfcfdb37938af06c59df9963607c80",
  8:"b219e0f61f0f31207e0190c6def9a2264e12c0e3",
};
export const studyLinks={
  "Representation": [{label:"Historical animation",url:blob(commit[4],"studies/representation/history/cross_state_history.gif")},{label:"Study files",url:tree(commit[4],"studies/representation/history")}],
  "U.S. Congress": [{label:"Animation",url:blob(commit[2],"studies/congresses/congresses.gif")},{label:"Study files",url:tree(commit[2],"studies/congresses")}],
  "Representation and GDP": [{label:"Modern animation",url:blob(commit[3],"studies/representation-gdp/representation-gdp.gif")},{label:"1950s onward and earlier research",url:tree(commit[3],"studies/representation-gdp")}],
  "Supreme Court judgments": [{label:"Figure",url:blob(commit[6],"studies/court-rulings/history/case_judgment_matrix.png")},{label:"Study files",url:tree(commit[6],"studies/court-rulings/history")}],
  "Historical coverage": [{label:"Coverage map",url:blob(commit[8],"studies/coverage/coverage-map.png")},{label:"Study files",url:tree(commit[8],"studies/coverage")}],
};
export const sources=[
  {name:"Old NYSE (Yale)",id:"yale",unit:"securities",color:"#846b49",about:"Securities with a positive observed price in Yale’s monthly archive; includes debt and unclassified instruments.",url:"https://som.yale.edu/centers/international-center-for-finance/data/historical-financial-research-data/new-york-exchange"},
  {name:"WIKI/PRICES",id:"wiki",unit:"ticker labels",color:"#48695c",about:"One source ticker label with a positive observed closing price. Symbols are not verified issuer identities.",url:"https://www.kaggle.com/datasets/marketneutral/quandl-wiki-prices-us-equites"},
  {name:"SEC EDGAR",id:"sec",unit:"periodic filer IDs",color:"#345a71",about:"Distinct CIKs observed from documented periodic filings, not a census of active private businesses.",url:"https://www.sec.gov/Archives/edgar/full-index/"},
];
