// Run via: ego-browser nodejs
// Replace __INPUT_HTML__ and __OUTPUT_PNG__ before running.

const INPUT_HTML = "__INPUT_HTML__";
const OUTPUT_PNG = "__OUTPUT_PNG__";
const VIEWPORT_WIDTH = 430;
const SCALE = 3;

const fs = await import("node:fs/promises");
const fileUrl = INPUT_HTML.startsWith("file://") ? INPUT_HTML : `file://${INPUT_HTML}`;

const task = await createTaskSpace("export jike mobile png");
const page = task.page("p1");

await page.cdp("Emulation.setDeviceMetricsOverride", {
  width: VIEWPORT_WIDTH,
  height: 1200,
  deviceScaleFactor: SCALE,
  mobile: true,
});

await page.goto(fileUrl);
await page.waitForTimeout(600);

const height = await page.evaluate(() => {
  const target = document.getElementById("poster") || document.body;
  return Math.ceil(target.getBoundingClientRect().height);
});

const shot = await page.cdp("Page.captureScreenshot", {
  format: "png",
  captureBeyondViewport: true,
  clip: { x: 0, y: 0, width: VIEWPORT_WIDTH, height, scale: 1 },
});

await task.finish({ keep: [] });

await fs.writeFile(OUTPUT_PNG, Buffer.from(shot.data, "base64"));
console.log(
  JSON.stringify(
    {
      output: OUTPUT_PNG,
      width: VIEWPORT_WIDTH * SCALE,
      height: height * SCALE,
    },
    null,
    2
  )
);
