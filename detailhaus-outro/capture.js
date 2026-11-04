const { chromium } = require('playwright');
const { spawn } = require('child_process');
const [,, mode, arg] = process.argv; // mode: stills "t1,t2" | video fps
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('console', m => console.log('page:', m.text()));
  page.on('pageerror', e => console.log('ERR', e.message));
  await page.goto('http://localhost:8765/index.html');
  await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
  const grab = async t => { await page.evaluate(t => window.renderAt(t), t); return page.screenshot({ type: 'png' }); };
  if (mode === 'stills') {
    for (const t of arg.split(',').map(Number)) { const t0 = Date.now(); require('fs').writeFileSync(`still_${t}.png`, await grab(t)); console.log(t, Date.now() - t0, 'ms'); }
  } else {
    const fps = Number(arg), dur = await page.evaluate(() => window.DURATION), n = Math.round(dur * fps);
    const ff = spawn('ffmpeg', ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', 'detailhaus_outro.mp4'], { stdio: ['pipe', 'ignore', 'inherit'] });
    for (let i = 0; i < n; i++) { const buf = await grab(i / fps); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); if (i % 30 === 0) console.log('frame', i, '/', n); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
