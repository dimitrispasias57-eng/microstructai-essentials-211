'use strict';
function startPanel(d){
 const s=d.meta.analysisStart;
 if(!s)return '';
 const {frame:f,mode,suggestion:a}=s,n=d.rows.length;
 const title=mode==='manual'?'Manual start':mode==='suggested'?'Suggested start applied':f?'Automatic start':'No automatic start';
 const current=f?'Frame '+f+' · '+fmt(s.seconds)+' s':'Geometry only';
 const info=mode==='auto'?(a?'Gap coverage and contrast rose together before ten usable masks. Inspect the suggested frame before applying it.':f?'The original detector selected the analysis window.':'There is no supported rise. Only select a start if you have a reason to do so.'):'The selected window changes the normalization. Treat the scores as exploratory. The original detector '+(s.automatic?'selected frame '+s.automatic:'found no start')+'.';
 return `<section class="box block onset210" id="startBox">
 <div class="between"><div><span class="tag">Gap scoring · Analysis window</span><h2>${title}</h2></div><b class="pill">${current}</b></div>
 <p>${info} The start frame does not establish biological onset.</p>
 <div class="startStats">${[5,6,13,14].map(k=>'<div><strong>'+esc(d.cols[k][0])+'</strong><b>'+fmt(d.summary[k][2])+'</b><small>Median · '+d.summary[k][0]+' of '+n+' frames</small></div>').join('')}</div>
 ${!st.files?'<p class="hint">This is a saved example. Run a recording in Automatic EMBIO to change its start.</p>':n<5?'<p class="hint">Select a recording with at least five frames to use a manual start.</p>':`
 <details class="noprint" ${(!f||mode!=='auto')?'open':''}><summary>Choose a start frame${a?' · Suggested frame '+a:''}</summary>
 <p class="small">Move the slider or type a frame number to preview the images below. Frame 1 is the first supplied image at 0 s. Leave at least five frames. Other QC checks still apply.</p>
 <div class="startBar"><label>Start frame <input type="number" step="1" min="1" max="${n-4}" id="startNumber" value="${Math.min(n-4,a||f||1)}"></label>
 <input id="startRange" aria-label="Preview start frame" type="range" min="1" max="${n-4}" value="${Math.min(n-4,a||f||1)}"><span class="small" id="startPreview"></span></div>
 <div class="actions">
 ${a?'<button class="primary" id="applySuggestion">Use suggested frame '+a+'</button>':''}
 <button id="applyStart" class="${a?'secondary':'primary'}">Apply manual start</button>
 ${mode!=='auto'?'<button class="secondary" id="restoreStart">Return to automatic</button>':''}</div>
 <p class="small">Results change only after recalculation. Background failures remain excluded. Texture, motion and dark regions still use all frames.</p>
 <div id="startStatus" role="status" aria-live="polite"></div></details>`}</section>`
}
function wireStart(){
 const box=$('#startBox'),num=$('#startNumber'),slider=$('#startRange');
 if(!box||!num)return;
 const d=st.d,s=d.meta.analysisStart,details=box.querySelector('details');
 function preview(){
   const f=num.valueAsNumber,ready=num.checkValidity()&&Number.isInteger(f)&&f>=1&&f<=d.rows.length-4;
   const r=ready?d.rows[f-1]:null;
   $('#applyStart').disabled=!ready||r.background.qc==='Withheld';
   $('#startPreview').textContent=ready?fmt(r.t)+' s · Background '+r.background.qc+' · '+fmt(r.v[0])+'% gaps':'Choose frame 1–'+(d.rows.length-4);
   if(ready){stop();slider.value=f;move(f-1)}
 }
 num.oninput=preview;
 slider.oninput=()=>{num.value=slider.value;preview()};
 details.ontoggle=()=>{if(details.open&&box.isConnected)preview()};
 if(s.frame&&s.mode!=='auto')num.value=s.frame;
 if(details.open)preview();
 async function recalc(mode){
  const cfg={...st.cfg,startMode:mode};delete cfg.startFrame;
  if(mode==='manual'){if(!num.reportValidity()||!num.value)return;cfg.startFrame=num.valueAsNumber}
  const files=st.files,token=++seq,old=st.d;
  stop();const status=$('#startStatus');
  const controls=Array.from(details.querySelectorAll('button,input'));
  controls.forEach(b=>b.disabled=true);
  status.innerHTML='<div class="hint">Recalculating the recording. Existing downloads still show the previous window.</div>';
  try{
    const parts=await Promise.all(files.map(encode));
    if(token!==seq||!box.isConnected)return;
    const updated=await analyzeOnline({mode:'movie',files:parts,config:cfg});
    if(token!==seq||!box.isConnected||old!==st.d)return;
    if(updated.error)throw Error(updated.error);
    if(!updated.meta?.analysisStart||updated.rows.length!==old.rows.length)throw Error('The recording could not be aligned.');
    st.cfg=cfg;st.d=updated;st.j=5;st.i=(updated.meta.analysisStart.frame||1)-1;
    result();$('#startBox').scrollIntoView({block:'start'});
  }catch(err){
    if(token===seq&&box.isConnected){
     controls.forEach(b=>b.disabled=false);preview();
     status.innerHTML='<div class="error">'+esc(err.message)+' The previous result remains displayed.</div>'
    }
  }
 }
 $('#applyStart').onclick=()=>recalc('manual');
 if($('#applySuggestion'))$('#applySuggestion').onclick=()=>recalc('suggested');
 if($('#restoreStart'))$('#restoreStart').onclick=()=>recalc('auto');
}
