import {createReadStream, statSync} from "node:fs";
import {createServer} from "node:http";
import {extname, resolve, sep} from "node:path";

const root=resolve("dist");
const port=Number(process.env.GOVERNMENT_TEST_PORT??4173);
const host="127.0.0.1";
const mime={".css":"text/css",".html":"text/html",".js":"text/javascript",".json":"application/json",
  ".png":"image/png",".svg":"image/svg+xml",".txt":"text/plain",".woff2":"font/woff2",".xml":"application/xml"};
function send(response,path,status){
  response.writeHead(status,{"content-type":mime[extname(path)]??"application/octet-stream"});
  createReadStream(path).pipe(response);
}
createServer((request,response)=>{
  let pathname;
  try{pathname=decodeURIComponent(new URL(request.url??"/",`http://${host}`).pathname);}
  catch{response.writeHead(400).end("Invalid request path");return;}
  let path=resolve(root,"."+pathname);
  if(path!==root&&!path.startsWith(root+sep)){response.writeHead(404).end("Not found");return;}
  if(statSync(path,{throwIfNoEntry:false})?.isDirectory())path=resolve(path,"index.html");
  if(statSync(path,{throwIfNoEntry:false})?.isFile()){
    send(response,path,200);return;
  }
  // Model Pages, not Vite's 200 SPA fallback: missing JSON can never look successful.
  if((request.headers.accept??"").includes("text/html")){
    send(response,resolve(root,"404.html"),404);return;
  }
  response.writeHead(404,{"content-type":"text/plain"}).end("No built asset: "+pathname);
}).listen(port,host);
