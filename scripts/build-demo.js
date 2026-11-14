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
    await fs.copyFile(source, path.join(outputDirectory, "index.html"));
    console.log("Static demo built in dist/.");
}

buildDemo().catch(error => {
    console.error("Could not build the static demo:", error);
    process.exitCode = 1;
});
