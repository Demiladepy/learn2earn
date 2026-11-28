// Records a ~2 minute captioned walkthrough of the LROI decision tool.
//   streamlit run app/app.py --server.headless true --server.port 8601 &
//   node tools/record_demo.js http://localhost:8601 out_dir
//   ffmpeg -i out_dir/*.webm -vcodec libx264 -crf 30 -preset slow -pix_fmt yuv420p -an demo.mp4
const { chromium } = require('playwright');

const url = process.argv[2] || 'http://localhost:8601';
const outDir = process.argv[3] || 'demo_video';

async function caption(page, text, ms = 4500) {
  await page.evaluate((t) => {
    let el = document.getElementById('lroi-caption');
    if (!el) {
      el = document.createElement('div');
      el.id = 'lroi-caption';
      el.style.cssText = 'position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99999;' +
        'max-width:80%;background:rgba(20,30,50,.88);color:#fff;font:600 20px/1.35 system-ui,sans-serif;' +
        'padding:12px 20px;border-radius:10px;box-shadow:0 4px 18px rgba(0,0,0,.25);text-align:center';
      document.body.appendChild(el);
    }
    el.textContent = t;
  }, text);
  await page.waitForTimeout(ms);
}

async function tab(page, name) {
  await page.evaluate(() => { const el = document.getElementById('lroi-caption'); if (el) el.remove(); });
  await page.getByRole('tab', { name }).click();
  await page.waitForTimeout(2500);
}

async function pick(page, index, country) {
  const box = page.locator('[data-testid="stSelectbox"]').nth(index);
  await box.click();
  await page.keyboard.type(country, { delay: 60 });
  await page.keyboard.press('Enter');
  await page.waitForTimeout(3500);
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 },
                                         recordVideo: { dir: outDir, size: { width: 1280, height: 720 } } });
  const page = await ctx.newPage();
  await page.goto(url);
  await page.waitForTimeout(9000);

  await caption(page, 'LROI: where education spending stops producing learning, and where to act first, proven.', 5000);
  await caption(page, 'Headline: public school spending that buys no measured learning, from World Bank HCI and spending data.', 5500);

  await tab(page, 'Certified ranking');
  await caption(page, 'Z3 proves each country\'s best and worst possible rank, for every allowed weighting and data uncertainty.', 6000);
  await page.mouse.wheel(0, 420); await page.waitForTimeout(1500);
  await caption(page, 'Dark bars: countries that stay in the top 20 in every scenario. Close calls are shown, not hidden.', 6000);
  await page.mouse.wheel(0, 650); await page.waitForTimeout(1500);
  await caption(page, 'The table lists every country\'s proven rank range and what data would settle its position.', 5000);
  await page.mouse.wheel(0, -3000); await page.waitForTimeout(800);

  await tab(page, 'Country view');
  await pick(page, 0, 'Pakistan');
  await caption(page, 'Country view: years in school vs learning-adjusted years, the money lost, and the 2030 forecast with a calibrated interval.', 6500);
  await page.mouse.wheel(0, 500); await page.waitForTimeout(1500);
  await caption(page, 'The typology turns the diagnosis into a fix: retention first, quality first, or both.', 5500);
  await page.mouse.wheel(0, -3000); await page.waitForTimeout(800);

  await tab(page, 'Scenario');
  await pick(page, 1, 'Pakistan');
  await caption(page, 'Scenario: close part of the gap to income-group peers and see learning recovered and children back in school.', 5500);
  // Streamlit range inputs are visually hidden: focus them and use the keyboard. Re-locate and
  // re-focus in small batches, because each value change re-renders the widget.
  for (let s = 0; s < 2; s++) {
    for (let batch = 0; batch < 6; batch++) {
      const handle = page.locator('[data-testid="stSlider"] input[type="range"]').nth(s);
      await handle.focus();
      for (let i = 0; i < 5; i++) { await page.keyboard.press('ArrowRight'); await page.waitForTimeout(60); }
      await page.waitForTimeout(700);
    }
    await page.waitForTimeout(2000);
  }
  await page.mouse.wheel(0, 400); await page.waitForTimeout(1500);
  await caption(page, 'Every scenario is re-proved with Z3, so the new priority status is a guarantee, not an estimate.', 6500);
  await page.mouse.wheel(0, -3000); await page.waitForTimeout(800);

  await tab(page, 'Method');
  await caption(page, 'Datasheet, model card and proof report are built in. Every number traces to code and to a cited source.', 6000);
  await caption(page, 'Open source: github.com/Demiladepy/learn2earn', 4500);

  await ctx.close();
  await browser.close();
})();
