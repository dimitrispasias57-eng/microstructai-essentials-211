'use strict';
function proForm(){
 st={m:'pro'};
 page(`${back}<h1>Image Structure Pro</h1>
 <p>Measure individual fields, follow a change or compare two sets. Use the same dimensions, scale and lighting throughout. Upload de-identified material only. Analysis runs on Streamlit.</p>
 <div class="cols"><form id="form" class="box"><span class="tag">1 · Study design</span>
 <label class="field">What are you comparing?<select id="design"><option value="independent">Independent fields</option><option value="groups">Group A and group B</option><option value="series">Time series · numbered frames or one video</option></select></label>
 <div id="inputs211"></div>
 <label class="field">Target<select id="find211"><option value="dark">Dark shapes</option><option value="light">Light shapes</option><option value="masks">Binary masks · white selected</option></select></label>
 <label class="field">Preprocessing<select id="process211"><option value="raw">Raw grayscale</option><option value="shade">Correct uneven lighting</option><option value="local">Local illumination correction</option><option value="original">Original processed grayscale</option></select></label>
 <label class="field">Optional verified scale (µm/px)<input id="scale" type="number" step="any" min="0.000001"></label>
 <p class="small">Up to 60 fields, 1 MP each, 16 million channel pixels total, 32 MiB. Files in each set are ordered by number. Check the names in the mask editor.</p>
 <button id="submit" class="primary">Create masks</button><div id="status" role="status"></div></form>
 <section class="box"><span class="tag">Practice</span><h2>Try six fields</h2><p>Set A contains three sparse fields. Set B has more particles. Compare coverage and object counts. All six fields are synthetic.</p><div class="cols"><img style="width:100%" src="Samples/Pro/A1.png" alt="Sparse practice particles"><img style="width:100%" src="Samples/Pro/B1.png" alt="Denser practice particles"></div>
 <div class="actions"><button id="demoPro" class="primary">Compare demo groups</button><button id="demoSeries" class="secondary">Try time series</button></div>
 <p>Inspect each mask, use Brush or Eraser if needed, and exclude poor fields. Check the index definitions under results. For a known time series, try the six numbered fields at 1 fps.</p>${zip}</section></div>`)
 const set=()=>{let mode=$('#design').value;$('#inputs211').innerHTML=field(0,mode==='groups'?'Group A':mode==='series'?'Frames or video':'Images or masks',mode==='series'?'.png,.jpg,.jpeg,.tif,.tiff,.bmp,.mp4,.mov,.avi':undefined,true)+(mode==='groups'?field(1,'Group B',undefined,true):'')+(mode==='series'?'<label class="field">Frames per second for numbered images<input id="fps" min=".01" max="1000" type="number" step="any" value="1"></label>':'')};
 set();$('#design').onchange=set;$('#find211').onchange=()=>$('#process211').disabled=$('#find211').value==='masks';
 function start(files,design,groupA,practice=false){
  const film=files.some(x=>/\.(mp4|mov|avi)$/i.test(x.name));
  if(film&&(files.length!==1||design!=='series'))return error('Choose one clip in Time series.')
  if(files.length>60||files.reduce((s,f)=>s+f.size,0)>33554432)return error('Choose a smaller set.')
  const method=practice?'dark':$('#find211').value;
  st={m:'pro',files,cfg:{studio:true,input:film?'video':'images',design,groupA,practice,method,profile:practice||method==='masks'?'raw':$('#process211').value,scale:practice?null:$('#scale').value,fps:practice?1:$('#fps')?.value}};
  return run()
 }
 $('#form').onsubmit=e=>{e.preventDefault();start([...list(0),...list(1)],$('#design').value,list(0).length)}
 async function sample(design){
  const token=seq;
  try{
   const files=await Promise.all(['A1','A2','A3','B1','B2','B3'].map(async k=>{const r=await fetch('Samples/Pro/'+k+'.png');if(!r.ok)throw Error();return new File([await r.blob()],k+'.png',{type:'image/png'})}));
   if(token===seq)await start(files,design,3,true)
  }catch{if(token===seq)error('Could not open demo images. Try the sample ZIP.')}
 }
 $('#demoPro').onclick=()=>sample('groups');$('#demoSeries').onclick=()=>sample('series')
}
function wire211(d){
 const panel=$('#qa211'),a=d.meta.reportQC;
 if(!panel||!a||!st.cfg)return;
 const n=d.rows.length,pro=d.mode==='pro',pair=d.meta.view==='piv',label=pro&&d.meta.design!=='series'?'field':pair?'pair':'frame';
 const samples=d.rows.map((r,i)=>`<button type="button" class="chip211 ${r.filter!=='Original QC'?'cut':r.status}" data-goto="${i}" title="${esc(r.filter+' · '+r.note)}">${i+1}<small>${r.filter!=='Original QC'?'Out':r.status==='Withheld'?'Hold':r.status==='Review'?'Check':'OK'}</small></button>`).join('')
 function num211(id,name,v,min,max){return `<label class="field">${name}<input type="number" id="qc_${id}" value="${v}" min="${min}" max="${max}" step="${['first','last','count'].includes(id)?1:'any'}" required></label>`}
 const json=(obj,name,text)=>`<a class="secondary" download="${name}.json" href="data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(obj))}">${text} ↓</a>`
 const ref=d.reference,adj=d.meta.referenceResult;
 const refUI=ref?`<details class="block" id="ref211" ${adj?'open':''}><summary>Aggregation calibration · optional</summary>
 <p>Run a matched negative control first and save its reference here. Repeat for a positive control if available. Then open the test recording and load the reference files below. Match the method, number of frames, timing, crop, optics and preprocessing.</p>
 <p>We compare median bright gap coverage in the last three frames with the first three. Subtract the negative change to correct drift. Divide by the positive minus negative change for a relative percentage. The original aggregation indices stay unchanged. For the built-in examples, use the three practice buttons in Automatic EMBIO. Downloaded images opened manually use the regular upload workflow.</p>
 <div class="actions">${json(ref,'Gap-reference-'+ref.source.slice(0,8),'Save this run as reference')}${adj?json(d.calibration211,'Gap-settings','Save calibration'):''}</div>
 <p>Current change <b>${fmt(ref.delta)} percentage points</b>. Whole-run SD ${fmt(ref.noise)} pp.</p>
 ${adj?`<div class="hint">Corrected change <b>${fmt(adj.adjusted)} pp</b> · Relative change ${adj.relative==null?'unavailable':fmt(adj.relative)+'%'} · ${esc(adj.confidence)}. Exploratory, not a biological percentage.</div>`:''}
 <label class="field">Compare with<select id="compare211">${adj?'<option value="keep">Keep current calibration</option>':''}<option value="off">Default · no adjustment</option><option value="neg">Negative control</option><option value="both">Negative and positive controls</option><option value="saved">Saved calibration</option></select></label>
 <div id="refLoad"></div></details>`:d.interpretation?'<p class="small">Control comparison needs at least six observations with the first and last three retained. Use matching complete runs.</p>':'';
 panel.innerHTML=`<section class="box block"><div class="between"><h2>Quality timeline</h2><span class="tag">${n} ${label}s</span></div>
 ${d.interpretation?`<div class="hint"><strong>${esc(d.interpretation)}</strong> · A stable signal cannot rule out existing aggregates. A manual start selects a window only.</div>`:''}
 <p class="small">Select a ${label} to inspect it. Green passes, amber needs review, red holds back one or more scores. Grey marks exclusions. Unavailable measurements stay blank.</p>
 <div class="strip211">${samples}</div><div id="reason211"></div>
 <form id="filter211">${refUI}
 <details class="block"><summary>Choose range, exclusions and stricter QC</summary>
 <p>Keep original measurement values within your chosen range. This filters the report without re-normalizing scores. Use the separate onset control in Automatic EMBIO to recalculate scores. PIV rows refer to pairs. Raw evidence ZIPs keep original detections.</p>
 <div class="cols">${num211('first','First '+label,a.first,1,n)}${num211('last','Last '+label,a.last,1,n)}</div>
 <label class="field">Exclude numbers · for example 2, 5-7<input id="omit211" value="${a.skip.join(', ')}"></label>
 <label class="tick"><input id="pass211" type="checkbox" ${a.passOnly?'checked':''}>Keep only Pass</label>
 ${d.rows[0].background?`<label class="tick"><input id="strictBG" type="checkbox" ${a.strictBG?'checked':''}>Exclude entire frame on severe background failure, including texture and motion</label>`:''}
 <div class="cols">${num211('contrast','Minimum preview contrast · P99 minus P1',a.contrast,0,255)}
 ${d.rows[0].background?num211('loss','Maximum removed background (%)',a.loss,0,100):''}
 ${d.cols.some(c=>['Gap coverage','Coverage','Cell coverage'].includes(c[0]))?num211('minArea','Minimum coverage (%)',a.minArea,0,100)+num211('maxArea','Maximum coverage (%)',a.maxArea,0,100):''}
 ${d.cols.some(c=>['Region count','Detected regions','Gap count','Cell candidates'].includes(c[0]))?num211('count','Minimum object count',a.count,0,100000):''}</div>
 <p class="small">Built-in safeguards remain active. Reset restores the current analysis before report filtering. Mask review exclusions stay in place.</p></details>
 <div class="actions"><button class="primary" type="submit">Apply to report</button><button type="button" class="secondary" id="undo211">Reset filters and calibration</button></div><div role="status" id="msg211"></div></form>
 ${d.sets?'<div id="groupStats"></div>':''}</section>`
 const inspect=i=>{
  const r=d.rows[i]
  panel.querySelectorAll('[data-goto]').forEach((el,k)=>el.setAttribute('aria-pressed',String(i===k)))
  $('#reason211').innerHTML=`<div class="between"><strong>${esc(r.label||label+' '+(i+1))} · ${esc(r.status)}</strong><button class="link" id="toggle211">Toggle exclusion ${i+1}</button></div><p class="small">${esc(r.note)}</p><details><summary>Each measure and its QC</summary><div class="scroll"><table>${d.metricQC.slice(1+i*d.cols.length,1+(i+1)*d.cols.length).map(x=>`<tr><td>${esc(x[3])}</td><td>${fmt(x[4])}</td><td>${esc(x[5])}</td></tr>`).join('')}</table></div></details>`
  $('#toggle211').onclick=()=>{try{const set=new Set(readSkip());if(set.has(i+1))set.delete(i+1);else set.add(i+1);$('#omit211').value=[...set].sort((a,b)=>a-b).join(', ');$('#omit211').closest('details').open=true;$('#msg211').textContent='Selection pending. Choose Apply to report.'}catch(e){$('#msg211').textContent=e.message}}
 }
 panel.querySelectorAll('[data-goto]').forEach(el=>el.onclick=()=>{stop();move(+el.dataset.goto)})
 st.inspect211=inspect;inspect(st.i)
 function readSkip(){
  const nums=new Set()
  for(let x of $('#omit211').value.split(',')){
   if(!x.trim())continue
   const m=x.trim().match(/^(\d+)(?:\s*-\s*(\d+))?$/)
   if(!m||+m[1]<1||+(m[2]||m[1])>n||+(m[2]||m[1])<+m[1])throw Error('Use numbers within the timeline, separated by commas.')
   for(let j=+m[1];j<=+(m[2]||m[1]);j++)nums.add(j)
  }
  return [...nums].sort((a,b)=>a-b)
 }
 if(ref)$('#compare211').onchange=()=>{
  const how=$('#compare211').value;
  $('#refLoad').innerHTML=['off','keep'].includes(how)?'':field('negative',how==='saved'?'Saved settings JSON':'Negative reference JSON','.json')+(how==='both'?field('positive','Positive reference JSON','.json'):'')+tick('confirm211',d.demo?'Practice only. I understand the examples reuse synthetic images and test the calculation only.':'I checked matching acquisition and independent controls.',true)
 }
 async function apply(reset){
  const el=$('#msg211'),form=$('#filter211'),token=++seq,old=st
  try{
   stop();let report={}
   if(!reset){
    report={skip:readSkip(),passOnly:$('#pass211').checked,strictBG:!!$('#strictBG')?.checked}
    form.querySelectorAll('input[type=number]').forEach(i=>report[i.id.slice(3)]=i.valueAsNumber)
    const how=$('#compare211')?.value
    async function read(id){const file=$('#f'+id).files[0];if(!file||file.size>3000)throw Error('Choose a small reference JSON.');return JSON.parse(await file.text())}
    if(how==='keep')report.reference=d.calibration211
    if(['both','neg','saved'].includes(how)){
     const a=await read('negative');if(how==='saved'&&!a.negative)throw Error('Choose a saved calibration rather than a single reference.')
     report.reference={negative:how==='saved'?a.negative:a,positive:how==='saved'?a.positive:how==='both'?await read('positive'):null,confirmed:$('#confirm211').checked}
    }
   }
   form.inert=true;el.textContent='Updating the report. Wait for the new result before saving.'
   const cfg={...old.cfg,report},parts=await Promise.all(old.files.map(encode));if(seq!==token)return
   const updated=await analyzeOnline({mode:old.m,config:cfg,files:parts,decision:old.decision})
   if(seq!==token||st!==old||!panel.isConnected)return
   if(updated.error||!updated.downloads)throw Error(updated.error||'Please review the input.')
   st.cfg=cfg;st.d=updated;result();$('#msg211').textContent='Updated. The new downloads include these choices.';$('#qa211').scrollIntoView()
  }catch(e){form.inert=false;el.textContent=e.message+' Previous report retained.'}
 }
 $('#filter211').onsubmit=e=>{e.preventDefault();apply(false)};$('#undo211').onclick=()=>apply(true)
 if(d.sets)showGroups(d)
}
function showGroups(d){
 const box=$('#groupStats')
 box.innerHTML=`<h2 class="block">Compare measurements</h2><label class="field">Measurement<select id="stat211">${d.cols.map((c,i)=>`<option value="${i}">${esc(unit(c))}</option>`).join('')}</select></label><div id="boxes211"></div><details><summary>All field statistics</summary><div class="scroll"><table>${d.sets.map((row,i)=>`<tr>${row.map(x=>`<td>${typeof x==='number'?fmt(x):esc(x??'—')}</td>`).join('')}</tr>`).join('')}</table></div></details>`
 const draw=()=>{
  let j=+$('#stat211').value
  const vals=d.rows.map(r=>r.v[j]).filter(Number.isFinite),min=Math.min(...vals),max=Math.max(...vals),x=v=>max===min?50:5+90*(v-min)/(max-min)
  $('#boxes211').innerHTML=[...new Set(d.rows.map(r=>r.set))].map(g=>{
   const a=d.rows.filter(r=>r.set===g).map(r=>r.v[j]).filter(Number.isFinite).sort((a,b)=>a-b),n=a.length
   if(!n)return '<p>'+g+' · No retained values</p>'
   const q=p=>{let k=(n-1)*p;return a[Math.floor(k)]+(a[Math.ceil(k)]-a[Math.floor(k)])*(k%1)}
   return `<p><b>${g}</b> · n = ${n} · Median ${fmt(q(.5))} · Range ${fmt(a[0])} to ${fmt(a[n-1])}</p><svg width="100%" height="50" role="img" aria-label="Minimum, quartiles, median and maximum"><path/><line y1="24" y2="24" x1="${x(a[0])}%" x2="${x(a[n-1])}%" stroke="#34595c" stroke-width="2"/><rect x="${x(q(.25))}%" width="${x(q(.75))-x(q(.25))}%" y="10" height="28" fill="#9bd1c0"/><line x1="${x(q(.5))}%" x2="${x(q(.5))}%" y1="8" y2="40" stroke="#08544b" stroke-width="3"/>${a.map(v=>`<circle cx="${x(v)}%" cy="24" r="3" fill="#234b54"/>`).join('')}</svg>`
  }).join('')+'<p class="small">Dots are retained fields. The box spans the middle half and the thick line marks the median. Compare values on a common scale. Group differences are descriptive.</p>'
 }
 $('#stat211').onchange=draw;draw()
}
