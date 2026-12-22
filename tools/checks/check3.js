const fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');
const js=html.split('<script>')[1].split('/* ---------- scale')[0];
const {REFS,EV,LANES,PERIODS,PSRC,LINKS}=new Function(js+';return {REFS,EV,LANES,PERIODS,PSRC,LINKS}')();
const used=new Set();let bad=0;const lanes=new Set(LANES.map(l=>l[0]));const titles={};
for(const e of EV){if(e.length!==10&&e.length!==11){console.log('len',e[5]);bad++}
 if(!lanes.has(e[0])){console.log('lane',e[5]);bad++}
 if(e[3]!==null&&e[3]<=e[2]){console.log('range',e[5]);bad++}
 if(titles[e[5]]){console.log('dup title',e[5]);bad++}titles[e[5]]=e;
 if(/"/.test(e[7]+e[8])){console.log('quote',e[5])}
 for(const k of e[9]){used.add(k);if(!REFS[k]){console.log('missing ref',k,e[5]);bad++}}}
for(const k in PSRC)for(const r of PSRC[k]){used.add(r);if(!REFS[r]){console.log('missing psrc',r);bad++}}
for(const k in PERIODS){if(!lanes.has(k)){console.log('per lane',k);bad++}const P=PERIODS[k];for(let i=0;i<P.length;i++){if(P[i][1]<=P[i][0]){console.log('per range',k,P[i][2]);bad++}if(i&&P[i][0]!==P[i-1][1]){console.log('per gap',k,P[i][2]);bad++}}}
for(const l of LINKS){for(const r of (l[4]||[])){used.add(r);if(!REFS[r]){console.log("missing link ref",r);bad++}}for(const t of [l[0],l[1]])if(!titles[t]){console.log('LINK title missing:',t);bad++}
 if(titles[l[0]]&&titles[l[1]]&&titles[l[0]][2]>( titles[l[1]][3]===null?titles[l[1]][2]:titles[l[1]][3])+50)console.log('link order?',l[0],'->',l[1])}
const unused=Object.keys(REFS).filter(k=>!used.has(k));
const per={};EV.forEach(e=>per[e[0]]=(per[e[0]]||0)+1);
console.log('events',EV.length,'refs',Object.keys(REFS).length,'links',LINKS.length,'checked',Object.values(REFS).filter(r=>r[2]===1).length,"located",Object.values(REFS).filter(r=>r[2]===2).length,'unused',unused,'bad',bad,JSON.stringify(per));
