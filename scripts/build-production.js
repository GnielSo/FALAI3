const fs = require("node:fs/promises");
const path = require("node:path");

async function buildProduction() {
    const apiUrl = process.env.FALAI_API_URL?.trim();
    if (!apiUrl) {
        throw new Error("Set FALAI_API_URL to the HTTPS API origin before building.");
    }

    let parsedApiUrl;
    try {
        parsedApiUrl = new URL(apiUrl);
    } catch {
        throw new Error("FALAI_API_URL must be a valid HTTPS origin.");
    }

    if (
        parsedApiUrl.protocol !== "https:"
        || parsedApiUrl.username
        || parsedApiUrl.password
        || parsedApiUrl.pathname !== "/"
        || parsedApiUrl.search
        || parsedApiUrl.hash
    ) {
        throw new Error("FALAI_API_URL must be an HTTPS origin without credentials, path, query, or fragment.");
    }

    const root = path.resolve(__dirname, "..");
    const source = path.join(
        root,
        "Desenvolvimento TCC FALAI",
        "Front-end",
        "index.html"
    );
    const outputDirectory = path.join(root, "dist");
    const html = await fs.readFile(source, "utf8");
    const modeMeta = html.match(/<meta\s+content="([^"]+)"\s+name="falai-mode"\s*\/?>/);
    const apiMetaPattern = /<meta\s+content="[^"]*"\s+name="falai-api-url"\s*\/?>/;

    if (!modeMeta || modeMeta[1] !== "api" || !apiMetaPattern.test(html)) {
        throw new Error("The frontend source must contain API mode and an API URL meta tag.");
    }

    const productionHtml = html.replace(
        apiMetaPattern,
        `<meta content="${parsedApiUrl.origin}" name="falai-api-url"/>`
    );

    await fs.mkdir(outputDirectory, { recursive: true });
    await fs.writeFile(
        path.join(outputDirectory, "index.html"),
        productionHtml,
        "utf8"
    );
    console.log("Production frontend built in dist/.");
}

buildProduction().catch(error => {
    console.error("Could not build the production frontend:", error);
    process.exitCode = 1;
});
