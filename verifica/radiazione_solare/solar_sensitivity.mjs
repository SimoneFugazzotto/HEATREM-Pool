// HEATREM solar deposition sensitivity — 25 November 2026
// Reproduction of the reduced-order JavaScript model used in the study.
// No external dependencies. Not the coupled HEATREM solver.
// Run from any directory: node verifica/radiazione_solare/solar_sensitivity.mjs
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
const baseline=process.argv[2]||path.join(here,'baseline_L12.csv');
const output=process.argv[3]||here;
function simulate(csv){
const lines=csv.trim().split(/\r?\n/),hdr=lines[0].replace(/^\uFEFF/,"").split(";"),data=lines.slice(1).map(l=>Object.fromEntries(l.split(";").map((v,i)=>[hdr[i],Number(v)])));
const A=8,cp=4185,vol=[.1,.1,.1,.1,8*.0603-Math.PI*.0603**2/4*12],M0=data[0].M_p_kg;
const rho=t=>1000*(1-(t+288.9414)/(508929.2*(t+68.12963))*(t-3.9863)**2);
const ps=t=>611.21*Math.exp((18.678-t/234.5)*t/(257.14+t)),pa=101325,pva=.5*ps(20);
function ev(t){let pv=ps(t),rs=(pa-pv)/(287.05*(t+273.15)),ra=(pa-pva)/(287.05*293.15);return A/3600*Math.max(35*rs*Math.cbrt(Math.max(0,ra-rs))*Math.max(0,.621945*(pv/(pa-pv)-pva/(pa-pva))),5e-5*Math.max(0,pv-pva));}
const series=data.map(d=>({t:d.T_s_C,q:d.Q_conv_kW*1000,ratio:d.m_dot_ev_kg_h/3600/ev(d.T_s_C)})).sort((a,b)=>a.t-b.t);
function interp(t,key){let lo=0,hi=series.length-1;if(t<=series[0].t)return series[0][key];if(t>=series[hi].t){if(key==="q")return series[hi].q*Math.pow((t-20)/(series[hi].t-20),1.1);return series[hi][key];}while(hi-lo>1){let m=(lo+hi)>>1;if(series[m].t<=t)lo=m;else hi=m;}let a=series[lo],b=series[hi];return a[key]+(b[key]-a[key])*(t-a.t)/(b.t-a.t||1);}
function geom(T,M){let m=vol.map((v,i)=>v*rho(T[i]));m.push(M-m.reduce((a,b)=>a+b,0));let H=.1103+m[5]/rho(T[5])/A;return {m,H,V:[...vol,m[5]/rho(T[5])]};}
function run(G,alpha,mode,dt=2){let T=Array(6).fill(20),M=M0;const Q=A*G*alpha,history=[];for(let time=0;time<28800;time+=dt){let g=geom(T,M);if(time%120===0)history.push([time,...T,M0-M,g.H*100]);let h=[.0125,.0125,.0125,.0125,.0603,g.H-.1103],i=Math.min(data.length-2,Math.floor(time/120)),w=(time-data[i].time_s)/120,qP=1000*(data[i].Q_p_kW*(1-w)+data[i+1].Q_p_kW*w);let s=Array(6).fill(0);s[4]=qP;let ts=T[5],me=ev(ts)*interp(ts,"ratio"),latent=2501000-2361*ts;s[5]-=me*latent+interp(ts,"q")+.96*5.670374419e-8*A*((ts+273.15)**4-293.15**4);let vt=g.V.reduce((a,b)=>a+b,0);for(let j=0;j<6;j++){let f=mode==="uniform"?g.V[j]/vt:mode==="surface"?(j===5?1:0):mode==="half"?.5*g.V[j]/vt+(j===5?.5:0):mode==="bottom"?(j===0?1:0):0;s[j]+=Q*f;}
for(let j=0;j<5;j++){let k=.598+.0013*((T[j]+T[j+1])/2-20);let flux=A*k*(T[j]-T[j+1])/((h[j]+h[j+1])/2);s[j]-=flux;s[j+1]+=flux;}
let next=T.map((v,j)=>v+dt*s[j]/(cp*g.m[j]));let newM=M-me*dt,ng=geom(next,newM),accum=0;for(let j=0;j<5;j++){accum+=ng.m[j]-g.m[j];let f=-accum/dt;if(f>0)next[j+1]+=dt*f*(T[j]-T[j+1])/ng.m[j+1];else next[j]+=dt*(-f)*(T[j+1]-T[j])/ng.m[j];}
let groups=[];for(let j=0;j<6;j++){groups.push({ids:[j],m:ng.m[j],e:ng.m[j]*next[j]});while(groups.length>1){let b=groups[groups.length-1],a=groups[groups.length-2];if(a.e/a.m<=b.e/b.m)break;groups.splice(-2,2,{ids:a.ids.concat(b.ids),m:a.m+b.m,e:a.e+b.e});}}for(const group of groups)for(const j of group.ids)next[j]=group.e/group.m;
T=next;M=newM;
}let g=geom(T,M);history.push([28800,...T,M0-M,g.H*100]);return {G,alpha,mode,dt,Tmean:T.reduce((a,t,j)=>a+t*g.m[j],0)/M,Ts:T[5],Tbottom:T[0],ev:M0-M,Hcm:g.H*100,history};}
let out=[run(0,.85,"uniform")];for(let G of [200,400,800])for(let mode of ["uniform","surface","half","bottom"])out.push(run(G,.85,mode));for(let a of [.6,1])for(let mode of ["uniform","surface"])out.push(run(400,a,mode));out.push(run(400,.85,"uniform",1),run(400,.85,"surface",1));
return {out,baseRepo:{Tmean:data.at(-1).T_p_C,Ts:data.at(-1).T_s_C,Tbottom:data.at(-1).T_bottom_C,ev:data.at(-1).M_ev_kg,Hcm:data.at(-1).H_cm}};
}
function serialize(res){
const keys=["G","alpha","mode","dt","Tmean","Ts","Tbottom","ev","Hcm"];
const header="G_W_m2,alpha,mode,dt_s,T_mean_C,T_surface_C,T_bottom_C,evaporated_kg,level_cm";
const summary=header+"\n"+res.out.map(r=>keys.map(k=>typeof r[k]==="number"?r[k].toFixed(8):r[k]).join(",")).join("\n")+"\n";
const histories="G_W_m2,alpha,mode,dt_s,time_s,T_layer1_C,T_layer2_C,T_layer3_C,T_layer4_C,T_layer5_C,T_layer6_C,evaporated_kg,level_cm\n"+res.out.flatMap(r=>r.history.map(h=>[r.G,r.alpha,r.mode,r.dt,...h].map(v=>typeof v==="number"?v.toFixed(8):v).join(","))).join("\n")+"\n";
return {summary,histories};}
const result=simulate(fs.readFileSync(baseline,'utf8'));
const {summary,histories}=serialize(result);
fs.mkdirSync(output,{recursive:true});
fs.writeFileSync(path.join(output,'results_summary.csv'),summary);
fs.writeFileSync(path.join(output,'results_transients.csv'),histories);
console.log('Reference:', result.baseRepo);
console.log('Completed', result.out.length,'cases');
