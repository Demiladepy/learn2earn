// Opens the live app in a real browser and wakes it if Streamlit put it to sleep.
// Run by .github/workflows/keep-awake.yml every 4 hours so judges never see the sleep screen.
//   node tools/keep_awake.js [url] [screenshot.png]
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined });
  const p = await (await b.newContext({ ignoreHTTPSErrors: true, viewport: { width: 1300, height: 900 } })).newPage();
  const url = process.argv[2] || 'https://team-oyster-lroi.streamlit.app/';
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.waitForTimeout(6000);
  const wake = p.getByRole('button', { name: /get this app back up/i });
  if (await wake.count()) { console.log('asleep: waking'); await wake.click(); }
  let ok = false;
  for (let i = 0; i < 36 && !ok; i++) {
    await p.waitForTimeout(5000);
    for (const f of p.frames()) {
      const t = await f.evaluate(() => document.body ? document.body.innerText : '').catch(() => '');
      if (t.includes('Learning Return on Investment') && t.includes('The story')) ok = true;
    }
  }
  console.log(ok ? 'app is up' : 'app did not load in time');
  if (process.argv[3]) await p.screenshot({ path: process.argv[3] });
  await b.close();
  process.exit(ok ? 0 : 1);
})();
