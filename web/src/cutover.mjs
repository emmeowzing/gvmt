const enterprise="https://enterprise.lavenvale.com";
export const enterpriseStudyIds=["enterprises-annual","enterprises-monthly","enterprise-firms","enterprise-cluster","group-enterprises"];
export const enterpriseWorkspaces=["network","issuers","registries"];
const studyIds=new Set(enterpriseStudyIds);
function read({pathname="/",search="",hash=""}){
  const parts=pathname.split("/").filter(Boolean);
  const legacy=new URLSearchParams(hash.replace(/^#/,""));
  const query=parts.length?new URLSearchParams(search):legacy;
  return {parts,query,tab:parts[0]??legacy.get("tab"),figure:parts[1]??query.get("figure")};
}
export function enterpriseDestination(location){
  const {parts,query,tab,figure}=read(location);
  let path;
  if(tab==="enterprises"||tab==="enterprise"){
    const workspace=parts[1]??query.get("workspace");
    path="/enterprises/"+(enterpriseWorkspaces.includes(workspace)?workspace:"network")+"/";
  }else if(tab==="studies"&&(studyIds.has(figure)||figure==="all:Enterprises")){
    path="/studies/"+(figure==="all:Enterprises"?"group-enterprises":figure)+"/";
  }
  if(!path)return null;
  const allowed=/^(day|cadence|entity|q|scope|rings|fit|speed|names|detail|metric|rotation|shading|issuer|issuerQuery|reviewed|state|report|page|ownership|frame|option|hidden|p\.[a-z0-9-]+\.[a-z]+)$/;
  const selection=new URLSearchParams([...query].filter(([key])=>allowed.test(key)));
  return enterprise+path+(selection.size?"?"+selection:"");
}
export function civicTab(location){return read(location).tab==="sources"?"sources":"studies";}
export function civicFigure(location){const route=read(location);return route.tab==="studies"?route.figure:null;}
