const fs = require("node:fs/promises");
const path = require("node:path");

async function buildDemo() {
    const root = path.resolve(__dirname, "..");
    const source = path.join(
        root,
        "Desenvolvimento TCC FALAI",
        "Front-end",
        "index.html"
    );
    const outputDirectory = path.join(root, "dist");

    await fs.mkdir(outputDirectory, { recursive: true });
    const html = await fs.readFile(source, "utf8");
    const demoHtml = html.replace(
        '<meta content="api" name="falai-mode"/>',
        '<meta content="demo" name="falai-mode"/>'
    );
    if (demoHtml === html) {
        throw new Error("Could not enable read-only demo mode in the built page.");
    }
    await fs.writeFile(path.join(outputDirectory, "index.html"), demoHtml, "utf8");
    console.log("Static demo built in dist/.");
}

buildDemo().catch(error => {
    console.error("Could not build the static demo:", error);
    process.exitCode = 1;
});
