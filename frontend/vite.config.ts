import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import JavaScriptObfuscator from "javascript-obfuscator";
import { defineConfig, type Plugin } from "vite";

// Runs after minification so the obfuscator sees the final client chunks.
const obfuscate = (): Plugin => ({
  name: "obfuscate-client",
  apply: "build",
  enforce: "post",
  generateBundle(_, bundle) {
    if (this.environment.name !== "client") return;
    for (const chunk of Object.values(bundle)) {
      if (chunk.type !== "chunk") continue;
      chunk.code = JavaScriptObfuscator.obfuscate(chunk.code, {
        compact: true,
        controlFlowFlattening: true,
        controlFlowFlatteningThreshold: 0.5,
        stringArray: true,
        stringArrayEncoding: ["base64"],
        stringArrayThreshold: 0.75,
        rotateStringArray: true,
        identifierNamesGenerator: "hexadecimal",
      }).getObfuscatedCode();
    }
  },
});

export default defineConfig({
  plugins: [tailwindcss(), reactRouter(), obfuscate()],
  resolve: {
    tsconfigPaths: true,
  },
});
