// Paste once into AI Studio (javascript_tool) after the Kore dialog is set up.
// Then per text: form_input the "Speech block text" box, then run `await cvGen()`;
// if it returns {pending:true}, run `await cvWait()` again. Each result {dur} is the WAV length in s.
window.cvGen = async () => {
  window.cvOld = (document.querySelector('audio') || {}).src || '';
  const run = [...document.querySelectorAll('button')].find(b => /Run/.test(b.innerText));
  run.click();
  return await cvWait();
};
window.cvWait = async () => {
  for (let i = 0; i < 38; i++) {
    await new Promise(r => setTimeout(r, 1000));
    const a = document.querySelector('audio');
    if (a && a.src && a.src !== window.cvOld && a.duration > 0) {
      window.cvOld = a.src;
      const dl = [...document.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === 'Download' || /^download$/.test(b.innerText.trim()));
      dl.click();
      return { dur: a.duration, secs: i };
    }
  }
  const err = document.body.innerText.match(/Http[^\n]*/i);
  return { pending: true, err: err && err[0] };
};
'ok';
