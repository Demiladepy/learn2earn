// Screen B-roll for the 2-minute pitch video, shot by shot (see the video guide).
// Records 1440x810 (large text for phone viewing); upscale to 1080p with ffmpeg. No captions: voiceover + .srt carry the words.
//   node tools/record_pitch_broll.js https://team-oyster-lroi.streamlit.app out_dir
// Writes out_dir/*.webm and out_dir/shots.json (start time of each shot, seconds).
const { chromium } = require('playwright');
const fs = require('fs');

const url = process.argv[2] || 'http://localhost:8601';
const outDir = process.argv[3] || 'broll';
const shots = [];
let t0;
const mark = (name) => shots.push({ shot: name, t: +((Date.now() - t0) / 1000).toFixed(2) });

async function scrollMain(page, y, ms = 1200) {
  // Streamlit scrolls inside its main container, not the window
  await page.evaluate(([y, ms]) => {
    const el = document.querySelector('[data-testid="stMain"]') || document.scrollingElement;
    el.scrollTo({ top: y, behavior: ms ? 'smooth' : 'auto' });
  }, [y, ms]);
  await page.waitForTimeout(ms);
}

async function scrollToText(page, text, offset = -90) {
  await page.evaluate(([text, offset]) => {
    const el = [...document.querySelectorAll('h2,h3,p,span,div,label')].find(e => e.textContent.trim().startsWith(text));
    const main = document.querySelector('[data-testid="stMain"]');
    if (el && main) main.scrollTo({ top: main.scrollTop + el.getBoundingClientRect().top + offset, behavior: 'smooth' });
  }, [text, offset]);
  await page.waitForTimeout(1300);
}

async function tab(page, name) {
  await scrollMain(page, 0, 600);
  await page.getByRole('tab', { name }).click();
  await page.waitForTimeout(1800);
}

async function pick(page, index, country) {
  const box = page.locator('[data-testid="stSelectbox"]').nth(index);
  await box.click();
  await page.keyboard.type(country, { delay: 70 });
  await page.keyboard.press('Enter');
  await page.waitForTimeout(2500);
}

(async () => {
  const browser = await chromium.launch();
  // Load first without recording, so the video starts on a ready app
  const warm = await browser.newPage();
  await warm.goto(url); await warm.waitForTimeout(15000); await warm.close();

  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 },
                                         recordVideo: { dir: outDir, size: { width: 1440, height: 810 } } });
  const page = await ctx.newPage();
  await page.goto(url);
  await page.waitForTimeout(9000);
  t0 = Date.now();

  mark('S1 hero and world map');                       // ~14 s
  await page.waitForTimeout(3500);
  await scrollToText(page, 'Finding 1', -20);
  await page.waitForTimeout(8500);

  mark('S2 Pakistan profile');                         // ~18 s
  await tab(page, 'Country profile');
  await pick(page, 0, 'Pakistan');
  await scrollToText(page, 'Pakistan', -40);
  await page.waitForTimeout(10500);

  mark('S3 cost per learning year');                   // ~16 s
  await scrollToText(page, 'Recommended fix', -20);
  await page.waitForTimeout(14000);

  mark('S4 smart buys');                               // ~16 s
  await scrollToText(page, 'What the evidence says', -20);
  await page.waitForTimeout(14000);

  mark('S5 scenario lab');                             // ~22 s
  await tab(page, 'Scenario lab');
  await pick(page, 1, 'Pakistan');
  await scrollToText(page, 'Close part of the gap', -20);
  for (let s = 0; s < 2; s++) {
    for (let batch = 0; batch < 6; batch++) {
      await page.locator('[data-testid="stSlider"] input[type="range"]').nth(s).focus();
      for (let i = 0; i < 5; i++) { await page.keyboard.press('ArrowRight'); await page.waitForTimeout(70); }
      await page.waitForTimeout(650);
    }
    await page.waitForTimeout(1200);
  }
  await scrollToText(page, 'About', -260);
  await page.waitForTimeout(4000);

  mark('S6 proven rank ranges');                       // ~16 s
  await tab(page, 'Where to act first');
  await scrollToText(page, 'Where to act first: proven', -20);
  await page.waitForTimeout(13000);
  mark('end');

  await ctx.close();
  await browser.close();
  fs.writeFileSync(`${outDir}/shots.json`, JSON.stringify(shots, null, 2));
  console.log(JSON.stringify(shots));
})();
