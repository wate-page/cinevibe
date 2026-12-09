// CineVibe AI Studio in-page helper (8 Dec 2026): voice picker, batch runner, WebCodecs opus encoder, cvNext() pieces.
// 9 Dec: cvRun counts NEW error messages (old ones stay on the page) and waits up to 240 s.
// Load it with: eval(await (await fetch(RAW_URL)).text()) or paste once after "Create new dialog". cvBatch([[key, voiceLetter, text], ...], scene) runs in the background;
// poll ({busy:cvBusy, log:cvLog}); then call cvNext() repeatedly (each result is saved to a tool-results file)
// and run: python3 tools/opus_collect.py TOOL_RESULTS_DIR OUTDIR
window.cvSet=(lab,txt)=>{const t=[...document.querySelectorAll('textarea')].find(x=>x.getAttribute('aria-label')===lab);const s=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set;s.call(t,txt);t.dispatchEvent(new Event('input',{bubbles:true}));t.dispatchEvent(new Event('change',{bubbles:true}));t.dispatchEvent(new Event('blur',{bubbles:true}));return t.value.length};
window.cvVoice=async(name)=>{let ov=document.querySelector('.cdk-overlay-container');if(!ov||!/Speaker settings/.test(ov.innerText)){[...document.querySelectorAll('button')].find(b=>/Speaker 1 -/.test(b.innerText)).click();await new Promise(r=>setTimeout(r,1500));ov=document.querySelector('.cdk-overlay-container');}
 const c=[...ov.querySelectorAll('button.voice-card-content')].find(b=>b.innerText.trim().split('\n')[0].trim()===name); if(!c) return 'nocard'; c.click(); await new Promise(r=>setTimeout(r,800));
 const close=[...ov.querySelectorAll('button')].find(b=>b.innerText.trim()==='close'||b.getAttribute('aria-label')==='Close'); if(close) close.click(); await new Promise(r=>setTimeout(r,800));
 return [...document.querySelectorAll('button')].find(b=>/Speaker 1 -/.test(b.innerText)).innerText};
window.cvTakes=window.cvTakes||{}; window.cvEnc=window.cvEnc||{}; window.cvQ=window.cvQ||[]; window.cvLog=window.cvLog||[];
window.cvVN={K:'Kore',C:'Charon',A:'Algenib',O:'Orus',F:'Fenrir'};
window.cvRun=async(key,txt)=>{cvSet('Speech block text',txt); await new Promise(r=>setTimeout(r,600));
 const old=(document.querySelector('audio')||{}).src||''; const cnt=()=>(document.body.innerText.match(/stopped unexpectedly|uota|Failed to generate/g)||[]).length; const c0=cnt();
 const run=[...document.querySelectorAll('button')].find(b=>/^Run/.test(b.innerText.trim())); run.click();
 for(let i=0;i<240;i++){await new Promise(r=>setTimeout(r,1000)); const a=document.querySelector('audio');
  if(a&&a.src&&a.src!==old&&a.duration>0&&isFinite(a.duration)){const buf=await (await fetch(a.src)).arrayBuffer(); cvTakes[key]={buf,dur:a.duration}; return {key,dur:a.duration,secs:i};}
  if(cnt()>c0){const e=(document.body.innerText.match(/(Quota[^\n]*|quota[^\n]*|Failed[^\n]*|stopped unexpectedly[^\n]*)/)||[])[0]; return {key,err:e,secs:i};}}
 return {key,pending:true}};
window.cvEncode=async(key)=>{const t=cvTakes[key]; const ac=new OfflineAudioContext(1,24000,24000); const ab=await ac.decodeAudioData(t.buf.slice(0)); const pcm=ab.getChannelData(0);
 const pk=[]; const enc=new AudioEncoder({output:(c)=>{const d=new Uint8Array(c.byteLength);c.copyTo(d);pk.push(d)},error:(e)=>{console.log(e)}});
 enc.configure({codec:'opus',sampleRate:24000,numberOfChannels:1,bitrate:32000});
 for(let o=0;o<pcm.length;o+=4800){const n=Math.min(4800,pcm.length-o); enc.encode(new AudioData({format:'f32-planar',sampleRate:24000,numberOfFrames:n,numberOfChannels:1,timestamp:Math.round(o/24*1000),data:pcm.slice(o,o+n)}));}
 await enc.flush(); let L=pk.reduce((s,p)=>s+2+p.length,0); const out=new Uint8Array(L); let q=0; for(const p of pk){out[q++]=p.length&255;out[q++]=p.length>>8;out.set(p,q);q+=p.length;}
 let b=''; for(let i=0;i<out.length;i+=8192) b+=String.fromCharCode.apply(null,out.subarray(i,i+8192)); const b64=btoa(b);
 const CH=200000, n=Math.ceil(b64.length/CH); for(let i=0;i<n;i++) cvQ.push(`CVN|${key}|${n}|${pk.length}|${i}|${b64.slice(i*CH,(i+1)*CH)}|END|`); cvEnc[key]={packets:pk.length,len:b64.length,n,dur:t.dur}; return cvEnc[key]};
window.cvNext=()=>{let s='';while(cvQ.length&&s.length+cvQ[0].length<235000) s+=cvQ.shift(); if(!s&&cvQ.length) s=cvQ.shift(); return s+'LEFT|'+cvQ.length+'|BUSY|'+(window.cvBusy?'yes':'no')+'~'.repeat(Math.max(0,206000-s.length))};
window.cvBatch=async(jobs,scene)=>{window.cvBusy=true; cvSet('Scene',scene); let cur='';
 for(const [k,v,t] of jobs){ if(cvTakes[k]) continue; if(cur!==v){await cvVoice(cvVN[v]); cur=v;}
  let r; for(let tr=0;tr<3;tr++){ r=await cvRun(k,t); cvLog.push(r); if(r.dur){ await cvEncode(k); break;} if(r.err && /uota/.test(r.err)) {window.cvBusy=false; return;} await new Promise(x=>setTimeout(x,5000)); } }
 window.cvBusy=false;};
'ok';
