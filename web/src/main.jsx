import React from "react";
import {createRoot} from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

const base=import.meta.env.BASE_URL;
const load=async file=>{
  const response=await fetch(base+"data/"+file);
  if(!response.ok)throw new Error("HTTP "+response.status);
  return response.json();
};
const root=createRoot(document.getElementById("root"));
root.render(<p className="loading" role="status">Loading the civic atlas…</p>);
Promise.all([load("archive.json"),load("enterprise-population.json")]).then(([archive,population])=>{
  if(archive.schema!==1||!Array.isArray(archive.nodes)||!Array.isArray(archive.edges)
    ||!population.first_observations_per_day)throw new Error("Unexpected data schema");
  root.render(<App archive={archive} population={population}/>);
}).catch(()=>{
  root.render(<main className="library" role="alert"><h1>The archive could not load</h1><p>Reload to try again, or browse the source studies in the repository.</p><a href="https://github.com/lavenvale/government">Open the repository</a></main>);
});
